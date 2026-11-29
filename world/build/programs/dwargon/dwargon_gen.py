"""Armed Nation Dwargon (anime S1 ep. 4-5), our Minecraft interpretation.

South cliff gate (z=-1377 face) + approach avenue/plaza, vaulted entrance hall with checkpoint, guardroom and cells,
a domed cavern city at floor y=150 inside the mountain (Tensura mod dwarf_village pieces as houses/shops/smithies),
the palace with Gazel's throne hall at the back, Kaijin's FORMER workshop, and the mod's dwarf_arena under the city.
Writes tiled programs + plan.json. Mod NBTs are referenced by path only (C:/ttl/tensura-structures, not in the repo).
"""
import json, math, pickle, random, sys
from pathlib import Path

sys.path.insert(0, "C:/ttl/r2-src/tools"); sys.path.insert(0, "C:/ttl/r2-src/tools/forge")
import program  # noqa
from blueprint import parse_state  # noqa

HERE = Path(__file__).resolve().parent
H, TB, BI, W = pickle.load(open("C:/ttl/r2-src/world/build/jura_tools/dwargon_hm.pkl", "rb"))
MOD = "C:/ttl/tensura-structures/data/tensura/structure/dwarf_village/"
rng = random.Random(1390)
F = 150                      # city floor block; walking level 151
cells = {}


def put(x, y, z, s):
    cells[(x, y, z)] = s


def fill(x1, y1, z1, x2, y2, z2, s):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for z in range(min(z1, z2), max(z1, z2) + 1):
                cells[(x, y, z)] = s


AIR = "minecraft:air"
SB = "minecraft:stone_bricks"; PA = "minecraft:polished_andesite"; CSB = "minecraft:chiseled_stone_bricks"
TBR = "minecraft:tuff_bricks"; PT = "minecraft:polished_tuff"; DT = "minecraft:deepslate_tiles"
STONE = "minecraft:stone"


def mixed_wall(x, y, z):
    r = (x * 73856093 ^ y * 19349663 ^ z * 83492791) % 100
    return "minecraft:cracked_stone_bricks" if r < 8 else ("minecraft:mossy_stone_bricks" if r < 11 else SB)


# ---------------------------------------------------------------------------------------------------------------
# 1. cavern mask: rounded-rectangle footprint, dome ceiling, >= 6 rock cover; ravine columns stay open to the sky
CX, CZ, AX, AZ = 782, -1460, 47, 40
cav = {}
RAVINE = set()
for x in range(CX - AX, CX + AX + 1):
    for z in range(CZ - AZ, CZ + AZ + 1):
        r = (abs(x - CX) / AX) ** 4 + (abs(z - CZ) / AZ) ** 4
        if r > 1 or (x, z) not in H:
            continue
        h = H[(x, z)]
        dome = F + 1 + int(12 + 22 * (1 - r) ** 0.6)
        if h < F + 12:            # ravine crossing the cavern: give it a rock roof (plug) at dome height
            RAVINE.add((x, z))
            cav[(x, z)] = dome
            continue
        top = min(dome, h - 7)
        if top < F + 9:
            continue
        cav[(x, z)] = top
# only keep the main connected blob (from the centre)
seen, stack = set(), [(CX, CZ)]
while stack:
    p = stack.pop()
    if p in seen or p not in cav:
        continue
    seen.add(p)
    stack += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
cav = {p: v for p, v in cav.items() if p in seen}

# hall (gate -> cavern) footprint
HALL_X1, HALL_X2, HALL_Z1, HALL_Z2 = 770, 790, -1425, -1381   # interior
HALL_TOP = 172

# foundation + shell: fill from y=128 to floor under cavern+hall, solid rock shell 3 thick around the void
void = dict(cav)
for x in range(HALL_X1, HALL_X2 + 1):
    for z in range(HALL_Z1, HALL_Z2 + 1):
        void[(x, z)] = max(void.get((x, z), 0), HALL_TOP) if void.get((x, z)) != 999 else 999
for (x, z), top in void.items():
    for y in range(128, F):
        put(x, y, z, STONE)
for (x, z), top in list(void.items()):
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            p = (x + dx, z + dz)
            if p in void or p not in H:
                continue
            t = top if top != 999 else F + 20
            for y in range(F, min(t + 3, max(H[p], F)) + 1):
                cells.setdefault((p[0], y, p[1]), STONE)   # seal natural caves next to the city; surface untouched
