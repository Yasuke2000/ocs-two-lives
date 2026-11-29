"""Burned Ogre village (before the naming: survivors fled after the Orc attack). Keep_in_ruined_state.

Burned canopy removed inside the clearing, trunks left as charred snags, ash ground, seven burned Japanese-style
house remains (stone plinths, charred posts, wall stubs, fallen beams), the chief's hall, broken palisade and gate,
toppled stone lanterns, a well, a few smouldering campfires. No bodies, no orc trophies, no inhabitants.
"""
import json, math, pickle, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
B = pickle.load(open("C:/ttl/r2-src/world/build/jura_tools/ogre_blocks.pkl", "rb"))
T, W = pickle.load(open("C:/ttl/r2-src/world/build/jura_tools/ogre_hm.pkl", "rb"))
TH, TB = T[0], T[1]
CX, CZ, G = 500, 300, 104
R = 34
rng = random.Random(10)
cells = {}
X0, Z0, Y0 = 460, 260, 103


def put(x, y, z, s):
    cells[(x, y, z)] = s


def inside(x, z, r=R):
    return (x - CX) ** 2 + (z - CZ) ** 2 <= r * r


CHAR = ["minecraft:stripped_dark_oak_log", "minecraft:stripped_dark_oak_log", "minecraft:blackstone",
        "minecraft:coal_block", "minecraft:polished_basalt"]
ASH = ["minecraft:coarse_dirt", "minecraft:coarse_dirt", "minecraft:gravel", "minecraft:rooted_dirt",
       "minecraft:podzol[snowy=false]", "minecraft:soul_soil"]

# 1. burned clearing: remove canopy/mushrooms/plants, keep trunks as charred snags of random height
for (x, y, z), s in B.items():
    n = s.split("[")[0]
    d = math.hypot(x - CX, z - CZ)
    if d > R + 6:
        continue
    burn = d <= R or random.Random(x * 31 + z).random() < (R + 6 - d) / 6 * 0.7
    if not burn and not (n.endswith("_log") or n.endswith("_wood")):
        continue
    if "leaves" in n or "mushroom_block" in n or n == "minecraft:mushroom_stem" or n in (
            "minecraft:vine", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern",
            "minecraft:large_fern", "minecraft:red_mushroom", "minecraft:brown_mushroom", "minecraft:pumpkin",
            "minecraft:dandelion", "minecraft:poppy", "minecraft:lily_of_the_valley", "minecraft:rose_bush",
            "minecraft:lilac", "minecraft:peony", "tensura:hipokute_grass", "tensura:baffledil", "minecraft:moss_carpet"):
        put(x, y, z, "minecraft:air")
    elif (n.endswith("_log") or n.endswith("_wood")) and d <= R + 6:
        put(x, y, z, "minecraft:air")
# snags: for each trunk column inside, keep 2-7 blocks of charred trunk from the ground
trunks = {(x, z) for (x, y, z), s in B.items() if s.split("[")[0].endswith("_log") and y == G + 1}
for (x, z) in trunks:
    dd = math.hypot(x - CX, z - CZ)
    if dd > R + 6:
        continue
    keep = rng.random()
    if dd < R - 6 and keep > 0.15:      # village core: most burned trunks have fallen/been cleared
        continue
    h = rng.randint(2, 7) if dd >= R - 6 else rng.randint(1, 4)
    for y in range(G + 1, G + 1 + h):
        if (x, y, z) in B and B[(x, y, z)].split("[")[0].endswith("_log"):
            put(x, y, z, rng.choice(CHAR[:2] + ["minecraft:polished_basalt"]))
# 2. ash ground
for x in range(CX - R - 4, CX + R + 5):
    for z in range(CZ - R - 4, CZ + R + 5):
        d = math.hypot(x - CX, z - CZ)
        if TB.get((x, z)) != "minecraft:grass_block" or TH.get((x, z)) != G:
            continue
        if d <= R or rng.random() < max(0, (R + 4 - d) / 4) * 0.6:
            r = rng.random()
            if r < 0.75:
                put(x, G, z, rng.choice(ASH))
            if r < 0.06:
                put(x, G + 1, z, "minecraft:gray_carpet")   # ash drift
            elif r < 0.07:
                put(x, G + 1, z, "minecraft:dead_bush")


