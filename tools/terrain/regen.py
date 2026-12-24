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

Open edges: by default the shift fades to 0 at the tile's own border. In a rollout of several tiles that would leave a
flat strip along every shared border, so name the neighbours that get the same treatment with --open (n e s w and the
corners ne se sw nw): the shift then runs through that border. It meets without a step because every weight is
a function of world coordinates: the pins and the fade are worked out on the tile plus MARGIN blocks round it, so
--src needs the regions of the neighbours too, in their state BEFORE any tile was placed.

Strong hills: --hills A adds hills of up to A blocks (and shallow dells) to the raster delta, for lowland where the
raster's own relief does not show.

Rolling country: --rolling A (23/12/2026) instead: long gentle hills of 10 to A blocks over several tiles, wide run-outs, no
new steps of 2; `regen.py trees` then adds groves as a separate plan, placed after the tiles.

    python tools/terrain/regen.py plan <x1> <z1> <x2> <z2> --src <dir of .mca> --old <old height.png> --out <plan dir>
                                  [--open n e ne ...] [--hills 30]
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
MARGIN = 112   # blocks read round the tile: more than any blend or fade reaches
SIDES = {"n": (0, -1), "s": (0, 1), "w": (-1, 0), "e": (1, 0), "nw": (-1, -1), "ne": (1, -1), "sw": (-1, 1), "se": (1, 1)}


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


def border_distance(X, Z, box, open_):
    """chessboard distance to the nearest neighbour tile that is NOT rolled out (0 on the tile's own rim)"""
    x1, z1, x2, z2 = box
    w, l = x2 - x1 + 1, z2 - z1 + 1
    far = np.full(X.shape, 1e6)
    for name, (a, b) in SIDES.items():
        if name in open_:
            continue
        ax, az = x1 + a * w, z1 + b * l
        dx = np.maximum(np.maximum(ax - X, X - (ax + w - 1)), 0)
        dz = np.maximum(np.maximum(az - Z, Z - (az + l - 1)), 0)
        far = np.minimum(far, np.maximum(dx, dz) - 1)
    return np.maximum(far, 0).astype(np.float64)


def hills(X, Z, height):
    """strong rolling hills for flat lowland: broad domes and long backs up to `height` blocks, smaller knolls on their
    flanks, shallow dells between them; a function of world coordinates only"""
    X, Z = np.asarray(X, np.float64), np.asarray(Z, np.float64)
    n = sculpt.vnoise
    wx = X + 22 * n(X, Z, 85.0, 401) + 7 * n(X, Z, 31.0, 402)
    wz = Z + 22 * n(X, Z, 85.0, 403) + 7 * n(X, Z, 31.0, 404)
    dome = np.clip((n(wx, wz, 92.0, 405) + 0.25) / 1.05, 0, 1)
    back = np.clip(1 - np.abs(n(wx * 0.8 + wz * 0.35, wz * 1.2 - wx * 0.35, 105.0, 406)) * 2.6, 0, 1)
    smooth = lambda t: t * t * (3 - 2 * t)
    big = np.maximum(smooth(dome), 0.72 * smooth(back))
    return height * big + (0.13 * height * n(wx, wz, 36.0, 407) + 1.2 * n(X, Z, 13.0, 408)) * (0.35 + 0.65 * big) - 1.5 * (1 - big)


def rolling(X, Z, height):
    """rolling country: long backs and broad domes some 10 to `height` blocks high with slopes of about 1 in 5, hollows between
    them; no two alike. A function of world coordinates only"""
    X, Z = np.asarray(X, np.float64), np.asarray(Z, np.float64)
    def n(x, z, scale, seed):            # three turned layers: value noise alone leaves straight creases along its grid
        q = 0
        for k, t in enumerate((0.45, 1.5, 2.55)):
            q = q + sculpt.vnoise(x * np.cos(t) + z * np.sin(t) + 517.0 * k, z * np.cos(t) - x * np.sin(t) - 311.0 * k, scale, seed + 100 * k)
        return np.clip(q * 0.62, -1, 1)
    wx = X + 34 * n(X, Z, 150.0, 451) + 9 * n(X, Z, 55.0, 452)
    wz = Z + 34 * n(X, Z, 150.0, 453) + 9 * n(X, Z, 55.0, 454)
    smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    u, v = wx * 0.86 + wz * 0.5, wz * 0.86 - wx * 0.5
    dome = smooth((n(wx, wz, 118.0, 455) + 0.42) / 1.15)
    back = smooth(1 - np.abs(n(u * 0.62, v, 112.0, 456)) * 1.9)
    big = np.maximum(dome, 0.85 * back)
    tall = 0.42 + 0.58 * smooth(0.5 + 0.9 * n(X, Z, 210.0, 457))
    return height * big * tall + 1.8 * n(wx, wz, 40.0, 458) * (0.4 + big)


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


