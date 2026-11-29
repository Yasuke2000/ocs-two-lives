"""Independent lizardmen stilt village in the Siss wetlands (our interpretation; anime ep. 10-11 shows the
lizardmen of the marsh, not this exact village). Boardwalks on stilts at deck y66 over 1-deep marsh water,
Tensura mod lizardman 'water' houses/storage and towers. No NPCs, no Gabiru staging, no alliance flags."""
import sys, json, pickle
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR
LV = "C:/ttl/tensura-structures/data/tensura/structure/lizardman_village/"
s = pickle.load(open("site.pkl", "rb"))
s.cells = {}
D = 66                                   # deck (bottom slabs) - water surface is y65
DECK = "minecraft:oak_slab[type=bottom]"
POST = "minecraft:stripped_oak_log"


def bottom(x, z):
    y = 65
    while y > s.ylo and nm(s.B.get((x, y, z), "")) in ("water", "seagrass", "tall_seagrass", "air", "kelp", "kelp_plant"):
        y -= 1
    return y


def stilt(x, z, top):
    b = bottom(x, z)
    for y in range(b + 1, top + 1):
        s.put(x, y, z, POST)


def walk(x1, z1, x2, z2, posts=4, lanterns=12):
    """3-wide straight boardwalk (axis-aligned), slab deck at D, stilts and rope posts."""
    alongx = z1 == z2
    n = abs(x2 - x1) if alongx else abs(z2 - z1)
    sgn = 1 if (x2 > x1 or z2 > z1) else -1
    for i in range(n + 1):
        cx = x1 + sgn * i if alongx else x1
        cz = z1 if alongx else z1 + sgn * i
        for w in (-1, 0, 1):
            x, z = (cx, cz + w) if alongx else (cx + w, cz)
            g = s.g(x, z)
            over_water = nm(s.B.get((x, 65, z), "")) == "water"
            if over_water or (g is not None and g < D):
                s.put(x, D, z, DECK)
                for y in range(D + 1, D + 4):
                    if nm(s.B.get((x, y, z), "air")) not in ("air",):
                        s.put(x, y, z, AIR)
            if i % posts == 0 and w != 0:
                stilt(x, z, D - 1) if over_water else None
        if i % lanterns == 0:
            x, z = (cx, cz + 1) if alongx else (cx + 1, cz)
            s.put(x, D, z, "minecraft:oak_planks")
            stilt(x, z, D - 1)
            s.put(x, D + 1, z, "minecraft:oak_fence"); s.put(x, D + 2, z, "minecraft:oak_fence")
            s.put(x, D + 3, z, "minecraft:lantern")


# boardwalks: south shore (trail end ~1100,316) north into the marsh, two cross walks
walk(1100, 318, 1100, 250)
walk(1060, 280, 1142, 280)
walk(1070, 256, 1132, 256)
# central meeting platform with a fire bowl on mud
for x in range(1095, 1106):
    for z in range(263, 274):
        s.put(x, D, z, "minecraft:oak_planks" if (x + z) % 3 else "minecraft:stripped_oak_wood")
        if x in (1095, 1105) and z in (263, 273):
            stilt(x, z, D - 1)
            s.put(x, D + 1, z, "minecraft:oak_fence"); s.put(x, D + 2, z, "minecraft:lantern")
for x in range(1099, 1102):
    for z in range(267, 270):
        s.put(x, D, z, "minecraft:packed_mud")
s.put(1100, D + 1, 268, "minecraft:campfire[lit=true]")
s.put(1100, D, 268, "minecraft:mud_bricks")
for (x, z) in ((1097, 265), (1103, 265), (1097, 271), (1103, 271)):
    s.put(x, D + 1, z, "minecraft:spruce_stairs[facing=north]") if z == 271 else s.put(x, D + 1, z, "minecraft:spruce_stairs[facing=south]")


def house(path, ox, oz, rot, link):
    """Mod stilt house: piece y1 = floor at D; stilts under its corner posts; deck link to the walkway."""
    (sx, sy, sz), blocks = Site.piece(path)
    w, l = (sx, sz) if rot % 2 == 0 else (sz, sx)
    s.stamp(path, ox, D - 1, oz, rot)
    for x in range(ox, ox + w):
        for z in range(oz, oz + l):
            c = s.cells.get((x, D, z), "")
            if nm(c) in ("stripped_oak_log", "oak_log"):
                stilt(x, z, D - 1)
            if nm(s.cells.get((x, D - 1, z), "")) not in ("oak_trapdoor", "air", ""):
                s.put(x, D - 1, z, AIR)          # former jigsaw connectors
    (lx1, lz1, lx2, lz2) = link
    for x in range(min(lx1, lx2), max(lx1, lx2) + 1):
        for z in range(min(lz1, lz2), max(lz1, lz2) + 1):
            if (x, D, z) not in s.cells or nm(s.cells[(x, D, z)]) == "air":
                s.put(x, D, z, DECK)


H = LV + "water/lizardmen_village_house_%d.nbt"
house(H % 1, 1104, 284, 0, (1101, 286, 1103, 288))
house(H % 2, 1088, 284, 0, (1096, 286, 1099, 288))
house(H % 3, 1112, 270, 0, (1112, 278, 1114, 279))
house(H % 4, 1080, 270, 0, (1082, 277, 1084, 279))
house(H % 5, 1120, 284, 0, (1120, 281, 1122, 283))
house(H % 6, 1066, 284, 0, (1068, 281, 1070, 283))
house(H % 2, 1104, 246, 0, (1101, 248, 1103, 250))
house(H % 4, 1086, 246, 0, (1094, 248, 1099, 250))
house(LV + "water/lizardmen_village_storage_1.nbt", 1124, 258, 0, (1124, 257, 1126, 257))
house(LV + "water/lizardmen_village_storage_2.nbt", 1064, 259, 0, (1069, 257, 1071, 258))
# watchtowers on the shore (tall) and in the marsh (short), stilts under the legs
gy = s.g(1112, 322)
s.place_on_ground(LV + "lizardmen_tall_tower.nbt", 1108, 318, 0, base_layer=0)
for (tx, tz) in ((1146, 276), (1052, 276)):
    (sx, sy, sz), blocks = Site.piece(LV + "lizardmen_short_tower.nbt")
    s.stamp(LV + "lizardmen_short_tower.nbt", tx, D - 1, tz, 0)
    for x in range(tx, tx + sx):
        for z in range(tz, tz + sz):
            if nm(s.cells.get((x, D, z), "")) in ("stripped_oak_log", "oak_log"):
                stilt(x, z, D - 1)
# drying racks / fish traps
for (x, z) in ((1094, 300), (1106, 300), (1094, 308)):
    s.put(x, D, z, "minecraft:oak_planks"); stilt(x, z, D - 1)
    s.put(x, D + 1, z, "minecraft:oak_fence"); s.put(x, D + 2, z, "minecraft:oak_trapdoor[facing=north,half=top,open=false]")
for (x, z) in ((1098, 296), (1102, 304)):
    s.put(x, D + 1, z, "minecraft:barrel[facing=up]")
# shore approach from the trail end into the boardwalk
s.path([(1100, 330), (1100, 319)], width=3, alt="minecraft:coarse_dirt")
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan)}))
