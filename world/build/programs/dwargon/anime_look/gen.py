"""Dwargon anime look (S1 ep. 4 establishing shot): (a) cream gate with yellow accents, (b) tan/ochre rock skin on the
frontal mountain face, (c) one pale straight approach road. Pure block replacement of what is in the world (read in
cache/before_blocks.pkl), same shapes. Writes tile programs + plan.json + cache/after_blocks.pkl (simulated)."""
import json, math, pickle, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
B = pickle.load(open(HERE / "cache/before_blocks.pkl", "rb"))
(WH, WB, WI), (TH, TB, TI) = pickle.load(open(HERE / "cache/before.pkl", "rb"))
M = "minecraft:"


def h(*a):
    v = 2166136261
    for k in a:
        v = ((v ^ (k & 0xffffffff)) * 16777619) & 0xffffffff
    v ^= v >> 13
    v = (v * 0x5bd1e995) & 0xffffffff
    v ^= v >> 15
    return v / 0xffffffff


def vnoise(x, y, z, sx, sy, sz, seed):
    fx, fy, fz = x / sx, y / sy, z / sz
    ix, iy, iz = math.floor(fx), math.floor(fy), math.floor(fz)
    tx, ty, tz = [t * t * (3 - 2 * t) for t in (fx - ix, fy - iy, fz - iz)]

    def c(a, b, d):
        return h(seed, ix + a, iy + b, iz + d)

    def lerp(a, b, t):
        return a + (b - a) * t
    return lerp(lerp(lerp(c(0, 0, 0), c(1, 0, 0), tx), lerp(c(0, 1, 0), c(1, 1, 0), tx), ty),
                lerp(lerp(c(0, 0, 1), c(1, 0, 1), tx), lerp(c(0, 1, 1), c(1, 1, 1), tx), ty), tz)


def nm(s):
    return s.split("[")[0].split("{")[0]


def short(s):
    return nm(s).split(":")[-1]


def swap(s, new):
    base = s.split("{")[0]
    return M + new + base[len(nm(s)):]


def get(x, y, z):
    return B.get((x, y, z), M + "air")


def is_air(s):
    return nm(s) in (M + "air", M + "cave_air")


changes = {}


def put(p, s):
    if B.get(p) != s:
        changes[p] = s


# ---------------- (a) gate structure: cream walls, yellow accents (roof tiles, banners, iron, wood kept)
FACADE = (754, 806, -1384, -1377, 183)
TOWERS = [(750, 761, -1387, -1375, 203), (799, 810, -1387, -1375, 203)]


def in_gate(x, z, y=None):
    for x1, x2, z1, z2, ytop in [FACADE] + TOWERS:
        if x1 <= x <= x2 and z1 <= z <= z2 and (y is None or y <= ytop):
            return True
    return False


def cream(x, y, z):
    r = h(11, x, y, z)
    return M + ("quartz_bricks" if r < 0.55 else "calcite" if r < 0.85 else "smooth_sandstone")


GATE_MAP = {"stone_bricks": None, "cracked_stone_bricks": "calcite", "mossy_stone_bricks": "smooth_sandstone",
            "chiseled_stone_bricks": "chiseled_quartz_block", "tuff_bricks": "yellow_concrete",
            "polished_tuff": "yellow_concrete", "stone": "calcite"}
SIX = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
gate_n = collections.Counter()
for (x, y, z), s in B.items():
    if not in_gate(x, z, y):
        continue
    g = min(TH.get((x, z), 141), 148)
    n = short(s)
    if n not in GATE_MAP:
        continue
    # only blocks with an open face (structure stone fill also only above the old ground)
    if (n == "stone" and y < g - 2) or not any(is_air(get(x + a, y + b, z + c)) for a, b, c in SIX):
        continue
    new = cream(x, y, z) if GATE_MAP[n] is None else M + GATE_MAP[n]
    put((x, y, z), new)
    gate_n[short(new)] += 1
for x in (767, 793):  # brazier bases beside the arch
    if short(get(x, 151, -1376)) == "stone_bricks":
        put((x, 151, -1376), M + "cut_sandstone")
        gate_n["cut_sandstone"] += 1

# ---------------- (c) approach road: plaza, arch floor, avenue, causeway -> one pale cream road
ROADS = [(760, 800, -1376, -1366), (770, 790, -1384, -1377), (777, 783, -1365, -1336), (776, 783, -1335, -1298)]


def in_road(x, z):
    return any(a <= x <= b and c <= z <= d for a, b, c, d in ROADS)


ROAD_FULL = {"cobblestone", "stone", "tuff", "andesite", "polished_andesite", "mossy_cobblestone", "gravel",
             "dirt_path"}
EDGE_FULL = {"stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks"}
road_n = collections.Counter()