def bad_columns(area, depth=None):
    """columns whose slab holds water, lava, a built block or a mod block -> bool [z, x]. depth (int array, filled with
    K): where the only trouble is 3 or more blocks under the ground, it gets the thinner slab that stays above it and
    the column is not bad"""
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
                    hit = badlut[vol[lo:hi + 1, bz, bx]]
                    if depth is not None and hit.any() and not hit[K - 2:].any():
                        depth[gz, gx] = K - 1 - int(np.nonzero(hit)[0].max())
                    else:
                        bad[gz, gx] = bool(hit.any())
    return bad


def plan_cells(area, d, depth=None):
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
                    y0, y1 = h - (K if depth is None else int(depth[gz, gx])), min(h + UP, tlib.YMAX - 1 - max(s, 0))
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
    open_ = set(a.open or [])
    _, mask_at = load_mask(a.mask)
    area = sculpt.Area(x1, z1, x2, z2, a.src)
    X, Z = area.xz()
    hard = (mask_at(X, Z) & HARD) > 0
    if hard.any() and not a.allow_partial:
        raise SystemExit(f"tile has {int(hard.sum())} protected columns: not fully outside the mask")
    visited = (area.inhabited > 0) | area.built
    if visited.any() and not a.allow_partial:
        raise SystemExit(f"tile has {int(visited.sum() // 256)} chunks with players or builds")
    # everything a weight depends on is worked out on the tile plus MARGIN, then cut to the tile
    m = MARGIN if open_ else 0
    if open_:
        gone = [f"r.{rx}.{rz}" for rx, rz in sculpt.regions_of(x1 - m, z1 - m, x2 + m, z2 + m)
                if not (Path(a.src) / f"r.{rx}.{rz}.mca").is_file()]
        if gone:
            raise SystemExit(f"--open needs every region within {MARGIN} blocks of the tile in --src; missing: {gone}")
    wide = sculpt.Area(x1 - m, z1 - m, x2 + m, z2 + m, a.src) if m else area
    XW, ZW = wide.xz()
    pins = ((mask_at(XW, ZW) & HARD) > 0) | (wide.inhabited > 0) | wide.built \
        | (sculpt.minmax_filter(wide.wet.astype(np.uint8), 3, np.max) > 0)
    delta = raster_delta(a.old, x1 - m, z1 - m, x2 + m, z2 + m)
    blend, blend_bad = BLEND, BLEND_BAD
    if a.hills:       # a big shift needs a long run-out, or every pin sits in a pit with walls round it
        delta = delta + hills(XW, ZW, a.hills)
        blend, blend_bad = max(BLEND, int(1.7 * a.hills)), max(BLEND_BAD, int(1.2 * a.hills))
    if a.rolling:     # the raster's relief is part of it; together never over `rolling`, and long run-outs everywhere
        delta = delta * 0.35 + rolling(XW, ZW, a.rolling)
        over = delta - 0.8 * a.rolling
        delta = np.where(over > 0, 0.8 * a.rolling + over / (1 + over / (0.3 * a.rolling)), delta)
        blend, blend_bad = 96, 40
    w = blend_weight(pins, blend)
    # the tile border: the shift starts at an uneven distance (3 to 45 blocks) and grows over another 40, so no contour
    # runs parallel to the border
    XF, ZF = XW.astype(np.float64), ZW.astype(np.float64)
    far = border_distance(XF, ZF, a.box, open_)
    rim = far <= 0
    far = far - 24 - 21 * sculpt.vnoise(XF, ZF, 38.0, 71) - 6 * sculpt.vnoise(XF, ZF, 13.0, 72)
    t = np.clip(far / 40.0, 0, 1)
    if a.rolling:
        t = np.clip((far + 24) / 118.0, 0, 1)
    w = w * t * t * (3 - 2 * t)
    w[rim] = 0
    depth = np.full(wide.h.shape, K, np.int32) if a.rolling else None
    bad = bad_columns(wide, depth)
    w = np.minimum(w, blend_weight(bad, blend_bad))
    d = np.round(delta * w).astype(np.int32)
    if a.rolling:     # no new step of 2 where the plain had none: the upper column gives way, so slopes stay green
        H0w = wide.h.astype(np.int32)
        for _ in range(4):
            H1w = H0w + d
            lo0, lo1 = (np.minimum.reduce([np.pad(q, 1, mode="edge")[1 + b:1 + b + q.shape[0], 1 + c:1 + c + q.shape[1]]
                                           for b, c in ((1, 0), (-1, 0), (0, 1), (0, -1))]) for q in (H0w, H1w))
            d = np.where((d > 0) & (H1w - lo1 >= 2) & (H0w - lo0 <= 1), d - 1, d)
    d[bad | (wide.h <= -999)] = 0
    if m:
        d, bad = d[m:-m, m:-m], bad[m:-m, m:-m]
        depth = depth if depth is None else depth[m:-m, m:-m]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    plans = plan_cells(area, d, depth)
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
    doc = {"box": a.box, "open_edges": sorted(open_), "hills": a.hills, "rolling": a.rolling, "cells": total, "shift_p5_p50_p95": np.percentile(d[land], [5, 50, 95]).tolist(),
           "shift_max_abs": int(np.abs(d).max()), "bad_columns": int(bad.sum()), "visited_chunks": int(visited.sum() // 256),
           "edge_shift_max": int(np.abs(d[edge]).max()),
           "before": tile_stats(H0, land), "planned": tile_stats(H1, land)}
    np.savez_compressed(out / "shift.npz", d=d, x0=x1, z0=z1)
    (out / "plan.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc))


def cmd_trees(a):
    """groves of oak and birch on the raised ground: more in hollows and on the lower slopes, few on the tops -> one plan,
    placed AFTER the tile plans (its old state is the raised ground)"""
    import massif as M
    n = sculpt.vnoise
    x1, z1, x2, z2 = a.box
    V = M.Vol(x1, z1, x2, z2, a.src)
    new = V.v.copy()
    for p in a.plan:
        for f in sorted(Path(p).glob("r.*.npz")):
            q = np.load(f)
            lut = np.array([V.i(str(s)) for s in q["palette"]], np.uint16)
            c = q["cells"]
            c = c[c[:, 1] >= M.Y0]       # ravine floors lie deeper; no tree stands there
            new[c[:, 1] - M.Y0, c[:, 2] - z1, c[:, 0] - x1] = lut[c[:, 3]]
    P = M.with_ids(V, new.copy())        # the ground with the hills on it: what the groves are placed on
    P.__class__ = M.Vol
    g0, g1 = V.ground(), P.ground()
    XF, ZF = V.X.astype(np.float64), V.Z.astype(np.float64)
    top = np.take_along_axis(new, np.maximum(g1 - M.Y0, 0)[None], 0)[0]
    grass = np.array(["grass_block" in s for s in V.names.names], bool)[top]
    hard = (load_mask(a.mask)[1](V.X, V.Z) & HARD) > 0
    gz, gx = np.gradient(M.box(g1.astype(float), 2))
    grove = n(XF, ZF, 58.0, 461) + 0.35 * n(XF, ZF, 21.0, 462) - 0.012 * np.clip(g1 - M.box(g1.astype(float), 40), -10, 20)
    chance = np.clip((grove - 0.18) * 0.09, 0, 0.03) + 0.0009
    ok = grass & ~hard & (g0 > -999) & (g1 - g0 >= 2) & (np.hypot(gx, gz) < 0.6)
    leaf = np.array(["leaves" in s or "_log" in s for s in V.names.names], bool)[new].any(0)
    rng = np.random.default_rng(4242)
    taken = sculpt.minmax_filter(leaf.astype(np.uint8), 3, np.max) > 0
    zi, xi = np.nonzero(ok & (rng.random(ok.shape) < chance))
    air = np.array([tlib.classify(s) in (tlib.AIR, tlib.PLANT) and "water" not in s for s in V.names.names], bool)
    count = 0
    for k in rng.permutation(len(zi)):
        z, x = int(zi[k]), int(xi[k])
        if min(z, x) < 4 or z > ok.shape[0] - 5 or x > ok.shape[1] - 5 or taken[z, x]:
            continue
        y = int(g1[z, x]) - M.Y0
        kind = "birch" if n(np.array([[x + x1]], float), np.array([[z + z1]], float), 70.0, 463)[0, 0] > 0.25 else "oak"
        h = int(rng.integers(5, 8)) if kind == "birch" else int(rng.integers(4, 7))
        if not air[new[y + 1:y + h + 3, z, x]].all():
            continue
        lf = V.i(f"minecraft:{kind}_leaves[distance=1,persistent=true,waterlogged=false]")
        air = np.append(air, [False] * (len(V.names.names) - len(air)))
        for dy in range(h - 2, h + 2):
            r = 2 if dy < h else 1
            for a_ in range(-r, r + 1):
                for b_ in range(-r, r + 1):
                    if abs(a_) == r and abs(b_) == r and (dy >= h or rng.random() < 0.5):
                        continue
                    if air[new[y + dy, z + a_, x + b_]]:
                        new[y + dy, z + a_, x + b_] = lf
        new[y + 1:y + h + 1, z, x] = V.i(f"minecraft:{kind}_log[axis=y]")
        new[y, z, x] = V.i("minecraft:dirt")
        air = np.append(air, [False] * (len(V.names.names) - len(air)))
        taken[max(z - 3, 0):z + 4, max(x - 3, 0):x + 4] = True
        count += 1
    print(json.dumps({"trees": count, **M.save(P, new, a.out, "groves, to place after the tile plans")}))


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
    p.add_argument("--open", nargs="+", choices=list(SIDES), help="neighbour tiles that are rolled out too")
    p.add_argument("--hills", type=float, default=0, help="add strong hills up to this many blocks high")
    p.add_argument("--rolling", type=float, default=0, help="gentle rolling hills up to this many blocks high, with long run-outs")
    p = sub.add_parser("trees", help="add groves to finished tile plans (one box over all of them)")
    p.add_argument("box", nargs=4, type=int)
    p.add_argument("--src", required=True)
    p.add_argument("--plan", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--mask")
    a = ap.parse_args(argv)
    if a.cmd == "trees":
        cmd_trees(a)
    else:
        cmd_plan(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
