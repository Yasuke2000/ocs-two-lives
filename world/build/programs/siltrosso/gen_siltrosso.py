"""Siltrosso - small independent coastal kingdom (Rosso family seat). Own program, terrain-aware.
Market square at the end of falmuth_road, Rosso palazzo, counting house, chapel, ~12 houses, harbour pier."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, chapel, well, stall, hall, watchtower, farm, cone

s = Site("siltrosso_town", -2550, -1565, -2395, -1462)
p, L = s.p, s.L
rng = random.Random(7)
WARM = [
    {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:stripped_dark_oak_log", "roof": "minecraft:brick_stairs"},
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:stripped_spruce_log", "roof": "minecraft:brick_stairs"},
    {"wall": "minecraft:orange_terracotta", "frame": "minecraft:stripped_dark_oak_log", "roof": "minecraft:mud_brick_stairs"},
    {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:dark_oak_log", "roof": "minecraft:granite_stairs"},
]
G = 64
# market square at the road's end
s.pad(-2445, -1519, -2423, -1497, G, "minecraft:smooth_stone")
p.fill(L(-2443, G, -1517), L(-2425, G, -1499), "minecraft:polished_granite")
p.fill(L(-2440, G, -1514), L(-2428, G, -1502), "minecraft:smooth_sandstone")
well(s, -2434, -1508, g=G)
for (x, z, c) in ((-2441, -1515, "minecraft:red_wool"), (-2427, -1515, "minecraft:orange_wool"), (-2441, -1501, "minecraft:white_wool"), (-2427, -1501, "minecraft:red_wool")):
    stall(s, x, z, c, g=G)
# Rosso palazzo north of the square: two-storey stucco hall + corner tower + loggia
g = hall(s, -2450, -1548, 27, 17, "south", wall="minecraft:smooth_sandstone", frame="minecraft:sandstone", roof="minecraft:brick_stairs", h=10, base="minecraft:polished_granite")
p.fill(L(-2449, g + 5, -1547), L(-2425, g + 5, -1533), "minecraft:dark_oak_planks")
p.fill(L(-2449, g + 5, -1540), L(-2448, g + 5, -1539), "minecraft:air")
for yy in range(g + 1, g + 6):
    p.set(L(-2449, yy, -1539), "minecraft:ladder[facing=east]")
p.fill(L(-2440, g + 1, -1546), L(-2434, g + 1, -1546), "minecraft:red_carpet")
p.fill(L(-2438, g + 1, -1545), L(-2436, g + 2, -1545), "minecraft:polished_granite")
p.set(L(-2437, g + 3, -1545), "minecraft:gold_block")
p.fill(L(-2437, g + 1, -1544), L(-2437, g + 1, -1534), "minecraft:red_carpet")
# corner tower
p.fill(L(-2456, g - 3, -1550), L(-2450, g, -1544), "minecraft:polished_granite")
p.walls(L(-2456, g + 1, -1550), L(-2450, g + 18, -1544), "minecraft:smooth_sandstone")
p.clear(L(-2455, g + 1, -1549), L(-2451, g + 18, -1545))
p.clear(L(-2450, g + 1, -1546), L(-2450, g + 3, -1546))
for yy in range(g + 1, g + 18):
    p.set(L(-2453, yy, -1545), "minecraft:ladder[facing=north]")
p.fill(L(-2455, g + 18, -1549), L(-2451, g + 18, -1545), "minecraft:spruce_planks")
p.set(L(-2453, g + 18, -1545), "minecraft:ladder[facing=north]")
for (a, b) in ((-2456, -1548), (-2456, -1546), (-2453, -1550), (-2450, -1548)):
    p.fill(L(a, g + 14, b), L(a, g + 15, b), "minecraft:glass_pane")
p.roof(L(-2457, g + 19, -1551), L(-2449, 0, -1543), "hip", "minecraft:brick_stairs", fill="minecraft:bricks")
p.set(L(-2453, g + 24, -1547), "minecraft:red_banner")
# loggia (arcade) in front of the palazzo
for x in range(-2448, -2425, 4):
    p.fill(L(x, g + 1, -1530), L(x, g + 4, -1530), "minecraft:smooth_quartz")
p.fill(L(-2449, g + 5, -1531), L(-2425, g + 5, -1529), "minecraft:smooth_sandstone_slab")
p.fill(L(-2449, g, -1531), L(-2425, g, -1529), "minecraft:polished_granite")
p.path([[-2437 - s.x1, -1528 - s.z1], [-2437 - s.x1, -1520 - s.z1]], G - s.OY, 3, "minecraft:polished_granite")
# counting house (east of the square)
hall(s, -2420, -1516, 11, 9, "west", wall="minecraft:white_terracotta", frame="minecraft:stripped_dark_oak_log", roof="minecraft:brick_stairs", h=6, base="minecraft:polished_granite")
# chapel (south-west)
chapel(s, -2458, -1492, facing="north", wall="minecraft:calcite", roof="minecraft:brick_stairs")
# houses
lots = [(-2410, -1500, 8, 8, "south") ,
        (-2446, -1492, 8, 8, "north"), (-2436, -1492, 8, 8, "north"), (-2426, -1491, 8, 7, "north"),
        (-2470, -1516, 8, 9, "east"), (-2470, -1505, 8, 8, "east"), (-2482, -1512, 8, 8, "east"),
        (-2470, -1530, 9, 8, "south"), (-2412, -1528, 8, 8, "south"), (-2412, -1540, 8, 8, "west")]
from kit2 import road_cells, clash
RC = road_cells(1, (s.x1, s.z1, s.x2, s.z2))
lots = [l for l in lots if not clash(RC, l[0] - 1, l[1] - 1, l[0] + l[2], l[1] + l[3]) or print("skip lot on road", l)]
for (x, z, w, d, door) in lots:
    s.house(x, z, w, d, door, rng, WARM, floors=rng.choice([1, 2, 2]))
# lanes
def lane(pts, w=3, block="minecraft:polished_granite"):
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(abs(bx - ax), abs(bz - az))
        for k in range(n + 1):
            x = round(ax + (bx - ax) * k / n); z = round(az + (bz - az) * k / n)
            gg = s.H(x, z)[0]
            for dx in range(-(w // 2), w // 2 + 1):
                for dz in range(-(w // 2), w // 2 + 1):
                    hh = s.H(x + dx, z + dz)[0]
                    if hh is None or "water" in s.H(x + dx, z + dz)[1]:
                        continue
                    p.set(L(x + dx, hh, z + dz), block)
                    p.clear(L(x + dx, hh + 1, z + dz), L(x + dx, hh + 2, z + dz))
lane([(-2446, -1508), (-2474, -1508), (-2500, -1518), (-2514, -1534)])          # harbour street
lane([(-2434, -1496), (-2434, -1484), (-2455, -1480)], 3)                    # to chapel
lane([(-2422, -1508), (-2412, -1508), (-2412, -1520)], 3)
lane([(-2458, -1480), (-2455, -1482)], 3)
# harbour pier (deck at top 64 = land), posts down into the sea, small boathouse at the root
for x in range(-2546, -2513):
    for z in (-1537, -1536, -1535):
        p.set(L(x, 63, z), "minecraft:spruce_planks")
    if x % 4 == 0:
        for z in (-1538, -1534):
            p.fill(L(x, 54, z), L(x, 64, z), "minecraft:spruce_log")
            p.set(L(x, 65, z), "minecraft:lantern") if x % 8 == 0 else None
for x in range(-2546, -2513, 2):
    p.set(L(x, 64, -1538), "minecraft:spruce_fence") if x % 4 else None
    p.set(L(x, 64, -1534), "minecraft:spruce_fence") if x % 4 else None
p.fill(L(-2547, 63, -1540), L(-2547, 64, -1532), "minecraft:spruce_planks") if False else None
p.fill(L(-2516, 63, -1537), L(-2510, 63, -1535), "minecraft:spruce_planks")
watchtower(s, -2506, -1540, h=10)
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\siltrosso\siltrosso.json")
print(len(prog["ops"]), "ops", "origin", s.origin)
