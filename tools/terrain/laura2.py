"""Laura's massif, second design (the owner: keep the idea, but thicker and backed): a few broad, irregular spires with
shoulders rising from one mountain mass. PLAN AND PICTURES ONLY; placing needs the owner's yes.

The 123 needles and the two slabs beside the fall are replaced by one designed surface on the natural ground as it was
before the needles (laura_v3's own capture, before3.npz):
  mass    a mountain shoulder that grows out of the high ground in the north, irregular outline, falling in cliffs, then
          at about 1:1, then scree into the old slopes
  spires  eleven of them, 40 to 60 blocks wide at the root, each with its own leaning outline, summit and shoulder
  ledges  tilted beds break the faces into cliffs and green ledges (massif.ledges)
Kept as they are: the spring basin and its rim, the waterfall, the cleft floor and the plunge pool, the basin floor with
the garden, the palace, terraces, tower, village, roads (z >= 1127 in the basin), the lake and 5 blocks round it.

    python tools/terrain/laura2.py --src <dir of .mca> --before3 <laura_v3/before3.npz> --out <plan dir> [--views dir]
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

BOX = (1130, 850, 1530, 1150)
VIEW = (1080, 640, 1660, 1400)
# cx, cz, summit y, root radius, shoulder side (angle in degrees, 90 = south), shoulder height share
SPIRES = [(1318, 1074, 258, 27, 130, 0.62), (1371, 1068, 286, 31, 60, 0.66), (1285, 1046, 243, 26, 200, 0.55),
          (1249, 1034, 272, 30, 160, 0.60), (1408, 1036, 247, 27, 10, 0.58), (1224, 990, 226, 25, 180, 0.6),
          (1436, 996, 228, 24, 330, 0.6), (1345, 1012, 278, 29, 250, 0.7), (1299, 984, 284, 32, 220, 0.62),
          (1391, 972, 263, 30, 320, 0.6), (1256, 948, 244, 27, 200, 0.6)]
OUTLINE = [(1247, 925), (1226, 946), (1211, 972), (1214, 1003), (1233, 1022), (1236, 1046), (1262, 1060), (1276, 1074),
           (1300, 1080), (1312, 1094), (1330, 1099), (1351, 1099), (1372, 1092), (1390, 1077), (1404, 1066), (1424, 1046),
           (1431, 1022), (1444, 1008), (1441, 985), (1424, 968), (1418, 940), (1398, 922), (1350, 915), (1300, 918)]


def base_ground(path, V):
    """the natural ground before the needles on V's columns (V's own ground where the capture does not reach)"""
    d = np.load(path, allow_pickle=True)
    arr, pal = d["arr"], [str(p) for p in d["pal"]]
    g = np.array([tlib.classify(p if ":" in p else "minecraft:" + p) == tlib.GROUND for p in pal])[arr]
    top = np.where(g.any(0), g.shape[0] - 1 - np.argmax(g[::-1], 0) + int(d["y0"]), -999)
    out = V.ground().copy()
    x0, z0 = int(d["x0"]), int(d["z0"])
    a = np.s_[max(z0, V.z0) - V.z0:min(z0 + top.shape[0], V.z0 + out.shape[0]) - V.z0,
              max(x0, V.x0) - V.x0:min(x0 + top.shape[1], V.x0 + out.shape[1]) - V.x0]
    b = np.s_[max(z0, V.z0) - z0:min(z0 + top.shape[0], V.z0 + out.shape[0]) - z0,
              max(x0, V.x0) - x0:min(x0 + top.shape[1], V.x0 + out.shape[1]) - x0]
    out[a] = np.where(top[b] > -999, top[b], out[a])
    return out


def design(V, base):
    """-> (T float, weight of the scree at the feet 0..1)"""
    X, Z = V.X.astype(float), V.Z.astype(float)
    wx = X + 7 * M.vnoise(X, Z, 31.0, 1) + 3.0 * M.vnoise(X, Z, 11.0, 2) + 1.2 * M.vnoise(X, Z, 4.5, 8)
    wz = Z + 7 * M.vnoise(X, Z, 31.0, 3) + 3.0 * M.vnoise(X, Z, 11.0, 4) + 1.2 * M.vnoise(X, Z, 4.5, 9)
    d = M.poly_dist(wx, wz, OUTLINE)
    crest = 188 + 16 * M.vnoise(X, Z, 70.0, 5) + 7 * M.vnoise(X, Z, 24.0, 6) + 0.10 * (1010 - Z)
    out = np.clip(d, 0, None)
    # cliffs first (2.6:1 over ~20 blocks), a bench, then 1.7:1, then scree at 1.05:1 into the old slopes
    w = 4 * M.vnoise(X, Z, 38.0, 16)
    fall = 2.6 * np.minimum(out, 20 + w) + 0.7 * np.clip(out - 20 - w, 0, 7) + 1.7 * np.clip(out - 27 - w, 0, 22) \
        + 1.05 * np.clip(out - 49 - w, 0, None)
    mass = crest - fall + 0.25 * np.clip(-d, 0, 40)
    T = mass
    for k, (cx, cz, top, r, ang, sh) in enumerate(SPIRES):
        dx, dz = wx - cx, wz - cz
        a = np.arctan2(dz, dx)
        rr = r * (1 + 0.16 * np.cos(2 * a + k) + 0.10 * np.cos(3 * a + 2.1 * k) + 0.07 * np.cos(5 * a + 0.7 * k))
        u = np.hypot(dx, dz) / rr
        root = np.maximum(crest - 6, 150)
        # summit, upper cliff, shoulder bench, lower cliff, root
        f = np.interp(u, [0, 0.14, 0.30, 0.52, 0.66, 0.92, 1.15, 1.5], [1.0, 0.95, 0.83, 0.50, 0.44, 0.14, 0.0, -0.5])
        s = root + (top - root) * f
        # the shoulder: a second, lower and wider summit on one side
        ar = np.radians(ang)
        v = np.hypot(dx - np.cos(ar) * r * 0.55, dz - np.sin(ar) * r * 0.55) / (0.62 * rr)
        s2 = root + (top - root) * sh * np.interp(v, [0, 0.35, 0.6, 1.0, 1.4], [1.0, 0.93, 0.55, 0.12, -0.5])
        T = np.maximum(T, np.maximum(s, s2))
    inner = M.smooth((T - base - 4) / 26)
    T = T + inner * (2.2 * M.vnoise(X, Z, 13.0, 11) + 1.0 * M.vnoise(X, Z, 5.0, 12))
    T = T * (1 - inner) + M.ledges(T, X, Z, 14.0, 0.85, 13) * inner
    # gullies run down the outer faces
    g = np.clip(1 - np.abs(M.vnoise(wx, wz, 21.0, 14)) * 5, 0, 1)
    T = T - 7 * g * inner * np.clip(out / 10, 0, 1)
    # scree lies in fans under the gullies and at the break of slope, not everywhere
    fan = 0.5 + 0.6 * M.vnoise(wx, wz, 26.0, 15)
    return T, M.smooth((out - 22) / 14) * np.clip(fan, 0, 1)


def plan(src, before3, out):
    V = M.Vol(*BOX, src)
    X, Z = V.X, V.Z
    now = V.ground()
    base = base_ground(before3, V)
    T, scree = design(V, base)
    XF, ZF = X.astype(float), Z.astype(float)
    # blend into the old ground: a soft maximum, so the scree fades out instead of ending in a line
    k = 5.0
    T = np.where(T > base - 25, base + k * np.logaddexp(0, (T - base) / k), base)
    # the basin: cliffs end in a scree foot at the basin wall, nothing south of it or in front of the pool
    basin = (X >= 1284) & (X <= 1394)
    foot = 69 + np.clip(1127 - Z, 0, None) * (1.0 + 0.35 * M.vnoise(XF, ZF, 17.0, 31)) \
        + 2.6 * np.clip(1127 - 7 - Z + 4 * M.vnoise(XF, ZF, 9.0, 32), 0, None)
    # round the fall (lip y 206 at z 1101, pool at z 1129) the face has to be steep: spurs of uneven reach, no slabs
    side = np.abs(X - 1340)
    k = 5.4 + 1.6 * M.vnoise(XF, ZF * 0.25, 7.5, 33) + 0.8 * M.vnoise(XF, ZF, 4.0, 34)
    spur = 70 + np.clip(1126 + 2.5 * M.vnoise(XF, ZF, 6.0, 35) - Z, 0, None) * k
    foot = np.where(side < 34, np.maximum(foot, spur - 2.2 * np.clip(side - 12, 0, None)), foot)
    T = np.where(basin & (Z >= 1085), np.minimum(T, np.maximum(foot, 69)), T)
    scree = np.where(basin & (Z >= 1116), np.maximum(scree, 0.7), scree)
    # pinned: spring basin, cleft, pool, everything built, the lake and the stream
    wet = V.is_(lambda n: tlib.short(n) == "water")
    surf = np.zeros(X.shape, bool)
    Yv = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    surf = (wet & (Yv > now[None])).any(0)
    near = surf.copy()
    for _ in range(4):
        p = np.pad(near, 1)
        near |= p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    spring = (X >= 1331) & (X <= 1349) & (Z >= 1090) & (Z <= 1101)
    cleft = (X >= 1334) & (X <= 1346) & (Z >= 1089) & (Z <= 1150)
    built = V.is_(tlib.is_built).any(0)
    pb = built.copy()
    for _ in range(3):
        p = np.pad(pb, 1)
        pb |= p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    pb &= ~((X >= 1215) & (X <= 1445) & (Z >= 930) & (Z <= 1120))      # single odd blocks inside the old needle field
    from mask import load
    road = (load()[1](X, Z) & 4) > 0
    for _ in range(5):
        p = np.pad(road, 1)
        road |= p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    road &= ~basin
    pin = cleft | spring | road | pb | (basin & (Z >= 1127)) | (near & ~((Z >= 1084) & (Z <= 1126) & (np.abs(X - 1340) < 40))) \
        | (Z > 1146) | (X < 1134) | (X > 1526) | (Z < 854)
    # the rock beside the spring stays above its water (y 206) and the new faces close on the cleft walls
    rim = 209 + 3 * M.vnoise(XF, ZF, 5.0, 36) - 3.2 * np.clip(side - 10, 0, None) - 6 * np.clip(Z - 1101, 0, None)
    T = np.where((side <= 26) & (Z >= 1086) & (Z <= 1112), np.maximum(T, rim), T)
    # close to a pinned column (road, water, building) the surface rises at 1.25:1 at most; from 22 blocks on it is free
    edge = pin & ~cleft & ~spring & ~(basin & (Z >= 1127))
    dist = np.full(X.shape, 80.0)
    cur = edge.copy()
    dist[cur] = 0
    for n in range(1, 80):
        p = np.pad(cur, 1)
        cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        if n % 2 == 0:
            p = np.pad(cur, 1)
            cur = cur | p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        dist[cur & (dist == 80.0)] = n
    cap = M.sculpt.cone_from(now.astype(np.float32), edge, 1.25, up=True) + 3.2 * np.clip(M.box(dist, 4) - 22, 0, None)
    cap = np.where(dist > 3, M.box(cap, 3), cap) + 3.5 * M.vnoise(XF, ZF, 12.0, 38) * np.clip(dist / 12, 0, 1)
    T = np.minimum(T, np.maximum(cap, base))
    # the needle stumps on the spring's rim go down to the rim
    trim = (spring | cleft) & (Z <= 1103) & (now > 212) & ~surf
    T = np.where(trim, 209 + 1.5 * M.vnoise(XF, ZF, 4.0, 37), T)
    pin = pin & ~trim
    T = np.floor(T + 0.5).astype(int)
    touched = (np.abs(now - base) > 1) | (T > base + 1)
    sel = touched & ~pin
    T = np.where(sel, np.maximum(T, 60), now)
    new, info = M.shape(V, T, sel, scree=np.where(sel, scree, 0), tree_share=0.32, seed=90)
    # the leftovers of laura_v3's needles under the new ground need nothing; count the result
    info.update(M.save(V, new, out, "laura2: broad spires on one mass"))
    info["columns"] = int(sel.sum())
    (Path(out) / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8", newline="\n")
    np.savez_compressed(Path(out) / "surface.npz", T=T, sel=sel, now=now, base=base, x0=V.x0, z0=V.z0)
    print(json.dumps(info), flush=True)
    return V, new


VIEWS = {"south": ((1340, 150, 1395), (1340, 152, 1100), 62), "village": ((1341, 90, 1366), (1340, 140, 1110), 62),
         "above": ((1215, 400, 1330), (1338, 130, 1040), 58), "southeast": ((1560, 190, 1290), (1345, 165, 1040), 58)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--before3", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--views")
    ap.add_argument("--only", nargs="*", default=list(VIEWS))
    ap.add_argument("--before", action="store_true", help="render the unplanned state too")
    ap.add_argument("--ss", type=int, default=1)
    a = ap.parse_args(argv)
    plan(a.src, a.before3, a.out)
    if a.views:
        W = render3d.Volume(*VIEW, a.src)
        if a.before:
            for n in a.only:
                e, t, f = VIEWS[n]
                render3d.render(W, e, t, Path(a.views) / f"{n}_before.png", fov=f, size=(1200, 800), ss=a.ss)
        W.overlay(a.out)
        for n in a.only:
            e, t, f = VIEWS[n]
            render3d.render(W, e, t, Path(a.views) / f"{n}_planned.png", fov=f, size=(1200, 800), ss=a.ss)
    return 0


if __name__ == "__main__":
    sys.exit(main())