def road_state(x, z, s, edge):
    n = short(s)
    if n.endswith("_slab"):
        return swap(s, "cut_sandstone_slab" if (edge or n.startswith("stone_brick")) else "smooth_sandstone_slab")
    if n.endswith("_stairs"):
        return swap(s, "smooth_sandstone_stairs")
    if n.endswith("_wall"):
        return swap(s, "sandstone_wall")
    if n in EDGE_FULL or (edge and n in ROAD_FULL):
        return M + "cut_sandstone"
    if n in ROAD_FULL:
        return M + ("sandstone" if h(21, x, z) < 0.18 else "smooth_sandstone")
    return None


for x in range(756, 805):
    for z in range(-1384, -1297):
        if not in_road(x, z):
            continue
        t = TH.get((x, z))
        if t is None:
            continue
        if -1384 <= z <= -1377:  # arch floor only
            if short(get(x, 150, z)) == "polished_andesite":
                put((x, 150, z), M + "smooth_sandstone")
                road_n["arch_floor"] += 1
            continue
        if z >= -1376 and z <= -1366 and 760 <= x <= 800:
            edge = x in (760, 800) or z == -1366
        elif z >= -1365:
            edge = x in (777, 783)
        else:
            edge = x in (776, 783)
        for y in (t - 1, t, t + 1):
            s = get(x, y, z)
            ns = road_state(x, z, s, edge)
            if not ns:
                continue
            if y == t - 1:  # block under the top shows only beside slab steps
                above = get(x, y + 1, z)
                if not (is_air(above) or short(above).endswith("_slab")):
                    continue
            put((x, y, z), ns)
            road_n[short(ns)] += 1
        for y in range(136, t - 1):  # embankment / foundation faces of the raised road and plaza
            s = get(x, y, z)
            if short(s) not in ROAD_FULL | {"dirt", "coal_ore", "iron_ore", "grass_block"}:
                continue
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if in_road(nx, nz) or in_gate(nx, nz):
                    continue
                if is_air(get(nx, y, nz)) and y > TH.get((nx, nz), 999):
                    put((x, y, z), M + ("sandstone" if h(22, x, y, z) < 0.6 else "smooth_sandstone"))
                    road_n["embankment"] += 1
                    break

# ---------------- (b) tan/ochre rock skin on the frontal mountain face
CX, CZ, RX, RZ = 780, -1395, 64, 50
NATURAL = {"stone", "dirt", "grass_block", "coarse_dirt", "rooted_dirt", "andesite", "diorite", "granite", "tuff",
           "gravel", "clay", "snow_block", "powder_snow", "moss_block", "podzol", "mud", "calcite",
           "mossy_cobblestone", "coal_ore", "iron_ore", "copper_ore", "emerald_ore", "gold_ore", "lapis_ore",
           "redstone_ore", "diamond_ore", "c_ore", "silver_ore", "deepslate"}
PLANTS = {"short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "cornflower", "oxeye_daisy",
          "azure_bluet", "allium", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip", "lily_of_the_valley",
          "sweet_berry_bush", "pink_petals", "moss_carpet", "snow", "azalea", "flowering_azalea", "bush",
          "firefly_bush", "short_dry_grass", "tall_dry_grass", "leaf_litter", "wildflowers", "big_dripleaf",
          "big_dripleaf_stem", "small_dripleaf", "pumpkin"}
ROADISH = {"cobblestone", "tuff", "polished_andesite", "stone_bricks", "dirt_path", "mossy_cobblestone",
           "andesite_slab", "cobblestone_slab", "polished_andesite_slab", "stone_brick_slab", "stone_brick_wall",
           "polished_tuff", "tuff_bricks", "packed_mud", "mud_bricks", "andesite"}


def weight(x, z):
    d = math.hypot((x - CX) / RX, (z - CZ) / RZ)
    w = 1.0 if d < 0.72 else max(0.0, 1 - (d - 0.72) / 0.33)
    t = TH.get((x, z), 0)
    return w * max(0.0, min(1.0, (t - 147) / 6.0))  # the plain below the cliffs stays green


road_cols = set()
for (x, z), b in TB.items():
    if b and short(b) in ROADISH and TH.get((x, z), 999) <= 151:  # roads run on the plain / plaza level
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                road_cols.add((x + dx, z + dz))


def rock(x, y, z, top, edgey):
    n = vnoise(x + 0.35 * y, y, z, 9, 2.6, 9, 5)
    j = h(31, x, y, z)
    if top:
        n = min(1.0, n + 0.15)
    if edgey and j < 0.25:
        return M + ("granite" if j < 0.12 else "coarse_dirt")
    if n < 0.27:
        return M + ("terracotta" if j < 0.55 else "packed_mud" if j < 0.75 else "dripstone_block")
    if n < 0.52:
        return M + ("white_terracotta" if j < 0.5 else "sandstone" if j < 0.85 else "terracotta")
    return M + ("sandstone" if j < 0.55 else "smooth_sandstone" if j < 0.88 else "white_terracotta")


