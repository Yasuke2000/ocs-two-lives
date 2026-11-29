"""Floating cells caused by this build: flood fill on the wide live capture (after) and on the same capture with every
cell of this package put back to its pre-build state (before); report after minus before.
python float_diff.py after_wide.npz"""
import sys, json, pickle
import numpy as np
from lv import *
L = np.load(HERE + sys.argv[1], allow_pickle=True)
A, Y0, X0, Z0, pal = L['arr'].astype(np.int32), int(L['y0']), int(L['x0']), int(L['z0']), [str(s) for s in L['pal']]
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
B0, by0, bx0, bz0, bpal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(s) for s in D['pal']]
E = pickle.load(open(HERE + 'plan.pkl', 'rb'))['edits']
IDX = {s: i for i, s in enumerate(pal)}
Bf = A.copy()
for (x, y, z) in E:
    s = bpal[B0[y - by0, z - bz0, x - bx0]]
    if s not in IDX:
        IDX[s] = len(pal); pal.append(s)
    Bf[y - Y0, z - Z0, x - X0] = IDX[s]
NONSOLID = {'air', 'cave_air', 'void_air', 'water', 'lava', 'bubble_column', 'light', 'structure_void'}


def floating(Arr):
    base = [s.split('[')[0].split(':')[-1] for s in pal]
    solid = np.array([b not in NONSOLID for b in base])[Arr]
    g = np.zeros_like(solid)
    g[0] = solid[0]; g[:, 0] |= solid[:, 0]; g[:, -1] |= solid[:, -1]; g[:, :, 0] |= solid[:, :, 0]; g[:, :, -1] |= solid[:, :, -1]
    while True:
        n = g.copy()
        n[1:] |= g[:-1]; n[:-1] |= g[1:]
        m = n.copy(); n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]
        m = n.copy(); n[:, :, 1:] |= m[:, :, :-1]; n[:, :, :-1] |= m[:, :, 1:]
        n &= solid
        if (n == g).all():
            break
        g = n
    return solid & ~g


fa, fb = floating(A), floating(Bf)
new = fa & ~fb
pts = [(int(i + X0), int(k + Y0), int(j + Z0), pal[A[k, j, i]].split('[')[0]) for k, j, i in zip(*np.nonzero(new))]
print('floating after', int(fa.sum()), 'before (pre-existing)', int(fb.sum()), 'new by this build', len(pts), pts[:12])
json.dump({'after': int(fa.sum()), 'pre_existing': int(fb.sum()), 'new': len(pts), 'new_cells': pts},
          open(HERE + 'float_diff.json', 'w'), indent=0)
