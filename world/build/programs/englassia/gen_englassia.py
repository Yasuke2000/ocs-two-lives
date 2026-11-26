"""Englassia royal capital district around the handover Free Guild HQ (pasted separately, unchanged).
Own program. Box origin world (-2990, 69, -680); ground top block local y=6 (world 75).
The Guild core occupies local x112..149, z103..136 - nothing here writes there."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P, house, cone

G = 6
OX, OZ = -2990, -680
p = P("englassia_capital_district", [191, 52, 161])
rng = random.Random(1920)
STYLES = [
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:dark_oak_log", "roof": "minecraft:deepslate_tile_stairs"},
    {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:dark_oak_log", "roof": "minecraft:deepslate_tile_stairs"},
    {"wall": "minecraft:calcite", "frame": "minecraft:spruce_log", "roof": "minecraft:dark_oak_stairs"},
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:spruce_log", "roof": "minecraft:spruce_stairs"},
]
GUILD = (110, 101, 151, 138)  # keep-out (local x1,z1,x2,z2) incl. 2-block collar

def street(pts, w, block):
    p.path(pts, G + 1, w, "minecraft:air"); p.path(pts, G + 2, w, "minecraft:air")
    p.path(pts, G, w, block)

# ---- streets & plaza ----
street([[96, 108], [96, 12]], 5, "minecraft:stone_bricks")              # main street north to the Blumund trail
street([[38, 91], [160, 91]], 3, "minecraft:cobblestone")               # cross street
p.fill([84, G, 106], [108, G, 136], "minecraft:polished_andesite")      # Guild forecourt plaza
p.clear([84, G + 1, 106], [108, G + 3, 136])
p.fill([86, G, 108], [106, G, 134], "minecraft:stone_bricks")
p.cyl([96, 120], G - 1, G + 1, 3.5, "minecraft:stone_bricks")
p.cyl([96, 120], G, G + 1, 2.5, "minecraft:water")
p.fill([96, G - 1, 120], [96, G + 4, 120], "minecraft:quartz_pillar")
p.set([96, G + 5, 120], "minecraft:lantern")
for (x, z) in ((86, 108), (106, 108), (86, 134), (106, 134), (94, 100), (98, 100), (94, 60), (98, 60), (94, 30), (98, 30)):
    p.fill([x, G + 1, z], [x, G + 3, z], "minecraft:dark_oak_fence")
    p.set([x, G + 4, z], "minecraft:lantern")
# benches around the fountain
for (x, z, f) in ((90, 120, "east"), (102, 120, "west"), (96, 114, "south"), (96, 126, "north")):
    p.set([x, G + 1, z], f"minecraft:spruce_stairs[facing={f}]")
# notice board facing the plaza (public quest board look; inert)
p.fill([108, G + 1, 112], [108, G + 3, 112], "minecraft:dark_oak_log")
p.fill([108, G + 1, 116], [108, G + 3, 116], "minecraft:dark_oak_log")
p.fill([108, G + 2, 113], [108, G + 3, 115], "minecraft:dark_oak_planks")
for z in (113, 114, 115):
    p.set([107, G + 3, z], "minecraft:oak_wall_sign[facing=west]")

# ---- Freedom Academy (Shizu taught here before E10): brick quadrangle with clock tower ----
AX1, AZ1, AX2, AZ2, AH = 118, 38, 160, 84, 13
p.fill([AX1, 0, AZ1], [AX2, G, AZ2], "minecraft:stone_bricks")
# four wings 9 deep around a courtyard
wings = [(AX1, AZ1, AX2, AZ1 + 8), (AX1, AZ2 - 8, AX2, AZ2), (AX1, AZ1, AX1 + 8, AZ2), (AX2 - 8, AZ1, AX2, AZ2)]
for (x1, z1, x2, z2) in wings:
    p.fill([x1, G + 1, z1], [x2, G + AH, z2], "minecraft:bricks")
for (x1, z1, x2, z2) in wings:
    p.clear([x1 + 1, G + 1, z1 + 1], [x2 - 1, G + AH - 1, z2 - 1])
    for fl in (G + 5, G + 9):
        p.fill([x1 + 1, fl, z1 + 1], [x2 - 1, fl, z2 - 1], "minecraft:spruce_planks")
    p.fill([x1 + 1, G, z1 + 1], [x2 - 1, G, z2 - 1], "minecraft:dark_oak_planks")
# inner partitions removed at wing joints so corridors connect
p.clear([AX1 + 1, G + 1, AZ1 + 1], [AX2 - 1, G + 4, AZ1 + 7])
p.clear([AX1 + 1, G + 1, AZ2 - 7], [AX2 - 1, G + 4, AZ2 - 1])
p.clear([AX1 + 1, G + 1, AZ1 + 1], [AX1 + 7, G + 4, AZ2 - 1])
p.clear([AX2 - 7, G + 1, AZ1 + 1], [AX2 - 1, G + 4, AZ2 - 1])
# courtyard lawn + tree
p.fill([AX1 + 9, G, AZ1 + 9], [AX2 - 9, G, AZ2 - 9], "minecraft:grass_block")
p.clear([AX1 + 9, G + 1, AZ1 + 9], [AX2 - 9, G + 8, AZ2 - 9])
p.path([[AX1 + 9, 61], [AX2 - 9, 61]], G, 3, "minecraft:gravel")
p.path([[139, AZ1 + 9], [139, AZ2 - 9]], G, 3, "minecraft:gravel")
p.fill([139, G + 1, 61], [139, G + 5, 61], "minecraft:oak_log")
p.op(op="sphere", center=[139, G + 7, 61], radius=3, block="minecraft:oak_leaves[persistent=true]")
p.fill([139, G + 1, 61], [139, G + 6, 61], "minecraft:oak_log")
# quoins, cornice and windows
for x in (AX1, AX1 + 8, AX2 - 8, AX2):
    for z in (AZ1, AZ1 + 8, AZ2 - 8, AZ2):
        if (x in (AX1, AX2)) or (z in (AZ1, AZ2)):
            p.fill([x, G + 1, z], [x, G + AH, z], "minecraft:stone_bricks")
p.walls([AX1, G + 1, AZ1], [AX2, G + 1, AZ2], "minecraft:stone_bricks")
p.walls([AX1, G + AH, AZ1], [AX2, G + AH, AZ2], "minecraft:stone_bricks")
for f in (0, 4, 8):
    y = G + 1 + f
    p.windows([AX1, y, AZ1], [AX2, y + 2, AZ1], "minecraft:glass_pane", spacing=2, margin=2)
    p.windows([AX1, y, AZ2], [AX2, y + 2, AZ2], "minecraft:glass_pane", spacing=2, margin=2)
    p.windows([AX1, y, AZ1], [AX1, y + 2, AZ2], "minecraft:glass_pane", spacing=2, margin=2)
    p.windows([AX2, y, AZ1], [AX2, y + 2, AZ2], "minecraft:glass_pane", spacing=2, margin=2)
    p.windows([AX1, y, AZ1 + 8], [AX2, y + 2, AZ1 + 8], "minecraft:glass_pane", spacing=2, margin=10)
    p.windows([AX1, y, AZ2 - 8], [AX2, y + 2, AZ2 - 8], "minecraft:glass_pane", spacing=2, margin=10)
# roofs (hip over each wing)
for (x1, z1, x2, z2) in wings:
    p.roof([x1 - 1, G + AH + 1, z1 - 1], [x2 + 1, 0, z2 + 1], "hip", "minecraft:deepslate_tile_stairs", fill="minecraft:deepslate_tiles")
# classroom furniture (desks) in the south wing ground floor
for x in range(AX1 + 10, AX2 - 9, 3):
    for z in (AZ2 - 6, AZ2 - 3):
        p.set([x, G + 1, z], "minecraft:spruce_stairs[facing=south]")
        p.set([x, G + 1, z + 1], "minecraft:spruce_slab[type=top]") if False else None
p.fill([AX1 + 10, G + 2, AZ2 - 1], [AX2 - 10, G + 3, AZ2 - 1], "minecraft:black_concrete") if False else None
# library shelves in the west wing
for z in range(AZ1 + 10, AZ2 - 9, 3):
    p.fill([AX1 + 2, G + 1, z], [AX1 + 6, G + 3, z], "minecraft:bookshelf")
# hanging lanterns in corridors
for x in range(AX1 + 4, AX2 - 2, 8):
    p.set([x, G + 4, AZ1 + 4], "minecraft:lantern[hanging=true]")
    p.set([x, G + 4, AZ2 - 4], "minecraft:lantern[hanging=true]")
# clock tower over the south gate (centre x=139)
TX1, TX2, TZ1, TZ2 = 135, 143, AZ2 - 4, AZ2 + 4
p.fill([TX1, 0, TZ1], [TX2, G, TZ2], "minecraft:stone_bricks")
p.walls([TX1, G + 1, TZ1], [TX2, G + 26, TZ2], "minecraft:bricks")
p.clear([TX1 + 1, G + 1, TZ1 + 1], [TX2 - 1, G + 25, TZ2 - 1])
for x in (TX1, TX2):
    for z in (TZ1, TZ2):
        p.fill([x, G + 1, z], [x, G + 26, z], "minecraft:stone_bricks")
p.fill([TX1 + 1, G + 26, TZ1 + 1], [TX2 - 1, G + 26, TZ2 - 1], "minecraft:spruce_planks")
p.fill([138, G + 19, TZ2], [140, G + 21, TZ2], "minecraft:quartz_block")    # clock face
p.set([139, G + 20, TZ2 + 1], "minecraft:dark_oak_button[face=wall,facing=south]")
p.fill([138, G + 19, TZ1], [140, G + 21, TZ1], "minecraft:quartz_block")
p.roof([TX1 - 1, G + 27, TZ1 - 1], [TX2 + 1, 0, TZ2 + 1], "hip", "minecraft:deepslate_tile_stairs", fill="minecraft:deepslate_tiles")
p.fill([139, G + 32, 84], [139, G + 34, 84], "minecraft:spruce_fence")
p.set([139, G + 22, 84], "minecraft:bell[attachment=ceiling,facing=south]") if False else None
# gate passage through the tower into the courtyard + steps out to the cross street
p.clear([137, G + 1, TZ1], [141, G + 5, TZ2])
p.fill([137, G, TZ1], [141, G, TZ2 + 1], "minecraft:stone_bricks")
p.clear([137, G + 1, AZ2 - 8], [141, G + 5, AZ2 - 4])
p.fill([137, G, AZ2 - 8], [141, G, AZ2 - 4], "minecraft:stone_bricks")
street([[139, TZ2 + 1], [139, 91]], 5, "minecraft:stone_bricks")
# a stair inside the east wing up to the floors
for k in range(8):
    p.set([AX2 - 2, G + 1 + k, AZ1 + 10 + k], "minecraft:oak_stairs[facing=south]")
    p.clear([AX2 - 2, G + 2 + k, AZ1 + 10 + k], [AX2 - 2, G + 4 + k, AZ1 + 10 + k])
for k in range(4):
    p.clear([AX2 - 2, G + 5, AZ1 + 13 + k], [AX2 - 2, G + 5, AZ1 + 13 + k])
    p.clear([AX2 - 2, G + 9, AZ1 + 17], [AX2 - 2, G + 9, AZ1 + 17])
# entrance doors in the wings to the courtyard (two exits)
for (x, z) in ((AX1 + 8, 61), (AX2 - 8, 61)):
    p.clear([x, G + 1, z - 1], [x, G + 3, z + 1])

# ---- townhouses ----
def col(xf, d, door, zr, wmin=7, wmax=9):
    z = zr[0]
    while z + wmin - 1 <= zr[1]:
        w = min(rng.randint(wmin, wmax), zr[1] - z + 1)
        if w < wmin: break
        x = xf if door == "west" else xf - d + 1
        house(p, x, z, d, w, G, door, rng, STYLES, floors=rng.choice([2, 2, 1]))
        z += w + rng.randint(1, 3)

def row(zf, d, door, xr, wmin=7, wmax=9):
    x = xr[0]
    while x + wmin - 1 <= xr[1]:
        w = min(rng.randint(wmin, wmax), xr[1] - x + 1)
        if w < wmin: break
        z = zf if door == "north" else zf - d + 1
        house(p, x, z, w, d, G, door, rng, STYLES, floors=rng.choice([2, 2, 1]))
        x += w + rng.randint(1, 3)

col(92, 8, "east", (22, 86))       # west side of the main street (doors east)
col(100, 8, "west", (22, 86))      # east side (doors west)
row(88, 8, "south", (44, 82))      # north side of the cross street
row(94, 7, "north", (40, 70))      # south side of the cross street, clear of the royal approach road
row(88, 8, "south", (104, 114)) if False else None

# ---- gates: north gate on the Blumund trail, west towers beside the royal approach road ----
def gate_tower(cx, cz, h=14):
    p.fill([cx - 2, 0, cz - 2], [cx + 2, G, cz + 2], "minecraft:stone_bricks")
    p.walls([cx - 2, G + 1, cz - 2], [cx + 2, G + h, cz + 2], "minecraft:stone_bricks")
    p.clear([cx - 1, G + 1, cz - 1], [cx + 1, G + h - 1, cz + 1])
    p.fill([cx - 1, G + h, cz - 1], [cx + 1, G + h, cz + 1], "minecraft:spruce_planks")
    p.roof([cx - 3, G + h + 1, cz - 3], [cx + 3, 0, cz + 3], "hip", "minecraft:deepslate_tile_stairs", fill="minecraft:deepslate_tiles")
    p.set([cx, G + 8, cz - 2], "minecraft:air"); p.set([cx, G + 8, cz + 2], "minecraft:air")
gate_tower(90, 21); gate_tower(102, 21)
p.fill([90, G + 9, 20], [102, G + 11, 22], "minecraft:stone_bricks")
p.clear([93, G + 9, 20], [99, G + 9, 22])
p.fill([93, G + 9, 20], [99, G + 9, 20], "minecraft:stone_brick_slab[type=top]")
p.fill([93, G + 9, 22], [99, G + 9, 22], "minecraft:stone_brick_slab[type=top]")
for x in (92, 100):
    p.set([x, G + 7, 19], "minecraft:blue_wall_banner[facing=north]")
gate_tower(26, 99); gate_tower(36, 117)

prog = p.dump(r"C:\ttl\r2-src\world\build\programs\englassia\englassia_district.json")
print(len(prog["ops"]), "ops")
