"""1:1 check after placement (tools/verify_build.py compare engine on the live capture after3.npz): every edited cell,
and per structure (palace, tower, each house). python verify3.py -> verify3.json"""
import sys, json
import numpy as np
from lv3 import *
sys.path.insert(0, 'C:/ttl/r2-src/tools')
import verify_build as VB

plan = load_pkl('plan3.pkl')
D = np.load(HERE + 'after3.npz', allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(p) for p in D['pal']]


def live(cells):
    out = {}
    for (x, y, z) in cells:
        yi, zi, xi = y - y0, z - z0, x - x0
        if 0 <= yi < A.shape[0] and 0 <= zi < A.shape[1] and 0 <= xi < A.shape[2]:
            out[(x, y, z)] = pal[A[yi, zi, xi]]
    return out


def ne(s):
    return s.split('{')[0]


res = {}
E = {k: ne(v) for k, v in plan['edits'].items()}
r = VB.compare(E, live(E))
res['all_edits'] = {k: r[k] for k in ('defined', 'exact', 'adjusted', 'soft', 'mismatched', 'percent', 'fluids')}
res['all_edits']['top'] = [[a, b, n] for (a, b), n in r['pairs'].most_common(10)]
per = []
for s in plan['structs']:
    exp = {k: ne(v) for k, v in s['cells'].items() if k in plan['edits'] or not v.endswith(':air')}
    rs = VB.compare(exp, live(exp))
    per.append({'name': s['name'], 'origin': s['origin'], 'percent': round(rs['percent'], 2), 'defined': rs['defined'],
                'mismatched': rs['mismatched'], 'top': [[a, b, n] for (a, b), n in rs['pairs'].most_common(3)]})
res['structures'] = per
res['structures_min'] = min(q['percent'] for q in per)
json.dump(res, open(HERE + 'verify3.json', 'w'), indent=1)
print('all edits', round(res['all_edits']['percent'], 3), '% of', res['all_edits']['defined'], 'fluids', res['all_edits']['fluids'])
print('structures', len(per), 'min', res['structures_min'], [(q['name'], q['percent']) for q in per if q['percent'] < 99.5])
print('top mismatches', res['all_edits']['top'][:6])
