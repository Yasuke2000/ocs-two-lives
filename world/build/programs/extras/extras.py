"""EXTRA builds (owner request 24/11: sparse, grounded, Tensura-flavoured fill; all our interpretation).
Usage: extras.py <name> [...]"""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
sys.path.insert(0, "C:/ttl/r2-src/world/build/programs/small_sites")
from sitekit import Site, nm, AIR
from small_sites import tent, fire_ring, log_bench, sign, stone_lantern

ROOT = "C:/ttl/r2-src/world/build/programs/extras/"
GV = "C:/ttl/tensura-structures/data/tensura/structure/goblin_village/oak/"
LERF = "C:/ttl/buildgen-free/Build Gen Free Version/generated/minecraft/structures/medieval_default%d.nbt"
ROADB = ("dirt_path", "cobblestone", "gravel", "cobblestone_slab", "andesite_slab", "stone_bricks", "polished_andesite")
RESULTS = {}


def spot(s, w, l, near, rmin=6, rmax=16, maxslope=1):
    road = {p for p in s.ground if nm(s.get(p[0], s.g(*p), p[1])) in ROADB}
    for r in range(rmin, rmax):
        for a in range(0, 360, 15):
            x = round(near[0] + r * math.cos(math.radians(a))); z = round(near[1] + r * math.sin(math.radians(a)))
            fp = [(x + i, z + j) for i in range(w) for j in range(l)]
            if any(p not in s.ground or p in road for p in fp):
                continue
            if any(min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in road) < 3 for p in fp[::5]) if road else False:
                continue
            gs = [s.g(*p) for p in fp]
            if max(gs) - min(gs) > maxslope:
                continue
            if any(nm(s.B.get((p[0], s.g(*p), p[1]), "")) in ("water", "lava") for p in fp):
                continue
            return (x, z)
    return None


def finish(s, name, kind):
    plan = s.write(ROOT + name)
    jobs = s.apply(ROOT + name, "extra_" + name)
    out = s.render(f"C:/ttl/r2-src/world/build/refs/extra_{name}_after_top.png", pad=4, scale=4)
    RESULTS[name] = {"kind": kind, "cells": sum(t["cells"] for t in plan), "jobs": [j["id"] for j in jobs], "render": out}
    print(name, json.dumps(RESULTS[name]))


def waystation(name, near, label):
    """Dwarven waystation: stone shelter with tile roof, trough, bench, lantern post and milestone."""
    s = Site(name, near[0], near[1], 22, up=14)
    p = spot(s, 9, 7, near)
    if not p:
        print(name, "no spot"); return
    x0, z0 = p
    s.clear_trees(8, stumps=0.2, cx=x0 + 4, cz=z0 + 3)
    g = max(s.g(x0 + i, z0 + j) for i in range(9) for j in range(7))
    for i in range(9):
        for j in range(7):
            x, z = x0 + i, z0 + j
            for y in range(s.g(x, z) - 1, g + 1):
                s.put(x, y, z, "minecraft:stone_bricks" if y == g else "minecraft:cobblestone")
            for y in range(g + 1, g + 7):
                s.put(x, y, z, AIR)
            if i in (0, 8) and j in (0, 6) or (i in (0, 8) and j == 3):
                for y in range(g + 1, g + 4):
                    s.put(x, y, z, "minecraft:polished_tuff")
            if j == 0 and 0 < i < 8:
                for y in range(g + 1, g + 3):
                    s.put(x, y, z, "minecraft:tuff_bricks")
    for i in range(-1, 10):
        for k, j in enumerate(range(-1, 4)):
            s.put(x0 + i, g + 4 + k, z0 + j, "minecraft:deepslate_tile_stairs[facing=south]")
            s.put(x0 + i, g + 4 + k, z0 + 6 - j, "minecraft:deepslate_tile_stairs[facing=north]")
        s.put(x0 + i, g + 8, z0 + 3, "minecraft:deepslate_tile_slab[type=bottom]")
    for i in range(2, 7):
        s.put(x0 + i, g + 1, z0 + 1, "minecraft:spruce_stairs[facing=south]")
    s.put(x0 + 4, g + 3, z0 + 3, "minecraft:lantern[hanging=true]") if False else s.put(x0 + 4, g + 3, z0 + 2, "minecraft:lantern")
    s.put(x0 + 4, g + 2, z0 + 2, "minecraft:polished_tuff")
    s.put(x0 + 4, g + 1, z0 + 2, "minecraft:polished_tuff")
    s.put(x0 + 7, g + 1, z0 + 5, "minecraft:cauldron")
    s.put(x0 + 1, g + 1, z0 + 5, "minecraft:barrel[facing=up]")
    s.put(x0 + 1, g + 1, z0 + 4, "minecraft:smithing_table")
    sign(s, x0 + 4, z0 + 7, ["Dwarven waystation", label, "", ""], gy=s.g(x0 + 4, z0 + 7))
    # short link to the road
    road = [q for q in s.ground if nm(s.get(q[0], s.g(*q), q[1])) in ROADB]
    if road:
        rq = min(road, key=lambda q: math.hypot(q[0] - (x0 + 4), q[1] - (z0 + 7)))
        s.path([(x0 + 4, z0 + 7), rq], width=2, block="minecraft:cobblestone", alt="minecraft:gravel", alt_p=0.4)
    finish(s, name, "dwarven waystation")


