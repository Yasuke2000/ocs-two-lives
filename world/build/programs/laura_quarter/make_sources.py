"""laura_quarter -> sources.json (local) and the SRC literal of world/build/programs/source_sync/laura_quarter.py:
the height.png / rugged.png patch over the quarter (4 x 4 mean of the graded surface's first air = top block + 1, from
plan.pkl's terrain T, which verify.py found 1:1 live; only pixels with a changed column, never a water.png pixel), the
build boxes (structure exclusion), the plaza marker point.     python world/build/programs/laura_quarter/make_sources.py"""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *
import numpy as np
import pngcodec
plan = load_pkl('plan.pkl')
a = load_pkl('analysis.pkl')
T, TE, x0, z0 = plan['T'], plan['TE'], plan['x0'], plan['z0']
G = a['G']
ch = (T != G) | (TE > -999)
X0R, Z0R, PXR = -7680, -6144, 4
w_, h_, wd, _ = pngcodec.read_png('pack/config/ttl/world/water.png')
WAT = np.array(wd).reshape(h_, w_)
zz, xx = np.nonzero(ch)
bx1, bz1, bx2, bz2 = xx.min() + x0, zz.min() + z0, xx.max() + x0, zz.max() + z0
i0, j0 = (bx1 - X0R) // PXR, (bz1 - Z0R) // PXR
i1, j1 = (bx2 - X0R) // PXR, (bz2 - Z0R) // PXR
H, R = [], []
for j in range(j0, j1 + 1):
    rh, rr = [], []
    for i in range(i0, i1 + 1):
        xa, za = X0R + PXR * i - x0, Z0R + PXR * j - z0
        c = ch[za:za + 4, xa:xa + 4]
        if not c.any() or WAT[j, i] > 0:
            rh.append(None); rr.append(None); continue
        fa = np.where(c, T[za:za + 4, xa:xa + 4], G[za:za + 4, xa:xa + 4]) + 1
        rh.append(round(float(fa.mean()), 2)); rr.append(0.1)
    H.append(rh); R.append(rr)
b = plan['boxes']
out = {'what': 'laura_quarter raster sources (make_sources.py from plan.pkl, 1:1 live)',
       'window': {'i0': int(i0), 'j0': int(j0), 'w': int(i1 - i0 + 1), 'h': int(j1 - j0 + 1)}, 'H': H, 'R': R,
       'boxes': {k: [int(v) for v in vv] for k, vv in b.items()},
       'marker': [1321, 71, 1309], 'changed_box': [int(bx1), int(bz1), int(bx2), int(bz2)]}
json.dump(out, open(HERE + 'sources.json', 'w'))
n = sum(1 for r in H for v in r if v is not None)
print('window', out['window'], 'px', n, 'changed box', out['changed_box'])
