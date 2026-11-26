"""Forest ring around Rimuru Village (Tempest clearing in the Great Forest of Jura).

Reads terrain/world heightmaps (pickle from jura_tools), places varied tree templates on real ground,
keeps roads, water, lava, the protected village box and existing trees clear, and writes tiled build programs.
Run: python -I forest_gen.py  (writes tile_*.json + plan.json next to this file)
"""
import json, math, pickle, random, sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
HM = Path("C:/ttl/r2-src/world/build/jura_tools/village_hm.pkl")
ROADS = Path("C:/ttl/r2-handover/02-kaart-en-terrein/terrain/roads.json")
SEED = 2611
BOX = (-45, -57, 45, 33)          # village box (rimuru_r2_settlement core)
PROT = (-50, -62, 50, 38)         # protected box + margin: nothing placed here
EXT = (-236, -246, 236, 226)      # work area

(T, W) = pickle.load(open(HM, "rb"))
TH, TB, BI = T
WH, WB, _ = W

GROUND_OK = {"minecraft:grass_block", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:podzol",
             "minecraft:rooted_dirt", "minecraft:moss_block"}
ROADISH = {"minecraft:dirt_path", "minecraft:cobblestone", "minecraft:cobblestone_slab", "minecraft:lantern",
           "minecraft:gravel"}
PLANTS1 = {"minecraft:short_grass", "minecraft:fern", "minecraft:dandelion", "minecraft:poppy",
           "minecraft:red_mushroom", "minecraft:brown_mushroom", "tensura:hipokute_grass", "tensura:baffledil",
           "minecraft:azure_bluet", "minecraft:oxeye_daisy", "minecraft:cornflower"}
PLANTS2 = {"minecraft:tall_grass", "minecraft:large_fern", "minecraft:lilac", "minecraft:rose_bush",
           "minecraft:peony", "minecraft:sunflower"}


def box_dist(x, z, b=BOX):
    dx = max(b[0] - x, 0, x - b[2])
    dz = max(b[1] - z, 0, z - b[3])
    return math.hypot(dx, dz)


def in_box(x, z, b):
    return b[0] <= x <= b[2] and b[1] <= z <= b[3]


# --- distance fields: roads, hazards, existing trees/structures -------------------------------------------------
def bfs(seeds, maxd):
    dist = {}
    q = deque()
    for s in seeds:
        dist[s] = 0
        q.append(s)
    while q:
        x, z = q.popleft()
        d = dist[(x, z)]
        if d >= maxd:
            continue
        for nx, nz in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if (nx, nz) in TH and (nx, nz) not in dist:
                dist[(nx, nz)] = d + 1
                q.append((nx, nz))
    return dist


road = [p for p, b in TB.items() if b in ROADISH]
for r in json.loads(ROADS.read_text())["roads"]:
    pts = r["points"]
    for a, b in zip(pts, pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for i in range(n + 1):
            x = round(a[0] + (b[0] - a[0]) * i / n)
            z = round(a[1] + (b[1] - a[1]) * i / n)
            for ox in range(-r["half"], r["half"] + 1):
                for oz in range(-r["half"], r["half"] + 1):
                    if (x + ox, z + oz) in TH:
                        road.append((x + ox, z + oz))
ROAD = bfs(set(road), 24)
WATER = bfs({p for p, b in TB.items() if b == "minecraft:water"}, 4)
LAVA = bfs({p for p, b in TB.items() if b == "minecraft:lava"}, 12)
# existing trees / mushrooms / anything standing > 2 above the terrain (leaves, logs, built stuff)
tall = {p for p in TH if WH.get(p) is not None and TH[p] is not None and WH[p] > TH[p] + 2}
tall |= {p for p, b in TB.items() if b.endswith("_log") or "mushroom_block" in b or b == "minecraft:mushroom_stem"}
OCC = bfs(tall, 3)
STRUCT = bfs({p for p, b in TB.items() if b not in GROUND_OK | ROADISH | {"minecraft:water", "minecraft:lava",
              "minecraft:stone", "minecraft:andesite", "minecraft:mossy_cobblestone", "minecraft:clay",
              "minecraft:sand", "minecraft:diorite", "minecraft:granite", "minecraft:tuff"}
              and not b.endswith("_log") and "mushroom" not in b}, 4)


def far(field, p, d):
    return field.get(p, 99) >= d


# --- tree templates: list of (dx, dy, dz, state) relative to (trunk x, base y = first block above ground, z) ------
def L(kind):
    return f"minecraft:{kind}_leaves[persistent=true]"


def blob(cells, cx, cy, cz, rx, ry, leaf, rng, holes=0.35):
    for dx in range(-int(rx) - 1, int(rx) + 2):
        for dz in range(-int(rx) - 1, int(rx) + 2):
            for dy in range(-int(ry) - 1, int(ry) + 2):
                e = (dx / rx) ** 2 + (dz / rx) ** 2 + (dy / ry) ** 2
                if e > 1.0:
                    continue
                if e > 0.6 and rng.random() < holes:
                    continue
                cells.setdefault((cx + dx, cy + dy, cz + dz), leaf)


def trunk(cells, xs, h, log):
    for (x, z) in xs:
        for y in range(h):
            cells[(x, y, z)] = log


def branch(cells, x0, y0, z0, x1, y1, z1, log):
    n = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1)
    horiz = abs(x1 - x0) + abs(z1 - z0) > abs(y1 - y0)
    axis = "x" if abs(x1 - x0) >= abs(z1 - z0) else "z"
    st = log.replace("[axis=y]", "") + (f"[axis={axis}]" if horiz else "[axis=y]")
    for i in range(n + 1):
        p = (round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), round(z0 + (z1 - z0) * i / n))
        if "_log" in cells.get(p, ""):
            continue
        cells[p] = st


