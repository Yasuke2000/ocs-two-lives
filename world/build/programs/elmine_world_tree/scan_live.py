"""Floating + door scan on a live capture (method of world/build/review/scan.py: 26-connected ground flood fill seeded at
the box floor and sides; doors need one free side).  python scan_live.py after_blocks.npz"""
import sys, json
import numpy as np
from lv import *
L = np.load(HERE + sys.argv[1], allow_pickle=True)
A, Y0, X0, Z0, pal = L['arr'], int(L['y0']), int(L['x0']), int(L['z0']), [str(s) for s in L['pal']]
NONSOLID = {'air', 'cave_air', 'void_air', 'water', 'lava', 'bubble_column', 'light', 'structure_void'}
base = [s.split('[')[0].split(':')[-1] for s in pal]
solid = np.array([b not in NONSOLID for b in base])[A]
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
fl = solid & ~g
pts = [(int(i + X0), int(k + Y0), int(j + Z0), base[A[k, j, i]]) for k, j, i in zip(*np.nonzero(fl))]
print('floating cells', len(pts), pts[:10])
# doors
PASS = ('air', 'short_grass', 'carpet', 'vine', 'door', 'flower', 'daisy', 'bluet', 'cornflower', 'lily_of', 'tall_grass',
        'fern', 'poppy', 'dandelion', 'torch', 'sign', 'button', 'peony', 'lilac', 'rose_bush', 'light', 'tulip')
FAC = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}
def at(x, y, z):
    return base[A[y - Y0, z - Z0, x - X0]]
bad, nd = [], 0
for q, s in enumerate(pal):
    if not base[q].endswith('_door') or 'half=lower' not in s:
        continue
    f = s.split('facing=')[1].split(',')[0].rstrip(']')
    for k, j, i in zip(*np.nonzero(A == q)):
        x, y, z = int(i + X0), int(k + Y0), int(j + Z0)
        nd += 1
        free = 0
        for sg in (1, -1):
            cx, cz = x + FAC[f][0] * sg, z + FAC[f][1] * sg
            if any(p in at(cx, y, cz) for p in PASS) and any(p in at(cx, y + 1, cz) for p in PASS):
                free += 1
        if free == 0:
            bad.append((x, y, z))
print('doors', nd, 'blocked both sides', bad)
json.dump({'floating': len(pts), 'floating_cells': pts[:200], 'doors': nd, 'doors_blocked': bad},
          open(HERE + 'scan_live.json', 'w'), indent=1)
