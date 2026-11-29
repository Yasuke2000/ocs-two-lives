"""Top-down before/after view of a box through the build bridge (local server): hillshade tinted by the top block,
the same colours as scan.py. Read-only.

    python tools/terrain/view.py <x1> <z1> <x2> <z2> <out.png> [--scale 2]
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import scan  # noqa: E402


def heightmap(x1, z1, x2, z2):
    sys.path.insert(0, str(tlib.ROOT / "tools" / "forge"))
    os.environ.setdefault("TTL_LOCAL_DIR", "C:/ttl/own-world")
    import client
    d = client.Bridge(timeout=900).get("region", dim="minecraft:overworld", x1=x1, y1=-64, z1=z1, x2=x2, y2=320, z2=z2,
                                       mode="heightmap", surface="terrain", load="true")
    w, l = d["size"][0], d["size"][1]
    h = np.array([(-999 if v is None else v) for v in d["heights"]], np.int32).reshape(l, w)
    bl = []
    for c, v in d["blocks_rle"]:
        bl.extend([d["block_palette"][v] if v >= 0 else ""] * c)
    return h, np.array(bl, dtype=object).reshape(l, w)


def render(h, blocks, path, scale=2):
    from PIL import Image
    H = h.astype(np.float64)
    gz, gx = np.gradient(H)
    light = np.clip(0.55 + (-gx - gz) * 0.18, 0.15, 1.0)
    col = np.array([[scan.COLOURS.get(tlib.short(b), (150, 150, 120)) if b else (0, 0, 0) for b in row] for row in blocks],
                   np.float64)
    wet = np.vectorize(lambda b: "water" in b, otypes=[bool])(blocks)
    col[wet] = (50, 90, 170)
    img = Image.fromarray(np.clip(col * light[..., None], 0, 255).astype(np.uint8))
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    img.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k in ("x1", "z1", "x2", "z2"):
        ap.add_argument(k, type=int)
    ap.add_argument("out")
    ap.add_argument("--scale", type=int, default=2)
    a = ap.parse_args(argv)
    h, b = heightmap(a.x1, a.z1, a.x2, a.z2)
    render(h, b, a.out, a.scale)
    print(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
