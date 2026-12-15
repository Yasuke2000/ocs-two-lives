"""Perspective renders of real blocks: region files (or a planned volume) ray-marched voxel by voxel with sun shadows,
corner darkening and distance haze, so a picture shows depth the way a player sees it. Read-only.

    python tools/terrain/render3d.py <x1> <z1> <x2> <z2> --src <dir of .mca> --eye x y z --at x y z --out a.png
                                     [--plan <plan dir>]... [--fov 60] [--size 1280 800] [--ortho-top]

--plan lays the cells of a terrain plan (r.*.npz) over the volume: the planned state, before anything is placed.
"""
import argparse
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import scan  # noqa: E402

Y0, Y1 = 40, 320
COL = dict(scan.COLOURS)
COL.update({"grass_block": (108, 150, 66), "dirt_path": (148, 122, 65), "farmland": (110, 75, 45), "water": (52, 92, 190),
            "lava": (230, 110, 20), "ice": (150, 185, 235), "packed_ice": (140, 178, 230), "blue_ice": (116, 168, 230),
            "snow": (245, 250, 252), "cobblestone": (122, 121, 121), "mossy_cobblestone": (108, 120, 92),
            "short_grass": (112, 152, 70), "tall_grass": (112, 152, 70), "fern": (104, 140, 68),
            "orange_terracotta": (162, 84, 38), "red_terracotta": (143, 61, 47), "quartz_block": (236, 230, 223),
            "white_terracotta": (209, 178, 161), "yellow_terracotta": (186, 133, 35), "packed_mud": (142, 106, 79),
            "light_gray_terracotta": (135, 107, 98), "gold_block": (246, 208, 61), "magma_block": (142, 63, 31), "netherrack": (97, 38, 38),
            "blackstone": (42, 36, 41), "basalt": (80, 81, 86), "obsidian": (15, 11, 25), "bedrock": (85, 85, 85)})
RULES = [("cherry_leaves", (229, 172, 194)), ("birch_leaves", (110, 140, 72)), ("spruce_leaves", (60, 92, 60)),
         ("azalea", (110, 130, 60)), ("leaves", (68, 112, 44)), ("vine", (60, 104, 40)), ("moss", (89, 109, 45)),
         ("sandstone", (218, 205, 158)), ("quartz", (236, 230, 223)), ("deepslate", (78, 78, 82)),
         ("stone_brick", (122, 121, 122)), ("brick", (150, 97, 83)), ("blackstone", (48, 42, 48)),
         ("terracotta", (152, 94, 67)), ("calcite", (223, 224, 220)), ("diorite", (188, 188, 188)),
         ("andesite", (136, 136, 137)), ("granite", (149, 103, 85)), ("tuff", (108, 109, 102)),
         ("birch", (196, 178, 122)), ("spruce", (112, 82, 48)), ("dark_oak", (66, 43, 20)), ("jungle", (150, 110, 78)),
         ("log", (104, 82, 50)), ("planks", (160, 130, 78)), ("wood", (104, 82, 50)), ("wool", (200, 190, 170)),
         ("carpet", (190, 90, 60)), ("lantern", (240, 190, 100)), ("copper", (180, 110, 80)), ("ore", (130, 125, 125)),
         ("stone", (125, 125, 125)), ("wheat", (190, 170, 80)), ("gravel", (131, 127, 126)), ("snow", (245, 250, 252))]
SKIP = ("air", "light", "barrier", "structure_void", "torch", "poppy", "dandelion", "tulip", "bluet", "daisy", "allium",
        "cornflower", "short_grass", "fern", "glow_lichen", "dead_bush", "button", "lever", "chain", "bush",
        "leaf_litter", "petals", "mushroom$", "rail", "tripwire", "string", "pointed_dripstone", "tall_grass", "grass$")


def colour(name):
    s = tlib.short(name)
    if s in COL:
        return COL[s]
    for k, c in RULES:
        if k in s:
            return c
    return (150, 145, 135)


def transparent(name):
    s = tlib.short(name)
    return s != "grass_block" and any((s.endswith(k[:-1]) if k.endswith("$") else k in s) for k in SKIP)