# ceiling shell: 3 blocks of rock above the dome where natural caves might leak in
for (x, z), top in cav.items():
    if top == 999:
        continue
    for y in range(top + 1, (top + 4) if (x, z) in RAVINE else min(top + 4, H[(x, z)] - 1) + 1):
        put(x, y, z, STONE)

# carve the voids
for (x, z), top in cav.items():
    t = top if top != 999 else max(H[(x, z)], F + 30)
    for y in range(F + 1, t + 1):
        put(x, y, z, AIR)
    put(x, F, z, STONE)

# ---------------------------------------------------------------------------------------------------------------
# 2. city floor: worn natural stone with paved streets
for (x, z) in cav:
    r = rng.random()
    put(x, F, z, "minecraft:andesite" if r < 0.25 else ("minecraft:tuff" if r < 0.35 else STONE))


def pave(x1, z1, x2, z2, edge=True):
    for x in range(min(x1, x2), max(x1, x2) + 1):
        for z in range(min(z1, z2), max(z1, z2) + 1):
            if (x, z) not in cav and not (HALL_X1 <= x <= HALL_X2 and HALL_Z1 <= z <= HALL_Z2):
                continue
            onedge = edge and (x in (min(x1, x2), max(x1, x2)) or z in (min(z1, z2), max(z1, z2)))
            put(x, F, z, SB if onedge else (PA if (x + z) % 5 else "minecraft:andesite"))


pave(777, -1478, 783, -1421)          # main street (gate -> palace)
pave(738, -1452, 826, -1446)          # cross street
pave(742, -1474, 776, -1470)          # west lane to the arena stair
for dx in range(-9, 10):
    for dz in range(-9, 10):
        if dx * dx + dz * dz <= 81 and (780 + dx, -1449 + dz) in cav:
            put(780 + dx, F, -1449 + dz, PA if (dx * dx + dz * dz) % 7 else "minecraft:polished_tuff")

# ---------------------------------------------------------------------------------------------------------------
# 3. mod pieces (jigsaw -> neighbour block, black glass filler -> stone)
_piece_cache = {}


def piece(name):
    if name not in _piece_cache:
        bp = program.load_structure(MOD + name + ".nbt")
        blocks = dict(bp.blocks)
        for p, s in list(blocks.items()):
            if s.startswith("minecraft:jigsaw"):
                x, y, z = p
                nb = [blocks.get(q) for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z))]
                nb = [n for n in nb if n and "jigsaw" not in n and "air" not in n]
                blocks[p] = max(set(nb), key=nb.count) if nb and y == 0 else AIR
            elif s.startswith("minecraft:black_stained_glass"):
                blocks[p] = STONE
            elif s.startswith("minecraft:structure_void"):
                del blocks[p]
        _piece_cache[name] = (bp.size, blocks)
    return _piece_cache[name]


def stamp(name, ox, oy, oz, rot=0):
    """rot = clockwise quarter turns seen from above; (ox, oz) is the min corner of the rotated footprint."""
    (sx, sy, sz), blocks = piece(name)
    for (x, y, z), s in blocks.items():
        rx, rz = x, z
        w, l = sx, sz
        for _ in range(rot % 4):
            rx, rz = l - 1 - rz, rx
            w, l = l, w
        put(ox + rx, oy + y, oz + rz, program.rotate_state(s, rot))
    return (sx, sz) if rot % 2 == 0 else (sz, sx)


def door_side(name):
    (sx, sy, sz), blocks = piece(name)
    for (x, y, z), s in blocks.items():
        if "_door" in s and "half=lower" in s:
            return parse_state(s)[1].get("facing"), (x, z)
    return None, None


