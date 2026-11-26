"""Small Jura-region sites (project originals / our interpretation). One Site per anchor, each written to
programs/<id>/ and applied. Usage: small_sites.py <id> [<id> ...]"""
import sys, json, math
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR

ROOT = "C:/ttl/r2-src/world/build/programs/"


def stone_lantern(s, x, z, gy=None):
    g = s.g(x, z) if gy is None else gy
    s.put(x, g + 1, z, "minecraft:stone_brick_wall"); s.put(x, g + 2, z, "minecraft:chiseled_stone_bricks")
    s.put(x, g + 3, z, "minecraft:lantern"); s.put(x, g + 4, z, "minecraft:stone_brick_slab[type=bottom]")


def tent(s, x, z, rot=0, wool="minecraft:brown_wool", l=5):
    """A-frame canvas tent 5 wide x l long on the ground (ridge along z unless rot=1)."""
    g = s.g(x, z)
    for i in range(l):
        for w in range(-2, 3):
            px, pz = (x + w, z + i) if rot == 0 else (x + i, z + w)
            gg = s.g(px, pz)
            for y in range(gg + 1, g + 5):
                s.put(px, y, pz, AIR)
            if gg < g:
                for y in range(gg + 1, g + 1):
                    s.put(px, y, pz, "minecraft:dirt")
            h = 3 - abs(w)
            if abs(w) == 2:
                s.put(px, g + 1, pz, wool.replace("_wool", "_carpet") if False else "minecraft:spruce_slab[type=bottom]")
            else:
                ax = "east" if (w < 0) == (rot == 0) else "west"
                if rot == 1:
                    ax = "south" if w < 0 else "north"
                s.put(px, g + 1 + h, pz, wool if w == 0 else f"minecraft:spruce_stairs[facing={ax}]")
            if w == 0 and i in (0, l - 1):
                s.put(px, g + 1, pz, "minecraft:spruce_fence"); s.put(px, g + 2, pz, "minecraft:spruce_fence")
    # front stays open (i=0 has only the pole)


def fire_ring(s, x, z, lit=False):
    g = s.g(x, z)
    s.put(x, g + 1, z, f"minecraft:campfire[lit={'true' if lit else 'false'}]")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        s.put(x + dx, s.g(x + dx, z + dz) + 1, z + dz, "minecraft:cobblestone_slab[type=bottom]")


def log_bench(s, x, z, axis="x", n=3):
    for i in range(n):
        px, pz = (x + i, z) if axis == "x" else (x, z + i)
        s.put(px, s.g(px, pz) + 1, pz, f"minecraft:stripped_spruce_log[axis={axis}]")


def sign(s, x, z, lines, rot=0, gy=None):
    g = s.g(x, z) if gy is None else gy
    msg = ",".join("'\"%s\"'" % t.replace("'", "") for t in (lines + ["", "", "", ""])[:4])
    s.put(x, g + 1, z, "minecraft:oak_sign[rotation=%d]{front_text:{messages:[%s]}}" % (rot, msg))


def finish(s, site_id):
    plan = s.write(ROOT + site_id)
    jobs = s.apply(ROOT + site_id, site_id)
    out = s.render(f"C:/ttl/r2-src/world/build/refs/{site_id}_after_top.png", pad=6, scale=4)
    print(site_id, json.dumps({"cells": sum(t["cells"] for t in plan), "jobs": [j["id"] for j in jobs],
                               "phases": [j["phase"] for j in jobs], "render": out}))


# ---------------------------------------------------------------------------------------------------------------
def treyni_shrine():
    """Optional original woodland marker (E12 confirms Treyni as forest caretaker, not a shrine): a moss-grown
    standing-stone ring around a young oak, flower bed, a stone lantern; inert."""
    s = Site("treyni_shrine", 500, 600, 22, up=25)
    CX, CZ = 500, 600
    s.clear_trees(7, stumps=0.0)
    g0 = s.g(CX, CZ)
    for a in range(0, 360, 45):
        x = round(CX + 6 * math.cos(math.radians(a))); z = round(CZ + 6 * math.sin(math.radians(a)))
        g = s.g(x, z)
        h = 3 if a % 90 == 0 else 2
        for y in range(g + 1, g + 1 + h):
            s.put(x, y, z, "minecraft:mossy_stone_bricks" if y < g + h else "minecraft:mossy_cobblestone_wall")
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            d = math.hypot(dx, dz)
            x, z = CX + dx, CZ + dz
            g = s.g(x, z)
            if d <= 4.5 and nm(s.get(x, g, z)) == "grass_block":
                s.put(x, g, z, "minecraft:moss_block" if d > 1.5 else "minecraft:rooted_dirt")
                if 1.5 < d <= 4.5:
                    s.put(x, g + 1, z, s.rng.choice(["minecraft:lily_of_the_valley", "minecraft:azure_bluet",
                                                      "minecraft:moss_carpet", "minecraft:fern",
                                                      "minecraft:pink_petals[facing=north,flower_amount=3]"]))
    # young sacred oak in the middle (rooted)
    for y in range(g0 + 1, g0 + 6):
        s.put(CX, y, CZ, "minecraft:oak_log")
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in range(4, 8):
                if abs(dx) + abs(dz) + abs(dy - 6) <= 3 and not (dx == 0 and dz == 0 and dy < 6):
                    s.put(CX + dx, g0 + dy, CZ + dz, "minecraft:flowering_azalea_leaves[persistent=true]")
    stone_lantern(s, CX + 3, CZ + 8)
    sign(s, CX - 3, CZ + 8, ["Woodland marker", "Jura forest", "(leave offerings,", "take nothing)"])
    s.path([(CX, CZ + 7), (CX, CZ + 20)], width=1, alt="minecraft:coarse_dirt")
    finish(s, "treyni_shrine")


