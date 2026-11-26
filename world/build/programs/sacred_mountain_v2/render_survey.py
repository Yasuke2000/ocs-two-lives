"""survey.pkl -> survey.png (hillshade + contours + biome tint, roads/trail overlay) and a biome/surface summary"""
import sys, json, collections
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from PIL import Image, ImageDraw
D = load_pkl('survey.pkl'); T = D['T']
h = T['h'].astype(float); x0, z0 = T['x0'], T['z0']
gz, gx = np.gradient(h)
shade = np.clip(0.6 + (-gx - gz) * 0.08, 0, 1)
base = np.clip((h - 50) / 170, 0, 1)
rgb = np.stack([base * 200 + 40, base * 180 + 60, base * 120 + 50], -1) * shade[..., None]
cont = (np.floor(h / 10) != np.floor(np.roll(h, 1, 0) / 10)) | (np.floor(h / 10) != np.floor(np.roll(h, 1, 1) / 10))
rgb[cont] = rgb[cont] * 0.5
bi = T['bi']
for b, col in (('tensura:desert_of_death', (230, 200, 120)), ('tensura:barren_land', (200, 150, 110)), ('minecraft:desert', (240, 220, 150))):
    m = bi == b
    rgb[m] = rgb[m] * 0.6 + np.array(col) * 0.4
im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
dr = ImageDraw.Draw(im)
rs = json.load(open('pack/config/ttl/world/roads.json'))['roads']
for r in rs:
    P = [(p[0] - x0, p[1] - z0) for p in r['points']]
    dr.line(P, fill=(255, 40, 40), width=2)
for x in range(-4900, -3899, 100):
    dr.line([(x - x0, 0), (x - x0, 6)], fill=(0, 0, 0))
    dr.text((x - x0 + 2, 6), str(x), fill=(0, 0, 0))
for z in range(-1300, -499, 100):
    dr.line([(0, z - z0), (6, z - z0)], fill=(0, 0, 0))
    dr.text((8, z - z0), str(z), fill=(0, 0, 0))
im.save(HERE + 'survey.png')
print(collections.Counter(bi.ravel().tolist()).most_common(12))
