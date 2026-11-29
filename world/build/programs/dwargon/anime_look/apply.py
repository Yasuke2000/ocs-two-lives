"""dry: dry-run every tile of plan.json; place: dry-run again, place, wait, write jobs.json (own file)."""
import json, sys
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
import jt  # noqa
mode = sys.argv[1]
plan = json.load(open("plan.json"))
jobs = []
for t in plan["tiles"]:
    r = jt.submit(t["tile"], t["origin"], dry=True)
    s = jt.wait(r["id"], 300) if r.get("id") else json.dumps(r)
    print("DRY", t["tile"], t["cells"], {k: r.get(k) for k in ("id", "error", "blocked", "protected", "lint_n")}, s[:300])
    if mode != "place" or r.get("error") or r.get("blocked") or r.get("protected") or '"error": "' in s:
        continue
    r = jt.submit(t["tile"], t["origin"], dry=False, label="dwargon_anime_" + t["tile"][14:-5])
    s = json.loads(jt.wait(r["id"], 600))
    jobs.append({"tile": t["tile"], "id": r["id"], "phase": s.get("phase"), "changed": s.get("changed"), "error": s.get("error")})
    print("PLACED", jobs[-1], flush=True)
if mode == "place":
    json.dump(jobs, open("jobs.json", "w"), indent=1)