# houses: (piece, min corner x, z, rot)  -- floors at F (piece y=0 replaces the floor)
LAYOUT = [
    ("building/dwarf_house_large_1", 757, -1442, 0), ("building/dwarf_house_small_1", 768, -1431, 0),
    ("building/dwarf_house_small_3", 768, -1440, 0), ("building/dwarf_library_1", 748, -1440, 0),
    ("building/dwarf_house_large_2", 789, -1442, 0), ("building/dwarf_house_small_2", 805, -1440, 0),
    ("building/dwarf_village_butcher_1", 805, -1432, 0), ("building/dwarf_house_small_4", 815, -1440, 0),
    ("building/dwarf_smithy_1", 758, -1477, 0),       # Kaijin's FORMER workshop (anchor 768,-1474)
    ("building/dwarf_house_small_5", 746, -1466, 0), ("building/dwarf_house_small_6", 746, -1460, 0),
    ("building/dwarf_smithy_2", 789, -1477, 0), ("building/dwarf_village_guard_1", 805, -1466, 0),
    ("building/dwarf_library_2", 816, -1466, 0), ("building/dwarf_house_small_1", 805, -1476, 0),
]
SHOPS = [("plaza/dwarf_village_shop_1", 766, -1458), ("plaza/dwarf_village_shop_5", 788, -1458),
         ("plaza/dwarf_village_shop_3", 766, -1445), ("plaza/dwarf_village_shop_7", 788, -1445),
         ("plaza/dwarf_village_shop_2", 740, -1445), ("plaza/dwarf_village_shop_4", 815, -1445)]
placed = []
for name, x, z, rot in LAYOUT + [(n, x, z, 0) for n, x, z in SHOPS]:
    (sx, sy, sz), _ = piece(name)
    w, l = (sx, sz) if rot % 2 == 0 else (sz, sx)
    fp = [(x + i, z + j) for i in range(w) for j in range(l)]
    if not all(p in cav for p in fp):
        print("skip (outside cavern)", name, x, z)
        continue
    if any(min(cav[p], 999) < F + sy + 2 for p in fp):
        print("skip (ceiling)", name, x, z)
        continue
    stamp(name, x, F, z, rot)
    placed.append({"piece": name, "x": x, "z": z, "rot": rot, "size": [w, sy, l]})
stamp("plaza/dwarf_village_fountain", 778, F, -1451)

# densify: pack more mod houses into free floor (2-block lanes between, streets/plaza/palace kept clear)
occ = set()
def mark(x1, z1, x2, z2, m=0):
    for x in range(min(x1, x2) - m, max(x1, x2) + m + 1):
        for z in range(min(z1, z2) - m, max(z1, z2) + m + 1):
            occ.add((x, z))
mark(776, -1480, 784, -1420); mark(737, -1453, 827, -1445); mark(741, -1475, 777, -1469)
mark(770, -1459, 790, -1439); mark(750, -1502, 810, -1479, 1); mark(736, -1480, 748, -1472)
for pl in placed:
    mark(pl["x"], pl["z"], pl["x"] + pl["size"][0] - 1, pl["z"] + pl["size"][2] - 1, 2)
FILLERS = ["building/dwarf_house_small_%d" % i for i in range(1, 7)] + ["building/dwarf_village_butcher_2",
           "building/dwarf_village_butcher_3", "building/dwarf_village_shepherd", "building/dwarf_village_guard_2",
           "building/dwarf_house_large_1", "building/dwarf_house_large_2", "building/dwarf_library_1",
           "building/dwarf_village_prison"]
frng = random.Random(77)
for z in range(-1500, -1418, 2):
    for x in range(734, 830, 2):
        name = frng.choice(FILLERS)
        rot = frng.randrange(4)
        (sx, sy, sz), _ = piece(name)
        w, l = (sx, sz) if rot % 2 == 0 else (sz, sx)
        fp = [(x + i, z + j) for i in range(w) for j in range(l)]
        if any(q in occ or q not in cav or q in RAVINE for q in fp):
            continue
        if any(cav[q] < F + sy + 2 for q in fp):
            continue
        stamp(name, x, F, z, rot)
        placed.append({"piece": name, "x": x, "z": z, "rot": rot, "size": [w, sy, l], "filler": True})
        mark(x, z, x + w - 1, z + l - 1, 2)

# ---------------------------------------------------------------------------------------------------------------
# 4. palace: two mod royal towers flanking Gazel's throne hall (purple tile floor after ep. 5 still)
PX1, PX2, PZ1, PZ2 = 769, 791, -1501, -1481
for x in range(PX1, PX2 + 1):
    for z in range(PZ1, PZ2 + 1):
        edge = x in (PX1, PX2) or z in (PZ1, PZ2)
        for y in range(F, F + 13):
            put(x, y, z, (mixed_wall(x, y, z) if y > F else SB) if edge else AIR)
        # purpur tiles with darker grid
        put(x, F, z, SB if edge else ("minecraft:purpur_pillar" if (x - PX1) % 4 == 0 or (z - PZ1) % 4 == 0
                                      else "minecraft:purpur_block"))
        put(x, F + 13, z, DT)
