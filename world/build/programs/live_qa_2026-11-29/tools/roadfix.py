"""Night batch road repair planner (owner decision 29/11): python roadfix.py <road_id> [--dry]
Reads the (freshly fetched) region files, finds the defect runs of one road and writes cmd_rf_<road>.txt + rf_<road>.json:
  HANG  road fill over a gap: gap <= 5 -> EMBANK (gap filled with dirt, 1:1 grass sides); open gap > 5 -> BRIDGE
        (hanging dirt removed, surface on a plank layer, plank edge + fence railing, log pillar every 5 to the ground).
        A hanging fill closed in on both sides (a cave under the road) deeper than 5 is left alone.
  RAISE causeway 2..8 above the ground on both sides -> LOWER (surface copied down onto the higher side's ground,
        slope-limited to 1 per block, ends fixed, slabs on 1-block rises, sides graded 1:1).
  FACE  one-sided dirt face 3..8 high -> SIDES (the low side graded 1:1 with dirt and grass).
Never touches: cells inside non-road receipt boxes (+2), my earlier fixed boxes, water, other roads' cells, cells near
other roads (6) are kept at their height (lowering ramps to them), plank (water bridge) surfaces.
"""
import json, math, sys, glob, os, collections
import mca, tops, audit

OW = "execute in minecraft:overworld run "
ROADS = {r["id"]: r for r in audit.ROADS}
FIXED = [(759, -1341, 784, -1296), (676, -1306, 692, -1295), (560, -1835, 650, -1775), (650, -1585, 700, -1550),
         (630, -1470, 700, -1300), (-20, -1030, 20, -990)]
NATURAL = {"grass_block", "dirt", "podzol", "mycelium", "snow_block", "moss_block", "mud", "clay", "sand", "red_sand",
           "gravel", "stone", "deepslate", "granite", "diorite", "andesite", "tuff", "calcite", "sandstone", "terracotta",
           "coarse_dirt", "rooted_dirt", "packed_ice", "ice", "red_sandstone", "white_terracotta", "orange_terracotta",
           "yellow_terracotta", "brown_terracotta", "red_terracotta", "light_gray_terracotta", "basalt", "blackstone",
           "smooth_basalt", "magma_block", "obsidian", "dripstone_block", "suspicious_sand", "suspicious_gravel",
           "coal_ore", "iron_ore", "copper_ore", "powder_snow", "mossy_cobblestone", "pale_moss_block"}
FILLISH = {"dirt", "coarse_dirt", "grass_block", "dirt_path", "rooted_dirt", "podzol"}
SLAB = {"default": "minecraft:cobblestone_slab[type=bottom]"}


def receipt_boxes():
    out = []
    for f in glob.glob("C:/ttl/r2-src/world/build/receipts/*.json"):
        try: d = json.load(open(f))
        except Exception: continue
        for key in ("boxes", "boxes_placed"):
            for b in d.get(key) or []:
                if isinstance(b, dict) and "from" in b:
                    a, c = b["from"], b["to"]
                    x1, z1, x2, z2 = min(a[0], c[0]), min(a[2], c[2]), max(a[0], c[0]), max(a[2], c[2])
                    if (x2 - x1) * (z2 - z1) > 60000: continue   # road-wide receipts (tempest_roads_early ...)
                    out.append((x1 - 2, z1 - 2, x2 + 2, z2 + 2))
    return out


BOXES = receipt_boxes()
# old structures placed by the builds agent tonight (batch 1/2 footprints, + 2): never edit inside
for _b in [(-3562, -899, -3478, -821), (3158, -1839, 3242, -1761), (-3234, 300, -3166, 360), (-2586, 298, -2515, 361),
           (-2890, 325, -2811, 394), (-313, 322, -257, 378), (-819, 2228, -749, 2292), (3306, -1392, 3394, -1308),
           (484, 584, 516, 616), (-2488, -483, -2413, -418), (-4980, 3123, -4900, 3205), (-2778, -3948, -2694, -3880),
           (164, 2416, 236, 2484), (2586, 740, 2710, 860), (560, -1944, 632, -1872), (-1577, -673, -1454, -558), (3445, -640, 3513, -566)]:
    BOXES.append((_b[0] - 2, _b[1] - 2, _b[2] + 2, _b[3] + 2))


