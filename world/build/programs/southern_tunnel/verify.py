"""Walk the placed tunnel: floor solid, 2 blocks headroom on the centre line, no liquid or falling blocks in the bore."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
import mcp_server, client
HERE = Path('world/build/programs/southern_tunnel')
sys.path.insert(0, str(HERE))
import gen
cells = {}
for t0 in range(0, 433, 48):
    xs = [gen.AX - t / gen.S2 + d / gen.S2 for t in (t0, t0 + 48) for d in (-4, 4)]
    zs = [gen.AZ + t / gen.S2 + d / gen.S2 for t in (t0, t0 + 48) for d in (-4, 4)]
    q = {"x1": math.floor(min(xs)), "y1": 71, "z1": math.floor(min(zs)), "x2": math.ceil(max(xs)), "y2": 80, "z2": math.ceil(max(zs)), "mode": "blocks"}
    r = mcp_server._bridge().get("region", **q)
    bp = client.decode_blocks(r)
    for (x, y, z), s in bp.blocks.items():
        cells[(x + q["x1"], y + q["y1"], z + q["z1"])] = s
bad, liquid = [], []
for t in range(0, 433):
    x, z = round(gen.AX - t / gen.S2), round(gen.AZ + t / gen.S2)
    y0, slab = gen.floor_top(t)
    fl = cells.get((x, y0 + (1 if slab else 0), z), "?")
    head = [cells.get((x, y0 + k, z), "?") for k in ((2, 3) if slab else (1, 2))]
    if "air" in fl or any("air" not in h and "lantern" not in h for h in head):
        bad.append((t, x, z, fl, head))
for (x, y, z), s in cells.items():
    t, d = gen.td(x, z)
    if abs(d) <= 2.5 and gen.TN <= t <= gen.TS and (s.startswith("minecraft:water") or s.startswith("minecraft:lava") or s.split("[")[0] in ("minecraft:sand", "minecraft:red_sand")):
        if y > gen.floor_top(t)[0]:
            liquid.append((x, y, z, s))
print("centre-line problems:", len(bad)); [print(b) for b in bad[:15]]
print("liquid/falling in bore:", len(liquid), liquid[:10])
