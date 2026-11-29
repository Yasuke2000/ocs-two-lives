"""floating check on the live capture (method of review/scan.py): 26-connected flood over every solid block from the
natural ground; built cells (non-natural, not plants) the flood does not reach are floating. Also buried/blocked doors.
python world/build/programs/lubelius_v2/floating.py after_blocks.npz y1 y2"""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2'); sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import *
import numpy as np
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_BUILT, CAT_GROUND, CAT_VINE
D = np.load(HERE + sys.argv[1], allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
y1, y2 = int(sys.argv[2]), int(sys.argv[3])
cat = np.array([category(s) for s in pal]); C3 = cat[A[y1 - y0:y2 - y0 + 1]]
solid = ~np.isin(C3, [CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT])
R = (C3 == CAT_GROUND)
R[0] |= solid[0]
R &= solid
while True:
    N = R.copy()
    for dy in (-1, 0, 1):
        a = np.roll(R, dy, 0)
        if dy == 1: a[0] = False
        if dy == -1: a[-1] = False
        for dz in (-1, 0, 1):
            b = np.roll(a, dz, 1)
            if dz == 1: b[:, 0] = False
            if dz == -1: b[:, -1] = False
            for dx in (-1, 0, 1):
                c = np.roll(b, dx, 2)
                if dx == 1: c[:, :, 0] = False
                if dx == -1: c[:, :, -1] = False
                N |= c
    N &= solid
    if (N == R).all():
        break
    R = N
fl = solid & ~R & (C3 == CAT_BUILT)
ys, zs, xs = np.nonzero(fl)
out = dict(floating_built=int(fl.sum()), sample=[[int(x + x0), int(y + y1), int(z + z0), pal[A[y + y1 - y0, z, x]]] for y, z, x in list(zip(ys, zs, xs))[:20]])
print(json.dumps(out)[:1500])
json.dump(out, open(HERE + 'floating.json', 'w'), indent=1)
