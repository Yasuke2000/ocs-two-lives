"""elmine_world_tree (copy of laura_v2/readall.py). Read every block of the package area before any write (kept for undo/reference; the bridge also snapshots each job).
python readall.py x1 z1 x2 z2 out.npz  -> uint16 index array [y, z, x] from y0 + palette of full block states"""
import sys, json
import numpy as np
from lv import *

x1, z1, x2, z2 = [int(v) for v in sys.argv[1:5]]
out = sys.argv[5]
YTOP = int(sys.argv[6]) if len(sys.argv) > 6 else -999
YBOT = int(sys.argv[7]) if len(sys.argv) > 7 else 999      # and at least down to this y   # read at least up to this y (builds taller than the old surface)
hm = load_pkl('before_site.pkl')
H, HW = hm['h'], hm['hw']
def sub(a, xa, za, xb, zb):
    return a[za - hm['z0']:zb - hm['z0'] + 1, xa - hm['x0']:xb - hm['x0'] + 1]
y0 = min(int(sub(H, x1, z1, x2, z2).min()) - 12, YBOT)
y1 = max(int(sub(HW, x1, z1, x2, z2).max()) + 2, YTOP)
pal, idx = ['minecraft:stone', 'minecraft:air'], {'minecraft:stone': 0, 'minecraft:air': 1}
arr = np.zeros((y1 - y0 + 1, z2 - z1 + 1, x2 - x1 + 1), np.uint16)
T = 64
for tz in range(z1, z2 + 1, T):
    for tx in range(x1, x2 + 1, T):
        ex, ez = min(tx + T - 1, x2), min(tz + T - 1, z2)
        ya = max(y0, min(int(sub(H, tx, tz, ex, ez).min()) - 12, YBOT))
        yb = min(y1, max(int(sub(HW, tx, tz, ex, ez).max()) + 2, YTOP))
        arr[yb + 1 - y0:, tz - z1:ez - z1 + 1, tx - x1:ex - x1 + 1] = 1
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
np.savez_compressed(HERE + out, arr=arr, y0=y0, x0=x1, z0=z1, pal=np.array(pal, dtype=object))
print('read', arr.shape, 'y', y0, y1, 'palette', len(pal))
