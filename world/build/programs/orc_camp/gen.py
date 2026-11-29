"""Orc camp - neutral approach only (E10: the orc army is moving toward Siss). A recently abandoned forward scouts'
bivouac on dry ground by the trail: 3 small Tensura-mod orc tents, cold fire rings, log pile, trampled ground,
crude wooden warning stakes. No orc army, no Orc Lord, no battlefield, no spawns."""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR
OV = "C:/ttl/tensura-structures/data/tensura/structure/orc_village/orc_village_%s.nbt"
s = Site("orc_camp", 1750, 550, 40, up=25)
CX, CZ = 1750, 550
s.clear_trees(16, stumps=0.5)
s.root_floating_trees()
for x in range(CX - 18, CX + 19):
    for z in range(CZ - 18, CZ + 19):
        if math.hypot(x - CX, z - CZ) <= 17 and nm(s.get(x, s.g(x, z) or 0, z)) == "grass_block" and s.rng.random() < 0.55:
            s.put(x, s.g(x, z), z, s.rng.choice(["minecraft:coarse_dirt", "minecraft:coarse_dirt", "minecraft:dirt",
                                                 "minecraft:packed_mud", "minecraft:rooted_dirt"]))
for (n, x, z, rot) in (("small_tent_1", 1738, 538, 0), ("small_tent_3", 1755, 536, 0), ("small_tent_2", 1741, 556, 2)):
    s.place_on_ground(OV % n, x, z, rot)
s.place_on_ground(OV % "logs", 1755, 553, 1)
# cold fire rings (campfire unlit inside cobble ring)
for (fx, fz) in ((1750, 548), (1747, 561)):
    g = s.g(fx, fz)
    s.put(fx, g + 1, fz, "minecraft:campfire[lit=false]")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        gg = s.g(fx + dx, fz + dz)
        s.put(fx + dx, gg + 1, fz + dz, "minecraft:cobblestone_slab[type=bottom]")
# crude warning stakes along the trail edge (skull-less; fences with a hanging trapdoor rag)
for (x, z) in ((1728, 545), (1729, 556), (1771, 546), (1770, 558)):
    g = s.g(x, z)
    for y in range(g + 1, g + 4):
        s.put(x, y, z, "minecraft:spruce_fence")
    s.put(x, g + 4, z, "minecraft:dark_oak_trapdoor[facing=north,half=bottom,open=true]")
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan)}))
