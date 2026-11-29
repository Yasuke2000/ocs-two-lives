"""Western belt settlements (own programs, terrain-aware): Morgdahl (mill only), Raja (early mining town),
Nostraille (wool hall only), Rostia (duke's seat), Yuzalgh, Yggdonia (hamlets), Ghastone (caravanserai).
Usage: gen_belt.py <site>  -> writes world/build/programs/<site>/<site>.json and prints the origin."""
import json, math, random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from village import Village, COUNTRY
from kit2 import chapel, well, stall, hall, watchtower, farm, cone

def windmill(v, x, z):
    s = v.s; p, L = s.p, s.L
    g = s.ground(x - 4, z - 4, x + 4, z + 4)
    lo = s.ground(x - 5, z - 5, x + 5, z + 5, "min")
    p.cyl([x - s.x1, z - s.z1], lo - 2 - s.OY, g - s.OY, 4.5, "minecraft:cobblestone")
    p.cyl([x - s.x1, z - s.z1], g + 1 - s.OY, g + 4 - s.OY, 4.5, "minecraft:cobblestone", hollow=True)
    p.cyl([x - s.x1, z - s.z1], g + 5 - s.OY, g + 13 - s.OY, 3.5, "minecraft:spruce_planks", hollow=True)
    p.cyl([x - s.x1, z - s.z1], g - s.OY, g - s.OY, 3.5, "minecraft:spruce_planks")
    p.cyl([x - s.x1, z - s.z1], g + 5 - s.OY, g + 5 - s.OY, 3.5, "minecraft:spruce_planks")
    p.cyl([x - s.x1, z - s.z1], g + 4 - s.OY, g + 4 - s.OY, 4.5, "minecraft:spruce_planks", hollow=True)
    cone(p, x - s.x1, z - s.z1, g + 14 - s.OY, 4.5, "minecraft:dark_oak_planks", steep=2)
    p.clear(L(x, g + 1, z + 4), L(x, g + 2, z + 4))                 # door south
    p.set(L(x, g, z + 5), "minecraft:cobblestone")
    for yy in range(g + 1, g + 5):
        p.set(L(x, yy, z - 3), "minecraft:ladder[facing=south]")
    p.clear(L(x, g + 5, z - 3), L(x, g + 5, z - 3)); p.set(L(x, g + 5, z - 3), "minecraft:ladder[facing=south]")
    p.set(L(x + 2, g + 1, z), "minecraft:grindstone[face=floor,facing=north]")
    p.set(L(x - 2, g + 1, z), "minecraft:barrel[facing=up]"); p.set(L(x - 2, g + 1, z - 1), "minecraft:hay_block")
    # sails on the east face: hub + four arms
    hx, hy = x + 5, g + 10
    p.line(L(x + 4, hy, z), L(hx, hy, z), "minecraft:spruce_log[axis=x]")
    for (dy, dz) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(1, 8):
            yy, zz = hy + dy * k, z + dz * k
            if yy <= g + 1:
                break
            p.set(L(hx, yy, zz), "minecraft:spruce_fence")
            if k >= 2:
                if dy:
                    p.set(L(hx, yy, zz + 1), "minecraft:white_wool")
                else:
                    p.set(L(hx, yy - 1, zz), "minecraft:white_wool")
    v.take(x - 5, z - 5, x + 6, z + 5)
    return g

def mine(v, x, z):
    """Timber headframe over a ladder shaft down to a small gallery with ore faces and a rail cart."""
    s = v.s; p, L = s.p, s.L
    g = s.ground(x - 3, z - 3, x + 3, z + 3)
    p.fill(L(x - 3, g - 2, z - 3), L(x + 3, g, z + 3), "minecraft:spruce_planks")
    p.fill(L(x - 1, g - 14, z - 1), L(x + 1, g, z + 1), "minecraft:air")
    p.walls(L(x - 2, g - 14, z - 2), L(x + 2, g - 1, z + 2), "minecraft:spruce_planks")
    for yy in range(g - 13, g + 1):
        p.set(L(x, yy, z + 1), "minecraft:ladder[facing=north]")
    p.walls(L(x - 2, g + 1, z - 2), L(x + 2, g + 1, z + 2), "minecraft:spruce_fence")
    p.clear(L(x, g + 1, z + 2), L(x, g + 1, z + 2))
    for (a, b) in ((x - 3, z - 3), (x + 3, z - 3), (x - 3, z + 3), (x + 3, z + 3)):
        p.line(L(a, g + 1, b), L(x + (1 if a < x else -1), g + 11, z + (1 if b < z else -1)), "minecraft:stripped_spruce_log")
    p.fill(L(x - 1, g + 12, z - 1), L(x + 1, g + 12, z + 1), "minecraft:spruce_planks")
    p.set(L(x, g + 11, z), "minecraft:chain"); p.fill(L(x, g + 5, z), L(x, g + 10, z), "minecraft:chain")
    p.set(L(x, g + 13, z), "minecraft:spruce_slab")
    # gallery
    gy = g - 14
    p.fill(L(x - 2, gy - 1, z - 10), L(x + 2, gy - 1, z - 1), "minecraft:stone")
    p.clear(L(x - 1, gy, z - 9), L(x + 1, gy + 2, z - 1))
    for zz in range(z - 9, z - 1, 3):
        p.set(L(x - 2, gy + 1, zz), "minecraft:iron_ore"); p.set(L(x + 2, gy, zz + 1), "minecraft:coal_ore")
        p.fill(L(x - 1, gy + 3, zz), L(x + 1, gy + 3, zz), "minecraft:spruce_planks")
        p.fill(L(x - 1, gy, zz), L(x - 1, gy + 2, zz), "minecraft:spruce_fence") if False else None
    p.fill(L(x, gy, z - 9), L(x, gy, z - 2), "minecraft:rail[shape=north_south]")
    p.set(L(x + 1, gy + 2, z - 5), "minecraft:lantern[hanging=true]") if False else None
    p.set(L(x - 1, gy, z - 8), "minecraft:lantern")
    v.take(x - 4, z - 4, x + 4, z + 4)
    return g

