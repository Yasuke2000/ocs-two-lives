"""Marris, royal capital of the Kingdom of Falmuth (pre-invasion, King Edmaris era). Own program.
Box origin world (-2184, 60, -1554); ground (top grass) at local y=6 = world 66."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P, house, cone

G = 6
p = P("marris_falmuth_capital", [136, 50, 112])
rng = random.Random(1956)
SB, CAL, SS = "minecraft:stone_bricks", "minecraft:calcite", "minecraft:smooth_sandstone"
ROOF = "minecraft:deepslate_tile_stairs"; ROOFB = "minecraft:deepslate_tiles"
STYLES = [
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:dark_oak_log", "roof": "minecraft:dark_oak_stairs"},
    {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:spruce_log", "roof": "minecraft:spruce_stairs"},
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:spruce_log", "roof": "minecraft:brick_stairs"},
    {"wall": "minecraft:calcite", "frame": "minecraft:dark_oak_log", "roof": "minecraft:deepslate_tile_stairs"},
    {"wall": "minecraft:mud_bricks", "frame": "minecraft:dark_oak_log", "roof": "minecraft:dark_oak_stairs"},
]

# ---- streets ----
def street(pts, w, block):
    p.path(pts, G + 1, w, "minecraft:air")
    p.path(pts, G + 2, w, "minecraft:air")
    p.path(pts, G, w, block)
street([[0, 56], [135, 56]], 5, "minecraft:cobblestone")
street([[68, 46], [68, 111]], 5, "minecraft:cobblestone")
for pts in ([[8, 80], [127, 80]], [[34, 8], [34, 103]], [[102, 8], [102, 103]], [[8, 30], [39, 30]], [[97, 30], [127, 30]]):
    street(pts, 3, "minecraft:packed_mud")
# market plaza + fountain at the crossing
p.cyl([68, 56], G + 1, G + 3, 11, "minecraft:air")
p.cyl([68, 56], G, G, 11, "minecraft:polished_andesite")
p.cyl([68, 56], G, G, 9, "minecraft:stone_bricks")
p.cyl([68, 56], G - 1, G + 1, 3.5, "minecraft:stone_bricks")
p.cyl([68, 56], G, G + 1, 2.5, "minecraft:water")
p.fill([68, G - 1, 56], [68, G + 3, 56], "minecraft:chiseled_stone_bricks")
p.set([68, G + 4, 56], "minecraft:lantern")
for i, (sx, sz) in enumerate([(60, 47), (76, 47), (60, 65), (76, 65)]):
    p.fill([sx - 1, G + 1, sz], [sx + 1, G + 1, sz], "minecraft:spruce_slab")  # market stall counters
    for cx in (sx - 1, sx + 1):
        p.fill([cx, G + 2, sz], [cx, G + 3, sz], "minecraft:spruce_fence")
    p.fill([sx - 1, G + 4, sz], [sx + 1, G + 4, sz], ["minecraft:red_wool", "minecraft:white_wool", "minecraft:blue_wool"][i % 3])

# ---- town wall with towers and three gatehouses ----
X1, X2, Z1, Z2 = 6, 129, 6, 105
for (a, b) in (((X1, Z1), (X2, Z1 + 1)), ((X1, Z2 - 1), (X2, Z2)), ((X1, Z1), (X1 + 1, Z2)), ((X2 - 1, Z1), (X2, Z2))):
    p.fill([a[0], 0, a[1]], [b[0], G, b[1]], SB)
    p.fill([a[0], G + 1, a[1]], [b[0], G + 7, b[1]], SB)
    p.fill([a[0], G + 1, a[1]], [b[0], G + 1, b[1]], "minecraft:andesite")
for x in range(X1, X2 + 1, 2):
    p.set([x, G + 8, Z1], SB); p.set([x, G + 8, Z2], SB)
for z in range(Z1, Z2 + 1, 2):
    p.set([X1, G + 8, z], SB); p.set([X2, G + 8, z], SB)

def tower(cx, cz, s=4, top=G + 15):
    p.fill([cx - s, 0, cz - s], [cx + s, G, cz + s], SB)
    p.walls([cx - s, G + 1, cz - s], [cx + s, top, cz + s], SB)
    p.clear([cx - s + 1, G + 1, cz - s + 1], [cx + s - 1, top, cz + s - 1])
    p.fill([cx - s + 1, top, cz - s + 1], [cx + s - 1, top, cz + s - 1], "minecraft:spruce_planks")
    p.roof([cx - s - 1, top + 1, cz - s - 1], [cx + s + 1, 0, cz + s + 1], "hip", ROOF, fill=ROOFB)
    # arrow slits
    for yy in (G + 5, G + 10):
        p.set([cx, yy, cz - s], "minecraft:air"); p.set([cx, yy, cz + s], "minecraft:air")
        p.set([cx - s, yy, cz], "minecraft:air"); p.set([cx + s, yy, cz], "minecraft:air")

for cx, cz in ((X1 + 1, Z1 + 1), (X2 - 1, Z1 + 1), (X1 + 1, Z2 - 1), (X2 - 1, Z2 - 1), (X1 + 1, 82), (X2 - 1, 82), (34, Z2 - 1), (102, Z2 - 1)):
    tower(cx, cz)

def gate(axis, c, w0):
    """Gatehouse across the wall; opening 5 wide, 5 high, centred on c."""
    if axis == "x":
        p.fill([w0 - 3, 0, c - 6], [w0 + 4, G, c + 6], SB)
        p.fill([w0 - 3, G + 1, c - 6], [w0 + 4, G + 11, c + 6], SB)
        p.clear([w0 - 3, G + 1, c - 2], [w0 + 4, G + 5, c + 2])
        p.fill([w0 - 3, G, c - 2], [w0 + 4, G, c + 2], "minecraft:cobblestone")
        for x in range(w0 - 3, w0 + 5, 2):
            for z in (c - 6, c + 6):
                p.set([x, G + 12, z], SB)
        for z in range(c - 6, c + 7, 2):
            for x in (w0 - 3, w0 + 4):
                p.set([x, G + 12, z], SB)
    else:
        p.fill([c - 6, 0, w0 - 3], [c + 6, G, w0 + 4], SB)
        p.fill([c - 6, G + 1, w0 - 3], [c + 6, G + 11, w0 + 4], SB)
        p.clear([c - 2, G + 1, w0 - 3], [c + 2, G + 5, w0 + 4])
        p.fill([c - 2, G, w0 - 3], [c + 2, G, w0 + 4], "minecraft:cobblestone")
        for x in range(c - 6, c + 7, 2):
            for z in (w0 - 3, w0 + 4):
                p.set([x, G + 12, z], SB)
        for z in range(w0 - 3, w0 + 5, 2):
            for x in (c - 6, c + 6):
                p.set([x, G + 12, z], SB)

gate("x", 56, X1)        # west gate
gate("x", 56, X2 - 1)    # east gate
gate("z", 68, Z2 - 1)    # south gate
for (bx, bz) in ((X1 - 5, 52), (X1 - 5, 60), (X2 + 5, 52), (X2 + 5, 60), (63, Z2 + 6), (73, Z2 + 6)):
    p.fill([bx, G + 1, bz], [bx, G + 2, bz], "minecraft:stone_brick_wall")
    p.set([bx, G + 3, bz], "minecraft:lantern")
# royal banners on the gate faces (blue/white colours are our interpretation)
for (x, z, f) in ((X1 - 4, 52, "west"), (X1 - 4, 60, "west"), (X2 + 5, 52, "east"), (X2 + 5, 60, "east"), (63, Z2 + 5, "south"), (73, Z2 + 5, "south")):
    p.set([x, G + 9, z], f"minecraft:blue_wall_banner[facing={f}]")

# ---- royal castle (inner ward) ----
CX1, CX2, CZ1, CZ2 = 40, 96, 8, 46
p.fill([CX1, 0, CZ1], [CX2, G, CZ2], SB)
p.fill([CX1 + 2, G, CZ1 + 2], [CX2 - 2, G, CZ2 - 2], "minecraft:polished_andesite")
p.clear([CX1 + 2, G + 1, CZ1 + 2], [CX2 - 2, G + 3, CZ2 - 2])
for a, b in (((CX1, CZ1), (CX2, CZ1 + 1)), ((CX1, CZ2 - 1), (CX2, CZ2)), ((CX1, CZ1), (CX1 + 1, CZ2)), ((CX2 - 1, CZ1), (CX2, CZ2))):
    p.fill([a[0], G + 1, a[1]], [b[0], G + 10, b[1]], SB)
for x in range(CX1, CX2 + 1, 2):
    p.set([x, G + 11, CZ2], SB); p.set([x, G + 11, CZ1], SB)
for z in range(CZ1, CZ2 + 1, 2):
    p.set([CX1, G + 11, z], SB); p.set([CX2, G + 11, z], SB)
for cx, cz in ((CX1, CZ1), (CX2, CZ1), (CX1, CZ2), (CX2, CZ2)):
    p.cyl([cx, cz], 0, G + 16, 3.5, SB)
    p.cyl([cx, cz], G + 1, G + 15, 2.5, "minecraft:air")
    p.cyl([cx, cz], G + 16, G + 16, 2.5, "minecraft:spruce_planks")
    cone(p, cx, cz, G + 17, 4.5, ROOFB)
# inner gate (south, onto the main street)
p.fill([63, 0, CZ2 + 1], [73, G, CZ2 + 2], SB)
p.fill([63, G + 1, CZ2 + 1], [64, G + 12, CZ2 + 2], SB); p.fill([72, G + 1, CZ2 + 1], [73, G + 12, CZ2 + 2], SB)
p.fill([65, G + 6, CZ2 - 1], [71, G + 12, CZ2 + 2], SB)
p.clear([66, G + 1, CZ2 - 1], [70, G + 5, CZ2 + 2])
p.fill([66, G, CZ2 - 1], [70, G, CZ2 + 2], "minecraft:cobblestone")
p.set([63, G + 13, CZ2 + 1], "minecraft:blue_banner"); p.set([73, G + 13, CZ2 + 1], "minecraft:blue_banner")
p.path([[68, CZ2], [68, 38]], G, 5, "minecraft:stone_bricks")

# palace: great hall (x 50..86, z 24..38) with a cream & gold throne room inside
HX1, HX2, HZ1, HZ2, HT = 50, 86, 24, 38, G + 16
p.fill([HX1, 0, HZ1], [HX2, G, HZ2], SB)
p.fill([HX1, G + 1, HZ1], [HX2, HT, HZ2], CAL)
p.fill([HX1 + 1, G + 1, HZ1 + 1], [HX2 - 1, HT - 1, HZ2 - 1], SS)                  # cream inner skin
p.clear([HX1 + 2, G + 1, HZ1 + 2], [HX2 - 2, HT - 1, HZ2 - 2])
p.fill([HX1 + 2, G, HZ1 + 2], [HX2 - 2, G, HZ2 - 2], "minecraft:polished_diorite")
p.fill([HX1, G + 1, HZ1], [HX2, G + 2, HZ1], "minecraft:polished_andesite")      # plinth
p.fill([HX1, G + 1, HZ2], [HX2, G + 2, HZ2], "minecraft:polished_andesite")
p.fill([HX1, G + 1, HZ1], [HX1, G + 2, HZ2], "minecraft:polished_andesite")
p.fill([HX2, G + 1, HZ1], [HX2, G + 2, HZ2], "minecraft:polished_andesite")
for x in range(HX1, HX2 + 1, 6):                                                   # pilasters
    p.fill([x, G + 3, HZ1], [x, HT, HZ1], "minecraft:quartz_pillar"); p.fill([x, G + 3, HZ2], [x, HT, HZ2], "minecraft:quartz_pillar")
for zz in (HZ1, HZ1 + 1, HZ2 - 1, HZ2):
    p.windows([HX1, G + 4, zz], [HX2, G + 12, zz], "minecraft:glass_pane", spacing=4, width=2, height=6, bottom=1, margin=2)
p.fill([HX1 + 2, HT - 1, HZ1 + 2], [HX2 - 2, HT - 1, HZ2 - 2], "minecraft:dark_oak_planks")  # ceiling
p.fill([HX1 + 2, HT - 2, HZ1 + 2], [HX2 - 2, HT - 2, HZ1 + 2], "minecraft:gold_block")       # gilded cornice
p.fill([HX1 + 2, HT - 2, HZ2 - 2], [HX2 - 2, HT - 2, HZ2 - 2], "minecraft:gold_block")
for x in range(HX1 + 5, HX2 - 3, 6):                                                   # columns + red drapes
    for z in (HZ1 + 4, HZ2 - 4):
        p.fill([x, G + 1, z], [x, HT - 2, z], "minecraft:quartz_pillar")
        p.set([x, HT - 3, z], "minecraft:gold_block")
    for z in (HZ1 + 2, HZ2 - 2):
        p.fill([x + 3, G + 4, z], [x + 3, G + 11, z], "minecraft:red_wool")
for x in range(HX1 + 8, HX2 - 6, 8):                                                   # chandeliers
    p.fill([x, HT - 3, 31], [x, HT - 2, 31], "minecraft:chain")
    p.set([x, HT - 4, 31], "minecraft:lantern[hanging=true]")
p.fill([HX1 + 3, G + 1, 30], [HX2 - 6, G + 1, 32], "minecraft:red_carpet")             # carpet to the throne (east end)
p.fill([HX2 - 5, G + 1, 28], [HX2 - 2, G + 1, 34], "minecraft:polished_diorite")        # dais
p.fill([HX2 - 3, G + 2, 29], [HX2 - 2, G + 2, 33], "minecraft:polished_diorite")
p.fill([HX2 - 5, G + 2, 30], [HX2 - 4, G + 2, 32], "minecraft:red_carpet")
p.set([HX2 - 3, G + 3, 31], "minecraft:quartz_stairs[facing=east]")                   # throne
p.fill([HX2 - 2, G + 3, 31], [HX2 - 2, G + 5, 31], "minecraft:gold_block")
p.set([HX2 - 3, G + 3, 30], "minecraft:gold_block"); p.set([HX2 - 3, G + 3, 32], "minecraft:gold_block")
p.fill([HX2 - 2, G + 6, 29], [HX2 - 2, G + 12, 29], "minecraft:blue_wool"); p.fill([HX2 - 2, G + 6, 33], [HX2 - 2, G + 12, 33], "minecraft:blue_wool")
for z, f in ((27, "south"), (35, "north")):                                         # benches with green cushions
    for x in range(HX1 + 4, HX2 - 8, 4):
        p.set([x, G + 1, z], f"minecraft:dark_oak_stairs[facing={f}]")
        p.set([x + 1, G + 1, z], "minecraft:green_carpet")
# main entrance on the south facade, centred x=68, with a porch
p.clear([66, G + 1, HZ2 - 1], [70, G + 6, HZ2])
p.fill([66, G + 7, HZ2 - 1], [70, G + 7, HZ2], "minecraft:chiseled_quartz_block")
p.fill([65, G, HZ2 + 1], [71, G, HZ2 + 3], "minecraft:polished_andesite")
for x in (64, 72):
    p.fill([x, G + 1, HZ2 + 1], [x, G + 8, HZ2 + 3], "minecraft:quartz_pillar")
p.fill([63, G + 9, HZ2 + 1], [73, G + 9, HZ2 + 4], "minecraft:smooth_quartz")
p.fill([66, G + 1, 33], [70, G + 1, HZ2 - 1], "minecraft:red_carpet")
# west side door of the hall (second exit)
p.clear([HX1, G + 1, 30], [HX1 + 1, G + 3, 32])
p.roof([HX1 - 1, HT + 1, HZ1 - 1], [HX2 + 1, 0, HZ2 + 1], "gable", ROOF, axis="x", fill=CAL)
for cx, cz in ((HX1, HZ1), (HX2, HZ1), (HX1, HZ2), (HX2, HZ2)):
    p.cyl([cx, cz], 0, HT + 6, 2.5, CAL)
    p.fill([cx, HT + 2, cz], [cx, HT + 3, cz], "minecraft:glass")
    cone(p, cx, cz, HT + 7, 3.5, ROOFB)
# keep tower behind the hall (x 62..74, z 12..24)
KX1, KX2, KZ1, KZ2, KT = 62, 74, 12, 24, G + 30
p.fill([KX1, 0, KZ1], [KX2, G, KZ2], SB)
p.walls([KX1, G + 1, KZ1], [KX2, KT, KZ2], CAL)
p.clear([KX1 + 1, G + 1, KZ1 + 1], [KX2 - 1, KT - 1, KZ2 - 1])
p.fill([KX1 + 1, G, KZ1 + 1], [KX2 - 1, G, KZ2 - 1], "minecraft:polished_andesite")
for x in (KX1, KX2):
    for z in (KZ1, KZ2):
        p.fill([x, G + 1, z], [x, KT, z], SB)
for yy in range(G + 8, KT - 2, 7):
    p.windows([KX1, yy, KZ1], [KX2, yy + 3, KZ1], "minecraft:glass_pane", spacing=3, height=3, margin=3, bottom=0)
    p.windows([KX1, yy, KZ1], [KX1, yy + 3, KZ2], "minecraft:glass_pane", spacing=3, height=3, margin=3, bottom=0)
    p.windows([KX2, yy, KZ1], [KX2, yy + 3, KZ2], "minecraft:glass_pane", spacing=3, height=3, margin=3, bottom=0)
p.fill([KX1, KT + 1, KZ1], [KX2, KT + 1, KZ2], SB)
for x in range(KX1, KX2 + 1, 2):
    p.set([x, KT + 2, KZ1], SB); p.set([x, KT + 2, KZ2], SB)
for z in range(KZ1, KZ2 + 1, 2):
    p.set([KX1, KT + 2, z], SB); p.set([KX2, KT + 2, z], SB)
p.roof([KX1 + 2, KT + 2, KZ1 + 2], [KX2 - 2, 0, KZ2 - 2], "hip", ROOF, fill=ROOFB)
p.fill([68, KT + 9, 18], [68, KT + 11, 18], "minecraft:spruce_fence")
p.set([68, KT + 12, 18], "minecraft:blue_banner")
# keep <-> hall passage
p.clear([67, G + 1, KZ2], [69, G + 4, HZ1 + 1])
# gardens & stable in the ward
for gx in (44, 92):
    p.fill([gx - 2, G, 30], [gx + 2, G, 42], "minecraft:grass_block")
    for gz in range(31, 42, 3):
        p.set([gx, G + 1, gz], "minecraft:azalea")
p.walls([42, G + 1, 12], [56, G + 4, 20], "minecraft:spruce_planks")
p.clear([43, G + 1, 13], [55, G + 4, 19])
p.clear([43, G + 1, 20], [55, G + 3, 20])
p.roof([41, G + 5, 11], [57, 0, 21], "hip", "minecraft:spruce_stairs", fill="minecraft:spruce_planks")
for x in range(44, 56, 3):
    p.fill([x, G + 1, 13], [x, G + 1, 18], "minecraft:spruce_fence")
    p.set([x + 1, G + 1, 13], "minecraft:hay_block")

# ---- townhouses ----
def row(zf, d, door, xr, wmin=7, wmax=9):
    x = xr[0]
    while x + wmin - 1 <= xr[1]:
        w = min(rng.randint(wmin, wmax), xr[1] - x + 1)
        if w < wmin:
            break
        z = zf if door == "north" else zf - d + 1
        house(p, x, z, w, d, G, door, rng, STYLES, floors=rng.choice([2, 2, 2, 1]))
        x += w + rng.randint(1, 2)

for xr in ((12, 31), (104, 122)):
    row(53, 8, "south", xr)      # face the main street
    row(32, 8, "north", xr)      # face lane z 29..31
    row(28, 8, "south", xr)
    row(9, 7, "north", (xr[0] + 3, xr[1] - 3)) if False else None
for xr in ((13, 31), (37, 59), (77, 99), (104, 122)):
    row(62, 8, "north", xr if xr not in ((37, 59), (77, 99)) else ((37, 55) if xr[0] == 37 else (81, 99)))
    row(78, 8, "south", xr)
    row(82, 8, "north", xr)
# kitchen gardens inside the south wall
for x0 in (12, 41, 77, 106):
    p.fill([x0, G, 93], [x0 + 16, G, 100], "minecraft:farmland[moisture=7]")
    p.fill([x0, G + 1, 93], [x0 + 16, G + 1, 100], "minecraft:wheat[age=7]")
    p.fill([x0 + 8, G, 93], [x0 + 8, G, 100], "minecraft:water")
    p.fill([x0 + 8, G + 1, 93], [x0 + 8, G + 1, 100], "minecraft:air")
    p.line([x0 - 1, G + 1, 92], [x0 + 17, G + 1, 92], "minecraft:oak_fence")

prog = p.dump(r"C:\ttl\r2-src\world\build\programs\marris\marris.json")
print(len(prog["ops"]), "ops")