# 3. burned houses (Japanese-style: raised plinth, post grid, low walls; roofs collapsed)
def house(x0, z0, w, l, seed, big=False):
    hr = random.Random(seed)
    for x in range(x0 - 1, x0 + w + 1):
        for z in range(z0 - 1, z0 + l + 1):
            for y in range(G + 1, G + 14):
                put(x, y, z, "minecraft:air")
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + l):
            put(x, G, z, "minecraft:cobblestone" if hr.random() < 0.6 else "minecraft:mossy_cobblestone")
            put(x, G + 1, z, "minecraft:dark_oak_slab[type=bottom]" if hr.random() < 0.35 else
                ("minecraft:gray_carpet" if hr.random() < 0.3 else "minecraft:air"))
    # stone plinth edge
    for x in range(x0 - 1, x0 + w + 1):
        for z in (z0 - 1, z0 + l):
            put(x, G + 1, z, "minecraft:stone_brick_slab[type=bottom]" if hr.random() < 0.7 else "minecraft:air")
    for z in range(z0, z0 + l):
        for x in (x0 - 1, x0 + w):
            put(x, G + 1, z, "minecraft:stone_brick_slab[type=bottom]" if hr.random() < 0.7 else "minecraft:air")
    posts = [(x, z) for x in range(x0, x0 + w, 3) for z in (z0, z0 + l - 1)] + \
            [(x, z) for z in range(z0, z0 + l, 3) for x in (x0, x0 + w - 1)]
    for (x, z) in set(posts):
        ph = hr.choice([0, 1, 2, 3, 4, 5] + ([6, 7] if big else []))
        for y in range(G + 1, G + 1 + ph):
            put(x, y, z, hr.choice(CHAR))
        # wall stubs between posts
    for x in range(x0, x0 + w):
        for z in (z0, z0 + l - 1):
            if hr.random() < 0.35:
                put(x, G + 2, z, hr.choice(["minecraft:dark_oak_planks", "minecraft:coal_block",
                                             "minecraft:stripped_dark_oak_wood"]))
    for z in range(z0, z0 + l):
        for x in (x0, x0 + w - 1):
            if hr.random() < 0.35:
                put(x, G + 2, z, hr.choice(["minecraft:dark_oak_planks", "minecraft:coal_block"]))
    # fallen roof beams lying across the floor
    for _ in range(2 if not big else 4):
        if hr.random() < 0.5:
            zz = hr.randint(z0 + 1, z0 + l - 2)
            for x in range(x0 + hr.randint(0, 2), x0 + w - hr.randint(0, 2)):
                put(x, G + 1, zz, "minecraft:stripped_dark_oak_log[axis=x]")
        else:
            xx = hr.randint(x0 + 1, x0 + w - 2)
            for z in range(z0 + hr.randint(0, 2), z0 + l - hr.randint(0, 2)):
                put(xx, G + 1, z, "minecraft:stripped_dark_oak_log[axis=z]")
    # collapsed roof slab heap in a corner (blackened tiles)
    cxh, czh = x0 + hr.randint(1, w - 3), z0 + hr.randint(1, l - 3)
    for dx in range(2):
        for dz in range(2):
            put(cxh + dx, G + 1, czh + dz, hr.choice(["minecraft:deepslate_tile_slab[type=bottom]",
                                                    "minecraft:blackstone_slab[type=bottom]"]))
    put(cxh, G + 2, czh, "minecraft:deepslate_tile_slab[type=bottom]")


HOUSES = [(480, 284, 9, 7), (510, 282, 8, 7), (478, 308, 8, 8), (515, 306, 9, 7), (490, 320, 7, 6),
          (508, 320, 8, 6), (470, 296, 6, 6)]
for i, (x, z, w, l) in enumerate(HOUSES):
    house(x, z, w, l, 100 + i)
