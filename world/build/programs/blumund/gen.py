"""Blumund (small human kingdom bordering Jura) - early preview, our interpretation: market square at the road
junction, the Free Guild's Blumund branch (own design, half-timber + red tile), Lerfing Build Gen cottages
(owner's licence, referenced by path, fire removed), farms, and the handover roadside inn on the Tempest road.
Town streets join the road ends that the worldgen left unconnected. No later diplomacy, flags or NPCs."""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR

LERF = "C:/ttl/buildgen-free/Build Gen Free Version/generated/minecraft/structures/medieval_default%d.nbt"
INN = "C:/ttl/r2-handover/05-canonlocaties/Blumund/compiled-not-native/blumund_roadside_inn_reconstruction.nbt"
s = Site("blumund", -1500, -600, 96, up=30)
CX, CZ = -1500, -620
rng = s.rng
s.root_floating_trees()
occ = set()


def mark(x1, z1, x2, z2, m=0):
    for x in range(min(x1, x2) - m, max(x1, x2) + m + 1):
        for z in range(min(z1, z2) - m, max(z1, z2) + m + 1):
            occ.add((x, z))


def street(pts, w=3):
    cells = s.path(pts, width=w, block="minecraft:cobblestone", alt="minecraft:gravel", alt_p=0.25)
    for (x, y, z) in cells:
        occ.add((x, z))
    # keep a margin so houses never sit on the street
    for (x, y, z) in cells:
        for dx in (-2, -1, 1, 2):
            occ.add((x + dx, z)); occ.add((x, z + dx))


# square + streets joining the road ends
for x in range(CX - 8, CX + 9):
    for z in range(CZ - 8, CZ + 9):
        g = s.g(x, z)
        s.put(x, g, z, "minecraft:stone_bricks" if max(abs(x - CX), abs(z - CZ)) == 8 else
              rng.choice(["minecraft:cobblestone", "minecraft:andesite", "minecraft:cobblestone", "minecraft:gravel"]))
        for y in range(g + 1, g + 4):
            if nm(s.B.get((x, y, z), "air")) != "air":
                s.put(x, y, z, AIR)
mark(CX - 8, CZ - 8, CX + 8, CZ + 8, 2)
street([(-1450, -570), (-1471, -591), (-1492, -612)])            # east: Tempest road end
street([(-1508, -612), (-1545, -585), (-1580, -560)])            # north-west: western belt road end
street([(-1508, -626), (-1540, -645), (-1575, -660)])            # west: Englassia/Lubelius trail start
street([(-1500, -628), (-1500, -636)], w=3)                       # to the guild door
# well in the square
g = s.g(CX + 4, CZ + 4)
for dx in range(-1, 2):
    for dz in range(-1, 2):
        x, z = CX + 4 + dx, CZ + 4 + dz
        if dx == 0 and dz == 0:
            s.put(x, g, z, "minecraft:water"); s.put(x, g - 1, z, "minecraft:water")
        else:
            s.put(x, g + 1, z, "minecraft:stone_brick_wall")
s.put(CX + 3, g + 2, CZ + 4, "minecraft:oak_fence"); s.put(CX + 5, g + 2, CZ + 4, "minecraft:oak_fence")
for dx in (-1, 0, 1):
    s.put(CX + 4 + dx, g + 3, CZ + 4, "minecraft:spruce_slab[type=bottom]")
# notice board
s.put(CX - 5, s.g(CX - 5, CZ + 6) + 1, CZ + 6, "minecraft:spruce_fence")
s.put(CX - 5, s.g(CX - 5, CZ + 6) + 2, CZ + 6, "minecraft:spruce_planks")
s.put(CX - 5, s.g(CX - 5, CZ + 6) + 2, CZ + 7,
      "minecraft:spruce_wall_sign[facing=south]{front_text:{messages:['\"Kingdom of\"','\"Blumund\"','\"Guild: north\"','\"of the square\"']}}")

# Free Guild branch: 15 x 11, two storeys, half-timber on stone, red tile gable roof, door south onto the square
GX1, GZ1, GX2, GZ2 = -1507, -648, -1493, -638
gg = max(s.g(x, z) for x in range(GX1, GX2 + 1) for z in range(GZ1, GZ2 + 1))
for x in range(GX1, GX2 + 1):
    for z in range(GZ1, GZ2 + 1):
        g0 = s.g(x, z)
        for y in range(g0 - 2, gg + 1):
            s.put(x, y, z, "minecraft:stone_bricks")
        edge = x in (GX1, GX2) or z in (GZ1, GZ2)
        corner = x in (GX1, GX2) and z in (GZ1, GZ2)
        for y in range(gg + 1, gg + 10):
            if y == gg + 5:
                s.put(x, y, z, "minecraft:stripped_dark_oak_log[axis=x]" if edge else "minecraft:spruce_planks")
            elif edge:
                if corner or (x - GX1) % 4 == 0 and z in (GZ1, GZ2) or (z - GZ1) % 5 == 0 and x in (GX1, GX2):
                    s.put(x, y, z, "minecraft:stripped_dark_oak_log")
                elif y <= gg + 4:
                    s.put(x, y, z, "minecraft:stone_bricks" if y == gg + 1 else "minecraft:white_terracotta")
                else:
                    s.put(x, y, z, "minecraft:white_terracotta")
            else:
                s.put(x, y, z, AIR)
        s.put(x, gg, z, "minecraft:spruce_planks" if not edge else "minecraft:stone_bricks")
# windows
for x in range(GX1 + 2, GX2 - 1, 4):
    for y in (gg + 3, gg + 7):
        s.put(x, y, GZ2, "minecraft:glass_pane"); s.put(x, y, GZ1, "minecraft:glass_pane")
for z in range(GZ1 + 2, GZ2 - 1, 3):
    for y in (gg + 3, gg + 7):
        s.put(GX1, y, z, "minecraft:glass_pane"); s.put(GX2, y, z, "minecraft:glass_pane")
# door (double) on the south side, x -1501/-1500
for x, h in ((-1501, "left"), (-1500, "right")):
    s.put(x, gg + 1, GZ2, f"minecraft:spruce_door[facing=south,half=lower,hinge={h}]")
    s.put(x, gg + 2, GZ2, f"minecraft:spruce_door[facing=south,half=upper,hinge={h}]")
    s.put(x, gg + 3, GZ2, "minecraft:stripped_dark_oak_log[axis=x]")
s.put(-1500, gg + 4, GZ2 + 1,
      "minecraft:spruce_wall_sign[facing=south]{front_text:{messages:['\"Free Guild\"','\"Blumund branch\"','\"quests - trade\"','\"\"']}}")
s.put(-1503, gg + 4, GZ2 + 1, "minecraft:lantern[hanging=false]") if False else None
# roof: brick-tile gable along x, over z GZ1-1..GZ2+1
for k in range(0, 8):
    y = gg + 10 + k
    z1, z2 = GZ1 - 1 + k, GZ2 + 1 - k
    if z1 > z2:
        break
    for x in range(GX1 - 1, GX2 + 2):
        if z1 == z2:
            s.put(x, y, z1, "minecraft:brick_slab[type=bottom]")
        else:
            s.put(x, y, z1, "minecraft:brick_stairs[facing=south]")
            s.put(x, y, z2, "minecraft:brick_stairs[facing=north]")
            for z in range(z1 + 1, z2):
                if x in (GX1, GX2):
                    s.put(x, y, z, "minecraft:white_terracotta")
    for x in (GX1, GX2):
        pass
# interior: counter, tables, quest board
for x in range(-1505, -1496):
    s.put(x, gg + 1, -645, "minecraft:spruce_planks" if x % 2 else "minecraft:barrel[facing=up]")
for (x, z) in ((-1504, -641), (-1496, -641)):
    s.put(x, gg + 1, z, "minecraft:spruce_fence"); s.put(x, gg + 2, z, "minecraft:spruce_pressure_plate")
for y in (gg + 2, gg + 3):
    for z in range(-646, -641):
        s.put(GX2 - 1, y, z, "minecraft:spruce_planks") if False else None
