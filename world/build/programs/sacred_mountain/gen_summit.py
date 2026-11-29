"""Inner Sanctum (Oku-no-in) on the Sacred Mountain summit knoll: stone stair (grade 1, 3 wide) from the y174 plateau,
a stone podium on the knoll top, and the handover inner-sanctum model rotated so its entrance faces east (toward the
stair and the cathedral far below). Own program + handover model. Origin world (-4480, 168, -818)."""
import sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P

OX, OY, OZ = -4480, 168, -818
def L(x, y, z):
    return [x - OX, y - OY, z - OZ]
SHRINE = r"C:/ttl/r2-handover/05-canonlocaties/Lubelius-en-canonstudie/canon-additions-r2/model/inner-sanctum-architecture-UNPLACED.nbt"
p = P("sacred_inner_sanctum_summit", [52, 52, 17])
SB, PA, QB = "minecraft:stone_bricks", "minecraft:polished_andesite", "minecraft:quartz_bricks"
# podium (retaining stone, quartz cornice)
p.fill(L(-4479, 172, -815), L(-4462, 198, -802), SB)
p.fill(L(-4479, 199, -815), L(-4462, 199, -802), PA)
p.walls(L(-4479, 198, -815), L(-4462, 198, -802), QB)
p.clear(L(-4479, 200, -815), L(-4462, 214, -802))
# stair: 24 steps from the plateau (top 174) up to the landing (top 200)
for i in range(24):
    x, y = -4433 - i, 175 + i
    p.fill(L(x, 172, -810), L(x, y - 1, -808), SB)
    p.fill(L(x, y, -810), L(x, y, -808), "minecraft:stone_brick_stairs[facing=west]")
    p.clear(L(x, y + 1, -810), L(x, y + 4, -808))
    for z in (-811, -807):                       # low kerbs both sides
        p.fill(L(x, 172, z), L(x, y, z), SB)
p.fill(L(-4461, 172, -811), L(-4457, 198, -807), SB)    # landing in front of the podium
p.fill(L(-4461, 199, -810), L(-4457, 199, -808), PA)
p.fill(L(-4461, 199, -811), L(-4457, 199, -811), QB); p.fill(L(-4461, 199, -807), L(-4457, 199, -807), QB)
p.clear(L(-4461, 200, -811), L(-4457, 204, -807))
# start posts on the plateau and at the landing
for (x, y) in ((-4432, 175), (-4458, 200)):
    for z in (-812, -806):
        p.fill(L(x, y - 1, z), L(x, y + 2, z), "minecraft:quartz_pillar")
        p.set(L(x, y + 3, z), "minecraft:lantern")
for i in range(4, 24, 6):                        # lanterns on the kerbs
    p.set(L(-4433 - i, 176 + i, -811), "minecraft:lantern")
    p.set(L(-4433 - i, 176 + i, -807), "minecraft:lantern")
# the handover Inner Sanctum model, entrance turned to face east
p.op(op="stamp", structure=SHRINE, at=L(-4478, 199, -814), rotate=90)
prog = p.dump(r"C:\ttl\r2-src\world\build\programs\sacred_mountain\summit.json")
print(len(prog["ops"]), "ops")
