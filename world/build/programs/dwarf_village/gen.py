"""Small dwarven mining hamlet outside Dwargon (our interpretation; country settlements plausible, this map point
not canon-verified). Tensura mod dwarf_village pieces (houses, smithy, shepherd, guard, shops, fountain, farms,
mine building) along a tuff/cobble street that meets the dwargon_dwarf_village road at the north. No arena here."""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR
DV = "C:/ttl/tensura-structures/data/tensura/structure/dwarf_village/%s.nbt"
s = Site("dwarf_village", 1000, -1030, 70, up=30)
CX, CZ = 1000, -1020
s.clear_trees(48, stumps=0.1, cx=CX, cz=CZ)
s.root_floating_trees()
# main street N-S (x 998..1002) from the road end (1000,-1100) to the plaza, cross street E-W at z=-1020
STREET = ["minecraft:tuff", "minecraft:cobblestone", "minecraft:gravel", "minecraft:polished_tuff"]
s.path([(1000, -1098), (1000, -1000)], width=5, block="minecraft:cobblestone", alt="minecraft:tuff", alt_p=0.4)
s.path([(968, -1020), (1032, -1020)], width=3, block="minecraft:cobblestone", alt="minecraft:gravel", alt_p=0.4)
g = s.place_on_ground(DV % "plaza/dwarf_village_fountain", 998, -1023, 0)
P = [("building/dwarf_house_large_1", 980, -1045, 0), ("building/dwarf_house_large_2", 1006, -1044, 0),
     ("building/dwarf_smithy_1", 1006, -1078, 0), ("building/dwarf_house_small_1", 990, -1060, 1),
     ("building/dwarf_house_small_3", 990, -1070, 1), ("building/dwarf_house_small_5", 990, -1080, 1),
     ("building/dwarf_village_shepherd", 1006, -1010, 0), ("building/dwarf_village_guard_1", 988, -1096, 0),
     ("building/dwarf_library_1", 984, -1012, 0), ("building/dwarf_village_butcher_2", 970, -1010, 0),
     ("plaza/dwarf_village_shop_2", 1006, -1030, 0), ("plaza/dwarf_village_shop_6", 988, -1030, 0),
     ("mine/dwarf_mine_building", 1010, -1060, 0), ("road/dwarf_merchant_cart", 993, -1085, 0)]
placed = []
for (n, x, z, rot) in P:
    y = s.place_on_ground(DV % n, x, z, rot)
    placed.append([n, x, z, rot, y])
for (n, x, z) in (("farms/dwarf_field_wheat_1", 975, -998), ("farms/dwarf_field_potato_1", 988, -998),
                  ("farms/dwarf_field_carrot_1", 1012, -998), ("farms/dwarf_village_farm_hut", 1025, -996)):
    y = s.place_on_ground(DV % n, x, z, 0)
    placed.append([n, x, z, 0, y])
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan), "placed": placed}))
