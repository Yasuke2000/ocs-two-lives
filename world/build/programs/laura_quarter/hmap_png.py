"""site.pkl -> height-coloured map with contours every 4 and labels; non-natural surface blocks dark. python hmap_png.py x1 z1 x2 z2 out sc"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from lq import *
x1, z1, x2, z2 = [int(v) for v in sys.argv[1:5]]
out = sys.argv[5]; sc = int(sys.argv[6]) if len(sys.argv) > 6 else 3
hm = load_pkl('site.pkl')
sl = (slice(z1 - hm['z0'], z2 - hm['z0'] + 1), slice(x1 - hm['x0'], x2 - hm['x0'] + 1))
T = hm['h'][sl].astype(float); Bk = hm['bw'][sl]; Hw = hm['hw'][sl]
t = np.clip((T - 60) / 50, 0, 1)
img = np.stack([60 + 195 * t, 160 - 60 * t, 80 + 40 * (1 - t)], -1)
nat = ('grass_block', 'dirt', 'sand', 'stone', 'gravel', 'coarse_dirt', 'leaves', 'water', 'short_grass', 'tall_grass', 'podzol', 'andesite', 'granite', 'diorite', 'moss', 'flower', 'tulip', 'poppy', 'dandelion', 'fern', 'bush', 'azure', 'oxeye', 'cornflower', 'allium', 'orchid', 'lilac', 'peony', 'rose', 'tuff', 'calcite', 'clay', 'snow', 'log')
built = np.array([[not any(k in (b or '') for k in nat) for b in row] for row in Bk])
water = np.array([['water' in (b or '') for b in row] for row in Bk])
img[built] = img[built] * 0.35
img[water] = (40, 80, 230)
q = np.floor(T / 4)
edge = np.zeros_like(built)
edge[:-1] |= q[:-1] != q[1:]; edge[:, :-1] |= q[:, :-1] != q[:, 1:]
img[edge & ~water] *= 0.6
h, w = T.shape
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w * sc, h * sc), Image.NEAREST)
d = ImageDraw.Draw(im)
for x in range((x1 // 10 + 1) * 10, x2 + 1, 10):
    if x % 50 == 0:
        d.line([((x - x1) * sc, 0), ((x - x1) * sc, h * sc)], fill=(255, 255, 255)); d.text(((x - x1) * sc + 2, 2), str(x), fill='yellow')
for z in range((z1 // 10 + 1) * 10, z2 + 1, 10):
    if z % 50 == 0:
        d.line([(0, (z - z1) * sc), (w * sc, (z - z1) * sc)], fill=(255, 255, 255)); d.text((2, (z - z1) * sc + 2), str(z), fill='yellow')
for z in range(z1 - z1 % 10 + 10, z2, 10):
    for x in range(x1 - x1 % 10 + 10, x2, 10):
        d.text(((x - x1) * sc - 4, (z - z1) * sc - 5), str(int(T[z - z1, x - x1])), fill=(255, 255, 255))
im.save(HERE + out)
print(HERE + out)
