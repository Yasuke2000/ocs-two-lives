"""python chains.py dry|place|probe: one job per lamp, box = exactly the chain cells (chain[axis=y] from the log up to
under the roof). probe = dry-run a box one cell larger (incl. the log) to show the protection still refuses it."""
import json, sys, time
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import mcp_server
mode = sys.argv[1]
C = json.load(open('chain_cells.json'))
jobs = []
for c in C:
    n = c['chains']; x, y, z = c['from']
    lo = y - 1 if mode == 'probe' else y
    prog = {"name": f"rimuru_lamp_chain_{x}_{z}", "size": [1, n + (y - lo), 1],
            "ops": ([{"op": "set", "at": [0, 0, 0], "block": "minecraft:stripped_oak_log[axis=x]"}] if mode == 'probe' else [])
                   + [{"op": "fill", "from": [0, y - lo, 0], "to": [0, y - lo + n - 1, 0], "block": "minecraft:chain[axis=y]"}]}
    json.dump(prog, open(f'chain_{x}_{z}.json', 'w'))
    try:
        content = mcp_server.call_tool("apply_build", {"program": prog, "origin": [x, lo, z], "dry_run": mode != 'place',
                                                       "label": prog['name'], "updates": "quiet", "fix_shapes": False})
        t = " ".join(q.get("text", "") for q in content if q.get("type") == "text")
        d = json.loads(t[t.find('{'):t.rfind('}') + 1])
    except Exception as e:
        d = {"error": str(e)[:200]}
    print(c['lantern'], {k: d.get(k) for k in ('id', 'cells_set', 'cells_changed', 'error', 'phase') if k in d})
    if mode == 'place': jobs.append({"lantern": c['lantern'], "chains": n, "from": c['from'], "to": c['to'], "id": d.get('id')}); time.sleep(0.5)
if mode == 'place': json.dump(jobs, open('jobs.json', 'w'), indent=1)
