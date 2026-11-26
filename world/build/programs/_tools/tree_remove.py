"""tree_remove.py out.json x1 y1 z1 x2 y2 z2 : program clearing only natural (non-persistent) leaves and oak/birch logs in the box"""
import json, sys
sys.path.insert(0, r"C:\ttl\r2-src\tools\forge"); sys.path.insert(1, r"C:\ttl\r2-src\tools")
import client
out = sys.argv[1]; x1, y1, z1, x2, y2, z2 = map(int, sys.argv[2:8])
d = client.Bridge().get("region", dim="minecraft:overworld", x1=x1, y1=y1, z1=z1, x2=x2, y2=y2, z2=z2, mode="blocks")
bp = client.decode_blocks(d, "t"); ox, oy, oz = d["origin"]
ops = []
for (x, y, z), v in bp.blocks.items():
    n = v.split("[")[0]
    if (n.endswith("_leaves") and "persistent=true" not in v) or n in ("minecraft:oak_log", "minecraft:birch_log"):
        ops.append({"op": "clear", "from": [x + ox - x1, y + oy - y1, z + oz - z1], "to": [x + ox - x1, y + oy - y1, z + oz - z1]})
json.dump({"name": "tree_remove", "size": [x2 - x1 + 1, y2 - y1 + 1, z2 - z1 + 1], "ops": ops}, open(out, "w"))
print(len(ops), "cells", [x1, y1, z1])
