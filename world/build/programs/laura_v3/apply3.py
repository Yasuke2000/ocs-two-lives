"""Resumable live apply of laura_v3: edits cut into 48 x 48 column tiles, one bridge job per tile (each job snapshots
what it changes: `undo <id>` restores it). Job ids + phases in state.json (key = stage); a rerun continues.
python apply3.py <stage> dryall|place|wait     (plan3.pkl)"""
import sys, time, json
from lv3 import *
import common as C

stage, mode = sys.argv[1], sys.argv[2]
p = load_pkl('plan3.pkl')
E = p['edits']
TILE = 48
tiles = {}
for (x, y, z), s in E.items():
    tiles.setdefault((x // TILE, z // TILE), {})[(x, y, z)] = s
order = sorted(tiles, key=lambda k: (k[1], k[0]))
st = C.load_state()
jobs = st.setdefault('jobs', {}).setdefault(stage, {})
print(stage, len(E), 'cells in', len(tiles), 'tiles;', len(jobs), 'already posted', flush=True)
if mode == 'dryall':
    bad = []
    tot = 0
    for k in order:
        res, job = C.post_job(tiles[k], f'laura_v3 {stage} dry', dry=True, fix_shapes=True)
        tot += res.get('cells_changed') or 0
        if not res.get('ok', True) or res.get('error') or res.get('zone') not in (None, 'ok', True):
            bad.append((k, {kk: v for kk, v in res.items() if kk in ('ok', 'zone', 'error')}))
    print('dry: changed', tot, 'bad tiles', bad[:10], 'sample', {kk: v for kk, v in res.items() if kk != 'warnings'})
    sys.exit(0)
if mode == 'place':
    for k in order:
        key = f'{k[0]},{k[1]}'
        if key in jobs:
            continue
        res, job = C.post_job(tiles[k], f'laura_v3 {stage} {key}', dry=False, fix_shapes=True)
        jobs[key] = {'id': res.get('id'), 'cells': len(tiles[k]), 'origin': job['origin'], 'size': job['size']}
        C.save_state(st)
        print('posted', key, res.get('id'), len(tiles[k]), flush=True)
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
print(stage, 'jobs', len(jobs), 'pending', len(pend), 'errors', errs, 'changed', sum(j.get('changed') or 0 for j in jobs.values()))
