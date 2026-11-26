"""Raw terrain heightmap + surface blocks of the southern_royal_road mountain pass -> hm.json."""
import json, sys
from pathlib import Path
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
import mcp_server
q = {"x1": -1110, "y1": 60, "z1": 810, "x2": -760, "y2": 260, "z2": 1160, "mode": "heightmap", "surface": sys.argv[1] if len(sys.argv) > 1 else "terrain"}
d = mcp_server._bridge().get("region", **q)
blocks = []
for c, v in d["blocks_rle"]:
    blocks.extend([v] * c)
out = {"from": d["from"], "size": d["size"], "heights": d["heights"], "blocks": blocks, "palette": d["block_palette"]}
Path(f"world/build/programs/southern_tunnel/hm_{q['surface']}.json").write_text(json.dumps(out))
print(d["from"], d["size"])
