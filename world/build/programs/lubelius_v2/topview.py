"""top view of the world surface blocks from survey.pkl: python topview.py x1 z1 x2 z2 out.png [scale]"""
import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import *
import numpy as np, hashlib
from PIL import Image
x1, z1, x2, z2 = map(int, sys.argv[1:5]); out = sys.argv[5]; sc = int(sys.argv[6]) if len(sys.argv) > 6 else 2
D = load_pkl(sys.argv[7] if len(sys.argv) > 7 else 'survey.pkl'); Wd = D['W']; T = D['T']
x0, z0 = Wd['x0'], Wd['z0']
b = Wd['b'][z1 - z0:z2 - z0 + 1, x1 - x0:x2 - x0 + 1]; h = Wd['h'][z1 - z0:z2 - z0 + 1, x1 - x0:x2 - x0 + 1]
KEY = [('water', (40, 80, 200)), ('grass_block', (90, 150, 60)), ('leaves', (40, 100, 40)), ('log', (100, 70, 40)), ('dirt_path', (170, 140, 90)),
       ('calcite', (240, 240, 240)), ('quartz', (250, 250, 245)), ('white', (235, 235, 235)), ('gold', (240, 200, 40)), ('terracotta', (200, 110, 70)),
       ('brick', (170, 80, 60)), ('slate', (70, 70, 80)), ('deepslate', (70, 70, 80)), ('stone_brick', (140, 140, 140)), ('andesite', (130, 130, 130)),
       ('cobble', (120, 120, 120)), ('stone', (125, 125, 125)), ('sand', (220, 210, 150)), ('farmland', (120, 80, 40)), ('wheat', (210, 190, 60)),
       ('blue', (60, 90, 200)), ('lantern', (255, 220, 120)), ('planks', (160, 120, 70)), ('gravel', (150, 140, 130)), ('dirt', (130, 95, 60))]
img = np.zeros(b.shape + (3,), np.uint8)
for (zi, xi), s in np.ndenumerate(b):
    s = s or ''
    col = None
    for k, c in KEY:
        if k in s:
            col = c; break
    if col is None:
        hh = hashlib.md5(s.encode()).digest(); col = (hh[0], hh[1], hh[2])
    img[zi, xi] = col
shade = np.clip(0.8 + 0.04 * (np.gradient(h.astype(float), axis=1) - np.gradient(h.astype(float), axis=0)), 0.5, 1.2)
img = np.clip(img * shade[..., None], 0, 255).astype(np.uint8)
im = Image.fromarray(img).resize((b.shape[1] * sc, b.shape[0] * sc), Image.NEAREST)
im.save(HERE + out)
print('saved', out, b.shape)