def goblin_hamlet():
    """Small goblin hamlet (other Jura goblin settlements exist in the anime; this one is ours): 3 mod tents,
    a campfire and a lookout, off the goblin-village trail."""
    near = (-331, -129)
    s = Site("goblin_hamlet", near[0], near[1] - 20, 26, up=14)
    p = spot(s, 16, 14, (near[0], near[1] - 18), 4, 22, 2)
    if not p:
        print("goblin_hamlet: no spot"); return
    x0, z0 = p
    s.clear_trees(10, stumps=0.3, cx=x0 + 8, cz=z0 + 7)
    for (dx, dz, rot) in ((0, 0, 0), (7, 1, 0), (1, 8, 2), (9, 9, 3)):
        s.place_on_ground(GV + "goblin_tent_oak.nbt", x0 + dx, z0 + dz, rot)
    s.place_on_ground(GV + "goblin_campfire_oak.nbt", x0 + 5, z0 + 5, 0)
    finish(s, "goblin_hamlet", "goblin hamlet")


def hunters_camp():
    near = (336, 152)              # ogre foothill trail mid
    s = Site("hunters_camp", near[0], near[1], 22, up=12)
    p = spot(s, 9, 8, near, 7, 20)
    if not p:
        print("hunters_camp: no spot"); return
    x0, z0 = p
    s.clear_trees(6, stumps=0.0, cx=x0 + 4, cz=z0 + 4)
    tent(s, x0 + 2, z0 + 1, 0, "minecraft:green_wool", 4)
    fire_ring(s, x0 + 6, z0 + 5, lit=True)
    for k in range(3):                         # hide-drying frame
        g = s.g(x0 + 6 + k, z0 + 1)
        s.put(x0 + 6 + k, g + 1, z0 + 1, "minecraft:spruce_fence")
        s.put(x0 + 6 + k, g + 2, z0 + 1, "minecraft:spruce_fence" if k != 1 else "minecraft:brown_carpet")
    log_bench(s, x0 + 4, z0 + 7, "x", 3)
    finish(s, "hunters_camp", "hunters' camp")


def forest_shrine():
    near = (540, 470)              # treyni marsh trail mid
    s = Site("forest_shrine", near[0], near[1], 18, up=12)
    p = spot(s, 5, 5, near, 5, 16)
    if not p:
        print("forest_shrine: no spot"); return
    x0, z0 = p
    s.clear_trees(4, stumps=0.0, cx=x0 + 2, cz=z0 + 2)
    g = s.g(x0 + 2, z0 + 2)
    for i in range(5):
        for j in range(5):
            gg = s.g(x0 + i, z0 + j)
            s.put(x0 + i, gg, z0 + j, "minecraft:moss_block" if (i + j) % 2 else "minecraft:mossy_cobblestone")
    s.put(x0 + 2, g + 1, z0 + 2, "minecraft:mossy_stone_bricks"); s.put(x0 + 2, g + 2, z0 + 2, "minecraft:chiseled_stone_bricks")
    s.put(x0 + 2, g + 3, z0 + 2, "minecraft:potted_azure_bluet") if False else s.put(x0 + 2, g + 3, z0 + 2, "minecraft:flower_pot")
    stone_lantern(s, x0, z0)
    for (i, j) in ((4, 0), (0, 4), (4, 4)):
        s.put(x0 + i, s.g(x0 + i, z0 + j) + 1, z0 + j, "minecraft:fern")
    finish(s, "forest_shrine", "forest shrine")


