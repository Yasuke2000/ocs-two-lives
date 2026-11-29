"""Frost Palace - Guy Crimson's White Ice Palace as an exterior vista landmark only (frozen_inland_no_visit):
no doors, no interior, no Walpurgis/visitors. Forecourt faces the worldgen forecourt road (z -3914). Own program."""
import math, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, cone

s = Site("frost_palace_vista", -2790, -3990, -2682, -3918, y_hi=190)
p, L = s.p, s.L
G = 101   # plate top
PI, BI, SN, Q = "minecraft:packed_ice", "minecraft:blue_ice", "minecraft:snow_block", "minecraft:smooth_quartz"
CX, CZ = -2736, -3955
def box(x1, z1, x2, z2, y1, y2, b):
    p.fill(L(x1, y1, z1), L(x2, y2, z2), b)
# platform terraces
box(-2780, -3985, -2692, -3926, G - 3, G + 1, SN)
box(-2772, -3980, -2700, -3932, G + 2, G + 3, PI)
p.walls(L(-2780, G + 2, -3985), L(-2692, G + 2, -3926), "minecraft:packed_ice") if False else None
# main hall block with buttresses
box(-2760, -3975, -2712, -3940, G + 4, G + 26, SN)
box(-2758, -3973, -2714, -3942, G + 27, G + 30, PI)
for x in range(-2760, -2711, 6):
    box(x, -3941, x + 1, -3938, G + 4, G + 22, PI)
    p.fill(L(x, G + 8, -3940), L(x + 1, G + 20, -3940), "minecraft:light_blue_stained_glass") if False else None
for x in range(-2757, -2714, 6):
    p.fill(L(x, G + 8, -3940), L(x + 2, G + 20, -3940), "minecraft:light_blue_stained_glass")
# stepped ice roof
for k in range(6):
    box(-2758 + 3 * k, -3973 + 2 * k, -2714 - 3 * k, -3942 - 2 * k, G + 31 + k, G + 31 + k, BI if k % 2 else PI)
# great central spire
p.cyl([CX - s.x1, -3958 - s.z1], G + 37 - s.OY, G + 60 - s.OY, 5.5, SN)
p.cyl([CX - s.x1, -3958 - s.z1], G + 50 - s.OY, G + 52 - s.OY, 6.5, PI)
cone(p, CX - s.x1, -3958 - s.z1, G + 61 - s.OY, 6.5, BI, steep=4)
# corner towers with spires
for (tx, tz) in ((-2766, -3980), (-2706, -3980), (-2766, -3934), (-2706, -3934)):
    p.cyl([tx - s.x1, tz - s.z1], G - 3 - s.OY, G + 36 - s.OY, 4.5, SN)
    p.cyl([tx - s.x1, tz - s.z1], G + 30 - s.OY, G + 32 - s.OY, 5.5, PI)
    cone(p, tx - s.x1, tz - s.z1, G + 37 - s.OY, 5.5, BI, steep=3)
    for dy in (G + 12, G + 22):
        p.fill(L(tx, dy, tz + 4), L(tx, dy + 3, tz + 4), "minecraft:light_blue_stained_glass")
# facade: sealed great door of ice + gallery
box(-2742, -3939, -2730, -3938, G + 4, G + 20, PI)
box(-2740, -3937, -2732, -3937, G + 4, G + 16, BI)
p.fill(L(-2736, G + 4, -3937), L(-2736, G + 16, -3937), "minecraft:packed_ice")
box(-2742, -3938, -2730, -3938, G + 21, G + 22, Q)
# ice-crystal pylons on the forecourt
for x in (-2770, -2752, -2720, -2702):
    box(x, -3928, x + 1, -3927, G + 2, G + 12, PI)
    p.set(L(x, G + 13, -3928), BI); p.set(L(x + 1, G + 13, -3927), BI)
# forecourt steps down to the road
box(-2748, -3931, -2724, -3926, G + 2, G + 2, PI)
box(-2748, -3925, -2724, -3925, G, G + 1, SN)
p.fill(L(-2748, G + 2, -3925), L(-2724, G + 2, -3925), "minecraft:quartz_stairs[facing=north]")
p.fill(L(-2748, G + 1, -3924), L(-2724, G + 1, -3924), "minecraft:quartz_stairs[facing=north]")
p.clear(L(-2748, G + 2, -3924), L(-2724, G + 4, -3924))
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\frost_palace\frost_palace.json")
print("origin", s.origin)
