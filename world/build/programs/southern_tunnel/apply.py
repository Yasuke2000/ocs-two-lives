"""Dry-run or place every seg_*.json of plan.json: python -I apply.py [--place]. Job ids -> jobs.json."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
import mcp_server
HERE = Path('world/build/programs/southern_tunnel')
place = '--place' in sys.argv
plan = json.loads((HERE / 'plan.json').read_text())
jobs = []
only = [a for a in sys.argv[1:] if a.startswith('seg_')]
for p in [p for p in plan if not only or p['file'] in only]:
    prog = json.loads((HERE / p['file']).read_text())
    args = {"program": prog, "origin": p['origin'], "dry_run": not place, "label": prog['name'], "updates": "quiet"}
    content = mcp_server.call_tool("apply_build", args)
    text = " ".join(c.get("text", "") for c in content if c.get("type") == "text")
    try:
        d = json.loads(text[text.find('{'):text.rfind('}') + 1])
    except Exception:
        d = {"raw": text[:300]}
    print(p['file'], {k: d.get(k) for k in d if k not in ('from', 'to', 'note', 'dim')})
    jobs.append({"file": p['file'], **d})
    if place:
        time.sleep(1)
if place:
    (HERE / ('jobs_fix.json' if only else 'jobs.json')).write_text(json.dumps(jobs, indent=1))
