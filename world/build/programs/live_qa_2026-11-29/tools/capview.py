import sys
sys.path.insert(0, "C:/ttl/r2-src/tools")
import nbt
def load(path, origin):
    d = nbt.read_gzip(path)
    P = d["palette"]
    def st(e):
        n = e["Name"]; pr = e.get("Properties")
        return n + ("[" + ",".join(f"{k}={v}" for k, v in sorted(pr.items())) + "]" if pr else "")
    pal = [st(e) for e in P]
    ox, oy, oz = origin
    out = {}
    for b in d["blocks"]:
        x, y, z = b["pos"]
        out[(x + ox, y + oy, z + oz)] = pal[b["state"]]
    return out
