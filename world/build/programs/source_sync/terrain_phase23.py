"""Source sync, package terrain_phase23 (terrain phases 2 and 3, world/build/TERRAIN_STUDY.md 5(b), 8; owner Yasuke
08/12/2026: "go fix everything and also regen everything in the world that might be good"). Run from the repo root:

    python world/build/programs/source_sync/terrain_phase23.py [--check]

Standalone (apply.py's chain needs local-only inputs); deterministic and idempotent. Three steps, in this order:

  1. captures   height.png <- the live terrain after the phase 2 sculpt and the builds agent's Sacred Mountain fixes
                (world/build/terrain/captures/*.png, tools/terrain/capture.py: 4 x 4 means of the live first-air height),
                blended into the raster over a 20-block (5-pixel) feather, never on designed water, roads
                or site plates; rugged.png 0.1 (flat class: the generator
                hugs the captured surface) on every captured pixel. Absolute values: a re-run writes the same bytes.
                A capture with a lake (<name>_water.png, the Great Holy Mountain tarn of 22/12/2026) also writes
                water.png: inside it designed water is no reason to keep the old level.
  2. relief     lowland (design H < 110, land) gets rolling relief and a foothill apron (study G1, G3; 2.1: R2's
                lowland has a median local relief of 3.4 blocks per 144 against 12 on the old map, and a foothill
                band of 6.7 % against 35.7 %):
                  rolling  8 n(320) + 10 n(110) + 2.5 n(45) blocks, plus 4 (value noise, fixed seed)
                  apron    40 (1 - d / 400)^1.6 blocks within 400 blocks of ground at H >= 110, scaled down to 0
                           between H 80 and 110 (the mountain's own slope stays)
                pinned (no change), with a 64-block smoothstep blend round them: designed water, roads and road
                corridors, site plates and exclusions, carve cavities, every HARD pixel of the protection mask
                (receipts, roads, water, claims, builds, carve, keep: world/build/terrain/protect_mask.png) and every
                captured pixel. Never below min(H, 65) (no new sea), never more than 8 below H.
                Every run starts from the rasters of BASE_REF (git) and writes captures + relief again, so more
                captures can be added later; it stops if height.png / rugged.png are neither BASE_REF's nor its own
                last result (index.json source_sync.terrain_phase23 hashes).
  3. factor     index.json files.rugged.factor: alpine 1.5 -> 3 (rugged 0.8 and 1.0), hills 3 -> 3.5 (0.6): the 3-D
                noise no longer throws tens of blocks of blobs and walls on top of the designed peaks (study G9).
                Only new chunks see it (a reset or a pinned-tile regeneration).
  4. biomes     biome.png follows the new heights by the rules F1 already set (f1.py E3/E5/E6): Eurazania's savanna at
                H >= 90 is savanna_plateau, land of Laura's massif box at H >= 200 is stony_peaks.
The live world gets the relief through tools/terrain/regen.py (column shift by the raster delta, pieces with undo).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
W = ROOT / "pack" / "config" / "ttl" / "world"
CAP = ROOT / "world" / "build" / "terrain" / "captures"
MASK = ROOT / "world" / "build" / "terrain" / "protect_mask.png"
sys.path.insert(0, str(ROOT / "tools" / "world"))
import pngcodec  # noqa: E402

X0, Z0, PX = -7680, -6144, 4
HARD = 1 | 4 | 8 | 16 | 32 | 64 | 128
FEATHER = 5            # pixels (20 blocks)
BLEND = 16             # pixels (64 blocks) round pinned ground
APRON, APRON_R = 40.0, 100   # blocks, pixels (400 blocks)
FACTOR = [[0.0, 8.0], [0.1, 8.0], [0.3, 5.0], [0.6, 3.5], [0.8, 3.0], [1.0, 3.0]]
SEED = 2323
BASE_REF = "617b4bf1"     # main when the package was written: the rasters every run starts from
NOTE_KEY = "terrain_phase23"


def read(name, dtype=np.int64):
    w, h, d, pal = pngcodec.read_png(W / name)
    return np.array(d, dtype=dtype).reshape(h, w)


def write16(name, a):
    pngcodec.write_png(W / name, a.shape[1], a.shape[0], a.astype(np.int64).ravel().tolist(), 16)


def write8(name, a):
    pngcodec.write_png(W / name, a.shape[1], a.shape[0], a.astype(np.uint8).ravel().tolist())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def grow(m, n):
    """distance in pixels (chessboard) from True cells, capped at n"""
    d = np.full(m.shape, n, np.int32)
    cur = m.copy()
    d[cur] = 0
    for k in range(1, n):
        p = np.pad(cur, 1)
        cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        d[cur & (d == n)] = k
    return d


def vnoise(X, Z, scale, seed):
    fx, fz = X / scale, Z / scale
    ix, iz = np.floor(fx).astype(np.int64), np.floor(fz).astype(np.int64)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)

    def h(a, b):
        v = (a * 73856093) ^ (b * 19349663) ^ (seed * 83492791)
        v = (v ^ (v >> 13)) * 1274126177
        v = v ^ (v >> 16)
        return (v & 0xFFFFFF).astype(np.float64) / float(0xFFFFFF)
    return (h(ix, iz) * (1 - tx) * (1 - tz) + h(ix + 1, iz) * tx * (1 - tz) + h(ix, iz + 1) * (1 - tx) * tz
            + h(ix + 1, iz + 1) * tx * tz) * 2 - 1


# ---------------------------------------------------------------- step 1
def lakes(log):
    """water.png from BASE_REF with the lakes of the captures -> (array, pixels a lake capture decides)"""
    from PIL import Image
    A = git_raster("water.png")
    own = np.zeros(A.shape, bool)
    fixed = (read("road.png") > 0) | (read("sites.png") > 0)
    for f in sorted(CAP.glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        if not m.get("water"):
            continue
        c = np.array(Image.open(CAP / (m["name"] + "_water.png"))).astype(np.int64)
        s = np.s_[m["j0"]:m["j0"] + c.shape[0], m["i0"]:m["i0"] + c.shape[1]]
        have = (c > 0) & ~fixed[s] & ~((A[s] == 0) & (c == 63 + 64))          # sea columns at the edge stay as designed
        was = int(((A[s] > 0) & have).sum())
        A[s] = np.where(have, np.where(c == 1, 0, c), A[s])
        own[s] |= have
        log.append(f"water.png, {m['name']}: {was} px of water before, {int(((A[s] > 0) & have).sum())} now")
    return A, own


def captures(H, R, log, own):
    from PIL import Image
    captured = np.zeros(H.shape, bool)
    # designed water, road surfaces and site plates keep their designed level whatever a capture's margin covers
    fixed = ((read("water.png") > 0) & ~own) | (read("road.png") > 0) | (read("sites.png") > 0)
    for meta_f in sorted(CAP.glob("*.json")):
        meta = json.loads(meta_f.read_text(encoding="utf-8"))
        c = np.array(Image.open(CAP / (meta["name"] + ".png"))).astype(np.int64)
        j0, i0 = meta["j0"], meta["i0"]
        have = c > 0
        have &= ~fixed[j0:j0 + c.shape[0], i0:i0 + c.shape[1]]
        # feather: weight 1 inside, falling to 0 over FEATHER pixels towards the crop's uncaptured pixels
        dist = grow(~have, FEATHER + 1)
        wgt = np.clip(dist / float(FEATHER), 0, 1)
        sub = H[j0:j0 + c.shape[0], i0:i0 + c.shape[1]]
        new = np.where(have, np.round(sub + (c - sub) * wgt), sub)
        H[j0:j0 + c.shape[0], i0:i0 + c.shape[1]] = new
        R[j0:j0 + c.shape[0], i0:i0 + c.shape[1]][have] = round(0.1 * 255)
        captured[j0:j0 + c.shape[0], i0:i0 + c.shape[1]] |= have
        log.append(f"capture {meta['name']}: {int(have.sum())} px (feather {FEATHER * PX} blocks)")
    return captured


# ---------------------------------------------------------------- step 2
def relief_delta(H, captured):
    """-> delta in blocks (float) for the whole raster"""
    from PIL import Image
    Hb = H / 16.0 - 64
    water = read("water.png") > 0
    road = read("road.png") > 0
    excl = read("exclude.png") > 0
    sites = read("sites.png") > 0
    mask = np.array(Image.open(MASK)).astype(np.int64)
    land = (Hb >= 63) & ~water
    pinned = water | road | excl | sites | ((mask & HARD) > 0) | captured | ~land
    d = grow(pinned, BLEND + 1).astype(np.float64)
    t = np.clip(d / BLEND, 0, 1)
    w = t * t * (3 - 2 * t)
    J, I = np.mgrid[0:H.shape[0], 0:H.shape[1]]
    X, Z = X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX
    roll = 8 * vnoise(X, Z, 320.0, SEED) + 10 * vnoise(X, Z, 110.0, SEED + 1) + 2.5 * vnoise(X, Z, 45.0, SEED + 2) + 4
    # ground that is already steep in the design keeps its shape: the relief fades out where the raster slope (largest
    # step in a 5 x 5 pixel window, blocks per block) goes from 0.25 to 0.75, blurred over 9 pixels
    g = np.maximum(np.abs(np.diff(Hb, axis=0, append=Hb[-1:])), np.abs(np.diff(Hb, axis=1, append=Hb[:, -1:]))) / PX
    g[~land] = 0
    for _ in range(2):
        p = np.pad(g, 1, mode="edge")
        g = np.max([p[a:a + g.shape[0], b:b + g.shape[1]] for a in range(3) for b in range(3)], axis=0)
    ws = np.clip((0.75 - g) / 0.5, 0, 1)
    c = np.cumsum(np.cumsum(np.pad(ws, ((5, 4), (5, 4)), mode="edge"), 0), 1)
    w = w * np.clip((c[9:, 9:] - c[:-9, 9:] - c[9:, :-9] + c[:-9, :-9]) / 81.0, 0, 1)
    mtn = land & (Hb >= 110)
    dm = grow(mtn, APRON_R + 1).astype(np.float64)
    apron = APRON * np.clip(1 - dm / APRON_R, 0, 1) ** 1.6
    scale = np.clip((110 - Hb) / 30.0, 0, 1)          # 1 below H 80, 0 at H 110
    delta = (roll * (Hb < 110) + apron) * scale * w
    new = Hb + delta
    new = np.maximum(new, np.minimum(Hb, 65.0))
    new = np.maximum(new, Hb - 8)
    return np.where(land & ~pinned, new - Hb, 0.0)


def stats(Hb, land, sel):
    """study 2.1 numbers on the 16-block median grid: lowland share, foothill share, local relief per 144 blocks"""
    m = land & sel
    out = {"land_px": int(m.sum())}
    if not m.any():
        return out
    h = Hb[m]
    out["below_80_pct"] = round(float((h < 80).mean()) * 100, 1)
    out["y80_120_pct"] = round(float(((h >= 80) & (h < 120)).mean()) * 100, 1)
    # local relief: max - min in 36 x 36 pixel windows (144 blocks), median over windows that are 90 % selected land
    rel = []
    for j in range(0, Hb.shape[0] - 36, 18):
        for i in range(0, Hb.shape[1] - 36, 18):
            mm = m[j:j + 36, i:i + 36]
            if mm.mean() >= 0.9:
                v = Hb[j:j + 36, i:i + 36][mm]
                rel.append(float(v.max() - v.min()))
    out["relief_144_median"] = round(float(np.median(rel)), 1) if rel else None
    return out


def biomes(Hb, index, log):
    """step 4: from BASE_REF's biome.png -> the array to write"""
    B = git_raster("biome.png")
    names = index["files"]["biome"]["biomes"]
    water = read("water.png") > 0
    J, I = np.mgrid[0:B.shape[0], 0:B.shape[1]]
    X, Z = X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX
    inside = lambda x1, z1, x2, z2: (X >= x1) & (X <= x2) & (Z >= z1) & (Z <= z2)
    a = inside(380, 830, 1260, 1410) & (B == names.index("minecraft:savanna")) & (Hb >= 90)
    b = inside(1180, 820, 1660, 1090) & (Hb >= 200) & ~water & (B != names.index("minecraft:stony_peaks"))
    B[a] = names.index("minecraft:savanna_plateau")
    B[b] = names.index("minecraft:stony_peaks")
    dry = inside(3230, -1470, 3720, -1030) & (B == names.index("minecraft:river")) & ~water
    B[dry & (Hb >= 172)] = names.index("minecraft:snowy_slopes")
    B[dry & (Hb < 172)] = names.index("minecraft:stony_peaks")
    log.append(f"biome.png: {int(dry.sum())} px of the old Great Holy Mountain lake are mountain: snowy_slopes / stony_peaks")
    log.append(f"biome.png: {int(a.sum())} savanna px at H >= 90 -> savanna_plateau, {int(b.sum())} px of Laura's massif "
               "at H >= 200 -> stony_peaks")
    return B


