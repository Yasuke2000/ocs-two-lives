"""Re-walk one road on fresh region files: audit counts, hanging-fill cells (generator kind), planner leftovers."""
import sys, json, collections, audit, roadfix
rid = sys.argv[1]
R = {r['id']: r for r in audit.ROADS}
rows = audit.walk(R[rid])
c = collections.Counter()
for r in audit.runs(audit.defects(R[rid], rows)): c[r['kind']] += r['n']
cmds, rep = roadfix.plan(rid)
print(json.dumps({"road": rid, "walk": dict(c), "still_planned": rep["kinds"], "planned_summary": rep["summary"]}))