def t_oak(rng):
    c = {}
    h = rng.randint(5, 8)
    trunk(c, [(0, 0)], h, "minecraft:oak_log[axis=y]")
    blob(c, 0, h, 0, rng.uniform(2.6, 3.4), rng.uniform(2.2, 2.8), L("oak"), rng)
    for _ in range(rng.randint(0, 2)):
        a = rng.uniform(0, 6.28)
        bx, bz = round(math.cos(a) * 3), round(math.sin(a) * 3)
        branch(c, 0, h - 3, 0, bx, h - 1, bz, "minecraft:oak_log[axis=y]")
        blob(c, bx, h, bz, 2.0, 1.6, L("oak"), rng)
    return c, 4, [(0, 0)]


def t_birch(rng):
    c = {}
    h = rng.randint(6, 10)
    trunk(c, [(0, 0)], h, "minecraft:birch_log[axis=y]")
    blob(c, 0, h - 1, 0, rng.uniform(1.8, 2.4), rng.uniform(2.6, 3.4), L("birch"), rng, 0.3)
    c[(0, h + 1, 0)] = L("birch")
    return c, 3, [(0, 0)]


def t_spruce(rng):
    c = {}
    h = rng.randint(11, 18)
    trunk(c, [(0, 0)], h, "minecraft:spruce_log[axis=y]")
    start = rng.randint(3, 5)
    for y in range(start, h + 2):
        r = (h + 1 - y) * 0.33 + (0.9 if (y - start) % 2 == 0 else 0.0)
        r = min(r, 4.2)
        for dx in range(-5, 6):
            for dz in range(-5, 6):
                if dx == 0 and dz == 0 and y < h:
                    continue
                d = math.hypot(dx, dz)
                if d <= r and not (d > r - 0.6 and rng.random() < 0.3):
                    c.setdefault((dx, y, dz), L("spruce"))
    c[(0, h, 0)] = L("spruce"); c[(0, h + 1, 0)] = L("spruce"); c[(0, h + 2, 0)] = L("spruce")
    return c, 4, [(0, 0)]


def t_dark(rng):
    c = {}
    h = rng.randint(6, 9)
    fp = [(0, 0), (1, 0), (0, 1), (1, 1)]
    trunk(c, fp, h, "minecraft:dark_oak_log[axis=y]")
    for _ in range(rng.randint(1, 3)):
        a = rng.uniform(0, 6.28)
        bx, bz = round(0.5 + math.cos(a) * 3), round(0.5 + math.sin(a) * 3)
        branch(c, round(0.5 + math.cos(a)), h - 2, round(0.5 + math.sin(a)), bx, h - 1, bz,
               "minecraft:dark_oak_log[axis=y]")
    for y, r in ((h - 1, 4.6), (h, 4.2), (h + 1, 3.2), (h + 2, 1.8)):
        for dx in range(-5, 7):
            for dz in range(-5, 7):
                d = math.hypot(dx - 0.5, dz - 0.5)
                if d <= r and not (d > r - 0.8 and rng.random() < 0.45):
                    c.setdefault((dx, y, dz), L("dark_oak"))
    return c, 5, fp


