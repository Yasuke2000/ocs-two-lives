"""exposed lava (a lava cell with air / water beside or above it) in a capture, inside a box: python lava_check.py npz x1 z1 x2 z2"""
import sys
import numpy as np
from lv import *
D = np.load(HERE + sys.argv[1], allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
x1, z1, x2, z2 = [int(v) for v in sys.argv[2:6]]
isl = np.array([p.startswith('minecraft:lava') for p in pal]); isa = np.array([p.split('[')[0] in ('minecraft:air', 'minecraft:cave_air') or p.startswith('minecraft:water') for p in pal])
L = isl[A]; O = isa[A]
nb = np.zeros_like(O)
nb[:-1] |= O[1:]; nb[:, 1:] |= O[:, :-1]; nb[:, :-1] |= O[:, 1:]; nb[:, :, 1:] |= O[:, :, :-1]; nb[:, :, :-1] |= O[:, :, 1:]
ex = L & nb
ex[:, :z1 - z0, :] = False; ex[:, z2 - z0 + 1:, :] = False; ex[:, :, :x1 - x0] = False; ex[:, :, x2 - x0 + 1:] = False
ymin = int(sys.argv[6]) if len(sys.argv) > 6 else -999
ex[:max(ymin - y0, 0)] = False
ys, zs, xs = np.nonzero(ex)
print('lava', int(L.sum()), 'exposed in box', len(ys), [(int(x + x0), int(y + y0), int(z + z0)) for y, z, x in list(zip(ys, zs, xs))[:8]])
