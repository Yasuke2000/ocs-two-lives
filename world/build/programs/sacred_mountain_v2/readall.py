"""Read every block of the package area before any write (undo/reference snapshot; the bridge also snapshots each job).
python world/build/programs/sacred_mountain_v2/readall.py x1 z1 x2 z2 out.npz [ytop] [survey pkl] -> uint16 [y, z, x] from y0 + palette"""
import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
import numpy as np
x1, z1, x2, z2 = [int(v) for v in sys.argv[1:5]]
out = sys.argv[5]
YTOP = int(sys.argv[6]) if len(sys.argv) > 6 else 140
D = load_pkl(sys.argv[7] if len(sys.argv) > 7 else 'survey.pkl'); H, HW, hx0, hz0 = D['T']['h'], D['W']['h'], D['T']['x0'], D['T']['z0']
def sub(a, xa, za, xb, zb):
    return a[za - hz0:zb - hz0 + 1, xa - hx0:xb - hx0 + 1]
y0 = int(sub(H, x1, z1, x2, z2).min()) - 10
y1 = max(int(sub(HW, x1, z1, x2, z2).max()) + 2, YTOP)
pal, idx = ['minecraft:stone', 'minecraft:air'], {'minecraft:stone': 0, 'minecraft:air': 1}
arr = np.ones((y1 - y0 + 1, z2 - z1 + 1, x2 - x1 + 1), np.uint16)
T = 64
for tz in range(z1, z2 + 1, T):
    for tx in range(x1, x2 + 1, T):
        ex, ez = min(tx + T - 1, x2), min(tz + T - 1, z2)
        ya = int(sub(H, tx, tz, ex, ez).min()) - 10
        yb = max(int(sub(HW, tx, tz, ex, ez).max()) + 2, min(YTOP, y1))
        arr[:max(ya - y0, 0), tz - z1:ez - z1 + 1, tx - x1:ex - x1 + 1] = 0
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