def t_giant(rng):
    """Old Jura giant: tall 2x2 straight trunk, root flare, high branches with broad bright crowns."""
    c = {}
    h = rng.randint(12, 17)
    fp = [(0, 0), (1, 0), (0, 1), (1, 1)]
    log = "minecraft:oak_log[axis=y]"
    trunk(c, fp, h, log)
    for (rx, rz, ax) in ((-1, 0, "x"), (2, 1, "x"), (1, -1, "z"), (0, 2, "z")):
        if rng.random() < 0.8:
            c[(rx, 0, rz)] = f"minecraft:oak_log[axis={ax}]"
    nb = rng.randint(3, 5)
    a0 = rng.uniform(0, 6.28)
    for i in range(nb):
        a = a0 + i * 6.28 / nb + rng.uniform(-0.4, 0.4)
        y0 = rng.randint(int(h * 0.55), h - 2)
        ln = rng.randint(4, 6)
        bx, bz = round(0.5 + math.cos(a) * ln), round(0.5 + math.sin(a) * ln)
        by = y0 + rng.randint(2, 4)
        branch(c, round(0.5 + math.cos(a)), y0, round(0.5 + math.sin(a)), bx, by, bz, log)
        blob(c, bx, by + 1, bz, rng.uniform(3.0, 4.0), rng.uniform(1.8, 2.4), L("oak"), rng)
    blob(c, 0, h + 1, 0, rng.uniform(3.5, 4.5), rng.uniform(2.2, 2.8), L("oak"), rng)
    return c, 8, fp


def t_bush(rng):
    c = {}
    leaf = rng.choice([L("oak"), L("oak"), L("azalea"), L("flowering_azalea"), L("dark_oak")])
    c[(0, 0, 0)] = "minecraft:oak_log[axis=y]"
    blob(c, 0, 1, 0, rng.uniform(1.3, 2.0), rng.uniform(1.0, 1.4), leaf, rng, 0.25)
    for k in list(c):
        if k[1] < 0:
            del c[k]
    return c, 2, [(0, 0)]


TEMPLATES = {"oak": t_oak, "birch": t_birch, "spruce": t_spruce, "dark": t_dark, "giant": t_giant, "bush": t_bush}


def mix(d):
    if d < 60:
        return {"oak": 30, "birch": 30, "giant": 6, "bush": 34}
    if d < 120:
        return {"oak": 26, "birch": 16, "giant": 12, "dark": 16, "spruce": 12, "bush": 18}
    return {"oak": 18, "birch": 10, "giant": 10, "dark": 30, "spruce": 18, "bush": 14}


def density(d):
    if d < 36:
        return 0.0
    if d < 55:
        return 0.25 * (d - 36) / 19
    if d < 70:
        return 0.25 + 0.75 * (d - 55) / 15
    return 1.0


