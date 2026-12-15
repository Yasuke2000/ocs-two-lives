import sys
from steps import STEPS, box, load
SOFT = ("air", "short_grass", "tall_grass", "fern", "large_fern", "snow[", "dandelion", "poppy", "cornflower", "oxeye", "azure",
        "allium", "torch", "dead_bush", "sweet_berry", "lily", "blue_orchid", "red_tulip", "white_tulip", "pink_tulip", "orange_tulip",
        "seagrass", "sugar_cane", "vine", "leaves", "brown_mushroom", "red_mushroom", "bush", "pink_petals", "cave_air", "lantern", "sapling")
ROAD = {"dirt_path": "P", "gravel": "G", "coarse_dirt": "C", "cobblestone": "c", "mossy_cobblestone": "m", "packed_mud": "M",
        "stone_bricks": "B", "rooted_dirt": "R", "mud": "u", "andesite": "a", "tuff": "t", "cobbled_deepslate": "d", "oak_planks": "O",
        "spruce_planks": "S"}
def soft(b):
    return any(b.startswith(s) or s in b for s in SOFT) or b.startswith("water") is False and False
def top(blocks, x, z, y0, y1):
    for y in range(y1, y0 - 1, -1):
        b = blocks.get((x, y, z), "air")
        if not any(b.startswith(s) or (s in b) for s in SOFT):
            return y, b
    return None, None
def code(b):
    base = b.split("[")[0]
    if base.endswith("_slab"):
        return "s" if "type=bottom" in b else "S"
    if base.endswith("_stairs"): return "/"
    if base.startswith("water"): return "~"
    return ROAD.get(base, base[0].lower() if base not in ("grass_block",) else ".")
def show(i, tag):
    rid, x, y, z = STEPS[i]
    blocks = load(i, tag)
    x0, y0, z0, x1, y1, z1 = box(i)
    print(f"#{i} {rid} step at {x} {y} {z} ({tag}); rows z, cols x {x0}..{x1}; cell = top y - {y} + code")
    print("      " + "".join(f"{(xx - x):>5}" for xx in range(x0, x1 + 1)))
    for zz in range(z0, z1 + 1):
        row = []
        for xx in range(x0, x1 + 1):
            ty, b = top(blocks, xx, zz, y0, y1)
            row.append("    ?" if ty is None else f"{ty - y:>3}{code(b):>1}{'*' if (xx, zz) == (x, z) else ' '}")
        print(f"{zz - z:>5} " + "".join(row))
if __name__ == "__main__":
    for a in sys.argv[2:]:
        show(int(a), sys.argv[1])
