"""Coleus - qualified version: a small desert border settlement (walled caravan post) only, per sites.tsv
'hold_boundary_and_plots'. No palace complex, no OVA events. Own program."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, well, stall

s = Site("coleus_border_post", -3548, -888, -3492, -786)
p, L = s.p, s.L
rng = random.Random(33)
G = 68
SS, CUT, SM = "minecraft:sandstone", "minecraft:cut_sandstone", "minecraft:smooth_sandstone"

def dhouse(x, z, w, d, door, floors=1):
    g = s.ground(x, z, x + w - 1, z + d - 1)
    x2, z2 = x + w - 1, z + d - 1
    H = 4 * floors
    p.fill(L(x, g - 3, z), L(x2, g, z2), SS)
    p.walls(L(x, g + 1, z), L(x2, g + H, z2), rng.choice([SM, SS, "minecraft:terracotta"]))
    p.clear(L(x + 1, g + 1, z + 1), L(x2 - 1, g + H, z2 - 1))
    p.fill(L(x + 1, g, z + 1), L(x2 - 1, g, z2 - 1), "minecraft:orange_terracotta") if False else None
    p.fill(L(x, g + H + 1, z), L(x2, g + H + 1, z2), CUT)
    p.walls(L(x, g + H + 2, z), L(x2, g + H + 2, z2), "minecraft:smooth_sandstone_slab")
    for (a, b, c, e) in ((x, z, x2, z), (x, z2, x2, z2), (x, z, x, z2), (x2, z, x2, z2)):
        p.windows(L(a, g + 1, b), L(c, g + 3, e), "minecraft:air", spacing=3, height=1, bottom=1, margin=2)
    if door in ("north", "south"):
        dz = z if door == "north" else z2
        p.clear(L(x + w // 2, g + 1, dz), L(x + w // 2, g + 2, dz))
    else:
        dx = x if door == "west" else x2
        p.clear(L(dx, g + 1, z + d // 2), L(dx, g + 2, z + d // 2))
    p.set(L(x + 1, g + 1, z + 1), "minecraft:barrel[facing=up]")
    p.set(L(x2 - 1, g + 1, z2 - 1), "minecraft:decorated_pot") if False else None
    p.fill(L(x2 - 1, g + 1, z + 1), L(x2 - 1, g + 1, z + 2), "minecraft:red_carpet")
    p.set(L(x + w // 2, g + H, z + d // 2), "minecraft:lantern[hanging=true]")
    # awning over the door
    return g

def palm(x, z, h=6):
    g = s.H(x, z)[0]
    for k in range(h):
        p.set(L(x + (1 if k > h - 3 else 0), g + 1 + k, z), "minecraft:jungle_log")
    tx, ty = x + 1, g + h
    for (dx, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (3, 0), (-3, 0), (0, 3), (0, -3)):
        yy = ty + (1 if abs(dx) + abs(dz) == 1 else (0 if abs(dx) + abs(dz) == 2 else -1))
        p.set(L(tx + dx, yy, z + dz), "minecraft:jungle_leaves[persistent=true]")
    p.set(L(tx, ty + 1, z), "minecraft:jungle_leaves[persistent=true]")

# low mud-brick enclosure with a south gate
X1, X2, Z1, Z2 = -3540, -3500, -880, -842
p.fill(L(X1, G - 3, Z1), L(X2, G, Z2), SS) if False else None
for (a, b, c, e) in ((X1, Z1, X2, Z1), (X1, Z2, X2, Z2), (X1, Z1, X1, Z2), (X2, Z1, X2, Z2)):
    p.fill(L(a, G - 2, b), L(c, G, e), SS)
    p.fill(L(a, G + 1, b), L(c, G + 4, e), "minecraft:mud_bricks")
    p.fill(L(a, G + 5, b), L(c, G + 5, e), "minecraft:mud_brick_slab")
p.clear(L(-3522, G + 1, Z2), L(-3518, G + 5, Z2))        # south gate
p.clear(L(-3522, G + 1, Z1), L(-3518, G + 5, Z1))        # north gate (onward to Lubelius side)
for gx in (-3524, -3516):
    for gz in (Z2, Z1):
        p.fill(L(gx, G - 2, gz - 1), L(gx + 1, G, gz + 1), SS)
        p.fill(L(gx, G + 1, gz - 1), L(gx + 1, G + 8, gz + 1), CUT)
        p.fill(L(gx, G + 9, gz - 1), L(gx + 1, G + 9, gz + 1), "minecraft:chiseled_sandstone")
for gz in (Z2, Z1):
    p.fill(L(-3522, G + 6, gz), L(-3518, G + 8, gz), CUT)
# central yard
p.fill(L(-3530, G, -870), L(-3510, G, -850), "minecraft:smooth_sandstone")
p.clear(L(-3530, G + 1, -870), L(-3510, G + 3, -850))
p.path([[-3520 - s.x1, Z2 - s.z1], [-3520 - s.x1, Z1 - s.z1]], G - s.OY, 3, "minecraft:smooth_sandstone")
well(s, -3520, -860, g=G)
for (x, z, c) in ((-3527, -866, "minecraft:orange_wool"), (-3513, -866, "minecraft:yellow_wool"), (-3527, -854, "minecraft:white_wool")):
    stall(s, x, z, c, g=G)
# houses inside the enclosure
for (x, z, w, d, door, f) in ((-3538, -878, 9, 8, "east", 2), (-3538, -866, 8, 8, "east", 1), (-3538, -855, 8, 8, "east", 1),
                              (-3509, -878, 8, 9, "west", 1), (-3509, -866, 8, 8, "west", 2), (-3509, -855, 8, 8, "west", 1)):
    dhouse(x, z, w, d, door, f)
# small domed customs house just inside the north gate
g = dhouse(-3516, -877, 7, 6, "south", 1)
p.op(op="sphere", center=[-3513 - s.x1, g + 6 - s.OY, -874 - s.z1], radius=3, block="minecraft:smooth_sandstone", half="upper")
p.set(L(-3527, g + 10, -876), "minecraft:gold_block") if False else None
for (x, z) in ((-3534, -846), (-3506, -846), (-3545, -835), (-3495, -850)):
    palm(x, z)
# road from the south gate down to the end of the royal approach
p.path([[-3520 - s.x1, Z2 - s.z1 + 1], [-3520 - s.x1, -790 - s.z1]], G - s.OY, 3, "minecraft:smooth_sandstone") if False else None
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\coleus\coleus.json")
print("origin", s.origin)
