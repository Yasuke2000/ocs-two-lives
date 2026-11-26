"""fix_eurazania shared helpers: bridge, rasters, state file, job encoding. Run every script from the repo root
(C:/ttl/r2-src):  python world/build/programs/fix_eurazania/<script>.py ..."""
import os, sys, json, time, math
import numpy as np

ROOT = 'C:/ttl/r2-src'
os.chdir(ROOT)
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'tools/world')
import mcp_server  # noqa: E402
import pngcodec    # noqa: E402

HERE = 'world/build/programs/fix_eurazania/'
W_NEW = 'pack/config/ttl/world/'
W_OLD = 'world/build/sync_backup/f1/pack/config/ttl/world/'
X0, Z0, PX = -7680, -6144, 4
STATE = HERE + 'state.json'


def B():
    return mcp_server._bridge()


def wait_bridge(max_wait=1800):
    """poll until the bridge answers (never sit idle in the agent); returns health"""
    t = time.time()
    while True:
        try:
            return B().get('health')
        except Exception as e:  # noqa
            if time.time() - t > max_wait:
                raise
            time.sleep(10)


def biome_raster(base):
    idx = json.load(open(base + 'index.json', encoding='utf-8'))
    w, h, d, _ = pngcodec.read_png(base + 'biome.png')
    return np.array(d, dtype=np.int32).reshape(h, w), idx['files']['biome']['biomes']


def height_raster():
    w, h, d, _ = pngcodec.read_png(W_NEW + 'height.png')
    return np.array(d, dtype=np.float64).reshape(h, w) / 16 - 64


def px(x, z):
    return (z - Z0) // PX, (x - X0) // PX


def load_state():
    try:
        return json.load(open(STATE))
    except FileNotFoundError:
        return {}


def save_state(st):
    tmp = STATE + '.tmp'
    json.dump(st, open(tmp, 'w'), indent=0)
    os.replace(tmp, STATE)


def mark(st, key, tile, value=True):
    st.setdefault(key, {})[tile] = value
    save_state(st)


def encode(edits, label, dry=False):
    xs = [c[0] for c in edits]; ys = [c[1] for c in edits]; zs = [c[2] for c in edits]
    ox, oy, oz = int(min(xs)), int(min(ys)), int(min(zs))
    w, h, l = int(max(xs)) - ox + 1, int(max(ys)) - oy + 1, int(max(zs)) - oz + 1
    pal, idx = [], {}
    arr = np.full((h, l, w), -1, np.int32)
    for (x, y, z), b in edits.items():
        i = idx.get(b)
        if i is None:
            i = idx[b] = len(pal)
            pal.append(b)
        arr[y - oy, z - oz, x - ox] = i
    flat = arr.ravel()
    starts = np.concatenate([[0], np.flatnonzero(np.diff(flat)) + 1])
    lens = np.diff(np.concatenate([starts, [len(flat)]]))
    rle = [[int(a), int(flat[s])] for a, s in zip(lens, starts)]
    return {"dim": "minecraft:overworld", "origin": [ox, oy, oz], "size": [w, h, l], "palette": pal, "rle": rle,
            "dry_run": dry, "label": label, "updates": "quiet", "fix_shapes": False}


def post_job(edits, label, dry=False, fix_shapes=False):
    job = encode(edits, label, dry)
    job['fix_shapes'] = fix_shapes
    for k in range(60):
        try:
            res = B().post('jobs', job)
            break
        except Exception as e:  # bridge restart / reload
            if 'cannot reach' not in str(e) and 'bridge 0' not in str(e):
                raise
            wait_bridge()
    if not dry:
        while True:
            try:
                if B().get('health')['queued_jobs'] <= 6:
                    break
            except Exception:
                wait_bridge()
            time.sleep(0.5)
    return res, job


def read_blocks(x1, z1, x2, z2, y1, y2):
    """-> object array [y, z, x] of block names without properties (None = unloaded)"""
    w, l = x2 - x1 + 1, z2 - z1 + 1
    out = np.empty((y2 - y1 + 1, l, w), dtype=object)
    for ya in range(y1, y2 + 1, 64):
        yb = min(ya + 63, y2)
        d = B().get("region", dim="minecraft:overworld", x1=x1, y1=ya, z1=z1, x2=x2, y2=yb, z2=z2, mode="blocks", load="true")
        names = [p.split('[')[0] for p in d['palette']] + [None]
        pal = np.array(names, dtype=object)
        flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
        out[ya - y1:yb - y1 + 1] = pal[flat].reshape(yb - ya + 1, l, w)
    return out


def heightmap(x1, z1, x2, z2, surface='terrain'):
    """-> dict h[z,x], b[z,x] (surface block), bi[z,x] (biome at the surface)"""
    W_, L_ = x2 - x1 + 1, z2 - z1 + 1
    H = np.full((L_, W_), -9999, dtype=np.int32)
    Bk = np.empty((L_, W_), dtype=object); BI = np.empty((L_, W_), dtype=object)
    T = 512
    for tz in range(z1, z2 + 1, T):
        for tx in range(x1, x2 + 1, T):
            ex, ez = min(tx + T - 1, x2), min(tz + T - 1, z2)
            d = B().get("region", dim="minecraft:overworld", x1=tx, y1=-64, z1=tz, x2=ex, y2=320, z2=ez,
                        mode="heightmap", surface=surface, load="true")
            w, l = d["size"][0], d["size"][1]
            hs = [(-9999 if h is None else h) for h in d["heights"]]
            bl, bi = [], []
            for c, v in d["blocks_rle"]:
                bl.extend([d["block_palette"][v] if v >= 0 else None] * c)
            for c, v in d["biomes_rle"]:
                bi.extend([d["biome_palette"][v] if v >= 0 else None] * c)
            H[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(hs).reshape(l, w)
            Bk[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(bl, dtype=object).reshape(l, w)
            BI[tz - z1:tz - z1 + l, tx - x1:tx - x1 + w] = np.array(bi, dtype=object).reshape(l, w)
    return dict(h=H, b=Bk, bi=BI, x0=x1, z0=z1)


def lattice(ix, iz, seed):
    h = (np.asarray(ix).astype(np.int64) * 374761393 + np.asarray(iz).astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 65535.0


def vnoise(X, Z, scale, seed):
    u, v = np.asarray(X, float) / scale, np.asarray(Z, float) / scale
    i, j = np.floor(u), np.floor(v)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b = lattice(i, j, seed), lattice(i + 1, j, seed)
    c, d = lattice(i, j + 1, seed), lattice(i + 1, j + 1, seed)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv
