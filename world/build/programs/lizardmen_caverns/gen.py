"""Lizardmen caverns (independent lizardmen, pre-alliance; no late names). Natural sinkhole at (1298,70,463) leads
into a dripstone/calcite gallery with the Tensura mod's lizardman underground rooms (throne room under the anchor,
mess hall, living rooms, smithy, hay/thatch rooms) and a stair tunnel up to the surface trail side. No NPCs."""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR
import program
UG = "C:/ttl/tensura-structures/data/tensura/structure/lizardman_village/underground/lizardmen_village_%s.nbt"
s = Site("lizardmen_caverns", 1300, 500, 64, up=12, down=10)
W = 71                       # walking level of the complex (= sinkhole floor + 1)
rng = s.rng
LINE = ["minecraft:stone", "minecraft:stone", "minecraft:calcite", "minecraft:dripstone_block", "minecraft:tuff",
        "minecraft:packed_mud"]


def carve(x, z, h=5):
    s.put(x, W - 1, z, rng.choice(["minecraft:packed_mud", "minecraft:mud_bricks", "minecraft:stone",
                                   "minecraft:rooted_dirt", "minecraft:packed_mud"]))
    for y in range(W, W + h):
        s.put(x, y, z, AIR)
    # lining around (only where it is natural rock/air of other caves)
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for y in range(W - 1, W + h + 1):
            p = (x + dx, y, z + dz)
            if p not in s.cells:
                s.cells[p] = rng.choice(LINE)
    for y in (W + h,):
        if (x, y, z) not in s.cells:
            s.cells[(x, y, z)] = rng.choice(LINE)


def room(name, target, rot):
    """Place a mod room so that its doorway (east edge air) sits next to target (x, z) cell."""
    (sx, sy, sz), blocks = Site.piece(UG % name)
    edge = [(x, y, z) for (x, y, z), st in blocks.items() if x == sx - 1 and "air" in st]
    fy = min(e[1] for e in edge)
    ez = sorted(e[2] for e in edge)[len(edge) // 2]
    # rotated coords of the door cell (sx-1, ez)
    rx, rz, w, l = sx - 1, ez, sx, sz
    for _ in range(rot % 4):
        rx, rz = l - 1 - rz, rx
        w, l = l, w
    ox, oz = target[0] - rx, target[1] - rz
    oy = W - fy
    s.stamp(UG % name, ox, oy, oz, rot)
    return (ox, oy, oz, w, l)


# gallery from the sinkhole south to the throne room
for z in range(458, 507):
    wid = 2 if z % 9 < 6 else 3
    for x in range(1300 - wid, 1301 + wid):
        carve(x, z, 5 if z > 470 else 7)
R = {}
R["throne_room"] = room("throne_room", (1300, 507), 3)
R["mess_hall_1"] = room("mess_hall_1", (1296, 474), 0)
R["room_1"] = room("room_1", (1304, 480), 2)
R["thatch_room"] = room("thatch_room", (1296, 488), 0)
R["blacksmith_1"] = room("blacksmith_1", (1304, 494), 2)
R["hay_room"] = room("hay_room", (1296, 499), 0)
# stair tunnel east to the surface (walking level rises 1 per block)
mouth = None
x0 = next(x for x in range(1300, 1340) if min(s.g(x, z) or 0 for z in (469, 470, 471)) > W + 3)
for zz in range(469, 472):                 # floor link from the sinkhole floor to the stair foot
    for xx in range(1300, x0):
        s.put(xx, W - 1, zz, "minecraft:packed_mud")
        for y in range(W, W + 4):
            if nm(s.B.get((xx, y, zz), "air")) not in ("air", "cave_air"):
                s.put(xx, y, zz, AIR)
for i, x in enumerate(range(x0, x0 + 60)):
    wy = W + i
    for z in (469, 470, 471):
        s.put(x, wy - 1, z, "minecraft:mud_brick_stairs[facing=west]" if i > 0 else "minecraft:packed_mud")
        for y in range(wy, wy + 4):
            s.put(x, y, z, AIR)
        for y in range(wy - 2, wy + 5):
            for zz in (468, 472):
                if (x, y, zz) not in s.cells:
                    s.cells[(x, y, zz)] = rng.choice(LINE)
        if (x, wy + 4, z) not in s.cells:
            s.cells[(x, wy + 4, z)] = rng.choice(LINE)
    if i % 6 == 3:
        s.put(x, wy + 3, 470, "minecraft:lantern[hanging=true]")
    g = min(s.g(x, z) or 0 for z in (469, 470, 471))
    if i > 3 and wy - 1 >= g:
        mouth = (x, wy, 470)
        # open roof at the mouth and a few blocks beyond: mossy rock lip
        for xx in range(x, x + 3):
            for z in range(467, 474):
                gg = s.g(xx, z)
                if gg is not None:
                    for y in range(gg + 1, gg + 6):
                        if (xx, y, z) in s.cells and nm(s.cells[(xx, y, z)]) not in ("air",):
                            del s.cells[(xx, y, z)]
        break
# details: dripstone, pools, glow lichen, lanterns in the gallery
for z in range(462, 506, 3):
    x = 1300 + rng.choice([-2, -1, 1, 2])
    s.put(x, W + 4, z, "minecraft:pointed_dripstone[vertical_direction=down,thickness=tip]")
    if z % 6 == 0:
        s.put(1300, W + 4, z, "minecraft:lantern[hanging=true]")
    if rng.random() < 0.4:
        s.put(1300 + rng.choice([-2, 2]), W, z, "minecraft:glow_lichen[down=true]")
for (x, z) in ((1298, 484), (1299, 484), (1298, 485)):
    s.put(x, W - 1, z, "minecraft:water")
# vines on the sinkhole's south wall (climbable second way out)
for y in range(W, 98):
    st = s.B.get((1300, y, 457), "")
    if nm(st) in ("air", "cave_air"):
        s.put(1300, y, 457, "minecraft:vine[south=true]") if nm(s.B.get((1300, y, 456), "")) not in ("air", "cave_air") else None
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan), "rooms": R, "mouth": mouth}))
