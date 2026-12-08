"""Offline road walk over live region files: every road of roads.json, a sample per block of arc length."""
import json, math, sys, collections
import mca, tops

ROADS = json.load(open("C:/ttl/r2-src/pack/config/ttl/world/roads.json"))["roads"]
ROADMAT_EXACT = {"dirt_path", "gravel", "coarse_dirt", "cobblestone", "mossy_cobblestone", "stone", "andesite",
                 "polished_andesite", "tuff", "polished_tuff", "sandstone", "smooth_sandstone", "cut_sandstone",
                 "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks", "packed_mud", "mud_bricks", "calcite",
                 "quartz_block", "smooth_quartz", "quartz_bricks", "smooth_stone", "bricks", "rooted_dirt", "sand",
                 "red_sand", "deepslate_tiles", "cobbled_deepslate", "polished_deepslate", "basalt", "smooth_basalt",
                 "polished_basalt", "blackstone", "polished_blackstone", "polished_blackstone_bricks", "terracotta",
                 "chiseled_stone_bricks", "tuff_bricks", "mud", "spruce_planks", "oak_planks", "dark_oak_planks",
                 "birch_planks", "jungle_planks", "acacia_planks", "mangrove_planks", "cherry_planks", "bamboo_planks",
                 "packed_ice", "snow_block", "red_sandstone", "smooth_red_sandstone", "cut_red_sandstone", "granite",
                 "polished_granite", "diorite", "polished_diorite", "prismarine_bricks", "end_stone_bricks"}
NATURAL_GROUND = {"grass_block", "dirt", "podzol", "mycelium", "snow_block", "powder_snow", "moss_block", "mud",
                  "clay", "sand", "red_sand", "gravel", "stone", "deepslate", "granite", "diorite", "andesite", "tuff",
                  "calcite", "sandstone", "terracotta", "coarse_dirt", "rooted_dirt", "packed_ice", "ice", "blue_ice"}


def roadmat(s):
    n = tops.short(s)
    return n in ROADMAT_EXACT or n.endswith("_slab") or n.endswith("_stairs")


def water(s):
    n = tops.short(s)
    return n in ("water", "lava", "bubble_column") or "waterlogged=true" in s


