"""Canaat, third round (24/12/2026). PLAN AND PICTURES ONLY; placing needs the owner's yes.

The first design (redesign.py canaat) was good from the south, and its horn too; those cells are taken over as they are.
The north and east sides are new: everything north and east of the two roads (the pass road to the west, the trail to
the south-east) outside the nest's protected footing is ONE face. Its mass is the smooth surface between the plateau and
a drawn foot line, and running water carves it: a stream-power erosion model with a steepest slope for the rock, so
gullies join on their way down and the spurs between them narrow and break. The foot runs up to some 30 blocks into the
shallow sea, because rim and shore are only 25 to 45 blocks apart over a drop of 205.

Round three: the streams the thicker mountain buried come back (FALLS): each has a gully of its own, cut in steps, with real
springs at its head, and its water is worked out with the game's own flow rules, so the plan is what the water will do.
The trail over the plateau and the old oak on the rim stay.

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
CRAGS = [(552, -2002, 46, 19), (578, -2006, 24, 14), (640, -1996, 34, 17), (676, -1962, 58, 22), (700, -1916, 34, 17), (700, -1880, 20, 18), (506, -1968, 36, 16)]
# streams, live ones first covered by the new rock: (centre line from the spring down, half width at the head, at the end, pool
# radius at the end or 0 where it reaches the sea, highest level of the spring)
FALLS = {"north": ([(399, -1982), (400, -1996), (404, -2010), (402, -2024), (405, -2042)], 3.4, 5.4, 0, 176),
         "northwest": ([(377, -1986), (374, -1998), (377, -2010), (373, -2022), (374, -2036)], 1.3, 2.2, 0, 160),
         "east": ([(733, -1902), (744, -1900), (756, -1896), (768, -1893), (782, -1889), (792, -1886)], 1.6, 2.6, 5, 184),
         "east spring": ([(767, -1992), (772, -1998), (780, -2006)], 0.6, 1.0, 0, 76),
         "south": ([(597, -1773), (607, -1769), (614, -1765), (624, -1762), (633, -1760), (641, -1759)], 1.3, 1.8, 3.4, 232),
         "south rill": ([(576, -1662), (572, -1654), (566, -1648), (561, -1642)], 0.6, 0.6, 2, 184),
         "south spring": ([(628, -1641), (625, -1634), (622, -1627)], 0.6, 0.6, 2, 163)}
OAK = (690, -1857)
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


def gully(T, X, Z, pts, w0, w1, pool, top, seed):
    """a stepped stream bed along the centre line `pts`, cut into the heights T. -> (new heights, where the bed lies, the
    springs [(x, y, z)], the pool cells)"""
    x0, z0 = int(X[0, 0]), int(Z[0, 0])
    line = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        k = max(int(np.hypot(bx - ax, bz - az)), 1)
        line += [(ax + (bx - ax) * i / k, az + (bz - az) * i / k) for i in range(k)]
    line = np.array(line + [pts[-1]], float)
    s = np.arange(len(line))
    d = np.gradient(line, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    wig = 1.6 * M.vnoise(s.astype(float), np.zeros(len(s)), 11.0, seed) * np.clip(s / 6, 0, 1)
    line = line + np.stack([-d[:, 1], d[:, 0]], 1) * wig[:, None]
    B2 = M.box(T.astype(float), 2)
    ix, iz = np.round(line[:, 0]).astype(int) - x0, np.round(line[:, 1]).astype(int) - z0
    bed = np.minimum(np.minimum.accumulate(B2[iz, ix] - 2 - 4 * np.clip(s / 8, 0, 1) * np.clip((B2[iz, ix] - 64) / 14, 0.2, 1)), top - 1)
    rng = np.random.default_rng(seed)
    step, k = np.zeros(len(s)), 0
    while k < len(s):                                   # treads of 3 to 6 blocks: water runs 7 at most before it must fall
        n = 4 if k == 0 else int(rng.integers(3, 7))
        step[k:k + n] = np.floor(bed[min(k + n - 1, len(s) - 1)])
        k += n
    best, at = np.full(X.shape, 1e9), np.zeros(X.shape, int)
    for i, (x, z) in enumerate(line):
        q = np.hypot(X - x, Z - z)
        m = q < best
        best, at = np.where(m, q, best), np.where(m, i, at)
    w = (w0 + (w1 - w0) * at / len(s)) * (1 + 0.25 * M.vnoise(X.astype(float), Z.astype(float), 6.0, seed + 1))
    b = step[at]
    wall = b + np.where(best <= w, 0, 1 + (2.3 + 0.9 * M.vnoise(X.astype(float), Z.astype(float), 8.0, seed + 2)) * (best - w))
    wall = np.where((best > w) & (best < w + 1.5), np.maximum(wall, b + 2), wall)
    out = np.where(best < w + 14, np.minimum(T, np.floor(wall)), T).astype(int)
    channel = (best <= w) & (out <= b)
    low = (best > w) & (best < w + 1.6) & (b > 62) & (out < b + 1)          # a bank where the ground falls away beside the stream
    out = np.where(low, b + 1, out).astype(int)
    out = np.where(channel, np.where(b > 61, b, np.minimum(out, b)), out).astype(int)
    a, c = np.nonzero(channel & (at <= 2))
    springs = [(int(X[i, j]), int(step[0]) + 1, int(Z[i, j])) for i, j in zip(a, c)]
    cells = []
    if pool:
        q = np.hypot(X - line[-1][0], Z - line[-1][1]) + 0.9 * M.vnoise(X.astype(float), Z.astype(float), 4.0, seed + 3)
        y = int(step[-1])
        rim = (q > pool) & (q < pool + 2.5) & ~channel & (out < y)
        out = np.where(q <= pool, y - 1 - (q < pool - 1.5), np.where(rim, y, out)).astype(int)
        cells = [(int(X[i, j]), v, int(Z[i, j])) for i, j in zip(*np.nonzero(q <= pool)) for v in range(out[i, j] + 1, y + 1)]
        channel |= q <= pool
    return out, channel, springs, cells


def flow(open_, water0, springs):
    """where water runs from `springs` by the game's rules: down first, else sideways towards the nearest drop within 4, seven
    blocks at most. open_: cells it can enter; water0: still water. -> {(y, z, x): level}, 0 = source, 8 = falling"""
    from collections import deque
    sides = ((1, 0), (-1, 0), (0, 1), (0, -1))
    ny, nz, nx = open_.shape
    lev = {p: 0 for p in springs}
    def can(p):
        return 0 <= p[1] < nz and 0 <= p[2] < nx and p[0] > 0 and (bool(open_[p]) or p in lev)
    def hole(p):
        d = (p[0] - 1, p[1], p[2])
        return can(d) or bool(water0[d])
    def reach(p, frm, k):
        if hole(p):
            return 0
        if k == 4:
            return 1000
        return 1 + min([reach((p[0], p[1] + a, p[2] + b), (-a, -b), k + 1) for a, b in sides
                        if (a, b) != frm and can((p[0], p[1] + a, p[2] + b))] or [1000])
    todo = deque(springs)
    while todo:
        p = todo.popleft()
        v = lev[p]
        d = (p[0] - 1, p[1], p[2])
        if can(d) and not water0[d]:
            if lev.get(d, 99) not in (0, 8):
                lev[d] = 8
                todo.append(d)
            if v:
                continue
        elif v and water0[d]:
            continue
        n = 1 if v in (0, 8) else v + 1
        if n > 7:
            continue
        ways = [((p[0], p[1] + a, p[2] + b), (-a, -b)) for a, b in sides if can((p[0], p[1] + a, p[2] + b)) and not water0[p[0], p[1] + a, p[2] + b]]
        far = [reach(q, f, 1) for q, f in ways]
        for (q, _), r in zip(ways, far):
            if r == min(far) and lev.get(q, 99) not in (0, 8) and n < lev.get(q, 99):
                lev[q] = n
                todo.append(q)
    return lev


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
    # the trail over the plateau stays, with a shoulder that falls away gently
    yy, zz, xx = np.nonzero(V.is_(lambda s: tlib.short(s) == "dirt_path"))
    path = np.full(now.shape, -999.0)
    m = V.is_(lambda s: tlib.short(s) == "dirt_path")[yy, zz, xx] & (yy + M.Y0 >= now[zz, xx] - 1)
    for y, z, x in zip(yy[m] + M.Y0, zz[m], xx[m]):
        s = (slice(max(z - 9, 0), z + 10), slice(max(x - 9, 0), x + 10))
        dd = np.hypot(X[s] - V.x0 - x, Z[s] - V.z0 - z)
        path[s] = np.maximum(path[s], np.where(dd < 9, y - 1.1 * np.maximum(dd - 2, 0), -999))
    Yc = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    lost = V.is_(lambda s: tlib.classify(s) == tlib.GROUND) & ~W.is_(lambda s: tlib.classify(s) == tlib.GROUND) & (Yc <= np.floor(path)[None])
    W.v[lost] = V.v[lost]
    shoulder = lost.any(0) & (W.ground() < now)
    gt = W.ground()
    a, b = np.nonzero(shoulder)
    W.v[gt[a, b] + 1 - M.Y0, a, b] = V.i(M.AIR)
    raw = V.is_(lambda s: tlib.short(s) == "stone", W.v[gt[a, b] - M.Y0, a, b])
    W.v[gt[a[raw], b[raw]] - M.Y0, a[raw], b[raw]] = V.i("minecraft:snow_block")
    g = np.maximum(W.ground(), 40).astype(float)
    # ---- the face: what may move
    Y = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    built = V.is_(tlib.is_built)
    built_col = (built & (Y >= now[None] - 6)).any(0)
    rad = np.hypot(XF - CASTLE[0], ZF - CASTLE[1])
    stay = ((mask & (1 | 4)) > 0) | built_col | ((rad < 74 + 7 * n(XF, ZF, 24.0, 301) + 3 * n(XF, ZF, 9.0, 302)) & (now > 262))
    stay |= (np.hypot(XF - OAK[0] - 3, ZF - OAK[1] - 3) < 10 + 2 * n(XF, ZF, 6.0, 340)) & (now > 262)      # the oak and the flowers on the rim
    foot = -M.poly_dist(XF, ZF, FOOT + SEAM[::-1]) + 9 * n(XF, ZF, 33.0, 303) + 4 * n(XF, ZF, 12.0, 304)
    hole = face & (foot > 1.2) & ~stay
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
    # ribs and chutes between the spurs, so no slab stays smooth
    rib = 1 - 2.4 * np.abs((1 - side) * n(qx, qz * 0.3, 13.0, 341) + side * n(qx * 0.3, qz, 13.0, 342))
    fine = 1 - 2.4 * np.abs((1 - side) * n(qx, qz * 0.35, 8.0, 344) + side * n(qx * 0.35, qz, 8.0, 345))
    # a green apron at the foot, and no wall round the plateau: caps and floors on the way down
    fd = np.clip(line_dist(XF, ZF, FOOT) + np.minimum(foot, 9) - 9, 0, 70)      # the drawn line only, not the seam
    apron = low + (0.62 + 0.22 * n(XF, ZF, 28.0, 330)) * fd + 4.8 * np.clip(fd - 31 - 10 * n(XF, ZF, 30.0, 331), 0, None) \
        + (34 * spur - 4) * M.smooth((fd - 16) / 34) \
        + (21 * rib * np.clip(0.95 + 0.6 * n(XF, ZF, 37.0, 349), 0.6, 1.5) + 9 * fine) * M.smooth((fd - 24) / 18)
    base = np.where(hole, np.minimum(base, apron), base)
    dp = distance(stay & (now > 262), 60)
    floor = 270 - 1.0 * np.minimum(dp, 8) - (2.6 + 0.7 * n(XF, ZF, 21.0, 332)) * np.clip(dp - 8, 0, None) + 3 * n(XF, ZF, 7.0, 334)
    floor = np.where(dp < 59, np.minimum(floor, np.maximum(apron, 268 - 3.4 * dp)), -999)
    rough = 11 * belly * rib * (0.6 + 0.6 * n(XF, ZF, 37.0, 343)) + 10 * n(XF, ZF, 34.0, 307) + 6 * n(XF, ZF, 15.0, 308) + 3 * n(XF, ZF, 7.0, 309)
    ease = M.smooth(distance(~hole, 24) / 24)
    H0 = np.where(hole, base + rough * ease, g)
    # ---- water carves it
    h2, f2 = half(H0, np.mean), half(hole.astype(float), np.mean) > 0.99
    x2, z2 = half(XF, np.mean), half(ZF, np.mean)
    k2 = K * (1.5 - 0.5 * half(side, np.mean)) * np.exp(0.9 * n(x2, z2, 46.0, 310))
    tal = 3.3 + 0.9 * n(x2, z2, 40.0, 311) + 0.5 * n(x2, z2, 13.0, 312)
    e2 = erode(h2, f2, steps, k2, np.clip(tal, 2.0, 4.6))
    T = np.where(hole, full(e2, now.shape), g)
    soft = 0.93 * M.smooth((112 - T) / 30) * hole                        # rubble and soil even out the foot: room for grass
    T = T * (1 - soft) + M.box(M.box(T, 6), 4) * soft
    hi = np.clip((T - 90) / 60, 0, 1)
    T = T + hole * ease * (2.2 * n(XF, ZF, 9.0, 313) + 1.2 * n(XF, ZF, 4.0, 314)) * (0.3 + 0.7 * hi)
    # the limits come before the detail: after it they would plane the ribs off again
    T = np.where(hole, np.maximum(np.minimum(T, apron + 3 + 2 * n(XF, ZF, 9.0, 333)), floor), T)
    steep = M.box(np.hypot(*np.gradient(M.box(T, 5))), 3)                # a rib stands out sideways: on a steep face that is a lot of height
    rib2 = 1 - 2.4 * np.abs((1 - side) * n(qx, qz * 0.3, 15.0, 351) + side * n(qx * 0.3, qz, 15.0, 352))
    low_face = np.clip((T - 76) / 16, 0, 1) * np.clip((215 - T) / 40, 0, 1)
    T = T + hole * ease * low_face * np.clip(steep, 0.6, 3.4) \
        * (4.2 * rib2 * (0.9 + 0.5 * n(XF, ZF, 26.0, 346)) + 2.4 * fine + 2.6 * n(XF, ZF, 16.0, 347))
    # benches: wide ones that carry grass and trees, small ones that break the faces between
    skew = 20 * n(XF, ZF, 52.0, 355) + 9 * n(XF, ZF, 21.0, 356)          # no bench runs level all along the face
    wide = M.ledges(T + skew, XF + 9 * n(XF, ZF, 20.0, 325), ZF, 41.0, 0.95, 326) - skew
    patch = M.smooth((n(XF, ZF, 38.0, 327) + 0.35) / 0.5)
    T = np.where(hole, T + (wide - T) * np.clip((T - 74) / 30, 0, 1) * ease * patch, T)
    L = M.ledges(T + skew, XF + 5 * n(XF, ZF, 9.0, 348), ZF, 13.0, 0.9, 315) - skew
    T = np.where(hole, T + (L - T) * np.maximum(hi, 0.8 * low_face) * ease * (1 - 0.4 * patch), T)
    T = np.floor(T + 0.5).astype(int)
    T = np.where(hole, np.maximum(T, np.where(dp < 10, np.maximum(np.floor(floor), 50), 50)).astype(int), W.ground())
    # sea outside the old shore may keep its floor
    sea = (now < 62) & (T <= now)
    sel = hole & ~sea
    # ---- old water on and in the wall goes, the sea stays over ground that stays under 62
    water = V.is_(lambda s: tlib.short(s) in ("water", "lava", "bubble_column", "seagrass", "tall_seagrass", "kelp", "kelp_plant"))
    gone = water & sel[None] & ((Y <= T[None]) | (Y > 62)) & (Y >= np.minimum(now, T)[None] - 6)
    W.v[gone] = V.i(M.AIR)
    sl = np.hypot(*np.gradient(M.box(T.astype(float), 2)))
    bend = M.box(T.astype(float), 7) - T                                 # over 0 in gullies and at feet
    scree = np.clip(0.15 + 0.16 * bend, 0, 0.75) * (sl < 2.1) * (T < 205) * (T > 62) + 0.7 * ((T >= 61) & (T <= 62))
    scree = np.where((T > 63) & (T < 100), 0.3 * scree, scree)           # the foot is green, with scree in the gullies only
    new, info = M.shape(W, T, sel, scree=scree, tree_share=0.3, tree_line=188, seed=96, snowline=222 + 26 * n(XF, ZF, 52.0, 328) + 10 * n(XF, ZF, 17.0, 329) - 1.1 * np.clip(bend, -12, 12), keep=built, bare=T < 63)
    # grass on the ledges of the lower face
    q = np.pad(T, 1, mode="edge")
    flat = np.stack([np.abs(q[1 + a:1 + a + T.shape[0], 1 + b:1 + b + T.shape[1]] - T) <= 1 for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))]).sum(0) >= 3
    a, b = np.nonzero(sel & flat & (T > 66) & (T < 186) & (n(XF, ZF, 17.0, 353) + 0.4 * n(XF, ZF, 3.0, 354) > 0.02))
    rocky = V.is_(lambda s: tlib.short(s) in ("stone", "andesite", "tuff", "cobblestone", "gravel"), new[T[a, b] - M.Y0, a, b])
    a, b = a[rocky], b[rocky]
    new[T[a, b] - M.Y0, a, b] = V.i("minecraft:grass_block[snowy=false]")
    new[T[a, b] - 1 - M.Y0, a, b] = V.i("minecraft:dirt")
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
    # ---- the streams
    U = M.with_ids(V, new)
    U.__class__, U.X, U.Z = M.Vol, X, Z
    T0 = U.ground()
    T1, bed, springs, pools = T0.copy(), np.zeros(T0.shape, bool), [], []
    for k, (name, a) in enumerate(FALLS.items()):
        T1, c, s, q = gully(T1, X, Z, *a, seed=400 + 10 * k)
        bed |= c
        springs += s
        pools += q
    cut = ((T1 != T0) | bed) & ~stay & ((mask & (1 | 4)) == 0) & ~((now < 62) & (T0 < 62))
    n2 = n(XF, ZF, 2.2, 350)
    new, more = M.shape(U, T1, cut, scree=np.where(bed, 0.9, 0.1), tree_share=0, seed=97, keep=built, bare=bed, under=3,
                        snowline=236 + 60 * bed)
    info["leak_cells_kept_streams"] = more["leak_cells_kept"]
    isf = V.is_(lambda s: tlib.short(s) in ("water", "lava"), new)
    still = V.is_(lambda s: tlib.short(s) in ("water", "seagrass", "tall_seagrass", "kelp", "kelp_plant") and ("level=0]" in s or "level" not in s), new)
    run = isf & ~still & V.is_(lambda s: tlib.short(s) == "water", new)
    skyw = ~(np.maximum.accumulate(V.is_(lambda s: tlib.classify(s) == tlib.GROUND, new)[::-1], 0)[::-1]) & (Y > 62)
    # old streams in the open whose bed changed run again from their own springs
    near = np.zeros(run.shape, bool)
    touched = M.box(((new != V.v) & (Y > 62)).any(0).astype(float), 2) > 0
    near = still & (Y > 62) & touched[None] & M.box(((run & skyw).any(0)).astype(float), 2).astype(bool)[None]
    drop_run = run & (M.box((near.any(0)).astype(float), 24) > 0)[None] & touched[None] & skyw
    new[drop_run] = V.i(M.AIR)
    soft_ = V.is_(lambda s: tlib.short(s) in ("air", "cave_air", "short_grass", "tall_grass", "snow", "dandelion", "poppy", "cornflower", "azure_bluet", "oxeye_daisy"), new)
    seeds = [(y - M.Y0, z - V.z0, x - V.x0) for x, y, z in springs + pools] + [tuple(p) for p in np.argwhere(near).tolist()]
    seeds = [p for p in dict.fromkeys(seeds) if not V.is_(tlib.is_built)[p]]
    seeds = [p for p in seeds if near[p] or soft_[p]]                    # never inside rock that may not move
    lev = flow(soft_, still & ~near, seeds)
    for p, v in lev.items():
        new[p] = V.i(f"minecraft:water[level={v}]")
        up_ = (p[0] + 1, p[1], p[2])
        if up_ not in lev and soft_[up_]:
            new[up_] = V.i(M.AIR)
    off = M.box(bed.astype(float), 2) > 0
    print("off the beds", [(p[2] + V.x0, p[0] + M.Y0, p[1] + V.z0, v) for p, v in lev.items() if not off[p[1], p[2]]][::6], flush=True)
    info.update(stream_cells=len(lev), stream_springs=len(springs), pool_cells=len(pools), lowest_stream=min(p[0] for p in lev) + M.Y0,
                stream_cells_off_the_beds=int(sum(not M.box(bed.astype(float), 2)[p[1], p[2]] > 0 for p in lev)))
    sel = sel | cut
    info.update(M.save(V, new, out, "redesign 3 Canaat: picture plan"))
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
        render3d.pair(*ims, Path(a.views) / f"9_redesign3_canaat_{v}_before_planned.png", ("now on live", "planned, not placed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
