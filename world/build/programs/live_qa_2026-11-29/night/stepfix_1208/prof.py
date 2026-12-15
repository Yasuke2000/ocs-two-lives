import json, math, sys
from steps import STEPS, box, load, R as BR
from view import top, code
ROADS = {r["id"]: r for r in json.load(open("C:/ttl/scratch/wt-fixes/pack/config/ttl/world/roads.json"))["roads"]}
ROADMAT = {"dirt_path", "gravel", "coarse_dirt", "cobblestone", "mossy_cobblestone", "andesite", "tuff", "stone_bricks",
           "polished_tuff", "packed_mud", "rooted_dirt", "cobbled_deepslate", "stone", "packed_ice", "snow_block", "dirt", "podzol", "grass_block"}
def samples(points, step=1.0):
    arc = 0.0
    for a, b in zip(points, points[1:]):
        ax, az, bx, bz = a[0], a[1], b[0], b[1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-6: continue
        tx, tz = (bx - ax) / L, (bz - az) / L
        t = 0.0
        while t < L:
            yield arc + t, ax + tx * t, az + tz * t, tx, tz
            t += step
        arc += L
def walkh(b):
    """walking height offset of a top block: full 1, bottom slab .5"""
    base = b.split("[")[0]
    if base.endswith("_slab") and "type=bottom" in b: return 0.5
    return 1.0
def strip(i, tag, blocks=None, near=6):
    rid, x, y, z = STEPS[i]
    road = ROADS[rid]
    w = road.get("surface_half", road.get("half", 1))
    blocks = blocks or load(i, tag)
    x0, y0, z0, x1, y1, z1 = box(i)
    rows = []
    for arc, sx, sz, tx, tz in samples(road["points"]):
        if abs(sx - x) > near or abs(sz - z) > near: continue
        nx, nz = -tz, tx
        cells = []
        for o in range(-w - 1, w + 2):
            X, Z = int(math.floor(sx + nx * o + 0.5)), int(math.floor(sz + nz * o + 0.5))
            if not (x0 <= X <= x1 and z0 <= Z <= z1): cells.append(None); continue
            ty, bl = top(blocks, X, Z, y0, y1)
            cells.append((X, Z, ty, bl, None if ty is None else ty + walkh(bl) - y))
        rows.append((round(arc), cells))
    return rows
def show(i, tag):
    rid, x, y, z = STEPS[i]
    print(f"#{i} {rid} {x} {y} {z} [{tag}]  (walking height - {y}; offsets -w-1..w+1)")
    for arc, cells in strip(i, tag):
        print(f"{arc:>6} " + " ".join("   --   " if c is None or c[2] is None else f"{c[4]:>5.1f}{code(c[3]):<2}{'*' if (c[0], c[1]) == (x, z) else ' '}" for c in cells)
              + "   " + " ".join(f"{c[0]},{c[1]}" for c in cells if c and abs(cells.index(c) - len(cells)//2) == 0))
if __name__ == "__main__":
    for a in sys.argv[2:]: show(int(a), sys.argv[1])
