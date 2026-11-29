"""Terrain scan: region files in, one JSON report and PNG renders out (world/build/TERRAIN_STUDY.md sections 2.3 and 3.1,
the "scan and render" tool of phase 0). Read-only.

    python tools/terrain/scan.py <region.mca or dir>... --out <dir> [--cache <dir>] [--renders] [--label name]

Per region: ground height, step to the four neighbours (neighbour regions are used when they are in the same run),
the step histogram per height zone, wall columns (12+ above the lowest neighbour), the top material of all land and of
steep columns (step >= 5: the largest difference to a neighbour, so wall feet count too, as in the study), the
grass-topped and rock-topped shares of steep columns and of face columns (drop >= 5: the column stands 5+ above a
neighbour, its side is exposed), canopy cover, and build counts per chunk. Columns under water and columns topped by a built block are left out of the statistics, as in the study.

Outputs: <out>/report.json (per region and total), with --renders <out>/<region>_shade.png (hillshade tinted by top
material) and <out>/<region>_step.png (step map), and with --cache <cache>/<region>.npz (columns for mask.py and
reskin.py: h, top, above1, above2, wet, canopy, built, inhabited, names).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402

ZONES = [("y62_80", 62, 80), ("y80_120", 80, 120), ("y120_up", 120, 9999)]
BINS = [(0, 0), (1, 1), (2, 2), (3, 4), (5, 8), (9, 16), (17, 32), (33, 9999)]
BIN_NAMES = ["0", "1", "2", "3-4", "5-8", "9-16", "17-32", "33+"]
ROCKY = ("stone", "andesite", "diorite", "granite", "tuff", "deepslate", "calcite", "gravel", "terracotta", "cobble",
         "basalt", "blackstone", "dripstone", "sandstone")
GRASSY = ("grass_block",)
COLOURS = {  # rough map colours for the material tint
    "grass_block": (96, 150, 60), "dirt": (134, 96, 67), "coarse_dirt": (119, 85, 59), "podzol": (91, 63, 24),
    "stone": (125, 125, 125), "andesite": (136, 136, 137), "diorite": (188, 188, 188), "granite": (149, 103, 85),
    "tuff": (108, 109, 102), "deepslate": (80, 80, 82), "calcite": (223, 224, 220), "gravel": (131, 127, 126),
    "sand": (219, 207, 163), "red_sand": (190, 102, 33), "snow_block": (249, 254, 254), "gray_terracotta": (57, 42, 35),
    "light_gray_terracotta": (135, 107, 98), "terracotta": (152, 94, 67), "moss_block": (89, 109, 45),
    "mycelium": (111, 98, 101), "clay": (160, 166, 179), "mud": (60, 57, 61), "sandstone": (216, 203, 155),
}


def neighbours_min_max(H):
    """per column: lowest and highest of the four neighbour heights (missing neighbours = the column itself)"""
    Hp = np.pad(H.astype(np.int32), 1, mode="edge")
    nb = np.stack([Hp[:-2, 1:-1], Hp[2:, 1:-1], Hp[1:-1, :-2], Hp[1:-1, 2:]])
    me = H.astype(np.int32)
    nb = np.where(nb <= -999, me[None], nb)
    return nb.min(axis=0), nb.max(axis=0)


def mosaic_heights(regions):
    """{(rx, rz): h} -> function giving h with a one-block halo from neighbour regions where present"""
    def with_halo(rx, rz):
        H = np.full((514, 514), -999, np.int32)
        H[1:-1, 1:-1] = regions[(rx, rz)]
        for dz in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dx, dz) == (0, 0) or (rx + dx, rz + dz) not in regions:
                    continue
                n = regions[(rx + dx, rz + dz)]
                zs = slice(1, 513) if dz == 0 else (slice(0, 1) if dz < 0 else slice(513, 514))
                xs = slice(1, 513) if dx == 0 else (slice(0, 1) if dx < 0 else slice(513, 514))
                nzs = slice(0, 512) if dz == 0 else (slice(511, 512) if dz < 0 else slice(0, 1))
                nxs = slice(0, 512) if dx == 0 else (slice(511, 512) if dx < 0 else slice(0, 1))
                H[zs, xs] = n[nzs, nxs]
        return H
    return with_halo


def step_maps(Hh):
    """Hh with halo [514, 514] -> (step = max |dh| to 4 neighbours, drop = h - lowest neighbour) on [512, 512]"""
    me = Hh[1:-1, 1:-1]
    nb = np.stack([Hh[:-2, 1:-1], Hh[2:, 1:-1], Hh[1:-1, :-2], Hh[1:-1, 2:]])
    nb = np.where(nb <= -999, me[None], nb)
    step = np.abs(nb - me[None]).max(axis=0)
    drop = me - nb.min(axis=0)
    rise = nb.max(axis=0) - me
    return step, drop, rise


def stats(r, names, step, drop):
    tops = np.array(names + [""], dtype=object)[np.minimum(r["top"], len(names))]
    short = np.vectorize(tlib.short, otypes=[object])(tops)
    built_top = np.vectorize(lambda n: bool(n) and tlib.is_built(n), otypes=[bool])(tops)
    land = (r["h"] > -999) & ~r["wet"] & ~built_top
    H = r["h"].astype(np.int32)
    out = {"land_columns": int(land.sum()), "chunks_loaded": int(r["loaded"].sum())}
    if not land.any():
        return out
    zones = {}
    for zn, lo, hi in ZONES:
        m = land & (H >= lo) & (H < hi)
        n = int(m.sum())
        hist = [round(float(((step >= a) & (step <= b) & m).sum()) / n * 100, 2) if n else 0 for a, b in BINS]
        zones[zn] = {"share_of_land_pct": round(n / land.sum() * 100, 1), "step_hist_pct": dict(zip(BIN_NAMES, hist))}
    out["zones"] = zones
    steep = land & (step >= 5)
    walls = land & (drop >= 12)
    out["steep_columns"] = int(steep.sum())
    out["wall_columns"] = int(walls.sum())

    def shares(mask, k=10):
        u, c = np.unique(short[mask], return_counts=True)
        o = np.argsort(-c)[:k]
        return {str(u[i]): round(float(c[i]) / mask.sum() * 100, 1) for i in o} if mask.any() else {}
    out["top_all_pct"] = shares(land)
    out["top_steep_pct"] = shares(steep)
    is_rock = np.vectorize(lambda s: any(t in s for t in ROCKY), otypes=[bool])(short)
    out["steep_grass_pct"] = round(float((steep & (short == "grass_block")).sum()) / max(1, steep.sum()) * 100, 1)
    out["steep_rock_pct"] = round(float((steep & is_rock).sum()) / max(1, steep.sum()) * 100, 1)
    face = land & (drop >= 5)          # the column itself stands 5+ above a neighbour (its side is exposed)
    out["face_columns"] = int(face.sum())
    out["face_grass_pct"] = round(float((face & (short == "grass_block")).sum()) / max(1, face.sum()) * 100, 1)
    out["face_rock_pct"] = round(float((face & is_rock).sum()) / max(1, face.sum()) * 100, 1)
    st3 = land & (step >= 3)
    out["steep3_columns"] = int(st3.sum())
    out["steep3_grass_pct"] = round(float((st3 & (short == "grass_block")).sum()) / max(1, st3.sum()) * 100, 1)
    out["canopy_pct"] = round(float((r["canopy"] & land).sum()) / land.sum() * 100, 1)
    out["height_p50_p90_max"] = [int(np.percentile(H[land], 50)), int(np.percentile(H[land], 90)), int(H[land].max())]
    out["built_chunks"] = int((r["built"] > 0).sum())
    out["inhabited_chunks"] = int((r["inhabited"] > 0).sum())
    return out


def render(r, names, step, path_shade, path_step):
    from PIL import Image
    H = r["h"].astype(np.float64)
    H[H <= -999] = np.nan
    gz, gx = np.gradient(np.nan_to_num(H, nan=np.nanmin(H) if np.isfinite(np.nanmin(H)) else 0))
    light = np.clip(0.55 + (-gx - gz) * 0.18, 0.15, 1.0)
    tops = [tlib.short(n) for n in names] + [""]
    lut = np.array([COLOURS.get(t, (150, 150, 120) if t else (0, 0, 0)) for t in tops], np.float64)
    col = lut[np.minimum(r["top"], len(names))]
    col[r["wet"]] = (50, 90, 170)
    img = np.clip(col * light[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(img).save(path_shade)
    s = np.clip(step, 0, 32).astype(np.float64)
    pal = np.zeros((512, 512, 3), np.uint8)
    pal[..., 0] = np.clip(s * 16, 0, 255)
    pal[..., 1] = np.clip(255 - np.abs(s - 8) * 24, 0, 255) * (s > 2)
    pal[..., 2] = np.clip(255 - s * 40, 0, 255) * (s <= 2)
    Image.fromarray(pal).save(path_step)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache")
    ap.add_argument("--renders", action="store_true")
    ap.add_argument("--label", default="")
    a = ap.parse_args(argv)
    files = []
    for p in a.inputs:
        p = Path(p)
        files += sorted(p.glob("r.*.mca")) if p.is_dir() else [p]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(a.cache) if a.cache else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    names = tlib.Names()
    data = {}
    for f in files:
        r = tlib.read_region(f, names)
        data[(r["rx"], r["rz"])] = r
        print(f"read {f.name}: {int(r['loaded'].sum())} chunks", flush=True)
    halo = mosaic_heights({k: v["h"] for k, v in data.items()})
    report = {"label": a.label, "regions": {}}
    tot = {"land": 0, "steep": 0, "steep_grass": 0, "steep_rock": 0, "walls": 0, "face": 0, "face_grass": 0,
           "face_rock": 0}
    for (rx, rz), r in sorted(data.items()):
        step, drop, rise = step_maps(halo(rx, rz))
        key = f"r.{rx}.{rz}"
        st = stats(r, names.names, step, drop)
        report["regions"][key] = st
        if st.get("land_columns"):
            tot["land"] += st["land_columns"]
            tot["steep"] += st["steep_columns"]
            tot["steep_grass"] += st["steep_columns"] * st["steep_grass_pct"] / 100
            tot["steep_rock"] += st["steep_columns"] * st["steep_rock_pct"] / 100
            tot["walls"] += st["wall_columns"]
            tot["face"] += st["face_columns"]
            tot["face_grass"] += st["face_columns"] * st["face_grass_pct"] / 100
            tot["face_rock"] += st["face_columns"] * st["face_rock_pct"] / 100
        if a.renders:
            render(r, names.names, step, out / f"{key}_shade.png", out / f"{key}_step.png")
        if cache:
            np.savez_compressed(cache / f"{key}.npz", h=r["h"], top=r["top"], above1=r["above1"], above2=r["above2"],
                                wet=r["wet"], canopy=r["canopy"], built=r["built"], inhabited=r["inhabited"],
                                loaded=r["loaded"], names=np.array(names.names), rx=rx, rz=rz)
    report["total"] = {"land_columns": tot["land"], "steep_columns": tot["steep"], "wall_columns": tot["walls"],
                       "steep_grass_pct": round(tot["steep_grass"] / max(1, tot["steep"]) * 100, 1),
                       "steep_rock_pct": round(tot["steep_rock"] / max(1, tot["steep"]) * 100, 1),
                       "face_columns": tot["face"],
                       "face_grass_pct": round(tot["face_grass"] / max(1, tot["face"]) * 100, 1),
                       "face_rock_pct": round(tot["face_rock"] / max(1, tot["face"]) * 100, 1)}
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["total"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
