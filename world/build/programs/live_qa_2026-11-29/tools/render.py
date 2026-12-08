"""Top-down render: hillshade of top_any, road material tinted, optional polyline. python render.py x1 z1 x2 z2 out.png [scale]"""
import sys, numpy as np, mca, tops, json, math
from PIL import Image, ImageDraw
x1, z1, x2, z2 = map(int, sys.argv[1:5]); out = sys.argv[5]; sc = int(sys.argv[6]) if len(sys.argv) > 6 else 4
W, H = x2 - x1 + 1, z2 - z1 + 1
ya = np.zeros((H, W), int); col = np.zeros((H, W, 3), np.uint8)
COL = {"grass_block": (90, 150, 60), "dirt": (130, 95, 60), "coarse_dirt": (115, 85, 55), "dirt_path": (175, 150, 90),
       "gravel": (140, 135, 130), "cobblestone": (120, 120, 120), "stone": (125, 125, 125), "water": (50, 90, 200),
       "sand": (220, 210, 160), "sandstone": (215, 200, 140), "smooth_sandstone": (225, 210, 150), "cut_sandstone": (205, 185, 120),
       "snow_block": (240, 240, 250), "snow": (240, 240, 250), "andesite": (135, 135, 140), "tuff": (100, 105, 95),
       "deepslate_bricks": (60, 60, 70), "deepslate_tiles": (50, 50, 60), "polished_deepslate": (70, 70, 75)}
for z in range(z1, z2 + 1):
    for x in range(x1, x2 + 1):
        t = tops.top(x, z)
        if not t: continue
        y, n, yg, ng = t
        s = tops.short(n)
        ya[z - z1, x - x1] = y
        c = COL.get(s)
        if c is None:
            c = (60, 110, 40) if "leaves" in s else (200, 80, 200) if s.endswith(("_slab", "_stairs")) else (150, 150, 150)
        col[z - z1, x - x1] = c
gx = np.zeros_like(ya, float); gx[:, 1:] = ya[:, 1:] - ya[:, :-1]
gz = np.zeros_like(ya, float); gz[1:, :] = ya[1:, :] - ya[:-1, :]
shade = np.clip(1 + 0.12 * (-gx - gz), 0.4, 1.5)
img = np.clip(col * shade[..., None], 0, 255).astype(np.uint8)
im = Image.fromarray(img).resize((W * sc, H * sc), Image.NEAREST)
d = ImageDraw.Draw(im)
for r in json.load(open("C:/ttl/r2-src/pack/config/ttl/world/roads.json"))["roads"]:
    p = [((a[0] - x1 + .5) * sc, (a[1] - z1 + .5) * sc) for a in r["points"]]
    d.line(p, fill=(255, 0, 0), width=1)
for gxl in range((x1 // 16 + 1) * 16, x2, 16):
    d.text(((gxl - x1) * sc + 1, 1), str(gxl), fill=(255, 255, 0))
for gzl in range((z1 // 16 + 1) * 16, z2, 16):
    d.text((1, (gzl - z1) * sc + 1), str(gzl), fill=(255, 255, 0))
im.save(out)
print("saved", out, im.size, "y range", ya.min(), ya.max())
