"""Restore forest leaves the model's floating pass removed only because their tree stands just outside the snapshot box
(box-edge artefact): removed natural cells (now air, before leaves/log/plant) away from the tree (> 95), the lake, the old
precinct box and every new path (> 6). One bridge job; its id goes to state.json['jobs']['edge_restore'].
python fix_edges.py [dry|place]"""
import sys, math, json, pickle
import numpy as np
from lv import *
import common as C

p = pickle.load(open(HERE + 'plan.pkl', 'rb'))
E, info = p['edits'], p['info']
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A, Y0, X0, Z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(s) for s in D['pal']]


def seg(px, pz, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        t = max(0, min(1, ((px - ax) * vx + (pz - az) * vz) / ((vx * vx + vz * vz) or 1e-9)))
        best = min(best, math.hypot(px - ax - t * vx, pz - az - t * vz))
    return best


rest = {}
for (x, y, z), s in E.items():
    if s != 'minecraft:air':
        continue
    o = pal[A[y - Y0, z - Z0, x - X0]]
    if not any(k in o for k in ('_leaves', '_log', 'short_grass', 'tall_grass', 'vine')):
        continue
    if math.hypot(x + 1478, z - 1618) <= 95 or (-1512 <= x <= -1418 and 1486 <= z <= 1642):
        continue
    if min(seg(x + 0.5, z + 0.5, v) for v in info['paths'].values()) <= 6:
        continue
    rest[(x, y, z)] = o
print('restore', len(rest))
if len(sys.argv) > 1 and sys.argv[1] == 'place' and rest:
    st = C.load_state()
    if 'edge_restore' not in st.get('jobs', {}):
        res, job = C.post_job(rest, 'elmine_world_tree edge_restore', dry=False, fix_shapes=False)
        st.setdefault('jobs', {})['edge_restore'] = {'id': res.get('id'), 'cells': len(rest)}
        C.save_state(st)
        print('posted', res.get('id'))
    json.dump([[list(k), v] for k, v in rest.items()], open(HERE + 'edge_restore.json', 'w'))
