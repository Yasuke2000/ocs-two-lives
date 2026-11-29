"""Heaven Tower - qualified landmark only: a sealed sandstone tower on a stepped desert platform. The great door
frame is closed (no open gate, no transfer, no battle damage, no NPCs). Shape/size are our interpretation."""
import sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site

s = Site("heaven_tower_landmark", -4222, -222, -4170, -178, y_hi=150)
p, L = s.p, s.L
g = s.ground(-4215, -215, -4185, -185)
lo = s.ground(-4215, -215, -4185, -185, "min")
SS, CUT, CH, SM = "minecraft:sandstone", "minecraft:cut_sandstone", "minecraft:chiseled_sandstone", "minecraft:smooth_sandstone"
C = (-4200, -200)
def sq(r, y1, y2, b, hollow=False):
    a = [C[0] - r, y1, C[1] - r]; z = [C[0] + r, y2, C[1] + r]
    if hollow:
        p.walls(L(*a), L(*z), b)
    else:
        p.fill(L(*a), L(*z), b)
# terraces
sq(15, lo - 3, g + 3, SS)
p.walls(L(C[0] - 15, g + 3, C[1] - 15), L(C[0] + 15, g + 3, C[1] + 15), CUT)
sq(11, g + 4, g + 6, SM)
p.walls(L(C[0] - 11, g + 6, C[1] - 11), L(C[0] + 11, g + 6, C[1] + 11), CUT)
# tower body tapering
sq(6, g + 7, g + 32, SS)
sq(5, g + 33, g + 47, SS)
sq(4, g + 48, g + 58, SS)
for y in (g + 12, g + 20, g + 32, g + 47, g + 58):          # bands
    p.walls(L(C[0] - (6 if y <= g + 32 else 5 if y <= g + 47 else 4), y, C[1] - (6 if y <= g + 32 else 5 if y <= g + 47 else 4)),
            L(C[0] + (6 if y <= g + 32 else 5 if y <= g + 47 else 4), y, C[1] + (6 if y <= g + 32 else 5 if y <= g + 47 else 4)), CH)
for r, y0, y1 in ((6, g + 14, g + 30), (5, g + 35, g + 45), (4, g + 50, g + 56)):
    for k in range(-r + 2, r - 1, 3):
        for (x, z) in ((C[0] + k, C[1] - r), (C[0] + k, C[1] + r), (C[0] - r, C[1] + k), (C[0] + r, C[1] + k)):
            p.fill(L(x, y0, z), L(x, y0 + 3, z), "minecraft:smooth_sandstone_stairs[facing=north,half=top]") if False else None
            p.fill(L(x, y0 + 1, z), L(x, y0 + 3, z), "minecraft:cut_sandstone")
# pyramidal cap + finial
for k in range(5):
    sq(4 - k, g + 59 + k, g + 59 + k, CUT if k % 2 else SM)
p.fill(L(C[0], g + 64, C[1]), L(C[0], g + 66, C[1]), "minecraft:chiseled_sandstone")
p.set(L(C[0], g + 67, C[1]), "minecraft:lightning_rod")
# sealed great door frame on the east face (recessed niche, closed)
EX = C[0] + 6
p.fill(L(EX, g + 7, C[1] - 4), L(EX, g + 19, C[1] + 4), CH)
p.fill(L(EX, g + 7, C[1] - 3), L(EX, g + 17, C[1] + 3), "minecraft:polished_blackstone_bricks")
p.fill(L(EX - 1, g + 7, C[1] - 3), L(EX - 1, g + 17, C[1] + 3), SS)
p.fill(L(EX, g + 18, C[1] - 3), L(EX, g + 18, C[1] + 3), "minecraft:gold_block")
p.fill(L(EX, g + 7, C[1]), L(EX, g + 16, C[1]), "minecraft:chiseled_polished_blackstone")
# east stairs up the two terraces to the door landing (3 wide)
for k in range(4):   # first terrace: from ground g to g+3 top
    p.fill(L(C[0] + 19 - k, g + 1 + k - 1, C[1] - 2), L(C[0] + 19 - k, g + 1 + k - 1, C[1] + 2), "minecraft:sandstone_stairs[facing=west]")
    p.fill(L(C[0] + 19 - k, lo - 2, C[1] - 2), L(C[0] + 19 - k, g + k - 1, C[1] + 2), SS) if k > 0 else None
for k in range(3):   # second terrace
    p.fill(L(C[0] + 14 - k, g + 4 + k, C[1] - 2), L(C[0] + 14 - k, g + 4 + k, C[1] + 2), "minecraft:sandstone_stairs[facing=west]")
    p.clear(L(C[0] + 14 - k, g + 5 + k, C[1] - 2), L(C[0] + 14 - k, g + 8 + k, C[1] + 2))
    p.fill(L(C[0] + 14 - k, g + 4, C[1] - 2), L(C[0] + 14 - k, g + 3 + k, C[1] + 2), SS) if k > 0 else None
p.clear(L(C[0] + 12, g + 7, C[1] - 2), L(C[0] + 12, g + 10, C[1] + 2))
p.clear(L(C[0] + 15, g + 4, C[1] - 2), L(C[0] + 15, g + 7, C[1] + 2))
# corner obelisks + lanterns on the first terrace
for (dx, dz) in ((-13, -13), (13, -13), (-13, 13), (13, 13)):
    p.fill(L(C[0] + dx, g + 4, C[1] + dz), L(C[0] + dx, g + 10, C[1] + dz), CUT)
    p.set(L(C[0] + dx, g + 11, C[1] + dz), CH)
for dz in (-3, 3):
    p.set(L(C[0] + 16, g + 4, C[1] + dz), "minecraft:lantern")
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\heaven_tower\heaven_tower.json")
print("origin", s.origin, "g", g, "lo", lo)
