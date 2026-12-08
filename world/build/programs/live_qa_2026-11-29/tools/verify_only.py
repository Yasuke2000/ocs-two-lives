"""Re-walk one road on fresh region files: audit counts, hanging dirt fill cells (gap >= 3), planner leftovers."""
import sys, json, collections, math, audit, roadfix, tops
rid = sys.argv[1]
R = {r['id']: r for r in audit.ROADS}
rows = audit.walk(R[rid])
c = collections.Counter()
for r in audit.runs(audit.defects(R[rid], rows)): c[r['kind']] += r['n']
road = R[rid]; w = road.get("surface_half", road.get("half", 1))
seen = set(); hang_cells = 0; hang_deep = 0
for arc, x, z, tx, tz in audit.samples(road["points"], 1.0):
    for o in range(-(w + 1), w + 2):
        X, Z = int(math.floor(x - tz * o + 0.5)), int(math.floor(z + tx * o + 0.5))
        if (X, Z) in seen: continue
        seen.add((X, Z))
        s = roadfix.surf(X, Z)
        if not s: continue
        h = roadfix.hang(X, Z, s[0])
        if h and h[1] >= 3:
            hang_cells += 1
            if h[3]: hang_deep += 1
cmds, rep = roadfix.plan(rid)
print(json.dumps({"road": rid, "walk": dict(c), "hanging_cells": hang_cells, "hanging_open": hang_deep,
                  "still_planned": rep["kinds"], "planned_summary": rep["summary"], "planned_commands": len(cmds)}))