def protected(x, z):
    return any(a <= x <= c and b <= z <= d for a, b, c, d in BOXES) or any(a <= x <= c and b <= z <= d for a, b, c, d in FIXED)


def wetside(x, z, r=2):
    """Water within r blocks (top block): editing there can wake static water and flood a road below its level."""
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            t = tops.top(x + a, z + b)
            if t is not None and tops.short(t[3]) in ("water", "lava"): return True
    return False


def dseg(p, a, b):
    ax, az, bx, bz = a[0], a[1], b[0], b[1]
    dx, dz = bx - ax, bz - az; L = dx * dx + dz * dz
    t = 0 if L == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - az) * dz) / L))
    return math.hypot(p[0] - ax - t * dx, p[1] - az - t * dz)


def near_other_road(rid, x, z, r=6.0):
    for k, road in ROADS.items():
        if k == rid: continue
        pts = road["points"]
        xs = [p[0] for p in pts]; zs = [p[1] for p in pts]
        if x < min(xs) - r or x > max(xs) + r or z < min(zs) - r or z > max(zs) + r: continue
        for a, b in zip(pts, pts[1:]):
            if dseg((x, z), a, b) <= r: return True
    return False


def surf(x, z):
    """(surface block y, is_slab_on_top, top state) of a road cell; None if not road material."""
    t = tops.top(x, z)
    if t is None: return None
    n = tops.short(t[3])
    if n.endswith("_slab"):
        under = mca.block(x, t[2] - 1, z) or ""
        if audit.roadmat(under): return t[2] - 1, True, t[3]
    if not audit.roadmat(t[3]) or n.endswith("planks"): return None
    if n in ("snow_block", "packed_ice", "sand", "red_sand", "granite", "diorite", "calcite", "terracotta"): return None
    return t[2], False, t[3]


def hang(x, z, y):
    """(fill depth, gap, ground below gap, open) for a road cell whose dirt fill ends in air, else None."""
    d = 0; dirt = 0
    while d < 22:
        b = mca.block(x, y - 1 - d, z)
        if b is None or tops.airlike(b) or tops.short(b) in ("water", "lava"): break
        if tops.short(b) in FILLISH: dirt += 1
        d += 1
    if d >= 22 or (d > 1 and dirt < 0.6 * d): return None
    if d >= 1 and tops.short(mca.block(x, y - d, z) or "") not in FILLISH: return None   # natural overhang: stone at the bottom
    g = 0
    while g < 120:
        b = mca.block(x, y - 1 - d - g, z)
        if b is None or not (tops.airlike(b) or tops.short(b) == "water"): break
        g += 1
    if g < 1: return None
    yb = y - 1 - d   # first air y under the fill
    # open = a gorge: the terrain round the road lies below the fill's bottom in at least two directions
    low = 0
    for a, b in ((4, 0), (-4, 0), (0, 4), (0, -4), (3, 3), (-3, 3), (3, -3), (-3, -3)):
        t = tops.top(x + a, z + b)
        if t is not None and t[2] < yb: low += 1
    opn = low >= 2
    return d, g, yb - g, opn