def samples(points, step=1.0):
    """(arc, x, z, tx, tz) along the polyline."""
    arc = 0.0
    for a, b in zip(points, points[1:]):
        ax, az, bx, bz = a[0], a[1], b[0], b[1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1e-6: continue
        tx, tz = (bx - ax) / L, (bz - az) / L
        t = 0.0
        while t < L:
            yield arc + t, ax + tx * t, az + tz * t, tx, tz
            t += step
        arc += L


def walk(road, verbose=False):
    rid = road["id"]
    w = road.get("surface_half", road.get("half", 1))
    rows = []
    for arc, x, z, tx, tz in samples(road["points"]):
        nx, nz = -tz, tx
        cells = {}
        for o in range(-9, 10):
            X, Z = int(math.floor(x + nx * o + 0.5)), int(math.floor(z + nz * o + 0.5))
            t = tops.top(X, Z)
            cells[o] = (X, Z, t)
        if any(c[2] is None for c in cells.values()):
            rows.append({"arc": arc, "x": x, "z": z, "missing": True}); continue
        # road cells: road material within |o| <= w+1 (the built line may sit a block off the centre line)
        # the road surface is the top block once trees, posts and plants are ignored (canopy over the road is fine)
        rc = [(o, (c[0], c[1], (c[2][2], c[2][3]))) for o, c in cells.items() if abs(o) <= w + 1 and roadmat(c[2][3])]
        wet = [o for o, c in cells.items() if abs(o) <= 1 and water(c[2][1])]
        if rc:
            ys = sorted(c[2][0] for o, c in rc)
            ry = ys[len(ys) // 2]
            lo = min(o for o, c in rc); hi = max(o for o, c in rc)
        else:
            ry = cells[0][2][2]; lo = hi = 0
        # side ground: 2..5 beyond the outermost road cell on each side (natural ground, trees ignored)
        def side(sign):
            edge = hi if sign > 0 else lo
            g = [cells[edge + sign * k][2][2] for k in (1, 2, 3, 4) if abs(edge + sign * k) <= 9]
            return g
        L, R = side(-1), side(1)
        # floating: air-like directly under a road cell
        floating = []
        for o, c in rc:
            X, Z, t = c
            under = mca.block(X, t[0] - 1, Z)
            if under and (tops.airlike(under) or water(under)) and not tops.short(t[1]).endswith("planks"):
                floating.append((X, t[0], Z))
        rows.append({"arc": round(arc, 1), "x": round(x), "z": round(z), "road": bool(rc), "ry": ry,
                     "L": L, "R": R, "wet": bool(wet), "floating": floating,
                     "mat": tops.short(cells[0][2][1]), "cx": cells[0][0], "cz": cells[0][1]})
    return rows


def defects(road, rows):
    out = []
    def add(kind, r, detail):
        out.append({"road": road["id"], "kind": kind, "arc": r["arc"], "x": r.get("cx", r["x"]), "z": r.get("cz", r["z"]),
                    "y": r.get("ry"), "detail": detail})
    prev = None
    for r in rows:
        if r.get("missing"):
            add("unloaded", r, "chunk not generated/saved"); prev = None; continue
        if not r["road"]:
            add("gap", r, f"no road surface within the corridor (centre top {r['mat']} y{r['ry']})")
        else:
            # drop right beside the road edge = height of the exposed face
            fl = r["ry"] - r["L"][0] if r["L"] else 0; fr = r["ry"] - r["R"][0] if r["R"] else 0
            if fl >= 2 and fr >= 2:
                add("raised", r, f"causeway: surface {min(fl, fr)}..{max(fl, fr)} above the ground on both sides")
            elif max(fl, fr) >= 3:
                add("raised_side", r, f"{max(fl, fr)}-high face on the {'left' if fl > fr else 'right'} side")
            cl = min(g for g in r["L"][:2]) - r["ry"] if r["L"] else 0; cr = min(g for g in r["R"][:2]) - r["ry"] if r["R"] else 0
            if cl >= 3 and cr >= 3:
                add("trench", r, f"surface {min(cl, cr)}..{max(cl, cr)} below the ground on both sides")
            if r["floating"]:
                add("floating", r, f"{len(r['floating'])} road block(s) over air/water, e.g. {r['floating'][0]}")
            if prev is not None and prev["road"] and abs(r["ry"] - prev["ry"]) >= 2:
                add("step", r, f"height jump {prev['ry']} -> {r['ry']}")
        if r.get("wet") and not r["road"]:
            add("wet", r, "water on the line without a deck")
        prev = r
    return out


def runs(defs, gap=3):
    """Merge consecutive samples of the same kind into runs."""
    res = []
    for d in defs:
        if res and res[-1]["kind"] == d["kind"] and d["arc"] - res[-1]["arc2"] <= gap:
            res[-1]["arc2"] = d["arc"]; res[-1]["to"] = (d["x"], d["y"], d["z"]); res[-1]["n"] += 1
        else:
            res.append(dict(d, arc2=d["arc"], to=(d["x"], d["y"], d["z"]), n=1, frm=(d["x"], d["y"], d["z"])))
    return res


if __name__ == "__main__":
    ids = sys.argv[1:] or [r["id"] for r in ROADS]
    allruns = {}
    for r in ROADS:
        if r["id"] not in ids: continue
        rows = walk(r)
        rr = runs(defects(r, rows))
        allruns[r["id"]] = {"samples": len(rows), "runs": rr}
        c = collections.Counter()
        for x in rr: c[x["kind"]] += x["n"]
        print(r["id"], len(rows), dict(c))
    json.dump(allruns, open("audit_out.json", "w"), indent=0, default=str)