def wayfarers_camp():
    s = Site("wayfarers_camp", 15, -985, 14, up=12)
    s.clear_trees(6, stumps=0.0)
    tent(s, 18, -990, 0, "minecraft:white_wool")
    tent(s, 10, -991, 0, "minecraft:brown_wool", 4)
    fire_ring(s, 15, -982, lit=True)
    log_bench(s, 12, -979, "x"); log_bench(s, 18, -983, "z", 2)
    g = s.g(21, -981)
    s.put(21, g + 1, -981, "minecraft:barrel[facing=up]"); s.put(22, g + 1, -981, "minecraft:spruce_slab[type=bottom]")
    sign(s, 12, -983, ["Wayfarers' camp", "water: stream", "be kind to", "the goblins"], rot=8)
    s.path([(15, -982), (6, -984), (2, -984)], width=1, alt="minecraft:coarse_dirt")
    finish(s, "wayfarers_camp")


def rookie_camp():
    """Abandoned beginners' camp (project original): collapsed tent, scattered gear, cold fire. No bodies."""
    s = Site("rookie_camp", -120, -560, 16, up=14)
    s.clear_trees(7, stumps=0.3)
    tent(s, -123, -565, 0, "minecraft:light_gray_wool", 4)
    # collapsed tent: canvas on the ground
    for x in range(-116, -112):
        for z in range(-562, -558):
            g = s.g(x, z)
            s.put(x, g + 1, z, "minecraft:light_gray_carpet" if (x + z) % 3 else "minecraft:spruce_fence")
    fire_ring(s, -119, -556, lit=False)
    g = s.g(-124, -555)
    s.put(-124, g + 1, -555, "minecraft:chest[facing=east]{Items:[{Slot:0b,id:\"minecraft:bread\",count:2},{Slot:3b,id:\"minecraft:torch\",count:6},{Slot:5b,id:\"minecraft:paper\",count:1}]}")
    s.put(-123, s.g(-123, -553) + 1, -553, "minecraft:cobweb")
    sign(s, -121, -552, ["Rookie camp", "left in a hurry", "(no one here)", ""], rot=8)
    finish(s, "rookie_camp")


def old_well():
    """Waystop with a covered stone well, trough and bench (inert)."""
    s = Site("old_well", -1000, -340, 12, up=12)
    s.clear_trees(5, stumps=0.0)
    CX, CZ = -1000, -340
    g = s.g(CX, CZ)
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            x, z = CX + dx, CZ + dz
            for y in range(s.g(x, z) + 1, g + 1):
                s.put(x, y, z, "minecraft:cobblestone")
            ring = max(abs(dx), abs(dz)) == 2
            if ring:
                s.put(x, g + 1, z, "minecraft:mossy_cobblestone" if (dx + dz) % 2 else "minecraft:cobblestone")
            elif max(abs(dx), abs(dz)) <= 1:
                s.put(x, g + 1, z, AIR)
                for y in range(g - 4, g + 1):
                    s.put(x, y, z, "minecraft:water" if y < g else "minecraft:water")
    for (dx, dz) in ((-2, 0), (2, 0)):
        for y in range(g + 2, g + 5):
            s.put(CX + dx, y, CZ + dz, "minecraft:spruce_fence")
    for dx in range(-3, 4):
        s.put(CX + dx, g + 5, CZ - 1, "minecraft:spruce_stairs[facing=south]")
        s.put(CX + dx, g + 5, CZ + 1, "minecraft:spruce_stairs[facing=north]")
        s.put(CX + dx, g + 5, CZ, "minecraft:spruce_slab[type=top]")
    s.put(CX, g + 4, CZ, "minecraft:chain"); s.put(CX, g + 3, CZ, "minecraft:chain")
    s.put(CX + 4, s.g(CX + 4, CZ + 3) + 1, CZ + 3, "minecraft:cauldron")
    log_bench(s, CX - 4, CZ + 4, "x", 3)
    sign(s, CX + 3, CZ - 4, ["Old well", "drink, rest,", "move on", ""])
    finish(s, "old_well")


