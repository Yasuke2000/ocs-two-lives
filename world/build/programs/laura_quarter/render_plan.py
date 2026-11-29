"""renders of the planned volume (vol_after.npy) or a capture: top view (grid 10) + perspectives.
python render_plan.py [vol_after.npy|after_blocks.npz] tag"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v3')
from lq import *
import view
src = sys.argv[1] if len(sys.argv) > 1 else 'vol_after.npy'
tag = sys.argv[2] if len(sys.argv) > 2 else 'a'
SC = 'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/'
if src.endswith('.npy'):
    A = np.load(HERE + src); m = json.load(open(HERE + 'vol_after_pal.json')); pal, y0, x0, z0 = m['pal'], m['y0'], m['x0'], m['z0']
else:
    D = np.load(HERE + src, allow_pickle=True); A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), [str(p) for p in D['pal']]
cols = np.array([view.colour(p) or (0, 0, 0) for p in pal], float)
isair = np.array([view.colour(p) is None for p in pal])
NY, NZ, NX = A.shape
mode = sys.argv[3] if len(sys.argv) > 3 else 'all'
if mode in ('all', 'top'):
    ys = np.arange(NY)[:, None, None]
    solid = ~isair[A]
    top = np.where(solid.any(0), np.where(solid, ys, -1).max(0), 0)
    zi, xi = np.mgrid[0:NZ, 0:NX]
    img = cols[A[top, zi, xi]]
    H = top.astype(float)
    gz, gx = np.gradient(H)
    img *= np.clip(0.9 + 0.06 * (-gx - gz), 0.4, 1.3)[..., None]
    img *= (0.6 + 0.4 * np.clip((H + y0 - 55) / 50, 0, 1))[..., None]
    sc = 5
    box = [int(v) for v in sys.argv[4:8]] if len(sys.argv) > 7 else [1296, 1290, 1350, 1462]
    bx1, bz1, bx2, bz2 = box
    img = img[bz1 - z0:bz2 - z0 + 1, bx1 - x0:bx2 - x0 + 1]
    h, w = img.shape[:2]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w * sc, h * sc), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for x in range(bx1 - bx1 % 10 + 10, bx2 + 1, 10):
        d.line([((x - bx1) * sc, 0), ((x - bx1) * sc, h * sc)], fill=(90, 90, 90)); d.text(((x - bx1) * sc + 2, 2), str(x), fill='yellow')
    for z in range(bz1 - bz1 % 10 + 10, bz2 + 1, 10):
        d.line([(0, (z - bz1) * sc), (w * sc, (z - bz1) * sc)], fill=(90, 90, 90)); d.text((2, (z - bz1) * sc + 2), str(z), fill='yellow')
    im.save(SC + f'lq_top_{tag}.png'); print(SC + f'lq_top_{tag}.png')
if mode in ('all', 'persp'):
    V = dict(arr=A, pal=pal, x0=x0, y0=y0, z0=z0)
    views = {'ne': ((1372, 112, 1286), -2.35, -0.32), 'sw': ((1268, 112, 1478), 0.6, -0.3),
             'w': ((1262, 104, 1405), 1.5708, -0.25), 'n': ((1340, 118, 1228), 3.14159, -0.3),
             'arena': ((1300, 96, 1384), 2.45, -0.4), 'plaza': ((1350, 88, 1296), -2.2, -0.35)}
    sel = sys.argv[4:] if mode == 'persp' and len(sys.argv) > 4 else list(views)
    for k in sel:
        cam, yaw, pitch = views[k]
        out = SC + f'lq_{k}_{tag}.png'
        view.persp(V, out, cam, yaw=yaw, pitch=pitch, fov=1.2, W=900, H=560, maxd=300)
        print(out)
