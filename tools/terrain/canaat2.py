"""Canaat, second design (23/12/2026). PLAN AND PICTURES ONLY; placing needs the owner's yes.

The first design (redesign.py canaat) was good from the south, and its horn too; those cells are taken over as they are.
The north and east sides are new: everything north and east of the two roads (the pass road to the west, the trail to
the south-east) outside the nest's protected footing is ONE face. Its mass is the smooth surface between the plateau and
a drawn foot line, and running water carves it: a stream-power erosion model with a steepest slope for the rock, so
gullies join on their way down and the spurs between them narrow and break. The foot runs up to some 30 blocks into the
shallow sea, because rim and shore are only 25 to 45 blocks apart over a drop of 205.

    python tools/terrain/canaat2.py --src <dir of .mca> --south <plan dir of redesign.py canaat> --out <plan dir> [--views dir]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import massif as M  # noqa: E402
import render3d  # noqa: E402
import tlib  # noqa: E402

BOX = (230, -2130, 850, -1560)
VIEW = (60, -2400, 860, -1440)
CASTLE = (594, -1908)
# the foot of the new face: west end of the road shelf, along the shore, round the north-east corner to the trail
FOOT = [(316, -1962), (322, -1996), (352, -2016), (398, -2034), (446, -2052), (496, -2074), (546, -2092), (604, -2096), (656, -2088),
        (704, -2072), (748, -2044), (784, -2002), (808, -1952), (818, -1900), (814, -1850), (806, -1800), (790, -1752)]
# the seams with the south: the pass road and the trail, both protected corridors
SEAM = [(230, -1905), (318, -1940), (360, -1945), (440, -1925), (478, -1906), (530, -1880), (594, -1880), (640, -1815), (690, -1770), (738, -1735)]
CRAGS = [(552, -2002, 46, 19), (578, -2006, 24, 14), (640, -1996, 34, 17), (676, -1962, 58, 22), (700, -1916, 34, 17), (692, -1866, 54, 21), (506, -1968, 36, 16)]
VIEWS = {"south": ((470, 330, -1500), (560, 205, -1850), 66), "north": ((470, 260, -2230), (560, 180, -1960), 70),
         "east": ((900, 260, -1760), (620, 195, -1900), 62), "above": ((560, 520, -1560), (540, 200, -1850), 62),
         "horn": ((440, 330, -1500), (330, 235, -1690), 62), "northeast": ((860, 210, -2120), (640, 165, -1940), 66),
         "shore": ((560, 74, -2140), (590, 150, -1990), 80), "north_sea": ((520, 130, -2330), (560, 160, -1950), 58)}


def north_of(X, Z, line):
    xs, zs = zip(*line)
    return Z < np.interp(X, xs, zs)


def line_dist(X, Z, pts):
    best = np.full(X.shape, 1e9)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(X - ax - t * dx, Z - az - t * dz))
    return best


def erode(H, free, steps, K, talus, lift=0.05, cell=2.0, m=0.5, dt=1.0):
    """stream power erosion (implicit, D8) of the cells `free`; everything else is a fixed outlet or inlet. talus: the
    steepest slope the rock holds, per cell. lift: share of the lost height that rises again per step, so the spurs stay near
    the drawn surface and only the gullies are deep"""
    h = H.astype(float).copy()
    nz, nx = h.shape
    idx = np.arange(nz * nx).reshape(nz, nx)
    off = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    dist = np.array([1, 1, 1, 1, 2 ** .5, 2 ** .5, 2 ** .5, 2 ** .5]) * cell
    fr = free.ravel()
    KK, tal = np.broadcast_to(K, h.shape).ravel(), np.broadcast_to(talus, h.shape)
    for step in range(steps):
        p = np.pad(h, 1, mode="constant", constant_values=1e9)
        s = np.stack([(h - p[1 + a:1 + a + nz, 1 + b:1 + b + nx]) / d for (a, b), d in zip(off, dist)])
        k = s.argmax(0)
        zz, xx = np.indices(h.shape)
        oz, ox = np.array([o[0] for o in off])[k], np.array([o[1] for o in off])[k]
        rec = idx[np.clip(zz + oz, 0, nz - 1), np.clip(xx + ox, 0, nx - 1)]
        rec = np.where(s.max(0) > 0, rec, idx).ravel()
        L = dist[k].ravel()
        order = np.argsort(-h.ravel(), kind="stable")
        order = order[fr[order]]
        A = np.where(fr, cell * cell, 0.0).tolist()
        r = rec.tolist()
        ol = order.tolist()
        for c in ol:
            if r[c] != c:
                A[r[c]] += A[c]
        f = (KK * np.array(A) ** m * dt / L).tolist()
        hh = h.ravel().tolist()
        for c in reversed(ol):
            q = r[c]
            if q != c and hh[c] > hh[q]:
                hh[c] = (hh[c] + f[c] * hh[q]) / (1 + f[c])
        h = np.array(hh).reshape(nz, nx)
        h = np.where(free, h + lift * (H - h), h)
        for _ in range(2):                              # the rock breaks off where it is too steep
            p = np.pad(h, 1, mode="edge")
            lo = np.min([p[1 + a:1 + a + nz, 1 + b:1 + b + nx] + d * tal for (a, b), d in zip(off, dist)], 0)
            h = np.where(free & (h > lo), 0.35 * h + 0.65 * lo, h)
    return h


def half(A, how):
    l, w = A.shape[0] // 2 * 2, A.shape[1] // 2 * 2
    return how(A[:l, :w].reshape(l // 2, 2, w // 2, 2), axis=(1, 3))


def full(A, shape):
    """bilinear back to one value per block"""
    z, x = np.meshgrid((np.arange(shape[0]) - 0.5) / 2, (np.arange(shape[1]) - 0.5) / 2, indexing="ij")
    z, x = np.clip(z, 0, A.shape[0] - 1.001), np.clip(x, 0, A.shape[1] - 1.001)
    a, b = z.astype(int), x.astype(int)
    u, v = z - a, x - b
    return A[a, b] * (1 - u) * (1 - v) + A[a, b + 1] * (1 - u) * v + A[a + 1, b] * u * (1 - v) + A[a + 1, b + 1] * u * v


def plan(src, south, out, steps=140, K=0.02):
    from mask import load
    from redesign import distance
    n = M.vnoise
    V = M.Vol(*BOX, src)
    X, Z = V.X, V.Z
    XF, ZF = X.astype(float), Z.astype(float)
    now = V.ground()
    mask = load()[1](X, Z)
    face = north_of(X, Z, SEAM)
    # the south and the horn: the first design, cell for cell
    W = V.copy()
    W.__class__, W.X, W.Z = M.Vol, X, Z
    for f in sorted(Path(south).glob("r.*.npz")):
        d = np.load(f)
        lut = np.array([V.i(str(p)) for p in d["palette"]], np.uint16)
        c = d["cells"]
        ok = ~north_of(c[:, 0], c[:, 2], SEAM)
        W.put(c[ok, 0], c[ok, 1], c[ok, 2], lut[c[ok, 3]])
    g = np.maximum(W.ground(), 40).astype(float)
    # ---- the face: what may move
    Y = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    built = V.is_(tlib.is_built)
    built_col = (built & (Y >= now[None] - 6)).any(0)
    rad = np.hypot(XF - CASTLE[0], ZF - CASTLE[1])
    stay = ((mask & (1 | 4)) > 0) | built_col | ((rad < 74 + 7 * n(XF, ZF, 24.0, 301) + 3 * n(XF, ZF, 9.0, 302)) & (now > 262))
    foot = -M.poly_dist(XF, ZF, FOOT + SEAM[::-1]) + 9 * n(XF, ZF, 33.0, 303) + 4 * n(XF, ZF, 12.0, 304)
    hole = face & (foot > 0) & ~stay
    # ---- its mass: the smooth surface between plateau and foot, fuller than the plain membrane
    rim = np.where(hole, np.nan, g)
    base = M.inpaint(np.nan_to_num(rim, nan=60.0), hole)
    low = M.inpaint(np.where(hole, 0, np.minimum(g, 112)), hole)        # the level of the foot
    share = np.clip((base - low) / np.maximum(268 - low, 1), 0, 1)
    base = low + (268 - low) * np.where(base > low, share ** 0.78, 0) * (base > low) + np.minimum(base - low, 0)
    for x, z, up, r in CRAGS:
        dd = np.hypot(XF + 6 * n(XF, ZF, 14.0, 305) - x, ZF + 6 * n(XF, ZF, 14.0, 306) - z)
        base = np.where(hole, base + up * np.clip(1 - dd / (2.0 * r), 0, 1) ** 1.2, base)
    # big spurs run out from the plateau, with wide couloirs between them; none is as long or as high as the next
    dx, dz = np.abs(XF - CASTLE[0]) + 1, np.abs(ZF - CASTLE[1]) + 1
    side = M.smooth((dx / (dx + dz) - 0.42) / 0.24) * (XF > CASTLE[0])
    qx, qz = XF + 12 * n(XF, ZF, 40.0, 320), ZF + 12 * n(XF, ZF, 40.0, 321)
    spur = (1 - side) * n(qx, qz * 0.2, 31.0, 322) + side * n(qx * 0.22, qz, 27.0, 323)
    spur = 1 - 2.1 * np.abs(spur)                                         # sharp crests, round hollows
    s01 = np.clip((base - low) / np.maximum(268 - low, 1), 0, 1)
    belly = np.clip(4 * s01 * (1 - s01), 0, 1)
    base = np.where(hole, base + belly * ((44 - 12 * side) * spur - 8) * (0.75 + 0.6 * n(XF, ZF, 70.0, 324)), base)
    base = np.where(hole & (s01 < 0.3), low + (base - low) * (0.55 + 0.45 * M.smooth(s01 / 0.3)), base)      # the foot runs out
    # a green apron at the foot, and no wall round the plateau: caps and floors on the way down
    fd = np.clip(line_dist(XF, ZF, FOOT) + np.minimum(foot, 9) - 9, 0, 60)      # the drawn line only, not the seam
    apron = low + (0.72 + 0.25 * n(XF, ZF, 28.0, 330)) * fd + 4.6 * np.clip(fd - 25 - 9 * n(XF, ZF, 30.0, 331), 0, None) \
        + (34 * spur - 4) * M.smooth((fd - 12) / 34)
    base = np.where(hole, np.minimum(base, apron), base)
    dp = distance(stay & (now > 262), 60)
    floor = 270 - 1.0 * np.minimum(dp, 8) - (2.6 + 0.7 * n(XF, ZF, 21.0, 332)) * np.clip(dp - 8, 0, None) + 3 * n(XF, ZF, 7.0, 334)
    floor = np.where(dp < 59, np.minimum(floor, np.maximum(apron, 268 - 3.4 * dp)), -999)
    rough = 10 * n(XF, ZF, 34.0, 307) + 6 * n(XF, ZF, 15.0, 308) + 3 * n(XF, ZF, 7.0, 309)
    ease = M.smooth(distance(~hole, 24) / 24)
    H0 = np.where(hole, base + rough * ease, g)
    # ---- water carves it
    h2, f2 = half(H0, np.mean), half(hole.astype(float), np.mean) > 0.99
    x2, z2 = half(XF, np.mean), half(ZF, np.mean)
    k2 = K * (1.5 - 0.5 * half(side, np.mean)) * np.exp(0.9 * n(x2, z2, 46.0, 310))
    tal = 3.3 + 0.9 * n(x2, z2, 40.0, 311) + 0.5 * n(x2, z2, 13.0, 312)
    e2 = erode(h2, f2, steps, k2, np.clip(tal, 2.0, 4.6))
    T = np.where(hole, full(e2, now.shape), g)
    soft = 0.85 * M.smooth((104 - T) / 34) * hole                        # rubble and soil even out the foot: room for grass
    T = T * (1 - soft) + M.box(M.box(T, 4), 3) * soft
    hi = np.clip((T - 90) / 60, 0, 1)
    T = T + hole * ease * (2.2 * n(XF, ZF, 9.0, 313) + 1.2 * n(XF, ZF, 4.0, 314)) * (0.3 + 0.7 * hi)
    # benches: wide ones that carry grass and trees, small ones that break the faces between
    wide = M.ledges(T, XF + 9 * n(XF, ZF, 20.0, 325), ZF, 41.0, 0.95, 326)
    patch = M.smooth((n(XF, ZF, 38.0, 327) + 0.35) / 0.5)
    T = np.where(hole, T + (wide - T) * np.clip((T - 74) / 30, 0, 1) * ease * patch, T)
    L = M.ledges(T, XF, ZF, 13.0, 0.75, 315)
    T = np.where(hole, T + (L - T) * hi * ease * (1 - 0.5 * patch), T)
    T = np.floor(T + 0.5).astype(int)
    T = np.where(hole, np.maximum(np.minimum(T, np.floor(apron + 3 + 2 * n(XF, ZF, 9.0, 333))), np.maximum(np.floor(floor), 50)).astype(int), W.ground())
    # sea outside the old shore may keep its floor
    sea = (now < 62) & (T <= now)
    sel = hole & ~sea
    # ---- old water on and in the wall goes, the sea stays over ground that stays under 62
    water = V.is_(lambda s: tlib.short(s) in ("water", "lava", "bubble_column", "seagrass", "tall_seagrass", "kelp", "kelp_plant"))
    gone = water & sel[None] & ((Y <= T[None]) | (Y > 62)) & (Y >= np.minimum(now, T)[None] - 6)
    W.v[gone] = V.i(M.AIR)
    sl = np.hypot(*np.gradient(M.box(T.astype(float), 2)))
    bend = M.box(T.astype(float), 7) - T                                 # over 0 in gullies and at feet
    scree = np.clip(0.15 + 0.16 * bend, 0, 0.75) * (sl < 1.5) * (T < 205) * (T > 62) + 0.7 * ((T >= 61) & (T <= 62))
    new, info = M.shape(W, T, sel, scree=scree, tree_share=0.3, tree_line=188, seed=96, snowline=222 + 26 * n(XF, ZF, 52.0, 328) + 10 * n(XF, ZF, 17.0, 329) - 1.1 * np.clip(bend, -12, 12), keep=built, bare=T < 63)
    # under water: gravel and sand
    u = n(XF, ZF, 8.0, 316)
    for m, s in ((u > 0.1, "minecraft:gravel"), (u <= 0.1, "minecraft:sand")):
        a, b = np.nonzero(sel & (T < 62) & m)
        new[T[a, b] - M.Y0, a, b] = V.i(s)
    a, b = np.nonzero(sel & (T < 62))
    for y in range(int(T[a, b].min()) + 1 if len(a) else 62, 63):
        k = T[a, b] < y
        q = new[y - M.Y0, a[k], b[k]]
        new[y - M.Y0, a[k], b[k]] = np.where(q == V.i(M.AIR), V.i("minecraft:water[level=0]"), q)
    info.update(M.save(V, new, out, "redesign 2 Canaat: picture plan"))
    P = M.with_ids(V, new)
    P.__class__ = M.Vol
    gn = P.ground()
    changed = (new != V.v).any(0)
    info.update(columns=int(sel.sum()), highest_added=int((gn - now)[sel].max()), deepest_cut=int((now - gn)[sel].max()),
                buildings_changed=int((built & (new != V.v)).sum()), road_cells=int((changed & ((mask & 4) > 0)).sum()),
                receipt_columns=int((changed & ((mask & 1) > 0)).sum()), sea_columns_filled=int((sel & (now < 62) & (T >= 62)).sum()),
                sea_columns_raised=int((sel & (now < 62) & (T < 62)).sum()))
    (Path(out) / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(info), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--south", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--views")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--steps", type=int, default=140)
    ap.add_argument("--K", type=float, default=0.02)
    a = ap.parse_args(argv)
    plan(a.src, a.south, a.out, a.steps, a.K)
    if a.views is None:
        return 0
    W = render3d.Volume(*VIEW, a.src)
    P = W.copy().overlay(a.out)
    for v in a.only or VIEWS:
        e, t, f = VIEWS[v]
        sun = {"north": (-0.55, 0.62, -0.56), "shore": (-0.55, 0.62, -0.56), "north_sea": (-0.75, 0.55, -0.3), "east": (0.6, 0.62, 0.4), "northeast": (0.7, 0.62, -0.2)}.get(v, (-0.55, 0.62, 0.56))
        ims = []
        for q, s in ((W, "now"), (P, "planned")):
            f_ = Path(a.out).parent / f"canaat2_{v}_now.png" if s == "now" else Path(a.out) / f"{v}_planned.png"
            if s == "now" and f_.is_file():
                from PIL import Image
                ims.append(Image.open(f_))
            else:
                ims.append(render3d.render(q, e, t, f_, fov=f, size=(1200, 800), ss=1, sun=sun))
        Path(a.views).mkdir(parents=True, exist_ok=True)
        render3d.pair(*ims, Path(a.views) / f"8_redesign2_canaat_{v}_before_planned.png", ("restored, now on live", "planned, not placed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
