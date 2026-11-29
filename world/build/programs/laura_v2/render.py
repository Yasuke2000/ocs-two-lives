"""top view of a heightmap pickle: hillshade + height bands + water + roads; marks boxes. -> png path"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
from lv import *


def render(hm, out, boxes=(), scale=2, roads=True, contour=10):
    H = hm['h'].astype(float); Bk = hm['b']
    L, W = H.shape
    gy, gx = np.gradient(H)
    shade = np.clip(0.75 + 0.08 * (-gx - gy), 0.35, 1.2)
    t = np.clip((H - 60) / 130, 0, 1)
    base = np.stack([90 + 120 * t, 150 - 20 * t, 70 + 60 * t], -1)
    img = base * shade[..., None]
    band = (np.floor(H / contour) != np.floor(np.roll(H, 1, 1) / contour)) | (np.floor(H / contour) != np.floor(np.roll(H, 1, 0) / contour))
    img[band] *= 0.6
    water = np.vectorize(lambda b: b == 'minecraft:water')(Bk)
    lava = np.vectorize(lambda b: b == 'minecraft:lava')(Bk)
    path = np.vectorize(lambda b: b in ('minecraft:dirt_path', 'minecraft:gravel', 'minecraft:cobblestone', 'minecraft:cobblestone_slab', 'minecraft:coarse_dirt'))(Bk)
    built = np.vectorize(lambda b: b is not None and not any(k in b for k in ('grass', 'water', 'stone', 'sand', 'dirt', 'gravel', '_log', 'lava', 'farmland', 'andesite', 'diorite', 'granite', 'clay', 'tuff')))(Bk)
    img[water] = [40, 90, 200]
    img[path] = [230, 210, 150]
    img[built] = [200, 60, 60]
    img[lava] = [255, 120, 0]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W * scale, L * scale), Image.NEAREST)
    d = ImageDraw.Draw(im)
    x0, z0 = hm['x0'], hm['z0']
    for b in boxes:
        x1, z1, x2, z2 = b[:4]
        d.rectangle([(x1 - x0) * scale, (z1 - z0) * scale, (x2 - x0 + 1) * scale, (z2 - z0 + 1) * scale], outline=b[4] if len(b) > 4 else 'yellow', width=2)
    for gx_ in range((x0 // 50 + 1) * 50, x0 + W, 50):
        d.text(((gx_ - x0) * scale + 2, 2), str(gx_), fill='white')
    for gz_ in range((z0 // 50 + 1) * 50, z0 + L, 50):
        d.text((2, (gz_ - z0) * scale + 2), str(gz_), fill='white')
    im.save(out)
    return out


if __name__ == '__main__':
    hm = load_pkl(sys.argv[1])
    x1, z1, x2, z2 = [int(v) for v in sys.argv[2:6]]
    sub = {k: (v[z1 - hm['z0']:z2 - hm['z0'] + 1, x1 - hm['x0']:x2 - hm['x0'] + 1] if isinstance(v, np.ndarray) else v) for k, v in hm.items()}
    sub['x0'], sub['z0'] = x1, z1
    boxes = json.loads(sys.argv[7]) if len(sys.argv) > 7 else []
    print(render(sub, sys.argv[6], boxes, scale=int(sys.argv[8]) if len(sys.argv) > 8 else 2))
