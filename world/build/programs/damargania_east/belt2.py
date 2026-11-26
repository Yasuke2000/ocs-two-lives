"""damargania_east belt pass 2: the plan's belt (d < 32 + 160..230) is only 60-150 blocks wide in x where the border field
is steep (the pass-3b bays make d grow up to ~2.5 per block). This pass measures the belt in blocks: per row the border
x_b(z) = the east end of the planned wasteland side (d < 32, median over +-8 rows), belt2 = x_b < x <= x_b + W(z) with
W = 165..235 (value noise along z); it plants oak / birch / spruce where belt2 lies east of the first belt and the live
ground has no trees within 3, and repaints plains / meadow quarts of belt2 to forest / taiga / birch_forest.
python world/build/programs/damargania_east/belt2.py plan|place|biomes   (state.json key belt2; old biomes -> belt2_old_quarts.json)
"""
import os, sys, json, pickle, time, random
import numpy as np
os.chdir('C:/ttl/r2-src')
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
sys.argv = [sys.argv[0]] + sys.argv[1:]
import importlib.util
spec = importlib.util.spec_from_file_location('dgen', 'world/build/programs/damargania_east/gen.py')
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)          # loads plan.pkl (PL), plan module P, helpers
P, PL, mcp_server = G.P, G.PL, G.mcp_server
HERE = G.HERE
X1, Z1, X2, Z2, L, WD = G.X1, G.Z1, G.X2, G.Z2, G.L, G.WD
F, final, H, WH = PL['F'], PL['final'], PL['H'], PL['WH']
STATE = HERE + 'state.json'
mode = sys.argv[1]
TAG = os.environ.get('TAG', '')        # 'b': border also from the planned wasteland (final == 2); 'c': as b + ecotone pockets

# ---------------- belt2 mask ----------------
d = F['d']
west = (d < 32)
XS = np.arange(X1, X2 + 1)
xb = np.full(L, np.nan)
for zi in range(L):
    w_ = np.nonzero(west[zi] & (XS <= P.EAST_CAP + 40))[0]
    if len(w_):
        xb[zi] = X1 + w_.max()
if TAG:
    for zi in range(L):
        fb = np.nonzero(final[zi] == 2)[0]
        if len(fb):
            runs = np.split(fb, np.nonzero(np.diff(fb) > 1)[0] + 1)
            good = [r for r in runs if len(r) >= 12]
            if good:
                xf = X1 + good[-1].max()
                xb[zi] = xf if np.isnan(xb[zi]) else min(xb[zi], xf)
ok = ~np.isnan(xb)
idx = np.arange(L)
xbs = xb.copy()
for zi in range(L):
    a, b = max(0, zi - 8), min(L, zi + 9)
    v = xb[a:b][~np.isnan(xb[a:b])]
    xbs[zi] = np.median(v) if len(v) else np.nan
Wz = 165 + 70 * P.vn(np.zeros(L), np.arange(Z1, Z2 + 1).astype(float), 140, 88)
belt2 = np.zeros((L, WD), bool)
for zi in range(L):
    if np.isnan(xbs[zi]):
        continue
    belt2[zi] = (XS > xbs[zi]) & (XS <= xbs[zi] + Wz[zi]) & (~west[zi] if TAG != 'c' else (final[zi] != 2))   # c: also the ecotone pockets inside the belt
ext = belt2 & ~F['belt']
print('belt2 columns', int(belt2.sum()), 'beyond the first belt', int(ext.sum()), flush=True)