class Volume:
    """block ids [y - Y0, z - z0, x - x0] of a box, with the id -> colour and id -> solid tables"""

    def __init__(self, x1, z1, x2, z2, src, names=None):
        self.x0, self.z0 = x1, z1
        self.names = names or tlib.Names()
        self.names.id("minecraft:air")
        self.v = np.zeros((Y1 - Y0, z2 - z1 + 1, x2 - x1 + 1), np.uint16)
        for rz in range(z1 // 512, z2 // 512 + 1):
            for rx in range(x1 // 512, x2 // 512 + 1):
                f = Path(src) / f"r.{rx}.{rz}.mca"
                if not f.is_file():
                    continue
                for c in tlib.iter_chunks(f):
                    cx, cz = c["xPos"] * 16, c["zPos"] * 16
                    if cx + 15 < x1 or cz + 15 < z1 or cx > x2 or cz > z2:
                        continue
                    vol = tlib.chunk_volume(c, self.names)
                    if vol is None:
                        continue
                    a, b, e, g = max(cz, z1), min(cz + 15, z2), max(cx, x1), min(cx + 15, x2)
                    self.v[:, a - z1:b - z1 + 1, e - x1:g - x1 + 1] = \
                        vol[Y0 - tlib.YMIN:Y1 - tlib.YMIN, a - cz:b - cz + 1, e - cx:g - cx + 1]

    def copy(self):
        o = Volume.__new__(Volume)
        o.x0, o.z0, o.names, o.v = self.x0, self.z0, self.names, self.v.copy()
        return o

    def put(self, x, y, z, ids):
        x, y, z = np.asarray(x) - self.x0, np.asarray(y) - Y0, np.asarray(z) - self.z0
        ok = (x >= 0) & (y >= 0) & (z >= 0) & (y < self.v.shape[0]) & (z < self.v.shape[1]) & (x < self.v.shape[2])
        self.v[y[ok], z[ok], x[ok]] = np.asarray(ids)[ok]

    def overlay(self, plan_dir):
        for f in sorted(Path(plan_dir).glob("r.*.npz")):
            d = np.load(f)
            lut = np.array([self.names.id(str(p).split("[")[0]) for p in d["palette"]], np.uint16)
            c = d["cells"]
            self.put(c[:, 0], c[:, 1], c[:, 2], lut[c[:, 3]])
        return self

    def tables(self):
        n = self.names.names
        return np.array([colour(s) for s in n], float), np.array([not transparent(s) for s in n], bool)


def render(vol, eye, at, out, fov=60, size=(1280, 800), sun=(-0.55, 0.62, 0.56), haze=900.0, ortho=None, ss=2):
    """ortho: width in blocks of an orthographic picture (looking from eye to at); else a perspective camera.
    ss x ss rays per pixel. The ray loop runs in node (render3d.mjs)."""
    import json
    import subprocess
    import tempfile
    from PIL import Image
    col, sol = vol.tables()
    org = np.array([vol.x0, Y0, vol.z0], float)
    e, a = np.array(eye, float) - org, np.array(at, float) - org
    f = (a - e) / np.linalg.norm(a - e)
    r = np.cross(f, [0, 1, 0] if abs(f[1]) < 0.99 else [0, 0, -1])
    r /= np.linalg.norm(r)
    s = np.array(sun, float) / np.linalg.norm(sun)
    with tempfile.TemporaryDirectory() as t:
        vol.v.tofile(t + "/v.bin")
        job = {"shape": vol.v.shape, "volume": t + "/v.bin", "solid": [int(b) for b in sol], "colours": col.tolist(),
               "eye": e.tolist(), "f": f.tolist(), "r": r.tolist(), "u": np.cross(r, f).tolist(), "w": size[0],
               "h": size[1], "tanHalf": math.tan(math.radians(fov / 2)), "ortho": ortho or 0, "sun": s.tolist(),
               "haze": haze, "ss": ss, "out": t + "/o.bin"}
        Path(t + "/job.json").write_text(json.dumps(job))
        subprocess.run(["node", str(Path(__file__).with_suffix(".mjs")), t + "/job.json"], check=True)
        px = np.fromfile(t + "/o.bin", np.uint8).reshape(size[1], size[0], 3)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(px)
    im.save(out)
    return im


def pair(a, b, out, labels=("before", "after"), stack=False):
    from PIL import Image, ImageDraw
    w, h = a.size
    im = Image.new("RGB", (w, h * 2 + 8) if stack else (w * 2 + 8, h), (255, 255, 255))
    for k, (p, t) in enumerate(zip((a, b), labels)):
        xy = (0, k * (h + 8)) if stack else (k * (w + 8), 0)
        im.paste(p, xy)
        dr = ImageDraw.Draw(im)
        dr.rectangle((xy[0], xy[1], xy[0] + 10 + 13 * len(t), xy[1] + 30), fill=(0, 0, 0))
        dr.text((xy[0] + 8, xy[1] + 4), t, fill=(255, 255, 255), font_size=20)
    im.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("box", nargs=4, type=int)
    ap.add_argument("--src", required=True)
    ap.add_argument("--plan", action="append", default=[])
    ap.add_argument("--eye", nargs=3, type=float, required=True)
    ap.add_argument("--at", nargs=3, type=float, required=True)
    ap.add_argument("--fov", type=float, default=60)
    ap.add_argument("--ortho", type=float, help="orthographic picture this many blocks wide")
    ap.add_argument("--size", nargs=2, type=int, default=(1280, 800))
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    v = Volume(*a.box, a.src)
    for p in a.plan:
        v.overlay(p)
    render(v, a.eye, a.at, a.out, a.fov, tuple(a.size), ortho=a.ortho)
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
