"""El Dorado - Leon's older seat, kept modest/qualified: a walled white-and-gold court (seat hall with a domed
throne room, gate, garden) and a small cluster of houses; nothing of later rituals or visitors. Own program."""
import random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, chapel, well, hall, cone
from village import Village

v = Village("el_dorado_seat", -4940, 3164, 70, seed=21, y_hi=140)
s = v.s; p, L = s.p, s.L
G = s.ground(-4970, 3140, -4910, 3190)
W, Q, GOLD = "minecraft:calcite", "minecraft:smooth_quartz", "minecraft:gold_block"
X1, Z1, X2, Z2 = -4972, 3138, -4908, 3190
# enclosure wall (white with gold coping) + east gate toward the volcanic way
for (a, b, c, d) in ((X1, Z1, X2, Z1), (X1, Z2, X2, Z2), (X1, Z1, X1, Z2), (X2, Z1, X2, Z2)):
    p.fill(L(a, G - 3, b), L(c, G, d), "minecraft:stone_bricks")
    p.fill(L(a, G + 1, b), L(c, G + 6, d), W)
    p.fill(L(a, G + 7, b), L(c, G + 7, d), "minecraft:smooth_quartz_slab")
p.clear(L(X2, G + 1, 3161), L(X2, G + 5, 3167))
for z in (3159, 3169):
    p.fill(L(X2 - 1, G - 3, z - 1), L(X2 + 1, G, z + 1), "minecraft:stone_bricks")
    p.fill(L(X2 - 1, G + 1, z - 1), L(X2 + 1, G + 11, z + 1), W)
    p.set(L(X2, G + 12, z), GOLD)
p.fill(L(X2, G + 6, 3160), L(X2, G + 8, 3168), W); p.fill(L(X2, G + 8, 3161), L(X2, G + 8, 3167), GOLD)
v.take(X1, Z1, X2, Z2)
# processional court
p.fill(L(X1 + 1, G, 3161), L(X2, G, 3167), "minecraft:polished_diorite")
p.clear(L(X1 + 1, G + 1, 3161), L(X2 - 1, G + 3, 3167))
p.fill(L(X1 + 1, G, 3163), L(X2, G, 3165), Q)
# seat hall (west end) with gilded dome
hx, hz = -4966, 3150
g = hall(s, hx, hz, 21, 29, "east", wall=W, frame="minecraft:quartz_pillar", roof="minecraft:quartz_stairs", h=11, g=G, base="minecraft:polished_diorite")
p.clear(L(hx - 1, G + 12, hz - 1), L(hx + 21, G + 40, hz + 29))
p.fill(L(hx, G + 12, hz), L(hx + 20, G + 12, hz + 28), Q)
p.walls(L(hx, G + 13, hz), L(hx + 20, G + 13, hz + 28), "minecraft:quartz_slab")
for (cx, cz) in ((hx, hz), (hx + 20, hz), (hx, hz + 28), (hx + 20, hz + 28)):
    p.fill(L(cx, G + 13, cz), L(cx, G + 15, cz), Q); p.set(L(cx, G + 16, cz), GOLD)
p.op(op="sphere", center=[hx + 10 - s.x1, G + 14 - s.OY, hz + 14 - s.z1], radius=7, block=GOLD, hollow=True, half="upper")
p.cyl([hx + 10 - s.x1, hz + 14 - s.z1], G + 12 - s.OY, G + 14 - s.OY, 7.5, W)
p.set(L(hx + 10, G + 22, hz + 14), "minecraft:lightning_rod")
p.fill(L(hx + 1, G + 1, hz + 13), L(hx + 19, G + 1, hz + 15), "minecraft:red_carpet")
p.fill(L(hx + 1, G + 1, hz + 11), L(hx + 3, G + 2, hz + 17), Q)
p.set(L(hx + 2, G + 3, hz + 14), "minecraft:quartz_stairs[facing=east]")
p.fill(L(hx + 1, G + 3, hz + 13), L(hx + 1, G + 6, hz + 15), GOLD)
for zz in (hz + 4, hz + 24):
    for xx in range(hx + 4, hx + 18, 4):
        p.fill(L(xx, G + 1, zz), L(xx, G + 10, zz), "minecraft:quartz_pillar")
# garden basins either side of the court
for (a, b) in ((-4940, 3144), (-4940, 3176)):
    p.fill(L(a - 8, G, b - 4), L(a + 8, G, b + 4), "minecraft:grass_block")
    p.fill(L(a - 6, G - 1, b - 1), L(a + 6, G, b + 1), Q)
    p.fill(L(a - 5, G, b), L(a + 5, G, b), "minecraft:water")
    for xx in range(a - 7, a + 8, 4):
        p.set(L(xx, G + 1, b - 3), "minecraft:flowering_azalea"); p.set(L(xx, G + 1, b + 3), "minecraft:flowering_azalea")
# houses outside the wall
COLD = [{"wall": "minecraft:calcite", "frame": "minecraft:stripped_birch_log", "roof": "minecraft:quartz_stairs"},
        {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:stripped_birch_log", "roof": "minecraft:waxed_cut_copper_stairs"}]
v.houses(6, COLD, rmin=40, spacing=13)
prog = s.dump(r"C:\ttl\r2-src\world\build\programs\el_dorado\el_dorado.json")
print("origin", s.origin)
