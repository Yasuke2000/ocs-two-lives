"""Southern Royal Road tunnel (owner request 24/11/2026): the Tempest-Sarion road goes UNDER the ridge so the Tengu of
Khusha never see it; the old trail over the pass grows back to grass/stone.

Writes seg_*.json build programs (+ origins in plan.json) from hm_terrain.json / hm_world.json (fetch.py).
Line: the road's straight leg A (-790, 838) -> B (-1096, 1144), t = distance along it, d = signed offset across it.
"""
import json
import math
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = json.loads((HERE / "hm_terrain.json").read_text())
WD = json.loads((HERE / "hm_world.json").read_text())
X0, Z0 = T["from"]
W, L = T["size"]
S2 = math.sqrt(2)
AX, AZ = -790, 838
LT = 306 * S2
TN, TS = 46.0, 400.0          # portals: tunnel proper between them, open approach cuts outside
HALF_IN, HALF_WALL = 2.5, 3.9  # interior half width; lining up to 3.9 so the diagonal voxel wall has no corner gaps
ROAD = {"minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:gravel", "minecraft:cobblestone_slab",
        "minecraft:cobblestone", "minecraft:andesite_slab", "minecraft:andesite"}
rng = random.Random(2026)


def col(x, z, hm=T):
    i = (z - Z0) * W + (x - X0)
    return hm["heights"][i], hm["palette"][hm["blocks"][i]]


def td(x, z):
    return (-(x - AX) + (z - AZ)) / S2, ((x - AX) + (z - AZ)) / S2


def floor_top(t):
    """y of the floor block and whether a bottom slab sits on it (one half step at mid tunnel)."""
    e = 72 + max(0.0, min(1.0, t / LT))
    return int(e), (e - int(e)) >= 0.5


def path_block():
    r = rng.random()
    return "minecraft:dirt_path" if r < 0.75 else "minecraft:coarse_dirt" if r < 0.95 else "minecraft:gravel"


def lining():
    r = rng.random()
    return "minecraft:stone_bricks" if r < 0.72 else "minecraft:mossy_stone_bricks" if r < 0.9 else "minecraft:cracked_stone_bricks"


def natural(t):
    """The ground the old trail cut through: most common non-road top block 5-8 blocks off the line."""
    c = Counter()
    for d in (-8, -7, -6, -5, 5, 6, 7, 8):
        x, z = round(AX - t / S2 + d / S2), round(AZ + t / S2 + d / S2)
        if X0 <= x < X0 + W and Z0 <= z < Z0 + L:
            b = col(x, z)[1]
            if b not in ROAD and "log" not in b and "slab" not in b:
                c[b] += 1
    return c.most_common(1)[0][0] if c else "minecraft:grass_block"


