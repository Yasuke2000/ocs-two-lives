"""Ballachia - neutral traveller court (small): the three handover Ballachia structures (roadside lodging, covered
weighing pavilion, market & wagon) set around a packed-earth court, plus a well, hitching posts and a waymark.
Origin world (-2484, 71, -476); ground top block y71 = local y0. Plants in the footprints are cleared first."""
import sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P

OX, OY, OZ = -2484, 66, -476
def L(x, y, z):
    return [x - OX, y - OY, z - OZ]
V = "C:/ttl/r2-handover/05-canonlocaties/Sacred-en-Ballachia/architecture/verified-structures/"
p = P("ballachia_traveller_court", [56, 30, 44])
p.clear(L(-2482, 72, -474), L(-2430, 76, -434))                       # plants only (verified)
p.fill(L(-2461, 71, -470), L(-2448, 71, -447), "minecraft:packed_mud")  # court
p.fill(L(-2459, 71, -468), L(-2450, 71, -449), "minecraft:coarse_dirt")
p.op(op="stamp", structure=V + "roadside_lodging.nbt", at=L(-2480, 71, -472))
p.op(op="stamp", structure=V + "covered_weighing_pavilion.nbt", at=L(-2446, 71, -472))
p.op(op="stamp", structure=V + "market_and_wagon.nbt", at=L(-2468, 71, -445))
# well in the court
p.fill(L(-2456, 68, -459), L(-2454, 71, -457), "minecraft:cobblestone")
p.set(L(-2455, 70, -458), "minecraft:water"); p.set(L(-2455, 71, -458), "minecraft:water")
p.walls(L(-2456, 72, -459), L(-2454, 72, -457), "minecraft:cobblestone_wall")
p.set(L(-2455, 72, -458), "minecraft:air")
for (a, b) in ((-2456, -459), (-2454, -457)):
    p.fill(L(a, 73, b), L(a, 74, b), "minecraft:spruce_fence")
p.fill(L(-2456, 75, -459), L(-2454, 75, -457), "minecraft:spruce_slab")
# hitching rail + waymark post at the north entrance
p.line(L(-2478, 72, -474), L(-2470, 72, -474), "minecraft:spruce_fence")
p.fill(L(-2449, 72, -474), L(-2449, 74, -474), "minecraft:spruce_log")
p.set(L(-2449, 75, -474), "minecraft:lantern")
p.set(L(-2449, 73, -475), "minecraft:spruce_wall_sign[facing=north]")
p.dump(r"C:\ttl\r2-src\world\build\programs\ballachia\ballachia.json")
print("ok")