s.put(-1500, gg + 4, -643, "minecraft:lantern[hanging=true]"); s.put(-1500, gg + 5, -643, "minecraft:chain")
for k in range(4):                                    # stairs to the upper floor (west side)
    s.put(GX1 + 1, gg + 1 + k, GZ1 + 2 + k, "minecraft:spruce_stairs[facing=south]")
    for y in range(gg + 2 + k, gg + 6):
        if y == gg + 5:
            s.put(GX1 + 1, y, GZ1 + 2 + k, AIR)
mark(GX1, GZ1, GX2, GZ2, 2)

# roadside inn (handover design) north of the Tempest road, entrance east
inn_x, inn_z = -1446, -606
s.place_on_ground(INN, inn_x, inn_z, 0, base_layer=4, found="minecraft:cobblestone")
mark(inn_x, inn_z, inn_x + 42, inn_z + 38, 2)
s.path([(inn_x + 38, inn_z + 19), (inn_x + 44, inn_z + 19), (inn_x + 46, inn_z + 30), (inn_x + 44, inn_z + 58)],
       width=2, block="minecraft:coarse_dirt", alt="minecraft:dirt_path", alt_p=0.5)

# Lerfing cottages around the town (avoid streets, square, guild, inn; slope <= 3)
HOUSES = [2, 3, 5, 8, 10, 17, 20, 25, 35, 15, 22, 30, 1]
placed = []
cands = []
for r in range(14, 62, 3):
    for a in range(0, 360, 9):
        cands.append((round(CX + r * math.cos(math.radians(a))) - 5, round(CZ + r * math.sin(math.radians(a))) - 5))
rng.shuffle(cands)
cands.sort(key=lambda c: math.hypot(c[0] - CX, c[1] - CZ) // 12)
for (x, z) in cands:
    if len(placed) >= 16:
        break
    fp = [(x + i, z + j) for i in range(11) for j in range(11)]
    if any(p in occ or s.g(*p) is None for p in fp):
        continue
    gs = [s.g(*p) for p in fp]
    if max(gs) - min(gs) > 3:
        continue
    n = HOUSES[len(placed) % len(HOUSES)]
    path = LERF % n
    (sx, sy, sz), blocks = Site.piece(path)
    base = -1                       # module layer 0 = first layer above the ground (no floor layer)
    s.place_on_ground(path, x, z, rng.randrange(4), base_layer=base, clear_above=14)
    placed.append([n, x, z])
    mark(x, z, x + 10, z + 10, 3)
# strip any fire/unsafe blocks from the modules
for k, v in list(s.cells.items()):
    if nm(v) in ("fire", "soul_fire", "lava", "tnt", "spawner", "command_block", "structure_block"):
        s.cells[k] = AIR
# farms south-east of town: wheat plots with water channels, fence
for (fx, fz) in ((-1480, -560), (-1520, -556)):
    if any((fx + i, fz + j) in occ for i in range(13) for j in range(9)):
        continue
    gs = [s.g(fx + i, fz + j) for i in range(13) for j in range(9)]
    if max(gs) - min(gs) > 1:
        continue
    gy = max(set(gs), key=gs.count)
    for i in range(13):
        for j in range(9):
            x, z = fx + i, fz + j
            edge = i in (0, 12) or j in (0, 8)
            g0 = s.g(x, z)
            for y in range(g0 + 1, gy + 1):
                s.put(x, y, z, "minecraft:dirt")
            for y in range(gy + 1, gy + 4):
                if nm(s.B.get((x, y, z), "air")) != "air":
                    s.put(x, y, z, AIR)
            if edge:
                s.put(x, gy + 1, z, "minecraft:oak_fence")
            elif j == 4:
                s.put(x, gy, z, "minecraft:water")
            else:
                s.put(x, gy, z, "minecraft:farmland[moisture=7]")
                s.put(x, gy + 1, z, "minecraft:wheat[age=%d]" % rng.choice([4, 5, 6, 7]))
    s.put(fx + 6, gy + 1, fz, "minecraft:oak_fence_gate[facing=north]")
    mark(fx, fz, fx + 12, fz + 8, 1)
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan), "houses": placed}))
