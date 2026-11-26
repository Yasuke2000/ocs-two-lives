"""design / live checks on a block array: floating cells (26-connected flood fill from the ground through every
non-air block, fluids excluded), water cells with an open side (flood risk), doors with both sides blocked.
python check3.py design            (W3.npy from gen3.py)
python check3.py live after3.npz   (capture after the jobs)"""
import sys, json
import numpy as np
from lv3 import *
from base3 import World
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
import engine as E2

mode = sys.argv[1]
w = World()
if mode == 'design':
    A = np.load(HERE + 'W3.npy'); pal = json.load(open(HERE + 'W3_pal.json'))
else:
    D = np.load(HERE + sys.argv[2], allow_pickle=True)
    A = D['arr']; pal = [str(p) for p in D['pal']]
    assert int(D['y0']) == w.Y0 and int(D['x0']) == w.X0 and int(D['z0']) == w.Z0
plan = load_pkl('plan3.pkl')
ks = np.array(list(plan['edits'].keys()))
x1, y1, z1 = ks.min(0) - 2; x2, y2, z2 = ks.max(0) + 2
X0, Y0, Z0 = w.X0, w.Y0, w.Z0
cat = np.array([E2.category(s) for s in pal], np.uint8)
C = cat[A]
solid = (C != E2.CAT_AIR) & (C != E2.CAT_WATER) & (C != E2.CAT_LAVA)
reach = np.zeros_like(solid)
reach[0] = solid[0]
# seed: everything solid in the bottom 6 layers counts as ground
reach[:6] = solid[:6]
it = 0
while True:
    it += 1
    g = reach.copy()
    g[1:] |= reach[:-1]; g[:-1] |= reach[1:]
    h = g.copy()
    h[:, 1:] |= g[:, :-1]; h[:, :-1] |= g[:, 1:]
    k = h.copy()
    k[:, :, 1:] |= h[:, :, :-1]; k[:, :, :-1] |= h[:, :, 1:]
    new = k & solid
    if (new == reach).all() or it > 900:
        break
    reach = new
flo = solid & ~reach
fl = np.argwhere(flo)
fl = [(int(x) + X0, int(y) + Y0, int(z) + Z0) for y, z, x in fl]
fl_edit = [p for p in fl if x1 <= p[0] <= x2 and z1 <= p[2] <= z2]
from collections import Counter
LV = w.LIVE; Cl = cat_l = None
lpal = w.pal
fl_edit = [p for p in fl_edit if p in plan['edits'] or any((p[0] + a, p[1] + b, p[2] + c) in plan['edits'] for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1))]
print('floating cells', len(fl), 'in the edit box', len(fl_edit), Counter(pal[A[p[1] - Y0, p[2] - Z0, p[0] - X0]].split('[')[0] for p in fl_edit).most_common(8))
# water with an open side (horizontal or below) = would flow when updated; the fall column is falling water by design
wat = np.argwhere(C == E2.CAT_WATER)
open_ = []
for (y, z, x) in wat:
    s = pal[A[y, z, x]]
    if 'level=8' in s or 'level=1' in s:
        continue
    for dy, dz, dx in ((-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        yy, zz, xx = y + dy, z + dz, x + dx
        if 0 <= yy < A.shape[0] and 0 <= zz < A.shape[1] and 0 <= xx < A.shape[2] and C[yy, zz, xx] == E2.CAT_AIR:
            p = (int(x) + X0, int(y) + Y0, int(z) + Z0)
            q = (p[0] + dx, p[1] + dy, p[2] + dz)
            if x1 <= p[0] <= x2 and z1 <= p[2] <= z2 and (p in plan['edits'] or q in plan['edits']):
                open_.append((p, (dx, dy, dz)))
            break
print('water cells with an open side', len(open_), open_[:12])
# doors
doors = []
for (x, y, z), s in plan['edits'].items():
    if s.split('[')[0].endswith('_door') and 'half=lower' in s:
        ok = False
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a = C[y - Y0, z + dz - Z0, x + dx - X0]; b = C[y + 1 - Y0, z + dz - Z0, x + dx - X0]
            if a in (E2.CAT_AIR, E2.CAT_PLANT) and b in (E2.CAT_AIR, E2.CAT_PLANT):
                ok = True
        doors.append(((x, y, z), ok))
print('doors', len(doors), 'blocked', [d for d, ok in doors if not ok])
json.dump(dict(floating=fl_edit[:2000], n_floating=len(fl_edit), open_water=open_[:500], n_open_water=len(open_),
               doors=len(doors), doors_blocked=[d for d, ok in doors if not ok]), open(HERE + f'check_{mode}.json', 'w'))
