"""site.pkl -> survey.png (world surface colours, hill shade, grid 10, labels 50) for a box. python survey_png.py x1 z1 x2 z2 out sc"""
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v3')
from lq import *
import view
x1, z1, x2, z2 = [int(v) for v in sys.argv[1:5]]
out = sys.argv[5]; sc = int(sys.argv[6]) if len(sys.argv) > 6 else 3
hm = load_pkl('site.pkl')
sl = (slice(z1 - hm['z0'], z2 - hm['z0'] + 1), slice(x1 - hm['x0'], x2 - hm['x0'] + 1))
H = hm['hw'][sl].astype(float); Bk = hm['bw'][sl]
img = np.array([[view.colour(b or 'minecraft:air') or (0, 0, 0) for b in row] for row in Bk], float)
gz, gx = np.gradient(H)
img *= np.clip(0.9 + 0.08 * (-gx - gz), 0.4, 1.3)[..., None]
h, w = H.shape
im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w * sc, h * sc), Image.NEAREST)
d = ImageDraw.Draw(im)
for x in range((x1 // 10 + 1) * 10, x2 + 1, 10):
    d.line([((x - x1) * sc, 0), ((x - x1) * sc, h * sc)], fill=(255, 255, 255) if x % 50 == 0 else (60, 60, 60))
    if x % 50 == 0: d.text(((x - x1) * sc + 2, 2), str(x), fill='yellow')
for z in range((z1 // 10 + 1) * 10, z2 + 1, 10):
    d.line([(0, (z - z1) * sc), (w * sc, (z - z1) * sc)], fill=(255, 255, 255) if z % 50 == 0 else (60, 60, 60))
    if z % 50 == 0: d.text((2, (z - z1) * sc + 2), str(z), fill='yellow')
# terrain height labels every 10
T = hm['h'][sl]
for z in range(z1 - z1 % 10 + 10, z2, 20):
    for x in range(x1 - x1 % 10 + 10, x2, 20):
        d.text(((x - x1) * sc + 1, (z - z1) * sc + 1), str(int(T[z - z1, x - x1])), fill=(255, 255, 255))
im.save(HERE + out)
print(HERE + out)
