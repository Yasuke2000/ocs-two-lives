"""Can a player walk from each road end into a placed old structure?  python site_access.py <site> [--plan]
Reads region files in regions_site/ (fetch first). For every road that reaches within 40 blocks of the footprint:
3D BFS over standable cells (solid floor, 2 passable above, steps of at most 1, doors/gates/carpets passable) from the
road's last cell outside the footprint; success = reaching a cell 6+ inside the footprint edge. With --plan, for a road
that fails: openings = footprint edge cells reachable from the inside with a standable cell just outside; A* trail on
the terrain from the road end to the opening nearest it, never inside the footprint; writes cmd_access_<site>.txt.
"""
import sys, json, math, collections, heapq
import mca
mca.RDIR = r"C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/regions_site"
import tops, lay, audit

SITES = {
    # name: (x1, z1, x2, z2, ground)   footprint from the builds receipts (batch 1 / batch 2)
    "coleus": (-3562, -899, -3478, -821, 68), "nasca": (3158, -1839, 3242, -1761, 69),
    "morgdahl": (-3234, 300, -3166, 360, 71), "nostraille": (-2586, 298, -2515, 361, 75),
    "raja": (-2890, 325, -2811, 394, 73), "spirit_gate": (-313, 322, -257, 378, 69),
    "ulgr": (-819, 2228, -749, 2292, 110), "scorching_god": (3306, -1392, 3394, -1308, 243),
    "treyni_shrine": (484, 584, 516, 616, 70), "ballachia": (-2488, -483, -2413, -418, 71),
    "el_dorado": (-4980, 3123, -4900, 3205, 70), "frost_palace": (-2778, -3948, -2694, -3880, 101),
    "jia": (164, 2416, 236, 2484, 234), "fdc": (2586, 740, 2710, 860, 68),
    "dragons_nest": (560, -1944, 632, -1872, 271), "blumund": (-1577, -673, -1454, -558, 64),
    "amrita": (3445, -640, 3513, -566, 84),
}
MAXD = 40
PASS_KEYS = ("door", "carpet", "pressure_plate", "torch", "button", "sign", "banner", "flower", "sapling", "rail",
             "lever", "tripwire", "fern", "grass", "vine", "snow", "petals", "bush", "lantern", "candle", "fence_gate")


def passable(s):
    if s is None: return False
    n = tops.short(s)
    if tops.airlike(s): return True
    if n.endswith("_door") or n.endswith("fence_gate") or n.endswith("trapdoor"): return True
    return any(k in n for k in ("carpet", "pressure_plate", "torch", "button", "sign", "banner", "rail", "tripwire",
                                "petals", "flower", "sapling", "lever", "candle", "short_grass", "tall_grass", "fern", "snow"))


def floor_ok(s):
    if s is None or passable(s): return False
    n = tops.short(s)
    if n in ("water", "lava", "fire") or "fence" in n or n.endswith("_wall") or "leaves" in n or "cactus" in n: return False
    return True


_col = {}
def floors(x, z, lo, hi):
    k = (x, z)
    if k not in _col:
        c = mca.column(x, z)
        out = []
        if c is not None:
            for y in range(max(lo, -60), min(hi, 316)):
                b0 = mca.NAMES[c[y + 64]]; b1 = mca.NAMES[c[y + 65]]; b2 = mca.NAMES[c[y + 66]]
                if floor_ok(b0) and passable(b1) and passable(b2): out.append(y)
        _col[k] = out
    return _col[k]


PATHONLY = None   # footprint box: outside it a walk step must land on road material


def roadfloor(x, y, z):
    s = mca.block(x, y, z) or ""
    n = tops.short(s)
    return audit.roadmat(s) and n not in ("stone", "andesite", "diorite", "granite", "tuff", "sand", "snow_block", "calcite", "terracotta", "red_sand") or n.endswith("planks")


def bfs(starts, box, lo, hi, goal):
    x1, z1, x2, z2 = box
    seen = set(starts); q = collections.deque(starts)
    while q:
        x, y, z = q.popleft()
        if goal(x, y, z): return (x, y, z), seen
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if not (x1 <= nx <= x2 and z1 <= nz <= z2): continue
            for ny in floors(nx, nz, lo, hi):
                if PATHONLY and not (PATHONLY[0] <= nx <= PATHONLY[2] and PATHONLY[1] <= nz <= PATHONLY[3]) and not roadfloor(nx, ny, nz): continue
                if abs(ny - y) <= 1 and (nx, ny, nz) not in seen:
                    seen.add((nx, ny, nz)); q.append((nx, ny, nz))
    return None, seen


