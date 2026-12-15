"""Phase 3 on a generated world: give untouched lowland the new relief of the design raster (TERRAIN_STUDY.md 5(c), 8;
world/build/programs/source_sync/terrain_phase23.py) without deleting chunks or stopping the server.

Every chunk of the design box exists on live, so a raster fix reaches players only through regeneration. Deleting and
regenerating chunks needs a stopped server; this tool does the equivalent in place, column by column: the live column
is shifted up or down by the raster delta (new height.png minus the old one, bilinear per block), from 6 blocks under
its ground to the top of what stands on it (trees, plants, snow), so the ground, its soil layers, its trees and its
vegetation move together and caves, ores and everything deeper stay. Up: stone is inserted 6 blocks down. Down: 6
blocks down are removed and the column above sinks.

Pinned (delta 0, blended over 32 blocks): every HARD pixel of the protection mask, every chunk a player has been in
(InhabitedTime > 0) or with a built block, every column with water or lava in its slab or within 3 blocks of surface
water, every column with a mod or built block in its slab (blended over 8 blocks). A tile that is not fully outside the
mask is refused unless --allow-partial.

    python tools/terrain/regen.py plan <x1> <z1> <x2> <z2> --src <dir of .mca> --old <old height.png> --out <plan dir>
    python tools/terrain/sculpt.py live <plan dir> --tag p3<tile>          # live: pieces + undo
    python tools/terrain/reskin.py local <plan dir>                        # local own-world server, build bridge
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import reskin  # noqa: E402
import sculpt  # noqa: E402
from mask import HARD, load as load_mask  # noqa: E402

K = 6          # the shift starts this many blocks under the ground
UP = 40        # and reaches this far over it (trees)
BLEND, BLEND_BAD = 32, 8


def raster_delta(old_png, x1, z1, x2, z2):
    """new height.png minus old, bilinear per block on the box -> float [z, x]"""
    sys.path.insert(0, str(tlib.ROOT / "tools" / "world"))
    import pngcodec
    w, h, d, _ = pngcodec.read_png(old_png)
    old = np.array(d, np.float64).reshape(h, w) / 16
    new = tlib.raster("height.png")[0].astype(np.float64) / 16
    D = new - old
    X, Z = np.meshgrid(np.arange(x1, x2 + 1), np.arange(z1, z2 + 1))
    fx, fz = (X - tlib.X0) / tlib.PX - 0.5, (Z - tlib.Z0) / tlib.PX - 0.5
    i0, j0 = np.floor(fx).astype(int), np.floor(fz).astype(int)
    tx, tz = fx - i0, fz - j0
    g = lambda j, i: D[np.clip(j, 0, h - 1), np.clip(i, 0, w - 1)]
    return (g(j0, i0) * (1 - tx) * (1 - tz) + g(j0, i0 + 1) * tx * (1 - tz) + g(j0 + 1, i0) * (1 - tx) * tz
            + g(j0 + 1, i0 + 1) * tx * tz)


def blend_weight(pinned, r):
    """0 on pinned columns, smoothstep to 1 at r blocks (chessboard distance)"""
    d = np.full(pinned.shape, r, np.float64)
    cur = pinned.copy()
    d[cur] = 0
    for k in range(1, r):          # alternate square and cross steps: an octagon, close to a disc
        if k % 2:
            p = np.pad(cur, 1)
            cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        else:
            cur = sculpt.minmax_filter(cur.astype(np.uint8), 1, np.max) > 0
        d[cur & (d == r)] = k
    t = d / r
    return t * t * (3 - 2 * t)


def bad_columns(area):
    """columns whose slab holds water, lava, a built block or a mod block -> bool [z, x]"""
    bad = np.zeros(area.h.shape, bool)
    for (rx, rz), f in sorted(area.files.items()):
        names = tlib.Names()
        for c in tlib.iter_chunks(f):
            cx0, cz0 = c["xPos"] * 16 - area.x0, c["zPos"] * 16 - area.z0
            if cx0 + 15 < 0 or cz0 + 15 < 0 or cx0 >= area.h.shape[1] or cz0 >= area.h.shape[0]:
                continue
            vol = tlib.chunk_volume(c, names)
            if vol is None:
                continue
            nm = names.names
            badlut = names.lut(lambda n: tlib.short(n) in ("water", "lava", "bubble_column") or tlib.is_built(n)
                               or tlib.foreign(n), bool)
            for bz in range(16):
                for bx in range(16):
                    gz, gx = cz0 + bz, cx0 + bx
                    if not (0 <= gz < area.h.shape[0] and 0 <= gx < area.h.shape[1]):
                        continue
                    h = int(area.h[gz, gx])
                    if h <= -999:
                        bad[gz, gx] = True
                        continue
                    lo, hi = h - K - tlib.YMIN, min(h + UP, tlib.YMAX - 1) - tlib.YMIN
                    bad[gz, gx] = bool(badlut[vol[lo:hi + 1, bz, bx]].any())
    return bad


def plan_cells(area, d):
    """column shifts -> {region: (edits, before, stats)}"""
    out = {}
    for (rx, rz), f in sorted(area.files.items()):
        names = tlib.Names()
        edits, before = {}, {}
        st = {"up": 0, "down": 0, "cells": 0}
        for c in tlib.iter_chunks(f):
            cx0, cz0 = c["xPos"] * 16 - area.x0, c["zPos"] * 16 - area.z0
            if cx0 + 15 < 0 or cz0 + 15 < 0 or cx0 >= d.shape[1] or cz0 >= d.shape[0]:
                continue
            sub = d[max(cz0, 0):cz0 + 16, max(cx0, 0):cx0 + 16]
            if not sub.any():
                continue
            vol = tlib.chunk_volume(c, names, with_props=True)
            if vol is None:
                continue
            nm = names.names
            air = names.id("minecraft:air")
            stone = "minecraft:stone"
            for bz in range(16):
                for bx in range(16):
                    gz, gx = cz0 + bz, cx0 + bx
                    if not (0 <= gz < d.shape[0] and 0 <= gx < d.shape[1]) or d[gz, gx] == 0:
                        continue
                    s = int(d[gz, gx])
                    h = int(area.h[gz, gx])
                    y0, y1 = h - K, min(h + UP, tlib.YMAX - 1 - max(s, 0))
                    col = vol[:, bz, bx]
                    wx, wz = gx + area.x0, gz + area.z0
                    for y in range(y0, y1 + max(s, 0) + 1):
                        src = y - s
                        if s > 0 and y < y0 + s:
                            new = stone
                        elif src > y1:
                            new = "minecraft:air"
                        else:
                            new = nm[col[src - tlib.YMIN]]
                        old = nm[col[y - tlib.YMIN]]
                        if new != old:
                            edits[(int(wx), y, int(wz))] = new
                            before[(int(wx), y, int(wz))] = old
                    st["up" if s > 0 else "down"] += 1
        st["cells"] = len(edits)
        if edits:
            out[(rx, rz)] = (edits, before, st)
    return out


def tile_stats(H, sel):
    """relief per 144 blocks (median of max - min over 144 x 144 windows, 72-block stride), foothill share, steps"""
    out = {"columns": int(sel.sum())}
    h = H[sel]
    out["below_80_pct"] = round(float((h < 80).mean()) * 100, 1)
    out["y80_120_pct"] = round(float(((h >= 80) & (h < 120)).mean()) * 100, 1)
    # the study's method (2.1): heights reduced to the 16-block median, then max - min in 9 x 9 cells (144 blocks)
    l16, w16 = H.shape[0] // 16, H.shape[1] // 16
    Hm = np.where(sel, H, np.nan)[:l16 * 16, :w16 * 16].reshape(l16, 16, w16, 16).transpose(0, 2, 1, 3)
    med = np.nanmedian(Hm.reshape(l16, w16, 256), axis=2)
    rel = [float(np.nanmax(med[j:j + 9, i:i + 9]) - np.nanmin(med[j:j + 9, i:i + 9]))
           for j in range(0, l16 - 8, 2) for i in range(0, w16 - 8, 2) if np.isfinite(med[j:j + 9, i:i + 9]).all()]
    out["relief_144_median"] = round(float(np.median(rel)), 1) if rel else None
    gz, gx = np.gradient(np.nan_to_num(med, nan=np.nanmean(med)) / 16.0)
    out["slope16_median"] = round(float(np.median(np.hypot(gx, gz))), 3)
    P = np.pad(H, 1, mode="edge")
    nb = np.stack([P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]])
    step = np.abs(nb - H[None]).max(axis=0)[sel]
    out["step_hist_pct"] = {k: round(float(v) * 100, 2) for k, v in
                            (("0", (step == 0).mean()), ("1", (step == 1).mean()), ("2", (step == 2).mean()),
                             ("3-4", ((step >= 3) & (step <= 4)).mean()), ("5+", (step >= 5).mean()))}
    out["walls_12"] = int(((H - nb.min(axis=0))[sel] >= 12).sum())
    return out


def cmd_plan(a):
    x1, z1, x2, z2 = a.box
    _, mask_at = load_mask(a.mask)
    area = sculpt.Area(x1, z1, x2, z2, a.src)
    X, Z = area.xz()
    hard = (mask_at(X, Z) & HARD) > 0
    if hard.any() and not a.allow_partial:
        raise SystemExit(f"tile has {int(hard.sum())} protected columns: not fully outside the mask")
    visited = (area.inhabited > 0) | area.built
    if visited.any() and not a.allow_partial:
        raise SystemExit(f"tile has {int(visited.sum() // 256)} chunks with players or builds")
    wet = sculpt.minmax_filter(area.wet.astype(np.uint8), 3, np.max) > 0
    delta = raster_delta(a.old, x1, z1, x2, z2)
    # pinned edges: the tile border itself, so the shift fades to 0 at the neighbours (seamless by construction)
    border = np.zeros(area.h.shape, bool)
    border[0, :] = border[-1, :] = border[:, 0] = border[:, -1] = True
    w = blend_weight(hard | visited | wet, BLEND)
    # the tile border: the shift starts at an uneven distance (3 to 45 blocks) and grows over another 40, so no contour
    # runs parallel to the border
    XF, ZF = X.astype(np.float64), Z.astype(np.float64)
    far = np.minimum(np.minimum(X - x1, x2 - X), np.minimum(Z - z1, z2 - Z)).astype(np.float64)
    far = far - 24 - 21 * sculpt.vnoise(XF, ZF, 38.0, 71) - 6 * sculpt.vnoise(XF, ZF, 13.0, 72)
    t = np.clip(far / 40.0, 0, 1)
    w = w * t * t * (3 - 2 * t)
    w[border] = 0
    bad = bad_columns(area)
    w = np.minimum(w, blend_weight(bad, BLEND_BAD))
    d = np.round(delta * w).astype(np.int32)
    d[bad | (area.h <= -999)] = 0
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    plans = plan_cells(area, d)
    total = {}
    for (rx, rz), (edits, bef, st) in plans.items():
        reskin.save_plan(out, f"r.{rx}.{rz}", edits, bef, st)
        for k, v in st.items():
            total[k] = total.get(k, 0) + v
    land = (area.h > -999) & ~area.wet
    H0 = area.h.astype(np.int32)
    H1 = H0 + d
    sim = sculpt.Area.__new__(sculpt.Area)
    sim.__dict__.update(area.__dict__)
    sim.h = H1
    sculpt.render(area, out / "before.png")
    sculpt.render(sim, out / "after_planned.png")
    edge = np.zeros_like(land)
    edge[:2, :] = edge[-2:, :] = edge[:, :2] = edge[:, -2:] = True
    doc = {"box": a.box, "cells": total, "shift_p5_p50_p95": np.percentile(d[land], [5, 50, 95]).tolist(),
           "shift_max_abs": int(np.abs(d).max()), "bad_columns": int(bad.sum()), "visited_chunks": int(visited.sum() // 256),
           "edge_shift_max": int(np.abs(d[edge]).max()),
           "before": tile_stats(H0, land), "planned": tile_stats(H1, land)}
    np.savez_compressed(out / "shift.npz", d=d, x0=x1, z0=z1)
    (out / "plan.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("box", nargs=4, type=int)
    p.add_argument("--src", required=True)
    p.add_argument("--old", required=True, help="height.png before terrain_phase23 (git show <ref>:pack/config/...)")
    p.add_argument("--out", required=True)
    p.add_argument("--mask")
    p.add_argument("--allow-partial", action="store_true")
    a = ap.parse_args(argv)
    cmd_plan(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