def caravanserai(v, x, z, n=25):
    s = v.s; p, L = s.p, s.L
    g = s.ground(x, z, x + n - 1, z + n - 1)
    lo = s.ground(x - 1, z - 1, x + n, z + n, "min")
    x2, z2 = x + n - 1, z + n - 1
    p.fill(L(x, lo - 2, z), L(x2, g, z2), "minecraft:sandstone")
    p.fill(L(x + 6, g, z + 6), L(x2 - 6, g, z2 - 6), "minecraft:packed_mud")
    for (a, b, c, d) in ((x, z, x2, z + 5), (x, z2 - 5, x2, z2), (x, z, x + 5, z2), (x2 - 5, z, x2, z2)):
        p.fill(L(a, g + 1, b), L(c, g + 5, d), "minecraft:mud_bricks")
        p.clear(L(a + 1, g + 1, b + 1), L(c - 1, g + 4, d - 1))
        p.fill(L(a, g + 6, b), L(c, g + 6, d), "minecraft:smooth_sandstone_slab")
    p.clear(L(x + 6, g + 1, z + 6), L(x2 - 6, g + 6, z2 - 6))
    for k in range(x + 7, x2 - 6, 3):                      # arcade openings onto the yard
        p.clear(L(k, g + 1, z + 5), L(k + 1, g + 3, z + 5)); p.clear(L(k, g + 1, z2 - 5), L(k + 1, g + 3, z2 - 5))
    for k in range(z + 7, z2 - 6, 3):
        p.clear(L(x + 5, g + 1, k), L(x + 5, g + 3, k + 1)); p.clear(L(x2 - 5, g + 1, k), L(x2 - 5, g + 3, k + 1))
    mid = x + n // 2
    p.clear(L(mid - 1, g + 1, z2 - 5), L(mid + 1, g + 4, z2))   # south gate passage
    p.clear(L(mid - 1, g + 1, z), L(mid + 1, g + 4, z + 5))     # north gate passage
    p.fill(L(mid - 2, g + 5, z2), L(mid + 2, g + 8, z2), "minecraft:cut_sandstone")
    p.clear(L(mid - 1, g + 5, z2), L(mid + 1, g + 5, z2))
    for k in range(x + 2, x2 - 1, 6):
        p.set(L(k, g + 4, z + 2), "minecraft:lantern[hanging=true]"); p.set(L(k, g + 4, z2 - 2), "minecraft:lantern[hanging=true]")
        p.set(L(k, g + 1, z + 1), "minecraft:hay_block"); p.set(L(k + 1, g + 1, z2 - 1), "minecraft:barrel[facing=up]")
    for k in range(z + 2, z2 - 1, 5):
        p.set(L(x + 1, g + 1, k), "minecraft:white_bed[facing=north,part=foot]") if False else None
        p.fill(L(x + 1, g + 1, k), L(x + 3, g + 1, k), "minecraft:red_carpet")
    well(s, x + n // 2, z + n // 2, g=g)
    v.take(x - 1, z - 1, x2 + 1, z2 + 1)
    return g

def manor(v, x, z):
    s = v.s; p, L = s.p, s.L
    g = hall(s, x, z, 21, 13, "south", wall="minecraft:stone_bricks", frame="minecraft:polished_andesite", roof="minecraft:deepslate_tile_stairs", h=9, base="minecraft:cobblestone")
    p.fill(L(x + 1, g + 5, z + 1), L(x + 19, g + 5, z + 11), "minecraft:dark_oak_planks")
    p.clear(L(x + 1, g + 5, z + 6), L(x + 1, g + 5, z + 6))
    for yy in range(g + 1, g + 6):
        p.set(L(x + 1, yy, z + 6), "minecraft:ladder[facing=east]")
    p.fill(L(x + 8, g + 1, z + 1), L(x + 12, g + 1, z + 1), "minecraft:blue_carpet")
    p.fill(L(x + 9, g + 1, z + 2), L(x + 11, g + 2, z + 2), "minecraft:polished_andesite")
    p.set(L(x + 10, g + 3, z + 2), "minecraft:dark_oak_stairs[facing=south]")
    p.fill(L(x + 10, g + 1, z + 3), L(x + 10, g + 1, z + 11), "minecraft:blue_carpet")
    # side tower
    tx, tz = x - 3, z - 3
    p.fill(L(tx, g - 4, tz), L(tx + 6, g, tz + 6), "minecraft:stone_bricks")
    p.walls(L(tx, g + 1, tz), L(tx + 6, g + 16, tz + 6), "minecraft:stone_bricks")
    p.clear(L(tx + 1, g + 1, tz + 1), L(tx + 5, g + 16, tz + 5))
    p.clear(L(tx + 6, g + 1, tz + 4), L(tx + 6, g + 2, tz + 4))
    for yy in range(g + 1, g + 17):
        p.set(L(tx + 3, yy, tz + 5), "minecraft:ladder[facing=north]")
    p.fill(L(tx + 1, g + 16, tz + 1), L(tx + 5, g + 16, tz + 5), "minecraft:spruce_planks")
    p.set(L(tx + 3, g + 16, tz + 5), "minecraft:ladder[facing=north]")
    for k in range(0, 7, 2):
        p.set(L(tx + k, g + 17, tz), "minecraft:stone_bricks"); p.set(L(tx + k, g + 17, tz + 6), "minecraft:stone_bricks")
        p.set(L(tx, g + 17, tz + k), "minecraft:stone_bricks"); p.set(L(tx + 6, g + 17, tz + k), "minecraft:stone_bricks")
    p.set(L(tx + 3, g + 17, tz + 3), "minecraft:spruce_fence"); p.set(L(tx + 3, g + 18, tz + 3), "minecraft:blue_banner")
    v.take(tx - 1, tz - 1, x + 21, z + 14)
    # walled garden south
    gz1, gz2 = z + 15, z + 27
    gg = s.ground(x, gz1, x + 20, gz2)
    p.walls(L(x, gg + 1, gz1), L(x + 20, gg + 2, gz2), "minecraft:stone_brick_wall")
    p.clear(L(x + 9, gg + 1, gz2), L(x + 11, gg + 2, gz2)); p.clear(L(x + 9, gg + 1, gz1), L(x + 11, gg + 2, gz1))
    p.path([[x + 10 - s.x1, gz1 - s.z1], [x + 10 - s.x1, gz2 - s.z1]], gg - s.OY, 3, "minecraft:packed_mud")
    p.scatter(L(x + 1, gg + 1, gz1 + 1), L(x + 20 - 1, gg + 1, gz2 - 1), "minecraft:rose_bush", 0.06, seed=3) if False else None
    p.scatter(L(x + 1, gg + 1, gz1 + 1), L(x + 7, gg + 1, gz2 - 1), "minecraft:poppy", 0.25, seed=3)
    p.scatter(L(x + 13, gg + 1, gz1 + 1), L(x + 19, gg + 1, gz2 - 1), "minecraft:cornflower", 0.25, seed=4)
    v.take(x, gz1, x + 20, gz2)
    return g

def run(site):
    out = rf"C:\ttl\r2-src\world\build\programs\{site}\{site}.json"
    if site == "morgdahl":
        v = Village("morgdahl_mill", -3200, 330, 34, seed=11)
        windmill(v, -3212, 344)
        g = hall(v.s, -3200, 338, 13, 8, "west", wall="minecraft:spruce_planks", frame="minecraft:stripped_spruce_log", roof="minecraft:spruce_stairs", h=5)
        p, L = v.s.p, v.s.L
        for k in range(-3198, -3189, 2):
            p.set(L(k, g + 1, 339), "minecraft:hay_block"); p.set(L(k, g + 1, 344), "minecraft:barrel[facing=up]")
        v.take(-3201, 337, -3187, 346)
        for (a, b, c, d) in ((-3226, 316, -3212, 326), (-3240, 352, -3228, 362)):
            if v.free(a, b, c, d, pad=1):
                farm(v.s, a, b, c, d); v.take(a, b, c, d)
        v.houses(2, COUNTRY, rmin=18)
    elif site == "raja":
        v = Village("raja_mining_town", -2850, 360, 40, seed=12)
        mine(v, -2830, 392)
        p, L = v.s.p, v.s.L
        g = hall(v.s, -2846, 384, 9, 7, "east", wall="minecraft:cobblestone", frame="minecraft:spruce_log", roof="minecraft:spruce_stairs", h=5)
        p.set(L(-2844, g + 1, 386), "minecraft:blast_furnace[facing=east]"); p.set(L(-2844, g + 1, 388), "minecraft:anvil[facing=north]")
        p.set(L(-2843, g + 1, 386), "minecraft:furnace[facing=east]"); p.fill(L(-2842, g + 1, 389), L(-2840, g + 1, 389), "minecraft:chest[facing=north]") if False else None
        v.take(-2847, 383, -2837, 391)
        for (k, b) in enumerate(("minecraft:coal_ore", "minecraft:iron_ore", "minecraft:cobblestone", "minecraft:raw_iron_block")):
            gg = v.s.H(-2822 + k, 384)[0]
            p.set(L(-2822 + k, gg + 1, 384), b)
        v.take(-2823, 383, -2817, 385)
        well(v.s, -2862, 372)
        v.take(-2864, 370, -2860, 374)
        v.houses(7, COUNTRY)
    elif site == "nostraille":
        v = Village("nostraille_wool_hall", -2550, 330, 34, seed=13)
        p, L = v.s.p, v.s.L
        x, z = -2560, 339
        g = hall(v.s, x, z, 21, 11, "north", wall="minecraft:white_terracotta", frame="minecraft:dark_oak_log", roof="minecraft:dark_oak_stairs", h=6)
        for k, c in enumerate(("white", "white", "light_gray", "brown", "white", "black", "white")):
            p.fill(L(x + 2 + 2 * k, g + 1, z + 7), L(x + 2 + 2 * k, g + 2, z + 8), f"minecraft:{c}_wool")
        for k in range(x + 3, x + 18, 4):
            p.set(L(k, g + 1, z + 3), "minecraft:loom[facing=south]")
        v.take(x - 1, z - 2, x + 21, z + 11)
        gg = v.s.ground(-2534, 336, -2522, 348)
        pen = (-2534, 336, -2522, 348)
        if v.free(*pen, pad=1):
            p.walls(L(pen[0], gg + 1, pen[1]), L(pen[2], gg + 1, pen[3]), "minecraft:oak_fence")
            p.set(L(pen[0], gg + 1, pen[1] + 6), "minecraft:oak_fence_gate[facing=west]")
            p.set(L(pen[0] + 6, gg + 1, pen[1] + 6), "minecraft:hay_block")
            v.take(*pen)
        v.houses(3, COUNTRY, rmin=16)
    elif site == "rostia":
        v = Village("rostia_ducal_seat", -2780, 200, 44, seed=14)
        manor(v, -2790, 180)
        chapel(v.s, -2760, 214, facing="north")
        v.take(-2761, 213, -2753, 225)
        v.houses(5, COUNTRY, rmin=22)
    elif site == "yuzalgh":
        v = Village("yuzalgh_hamlet", -2350, 300, 26, seed=15)
        well(v.s, -2340, 310); v.take(-2342, 308, -2338, 312)
        if v.free(-2368, 312, -2356, 322, pad=1):
            farm(v.s, -2368, 312, -2356, 322); v.take(-2368, 312, -2356, 322)
        v.houses(3, COUNTRY, rmin=8, spacing=11)
    elif site == "yggdonia":
        v = Village("yggdonia_hamlet", -2150, -80, 28, seed=16)
        watchtower(v.s, -2150, -96, h=12); v.take(-2153, -99, -2147, -93)
        well(v.s, -2150, -80); v.take(-2152, -82, -2148, -78)
        if v.free(-2136, -76, -2124, -66, pad=1):
            farm(v.s, -2136, -76, -2124, -66); v.take(-2136, -76, -2124, -66)
        v.houses(3, COUNTRY, rmin=8, spacing=11)
    elif site == "ghastone":
        v = Village("ghastone_caravanserai", -3200, -300, 36, seed=17)
        caravanserai(v, -3236, -332)
        p, L = v.s.p, v.s.L
        for (x, z, c) in ((-3190, -318, "minecraft:orange_wool"), (-3190, -310, "minecraft:white_wool")):
            stall(v.s, x, z, c, axis="z"); v.take(x - 2, z - 2, x + 2, z + 2)
        watchtower(v.s, -3182, -280, h=10); v.take(-3185, -283, -3179, -277)
    else:
        raise SystemExit("unknown site " + site)
    v.s.dump(out)
    print(json.dumps({"origin": v.s.origin, "busy": v.busy}))

run(sys.argv[1])