def ameld_source():
    """Spring/source marker of the Ameld river (our interpretation): a rock-fringed spring pool with a cairn."""
    s = Site("ameld_source", 200, -1240, 12, up=12)
    s.clear_trees(4, stumps=0.0)
    CX, CZ = 200, -1240
    g = s.g(CX, CZ)
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            d = math.hypot(dx, dz)
            x, z = CX + dx, CZ + dz
            if d <= 2.2:
                for y in range(g - 1, g + 1):
                    s.put(x, y, z, "minecraft:water")
                s.put(x, g - 2, z, "minecraft:gravel")
                for y in range(g + 1, g + 4):
                    s.put(x, y, z, AIR)
            elif d <= 3.5:
                gg = s.g(x, z)
                for y in range(gg + 1, g + 1):
                    s.put(x, y, z, "minecraft:mossy_cobblestone")
                s.put(x, g, z, s.rng.choice(["minecraft:mossy_cobblestone", "minecraft:stone", "minecraft:moss_block"]))
    for y in range(g + 1, g + 4):
        s.put(CX + 4, y, CZ, "minecraft:cobblestone" if y < g + 3 else "minecraft:mossy_cobblestone_wall")
    s.put(CX - 1, g + 0, CZ, "minecraft:water")
    for (x, z) in ((CX - 3, CZ - 2), (CX + 2, CZ + 3)):
        s.put(x, s.g(x, z) + 1, z, "minecraft:fern")
    sign(s, CX + 4, CZ + 2, ["Ameld spring", "source of the", "river", ""])
    finish(s, "ameld_source")


def ameld_mouth():
    """Riverside feature at the Ameld mouth (our interpretation): a small fishing jetty, reeds and a cairn."""
    s = Site("ameld_mouth", 2161, 1205, 16, up=10)
    CX, CZ = 2161, 1205
    water = {(x, z) for (x, z) in s.ground if nm(s.B.get((x, 62, z), "")) == "water" or nm(s.B.get((x, 61, z), "")) == "water"}
    land = [(x, z) for (x, z) in s.ground if (x, z) not in water and s.g(x, z) is not None and s.g(x, z) >= 62]
    if not land:
        print("ameld_mouth: no dry land in box"); return
    # land cell closest to centre with water next to it
    shore = sorted([p for p in land if any((p[0] + dx, p[1] + dz) in water for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))],
                   key=lambda p: math.hypot(p[0] - CX, p[1] - CZ))
    if not shore:
        print("ameld_mouth: no shore"); return
    sx, sz = shore[0]
    # jetty direction = toward water
    dx, dz = next((d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (sx + d[0], sz + d[1]) in water))
    gy = s.g(sx, sz)
    deck = gy + 1 if gy >= 62 else 63
    for i in range(1, 9):
        for w in (-1, 0, 1):
            x = sx + dx * i + (w if dz else 0)
            z = sz + dz * i + (w if dx else 0)
            s.put(x, deck, z, "minecraft:spruce_slab[type=bottom]")
            if i % 3 == 0 and w != 0:
                b = deck - 1
                while b > s.ylo and nm(s.B.get((x, b, z), "water")) in ("water", "seagrass", "tall_seagrass", "air"):
                    s.put(x, b, z, "minecraft:spruce_log"); b -= 1
    ex, ez = sx + dx * 8, sz + dz * 8
    s.put(ex, deck + 1, ez, "minecraft:spruce_fence"); s.put(ex, deck + 2, ez, "minecraft:lantern")
    s.put(sx - dz * 3, s.g(sx - dz * 3, sz - dx * 3) + 1, sz - dx * 3, "minecraft:barrel[facing=up]")
    for i in range(3):
        cx, cz = sx - dx * 3 + dz * 2, sz - dz * 3 + dx * 2
    g = s.g(sx - dx * 2, sz - dz * 2)
    for y in range(g + 1, g + 3):
        s.put(sx - dx * 2, y, sz - dz * 2, "minecraft:cobblestone")
    s.put(sx - dx * 2, g + 3, sz - dz * 2, "minecraft:cobblestone_wall")
    for (x, z) in list(water)[:0]:
        pass
    for k, (x, z) in enumerate(sorted(water, key=lambda p: math.hypot(p[0] - sx, p[1] - sz))[:60]):
        if k % 3 == 0 and nm(s.B.get((x, 63, z), "")) == "air" and nm(s.B.get((x, 62, z), "")) == "water":
            if nm(s.B.get((x, 61, z), "")) not in ("water",):
                s.put(x, 63, z, "minecraft:sugar_cane") if False else None
    sign(s, sx - dx * 3 + dz * 1, sz - dz * 3 + dx * 1, ["Ameld mouth", "fishers' jetty", "", ""])
    finish(s, "ameld_mouth")


