"""High roost (qualify_roost_no_spawn): an empty dragon roost on the peak plate - branch-and-bone nest bowl,
scorched rock, crags that break the flat plate, no dragon, no spawner. Our interpretation."""
import sys, json, math, random
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from sitekit import Site, nm, AIR
s = Site("dragons_nest", 596, -1908, 48, up=24, down=4)
CX, CZ = 596, -1908
rng = s.rng
road = {p for p in s.ground if nm(s.get(p[0], s.g(*p), p[1])) in ("dirt_path", "gravel")}
ROCK = ["minecraft:stone", "minecraft:andesite", "minecraft:tuff", "minecraft:cobblestone", "minecraft:stone",
        "minecraft:diorite"]
# crags: irregular rock blobs, never on or next to the trail, away from the nest bowl
for _ in range(26):
    a = rng.uniform(0, 6.28); r = rng.uniform(16, 44)
    x, z = round(CX + r * math.cos(a)), round(CZ + r * math.sin(a))
    rad = rng.uniform(2.0, 4.5); h = rng.randint(3, 12)
    if any(math.hypot(px - x, pz - z) < rad + 3 for (px, pz) in road):
        continue
    for dx in range(-5, 6):
        for dz in range(-5, 6):
            d = math.hypot(dx, dz)
            if d > rad or s.g(x + dx, z + dz) is None:
                continue
            g = s.g(x + dx, z + dz)
            top = g + int(h * (1 - d / rad) ** 0.7 + rng.random())
            for y in range(g + 1, top + 1):
                s.put(x + dx, y, z + dz, rng.choice(ROCK))
            if top > g and rng.random() < 0.2:
                s.put(x + dx, top + 1, z + dz, "minecraft:snow[layers=2]")
# nest bowl: raised rim of rock + branch mat, bones, scorch
G = s.g(CX, CZ)
for dx in range(-11, 12):
    for dz in range(-11, 12):
        d = math.hypot(dx, dz); x, z = CX + dx, CZ + dz
        if d <= 11:
            if 8.5 <= d <= 11:
                hh = 1 + (2 if rng.random() < 0.5 else 1)
                for y in range(G + 1, G + 1 + hh):
                    s.put(x, y, z, rng.choice(["minecraft:stripped_spruce_log[axis=x]", "minecraft:stripped_spruce_log[axis=z]",
                                               "minecraft:spruce_log[axis=x]", "minecraft:cobblestone", "minecraft:mossy_cobblestone"]))
            elif d < 8.5:
                s.put(x, G, z, rng.choice(["minecraft:coarse_dirt", "minecraft:blackstone", "minecraft:gravel",
                                           "minecraft:basalt", "minecraft:coarse_dirt"]))
                r = rng.random()
                if r < 0.18:
                    s.put(x, G + 1, z, rng.choice(["minecraft:dead_bush", "minecraft:stripped_spruce_log[axis=x]",
                                                   "minecraft:spruce_trapdoor[half=bottom]"]))
# rim gap toward the trail (walk in/out)
tx, tz = min(road, key=lambda p: math.hypot(p[0] - CX, p[1] - CZ)) if road else (CX, CZ + 20)
ang = math.atan2(tz - CZ, tx - CX)
for r in range(7, 13):
    for w in (-1, 0, 1):
        x = round(CX + r * math.cos(ang) - w * math.sin(ang)); z = round(CZ + r * math.sin(ang) + w * math.cos(ang))
        for y in range(G + 1, G + 4):
            s.put(x, y, z, AIR)
# old bones (a long-dead beast's ribs) and shed scales (as dark prismarine?) -> keep plain: bone blocks
for i in range(5):
    x = CX - 4 + i * 2
    for y in range(G + 1, G + 4 - abs(i - 2)):
        s.put(x, y, CZ + 3, "minecraft:bone_block")
    s.put(x, G + 4 - abs(i - 2), CZ + 2, "minecraft:bone_block[axis=z]")
s.put(CX + 3, G + 1, CZ - 3, "minecraft:bone_block[axis=x]"); s.put(CX + 4, G + 1, CZ - 3, "minecraft:bone_block[axis=x]")
plan = s.write(".")
print(json.dumps({"tiles": len(plan), "cells": sum(t["cells"] for t in plan), "trail_point": [tx, tz]}))

# --- pass 2: rim gap + path toward the canaat_high_pass trail end (south-west)
s2 = Site("dragons_nest_gap", 596, -1890, 30, up=10, down=2)
ang = math.atan2(-1872 - CZ, 588 - CX)
for r in range(7, 13):
    for w in (-1, 0, 1):
        x = round(CX + r * math.cos(ang) - w * math.sin(ang)); z = round(CZ + r * math.sin(ang) + w * math.cos(ang))
        for y in range(G + 1, G + 4):
            s2.put(x, y, z, AIR)
s2.path([(round(CX + 9 * math.cos(ang)), round(CZ + 9 * math.sin(ang))), (588, -1872), (585, -1866)], width=2,
        block="minecraft:coarse_dirt", alt="minecraft:gravel", alt_p=0.4)
s2.write("gap")
print(s2.apply("gap", "dragons_nest_gap"))
