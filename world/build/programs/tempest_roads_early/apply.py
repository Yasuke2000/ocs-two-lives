import json,sys,time
from pathlib import Path
sys.path.insert(0,'C:/ttl/r2-src/tools/forge');sys.path.insert(1,'C:/ttl/r2-src/tools')
import mcp_server
H=Path('C:/ttl/r2-src/world/build/programs/tempest_roads_early');place='--place' in sys.argv
plan=json.loads((H/'plan.json').read_text());jobs=[]
for p in plan:
    prog=json.loads((H/p['file']).read_text())
    c=mcp_server.call_tool("apply_build",{"program":prog,"origin":p['origin'],"dry_run":not place,"label":prog['name'],"updates":"quiet"})
    t=" ".join(x.get("text","") for x in c if x.get("type")=="text")
    try:d=json.loads(t[t.find('{'):t.rfind('}')+1])
    except Exception:d={"raw":t[:200]}
    print(p['name'],d.get('cells_set') or d.get('cells'),d.get('id') or d.get('raw'),d.get('error',''))
    jobs.append({"name":p['name'],"id":d.get('id')})
    if place:
        time.sleep(0.6);(H/'jobs.json').write_text(json.dumps(jobs,indent=1))
