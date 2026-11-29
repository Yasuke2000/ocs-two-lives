"""Biome jobs (PLAN jobs 1, 3, 4, 5 biome part): paint every quart of plan.json[<job>] with its F1 target, y 45..300,
row-merged rectangles grouped in 64 x 64 tiles; state.json 'biome:<job>' lists finished tiles (resumable).
Writes <job>_old_quarts.json ([x, z, old_biome], the pre-F1 raster = live, checked by check_live) BEFORE any call.
python biomes.py <e3|e6|e5|lub> dry|place"""
import sys, json, time
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C

job, mode = sys.argv[1], sys.argv[2]
P = json.load(open(C.HERE + 'plan.json'))[job]
skip = {tuple(q) for q in json.load(open(C.HERE + 'live_mismatch.json')).get(job, [])}
quarts = [q for q in P if (q[0], q[1]) not in skip]
oldf = C.HERE + f'{job}_old_quarts.json'
if mode == 'place':
    try:
        json.load(open(oldf))
    except FileNotFoundError:
        json.dump([[x, z, o] for x, z, o, n in P], open(oldf, 'w'))
T = 64
tiles = {}
for x, z, o, n in quarts:
    tiles.setdefault(((x // T) * T, (z // T) * T), {})[(x, z)] = n
st = C.load_state()
key = 'biome:' + job
done = st.get(key, {})
calls = errs = 0
skipped_protect = []
t0 = time.time()
for (tx, tz), q in sorted(tiles.items()):
    tk = f'{tx},{tz}'
    if tk in done:
        continue
    # rows of equal target inside the tile, merged downwards when the same run repeats
    rows = {}
    for z in range(tz, tz + T, 4):
        x = tx
        while x < tx + T:
            t = q.get((x, z))
            if t is None:
                x += 4; continue
            e = x
            while (e + 4, z) in q and q[(e + 4, z)] == t:
                e += 4
            rows.setdefault(z, []).append((x, e, t))
            x = e + 4
    rects, open_ = [], {}
    for z in range(tz, tz + T + 4, 4):
        cur = set(rows.get(z, []))
        nxt = {}
        for run, z1 in open_.items():
            if run in cur:
                nxt[run] = z1
            else:
                rects.append((run[0], z1, run[1], z - 4, run[2]))
        for run in cur:
            nxt.setdefault(run, z)
        open_ = nxt
    n_ok = 0
    for x1, z1, x2, z2, b in rects:
        args = {"dim": "minecraft:overworld", "from": [x1, 45, z1], "to": [x2 + 3, 300, z2 + 3], "biome": b, "dry_run": mode != 'place'}
        for attempt in range(3):
            try:
                C.B().post('biome', args); n_ok += 1; calls += 1
                break
            except Exception as e:
                s = str(e)
                if 'protect' in s.lower() or 'zone' in s.lower():
                    # paint quart by quart, skipping the quarts that touch a protect box
                    for xx in range(x1, x2 + 1, 4):
                        for zz in range(z1, z2 + 1, 4):
                            a2 = dict(args, **{"from": [xx, 45, zz], "to": [xx + 3, 300, zz + 3]})
                            try:
                                C.B().post('biome', a2); calls += 1
                            except Exception as e2:
                                skipped_protect.append([xx, zz, b, str(e2)[:80]])
                    break
                if 'bridge 0' in s or 'cannot reach' in s:
                    C.wait_bridge(); continue
                errs += 1; print('ERR', args['from'], s[:160]); break
    if mode == 'place':
        st = C.load_state(); st.setdefault(key, {})[tk] = n_ok; C.save_state(st)
    elif calls > 6:
        break
if skipped_protect:
    st = C.load_state(); st.setdefault('biome_protect_skipped', {})[job] = skipped_protect; C.save_state(st)
print(job, mode, 'tiles', len(tiles), 'quarts', len(quarts), 'calls', calls, 'errors', errs, 'protect-skipped', len(skipped_protect),
      round(time.time() - t0), 's')
