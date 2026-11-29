"""Floating road fill: road surface columns whose fill ends in air (the generator's dirt fill hangs over a gap)."""
import json, math, collections, mca, tops, audit
out = {}
for road in audit.ROADS:
    w = road.get("surface_half", road.get("half", 1))
    seen = set(); runs = []
    for arc, x, z, tx, tz in audit.samples(road["points"], 1.0):
        nx, nz = -tz, tx
        hang = []
        for o in range(-(w + 1), w + 2):
            X, Z = int(math.floor(x + nx * o + 0.5)), int(math.floor(z + nz * o + 0.5))
            if (X, Z) in seen: continue
            seen.add((X, Z))
            t = tops.top(X, Z)
            if t is None or not audit.roadmat(t[3]) or tops.short(t[3]).endswith("planks"): continue
            y = t[2]
            # walk down through the fill
            d = 0; dirt = 0
            while d < 20:
                b = mca.block(X, y - 1 - d, Z)
                if b is None or tops.airlike(b) or tops.short(b) in ("water", "lava"): break
                if tops.short(b) in ("dirt", "coarse_dirt", "grass_block", "dirt_path"): dirt += 1
                d += 1
            if d < 20 and not (d <= 1 or (d <= 13 and dirt >= 0.6 * d)): continue
            if d < 20:
                # air below the fill: how deep is the gap?
                g = 0
                while g < 80:
                    b = mca.block(X, y - 1 - d - g, Z)
                    if b is None or not (tops.airlike(b) or tops.short(b) in ("water",)): break
                    g += 1
                if g >= 3: hang.append((X, y, Z, d, g))
        if hang:
            if runs and arc - runs[-1]["arc2"] <= 3:
                runs[-1]["arc2"] = arc; runs[-1]["cells"] += hang
            else:
                runs.append({"arc": round(arc, 1), "arc2": arc, "cells": hang})
    out[road["id"]] = [{"arc": r["arc"], "len": round(r["arc2"] - r["arc"] + 1), "n": len(r["cells"]),
                        "from": r["cells"][0][:3], "to": r["cells"][-1][:3],
                        "max_gap": max(c[4] for c in r["cells"]), "fill": max(c[3] for c in r["cells"])} for r in runs]
    print(road["id"], len(runs), sum(r["n"] for r in out[road["id"]]))
json.dump(out, open("hang_out.json", "w"), indent=0, default=int)
