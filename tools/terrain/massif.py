"""Shared parts for designed mountain work (laura2.py, the Great Holy Mountain lake, the Dwargon gate): a block volume
with full block states, a designed ground height per column turned into cells (natural rock by noise, soil and plants on
the ledges, scree at the feet, trees), the fluid checks, and the plan files reskin.apply_live places. Plans and pictures
only: nothing here writes to a world."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import render3d  # noqa: E402
import reskin  # noqa: E402
import sculpt  # noqa: E402

Y0 = render3d.Y0
vnoise = sculpt.vnoise
AIR, WATER = "minecraft:air", "minecraft:water"


class Vol(render3d.Volume):
    """render3d.Volume with block states kept (for the undo pieces)"""

    def __init__(self, x1, z1, x2, z2, src, names=None):
        keep = tlib.chunk_volume
        tlib.chunk_volume = lambda c, n, with_props=True: keep(c, n, with_props=True)
        try:
            super().__init__(x1, z1, x2, z2, src, names)
        finally:
            tlib.chunk_volume = keep
        self.X, self.Z = np.meshgrid(np.arange(x1, x2 + 1), np.arange(z1, z2 + 1))

    def is_(self, fn, v=None):
        return np.array([fn(n) for n in self.names.names], bool)[self.v if v is None else v]

    def ground(self):
        g = self.is_(lambda n: tlib.classify(n) == tlib.GROUND)
        return np.where(g.any(0), g.shape[0] - 1 - np.argmax(g[::-1], 0) + Y0, -999)

    def i(self, name):
        return self.names.id(name)


def vnoise3(x, y, z, scale, seed):
    """value noise in 3-D (sheets of 2-D noise blended over y)"""
    f = y / scale
    k = np.floor(f)
    t = f - k
    t = t * t * (3 - 2 * t)
    a = vnoise(x + 131.0 * k, z - 77.0 * k, scale, seed)
    b = vnoise(x + 131.0 * (k + 1), z - 77.0 * (k + 1), scale, seed)
    return a * (1 - t) + b * t


def box(A, r):
    """box blur"""
    A = np.asarray(A, float)
    c = np.cumsum(np.cumsum(np.pad(A, ((r + 1, r), (r + 1, r)), mode="edge"), 0), 1)
    n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def inpaint(H, hole, rounds=250):
    """the height field with the hole filled by the smooth surface its rim carries (Laplace, coarse to fine)"""
    H = np.where(hole, np.nan, H.astype(float))
    def solve(A, start):
        h = np.isnan(A)
        B = np.where(h, start, A)
        for _ in range(rounds):
            p = np.pad(B, 1, mode="edge")
            B = np.where(h, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4, A)
        return B
    def level(A, f):
        if f == 0:
            return solve(A, np.nanmean(A))
        l, w = A.shape[0] // 2 * 2, A.shape[1] // 2 * 2
        q = A[:l, :w].reshape(l // 2, 2, w // 2, 2)
        n = (~np.isnan(q)).sum((1, 3))
        c = np.where(n > 0, np.nansum(q, (1, 3)) / np.maximum(n, 1), np.nan)
        up = np.kron(level(c, f - 1), np.ones((2, 2)))
        up = np.pad(up, ((0, A.shape[0] - l), (0, A.shape[1] - w)), mode="edge")
        return solve(A, up)
    return level(H, 5)


def poly_dist(X, Z, pts):
    """signed distance to a closed polygon (negative inside)"""
    best = np.full(X.shape, 1e9)
    inside = np.zeros(X.shape, bool)
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / max(1e-9, dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(X - ax - t * dx, Z - az - t * dz))
        c = ((az > Z) != (bz > Z)) & (X < dx * (Z - az) / (dz if dz else 1e-9) + ax)
        inside ^= c
    return np.where(inside, -best, best)


def ledges(h, X, Z, step=13.0, strength=0.65, seed=3):
    """rock benches: the height is pulled towards gently tilted beds, so faces break into cliffs and ledges"""
    tilt = 0.05 * X - 0.03 * Z + 5 * vnoise(X, Z, 60.0, seed) + 2 * vnoise(X, Z, 19.0, seed + 1)
    f = (h + tilt) / step
    k = np.floor(f)
    t = f - k
    s = strength * np.clip(0.6 + 0.6 * vnoise(X, Z, 45.0, seed + 2), 0.2, 1)
    return (k + (1 - s) * t + s * smooth((t - 0.35) / 0.45)) * step - tilt


def rock_ids(V, x, y, z, seed=50):
    """natural rock: patches and loose beds by 3-D noise, no regular bars"""
    n = vnoise3(x, y * 1.8, z, 22.0, seed) + 0.5 * vnoise3(x, y * 1.6, z, 7.0, seed + 1)
    g = vnoise3(x, y, z, 2.6, seed + 2)
    out = np.full(x.shape, V.i("minecraft:stone"), np.uint16)
    out[(n > 0.28) ^ (g > 0.55)] = V.i("minecraft:andesite")
    out[(n < -0.42) & (g < 0.3)] = V.i("minecraft:tuff")
    out[(np.abs(n) < 0.05) & (g > 0.1)] = V.i("minecraft:cobblestone")
    return out


def shape(V, T, sel, wet_ok=None, plants=True, tree_share=0.5, scree=None, tree_line=262, seed=90, keep=None,
          snowline=None, bare=None, rock=None, under=6, moss=True):
    """new volume with ground height T on the columns `sel`. keep: cells never written; bare: no plants there;
    rock: another rock_ids; under: how deep under the old ground holes are closed. -> (new ids, info)"""
    new = V.v.copy()
    ny, nz, nx = new.shape
    Y = np.arange(ny)[:, None, None] + Y0
    solid0 = V.is_(lambda n: tlib.classify(n) == tlib.GROUND)
    water = V.is_(lambda n: tlib.short(n) in ("water", "lava", "bubble_column"))
    wood = V.is_(lambda n: any(s in n for s in ("_log", "_wood", "mangrove_roots", "bee_nest")))
    leaf = V.is_(lambda n: "leaves" in n or "vine" in n or "cocoa" in n)
    # trees with a trunk on the new ground go as a whole; foliage of trees outside stays
    felled = wood & sel[None]
    grow = felled.copy()
    for _ in range(6):
        p = np.pad(grow, 1)
        grow = (p[:-2, 1:-1, 1:-1] | p[2:, 1:-1, 1:-1] | p[1:-1, :-2, 1:-1] | p[1:-1, 2:, 1:-1] | p[1:-1, 1:-1, :-2]
                | p[1:-1, 1:-1, 2:] | grow) & (leaf | wood)
    air = V.i(AIR)
    hard = water | (keep if keep is not None else np.zeros((1, 1, 1), bool))
    new[grow & ~hard] = air
    above = (Y > T[None]) & sel[None] & ~hard
    new[above & ~(leaf & ~grow)] = air
    fill = (Y <= T[None]) & sel[None] & ~hard & ~solid0
    fill &= Y >= np.where(V.ground() > -999, np.minimum(V.ground(), T) - under, 999)[None]
    body = (Y <= T[None]) & sel[None] & ~hard
    # skin: cells within 3 of open air on the new surface get fresh rock, deeper ones only where there was none
    op = np.zeros_like(body)
    airy = ~(((Y <= T[None]) & sel[None]) | (solid0 & ~sel[None]))
    p = np.pad(airy, 1, mode="edge")
    op = p[:-2, 1:-1, 1:-1] | p[2:, 1:-1, 1:-1] | p[1:-1, :-2, 1:-1] | p[1:-1, 2:, 1:-1] | p[1:-1, 1:-1, :-2] | p[1:-1, 1:-1, 2:]
    for _ in range(2):
        p = np.pad(op, 1)
        op = op | p[:-2, 1:-1, 1:-1] | p[2:, 1:-1, 1:-1] | p[1:-1, :-2, 1:-1] | p[1:-1, 2:, 1:-1] | p[1:-1, 1:-1, :-2] | p[1:-1, 1:-1, 2:]
    ore = V.is_(lambda n: n.split("[")[0].endswith("_ore"))
    low = Y >= (sculpt.minmax_filter(np.minimum(V.ground(), T), 3, np.min) - 3)[None]
    cells = fill | (body & op & low & ~ore)
    yy, zz, xx = np.nonzero(cells)
    new[yy, zz, xx] = (rock or rock_ids)(V, xx + float(V.x0), yy + float(Y0), zz + float(V.z0))
    # tops
    Tp = np.pad(T, 2, mode="edge").astype(float)
    sl = np.hypot((Tp[2:-2, 4:] - Tp[2:-2, :-4]) / 4, (Tp[4:, 2:-2] - Tp[:-4, 2:-2]) / 4)
    nb = np.stack([np.pad(T, 1, mode="edge")[1 + a:1 + a + nz, 1 + b:1 + b + nx] for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))])
    drop = T - nb.min(0)
    XF, ZF = V.X.astype(float), V.Z.astype(float)
    n1, n2 = vnoise(XF, ZF, 9.0, seed), vnoise(XF, ZF, 2.2, seed + 1)
    top = np.full(T.shape, 0, np.int64)
    green = sel & (sl < 1.05 + 0.35 * n1) & (drop <= 2) & (T < tree_line - 8 + 8 * n1)
    if bare is not None:          # beds of lakes: rock and gravel, no plants or trees
        green &= ~bare
    if scree is not None:
        sc = sel & (scree + 0.45 * n1 + 0.25 * n2 > 0.55) & (drop <= 4)
        green &= ~sc
    mossy = sel & ~green & (drop <= 3) & (n2 + n1 > 0.75) & (T < 250)
    if bare is not None:
        mossy &= ~bare
    zi, xi = np.nonzero(sel)
    def put(m, dy, name):
        a, b = np.nonzero(m)
        y = T[a, b] - dy - Y0
        ok = (y >= 0) & (y < ny) & ~(hard if hard.shape == new.shape else np.broadcast_to(hard, new.shape))[np.clip(y, 0, ny - 1), a, b]
        new[y[ok], a[ok], b[ok]] = V.i(name)
    if plants:
        for k in (1, 2, 3):
            put(green, k, "minecraft:dirt")
        put(green, 0, "minecraft:grass_block[snowy=false]")
        put(green & (n2 > 0.62), 0, "minecraft:coarse_dirt")
        put(green & (n1 > 0.55) & (n2 < 0), 0, "minecraft:moss_block")
        if moss:
            put(mossy, 0, "minecraft:moss_block")
        g = green & (n2 < 0.5) & (vnoise(XF, ZF, 1.0, seed + 5) > 0.35)
        put(g, -1, "minecraft:short_grass")
    if snowline is not None:     # snow lies on everything that is not too steep above the line
        sn = sel & (drop <= 3) & (T > snowline + 9 * vnoise(XF, ZF, 24.0, seed + 7) + 14 * np.clip(sl - 0.8, 0, None))
        for k in (0, 1):
            put(sn, k, "minecraft:snow_block")
        put(sn, -1, AIR)
        green = green & ~sn
        if scree is not None:
            sc = sc & ~sn
    if scree is not None:
        u = vnoise(XF, ZF, 1.0, seed + 6)
        for lo, hi, name in ((-2, -0.25, "gravel"), (-0.25, 0.1, "cobblestone"), (0.1, 0.4, "stone"), (0.4, 2, "andesite")):
            put(sc & (u > lo) & (u <= hi), 0, "minecraft:" + name)
    ntree = 0
    if plants and tree_share:
        rng = np.random.default_rng(seed)
        taken = np.zeros(T.shape, bool)
        zi, xi = np.nonzero(green & (n1 < 0.45) & (drop <= 1) & (T < tree_line - 12))
        for k in rng.permutation(len(zi)):
            a, b = int(zi[k]), int(xi[k])
            if rng.random() > tree_share or a < 4 or b < 4 or a > nz - 5 or b > nx - 5 or taken[a - 3:a + 4, b - 3:b + 4].any():
                continue
            hgt = int(rng.integers(6, 11)) if rng.random() < 0.75 else 0
            ntree += tree(V, new, a, b, int(T[a, b]), hgt, rng)
            taken[a, b] = True
    # fluids: no cell that was solid next to water may have become open
    w = np.pad(water, 1)
    nw = w[:-2, 1:-1, 1:-1] | w[2:, 1:-1, 1:-1] | w[1:-1, :-2, 1:-1] | w[1:-1, 2:, 1:-1] | w[1:-1, 1:-1, :-2] | w[1:-1, 1:-1, 2:]
    newsolid = V.is_(lambda n: tlib.classify(n) == tlib.GROUND, new)
    leak = solid0 & ~newsolid & nw
    if wet_ok is not None:
        leak &= ~wet_ok
    new[leak] = V.v[leak]
    return new, {"trees": ntree, "leak_cells_kept": int(leak.sum())}


def tree(V, new, a, b, y, hgt, rng):
    """a small spruce (hgt > 0) or a bushy oak, standing on the block at (y, a, b)"""
    air = V.i(AIR)
    grass = V.i("minecraft:short_grass")
    kind = "spruce" if hgt else "oak"
    log, lf = f"minecraft:{kind}_log[axis=y]", f"minecraft:{kind}_leaves[distance=1,persistent=true,waterlogged=false]"
    cells = []
    if hgt:
        for k in range(2, hgt + 2):
            r = 0 if k > hgt else max(1, min(3, int((hgt + 1 - k) * 0.55 + (k % 2)))) if k < hgt else 1
            cells += [(k, p, q, lf) for p in range(-r, r + 1) for q in range(-r, r + 1) if abs(p) + abs(q) <= r + (r > 1) * 0.5]
        cells += [(k, 0, 0, log) for k in range(1, hgt + 1)]
    else:
        h = int(rng.integers(4, 6))
        for k in range(h - 1, h + 3):
            r = 2 if k <= h else 1
            cells += [(k, p, q, lf) for p in range(-r, r + 1) for q in range(-r, r + 1) if not (abs(p) == r and abs(q) == r)]
        cells += [(k, 0, 0, log) for k in range(1, h + 1)]
    for k, p, q, s in cells:
        yy = y + k - Y0
        if yy < new.shape[0] and (new[yy, a + p, b + q] in (air, grass) or "_log" in s):
            new[yy, a + p, b + q] = V.i(s)
    new[y - Y0, a, b] = V.i("minecraft:dirt")
    return 1


def save(V, new, out, label=""):
    """plan files r.<rx>.<rz>.npz (the cells that differ), in reskin's format -> number of cells"""
    import json
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("r.*"):
        f.unlink()
    yy, zz, xx = np.nonzero(new != V.v)
    x, y, z = xx + V.x0, yy + Y0, zz + V.z0
    names = np.array(V.names.names)
    total = {"cells": int(len(x)), "to_air": int((new[yy, zz, xx] == V.i(AIR)).sum())}
    for rx, rz in sorted(set(zip((x // 512).tolist(), (z // 512).tolist()))):
        m = (x // 512 == rx) & (z // 512 == rz)
        a, b = new[yy[m], zz[m], xx[m]], V.v[yy[m], zz[m], xx[m]]
        ids, inv = np.unique(np.concatenate([a, b]), return_inverse=True)
        k = len(a)
        arr = np.stack([x[m], y[m], z[m], inv[:k], inv[k:]], 1).astype(np.int32)
        np.savez_compressed(out / f"r.{rx}.{rz}.npz", cells=arr, palette=names[ids])
    (out / "summary.json").write_text(json.dumps({"label": label, **total}, indent=1) + "\n", encoding="utf-8", newline="\n")
    return total


def with_ids(V, new):
    o = V.copy()
    o.v = new
    return o
