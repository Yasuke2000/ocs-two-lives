"""sacred_mountain_v2 -> sources.json for world/build/programs/source_sync/sacred_mountain_v2.py (local, like
lubelius_v2/sources.json): the height.png / rugged.png patch over the mountain box (the live terrain after the build:
first air above the ground, 4 x 4 mean per pixel; water pixels left alone), the stair centre line, the build boxes,
the summit site plate. Reads plan.pkl (gen.py; its terrain is the live terrain: verify.py 1:1 100 %) and site.pkl.      python world/build/programs/sacred_mountain_v2/make_sources.py"""
import sys, os, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2'); sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from engine import category, CAT_GROUND, CAT_BUILT
import terrain as TD

plan = load_pkl('plan.pkl')
S = load_pkl('site.pkl')
x0, z0 = plan['x0'], plan['z0']
Hn = plan['Hn'].astype(float)                       # designed first air (terrain + bench), temple plateau = 264
ch = plan['changed']
WS = S['WS']
G = S['G']
land_old = np.where(WS > -999, -999, G + 1).astype(float)   # first air above the old ground (water columns: none)
Hl = np.where(ch, Hn, land_old)
src = 'plan'
# pixel window: the capture box minus 6 blocks, aligned to the 4-block raster
X0R, Z0R, PXR = -7680, -6144, 4
bx1, bz1, bx2, bz2 = x0 + 6, z0 + 6, x0 + Hn.shape[1] - 7, z0 + Hn.shape[0] - 7
i0, j0 = (bx1 - X0R + 3) // PXR, (bz1 - Z0R + 3) // PXR
i1, j1 = (bx2 - X0R - 3) // PXR, (bz2 - Z0R - 3) // PXR
i1 = min(i1, (TD.EAST_LIMIT - X0R) // PXR - 1)          # never past the east limit (trail, city)
Hpx, Rpx = [], []
for j in range(j0, j1 + 1):
    rowh, rowr = [], []
    for i in range(i0, i1 + 1):
        xa, za = X0R + PXR * i - x0, Z0R + PXR * j - z0
        blk = Hl[za:za + 4, xa:xa + 4]
        c = ch[za:za + 4, xa:xa + 4]
        if (blk <= -999).any():
            rowh.append(None); rowr.append(None); continue
        rowh.append(round(float(blk.mean()), 2))
        rowr.append(0.1 if c.any() else None)
    Hpx.append(rowh); Rpx.append(rowr)
path = plan['path']
rc_boxes = []
xs = [p[0] for p in path]; zs = [p[2] for p in path]
lo = plan['lodge']
out = {
    'what': 'sacred_mountain_v2 raster sources (make_sources.py, ' + src + ')',
    'height_window': {'i0': i0, 'j0': j0, 'w': i1 - i0 + 1, 'h': j1 - j0 + 1, 'H': Hpx},
    'rugged_window': {'i0': i0, 'j0': j0, 'w': i1 - i0 + 1, 'h': j1 - j0 + 1, 'R': Rpx},
    'stair': [[p[0], p[2], p[1] + 1] for p in path],           # x, z, walk y (feet)
    'boxes': {
        'temple': [[-4402, 255, -903], [-4346, 306, -861]],
        'stair': [[min(xs) - 2, min(p[1] for p in path) - 1, min(zs) - 2], [max(xs) + 2, max(p[1] for p in path) + 5, max(zs) + 2]],
        'lodge': [[lo['box'][0], lo['floor'], lo['box'][1]], [lo['box'][2], lo['floor'] + 11, lo['box'][3]]],
    },
    'site': {'centre': [TD.CX, TD.CZ], 'radius': 20, 'ground': TD.Y_TOP, 'fade': 8},
    'summit': {'plateau_first_air': TD.Y_TOP, 'rect': [TD.CX - TD.HX, TD.CZ - TD.HZ, TD.CX + TD.HX, TD.CZ + TD.HZ]},
    'trail_end': [-4213, -857, 113],
    'east_limit': TD.EAST_LIMIT,
}
json.dump(out, open(HERE + 'sources.json', 'w'), default=lambda o: o.item())
n = sum(1 for r in Hpx for v in r if v is not None)
print('sources.json from', src, 'height px', n, 'window', i0, j0, i1 - i0 + 1, j1 - j0 + 1,
      'summit px H', Hpx[(-882 - Z0R) // 4 - j0][(-4374 - X0R) // 4 - i0])