for y in range(F + 14, F + 17):  # stepped roof
    k = y - (F + 13)
    for x in range(PX1 + 2 * k, PX2 - 2 * k + 1):
        for z in range(PZ1 + k, PZ2 - k + 1):
            put(x, y, z, DT if (x in (PX1 + 2 * k, PX2 - 2 * k) or z in (PZ1 + k, PZ2 - k)) else STONE)
for x in range(PX1 + 1, PX2):               # crenellation band
    put(x, F + 12, PZ2, CSB if x % 2 else SB)
# entrance (south wall z=PZ2) 5 wide x 7 tall with arch
for x in range(777, 784):
    for y in range(F + 1, F + 8):
        put(x, y, PZ2, AIR)
put(776, F + 8, PZ2, "minecraft:stone_brick_stairs[facing=east,half=top]")
put(784, F + 8, PZ2, "minecraft:stone_brick_stairs[facing=west,half=top]")
for x in range(777, 784):
    put(x, F + 8, PZ2, CSB)
# interior pillars, banners, red carpet, dais + throne
for z in range(PZ2 - 4, PZ1 + 3, -5):
    for x in (PX1 + 4, PX2 - 4):
        for y in range(F + 1, F + 13):
            put(x, y, z, "minecraft:polished_deepslate" if y < F + 12 else CSB)
        put(x, F + 6, z + 1, "minecraft:red_wall_banner[facing=south]")
for z in range(PZ1 + 5, PZ2):
    for x in (779, 780, 781):
        put(x, F + 1, z, "minecraft:red_carpet")
for x in range(774, 787):
    for z in range(PZ1 + 1, PZ1 + 5):
        put(x, F + 1, z, "minecraft:polished_deepslate")
        if z <= PZ1 + 2:
            put(x, F + 2, z, "minecraft:polished_deepslate")
for x in range(775, 786):
    put(x, F + 2, PZ1 + 3, "minecraft:polished_deepslate_stairs[facing=south]")
    put(x, F + 1, PZ1 + 5, "minecraft:polished_deepslate_stairs[facing=south]")
put(780, F + 3, PZ1 + 2, "minecraft:gold_block")
put(780, F + 4, PZ1 + 2, "minecraft:quartz_stairs[facing=south]")      # Gazel's seat
put(780, F + 4, PZ1 + 1, "minecraft:gold_block"); put(780, F + 5, PZ1 + 1, "minecraft:gold_block")
put(780, F + 6, PZ1 + 1, "minecraft:red_wool")
put(779, F + 4, PZ1 + 2, "minecraft:gold_block"); put(781, F + 4, PZ1 + 2, "minecraft:gold_block")
for x in (776, 784):
    put(x, F + 3, PZ1 + 2, "minecraft:lantern")
for x in range(PX1 + 2, PX2 - 1, 3):          # side windows facing the cavern (glass panes)
    for y in (F + 4, F + 5, F + 6):
        put(x, y, PZ2, "minecraft:glass_pane")
for z in range(PZ1 + 3, PZ2 - 2, 4):
    for x in (PX1 + 1, PX2 - 1):
        put(x, F + 9, z, "minecraft:lantern")
for x in range(PX1 + 3, PX2 - 2, 6):
    for z in range(PZ1 + 4, PZ2 - 2, 6):
        put(x, F + 12, z, "minecraft:chain"); put(x, F + 11, z, "minecraft:lantern[hanging=true]")
stamp("building/dwarf_royal_tower", 754, F, -1499)
stamp("building/dwarf_royal_tower", 794, F, -1499)
pave(777, -1480, 783, -1479)

# ---------------------------------------------------------------------------------------------------------------
# 5. entrance hall (vault, checkpoint, guardroom, cells) and the gate facade
for x in range(HALL_X1 - 3, HALL_X2 + 4):
    for z in range(HALL_Z1, HALL_Z2 + 1):
        inside = HALL_X1 <= x <= HALL_X2
        for y in range(F, HALL_TOP + 4):
            if not inside:
                if (x, y, z) not in cells or cells[(x, y, z)] == AIR and (x, z) not in cav:
                    put(x, y, z, mixed_wall(x, y, z) if y <= HALL_TOP - 4 else STONE)
                continue
            # vault: walls straight to 164, barrel arc to 172
            off = min(x - HALL_X1, HALL_X2 - x)
            rise = 164 + int(round(math.sqrt(max(0, 10.5 ** 2 - (x - 780) ** 2)) * 8 / 10.5))
            if y == F:
                put(x, y, z, SB if x in (HALL_X1, HALL_X2) else (PA if (x + z) % 3 else "minecraft:andesite"))
            elif y <= rise:
                put(x, y, z, AIR)
            else:
                put(x, y, z, SB if y <= rise + 1 else STONE)
