"""Old goblin village (anime ep. 2-3; residents moved to Tempest by ep. 6) from the Tensura mod's goblin_village
oak pieces: chief's hut, tents, medical tent, watchtowers, arch gate, campfire, stake palisade. No NPCs."""
import sys, json, math, pickle
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm
GV = "C:/ttl/tensura-structures/data/tensura/structure/goblin_village/oak/"
s = Site("goblin_village", -530, -220, 48)
pickle.dump(s.ground, open("ground.pkl", "wb"))
CX, CZ = -530, -220
R = 26
s.clear_trees(R, stumps=0.25)
s.root_floating_trees()
# trampled ground
for x in range(CX - R, CX + R + 1):
    for z in range(CZ - R, CZ + R + 1):
        if math.hypot(x - CX, z - CZ) <= R and s.g(x, z) is not None and nm(s.get(x, s.g(x, z), z)) == "grass_block":
            r = s.rng.random()
            if r < 0.25:
                s.put(x, s.g(x, z), z, "minecraft:coarse_dirt")
            elif r < 0.3:
                s.put(x, s.g(x, z), z, "minecraft:rooted_dirt")
P = []
P.append(s.place_on_ground(GV + "goblin_chief_oak.nbt", CX - 4, CZ - 12, 0))           # Rigurd's old hut (north)
P.append(s.place_on_ground(GV + "goblin_campfire_oak.nbt", CX - 2, CZ - 3, 0))
P.append(s.place_on_ground(GV + "goblin_medical_tent_oak.nbt", CX + 9, CZ - 10, 3))
tents = [(-546, -228, 1), (-546, -218, 1), (-545, -208, 0), (-534, -203, 0), (-523, -204, 0), (-514, -213, 3),
         (-514, -224, 3), (-540, -236, 2), (-521, -236, 2)]
for (x, z, rot) in tents:
    P.append(s.place_on_ground(GV + "goblin_tent_oak.nbt", x, z, rot))
for (x, z, rot) in ((-555, -242, 0), (-506, -242, 0), (-555, -198, 2), (-506, -197, 2)):
    P.append(s.place_on_ground(GV + "goblin_tower_oak.nbt", x, z, rot))
P.append(s.place_on_ground(GV + "goblin_arch_oak.nbt", -533, -194, 0))               # south gate toward Tempest
# stake palisade (ep. 3: goblins fence the village against the direwolves), gap at the arch
for a in range(0, 360, 2):
    x = round(CX + (R - 1) * math.cos(math.radians(a)))
    z = round(CZ + (R - 1) * math.sin(math.radians(a)))
    if 80 <= a <= 100:
        continue
    gy = s.g(x, z)
    if gy is None or nm(s.get(x, gy + 1, z)) not in ("air", "short_grass", "tall_grass", "fern"):
        continue
    h = 2 if s.rng.random() < 0.7 else 3
    for y in range(gy + 1, gy + 1 + h):
        s.put(x, y, z, "minecraft:oak_fence" if y < gy + h else "minecraft:oak_fence")
    if s.rng.random() < 0.3:
        s.put(x, gy + 1, z, "minecraft:stripped_oak_log")
# paths: gate -> campfire -> chief; and south out of the gate toward the trail to Tempest
s.path([(-531, -192), (-531, -205), (-530, -215), (-530, -222)], width=2, alt="minecraft:coarse_dirt")
s.path([(-531, -190), (-528, -178), (-522, -172)], width=2, alt="minecraft:coarse_dirt")
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan), "ground_levels": P}))