# outdoor air: open to the sky, plus a shallow flood (<= 6 steps) into overhangs and alcoves; never into the gate,
# the entrance hall or the cavern city behind it
def blocked(x, y, z):
    return in_gate(x, z) or (754 <= x <= 806 and z <= -1377 and y <= 190) or (x, z) not in TH


outdoor = set()
frontier = []
for (x, y, z), s in B.items():
    if is_air(s) and y > TH.get((x, z), 999):
        outdoor.add((x, y, z))
        frontier.append((x, y, z))
for _ in range(6):
    nxt = []
    for (x, y, z) in frontier:
        for a, b, c in SIX:
            q = (x + a, y + b, z + c)
            if q in outdoor or q not in B or not is_air(B[q]) or blocked(*q):
                continue
            outdoor.add(q)
            nxt.append(q)
    frontier = nxt

skin = set()
rock_n = collections.Counter()
for (x, y, z), s in B.items():
    if short(s) not in NATURAL or in_gate(x, z) or in_road(x, z) or (x, z) in road_cols:
        continue
    t = TH.get((x, z))
    if t is None or y > t:
        continue
    w = weight(x, z)
    if w <= 0:
        continue
    exposed = y == t or any((x + a, y + b, z + c) in outdoor for a, b, c in SIX)
    if not exposed:
        continue
    if w < 1 and vnoise(x, 0, z, 5, 1, 5, 9) * 0.6 + h(41, x, z) * 0.4 > w:
        continue
    ns = rock(x, y, z, y == t, w < 0.85)
    put((x, y, z), ns)
    skin.add((x, y, z))
    rock_n[short(ns)] += 1

# plants and snow on converted tops; natural trees rooted on converted ground
plant_n = collections.Counter()
for (x, y, z) in list(skin):
    if y != TH.get((x, z)):
        continue
    for dy in (1, 2):
        s = get(x, y + dy, z)
        if short(s) in PLANTS:
            put((x, y + dy, z), M + "air")
            plant_n[short(s)] += 1


for (x, y, z), s in B.items():  # loose snow layers anywhere on the frontal face, also in the faded edge
    if z > -1425 and short(s) == "snow" and weight(x, z) > 0 and not in_gate(x, z) and (x, y, z) not in changes:
        put((x, y, z), M + "air")
        plant_n["snow_edge"] += 1


def natural_tree(s):
    n = short(s)
    return (n.endswith("_log") and not n.startswith("stripped")) or (n.endswith("_leaves") and "persistent=false" in s)


seen = set()
for (x, y, z) in list(skin):
    if y != TH.get((x, z)) or weight(x, z) < 0.5 or not natural_tree(get(x, y + 1, z)) or (x, y + 1, z) in seen:
        continue
    comp, stack = [], [(x, y + 1, z)]
    seen.add((x, y + 1, z))
    while stack:
        p = stack.pop()
        comp.append(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    q = (p[0] + dx, p[1] + dy, p[2] + dz)
                    if q not in seen and natural_tree(get(*q)):
                        seen.add(q)
                        stack.append(q)
    if len(comp) < 400:
        for p in comp:
            put(p, M + "air")
        plant_n["tree_blocks"] += len(comp)

# ---------------- outputs
after = dict(B)
after.update(changes)
pickle.dump(after, open(HERE / "cache/after_blocks.pkl", "wb"))
xs = [p[0] for p in changes]
zs = [p[2] for p in changes]
T = 64
by = collections.defaultdict(dict)
for p, s in changes.items():
    by[((p[0] - min(xs)) // T, (p[2] - min(zs)) // T)][p] = s
tiles = []
for (i, k), cells in sorted(by.items()):
    ox, oy, oz = (min(p[a] for p in cells) for a in range(3))
    mx, my, mz = (max(p[a] for p in cells) for a in range(3))
    ops = [{"op": "set", "at": [p[0] - ox, p[1] - oy, p[2] - oz], "block": s} for p, s in sorted(cells.items())]
    name = f"dwargon_anime_{i}_{k}"
    prog = {"name": name, "size": [mx - ox + 1, my - oy + 1, mz - oz + 1], "ops": ops}
    (HERE / f"{name}.json").write_text(json.dumps(prog, separators=(",", ":")))
    tiles.append({"tile": f"{name}.json", "origin": [ox, oy, oz], "cells": len(cells)})
summary = {"changes": len(changes), "gate": dict(gate_n), "road": dict(road_n), "rock": dict(rock_n),
           "removed": dict(plant_n), "tiles": tiles}
json.dump(summary, open(HERE / "plan.json", "w"), indent=1)
print(json.dumps({k: v for k, v in summary.items() if k != "tiles"}), len(tiles), "tiles")