def road_ends(F):
    x1, z1, x2, z2, g = F
    out = []
    for r in audit.ROADS:
        pts = r["points"]
        best = None
        for a, b in zip(pts, pts[1:]):
            L = max(1, int(math.dist(a[:2], b[:2])))
            for i in range(L + 1):
                x = a[0] + (b[0] - a[0]) * i / L; z = a[1] + (b[1] - a[1]) * i / L
                dx = max(x1 - x, 0, x - x2); dz = max(z1 - z, 0, z - z2); d = math.hypot(dx, dz)
                if 3 <= d <= MAXD and (best is None or d < best[0]): best = (d, round(x), round(z))
        if best: out.append((r["id"], best))
    return out


def main():
    global MAXD
    site = sys.argv[1]; plan = "--plan" in sys.argv
    MAXD = int(sys.argv[sys.argv.index("--maxd") + 1]) if "--maxd" in sys.argv else 40
    F = SITES[site]; x1, z1, x2, z2, g = F
    lo, hi = g - 40, g + 40
    m = max(45, MAXD + 10)
    box = (x1 - m, z1 - m, x2 + m, z2 + m)
    inside = lambda x, y, z: x1 + 8 <= x <= x2 - 8 and z1 + 8 <= z <= z2 - 8
    res = {"site": site, "roads": []}
    cmds = []
    # interior reach (for openings): from standable cells near the centre
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    seeds = []
    for r in range(0, 30):
        for dx in range(-r, r + 1):
            for dz in (-r, r):
                for (xx, zz) in ((cx + dx, cz + dz), (cx + dz, cz + dx)):
                    for y in floors(xx, zz, g - 3, g + 4): seeds.append((xx, y, zz))
        if len(seeds) > 30: break
    _, inner = bfs(seeds, (x1, z1, x2, z2), g - 12, g + 20, lambda *a: False)
    openings = set()
    for (x, y, z) in inner:
        if x in (x1, x2) or z in (z1, z2):
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, nz = x + dx, z + dz
                if x1 <= nx <= x2 and z1 <= nz <= z2: continue
                if any(abs(ny - y) <= 1 for ny in floors(nx, nz, lo, hi)): openings.add((nx, nz, x, z, y))
    res["inner_cells"] = len(inner); res["openings"] = len(openings)
    for rid, (d, rx, rz) in road_ends(F):
        st = [(rx, y, rz) for y in floors(rx, rz, lo, hi)]
        if not st:
            res["roads"].append({"road": rid, "end": [rx, rz], "ok": False, "why": "no standable cell at the road end"}); continue
        top = max(st, key=lambda p: p[1]); st = [top]
        global PATHONLY
        PATHONLY = (x1 - 1, z1 - 1, x2 + 1, z2 + 1)
        hit, seen = bfs(st, box, lo, hi, inside)
        PATHONLY = None
        entry = {"road": rid, "end": [rx, top[1], rz], "dist_to_box": round(d), "ok": hit is not None, "reached": list(hit) if hit else None}
        if hit is None and plan and openings and d <= 70:
            # nearest opening (outside cell), trail from the road end to it, outside the footprint
            o = min(openings, key=lambda o: math.hypot(o[0] - rx, o[1] - rz))
            import route
            route.FOOT = 1
            def inF(x, z): return x1 <= x <= x2 and z1 <= z <= z2
            orig_ok = route.ok
            route.ok = lambda x, z: None if inF(x, z) else orig_ok(x, z)
            p = route.route((rx, rz), (o[0], o[1]), box)
            if p is None:
                route.FOOT = 2; p = route.route((rx, rz), (o[0], o[1]), box)
            route.ok = orig_ok
            if p:
                skip = lambda x, z: inF(x, z) or tops.short(tops.top(x, z)[3]) in ("dirt_path", "gravel", "coarse_dirt", "cobblestone", "water")
                c2, cells = lay.lay(p, skip)
                cmds += c2
                entry["trail"] = {"to_opening": [o[0], o[4], o[1]], "cells": len(cells), "length": len(p)}
            else:
                entry["trail"] = "no terrain route found"
        res["roads"].append(entry)
    print(json.dumps(res))
    if plan and cmds:
        open(f"cmd_access_{site}.txt", "w").write("\n".join(cmds) + "\n")


if __name__ == "__main__":
    main()
