"""python -I fetch.py name x1 z1 x2 z2 [surface]: heightmap + surface blocks -> hm_<name>.json (load=true)."""
import json, sys
from pathlib import Path
sys.path.insert(0, 'C:/ttl/r2-src/tools/forge'); sys.path.insert(1, 'C:/ttl/r2-src/tools')
import mcp_server
name, x1, z1, x2, z2 = sys.argv[1], *map(int, sys.argv[2:6])
surf = sys.argv[6] if len(sys.argv) > 6 else "terrain"
q = {"x1": x1, "y1": 40, "z1": z1, "x2": x2, "y2": 260, "z2": z2, "mode": "heightmap", "surface": surf, "load": True}
d = mcp_server._bridge().get("region", **q)
blocks = []
for c, v in d["blocks_rle"]:
    blocks.extend([v] * c)
out = {"from": d["from"], "size": d["size"], "heights": d["heights"], "blocks": blocks, "palette": d["block_palette"]}
Path(f"C:/ttl/r2-src/world/build/programs/sainte_harbour/hm_{name}.json").write_text(json.dumps(out))
print(d["from"], d["size"], [k for k in d if k not in ("heights","blocks_rle","block_palette")])