def plan(rid):
    road = ROADS[rid]
    w = road.get("surface_half", road.get("half", 1))
    half = road.get("half", w)
    corridor = set()
    samples = list(audit.samples(road["points"], 1.0))
    cells = {}          # (x,z) -> sample index
    rows = []
    for i, (arc, x, z, tx, tz) in enumerate(samples):
        nx, nz = -tz, tx
        mine = []
        o = -(w + 0.5)
        while o <= w + 0.5 + 1e-9:
            c = (int(math.floor(x + nx * o + 0.5)), int(math.floor(z + nz * o + 0.5)))
            s = surf(*c)
            if s is not None and c not in cells:
                cells[c] = i; mine.append(c)
            o += 0.5
        # the narrowed main roads keep their old 5-wide corridor at road height with grass on the outer cells
        if mine:
            ys = sorted(surf(*c)[0] for c in mine); ry = ys[len(ys) // 2]
            for sgn in (-1, 1):
                o = w + 1.0
                while o <= max(half, w + 2) + 0.5 + 1e-9:
                    c = (int(math.floor(x + nx * sgn * o + 0.5)), int(math.floor(z + nz * sgn * o + 0.5)))
                    t = tops.top(*c)
                    if c not in cells and t is not None and (tops.short(t[3]) in ("grass_block", "dirt", "coarse_dirt", "podzol", "dirt_path", "gravel") or surf(*c) is not None) and abs(t[2] - ry) <= 1:
                        cells[c] = i; mine.append(c); corridor.add(c)
                    o += 0.5
        def side(sign):
            g = []
            for k in range(half + 2, half + 6):
                c = (int(math.floor(x + nx * sign * k + 0.5)), int(math.floor(z + nz * sign * k + 0.5)))
                t = tops.top(*c)
                if t is None: continue
                n = tops.short(t[3])
                if n in ("water", "lava"): g.append(("wet", t[2])); continue
                if n in NATURAL or n.startswith("tensura:"): g.append(("g", t[2]))
            return g
        rows.append({"arc": arc, "x": x, "z": z, "cells": mine, "L": side(-1), "R": side(1)})
    info = {}
    for c, i in cells.items():
        if c in corridor:
            y, sl = tops.top(*c)[2], False
        else:
            y, sl, st = surf(*c)
        info[c] = {"y": y, "slab": sl, "i": i, "hang": hang(c[0], c[1], y), "prot": protected(*c) or wetside(*c), "near": near_other_road(rid, *c)}
    # classify samples
    kinds = []
    for i, r in enumerate(rows):
        if not r["cells"]:
            kinds.append(None); continue
        ys = sorted(info[c]["y"] for c in r["cells"]); y = ys[len(ys) // 2]
        hg = [info[c]["hang"] for c in r["cells"] if info[c]["hang"]]
        prot = any(info[c]["prot"] or info[c]["near"] for c in r["cells"])
        Lg = [h for k, h in r["L"] if k == "g"]; Rg = [h for k, h in r["R"] if k == "g"]
        wet = any(k == "wet" for k, h in r["L"] + r["R"])
        k = None
        if prot:
            k = "keep"
        elif hg:
            gmax = max(h[1] for h in hg); opn = any(h[3] for h in hg)
            if gmax <= 5: k = "embank"
            elif opn: k = "bridge"
            else: k = "keep"
        elif Lg and Rg and not wet:
            dl = y - Lg[0]; dr = y - Rg[0]
            if 2 <= min(dl, dr) and max(dl, dr) <= 8:
                k = "lower"
            elif max(dl, dr) >= 3 and max(dl, dr) <= 8 and min(dl, dr) <= 1:
                k = "sides"
        kinds.append(k)
    # smooth: lone samples between runs of the same kind take that kind; runs shorter than 2 of lower -> sides
    for i in range(1, len(kinds) - 1):
        if kinds[i] is None and rows[i]["cells"] and kinds[i - 1] == kinds[i + 1] and kinds[i - 1] in ("lower", "embank", "bridge", "sides"):
            kinds[i] = kinds[i - 1]
    # lowering needs a run of at least 5 samples (shorter: grade the sides only, no dips in the road)
    i = 0
    while i < len(kinds):
        if kinds[i] == "lower":
            j = i
            while j + 1 < len(kinds) and kinds[j + 1] == "lower": j += 1
            if j - i + 1 < 5:
                for k2 in range(i, j + 1): kinds[k2] = "sides"
            i = j + 1
        else:
            i += 1
    # ---- targets for LOWER: slope-limited, everything else fixed at its own height
    base = []
    for i, r in enumerate(rows):
        if r["cells"]:
            ys = sorted(info[c]["y"] for c in r["cells"]); base.append(ys[len(ys) // 2])
        else:
            base.append(None)
    T = list(base)
    for i, r in enumerate(rows):
        if kinds[i] == "lower":
            Lg = [h for k, h in r["L"] if k == "g"]; Rg = [h for k, h in r["R"] if k == "g"]
            if base[i] is None or not Lg or not Rg: kinds[i] = "sides"; continue
            T[i] = min(base[i], max(Lg[0], Rg[0]))
    fixed = [kinds[i] != "lower" for i in range(len(rows))]
    for _ in range(3):
        for i in range(1, len(T)):
            if T[i] is not None and T[i - 1] is not None and not fixed[i] and T[i] < T[i - 1] - 1: T[i] = T[i - 1] - 1
        for i in range(len(T) - 2, -1, -1):
            if T[i] is not None and T[i + 1] is not None and not fixed[i] and T[i] < T[i + 1] - 1: T[i] = T[i + 1] - 1
    cmds = []; summary = collections.Counter(); runs = []
    target = {}
    # runs for the report
    cur = None
    for i, k in enumerate(kinds):
        if k in ("lower", "embank", "bridge", "sides"):
            if cur and cur["kind"] == k and i - cur["i2"] <= 2: cur["i2"] = i
            else:
                cur = {"kind": k, "i1": i, "i2": i}; runs.append(cur)
    for r in runs:
        a, b = rows[r["i1"]], rows[r["i2"]]
        r.update({"from": [round(a["x"]), round(a["z"])], "to": [round(b["x"]), round(b["z"])], "arc": round(a["arc"])})
    # ---- LOWER: per-cell targets, then no step of 2+ against any neighbouring road cell (raise the lowered cell)
    for c, inf in info.items():
        i = inf["i"]
        if kinds[i] != "lower" or T[i] is None or T[i] >= inf["y"]: continue
        target[c] = T[i]
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for _ in range(12):
        ch = False
        for c in list(target):
            for a2, b2 in N4:
                n = (c[0] + a2, c[1] + b2)
                if n in info: nh = target.get(n, info[n]["y"])
                else:
                    sn = surf(*n)
                    if sn is None: continue
                    nh = sn[0]                     # a road cell outside the mask keeps its height: no step against it
                if target[c] < nh - 1:
                    target[c] = nh - 1; ch = True
            if target[c] >= info[c]["y"]:
                del target[c]; ch = True
        if not ch: break
    for c, tgt in target.items():
        inf = info[c]; x, z = c; y = inf["y"]
        top = y + 1 if inf["slab"] else y
        cmds.append(f"{OW}clone {x} {y} {z} {x} {y} {z} {x} {tgt} {z} replace force")
        cmds.append(f"{OW}fill {x} {tgt + 1} {z} {x} {top + 1} {z} minecraft:air")
        summary["lowered cells"] += 1
        for yy in range(tgt - 4, tgt):
            bb = mca.block(x, yy, z) or "minecraft:stone"
            if tops.airlike(bb) or tops.short(bb) in ("water",):
                cmds.append(f"{OW}setblock {x} {yy} {z} minecraft:dirt")
    # ---- STEPS: a road cell 2+ below a neighbouring road cell (not protected) is raised to one below it
    raised = {}
    for _ in range(6):
        ch = False
        for c, inf in info.items():
            if inf["prot"] or c in target or inf["slab"] and False: continue
            h = raised.get(c, inf["y"])
            hi = max([raised.get(n, target.get(n, info[n]["y"])) for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)) if n in info] or [h])
            if hi - h >= 2 and hi - 1 - inf["y"] <= 4:
                raised[c] = hi - 1; ch = True
        if not ch: break
    for c, nh in raised.items():
        inf = info[c]; x, z = c; y = inf["y"]
        if nh <= y: continue
        cmds.append(f"{OW}clone {x} {y} {z} {x} {y} {z} {x} {nh} {z} replace force")
        cmds.append(f"{OW}fill {x} {y} {z} {x} {nh - 1} {z} minecraft:dirt")
        cmds.append(f"{OW}fill {x} {nh + 1} {z} {x} {nh + 2} {z} minecraft:air replace #minecraft:replaceable")
        target[c] = nh; summary["raised step cells"] += 1
    # ---- EMBANK: fill the gap under the fill
    for c, inf in info.items():
        i = inf["i"]
        if kinds[i] != "embank" or not inf["hang"]: continue
        d, g, gy, opn = inf["hang"]
        if g > 5: continue
        x, z = c
        cmds.append(f"{OW}fill {x} {gy + 1} {z} {x} {gy + g} {z} minecraft:dirt replace minecraft:air")
        cmds.append(f"{OW}fill {x} {gy + 1} {z} {x} {gy + g} {z} minecraft:dirt replace minecraft:cave_air")
        summary["embanked cells"] += 1
    # ---- BRIDGE
    bridge_cells = [c for c, inf in info.items() if kinds[inf["i"]] == "bridge"]
    bset = set(bridge_cells)
    for c in bridge_cells:
        inf = info[c]; x, z = c; y = inf["y"]
        cmds.append(f"{OW}setblock {x} {y - 1} {z} minecraft:spruce_planks")
        if inf["hang"]:
            d, g, gy, opn = inf["hang"]
            if d > 1: cmds.append(f"{OW}fill {x} {y - d} {z} {x} {y - 2} {z} minecraft:air")
        summary["bridge cells"] += 1
    edges = {}
    for c in bridge_cells:
        y = info[c]["y"]
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            e = (c[0] + a, c[1] + b)
            if e in info or protected(*e): continue
            t = tops.top(*e)
            if t is None or t[2] >= y - 1: continue
            if e not in edges or edges[e][0] < y: edges[e] = (y, info[c]["i"])
    for e, (y, i) in sorted(edges.items()):
        x, z = e
        cmds.append(f"{OW}fill {x} {y - 1} {z} {x} {y} {z} minecraft:spruce_planks")
        cmds.append(f"{OW}setblock {x} {y + 1} {z} minecraft:spruce_fence")
        if i % 5 == 0:
            yy = y - 2; n = 0
            while n < 90:
                b = mca.block(x, yy - n, z)
                if b is None or not (tops.airlike(b) or tops.short(b) in ("water", "dirt", "grass_block", "coarse_dirt")): break
                n += 1
            if n: cmds.append(f"{OW}fill {x} {yy - n + 1} {z} {x} {yy} {z} minecraft:spruce_log")
    # ---- side grading for LOWER (reach 3), EMBANK and SIDES (reach = drop, max 8)
    need = {}
    for c, inf in info.items():
        k = kinds[inf["i"]]
        if k not in ("lower", "embank", "sides"): continue
        y = target.get(c, inf["y"])
        reach = 3 if k == "lower" else 8
        for dx in range(-reach, reach + 1):
            for dz in range(-reach, reach + 1):
                q = (c[0] + dx, c[1] + dz)
                if q in info: continue
                d = max(abs(dx), abs(dz))
                need[q] = max(need.get(q, -999), y - d)
    for (x, z), lo in sorted(need.items()):
        if protected(x, z) or wetside(x, z): continue
        t = tops.top(x, z)
        if t is None: continue
        n = tops.short(t[3]); ya = t[0]
        if n in ("water", "lava", "ice") or audit.roadmat(t[3]) and n not in NATURAL: continue
        if ya > t[2] and not tops.treelike(t[1]): continue          # something built on it
        yg = t[2]
        if yg >= lo or lo - yg > 12: continue
        for what in ("minecraft:air", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:snow", "minecraft:fern", "minecraft:cave_air"):
            if lo - 1 > yg: cmds.append(f"{OW}fill {x} {yg + 1} {z} {x} {lo - 1} {z} minecraft:dirt replace {what}")
        cmds.append(f"{OW}setblock {x} {lo} {z} minecraft:grass_block")
        if n == "grass_block": cmds.append(f"{OW}setblock {x} {yg} {z} minecraft:dirt")
        summary["side cells"] += 1
    # ---- slabs on the lowered cells where a neighbour is one higher (and none lower)
    newy = {c: target.get(c, inf["y"]) for c, inf in info.items()}
    for c, tgt in target.items():
        nb = [newy.get((c[0] + a, c[1] + b)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        nb = [v for v in nb if v is not None]
        if any(v == tgt + 1 for v in nb) and not any(v == tgt - 1 for v in nb):
            cmds.append(f"{OW}setblock {c[0]} {tgt + 1} {c[1]} {SLAB['default']}")
    rep = {"road": rid, "samples": len(rows), "kinds": dict(collections.Counter(k for k in kinds if k)), "summary": dict(summary),
           "runs": [{k: v for k, v in r.items() if k not in ("i1", "i2")} for r in runs], "commands": len(cmds),
           "lowered": {f"{c[0]},{c[1]}": [info[c]["y"], t] for c, t in target.items()}}
    return cmds, rep


if __name__ == "__main__":
    rid = sys.argv[1]
    cmds, rep = plan(rid)
    open(f"cmd_rf_{rid}.txt", "w").write("\n".join(cmds) + ("\n" if cmds else ""))
    json.dump(rep, open(f"rf_{rid}.json", "w"), indent=0)
    print(rid, rep["kinds"], rep["summary"], rep["commands"], "commands,", len(rep["runs"]), "runs")