def git_raster(name):
    """a raster as it was at BASE_REF (the commit this package starts from)"""
    import subprocess
    import tempfile
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE_REF}:pack/config/ttl/world/{name}"],
                          capture_output=True, check=True).stdout
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        f.write(blob)
    w, h, d, _ = pngcodec.read_png(Path(f.name))
    Path(f.name).unlink()
    return np.array(d, dtype=np.int64).reshape(h, w)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="compute and report, write nothing")
    a = ap.parse_args(argv)
    log = []
    index = json.loads((W / "index.json").read_text(encoding="utf-8"))
    rec = index.get("source_sync", {}).get(NOTE_KEY, {})
    cur_h, cur_r = sha(W / "height.png"), sha(W / "rugged.png")
    H, R = git_raster("height.png"), git_raster("rugged.png")
    base_ok = np.array_equal(H, read("height.png")) and np.array_equal(R, read("rugged.png"))
    if not base_ok and (cur_h, cur_r) != (rec.get("result_sha"), rec.get("result_rugged_sha")):
        raise SystemExit("height.png / rugged.png are neither the BASE_REF rasters nor this package's last result: "
                         "another change landed in between; move BASE_REF to it and re-run")
    H0 = H.copy()
    A, own = lakes(log)
    if not a.check:
        write16("water.png", A)
    captured = captures(H, R, log, own)
    delta = relief_delta(H, captured)
    H = np.round(H + delta * 16).astype(np.int64)
    water = read("water.png") > 0
    Hb0, Hb1 = H0 / 16.0 - 64, H / 16.0 - 64
    land = (Hb0 >= 63) & ~water
    changed = np.abs(delta) > 0.01
    log.append(f"relief: {int(changed.sum())} px changed, delta p5/p50/p95 "
               f"{np.percentile(delta[changed], [5, 50, 95]).round(1).tolist() if changed.any() else []}")
    log.append("whole map before: " + json.dumps(stats(Hb0, land, np.ones_like(land))))
    log.append("whole map after:  " + json.dumps(stats(Hb1, land, np.ones_like(land))))
    if a.check:
        print("\n".join(log))
        return 0
    write16("height.png", H)
    write8("rugged.png", R)
    index["files"]["rugged"]["factor"] = FACTOR
    for c in index["files"]["rugged"].get("classes", []):
        if c[0] == "alpine":
            c[3] = 3.0
        if c[0] == "hills":
            c[3] = 3.5
    index.setdefault("source_sync", {})[NOTE_KEY] = {
        "what": "terrain phases 2 and 3 (08-15/12/2026): live captures of the phase 2 sculpt and the Sacred Mountain "
                "fixes, lowland relief and foothill apron, alpine factor 3: world/build/programs/source_sync/"
                "terrain_phase23.py; receipt world/build/receipts/terrain_phase23.md",
        "base_ref": BASE_REF, "result_sha": sha(W / "height.png"), "result_rugged_sha": sha(W / "rugged.png"),
        "result_water_sha": sha(W / "water.png")}
    (W / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8", newline="\n")
    pal = pngcodec.read_png(W / "biome.png")[3]
    B = biomes(H / 16.0 - 64, index, log)
    pngcodec.write_png(W / "biome.png", B.shape[1], B.shape[0], B.astype(np.uint8).ravel().tolist(), palette=pal)
    log.append("index.json: rugged factor curve " + json.dumps(FACTOR) + "; source_sync note with the hashes")
    print("\n".join(log))
    return 0


if __name__ == "__main__":
    sys.exit(main())
