"""python -I apply_town.py [--place] [names...]: dry-run or place the harbour programs in plan_town.json. Job ids -> jobs_town.json."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import mcp_server
HERE = Path('C:/ttl/r2-src/world/build/programs/sainte_harbour')
place = '--place' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
plan = json.loads((HERE / 'plan_town.json').read_text())
order = ['wharf', 'pier', 'boats', 'lighthouse', 'streets', 'buildings', 'steps']
jobs = json.loads((HERE / 'jobs_town.json').read_text()) if (HERE / 'jobs_town.json').exists() else []
for n in order:
    if only and n not in only: continue
    p = next(q for q in plan if q['name'] == n)
    prog = json.loads((HERE / p['file']).read_text())
    content = mcp_server.call_tool("apply_build", {"program": prog, "origin": p['origin'], "dry_run": not place, "label": prog['name'], "updates": "quiet"})
    text = " ".join(c.get("text", "") for c in content if c.get("type") == "text")
    try: d = json.loads(text[text.find('{'):text.rfind('}') + 1])
    except Exception: d = {"raw": text[:300]}
    print(n, {k: d.get(k) for k in d if k not in ('from', 'to', 'note', 'dim')})
    if place:
        jobs.append({"name": n, **d}); time.sleep(1)
        (HERE / 'jobs_town.json').write_text(json.dumps(jobs, indent=1))
