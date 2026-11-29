"""Front elevation of the Dwargon face seen from the south (first non-air block per x,y), from cache/<tag>_blocks.pkl."""
import pickle, sys
from pathlib import Path
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
from jt import mcp_server  # noqa
tag = sys.argv[1]; zfront = int(sys.argv[2]) if len(sys.argv) > 2 else -1360
B = pickle.load(open(f"cache/{tag}_blocks.pkl", "rb"))
X1, X2, Y1, Y2, Z1 = 700, 860, 136, 206, -1445
S = 3
w, h = (X2 - X1 + 1) * S, (Y2 - Y1 + 1) * S
buf = bytearray([200, 225, 245, 255] * (w * h))
for x in range(X1, X2 + 1):
    for y in range(Y1, Y2 + 1):
        for z in range(zfront, Z1 - 1, -1):
            s = B.get((x, y, z), "minecraft:air")
            if s.startswith("minecraft:air") or s.startswith("minecraft:cave_air"):
                continue
            n = s.split("[")[0].split("{")[0]
            rgb = mcp_server._color(n)
            d = (zfront - z) / (zfront - Z1)
            shade = 1.0 - 0.45 * d
            rgb = tuple(int(c * shade + 200 * 0.25 * d) for c in rgb)
            for dy in range(S):
                for dx in range(S):
                    i = (((Y2 - y) * S + dy) * w + (x - X1) * S + dx) * 4
                    buf[i:i + 4] = bytes(min(255, c) for c in rgb) + b"\xff"
            break
p = Path("renders") / f"{tag}_front_z{zfront}.png"
mcp_server._write_png(p, w, h, buf); print(p)