def lake_siss_shore():
    """Siss shore details near the anchor: a reed-fringed landing with a lookout post of the (independent)
    lizardmen, a dugout canoe rack and fish-drying frames. Our interpretation."""
    s = Site("lake_siss", 1105, -222, 24, up=20)       # anchor (1100,-100) is open water; nearest shore is north
    CX, CZ = 1105, -228
    water = {(x, z) for (x, z) in s.ground if any(nm(s.B.get((x, y, z), "")) == "water" for y in range(60, 68))}
    land = [p for p in s.ground if p not in water]
    shore = sorted([p for p in land if any((p[0] + a, p[1] + b) in water for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))],
                   key=lambda p: math.hypot(p[0] - CX, p[1] - CZ))
    if not shore:
        print("lake_siss: no shore found"); return
    sx, sz = shore[0]
    dx, dz = next((d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (sx + d[0], sz + d[1]) in water))
    wl = max(y for y in range(55, 70) if nm(s.B.get((sx + dx, y, sz + dz), "")) == "water")
    deck = wl + 1
    for i in range(0, 10):
        for w in (-1, 0, 1):
            x = sx + dx * i + (w if dz else 0); z = sz + dz * i + (w if dx else 0)
            s.put(x, deck, z, "minecraft:oak_slab[type=bottom]")
            if i % 3 == 0 and w != 0:
                b = deck - 1
                while b > s.ylo and nm(s.B.get((x, b, z), "air")) in ("water", "seagrass", "tall_seagrass", "air"):
                    s.put(x, b, z, "minecraft:stripped_oak_log"); b -= 1
    # lookout post at the jetty head
    hx, hz = sx + dx * 9, sz + dz * 9
    for y in range(deck + 1, deck + 6):
        for (a, b) in ((0, 0),):
            s.put(hx, y, hz, "minecraft:stripped_oak_log")
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            s.put(hx + a, deck + 6, hz + b, "minecraft:oak_slab[type=bottom]")
    s.put(hx, deck + 7, hz, "minecraft:lantern")
    # drying frames + canoe rack on the shore
    for k in range(3):
        x, z = sx - dx * 3 + (k * 2 if dz else 0) - dz * 2, sz - dz * 3 + (k * 2 if dx else 0) - dx * 2
        g = s.g(x, z)
        if g is None:
            continue
        s.put(x, g + 1, z, "minecraft:oak_fence"); s.put(x, g + 2, z, "minecraft:oak_trapdoor[facing=north,half=top]")
    sign(s, sx - dx * 2, sz - dz * 2, ["Lake Siss", "lizardmen", "landing", ""])
    finish(s, "lake_siss")


def blumund_road():
    """Original roadside merchant halt on the Tempest-Blumund road (canvas lean-to + cart), off the road edge."""
    s = Site("blumund_road", -1340, -520, 16, up=12)
    s.clear_trees(7, stumps=0.0)
    road = {(x, z) for (x, z) in s.ground if nm(s.get(x, s.g(x, z), z)) in ("dirt_path", "cobblestone", "gravel")}
    # pick a free spot 5-8 blocks off the road centre
    spot = None
    for r in range(5, 10):
        for a in range(0, 360, 20):
            x = round(-1340 + r * math.cos(math.radians(a))); z = round(-520 + r * math.sin(math.radians(a)))
            if all((x + i, z + j) not in road and s.g(x + i, z + j) is not None for i in range(-3, 4) for j in range(-1, 6)):
                gs = [s.g(x + i, z + j) for i in range(-3, 4) for j in range(-1, 6)]
                if max(gs) - min(gs) <= 1:
                    spot = (x, z); break
        if spot:
            break
    if not spot:
        print("blumund_road: no spot"); return
    x, z = spot
    tent(s, x, z, 0, "minecraft:red_wool", 4)
    g = s.g(x + 4, z + 1)
    for (a, b, blk) in ((4, 0, "minecraft:spruce_trapdoor[facing=north,half=top]"), (4, 1, "minecraft:barrel[facing=up]"),
                        (4, 2, "minecraft:spruce_trapdoor[facing=north,half=top]"), (5, 1, "minecraft:hay_block")):
        s.put(x + a, s.g(x + a, z + b) + 1, z + b, blk)
    fire_ring(s, x - 4, z + 2, lit=True)
    sign(s, x + 2, z - 2, ["Merchant halt", "Blumund road", "", ""], rot=8)
    finish(s, "blumund_road")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        globals()[name]()
