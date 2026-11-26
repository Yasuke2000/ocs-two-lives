"""elmine_world_tree (copy of laura_v2/apply.py). Resumable live apply of a plan: the edits are cut into 48 x 48 column tiles, one bridge job per tile (each job
snapshots what it changes, so `undo <id>` restores it). Progress and job ids go to state.json (key = stage), so a rerun
continues where it stopped.  python apply.py <plan.pkl> <stage> [dry|place|wait]"""
import sys, time, json
from lv import *
import common as C

plan_file, stage, mode = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else 'dry')
p = load_pkl(plan_file)
E = p['edits']
TILE = 48
tiles = {}
for (x, y, z), s in E.items():
    tiles.setdefault((x // TILE, z // TILE), {})[(x, y, z)] = s
order = sorted(tiles, key=lambda k: (k[1], k[0]))
st = C.load_state()
jobs = st.setdefault('jobs', {}).setdefault(stage, {})
print(stage, len(E), 'cells in', len(tiles), 'tiles;', len(jobs), 'already posted')
if mode == 'dry':
    k = order[0]
    res, job = C.post_job(tiles[k], f'elmine_world_tree {stage} dry', dry=True, fix_shapes=True)
    print('dry', k, {kk: v for kk, v in res.items() if kk in ('cells', 'cells_changed', 'zone', 'ok', 'block_entities_replaced')})
    sys.exit(0)
if mode == 'place':
    for k in order:
        key = f'{k[0]},{k[1]}'
        if key in jobs:
            continue
        res, job = C.post_job(tiles[k], f'elmine_world_tree {stage} {key}', dry=False, fix_shapes=True)
        jobs[key] = {'id': res.get('id'), 'cells': len(tiles[k]), 'origin': job['origin'], 'size': job['size']}
        C.save_state(st)
        print('posted', key, res.get('id'), len(tiles[k]), flush=True)
# wait until every job of the stage is done (poll, no idle agent)
t0 = time.time()
while True:
    pend = []
    for key, j in jobs.items():
        if j.get('phase') == 'done':
            continue
        try:
            d = C.B().get(f"jobs/{j['id']}")
        except Exception:
            C.wait_bridge(); continue
        j['phase'] = d.get('phase'); j['changed'] = d.get('changed')
        if d.get('error'):
            j['error'] = d['error']
        if j['phase'] != 'done':
            pend.append(key)
    C.save_state(st)
    if not pend or time.time() - t0 > 3000:
        break
    time.sleep(5)
errs = {k: j.get('error') for k, j in jobs.items() if j.get('error')}
print(stage, 'jobs', len(jobs), 'pending', len(pend), 'errors', errs,
      'changed', sum(j.get('changed') or 0 for j in jobs.values()))
