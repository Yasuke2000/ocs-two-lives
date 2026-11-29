"""python run.py <preview|dry|apply|verify> <site>
preview: ttl-forge preview_build (registry check, lint, iso + top PNG under world/build/forge/)
dry:     bridge job dry run (cells, changed, zone check)
apply:   one bridge job (the bridge snapshots every changed cell: `undo <id>` restores); waits by polling
verify:  live read of the box after the job -> 1:1 vs the plan (tools/verify_build.py compare), floating cells,
         walk points (2 high headroom on solid floor), canopy/forest count; writes <site>_verify.json"""
import sys, time
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/f4_anchors')
from engine import *  # noqa
sys.path.insert(0, 'C:/ttl/r2-src/tools')
import verify_build as VB

mode, name = sys.argv[1], sys.argv[2]
plan = load_pkl(f'{name}_plan.pkl'); meta = load_pkl(f'{name}_meta.pkl')
E, box = plan['edits'], plan['box']
st = load_state()

if mode == 'preview':
    prog, o = json.load(open(HERE + f'{name}_program.json'))['program'], None
    prog = dict(prog, ops=[op for op in prog['ops'] if op['block'] != 'minecraft:air'])
    res = mcp_server.call_tool('preview_build', {'program': prog, 'view': 'both'})
    for c in res:
        if c.get('type') == 'text':
            t = c['text']
            print(t[:1500])
        else:
            import base64, pathlib
            p = pathlib.Path(f'world/build/forge/f4_{name}_preview_{res.index(c)}.png')
            p.write_bytes(base64.b64decode(c['data'])); print('image', p)

elif mode in ('dry', 'apply'):
    if mode == 'apply' and st.get(name, {}).get('job'):
        sys.exit(f'{name}: already applied as {st[name]["job"]} (undo it first)')
    res, job = post_job(E, f'f4 {name}', dry=(mode == 'dry'), fix_shapes=True)
    print({k: v for k, v in res.items() if k in ('id', 'cells', 'cells_changed', 'changed', 'zone', 'ok', 'block_entities_replaced', 'error')})
    if mode == 'apply':
        st.setdefault(name, {})['job'] = res.get('id'); save_state(st)
        t0 = time.time()
        while time.time() - t0 < 600:
            d = B().get(f"jobs/{res['id']}")
            if d.get('phase') == 'done' or d.get('error'):
                break
            time.sleep(2)
        st[name].update(phase=d.get('phase'), changed=d.get('changed'), error=d.get('error')); save_state(st)
        print('job', res['id'], d.get('phase'), 'changed', d.get('changed'), d.get('error') or '')

elif mode == 'verify':
    x1, z1, x2, z2, y1, y2 = box
    if len(sys.argv) > 3 and sys.argv[3] == 'cached':
        A = load_pkl(f'after_{name}.pkl')
    else:
        A = read_full(x1, z1, x2, z2, y1, y2)
        pickle.dump(A, open(HERE + f'after_{name}.pkl', 'wb'))
    get = lambda x, y, z: A[y - y1, z - z1, x - x1] if (x1 <= x <= x2 and z1 <= z <= z2 and y1 <= y <= y2) else None
    exp = {k: v.split('{')[0] for k, v in E.items()}
    live = {k: (get(*k) or 'minecraft:air') for k in exp}
    r = VB.compare(exp, live)
    built = {k: v for k, v in exp.items() if not is_air(v)}
    rb = VB.compare(built, {k: live[k] for k in built})
    fl = floating(get, built, box)
    walk = []
    B0_ = load_pkl(f'before_{name}.pkl')
    for (x, z) in meta['walk']:
        S0 = Site.__new__(Site); S0.A = B0_; S0.box = box; S0.x1, S0.z1, S0.y1 = x1, z1, y1; S0.E = {}
        g = S0.ground(x, z)
        ys = [y for y in range(g - 1, g + 4) if walkable(get, x, y, z) and not is_tree(get(x, y, z))]
        walk.append([x, z, ys[0] if ys else None])
    # forest round the site: tree columns (log or leaves above ground) in a ring 8..20 blocks out, before vs after
    B0 = load_pkl(f'before_{name}.pkl')
    ax, _, az = meta['anchor']
    def canopy(arr):
        n = tot = 0
        for x in range(max(x1, ax - 20), min(x2, ax + 20) + 1):
            for z in range(max(z1, az - 20), min(z2, az + 20) + 1):
                if 8 <= math.hypot(x - ax, z - az) <= 20:
                    tot += 1
                    col = arr[:, z - z1, x - x1]
                    n += any(c and ('leaves' in c or c.split('[')[0].endswith('_log')) for c in col)
        return round(100 * n / max(tot, 1), 1)
    out = dict(site=name, job=st.get(name, {}).get('job'), box=box, cells=len(exp),
               transfer_1to1=round(r['percent'], 2), exact=r['exact'], adjusted=r['adjusted'], mismatched=r['mismatched'],
               fluids=r['fluids'], build_solid_1to1=round(rb['percent'], 2), build_solid_cells=len(built),
               top_mismatch=[[a, b, n] for (a, b), n in r['pairs'].most_common(6)], floating=fl[:20], floating_n=len(fl),
               walk=walk, canopy_ring_8_20_before=canopy(B0), canopy_ring_8_20_after=canopy(A), notes=plan['notes'])
    json.dump(out, open(HERE + f'{name}_verify.json', 'w'), indent=1)
    print({k: out[k] for k in ('site', 'job', 'cells', 'transfer_1to1', 'build_solid_1to1', 'mismatched', 'fluids', 'floating_n', 'walk',
                               'canopy_ring_8_20_before', 'canopy_ring_8_20_after')})
    print('top', out['top_mismatch'][:4])
