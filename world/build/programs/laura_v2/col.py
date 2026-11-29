import sys
import numpy as np
from lv import *
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A, y0, x0, z0, P = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), D['pal']
x, z, ya, yb = [int(v) for v in sys.argv[1:5]]
prev = None
for y in range(yb, ya - 1, -1):
    s = P[A[y - y0, z - z0, x - x0]].replace('minecraft:', '')
    if s != prev:
        print(y, s[:60]); prev = s
