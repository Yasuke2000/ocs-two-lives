"""sacred_mountain_v2 1:1 check after placement (the verify_build.py compare engine on the live capture read through the bridge):
every edited cell, and per placed structure (palace program, each house / stall / hall / field template) its own cells.
python verify.py <plan.pkl> <after.npz> [out.json]   (after.npz = readall.py capture taken after the jobs finished)"""
import sys, json
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
sys.path.insert(0, 'C:/ttl/r2-src/tools')
import verify_build as VB

plan = load_pkl(sys.argv[1])
D = np.load(HERE + sys.argv[2], allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
NY, NZ, NX = A.shape


def live(cells):
    out = {}
    for (x, y, z) in cells:
        yi, zi, xi = y - y0, z - z0, x - x0
        if 0 <= yi < NY and 0 <= zi < NZ and 0 <= xi < NX:
            out[(x, y, z)] = pal[A[yi, zi, xi]]
    return out


def norm_expected(s):
    return s.split('{')[0]     # block-entity tails are not part of the capture's state


res = {}
E = {k: norm_expected(v) for k, v in plan['edits'].items()}
r = VB.compare(E, live(E))
res['all_edits'] = {k: r[k] for k in ('defined', 'exact', 'adjusted', 'soft', 'mismatched', 'percent', 'fluids')}
res['all_edits']['top'] = [[a, b, n] for (a, b), n in r['pairs'].most_common(10)]
per = []
for s in plan['structs']:
    exp = {k: norm_expected(v) for k, v in s['cells'].items()}
    if s['name'].startswith('summit temple'):
        solid = {k: v for k, v in exp.items() if not v.endswith(':air')}
        rs = VB.compare(solid, live(solid))
        res['temple_solid'] = {k: rs[k] for k in ('defined', 'exact', 'adjusted', 'soft', 'mismatched', 'percent', 'fluids')}
        res['temple_solid']['top'] = [[a, b, n] for (a, b), n in rs['pairs'].most_common(8)]
    rs = VB.compare(exp, live(exp))
    per.append({'name': s['name'], 'origin': s['origin'], 'size': s['size'], 'percent': round(rs['percent'], 2),
                'defined': rs['defined'], 'mismatched': rs['mismatched'], 'fluids': rs['fluids'],
                'top': [[a, b, n] for (a, b), n in rs['pairs'].most_common(3)]})
res['structures'] = per
res['structures_min'] = min(q['percent'] for q in per) if per else None
res['structures_below_98'] = [q for q in per if q['percent'] < 98]
out = sys.argv[3] if len(sys.argv) > 3 else 'verify.json'
json.dump(res, open(HERE + out, 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('all edits', round(res['all_edits']['percent'], 3), '% of', res['all_edits']['defined'], 'fluids', res['all_edits']['fluids'])
if 'temple_solid' in res:
    print('temple solid', round(res['temple_solid']['percent'], 3), '%')
print('structures', len(per), 'min', res['structures_min'], 'below 98:', [(q['name'], q['percent']) for q in res['structures_below_98']])
print('top mismatches', res['all_edits']['top'][:6])