def blumund_border_post():
    near = (-1230, -489)
    s = Site("blumund_border_post", near[0], near[1], 20, up=14)
    p = spot(s, 6, 6, near, 4, 14)
    if not p:
        print("border post: no spot"); return
    x0, z0 = p
    s.clear_trees(5, stumps=0.0, cx=x0 + 3, cz=z0 + 3)
    g = max(s.g(x0 + i, z0 + j) for i in range(6) for j in range(6))
    for i in range(6):
        for j in range(6):
            x, z = x0 + i, z0 + j
            for y in range(s.g(x, z), g + 1):
                s.put(x, y, z, "minecraft:cobblestone")
            edge = i in (0, 5) or j in (0, 5)
            for y in range(g + 1, g + 5):
                s.put(x, y, z, ("minecraft:stripped_spruce_log" if i in (0, 5) and j in (0, 5) else
                                "minecraft:spruce_planks") if edge else AIR)
            s.put(x, g + 5, z, "minecraft:spruce_slab[type=bottom]")
    s.put(x0 + 2, g + 1, z0 + 5, "minecraft:spruce_door[facing=south,half=lower]")
    s.put(x0 + 2, g + 2, z0 + 5, "minecraft:spruce_door[facing=south,half=upper]")
    s.put(x0 + 3, g + 3, z0 + 5, "minecraft:glass_pane"); s.put(x0 + 5, g + 3, z0 + 2, "minecraft:glass_pane")
    s.put(x0 + 3, g + 1, z0 + 2, "minecraft:barrel[facing=up]")
    s.put(x0 + 3, g + 4, z0 + 3, "minecraft:lantern[hanging=true]")
    # flag pole (plain blue-white cloth: Blumund's colours are not documented in our sources)
    for y in range(g + 1, g + 9):
        s.put(x0 - 1, y, z0 + 5, "minecraft:spruce_fence")
    s.put(x0 - 1, g + 8, z0 + 6, "minecraft:blue_wall_banner[facing=south]") if False else s.put(x0 - 1, g + 8, z0 + 6, "minecraft:white_wall_banner[facing=south]")
    sign(s, x0 + 4, z0 + 7, ["Kingdom of", "Blumund", "border post", "(Jura to the east)"], gy=s.g(x0 + 4, z0 + 7))
    finish(s, "blumund_border_post", "Blumund border post")


def blumund_farmstead():
    near = (-1560, -700)          # south-west of town along the Falmuth road
    s = Site("blumund_farmstead", near[0], near[1], 26, up=26)
    p = spot(s, 25, 13, near, 4, 22, 1)
    if not p:
        print("farmstead: no spot"); return
    x0, z0 = p
    s.root_floating_trees()
    s.place_on_ground(LERF % 2, x0, z0, 0, base_layer=-1, clear_above=14)
    gy = max(set(s.g(x0 + 12 + i, z0 + j) for i in range(13) for j in range(9)), key=lambda v: v)
    for i in range(13):
        for j in range(9):
            x, z = x0 + 12 + i, z0 + j
            for y in range(s.g(x, z) + 1, gy + 1):
                s.put(x, y, z, "minecraft:dirt")
            for y in range(gy + 1, gy + 3):
                s.put(x, y, z, AIR)
            if i in (0, 12) or j in (0, 8):
                s.put(x, gy + 1, z, "minecraft:oak_fence")
            elif j == 4:
                s.put(x, gy, z, "minecraft:water")
            else:
                s.put(x, gy, z, "minecraft:farmland[moisture=7]")
                s.put(x, gy + 1, z, s.rng.choice(["minecraft:wheat[age=7]", "minecraft:carrots[age=7]", "minecraft:wheat[age=5]"]))
    s.put(x0 + 18, gy + 1, z0, "minecraft:oak_fence_gate[facing=north]")
    finish(s, "blumund_farmstead", "Blumund farmstead")


if __name__ == "__main__":
    import json as _j
    for n in sys.argv[1:]:
        if n.startswith("waystation"):
            k = n.split(":")
            waystation(k[1], (int(k[2]), int(k[3])), k[4].replace("_", " "))
        else:
            globals()[n]()
    try:
        old = _j.load(open(ROOT + "results.json"))
    except Exception:
        old = {}
    old.update(RESULTS)
    _j.dump(old, open(ROOT + "results.json", "w"), indent=1)
