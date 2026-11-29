"""before_blocks.npz -> site.npz-like analysis (analysis.pkl): G = top natural ground y per column (ignoring plants,
leaves, logs), WTOP = top water y (or -1), BUILT = column holds a built (non-natural) block above G-3, TREE = log/leaf
above ground; + class png (analysis.png)"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from lq import *
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
import engine as E2
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A, y0, x0, z0 = D['arr'], int(D['y0']), int(D['x0']), int(D['z0'])
pal = [str(p) for p in D['pal']]
cat = np.array([E2.category(p) for p in pal], np.uint8)
C = cat[A]
NY, NZ, NX = A.shape
ys = np.arange(NY)[:, None, None]
gnd = C == E2.CAT_GROUND
G = np.where(gnd.any(0), np.where(gnd, ys, -1).max(0), -1) + y0
wat = C == E2.CAT_WATER
WTOP = np.where(wat.any(0), np.where(wat, ys, -1).max(0) + y0, -999)
blt = C == E2.CAT_BUILT
BUILT = (blt & (ys + y0 >= G[None] - 3)).any(0)
tree = (C == E2.CAT_LOG) | (C == E2.CAT_LEAF)
TREE = tree.any(0)
# built top (house heights)
BTOP = np.where(blt.any(0), np.where(blt, ys, -1).max(0) + y0, -999)
save_pkl(dict(G=G, WTOP=WTOP, BUILT=BUILT, TREE=TREE, BTOP=BTOP, x0=x0, z0=z0, y0=y0), 'analysis.pkl')
sc = 4
t = np.clip((G - 60) / 40, 0, 1)
img = np.stack([70 + 170 * t, 150 - 50 * t, 80 + 30 * (1 - t)], -1)
img[TREE] *= 0.75
img[BUILT] = (60, 30, 30)
img[WTOP > G] = (40, 80, 230)
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((NX * sc, NZ * sc), Image.NEAREST)
d = ImageDraw.Draw(im)
for x in range(x0 - x0 % 10 + 10, x0 + NX, 10):
    d.line([((x - x0) * sc, 0), ((x - x0) * sc, NZ * sc)], fill=(255, 255, 255) if x % 50 == 0 else (90, 90, 90))
    d.text(((x - x0) * sc + 1, 1), str(x % 1000), fill='yellow')
for z in range(z0 - z0 % 10 + 10, z0 + NZ, 10):
    d.line([(0, (z - z0) * sc), (NX * sc, (z - z0) * sc)], fill=(255, 255, 255) if z % 50 == 0 else (90, 90, 90))
    d.text((1, (z - z0) * sc + 1), str(z % 10000), fill='yellow')
for z in range(z0 - z0 % 10 + 5, z0 + NZ, 10):
    for x in range(x0 - x0 % 10 + 5, x0 + NX, 10):
        d.text(((x - x0) * sc - 4, (z - z0) * sc - 5), str(int(G[z - z0, x - x0])), fill=(255, 255, 255))
im.save(HERE + 'analysis.png')
print('ok', NX, NZ, 'water cols', int((WTOP > G).sum()), 'built cols', int(BUILT.sum()))
