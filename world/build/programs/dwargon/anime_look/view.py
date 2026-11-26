"""Dwargon anime-look helpers: fetch heightmaps, oblique 'establishing shot' render from the south (own file)."""
import pickle, sys
from pathlib import Path
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
import jt  # noqa
from jt import mcp_server  # noqa

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"

def fetch(tag, x1, z1, x2, z2):
    CACHE.mkdir(exist_ok=True)
    W = jt.hm_big(x1, z1, x2, z2, surface="world")
    T = jt.hm_big(x1, z1, x2, z2, surface="terrain")
    pickle.dump((W, T), open(CACHE / f"{tag}.pkl", "wb"))
    return W, T

def load(tag):
    return pickle.load(open(CACHE / f"{tag}.pkl", "rb"))

SIDE = {"grass_block": "dirt", "snow": "stone", "snow_block": "stone", "podzol": "dirt", "mycelium": "dirt"}

def col(b):
    n = b.split("[")[0]
    short = n.split(":")[-1]
    return mcp_server._color(n), mcp_server._color("minecraft:" + SIDE.get(short, short)) if short in SIDE else mcp_server._color(n)

def oblique(path, H, BL, x1, z1, x2, z2, c=0.55, s=2, ymin=120, ymax=260, mark=None):
    """View from the south, elevated: column (x,z) top at v = (ymax-h) + c*(z-z1). Painter far->near."""
    w = (x2 - x1 + 1) * s
    hpx = int(((ymax - ymin) + c * (z2 - z1)) * s) + 2
    buf = bytearray([200, 225, 245, 255] * (w * hpx))
    for z in range(z1, z2 + 1):
        fog = 0.55 + 0.45 * (z - z1) / max(1, z2 - z1)
        for x in range(x1, x2 + 1):
            h = H.get((x, z)); b = BL.get((x, z))
            if h is None or b is None:
                continue
            top, side = col(b)
            if mark and (x, z) in mark:
                top = side = mark[(x, z)]
            vt = int(((ymax - h) + c * (z - z1)) * s)
            vb = int(((ymax - ymin) + c * (z - z1)) * s)
            hw = H.get((x - 1, z), h)
            shade = max(0.6, min(1.3, 1.0 + 0.08 * (h - hw)))
            for v in range(max(0, vt), min(hpx, vb + 1)):
                rgb = top if v < vt + s else tuple(int(k * 0.78) for k in side)
                rgb = tuple(max(0, min(255, int((k * shade) * fog + 215 * (1 - fog)))) for k in rgb)
                for dx in range(s):
                    i = (v * w + (x - x1) * s + dx) * 4
                    buf[i:i + 4] = bytes(rgb) + b"\xff"
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    mcp_server._write_png(Path(path), w, hpx, buf)
    return path

if __name__ == "__main__":
    tag = sys.argv[1]
    if sys.argv[2] == "fetch":
        x1, z1, x2, z2 = map(int, sys.argv[3:7]); fetch(tag, x1, z1, x2, z2)
    W, T = load(tag)
    xs = [k[0] for k in W[0]]; zs = [k[1] for k in W[0]]
    x1, x2, z1, z2 = min(xs), max(xs), min(zs), max(zs)
    oblique(HERE / "renders" / f"{tag}_oblique.png", W[0], W[1], x1, z1, x2, z2, ymin=60)
    jt.render_top(HERE / "renders" / f"{tag}_top.png", x1, z1, x2, z2, W[0], W[1])
    hs = [h for h in W[0].values() if h is not None]
    print(tag, "cols", len(hs), "hmin", min(hs), "hmax", max(hs))