# pillars along the hall
for z in range(HALL_Z2 - 6, HALL_Z1 + 2, -8):
    for x in (HALL_X1 + 1, HALL_X2 - 2):
        for dx in (0, 1):
            for y in range(F + 1, 165):
                put(x + dx, y, z, PA if y < 164 else CSB)
                put(x + dx, y, z - 1, PA if y < 164 else CSB)
        put(x, F + 5, z + 1, "minecraft:lantern"); put(x + 1, F + 5, z + 1, "minecraft:lantern")
for z in range(HALL_Z2 - 4, HALL_Z1, -8):
    for y in range(166, 173):
        put(780, y, z, "minecraft:chain")
    put(780, 165, z, "minecraft:lantern[hanging=true]")
# checkpoint at z=-1395: low wall with iron-bar gates, 5-wide passage, two booths
CPZ = -1395
for x in range(HALL_X1, HALL_X2 + 1):
    if 778 <= x <= 782:
        continue
    put(x, F + 1, CPZ, SB); put(x, F + 2, CPZ, "minecraft:stone_brick_wall")
for x in (777, 783):
    for y in range(F + 1, F + 5):
        put(x, y, CPZ, PA)
    put(x, F + 5, CPZ, "minecraft:lantern")
for bx in (772, 786):                     # guard booths 3x3
    for x in range(bx, bx + 3):
        for z in range(CPZ - 3, CPZ):
            for y in range(F + 1, F + 4):
                edge = x in (bx, bx + 2) or z in (CPZ - 3, CPZ - 1)
                put(x, y, z, (SB if y != F + 2 else "minecraft:glass_pane") if edge else AIR)
            put(x, F + 4, z, "minecraft:stone_brick_slab")
    put(bx + 1, F + 1, CPZ - 3, AIR); put(bx + 1, F + 2, CPZ - 3, AIR)
# guardroom east (Kaido's post)  x 791..801, z -1404..-1396, door at hall wall x=790
for x in range(791, 802):
    for z in range(-1404, -1395):
        for y in range(F, F + 7):
            edge = x in (791, 801) or z in (-1404, -1396) or y in (F, F + 6)
            put(x, y, z, (SB if y in (F, F + 6) else mixed_wall(x, y, z)) if edge else AIR)
        put(x, F, z, "minecraft:spruce_planks")
for y in (F + 1, F + 2):
    put(790, y, -1400, AIR); put(791, y, -1400, AIR)
put(796, F + 1, -1400, "minecraft:spruce_planks"); put(797, F + 1, -1400, "minecraft:spruce_planks")
put(795, F + 1, -1400, "minecraft:spruce_stairs[facing=east]")
put(800, F + 1, -1403, "minecraft:barrel[facing=up]"); put(800, F + 1, -1397, "minecraft:barrel[facing=up]")
put(796, F + 5, -1400, "minecraft:lantern[hanging=true]")
# cells west x 759..769, z -1406..-1394: corridor + 3 barred cells (ep. 4-5 prison)
for x in range(759, 770):
    for z in range(-1406, -1393):
        for y in range(F, F + 6):
            edge = x in (759, 769) or z in (-1406, -1394) or y in (F, F + 5)
            put(x, y, z, (SB if y in (F, F + 5) else mixed_wall(x, y, z)) if edge else AIR)
for y in (F + 1, F + 2):
    put(769, y, -1400, AIR); put(770, y, -1400, AIR)
for cz in (-1405, -1401, -1397):       # cells along the west side, bars toward corridor x=764
    for z in range(cz, cz + 3):
        for y in range(F + 1, F + 5):
            put(764, y, z, "minecraft:iron_bars")
    for x in range(760, 764):
        for y in range(F + 1, F + 5):
            if cz + 3 < -1394:
                put(x, y, cz + 3, SB)
    put(760, F + 3, cz + 1, "minecraft:sea_lantern")     # high "window" light like the barred window still
    put(761, F + 1, cz + 1, "minecraft:white_carpet")
