"""python apply.py <name> [--place] [seg names...]: dry-run or place <name>_plan.json. Job ids -> <name>_jobs.json."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import mcp_server
HERE = Path('C:/ttl/r2-src/world/build/programs/trails_siss_ameld')
name = sys.argv[1]; place = '--place' in sys.argv
only = [a for a in sys.argv[2:] if not a.startswith('--')]
plan = json.loads((HERE / f'{name}_plan.json').read_text())
jf = HERE / f'{name}_jobs.json'
jobs = json.loads(jf.read_text()) if jf.exists() else []
for p in plan:
    n = p['name']
    if only and n not in only: continue
    prog = json.loads((HERE / p['file']).read_text())
    content = mcp_server.call_tool("apply_build", {"program": prog, "origin": p['origin'], "dry_run": not place, "label": n, "updates": "quiet"})
    text = " ".join(c.get("text", "") for c in content if c.get("type") == "text")
    try: d = json.loads(text[text.find('{'):text.rfind('}') + 1])
    except Exception: d = {"raw": text[:300]}
    print(n, {k: d.get(k) for k in ('id', 'cells_set', 'cells_changed', 'replaces_block_entities', 'cells_in_unloaded_chunks', 'phase')}, [l[:90] for l in d.get('lint', [])][:1])
    if place:
        jobs.append({"name": n, **{k: d.get(k) for k in ('id', 'from', 'to', 'cells')}}); time.sleep(1)
        jf.write_text(json.dumps(jobs, indent=1))