house(493, 292, 14, 11, 99, big=True)          # chief's hall
# hall steps and a scorched shrine stone in front
for x in range(498, 503):
    put(x, G + 1, 303, "minecraft:stone_brick_stairs[facing=north]")

# 4. broken palisade ring with a gate facing the trail (west)
for a in range(0, 360, 2):
    x = round(CX + (R - 1) * math.cos(math.radians(a)))
    z = round(CZ + (R - 1) * math.sin(math.radians(a)))
    if 165 <= a <= 195:            # gate gap (west, toward Tempest trail)
        continue
    r = rng.random()
    if r < 0.45:
        h = rng.randint(1, 3)
        for y in range(G + 1, G + 1 + h):
            put(x, y, z, "minecraft:dark_oak_fence" if y > G + 1 or r < 0.2 else rng.choice(CHAR[:2]))
# gate posts (one standing, one fallen) + lintel fragment
gx, gz = CX - R + 1, CZ
for y in range(G + 1, G + 7):
    put(gx, y, gz - 3, "minecraft:stripped_dark_oak_log")
put(gx, G + 1, gz + 3, "minecraft:stripped_dark_oak_log")
for x in range(gx + 1, gx + 6):
    put(x, G + 1, gz + 3, "minecraft:stripped_dark_oak_log[axis=x]")
put(gx, G + 7, gz - 3, "minecraft:dark_oak_slab[type=bottom]")
put(gx, G + 7, gz - 2, "minecraft:dark_oak_slab[type=bottom]")

# 5. toppled stone lanterns, a well, smouldering embers
for (x, z, up) in ((495, 308, True), (505, 308, False), (488, 300, False), (512, 298, True)):
    if up:
        put(x, G + 1, z, "minecraft:stone_brick_wall"); put(x, G + 2, z, "minecraft:stone_brick_wall")
        put(x, G + 3, z, "minecraft:chiseled_stone_bricks"); put(x, G + 4, z, "minecraft:stone_brick_slab[type=bottom]")
    else:
        put(x, G + 1, z, "minecraft:chiseled_stone_bricks"); put(x + 1, G + 1, z, "minecraft:stone_brick_slab[type=bottom]")
        put(x - 1, G + 1, z, "minecraft:stone_brick_wall")
for dx in range(-1, 2):
    for dz in range(-1, 2):
        if dx or dz:
            put(500 + dx, G + 1, 314 + dz, "minecraft:cobblestone_wall" if (dx + dz) % 2 else "minecraft:mossy_cobblestone_wall")
put(500, G, 314, "minecraft:water")
put(500, G - 1, 314, "minecraft:water")
for (x, z) in ((483, 288), (514, 309), (497, 296)):
    put(x, G, z, "minecraft:campfire[lit=true,signal_fire=false]")   # embers still smoking under ash
    put(x, G + 1, z, "minecraft:air")
# path through the village from the west gate to the hall
for x in range(CX - R + 1, 494):
    for dz in (-1, 0, 1):
        if cells.get((x, G, CZ + dz), "").startswith("minecraft:cobblestone"):
            continue
        put(x, G, CZ + dz, "minecraft:dirt_path" if rng.random() < 0.7 else "minecraft:coarse_dirt")
        put(x, G + 1, CZ + dz, "minecraft:air")

# output one program
xs = [k[0] for k in cells]; ys = [k[1] for k in cells]; zs = [k[2] for k in cells]
x0, y0, z0 = min(xs), min(ys), min(zs)
ops = [{"op": "set", "at": [x - x0, y - y0, z - z0], "block": s} for (x, y, z), s in sorted(cells.items())]
prog = {"name": "ogre_village_ruin", "size": [max(xs) - x0 + 1, max(ys) - y0 + 1, max(zs) - z0 + 1], "ops": ops}
(HERE / "ogre_village_ruin.json").write_text(json.dumps(prog, separators=(",", ":")))
json.dump({"origin": [x0, y0, z0]}, open(HERE / "origin.json", "w"))
print(len(cells), [x0, y0, z0], prog["size"])
