"""top view of a World array (W) with grid: python topview.py -> png"""
import numpy as np
from PIL import Image, ImageDraw
import view


def render_top(w, out, arr=None, box=None, sc=2, grid=10, marks=()):
    A = w.W if arr is None else arr
    cat = w.cat_table()
    NY, NZ, NX = A.shape
    nonair = cat[A] != 0
    ys = np.arange(NY)[:, None, None]
    top = np.where(nonair.any(0), np.where(nonair, ys, -1).max(0), 0)
    zi, xi = np.mgrid[0:NZ, 0:NX]
    idx = A[top, zi, xi]
    cols = np.array([view.colour(p) or (0, 0, 0) for p in w.pal], float)
    img = cols[idx]
    H = top.astype(float)
    gy, gx = np.gradient(H)
    img *= np.clip(0.85 + 0.05 * (-gx - gy), 0.35, 1.25)[..., None]
    img *= (0.75 + 0.25 * (H / NY))[..., None]
    if box:
        x1, z1, x2, z2 = box
        img = img[z1 - w.Z0:z2 - w.Z0 + 1, x1 - w.X0:x2 - w.X0 + 1]
        bx, bz = x1, z1
    else:
        bx, bz = w.X0, w.Z0
    h, wd = img.shape[:2]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((wd * sc, h * sc), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for x in range((bx // grid + 1) * grid, bx + wd, grid):
        d.line([((x - bx) * sc, 0), ((x - bx) * sc, h * sc)], fill=(255, 255, 255) if x % 50 == 0 else (70, 70, 70))
        if x % 50 == 0:
            d.text(((x - bx) * sc + 2, 2), str(x), fill='yellow')
    for z in range((bz // grid + 1) * grid, bz + h, grid):
        d.line([(0, (z - bz) * sc), (wd * sc, (z - bz) * sc)], fill=(255, 255, 255) if z % 50 == 0 else (70, 70, 70))
        if z % 50 == 0:
            d.text((2, (z - bz) * sc + 2), str(z), fill='yellow')
    for (x, z, c) in marks:
        d.ellipse([(x - bx) * sc - 4, (z - bz) * sc - 4, (x - bx) * sc + 4, (z - bz) * sc + 4], outline=c, width=2)
    im.save(out)
    return out