def main():
    rng = random.Random(SEED)
    cols = [p for p in TH if EXT[0] <= p[0] <= EXT[2] and EXT[1] <= p[1] <= EXT[3]]
    rng.shuffle(cols)
    trees = []
    grid = {}
    cells = {}
    occupied = {}   # (x,z) -> top canopy for overlap bookkeeping
    stats = {}
    for (x, z) in cols:
        if in_box(x, z, PROT):
            continue
        d = box_dist(x, z)
        if rng.random() > density(d) * 0.35:
            continue
        m = mix(d)
        kind = rng.choices(list(m), list(m.values()))[0]
        trng = random.Random(rng.randrange(1 << 30))
        tc, rad, fp = TEMPLATES[kind](trng)
        foot = [(x + fx, z + fz) for fx, fz in fp]
        if any(p not in TH or TB.get(p) not in GROUND_OK for p in foot):
            continue
        gs = [TH[p] for p in foot]
        if max(gs) - min(gs) > 1:
            continue
        p0 = (x, z)
        clear_road = rad + (7 if d < 110 else 3)
        if not far(ROAD, p0, clear_road) or not far(WATER, p0, 2) or not far(LAVA, p0, 10):
            continue
        if not far(OCC, p0, 2 if kind == "bush" else 4) or not far(STRUCT, p0, rad + 2):
            continue
        # spacing against accepted trees
        ok = True
        gx, gz = x // 8, z // 8
        for ix in range(gx - 2, gx + 3):
            for iz in range(gz - 2, gz + 3):
                for (tx, tz, tr) in grid.get((ix, iz), ()):
                    if math.hypot(tx - x, tz - z) < 0.62 * (tr + rad) + 0.5:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        base = min(gs) + 1
        placed = {}
        bad = False
        for (dx, dy, dz), st in tc.items():
            wx, wy, wz = x + dx, base + dy, z + dz
            if (wx, wz) not in TH or in_box(wx, wz, PROT):
                bad = True
                break
            g = TH[(wx, wz)]
            is_log = "_log" in st
            if not is_log:
                if wy <= g + 1:              # leaves never in the ground or on the ground surface
                    continue
                if ROAD.get((wx, wz), 99) < (6 if d < 110 else 2):
                    continue                 # no canopy over roads near the village (sight lines)
                if not far(OCC, (wx, wz), 1) and wy <= WH[(wx, wz)]:
                    continue
            else:
                if wy <= g and dy > 0:
                    continue                 # branch into a hill: drop the cell
                if dy == 0 and (dx, dz) not in fp and g != base - 1:
                    continue                 # root flare only on level ground
            placed[(wx, wy, wz)] = st
        if bad:
            continue
        # fill under trunk columns down to their own ground (no floating trunks on 1-block steps)
        for (fx, fz) in foot:
            g = TH[(fx, fz)]
            for y in range(g + 1, base):
                placed[(fx, y, fz)] = tc.get((fx - x, 0, fz - z), "minecraft:oak_log[axis=y]")
        cells.update(placed)
        trees.append({"kind": kind, "x": x, "z": z, "y": base})
        grid.setdefault((gx, gz), []).append((x, z, rad))
        stats[kind] = stats.get(kind, 0) + 1

    # --- forest floor: undergrowth, ferns, moss, podzol, mushrooms, fallen logs -------------------------------------
    near_tree = {}
    for t in trees:
        r = 3 if t["kind"] in ("bush", "birch") else 5
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if dx * dx + dz * dz <= r * r:
                    near_tree[(t["x"] + dx, t["z"] + dz)] = t["kind"]
    frng = random.Random(SEED + 1)
    floor = 0
    for (x, z) in cols:
        if in_box(x, z, PROT) or TB.get((x, z)) != "minecraft:grass_block":
            continue
        d = box_dist(x, z)
        if d < 40 or not far(ROAD, (x, z), 3) or not far(WATER, (x, z), 1) or not far(STRUCT, (x, z), 2):
            continue
        g = TH[(x, z)]
        if (x, g + 1, z) in cells:
            continue
        kind = near_tree.get((x, z))
        dens = density(d)
        if kind is None and frng.random() > 0.35 * dens:
            continue
        if kind is None and frng.random() > 0.5:
            continue
        r = frng.random()
        ground, plant = None, None
        if kind in ("spruce", "dark") and r < 0.25:
            ground = "minecraft:podzol[snowy=false]"
        elif r < 0.42 and kind is not None:
            ground = "minecraft:moss_block"
        elif r < 0.47:
            ground = "minecraft:coarse_dirt"
        elif r < 0.49:
            ground = "minecraft:rooted_dirt"
        p = frng.random()
        if ground == "minecraft:moss_block" and p < 0.45:
            plant = "minecraft:moss_carpet"
        elif p < 0.30:
            plant = "minecraft:fern"
        elif p < 0.42:
            plant = "large_fern"
        elif p < 0.47 and kind is not None:
            plant = frng.choice(["minecraft:brown_mushroom", "minecraft:red_mushroom"])
        elif p < 0.49:
            plant = "tensura:hipokute_grass" if kind is not None else "minecraft:fern"
        elif p < 0.51 and kind in ("oak", "giant", "bush"):
            plant = "minecraft:sweet_berry_bush[age=2]"
        if ground:
            cells[(x, g, z)] = ground
        double_above = WB.get((x, z)) in PLANTS2 and WH.get((x, z)) == g + 2
        if plant == "large_fern":
            if (x, g + 2, z) not in cells:
                cells[(x, g + 1, z)] = "minecraft:large_fern[half=lower]"
                cells[(x, g + 2, z)] = "minecraft:large_fern[half=upper]"
        elif plant:
            if plant in ("minecraft:brown_mushroom", "minecraft:red_mushroom", "minecraft:sweet_berry_bush[age=2]",
                         "tensura:hipokute_grass") and ground in ("minecraft:moss_block",):
                plant = "minecraft:fern"
            cells[(x, g + 1, z)] = plant
            if double_above and (x, g + 2, z) not in cells:
                cells[(x, g + 2, z)] = "minecraft:air"
        floor += 1
    # trunks placed on double plants: remove orphan upper halves
    for t in trees:
        pass
    for (x, y, z), st in list(cells.items()):
        g = TH.get((x, z))
        if g is not None and y == g + 1 and WB.get((x, z)) in PLANTS2 and WH.get((x, z)) == g + 2 \
                and (x, g + 2, z) not in cells:
            cells[(x, g + 2, z)] = "minecraft:air"

    # fallen logs (a few, on flat ground away from roads)
    frng2 = random.Random(SEED + 2)
    logs = 0
    for t in trees:
        if t["kind"] not in ("giant", "oak", "dark") or frng2.random() > 0.06:
            continue
        ax = frng2.choice("xz")
        n = frng2.randint(4, 7)
        ox, oz = t["x"] + frng2.randint(4, 7), t["z"] + frng2.randint(-6, 6)
        run = [(ox + i, oz) if ax == "x" else (ox, oz + i) for i in range(n)]
        if any(p not in TH or TB.get(p) not in GROUND_OK or not far(ROAD, p, 6) or in_box(*p, PROT)
               or not far(OCC, p, 2) for p in run):
            continue
        gs = {TH[p] for p in run}
        if len(gs) != 1:
            continue
        y = gs.pop() + 1
        if any((p[0], y, p[1]) in cells and "leaves" not in cells[(p[0], y, p[1])] for p in run):
            continue
        wood = "minecraft:oak_log" if t["kind"] != "dark" else "minecraft:dark_oak_log"
        for p in run:
            cells[(p[0], y, p[1])] = f"{wood}[axis={ax}]"
            if WB.get(p) in PLANTS2 and WH.get(p) == y + 1 and (p[0], y + 1, p[1]) not in cells:
                cells[(p[0], y + 1, p[1])] = "minecraft:air"
            elif frng2.random() < 0.35:
                cells[(p[0], y + 1, p[1])] = frng2.choice(["minecraft:moss_carpet", "minecraft:brown_mushroom"])
        logs += 1

    # --- tile into programs -----------------------------------------------------------------------------------------
    tiles = {}
    for (x, y, z), st in cells.items():
        reg = "n" if z < -59 else "s" if z > 35 else "w" if x < 0 else "e"   # keep tile boxes off the protected box
        tiles.setdefault(((x - EXT[0]) // 64, (z - EXT[1]) // 64, reg), {})[(x, y, z)] = st
    plan = []
    for (tx, tz, reg), tcells in sorted(tiles.items()):
        x0, z0 = min(k[0] for k in tcells), min(k[2] for k in tcells)
        sx, sz = max(k[0] for k in tcells) - x0 + 1, max(k[2] for k in tcells) - z0 + 1
        ys = [k[1] for k in tcells]
        y0, y1 = min(ys), max(ys)
        ops = []
        # vertical run compression
        cols_ = {}
        for (x, y, z), st in tcells.items():
            cols_.setdefault((x, z), {})[y] = st
        for (x, z), ycol in sorted(cols_.items()):
            ysort = sorted(ycol)
            i = 0
            while i < len(ysort):
                j = i
                while j + 1 < len(ysort) and ysort[j + 1] == ysort[j] + 1 and ycol[ysort[j + 1]] == ycol[ysort[i]]:
                    j += 1
                a = [x - x0, ysort[i] - y0, z - z0]
                if i == j:
                    ops.append({"op": "set", "at": a, "block": ycol[ysort[i]]})
                else:
                    ops.append({"op": "fill", "from": a, "to": [x - x0, ysort[j] - y0, z - z0], "block": ycol[ysort[i]]})
                i = j + 1
        name = f"rimuru_forest_t{tx}_{tz}{reg}"
        prog = {"name": name, "size": [sx, y1 - y0 + 1, sz], "ops": ops}
        (HERE / f"tile_{tx}_{tz}{reg}.json").write_text(json.dumps(prog, separators=(",", ":")))
        plan.append({"tile": f"tile_{tx}_{tz}{reg}.json", "origin": [x0, y0, z0], "cells": len(tcells), "ops": len(ops)})
    (HERE / "plan.json").write_text(json.dumps({"trees": stats, "fallen_logs": logs, "floor_cells": floor,
                                                "cells": len(cells), "tiles": plan}, indent=1))
    (HERE / "trees.json").write_text(json.dumps(trees))
    print(json.dumps({"trees": stats, "total": len(trees), "fallen_logs": logs, "floor": floor, "cells": len(cells),
                      "tiles": len(plan)}))


if __name__ == "__main__":
    main()
