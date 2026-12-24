"""Phase 2, item 7: Laura's needle massif thickened and backed (owner decision D4, 29/11/2026: "keep the idea, thicken
and back them"; TERRAIN_STUDY.md 8, docs/HANDOFF.md). Material only: nothing of the build is removed.

  back    a continuous rock mass behind the needle field: its top follows the local needle tops (max filter r 24,
          box blur r 16) at 70 % of their height above the palace foot (y 68), with a slow +-6 block swell; it starts
          30 to 60 blocks behind the front row (zf(x) = 1045 +- 15) and falls forward at 2:1, so the front needles stand
          free before a massif instead of in a field of separate spires
  thicken every spire thinner than 5 x 5 gets a 5 x 5 core (max filter r 2, 3 blocks lower at the rim)
  strata  filled cells are rock beds 8 blocks thick from the phase 1 bed palette (stone, andesite, tuff, gray
          terracotta, deepslate) with a 5 % speckle; gentle tops get moss and coarse dirt patches
  edges   the mass leans into the ground at the west, east and north edges of the field over 30 blocks and stays
          under the 2:1 cone over every pinned column (palace, cleft, water)
Untouched: the palace, the gate stair and the quarter (every other laura* receipt box + 8), the waterfall cleft
(x 1325..1356, z >= 1030), the lake (water), every column outside the laura_v3 needle box (1206..1478, 932..1130).

    python tools/terrain/laura.py plan --src <dir of .mca> --out <plan dir>     # plan + renders
    python tools/terrain/sculpt.py live <plan dir> --tag p2l7                   # place (pieces + undo)
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import reskin  # noqa: E402
import sculpt  # noqa: E402
from mask import receipt_boxes, load as load_mask  # noqa: E402

FIELD = (1206, 932, 1478, 1130)
AREA = (1110, 840, 1580, 1280)
FOOT, SHARE = 68, 0.70
CLEFT = (1325, 1030, 1356, 1140)
BEDS = [("minecraft:stone", 40), ("minecraft:andesite", 22), ("minecraft:tuff", 16), ("minecraft:gray_terracotta", 12),
        ("minecraft:deepslate", 10)]


def coarse_bed(x, y, z):
    warp = 4.0 * reskin._vnoise(x, z, 64.0, 21) + 2.0 * reskin._vnoise(x, z, 23.0, 22)
    k = int(math.floor((y + warp) / 8.0))
    if reskin._h(x, y, z, 77) < 0.05:
        return reskin._pick(reskin.SPECKLE, reskin._h(x, y, z, 78))
    return reskin._pick(BEDS, reskin._h(k, 31))


def fill(x, y, z, d, sN):
    if d == 0 and sN <= 1:
        u = reskin._h(x, z, 61)
        return "minecraft:moss_block" if u < 0.3 else "minecraft:coarse_dirt" if u < 0.4 else coarse_bed(x, y, z)
    if d <= max(sN, 3) + 1:
        return coarse_bed(x, y, z)
    return "minecraft:stone"


def box_filter(A, r):
    c = np.cumsum(np.cumsum(np.pad(A, ((r + 1, r), (r + 1, r)), mode="edge"), 0), 1)
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


def plan(src, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    _, mask_at = load_mask()
    area = sculpt.Area(*AREA, src)
    X, Z = area.xz()
    H = area.h.astype(np.float64)
    inf = (X >= FIELD[0]) & (X <= FIELD[2]) & (Z >= FIELD[1]) & (Z <= FIELD[3])
    # pins: everything outside the field, the other Laura boxes + 8, the cleft, water
    pinned = ~inf | area.wet | (area.h <= -999)
    others = [b for b in receipt_boxes(tlib.ROOT / "world" / "build" / "receipts")
              if b[4].startswith("laura") and b[4] != "laura_v2" and tuple(b[:4]) != FIELD]
    # laura_v2's boxes are not pins: v3 put every v2 cell of the needle zone back (laura_v3.json v2_undo_method); a
    # chunk of the field with a built block is pinned instead (fresh region data)
    pinned |= area.built
    for b in others:
        pinned |= (X >= b[0] - 8) & (X <= b[2] + 8) & (Z >= b[1] - 8) & (Z <= b[3] + 8)
    pinned |= (X >= CLEFT[0]) & (X <= CLEFT[2]) & (Z >= CLEFT[1]) & (Z <= CLEFT[3])
    wetp = np.pad(area.wet, 3, mode="edge")
    for dz in range(-3, 4):
        for dx in range(-3, 4):
            pinned |= wetp[3 + dz:3 + dz + H.shape[0], 3 + dx:3 + dx + H.shape[1]]
    free = ~pinned
    # back: 70 % of the local needle tops, behind zf(x)
    env = box_filter(sculpt.minmax_filter(H, 24, np.max), 16)
    top = FOOT + SHARE * (env - FOOT) + 6 * sculpt.vnoise(X.astype(float), Z.astype(float), 36.0, 5)
    zf = 1045 + 15 * sculpt.vnoise(X.astype(float), np.zeros_like(X, dtype=float), 40.0, 9)
    back = top - 2.0 * np.clip(Z - zf, 0, None)
    # west, east and north edges: the mass leans into the surrounding ground over 30 blocks
    ex = np.clip(np.minimum(np.minimum(X - FIELD[0], FIELD[2] - X), Z - FIELD[1]) / 30.0, 0, 1)
    ex = ex * ex * (3 - 2 * ex)
    back = np.where(inf, H + (back - H) * ex, H)
    # thicken: 5 x 5 cores
    mx = sculpt.minmax_filter(H, 2, np.max)
    op = sculpt.minmax_filter(sculpt.minmax_filter(H, 12, np.min), 12, np.max)
    core = np.where((mx - H > 6) & (mx - op > 25), mx - 3, H)      # only round a needle (25+ over the opening)
    T0 = np.maximum(H, np.maximum(back, core))
    T0 = np.where(free, T0, H).astype(np.float32)
    U = sculpt.cone_from(H.astype(np.float32), pinned, 2.0, up=True)    # 2:1 at most against a pinned column
    T = np.maximum(H, np.minimum(T0, U))
    T = np.where(free, np.floor(T + 0.5), H).astype(np.int32)
    T = np.maximum(T, area.h)                              # fill only
    plans = sculpt.plan_cells(area, T, free, *FIELD, fill_fn=fill)
    total = {}
    for (rx, rz), (edits, bef, st) in plans.items():
        reskin.save_plan(out, f"r.{rx}.{rz}", edits, bef, st)
        for k, v in st.items():
            total[k] = total.get(k, 0) + v
    sim = sculpt.Area.__new__(sculpt.Area)
    sim.__dict__.update(area.__dict__)
    sim.h = T
    sim.top = area.top.copy()
    sim.top[(T > area.h)] = "stone"
    renders(area, sim, out)
    keep = []
    doc = {"field": FIELD, "foot": FOOT, "share": SHARE, "cells": total,
           "raised_columns": int((T > area.h).sum()), "fill_cells_est": int((T - area.h)[T > area.h].sum()),
           "before": sculpt.measure(area, lambda x, z: np.zeros_like(x), FIELD, keep),
           "planned": sculpt.measure(sim, lambda x, z: np.zeros_like(x), FIELD, keep),
           "spires_before": spires(area.h, inf), "spires_planned": spires(T, inf)}
    (out / "plan.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc))


def spires(Hm, inf, rise=25):
    """needle tops: local maxima (r 3) standing 25+ above the 24-block opening, and how many are thinner than 5 x 5"""
    H = Hm.astype(np.float64)
    mx = sculpt.minmax_filter(H, 3, np.max)
    op = sculpt.minmax_filter(sculpt.minmax_filter(H, 12, np.min), 12, np.max)
    peak = inf & (H >= mx) & (H - op >= rise)
    thin = peak & (sculpt.minmax_filter(H, 2, np.min) < H - 10)
    return {"tops": int(peak.sum()), "thinner_than_5x5": int(thin.sum())}


def elevation(Hm, x1, x2, z1, z2, path, ymin=60, ymax=300):
    """the massif seen from the south (the palace side): per x and y the nearest z (from the south) whose ground reaches
    y, shaded by that distance; sky white"""
    from PIL import Image
    sub = Hm[z1:z2, x1:x2]
    l, w = sub.shape
    img = np.full((ymax - ymin, w, 3), 235, np.uint8)
    for yi, y in enumerate(range(ymax - 1, ymin - 1, -1)):
        hit = sub >= y
        anyh = hit.any(axis=0)
        first = l - 1 - np.argmax(hit[::-1], axis=0)       # nearest from the south (largest z)
        depth = (l - 1 - first) / max(1, l - 1)
        shade = (70 + 150 * depth).astype(np.uint8)
        img[yi, anyh] = np.stack([shade, shade, (shade * 0.95).astype(np.uint8)], -1)[anyh]
    Image.fromarray(img).resize((w * 2, (ymax - ymin) * 2), Image.NEAREST).save(path)


def renders(area, sim, out):
    from PIL import Image
    sculpt.render(area, out / "top_before.png", scale=1)
    sculpt.render(sim, out / "top_after.png", scale=1)
    x1, x2 = FIELD[0] - 40 - area.x0, FIELD[2] + 40 - area.x0
    z1, z2 = FIELD[1] - 60 - area.z0, FIELD[3] + 20 - area.z0
    elevation(area.h, x1, x2, z1, z2, out / "south_before.png")
    elevation(sim.h, x1, x2, z1, z2, out / "south_after.png")
    for kind in ("top", "south"):
        a, b = Image.open(out / f"{kind}_before.png"), Image.open(out / f"{kind}_after.png")
        im = Image.new("RGB", (a.width * 2 + 6, a.height), (255, 255, 255))
        im.paste(a, (0, 0))
        im.paste(b, (a.width + 6, 0))
        im.save(out / f"{kind}_compare.png")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--src", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    plan(a.src, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
