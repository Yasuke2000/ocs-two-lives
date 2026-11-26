"""Live block capture of a box (undo reference + generator input). python readall3.py x1 z1 x2 z2 out.npz [ytop] [ybot]
-> uint16 [y, z, x] from y0 (= min terrain - 14, or ybot) to ytop (cells above the live max are air, not read)"""
import sys, os
import numpy as np
from lv3 import *

x1, z1, x2, z2 = [int(v) for v in sys.argv[1:5]]
out = sys.argv[5]
YTOP = int(sys.argv[6]) if len(sys.argv) > 6 else 300
YBOT = int(sys.argv[7]) if len(sys.argv) > 7 else 999
hm = load_pkl('site.pkl')
H, HW = hm['h'], hm['hw']


def sub(a, xa, za, xb, zb):
    return a[za - hm['z0']:zb - hm['z0'] + 1, xa - hm['x0']:xb - hm['x0'] + 1]


y0 = min(int(sub(H, x1, z1, x2, z2).min()) - 14, YBOT)
pal, idx = ['minecraft:stone', 'minecraft:air'], {'minecraft:stone': 0, 'minecraft:air': 1}
arr = np.ones((YTOP - y0 + 1, z2 - z1 + 1, x2 - x1 + 1), np.uint16)
T = 64
n = 0
for tz in range(z1, z2 + 1, T):
    for tx in range(x1, x2 + 1, T):
        ex, ez = min(tx + T - 1, x2), min(tz + T - 1, z2)
        ya = max(y0, min(int(sub(H, tx, tz, ex, ez).min()) - 14, YBOT))
        yb = YTOP if os.environ.get("FULL") else min(YTOP, int(sub(HW, tx, tz, ex, ez).max()) + 3)
        arr[:ya - y0, tz - z1:ez - z1 + 1, tx - x1:ex - x1 + 1] = 0
        for ys in range(ya, yb + 1, 64):
            ye = min(ys + 63, yb)
            d = B().get("region", dim="minecraft:overworld", x1=tx, y1=ys, z1=tz, x2=ex, y2=ye, z2=ez, mode="blocks", load="true")
            m = []
            for p in d['palette']:
                if p not in idx:
                    idx[p] = len(pal); pal.append(p)
                m.append(idx[p])
            m = np.array(m + [0], np.uint16)
            flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
            w, l = ex - tx + 1, ez - tz + 1
            arr[ys - y0:ye - y0 + 1, tz - z1:ez - z1 + 1, tx - x1:ex - x1 + 1] = m[flat].reshape(ye - ys + 1, l, w)
            n += 1
np.savez_compressed(HERE + out, arr=arr, y0=y0, x0=x1, z0=z1, pal=np.array(pal, dtype=object))
print('read', arr.shape, 'y0', y0, 'requests', n, 'palette', len(pal))
