"""englassia_road - original small roadside shelter between Englassia and Ballachia (project original, no claim)."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, well

s = Site("englassia_road_shelter", -2662, -532, -2638, -508)
p, L = s.p, s.L
g = s.ground(-2656, -526, -2644, -514)
s.pad(-2656, -526, -2644, -514, g, "minecraft:packed_mud", clear=5, found="minecraft:dirt")
p.fill(L(-2654, g, -524), L(-2646, g, -518), "minecraft:spruce_planks")
for (x, z) in ((-2654, -524), (-2646, -524), (-2654, -518), (-2646, -518), (-2650, -524), (-2650, -518)):
    p.fill(L(x, g - 2, z), L(x, g, z), "minecraft:cobblestone")
    p.fill(L(x, g + 1, z), L(x, g + 4, z), "minecraft:spruce_log")
p.roof(L(-2655, g + 5, -525), L(-2645, 0, -517), "gable", "minecraft:spruce_stairs", axis="x", fill="minecraft:spruce_planks")
p.walls(L(-2654, g + 1, -524), L(-2646, g + 1, -524), "minecraft:spruce_planks")  # back wall (north) low
p.fill(L(-2653, g + 2, -524), L(-2647, g + 3, -524), "minecraft:spruce_planks")
for x in (-2653, -2652, -2648, -2647):
    p.set(L(x, g + 1, -523), "minecraft:spruce_stairs[facing=south]")
p.set(L(-2650, g + 1, -523), "minecraft:barrel[facing=up]")
p.set(L(-2650, g + 4, -521), "minecraft:lantern[hanging=true]")
p.set(L(-2654, g + 1, -521), "minecraft:hay_block"); p.set(L(-2646, g + 1, -521), "minecraft:hay_block")
well(s, -2643, -514, g=g)
p.fill(L(-2657, g + 1, -515), L(-2657, g + 3, -515), "minecraft:spruce_fence")
p.set(L(-2657, g + 3, -514), "minecraft:spruce_wall_sign[facing=south]")
p.set(L(-2657, g + 4, -515), "minecraft:lantern")
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\englassia_road\shelter.json")
print("origin", s.origin)