put(766, F + 4, -1400, "minecraft:lantern[hanging=true]")

# gate facade (front z=-1377..-1380), towers, banners, arch
FX1, FX2, FZ1, FZ2 = 754, 806, -1384, -1377
for x in range(FX1, FX2 + 1):
    for z in range(FZ1, FZ2 + 1):
        g = min(H.get((x, z), 141), 148)
        for y in range(g - 2, 183):
            put(x, y, z, mixed_wall(x, y, z) if z == FZ2 else STONE)
        if z == FZ2:
            put(x, 183, z, CSB if x % 2 else AIR)
            put(x, 182, z, SB)
for x in range(FX1, FX2 + 1):            # bands
    put(x, 158, FZ2, TBR); put(x, 176, FZ2, TBR)
# arch opening 21 wide (x 770..790), up to 174 at the crown
for x in range(770, 791):
    crown = 164 + int(round(math.sqrt(max(0, 10.5 ** 2 - (x - 780) ** 2)) * 10 / 10.5))
    for z in range(FZ1, FZ2 + 1):
        for y in range(F + 1, crown + 1):
            put(x, y, z, AIR)
        put(x, F, z, PA)
        put(x, crown + 1, z, CSB if z == FZ2 else SB)
    put(x, crown + 2, FZ2, PT)
# open gate leaves (dark oak, iron studs) folded against the hall walls
for z in range(-1386, -1381):
    for y in range(F + 1, 166):
        put(770, y, z, "minecraft:dark_oak_planks" if (y + z) % 6 else "minecraft:iron_block")
        put(790, y, z, "minecraft:dark_oak_planks" if (y + z) % 6 else "minecraft:iron_block")
# towers
for tx in (750, 799):
    for x in range(tx, tx + 12):
        for z in range(-1387, -1374):
            g = min(H.get((x, z), 141), 148)
            edge = x in (tx, tx + 11) or z in (-1387, -1375)
            for y in range(g - 2, 193):
                put(x, y, z, mixed_wall(x, y, z) if edge else STONE)
            if edge:
                put(x, 193, z, CSB if (x + z) % 2 else AIR)
    for y in range(194, 203):                  # pyramid roof, deepslate tiles (blue-grey slate)
        k = y - 194
        for x in range(tx + k, tx + 12 - k):
            for z in range(-1387 + k, -1374 - k):
                put(x, y, z, DT if (x in (tx + k, tx + 11 - k) or z in (-1387 + k, -1375 - k)) else STONE)
    put(tx + 5, 203, -1381, "minecraft:lightning_rod")
    for y in (168, 169, 184, 185):              # arrow slits
        put(tx + 5, y, -1375, "minecraft:iron_bars"); put(tx + 6, y, -1375, "minecraft:iron_bars")
# giant banners (red with yellow emblem) between arch and towers
for bx in (763, 793):
    for x in range(bx, bx + 5):
        for y in range(160, 175):
            put(x, y, FZ2 + 1, "minecraft:red_wool")
        put(x, 175, FZ2 + 1, "minecraft:dark_oak_fence")
    for x, y in ((bx + 2, 172), (bx + 1, 171), (bx + 2, 171), (bx + 3, 171), (bx + 2, 170), (bx + 2, 169),
                 (bx + 1, 167), (bx + 2, 167), (bx + 3, 167), (bx + 2, 166), (bx + 2, 165), (bx + 2, 164)):
        put(x, y, FZ2 + 1, "minecraft:yellow_wool")
    for x in (bx, bx + 2, bx + 4):
        put(x, 159, FZ2 + 1, "minecraft:red_wool")
# braziers either side of the arch
for x in (767, 793):
    put(x, F + 1, FZ2 + 1, "minecraft:stone_bricks"); put(x, F + 2, FZ2 + 1, "minecraft:campfire[lit=true]")

# ---------------------------------------------------------------------------------------------------------------
# 6. approach: plaza at y=150 (z -1376..-1366) and an avenue ramp down to the plain (half-slab steps)
for x in range(760, 801):
    for z in range(-1376, -1365):
        g = H.get((x, z), 141)
        for y in range(min(g, F) - 4, F):
            put(x, y, z, STONE)
        edge = x in (760, 800) or z == -1366
        put(x, F, z, SB if edge else (PA if (x + z) % 4 else "minecraft:andesite"))
        for y in range(F + 1, F + 6):
            if (x, y, z) not in cells:
                put(x, y, z, AIR)
        if edge and not (776 <= x <= 784):
            put(x, F + 1, z, "minecraft:stone_brick_wall")
