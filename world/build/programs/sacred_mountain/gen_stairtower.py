"""Pilgrims' stair tower on the Sacred Mountain trail: closes the 26-blocks-in-4 cliff seam (x -4228..-4216, z ~-856)
between the worldgen trail (top ~114) and the y174 plateau with five 12-step switchback flights (grade 1).
Own program. Origin world (-4232, 96, -874): local = world - origin."""
import sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit import P

OX, OY, OZ = -4232, 96, -874
def L(x, y, z):
    return [x - OX, y - OY, z - OZ]
p = P("sacred_stair_tower", [20, 96, 24])
SB, PA = "minecraft:stone_bricks", "minecraft:polished_andesite"
XW, XE, ZN, ZS = -4224, -4216, -872, -853
TOP = 178
# solid base and shell
p.fill(L(XW, 96, ZN), L(XE, 114, ZS), SB)
p.walls(L(XW, 115, ZN), L(XE, TOP, ZS), SB)
p.clear(L(XW + 1, 115, ZN + 1), L(XE - 1, TOP, ZS - 1))
for (x, z) in ((XW, ZN), (XE, ZN), (XW, ZS), (XE, ZS)):
    p.fill(L(x, 115, z), L(x, TOP + 1, z), "minecraft:calcite")
p.fill(L(XW, TOP + 1, ZN), L(XE, TOP + 1, ZS), SB)
p.roof(L(XW - 1, TOP + 2, ZN - 1), L(XE + 1, 0, ZS + 1), "hip", "minecraft:deepslate_tile_stairs", fill="minecraft:deepslate_tiles")
# spine between the two lanes
p.fill(L(-4220, 115, -868), L(-4220, TOP, -857), SB)
LANE_A, LANE_B = (-4223, -4221), (-4219, -4217)
def landing(zr, y):
    p.fill(L(-4223, y, zr[0]), L(-4217, y, zr[1]), PA)
def flight(lane, y0, north):
    for k in range(12):
        z = -857 - k if north else -868 + k
        y = y0 + 1 + k
        p.fill(L(lane[0], y, z), L(lane[1], y, z), f"minecraft:stone_brick_stairs[facing={'north' if north else 'south'}]")
        p.fill(L(lane[0], y - 1, z), L(lane[1], y - 1, z), SB) if k > 0 else None
N_LAND, S_LAND = (-871, -869), (-856, -854)
flight(LANE_B, 114, True);  landing(N_LAND, 126)
flight(LANE_A, 126, False); landing(S_LAND, 138)
flight(LANE_B, 138, True);  landing(N_LAND, 150)
flight(LANE_A, 150, False); landing(S_LAND, 162)
flight(LANE_B, 162, True);  landing(N_LAND, 174)
# keep the south landing at 138/162 off lane B's lower flights: only lane A side + spine gap is fine (lane B below is 114 landing)
# bottom entrance (east wall, at the south landing) and top exit (west wall, at the north landing)
p.clear(L(XE, 115, -856), L(XE, 117, -854))
p.fill(L(XE + 1, 114, -856), L(XE + 2, 114, -854), SB)
p.clear(L(XE + 1, 115, -856), L(XE + 2, 117, -854))
p.clear(L(XW, 175, -871), L(XW, 177, -869))
p.fill(L(-4230, 168, -871), L(XW - 1, 173, -869), SB)
p.fill(L(-4230, 174, -871), L(XW - 1, 174, -869), PA)
p.clear(L(-4230, 175, -871), L(XW - 1, 177, -869))
for z in (-872, -868):
    p.fill(L(-4229, 175, z), L(XW - 1, 175, z), "minecraft:stone_brick_wall")
# light + windows
for y in (118, 130, 142, 154, 166, 178):
    p.set(L(-4220, min(y, TOP - 1), -870), "minecraft:lantern") if False else None
for (y, z) in ((128, -870), (152, -870), (140, -855), (164, -855)):
    p.set(L(-4220, y - 1, z), "minecraft:air") if False else None
for y in (127, 151, 175):
    p.set(L(-4218, y, -872 + 1), "minecraft:lantern") if False else None
for y in (124, 136, 148, 160, 172):
    p.fill(L(XE, y, -862), L(XE, y + 1, -862), "minecraft:air")
    p.fill(L(XW, y, -862), L(XW, y + 1, -862), "minecraft:air")
for (y, z) in ((127, -870), (139, -855), (151, -870), (163, -855), (175, -870)):
    p.set(L(-4220, y + 2, z), "minecraft:lantern[hanging=true]") if False else None
    p.set(L(-4222 if z == -855 else -4218, y, -871 if z == -870 else -856), "minecraft:lantern") if False else None
# hanging lanterns under each landing's ceiling-free space: put lanterns on the spine top of each flight end
for y in (126, 138, 150, 162, 174):
    z = -869 if y in (126, 150, 174) else -856
    p.set(L(-4220, y + 1, z), "minecraft:lantern")
# white church banner over the bottom door
p.set(L(XE + 1, 119, -855), "minecraft:white_wall_banner[facing=east]")
prog = p.dump(r"C:\ttl\r2-src\world\build\programs\sacred_mountain\stair_tower.json")
print(len(prog["ops"]), "ops")
