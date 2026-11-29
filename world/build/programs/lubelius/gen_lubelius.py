"""Holy Empire Lubelius - outer precinct of the Western Holy Church (HQ grounds, great cathedral, Holy Temple).
Own program. Box origin world (-3804, 61, -858); ground top block local y=6 (world 67).
Axis east->west along local z=68 (world z=-790): east gate (Blumund road side) -> HQ square -> cathedral -> Holy Temple
-> west gate -> mountain path. The Inner Sanctum is a separate, higher build on the Sacred Mountain."""
import random, sys, math
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P, house, cone

G = 6
p = P("lubelius_holy_precinct", [137, 72, 137])
W, Q, QB, PIL = "minecraft:calcite", "minecraft:smooth_quartz", "minecraft:quartz_bricks", "minecraft:quartz_pillar"
ROOF, ROOFB = "minecraft:deepslate_tile_stairs", "minecraft:deepslate_tiles"
GOLD = "minecraft:gold_block"
BLUEG, LBLUEG = "minecraft:blue_stained_glass_pane", "minecraft:light_blue_stained_glass_pane"

def found(x1, z1, x2, z2, b="minecraft:stone_bricks"):
    p.fill([x1, 0, z1], [x2, G, z2], b)

# ---- processional avenue + square ----
p.path([[136, 68], [6, 68]], G + 1, 9, "minecraft:air"); p.path([[136, 68], [6, 68]], G + 2, 9, "minecraft:air")
p.path([[136, 68], [6, 68]], G, 9, "minecraft:polished_andesite")
p.path([[136, 68], [6, 68]], G, 5, QB)
p.fill([90, G, 57], [120, G, 79], "minecraft:polished_andesite"); p.clear([90, G + 1, 57], [120, G + 4, 79])
for x in range(92, 120, 4):
    for z in range(59, 79, 4):
        p.set([x, G, z], QB)
# obelisk in the square
found(104, 66, 106, 70)
p.fill([104, G + 1, 66], [106, G + 1, 70], "minecraft:polished_andesite")
p.fill([105, G + 2, 67], [105, G + 12, 69], Q) if False else None
p.fill([105, G + 2, 68], [105, G + 14, 68], Q)
p.set([105, G + 15, 68], GOLD)
for x in (104, 106):
    for z in (66, 70):
        p.set([x, G + 2, z], "minecraft:lantern")

# ---- east gate: twin white pylons + arch over the avenue ----
for z1 in (59, 73):
    found(122, z1, 127, z1 + 4)
    p.fill([122, G + 1, z1], [127, G + 18, z1 + 4], W)
    p.fill([122, G + 1, z1], [127, G + 2, z1 + 4], "minecraft:polished_andesite")
    for x in (122, 127):
        p.fill([x, G + 3, z1], [x, G + 18, z1], PIL); p.fill([x, G + 3, z1 + 4], [x, G + 18, z1 + 4], PIL)
    p.fill([122, G + 19, z1], [127, G + 19, z1 + 4], QB)
    p.roof([121, G + 20, z1 - 1], [128, 0, z1 + 5], "hip", ROOF, fill=ROOFB)
    p.set([124, G + 10, z1 + (0 if z1 == 59 else 4)], "minecraft:air")
p.fill([122, G + 13, 64], [127, G + 16, 72], W)
p.fill([122, G + 12, 64], [127, G + 12, 72], "minecraft:quartz_slab[type=top]")
p.fill([122, G + 16, 64], [127, G + 16, 72], GOLD)
for z in (64, 72):
    p.set([121, G + 11, z], "minecraft:white_wall_banner[facing=east]")

