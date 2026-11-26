import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import *
import numpy as np
from PIL import Image, ImageDraw
D = load_pkl('survey.pkl'); T, Wd = D['T'], D['W']
h = T['h'].astype(float); b = T['b']; wb = Wd['b']
x0, z0 = T['x0'], T['z0']
L, WD = h.shape
img = np.zeros((L, WD, 3), np.uint8)
n = np.clip((h - 50) / 160, 0, 1)
gx = np.gradient(h, axis=1); gz = np.gradient(h, axis=0)
shade = np.clip(0.75 + 0.06 * (gx - gz), 0.3, 1.2)
base = np.stack([60 + 150 * n, 110 + 110 * n, 50 + 150 * n], -1)
water = b == 'minecraft:water'
base[water] = (40, 80, 200)
img = np.clip(base * shade[..., None], 0, 255).astype(np.uint8)
built = ~np.isin(wb, [None]) & np.array([isinstance(s, str) and not any(k in s for k in ('grass', 'leaves', 'log', 'dirt', 'stone', 'sand', 'water', 'gravel', 'flower', 'fern', 'bush', 'snow', 'ice', 'tulip', 'poppy', 'dandelion', 'daisy', 'bluet', 'cornflower', 'lily', 'allium', 'orchid', 'clay', 'andesite', 'granite', 'diorite', 'tuff', 'calcite', 'podzol', 'terracotta', 'farmland', 'wheat', 'lava', 'moss', 'mud', 'kelp', 'seagrass', 'sugar', 'pumpkin', 'melon', 'mushroom', 'vine', 'azalea', 'peony', 'lilac', 'rose', 'sunflower', 'deepslate', 'ore', 'pink_petals', 'sweet_berry')) for s in wb.ravel()]).reshape(wb.shape)
img[built] = (255, 0, 255)
im = Image.fromarray(img)
d = ImageDraw.Draw(im)
for x in range(x0 - x0 % 100 + 100, x0 + WD, 100):
    d.line([(x - x0, 0), (x - x0, L)], fill=(0, 0, 0) if x % 500 else (255, 255, 0))
for z in range(z0 - z0 % 100 + 100, z0 + L, 100):
    d.line([(0, z - z0), (WD, z - z0)], fill=(0, 0, 0) if z % 500 else (255, 255, 0))
im = im.resize((WD // 2, L // 2))
im.save(HERE + 'survey.png')
# contour stats
for zz in range(-1300, -300, 100):
    row = h[zz - z0]
    print(zz, ' '.join(f'{int(row[x - x0]):3d}' for x in range(-4750, -3450, 50)))
