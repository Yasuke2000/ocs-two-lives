"""heightmap render of the site box with roads (roads.json), receipt boxes and the protect box -> refs png"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from lv import *
hm = load_pkl(sys.argv[1] if len(sys.argv) > 1 else 'before_site.pkl')
H, HW, Bw = hm['h'], hm['hw'], hm['bw']
x0, z0 = hm['x0'], hm['z0']
L, W = H.shape
img = np.zeros((L, W, 3), np.uint8)
t = np.clip((H - 55) / 70.0, 0, 1)
img[..., 0] = (60 + 150 * t).astype(np.uint8); img[..., 1] = (110 + 120 * t).astype(np.uint8); img[..., 2] = (50 + 100 * t).astype(np.uint8)
wet = np.vectorize(lambda b: b is not None and ('water' in b or 'ice' in b))(Bw)
img[wet] = (40, 90, 200)
leaf = np.vectorize(lambda b: b is not None and 'leaves' in b)(Bw)
img[leaf & ~wet] = (img[leaf & ~wet] * 0.6).astype(np.uint8)
# contour every 5
c = (H // 5) % 2 == 0
img[c & ~wet] = (img[c & ~wet] * 0.9).astype(np.uint8)
S = 2
im = Image.fromarray(img).resize((W * S, L * S), Image.NEAREST)
d = ImageDraw.Draw(im)
roads = json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']
for r in roads:
    P = [((p[0] - x0) * S, (p[1] - z0) * S) for p in r['points']]
    d.line(P, fill=(255, 220, 0), width=2)
for f, col in (('elmine', (255, 255, 255)),):
    pass
d.rectangle([(-1634 - x0) * S, (1710 - z0) * S, (-1615 - x0) * S, (1745 - z0) * S], outline=(255, 0, 0), width=2)
for gx in range(-1700, -1200, 50):
    d.line([((gx - x0) * S, 0), ((gx - x0) * S, 6)], fill=(0, 0, 0))
    d.text(((gx - x0) * S + 2, 2), str(gx), fill=(0, 0, 0))
for gz in range(1400, 1880, 50):
    d.line([(0, (gz - z0) * S), (6, (gz - z0) * S)], fill=(0, 0, 0))
    d.text((2, (gz - z0) * S + 2), str(gz), fill=(0, 0, 0))
for extra in sys.argv[2:]:
    pass
out = HERE + (sys.argv[2] if len(sys.argv) > 2 else 'site.png')
im.save(out)
print(out)
