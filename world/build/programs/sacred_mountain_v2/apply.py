"""Resumable live apply of the sacred_mountain_v2 plan: edits cut into 48 x 48 column tiles, one bridge job per tile (each job
snapshots what it changes, so `undo <id>` restores it). Progress + job ids in state.json (key = stage); a rerun continues.
python world/build/programs/sacred_mountain_v2/apply.py <plan.pkl> <stage> [dry|place|wait]"""
import sys, time, json, os
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
import common as C

STATE_F = 'world/build/programs/sacred_mountain_v2/state.json'


def load_state():
    try:
        return json.load(open(STATE_F))
    except FileNotFoundError:
        return {}


def save_state(st):
    json.dump(st, open(STATE_F + '.tmp', 'w'), indent=0)
    os.replace(STATE_F + '.tmp', STATE_F)


plan_file, stage, mode = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else 'dry')
if mode == 'place' and os.path.exists('C:/ttl/own-world/state/lock'):
    sys.exit('server lock held (a test is running): not placing now')
p = load_pkl(plan_file)
E = p['edits']
TILE = 48
tiles = {}
for (x, y, z), s in E.items():
    tiles.setdefault((int(x) // TILE, int(z) // TILE), {})[(int(x), int(y), int(z))] = s
order = sorted(tiles, key=lambda k: (k[1], k[0]))
st = load_state()
jobs = st.setdefault('jobs', {}).setdefault(stage, {})
print(stage, len(E), 'cells in', len(tiles), 'tiles;', len(jobs), 'already posted')
if mode == 'dry':
    k = order[len(order) // 2]
    res, job = C.post_job(tiles[k], f'sacred_mountain_v2 {stage} dry', dry=True, fix_shapes=True)
    print('dry', k, {kk: v for kk, v in res.items() if kk in ('cells', 'cells_changed', 'zone', 'ok', 'block_entities_replaced', 'refused', 'error')})
    sys.exit(0)
if mode == 'place':
    for k in order:
        key = f'{k[0]},{k[1]}'
        if key in jobs:
            continue
        res, job = C.post_job(tiles[k], f'sacred_mountain_v2 {stage} {key}', dry=False, fix_shapes=True)
        jobs[key] = {'id': res.get('id'), 'cells': len(tiles[k]), 'origin': job['origin'], 'size': job['size']}
        save_state(st)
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
    save_state(st)
    if not pend or time.time() - t0 > 3000:
        break
    time.sleep(5)
errs = {k: j.get('error') for k, j in jobs.items() if j.get('error')}
print(stage, 'jobs', len(jobs), 'pending', len(pend), 'errors', errs, 'changed', sum(j.get('changed') or 0 for j in jobs.values()))