# queue lanes (travellers waiting, ep. 4)
for z in range(-1374, -1366, 2):
    for x in (772, 788):
        put(x, F + 1, z, "minecraft:dark_oak_fence")
for z in range(-1373, -1366, 2):
    for x in (772, 788):
        put(x, F + 1, z, "minecraft:dark_oak_fence")
put(769, F + 1, -1372, "minecraft:barrel[facing=up]"); put(769, F + 2, -1372, "minecraft:lantern")
put(791, F + 1, -1370, "minecraft:spruce_planks"); put(791, F + 2, -1370, "minecraft:lantern")
# notice board
put(765, F + 1, -1368, "minecraft:dark_oak_fence"); put(765, F + 2, -1368, "minecraft:dark_oak_planks")
put(765, F + 2, -1367, 'minecraft:dark_oak_wall_sign[facing=south]{front_text:{messages:[\'"Armed Nation"\',\'"Dwargon"\',\'"Entry checks"\',\'"at the gate"\']}}')
# avenue: from plaza edge z=-1365 down to ground (141) with half steps, 7 wide (777..783)
z = -1365
h2 = 2 * F - 1          # half-block units; 299 -> bottom slab at 150
while True:
    hh = h2 / 2.0
    for x in range(777, 784):
        g = H.get((x, z), 141)
        top = int(math.floor(hh))
        if hh > g:
            for y in range(g - 1, top + 1):
                put(x, y, z, STONE)
        edge = x in (777, 783)
        if h2 % 2 == 1:
            put(x, top + 1, z, "minecraft:stone_brick_slab[type=bottom]" if edge else "minecraft:polished_andesite_slab[type=bottom]")
        else:
            put(x, top, z, SB if edge else PA)
        for y in range(top + (2 if h2 % 2 == 1 else 1), top + 5):
            put(x, y, z, AIR)
    if hh <= H.get((780, z), 141) + 0.5:
        break
    h2 -= 1
    z += 1
AVENUE_END = z
for zz in range(z, -1335):            # level stretch to the worldgen road end
    for x in range(777, 784):
        g = H.get((x, zz), 141)
        put(x, g, zz, SB if x in (777, 783) else PA)
        for y in range(g + 1, g + 4):
            put(x, y, zz, AIR)

# ---------------------------------------------------------------------------------------------------------------
# 7. lights: lantern posts on streets, crystal clusters + glowstone in the dome
for z in range(-1424, -1478, -7):
    for x in (776, 784):
        if (x, z) in cav:
            put(x, F + 1, z, "minecraft:stone_brick_wall"); put(x, F + 2, z, "minecraft:stone_brick_wall")
            put(x, F + 3, z, "minecraft:lantern")
for x in range(742, 826, 8):
    for z in (-1453, -1445):
        if (x, z) in cav and (x, F + 1, z) not in cells:
            put(x, F + 1, z, "minecraft:stone_brick_wall"); put(x, F + 2, z, "minecraft:lantern")
for (x, z), top in cav.items():
    if top == 999:
        continue
    if (x * 7 + z * 13) % 37 == 0:
        put(x, top + 1, z, "minecraft:glowstone")
    elif (x * 11 + z * 5) % 53 == 0:
        put(x, top, z, "tensura:medium_quality_magic_crystal_block[facing=down]")
    elif (x * 3 + z * 17) % 61 == 0 and top > F + 20:
        for y in range(top - 5, top + 1):
            put(x, y, z, "minecraft:chain")
        put(x, top - 6, z, "minecraft:lantern[hanging=true]")
# signs (labels)
put(768, F + 1, -1456, 'minecraft:oak_sign[rotation=8]{front_text:{messages:[\'"Kaijin\\\'s"\',\'"former workshop"\',\'"(moved to"\',\'"the Jura forest)"\']}}')
put(780, F + 1, -1478, 'minecraft:oak_sign[rotation=8]{front_text:{messages:[\'""\',\'"Royal Palace"\',\'"of Dwargon"\',\'""\']}}')

