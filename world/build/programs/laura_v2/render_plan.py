"""plan render: top view of plan.pkl (heights after grading + structure footprints + streets)"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from lv import *

p = load_pkl('plan.pkl')
T, G = p['T'].astype(float), p['G'].astype(float)
x0, z0 = p['x0'], p['z0']
L, W = T.shape
xa, za, xb, zb = [int(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else (x0, z0, x0 + W - 1, z0 + L - 1)
sc = int(sys.argv[6]) if len(sys.argv) > 6 else 2
gy, gx = np.gradient(T)
shade = np.clip(0.75 + 0.08 * (-gx - gy), 0.35, 1.2)
t = np.clip((T - 60) / 130, 0, 1)
img = np.stack([90 + 120 * t, 150 - 20 * t, 70 + 60 * t], -1) * shade[..., None]
band = (np.floor(T / 5) != np.floor(np.roll(T, 1, 1) / 5)) | (np.floor(T / 5) != np.floor(np.roll(T, 1, 0) / 5))
img[band] *= 0.75
cut = (T < G); fill = T > G
img[cut] = img[cut] * 0.8 + np.array([60, 0, 60]) * 0.2
img[fill] = img[fill] * 0.8 + np.array([0, 0, 80]) * 0.2
# top block of edits per column
top = {}
for (x, y, z), s in p['edits'].items():
    if s.endswith('air'):
        continue
    if y >= top.get((x, z), (-999, ''))[0]:
        top[(x, z)] = (y, s)
COL = [('water', (40, 90, 200)), ('dirt_path', (225, 205, 145)), ('coarse_dirt', (170, 130, 90)), ('gravel', (150, 150, 150)),
       ('cobble', (120, 120, 120)), ('andesite', (140, 140, 140)), ('stone_brick', (110, 110, 115)), ('leaves', (40, 120, 40)),
       ('farmland', (120, 80, 40)), ('wheat', (220, 200, 60)), ('carrot', (200, 150, 40)), ('potato', (180, 160, 60)),
       ('beetroot', (160, 60, 60)), ('quartz', (235, 230, 220)), ('brick', (170, 80, 60)), ('terracotta', (180, 100, 70)),
       ('sandstone', (215, 200, 150)), ('copper', (80, 160, 140)), ('fence', (140, 110, 60)), ('lantern', (255, 220, 80)),
       ('packed_mud', (150, 110, 80)), ('grass_block', None), ('dirt', None)]
for (x, z), (y, s) in top.items():
    zi, xi = z - z0, x - x0
    if not (0 <= zi < L and 0 <= xi < W):
        continue
    nm = s.split('[')[0]
    for k, c in COL:
        if k in nm:
            if c:
                img[zi, xi] = c
            break
    else:
        img[zi, xi] = (190, 60, 60)
rl = p.get('road_lock')
if rl is not None:
    img[rl & ~np.isin(np.arange(1), [1])[0]] = (225, 205, 145)
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).crop((xa - x0, za - z0, xb - x0 + 1, zb - z0 + 1))
im = im.resize((im.width * sc, im.height * sc), Image.NEAREST)
d = ImageDraw.Draw(im)
for q in p['placed']:
    ox, oy, oz = q['origin']; w, h, l = q['size']
    d.rectangle([(ox - xa) * sc, (oz - za) * sc, (ox + w - xa) * sc, (oz + l - za) * sc], outline='yellow')
for gx_ in range((xa // 50 + 1) * 50, xb, 50):
    d.text(((gx_ - xa) * sc + 2, 2), str(gx_), fill='white')
for gz_ in range((za // 50 + 1) * 50, zb, 50):
    d.text((2, (gz_ - za) * sc + 2), str(gz_), fill='white')
im.save(sys.argv[1])
print(sys.argv[1])