def segment_cells(t0, t1):
    """{(x, y, z): block or None(air)} for the stretch t0 <= t < t1."""
    cells = {}
    xs = [AX - t / S2 + d / S2 for t in (t0, t1) for d in (-6, 6)]
    zs = [AZ + t / S2 + d / S2 for t in (t0, t1) for d in (-6, 6)]
    for x in range(math.floor(min(xs)), math.ceil(max(xs)) + 1):
        for z in range(math.floor(min(zs)), math.ceil(max(zs)) + 1):
            t, d = td(x, z)
            if not (t0 <= t < t1) or t < 0 or t > LT:
                continue
            ad = abs(d)
            y0, slab = floor_top(t)
            h, top = col(x, z)
            hw, _ = col(x, z, WD)
            tunnel = TN <= t <= TS
            if slab and not tunnel:  # outside the bore the half step becomes a full block, level with the road beyond
                y0, slab = y0 + 1, False
            # portal facade: a stone frame across the line just outside each portal
            facade = (TN - 1.6 <= t < TN) or (TS < t <= TS + 1.6)
            if ad <= HALF_WALL:
                cells[(x, y0 - 1, z)] = "minecraft:cobblestone"
            if facade and ad <= 5.2:
                for y in range(y0, y0 + 10):
                    inside = ad <= HALF_IN and y0 + 1 <= y <= y0 + 5 and not (y == y0 + 5 and ad > 1.5)
                    if y == y0 and ad <= HALF_IN:
                        cells[(x, y, z)] = path_block() if ad <= 1.5 else "minecraft:cobblestone"
                    elif inside:
                        cells[(x, y, z)] = None
                    elif y == y0 + 6 and ad <= 0.8:
                        cells[(x, y, z)] = "minecraft:chiseled_stone_bricks"
                    elif y == y0 + 9:
                        cells[(x, y, z)] = "minecraft:stone_brick_slab[type=bottom]"
                    else:
                        cells[(x, y, z)] = "minecraft:stone_bricks"
                continue
            if tunnel:
                if ad <= HALF_IN:
                    cells[(x, y0, z)] = path_block() if ad <= 1.5 else "minecraft:cobblestone"
                    for y in range(y0 + 1, y0 + 6):
                        cells[(x, y, z)] = None
                    if slab:
                        cells[(x, y0 + 1, z)] = "minecraft:cobblestone_slab[type=bottom]"
                    if ad > 1.5:  # arch shoulders
                        cells[(x, y0 + 5, z)] = lining()
                    cells[(x, y0 + 6, z)] = lining()
                elif ad <= HALF_WALL:
                    for y in range(y0, y0 + 7):
                        cells[(x, y, z)] = lining()
            else:  # open approach cut: walls hold the ground back, the floor meets the existing road
                if ad <= HALF_IN:
                    cells[(x, y0, z)] = path_block() if ad <= 1.5 else "minecraft:cobblestone"
                    for y in range(y0 + 1, max(h, hw) + 1):
                        cells[(x, y, z)] = None
                elif ad <= HALF_WALL and h > y0:
                    for y in range(y0, h + 1):
                        cells[(x, y, z)] = lining()
                    cells[(x, h + 1, z)] = "minecraft:stone_brick_wall"
            # the old trail over the ridge: back to the ground around it
            if TN + 2 < t < TS - 2 and ad <= 4.5 and top in ROAD:
                nat = natural(t)
                cells[(x, h, z)] = nat
                if nat == "minecraft:grass_block" and hw == h and rng.random() < 0.35:
                    cells[(x, h + 1, z)] = "minecraft:short_grass"
    # hanging lanterns every 12 blocks along the tunnel, on the centre line
    for k in range(int(TN) + 6, int(TS), 12):
        if t0 <= k < t1:
            x, z = round(AX - k / S2), round(AZ + k / S2)
            y0, _ = floor_top(k)
            cells[(x, y0 + 5, z)] = "minecraft:lantern[hanging=true]"
    return cells


def program(name, cells):
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    zs = [c[2] for c in cells]
    ox, oy, oz = min(xs), min(ys), min(zs)
    ops = []
    for (x, y, z), b in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2])):
        at = [x - ox, y - oy, z - oz]
        ops.append({"op": "clear", "from": at, "to": at} if b is None else {"op": "set", "at": at, "block": b})
    size = [max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1]
    return {"name": name, "size": size, "ops": ops}, [ox, oy, oz]


def main():
    plan = []
    bounds = [0, 12, 24, 36, 46] + list(range(70, 400, 30)) + [400, 412, 424, LT + 0.01]
    bounds = sorted(set(bounds))
    for i, (t0, t1) in enumerate(zip(bounds, bounds[1:])):
        cells = segment_cells(t0, t1)
        if not cells:
            continue
        prog, origin = program(f"southern_tunnel_{i:02d}", cells)
        path = HERE / f"seg_{i:02d}.json"
        path.write_text(json.dumps(prog))
        plan.append({"file": path.name, "origin": origin, "size": prog["size"], "t": [round(t0, 1), round(t1, 1)],
                     "ops": len(prog["ops"]), "cells": prog["size"][0] * prog["size"][1] * prog["size"][2]})
    (HERE / "plan.json").write_text(json.dumps(plan, indent=1))
    for p in plan:
        print(p)


if __name__ == "__main__":
    main()