# ---- Church HQ wings (north + south of the square) ----
def wing(x1, z1, x2, z2, door_side):
    found(x1, z1, x2, z2)
    p.fill([x1, G + 1, z1], [x2, G + 12, z2], W)
    p.clear([x1 + 1, G + 1, z1 + 1], [x2 - 1, G + 11, z2 - 1])
    p.fill([x1 + 1, G, z1 + 1], [x2 - 1, G, z2 - 1], "minecraft:polished_diorite")
    for fl in (G + 4, G + 8):
        p.fill([x1 + 1, fl, z1 + 1], [x2 - 1, fl, z2 - 1], "minecraft:birch_planks")
    p.fill([x1, G + 12, z1], [x2, G + 12, z2], QB)
    for x in range(x1, x2 + 1, 4):
        p.fill([x, G + 1, z1], [x, G + 11, z1], PIL); p.fill([x, G + 1, z2], [x, G + 11, z2], PIL)
    for fl in (G + 1, G + 5, G + 9):
        p.windows([x1, fl, z1], [x2, fl + 2, z1], "minecraft:glass_pane", spacing=2, margin=1, bottom=0, height=2) if False else None
        for x in range(x1 + 2, x2 - 1, 4):
            for zz in (z1, z2):
                p.fill([x, fl + 1, zz], [x, fl + 2, zz], LBLUEG)
    p.roof([x1 - 1, G + 13, z1 - 1], [x2 + 1, 0, z2 + 1], "hip", ROOF, fill=ROOFB)
    dz = z2 if door_side == "south" else z1
    mx = (x1 + x2) // 2
    p.clear([mx - 1, G + 1, dz], [mx + 1, G + 3, dz])
    p.fill([mx - 2, G + 4, dz], [mx + 2, G + 4, dz], GOLD)
    # stairs to upper floors (inner ladder well)
    for y in range(G + 1, G + 9):
        p.set([x1 + 1, y, (z1 + z2) // 2], "minecraft:ladder[facing=east]")
    p.clear([x1 + 1, G + 4, (z1 + z2) // 2], [x1 + 1, G + 4, (z1 + z2) // 2]) if False else None
    p.set([x1 + 1, G + 4, (z1 + z2) // 2], "minecraft:ladder[facing=east]"); p.set([x1 + 1, G + 8, (z1 + z2) // 2], "minecraft:ladder[facing=east]")
    # furniture: long tables, shelves
    for x in range(x1 + 4, x2 - 3, 6):
        p.fill([x, G + 1, z1 + 4], [x + 2, G + 1, z1 + 4], "minecraft:spruce_slab[type=top]") if False else None
        p.fill([x, G + 1, (z1 + z2) // 2], [x + 2, G + 1, (z1 + z2) // 2], "minecraft:bookshelf")
    for x in range(x1 + 3, x2 - 2, 6):
        p.set([x, G + 3, z1 + 3], "minecraft:lantern[hanging=true]")
wing(92, 42, 118, 54, "south")
wing(92, 82, 118, 94, "north")

# ---- great cathedral ----
CX1, CX2 = 36, 86            # nave x-extent (east facade at x=86)
NZ1, NZ2 = 60, 76            # nave z-extent
AZ1, AZ2 = 52, 84            # with aisles
NH = G + 28                  # nave wall top
found(CX1 - 9, AZ1 - 8, CX2 + 4, AZ2 + 8)
# aisles (lower)
p.fill([CX1, G + 1, AZ1], [CX2, G + 12, AZ2], W)
# nave (tall)
p.fill([CX1, G + 13, NZ1], [CX2, NH, NZ2], W)
# hollow interior
p.clear([CX1 + 1, G + 1, AZ1 + 1], [CX2 - 1, G + 11, AZ2 - 1])
p.clear([CX1 + 1, G + 1, NZ1 + 1], [CX2 - 1, NH - 1, NZ2 - 1])
p.fill([CX1 + 1, G, AZ1 + 1], [CX2 - 1, G, AZ2 - 1], "minecraft:polished_diorite")
for x in range(CX1 + 2, CX2 - 1, 2):
    for z in range(AZ1 + 2, AZ2 - 1, 2):
        if (x + z) % 4 == 0:
            p.set([x, G, z], QB)
# arcade columns between nave and aisles
for x in range(CX1 + 4, CX2 - 3, 5):
    for z in (NZ1, NZ2):
        p.fill([x, G + 1, z], [x, NH - 1, z], PIL)
        p.set([x, G + 12, z], GOLD)
    for z in (NZ1, NZ2):
        p.clear([x + 1, G + 1, z], [x + 4, G + 9, z]) if x + 4 < CX2 else None
# clerestory + aisle windows (tall blue lancets)
for x in range(CX1 + 3, CX2 - 2, 5):
    for z in (AZ1, AZ2):
        p.fill([x, G + 3, z], [x + 1, G + 9, z], BLUEG)
    for z in (NZ1, NZ2):
        p.fill([x, G + 22, z], [x + 1, NH - 3, z], LBLUEG)
# buttresses
for x in range(CX1 + 2, CX2 - 1, 5):
    for z, dz in ((AZ1 - 1, -1), (AZ2 + 1, 1)):
        p.fill([x, G + 1, z], [x, G + 10, z], QB)
        p.fill([x, G + 1, z + dz], [x, G + 6, z + dz], QB)
# roofs
p.roof([CX1 - 1, NH + 1, NZ1 - 1], [CX2 + 1, 0, NZ2 + 1], "gable", ROOF, axis="x", fill=W)
p.roof([CX1, G + 13, AZ1 - 1], [CX2, 0, NZ1 - 1], "shed", ROOF, axis="x")
for x in range(CX1, CX2 + 1):
    for k in range(0, NZ1 - AZ1):
        p.set([x, G + 13 + k, AZ2 + 1 - k], f"{ROOF}[facing=north,half=bottom]")
# transept (x 52..60) full height, crossing tower with spire
TX1, TX2 = 52, 60
p.fill([TX1, G + 1, AZ1 - 6], [TX2, NH, AZ2 + 6], W)
p.clear([TX1 + 1, G + 1, AZ1 - 5], [TX2 - 1, NH - 1, AZ2 + 5])
p.fill([TX1 + 1, G, AZ1 - 5], [TX2 - 1, G, AZ2 + 5], "minecraft:polished_diorite")
p.roof([TX1 - 1, NH + 1, AZ1 - 7], [TX2 + 1, 0, AZ2 + 7], "gable", ROOF, axis="z", fill=W)
for z in (AZ1 - 6, AZ2 + 6):   # transept end windows + side doors (exits)
    p.fill([55, G + 8, z], [57, NH - 4, z], LBLUEG)
    p.clear([55, G + 1, z], [57, G + 4, z])
    p.fill([54, G + 5, z], [58, G + 5, z], GOLD)
p.fill([53, NH + 1, 64], [59, NH + 12, 72], W) if False else None
p.cyl([56, 68], NH + 1, NH + 12, 3.5, W)
p.cyl([56, 68], NH + 3, NH + 10, 2.5, "minecraft:air")
for (dx, dz) in ((0, -3), (0, 3), (-3, 0), (3, 0)):
    p.fill([56 + dx, NH + 5, 68 + dz], [56 + dx, NH + 8, 68 + dz], LBLUEG)
cone(p, 56, 68, NH + 13, 4.5, ROOFB, steep=3)
for tx in (TX1, TX2):
    p.clear([tx, G + 1, AZ1 + 1], [tx, G + 11, AZ2 - 1])
    p.clear([tx, G + 1, NZ1 + 1], [tx, NH - 1, NZ2 - 1])
# apse (west): half drum + half dome
for x in range(CX1 - 7, CX1 + 1):
    for z in range(NZ1 - 1, NZ2 + 2):
        d = math.hypot(x - CX1, z - 68)
        if d <= 7:
            p.fill([x, G + 1, z], [x, G + 18, z], W if d > 5.6 else "minecraft:air")
            p.set([x, G, z], "minecraft:polished_diorite")
p.op(op="sphere", center=[CX1, G + 18, 68], radius=7, block=ROOFB, hollow=True, half="upper")
for (x, z) in ((CX1 - 6, 65), (CX1 - 6, 71), (CX1 - 4, 62), (CX1 - 4, 74), (CX1 - 7, 68)):
    p.fill([x, G + 5, z], [x, G + 12, z], BLUEG)
p.clear([CX1, G + 1, NZ1 + 1], [CX1, G + 17, NZ2 - 1])
# altar + sanctuary
p.fill([CX1 - 4, G + 1, 64], [CX1 - 1, G + 1, 72], "minecraft:quartz_bricks")
p.fill([CX1 - 4, G + 2, 66], [CX1 - 3, G + 2, 70], GOLD)
p.fill([CX1 - 5, G + 2, 68], [CX1 - 5, G + 9, 68], GOLD)
p.fill([CX1 - 5, G + 7, 66], [CX1 - 5, G + 7, 70], GOLD)
for z in (64, 72):
    p.fill([CX1 - 2, G + 2, z], [CX1 - 2, G + 3, z], "minecraft:end_rod")
# pews in the nave
for x in range(CX1 + 3, CX2 - 6, 2):
    if TX1 - 1 <= x <= TX2 + 1:
        continue
    for z in list(range(NZ1 + 2, 66)) + list(range(71, NZ2 - 1)):
        p.set([x, G + 1, z], "minecraft:spruce_stairs[facing=east]")
p.fill([CX1 + 1, G + 1, 66], [CX2 - 1, G + 1, 70], "minecraft:blue_carpet")
p.fill([CX1 + 1, G + 1, 67], [CX2 - 1, G + 1, 69], "minecraft:white_carpet")
# chandeliers
for x in range(CX1 + 6, CX2 - 3, 10):
    p.fill([x, NH - 6, 68], [x, NH - 1, 68], "minecraft:chain")
    p.set([x, NH - 7, 68], "minecraft:lantern[hanging=true]")
# facade (east, x = CX2): twin towers + portal + rose window
for z1 in (AZ1 - 2, AZ2 - 6):
    found(CX2 - 4, z1, CX2 + 3, z1 + 8)
    p.fill([CX2 - 4, G + 1, z1], [CX2 + 3, G + 38, z1 + 8], W)
    p.clear([CX2 - 3, G + 1, z1 + 1], [CX2 + 2, G + 37, z1 + 7])
    for (x, z) in ((CX2 - 4, z1), (CX2 + 3, z1), (CX2 - 4, z1 + 8), (CX2 + 3, z1 + 8)):
        p.fill([x, G + 1, z], [x, G + 38, z], QB)
    for y in (G + 14, G + 24, G + 32):
        p.fill([CX2 + 3, y, z1 + 3], [CX2 + 3, y + 4, z1 + 5], LBLUEG)
    p.fill([CX2 - 4, G + 38, z1], [CX2 + 3, G + 38, z1 + 8], QB)
    cone(p, CX2 - 0.5, z1 + 4, G + 39, 5.5, ROOFB, steep=3)
p.fill([CX2, G + 1, 58], [CX2 + 3, NH + 4, 78], W)           # facade wall in front of the nave
p.roof([CX2, NH + 5, 58], [CX2 + 3, 0, 78], "gable", "minecraft:quartz_stairs", axis="x", fill=W) if False else None
p.fill([CX2 + 3, G + 1, 58], [CX2 + 3, G + 2, 78], "minecraft:polished_andesite")
p.clear([CX2 - 1, G + 1, 65], [CX2 + 3, G + 9, 71])           # portal 7 wide
p.fill([CX2 - 1, G, 65], [CX2 + 3, G, 71], QB)
for z in (64, 72):
    p.fill([CX2 + 3, G + 1, z], [CX2 + 3, G + 10, z], PIL)
p.fill([CX2 + 3, G + 10, 64], [CX2 + 3, G + 11, 72], GOLD)
for dy in range(-4, 5):                                    # rose window
    for dz in range(-4, 5):
        d = math.hypot(dy, dz)
        if d <= 4.3:
            blk = GOLD if d < 1 else ("minecraft:blue_stained_glass" if d > 3.2 else ("minecraft:light_blue_stained_glass" if (dy + dz) % 2 else "minecraft:white_stained_glass"))
            p.set([CX2 + 3, G + 19 + dy, 68 + dz], blk)
            p.clear([CX2 - 1, G + 19 + dy, 68 + dz], [CX2 + 2, G + 19 + dy, 68 + dz]) if d <= 4.3 else None
p.fill([CX2 + 3, NH + 5, 62], [CX2 + 3, NH + 9, 74], W) if False else None
for k in range(0, 9):                                       # stepped gable crown above the rose
    p.fill([CX2 + 3, NH + 1 + k, 60 + k], [CX2 + 3, NH + 1 + k, 76 - k], W)
p.set([CX2 + 3, NH + 10, 68], GOLD)

# ---- Holy Temple (west, beyond the apse): podium, colonnade, dome; Pontifical office inside ----
HX1, HX2, HZ1, HZ2 = 8, 22, 58, 78
found(HX1 - 2, HZ1 - 2, HX2 + 2, HZ2 + 2)
p.fill([HX1 - 2, G + 1, HZ1 - 2], [HX2 + 2, G + 1, HZ2 + 2], "minecraft:polished_andesite")
p.fill([HX1 - 1, G + 2, HZ1 - 1], [HX2 + 1, G + 2, HZ2 + 1], QB)
p.fill([HX1 + 3, G + 3, HZ1 + 3], [HX2 - 3, G + 14, HZ2 - 3], W)
p.clear([HX1 + 4, G + 3, HZ1 + 4], [HX2 - 4, G + 13, HZ2 - 4])
for x in range(HX1 - 1, HX2 + 2, 3):
    for z in (HZ1 - 1, HZ2 + 1):
        p.fill([x, G + 3, z], [x, G + 12, z], PIL)
for z in range(HZ1 - 1, HZ2 + 2, 3):
    for x in (HX1 - 1, HX2 + 1):
        p.fill([x, G + 3, z], [x, G + 12, z], PIL)
p.fill([HX1 - 1, G + 13, HZ1 - 1], [HX2 + 1, G + 13, HZ2 + 1], QB)
p.fill([HX1 - 1, G + 14, HZ1 - 1], [HX2 + 1, G + 14, HZ2 + 1], Q)
p.op(op="sphere", center=[15, G + 15, 68], radius=6, block=W, hollow=True, half="upper")
p.set([15, G + 22, 68], GOLD)
p.fill([15, G + 23, 68], [15, G + 24, 68], "minecraft:end_rod")
p.clear([HX2 - 3, G + 3, 66], [HX2 - 3, G + 6, 70])           # east door (from the cathedral side)
p.clear([HX1 + 3, G + 3, 66], [HX1 + 3, G + 6, 70])           # west door (to the mountain path)
p.fill([HX1 + 5, G + 3, 64], [HX1 + 5, G + 3, 72], "minecraft:spruce_planks") if False else None
p.fill([13, G + 3, 66], [17, G + 3, 70], "minecraft:blue_carpet")
p.fill([12, G + 3, 62], [12, G + 5, 62], "minecraft:bookshelf"); p.fill([12, G + 3, 74], [12, G + 5, 74], "minecraft:bookshelf")
p.set([15, G + 12, 68], "minecraft:lantern[hanging=true]")
p.fill([15, G + 13, 68], [15, G + 14, 68], "minecraft:chain")
for x in (HX1 - 2, HX2 + 2):                                   # steps up the podium on the avenue
    pass
p.fill([HX2 + 3, G + 1, 64], [HX2 + 3, G + 1, 72], "minecraft:quartz_stairs[facing=west]")
p.fill([HX2 + 2, G + 2, 64], [HX2 + 2, G + 2, 72], "minecraft:quartz_stairs[facing=west]")
p.fill([HX1 - 3, G + 1, 64], [HX1 - 3, G + 1, 72], "minecraft:quartz_stairs[facing=east]")
p.fill([HX1 - 2, G + 2, 64], [HX1 - 2, G + 2, 72], "minecraft:quartz_stairs[facing=east]")
p.clear([HX1 - 1, G + 3, 64], [HX1 + 2, G + 6, 72]); p.clear([HX2 - 2, G + 3, 64], [HX2 + 1, G + 6, 72])
for x in range(HX1 - 1, HX2 + 2):
    if x in (HX1 - 1, HX2 + 1):
        continue
p.clear([HX1 - 1, G + 3, 66], [HX1 - 1, G + 6, 70]); p.clear([HX2 + 1, G + 3, 66], [HX2 + 1, G + 6, 70])

# path between apse and temple / around the apse to the transept doors
p.path([[25, 68], [27, 68]], G, 7, QB)
p.path([[56, AZ1 - 7], [56, 40], [40, 40], [26, 50], [26, 68]], G, 3, "minecraft:polished_andesite")
p.path([[56, AZ2 + 7], [56, 96], [40, 96], [26, 86], [26, 68]], G, 3, "minecraft:polished_andesite")
p.path([[56, AZ1 - 7], [56, 40], [90, 40], [105, 40], [105, 57]], G, 3, "minecraft:polished_andesite")
p.path([[56, AZ2 + 7], [56, 96], [105, 96], [105, 79]], G, 3, "minecraft:polished_andesite")
# west gate (small arch) + path start north to the mountain trail head
for z1 in (62, 72):
    found(2, z1, 4, z1 + 2)
    p.fill([2, G + 1, z1], [4, G + 10, z1 + 2], W)
    p.set([3, G + 11, z1 + 1], "minecraft:lantern")
p.fill([2, G + 8, 65], [4, G + 10, 71], W)
p.fill([2, G + 7, 65], [4, G + 7, 71], "minecraft:quartz_slab[type=top]")
# garden lawns with white flowers
for (x1, z1, x2, z2) in ((62, 36, 86, 44), (62, 92, 86, 100)):
    p.scatter([x1, G + 1, z1], [x2, G + 1, z2], "minecraft:lily_of_the_valley", 0.15, seed=x1 + z1)

prog = p.dump(r"C:\ttl\r2-src\world\build\programs\lubelius\lubelius_precinct.json")
print(len(prog["ops"]), "ops")