if mode in ('plan', 'place'):
    A = pickle.load(open(HERE + 'after.pkl', 'rb'))
    WA = A['W']['b']
    treeN = [b for b in set(np.unique(WA[WA != None]).tolist()) if b and ('leaves' in b or (b.endswith('_log') and 'stripped' not in b))]  # noqa: E711
    treecol = np.isin(WA, treeN)
    near = P.P2.dilate(treecol, 3)
    green = np.isin(A['T']['b'], P.P3.GREEN_TOP)
    del A
    green_ok = ext & green & ~PL['EP'] & ~near & (final != 2)
    rng = random.Random(2028 + (7 if TAG else 0))
    cells, trunks = {}, []
    occ = np.zeros((L, WD), bool)
    bio = PL['green_bio']
    S = 8
    for cz in range(Z1, Z2 - S, S):
        for cx in range(X1, X2 - S, S):
            zi, xi = cz + S // 2 - Z1, cx + S // 2 - X1
            if not ext[zi, xi] or rng.random() > 0.80:
                continue
            x, z = cx + rng.randrange(S), cz + rng.randrange(S)
            zj, xj = z - Z1, x - X1
            if not green_ok[zj, xj] or occ[max(0, zj - 2):zj + 3, max(0, xj - 2):xj + 3].any():
                continue
            nb = H[max(0, zj - 1):zj + 2, max(0, xj - 1):xj + 2]
            if nb.max() - nb.min() > 2 or WH[zj, xj] > H[zj, xj] + 1:
                continue
            r = rng.random()
            u = P.vn(np.array([float(x)]), np.array([float(z)]), 90, 31)[0]
            sp = ('spruce' if r < 0.7 else 'birch' if r < 0.85 else 'oak') if 0.40 <= u < 0.70 else \
                 ('birch' if r < 0.75 else 'oak') if u >= 0.70 else ('oak' if r < 0.6 else 'birch' if r < 0.85 else 'spruce')
            occ[zj, xj] = True
            trunks.append((x, z, sp))
            G.add_tree(cells, rng, sp, x, int(H[zj, xj]) + 1, z, True)
    print('belt2 trees', len(trunks), 'cells', len(cells), flush=True)
    if mode == 'place':
        st = json.load(open(STATE))
        done = st.setdefault('belt2' + TAG, {})
        by = {}
        for c, b in cells.items():
            by.setdefault(((c[0] - X1) // G.TILE, (c[2] - Z1) // G.TILE), {})[c] = b
        tot = {'new_trees': len(trunks), 'tree_cells_blocked': 0, 'new_log_cells': 0, 'new_leaf_cells': 0}
        for (tx_, tz_), tc in sorted(by.items()):
            key = f'{tx_},{tz_}'
            if key in done:
                continue
            xs = [c[0] for c in tc]; ys = [c[1] for c in tc]; zs = [c[2] for c in tc]
            blk = G.read_blocks(min(xs), min(zs), max(xs), max(zs), min(ys), max(ys))
            edits = {}
            for (x, y, z), b in tc.items():
                cb = blk[y - min(ys), z - min(zs), x - min(xs)]
                if cb in G.AIRS or cb in G.PLANTS:
                    edits[(x, y, z)] = b
                    tot['new_log_cells' if '_log' in b else 'new_leaf_cells'] += 1
                else:
                    tot['tree_cells_blocked'] += 1
            ids = []
            for part in G.split_jobs(edits):
                job = G.encode(part, f'damargania_east belt2 {key}', False)
                for k_ in range(120):
                    try:
                        res = mcp_server._bridge().post('jobs', job)
                        break
                    except Exception as e:
                        print('retry', key, str(e)[:60], flush=True); time.sleep(10)
                ids.append(res.get('id'))
                while mcp_server._bridge().get('health')['queued_jobs'] > 10:
                    time.sleep(0.5)
            done[key] = ids
            json.dump(st, open(STATE + '.tmp', 'w')); os.replace(STATE + '.tmp', STATE)
        st['belt2' + TAG + '_stats'] = tot
        json.dump(st, open(STATE + '.tmp', 'w')); os.replace(STATE + '.tmp', STATE)
        print('placed', tot, len(done), 'tiles', flush=True)

if mode == 'biomes':
    BI = pickle.load(open(HERE + 'after.pkl', 'rb'))['T']['bi']
    OPEN = {'minecraft:plains', 'minecraft:meadow', 'minecraft:sunflower_plains'}
    nqx, nqz = WD // 4, L // 4
    target = np.full((nqz, nqx), None, dtype=object); old = np.full((nqz, nqx), None, dtype=object)
    water = PL['water']; protect = PL['protect']
    for qz in range(nqz):
        z = qz * 4
        for qx in range(nqx):
            x = qx * 4
            if belt2[z:z + 4, x:x + 4].sum() < 8 or water[z:z + 4, x:x + 4].sum() >= 8:
                continue
            wx, wz = X1 + x, Z1 + z
            if any(not (wx + 3 < p[0] - 4 or wx > p[2] + 4 or wz + 3 < p[1] - 4 or wz > p[3] + 4) for p in protect):
                continue
            cur = BI[z + 2, x + 2]
            if cur not in OPEN:
                continue
            u = P.vn(np.array([float(wx + 2)]), np.array([float(wz + 2)]), 90, 31)[0]
            t = 'minecraft:taiga' if 0.40 <= u < 0.70 else 'minecraft:birch_forest' if u >= 0.70 else 'minecraft:forest'
            target[qz, qx] = t; old[qz, qx] = cur
    json.dump([[X1 + qx * 4, Z1 + qz * 4, old[qz, qx]] for qz in range(nqz) for qx in range(nqx) if target[qz, qx] is not None],
              open(HERE + f'belt2{TAG}_old_quarts.json', 'w'))
    calls = []
    for qz in range(nqz):
        qx = 0
        while qx < nqx:
            t = target[qz, qx]
            if t is None:
                qx += 1; continue
            e = qx
            while e + 1 < nqx and target[qz, e + 1] == t:
                e += 1
            args = {"from": [X1 + qx * 4, 45, Z1 + qz * 4], "to": [X1 + e * 4 + 3, 300, Z1 + qz * 4 + 3], "biome": t, "dry_run": False}
            out = mcp_server.call_tool("set_biome", args)
            calls.append({"args": args, "reply": " ".join(c.get("text", "") for c in out if c.get("type") == "text")[:100]})
            qx = e + 1
    json.dump(dict(mode='place', calls=calls), open(HERE + f'biomes_belt2{TAG}_place.json', 'w'))
    print('belt2 biome calls', len(calls), 'quarts', int((target != None).sum()))  # noqa: E711