# ---------------------------------------------------------------------------------------------------------------
# 8. dwarf_arena (mod boss room) under the city, reached by a stair from the west lane
AO = (748, 120, -1470)
stamp("building/dwarf_arena", *AO)
for y in range(122, 126):             # break the arena's west entrance wall
    for z in (-1446, -1445, -1444):
        put(748, y, z, AIR)
for x in range(738, 748):             # landing corridor
    for z in range(-1447, -1442):
        for y in range(121, 127):
            edge = z in (-1447, -1443) or y in (121, 126)
            put(x, y, z, (SB if y == 121 else STONE) if edge else AIR)
    put(x, 121, -1445, PA)
# stair: walking level from 151 at z=-1476 down to 122 at z=-1447 (x 739..741)
for k in range(0, 30):
    zz = -1476 + k
    wy = 151 - k
    for x in range(738, 743):
        edge = x in (738, 742)
        for y in range(wy - 2, wy + 5):
            if edge:
                put(x, y, zz, STONE)
            elif y == wy - 1:
                put(x, y, zz, SB)
            elif y >= wy:
                put(x, y, zz, AIR if y < wy + 4 else STONE)
        if k % 6 == 3:
            put(739, wy + 3, zz, "minecraft:lantern[hanging=true]")
for x in range(739, 742):              # the step floor itself is a stair (high side north = uphill)
    for k in range(1, 30):
        put(x, 150 - k, -1476 + k, "minecraft:stone_brick_stairs[facing=north]")
for x in range(738, 748):              # access from the west lane into the stair head
    for z in range(-1478, -1474):
        for y in range(F + 1, F + 5):
            if 739 <= x and -1477 <= z <= -1475:
                put(x, y, z, AIR)
        put(x, F, z, SB)
put(743, F + 1, -1478, 'minecraft:oak_sign[rotation=8]{front_text:{messages:[\'"Arena"\',\'"(below)"\',\'""\',\'""\']}}')

# ---------------------------------------------------------------------------------------------------------------
# 9. output: tiles of 64x64 columns
tiles = {}
for (x, y, z), s in cells.items():
    tiles.setdefault(((x - 700) // 64, (z + 1520) // 64), {})[(x, y, z)] = s
plan = []
for f in HERE.glob("tile_*.json"):
    f.unlink()
for (tx, tz), tc in sorted(tiles.items()):
    x0, z0 = min(k[0] for k in tc), min(k[2] for k in tc)
    y0 = min(k[1] for k in tc)
    sx = max(k[0] for k in tc) - x0 + 1; sz = max(k[2] for k in tc) - z0 + 1; sy = max(k[1] for k in tc) - y0 + 1
    ops = []
    colz = {}
    for (x, y, z), s in tc.items():
        colz.setdefault((x, z), {})[y] = s
    for (x, z), ycol in sorted(colz.items()):
        ys = sorted(ycol)
        i = 0
        while i < len(ys):
            j = i
            while j + 1 < len(ys) and ys[j + 1] == ys[j] + 1 and ycol[ys[j + 1]] == ycol[ys[i]]:
                j += 1
            a = [x - x0, ys[i] - y0, z - z0]
            ops.append({"op": "set", "at": a, "block": ycol[ys[i]]} if i == j else
                       {"op": "fill", "from": a, "to": [x - x0, ys[j] - y0, z - z0], "block": ycol[ys[i]]})
            i = j + 1
    name = f"tile_{tx}_{tz}.json"
    (HERE / name).write_text(json.dumps({"name": f"dwargon_t{tx}_{tz}", "size": [sx, sy, sz], "ops": ops},
                                        separators=(",", ":")))
    plan.append({"tile": name, "origin": [x0, y0, z0], "cells": len(tc), "ops": len(ops)})
json.dump({"cells": len(cells), "cavern_columns": len(cav), "pieces": placed, "avenue_end_z": AVENUE_END,
           "tiles": plan}, open(HERE / "plan.json", "w"), indent=1)
above = sum(1 for (x, y, z), st in cells.items() if st != AIR and (x, z) in H and y > H[(x, z)]
            and not (FX1 - 5 <= x <= FX2 + 5 and -1388 <= z <= -1330))
print("solid cells above terrain away from the gate:", above)
print(json.dumps({"cells": len(cells), "cav": len(cav), "pieces": len(placed), "tiles": len(plan),
                  "max_tile_cells": max(p["cells"] for p in plan)}))
