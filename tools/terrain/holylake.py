"""The Great Holy Mountain lake redesigned. PLAN AND PICTURES ONLY; placing needs the owner's yes.

The design raster dug the lake (surface y 67) straight down through the volcano's flank: a pit with walls up to 138 high,
and phase 2 (pieces p2a4*) put scree cones in front of it. This plan takes the pit out of the mountain and puts a lake in
that the slope can carry:
  mountain  the flank as if the pit were not there: the rim's own slopes carried across the hole (massif.inpaint)
  cirque    carved into it: a headwall of cliffs and ledges under the snow, scree fans, meadow and spruces on the south
  tarn      210 x 75 blocks, surface y 107, the height where the southern slope has its lowest lip
  fall      3 wide, 40 high, over the lip into what stays of the old lake (surface y 67, the eastern part)
Kept: Velgrynd's cone, its stair, the summit plate (r 80) and paths, roads. The phase 2 pieces in the box are taken back.

    python tools/terrain/holylake.py --live <dir .mca> --before <dir of .mca before phase 2> --out <plan dir> [--views dir]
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

BOX = (3230, -1470, 3720, -1030)
VIEW = (3080, -1535, 3820, -930)
L1, L2 = 107, 67
TARN = [(3392, -1178), (3404, -1191), (3430, -1196), (3462, -1190), (3492, -1194), (3524, -1187), (3556, -1184), (3580, -1176),
        (3591, -1166), (3586, -1152), (3566, -1143), (3540, -1141), (3514, -1133), (3482, -1131), (3452, -1126), (3424, -1131),
        (3402, -1145), (3390, -1161)]
POOL = [(3606, -1169), (3614, -1172), (3622, -1180), (3640, -1188), (3664, -1186), (3682, -1178), (3682, -1136), (3664, -1134),
        (3642, -1140), (3626, -1150), (3614, -1159), (3606, -1161)]
FALL_Z = (-1166, -1164)
LIP_X = 3604              # last column of the upper stream; the fall stands at LIP_X + 1


def rise(d, steep, X, Z, seed):
    """height over the water at distance d: beach, scree, then the wall"""
    w = 5 * M.vnoise(X, Z, 23.0, seed)
    return 0.45 * np.clip(d, 0, 4) + 0.8 * np.clip(d - 4, 0, 9 + w) + steep * np.clip(d - 13 - w, 0, None)


def plan(live, before, out):
    V = M.Vol(*BOX, live)
    U = M.Vol(*BOX, before, names=V.names)
    X, Z = U.X, U.Z
    XF, ZF = X.astype(float), Z.astype(float)
    inner = (X >= 3250) & (X <= 3700) & (Z >= -1450) & (Z <= -1050)
    wat = U.is_(lambda n: tlib.short(n) == "water")
    g0 = U.ground()
    Y = np.arange(U.v.shape[0])[:, None, None] + M.Y0
    lake = (wat[L2 - M.Y0]) & (X < 3690) & (Z > -1240) & (Z < -1095) & (X > 3310)
    # the hole: the lake, its walls and the fins on its rim
    hole = M.sculpt.minmax_filter(lake.astype(np.uint8), 20, np.max) > 0
    hole |= (M.sculpt.minmax_filter(lake.astype(np.uint8), 34, np.max) > 0) & (Z < -1200)
    hole |= (X >= 3276) & (X <= 3345) & (Z >= -1256) & (Z <= -1104)         # the notch at the west end
    hole &= (Z > -1266) & (X < 3688)
    edge = M.box(hole.astype(float), 3) > 0
    R = M.inpaint(g0, hole)
    R = R + M.smooth(M.box(hole.astype(float), 8) * 1.6 - 0.5) * (5 * M.vnoise(XF, ZF, 34.0, 3) + 2 * M.vnoise(XF, ZF, 12.0, 4))
    wx = XF + 5 * M.vnoise(XF, ZF, 27.0, 5) + 1.8 * M.vnoise(XF, ZF, 8.0, 6)
    wz = ZF + 5 * M.vnoise(XF, ZF, 27.0, 7) + 1.8 * M.vnoise(XF, ZF, 8.0, 8)
    near = np.abs(XF - 3604) < 14       # no warp at the lip and the fall
    wx, wz = np.where(near, XF, wx), np.where(near, ZF, wz)
    d1, d2 = M.poly_dist(wx, wz, TARN), M.poly_dist(wx, wz, POOL)
    north = M.smooth((-1160 - ZF) / 40)
    s1 = 1.05 + 1.15 * north + 0.25 * M.vnoise(XF, ZF, 40.0, 9)
    c1 = L1 + 1 + rise(d1, s1, XF, ZF, 10)
    c2 = L2 + 1 + rise(d2, 1.5 + 0.8 * north, XF, ZF, 11)
    T = np.minimum(R, np.minimum(c1, c2))
    # rock: buttresses and ledges where the cirque cuts into the mountain
    cutd = M.smooth((R - T) / 10) * M.smooth((np.minimum(d1, d2) - 12) / 14)
    T = T + cutd * (15 * np.abs(M.vnoise(wx, wz * 0.45, 30.0, 12)) - 5 + 5 * M.vnoise(wx, wz, 13.0, 16)
                    + 1.4 * M.vnoise(XF, ZF, 5.0, 13))
    T = T * (1 - cutd) + M.ledges(T, XF, ZF, 15.0, 0.8, 14) * cutd
    T = np.minimum(T, np.maximum(R, 60) + 2)
    # the tarn's rim holds its water everywhere; the lip is a rock sill
    T = np.where((d1 >= 0) & (d1 < 9) & (d2 > 0), np.maximum(T, L1 + 1 + 0.25 * np.clip(d1, 0, None)), T)
    # the lip: a V-notch in a rock step, with spurs of uneven reach beside the fall (no flat dam face)
    side = np.abs(ZF + 1165)
    off = np.clip(side - 2, 0, None)
    crest = L1 + 1 + 0.75 * off + np.clip(off / 5, 0, 1) * (2.5 * M.vnoise(XF, ZF, 6.0, 41) + 2)
    front = LIP_X + np.clip(off / 3, 0, 1) * (3.5 + 4.5 * M.vnoise(XF * 0.3, ZF, 5.5, 42) + 0.22 * off)
    step = crest - np.clip(XF - front, 0, None) * (3.1 + 1.5 * M.vnoise(XF, ZF, 7.0, 43)) \
        - np.clip(side - 15, 0, None) * 1.3
    zone = (X >= 3588) & (X <= 3634) & (side <= 34) & (d1 >= 0)
    T = np.where(zone & (d2 > 0), np.maximum(T, np.maximum(step, 0)), T)
    T = np.where((X >= 3590) & (X <= LIP_X) & (side > 2) & (side <= 24) & (d1 >= 0), np.maximum(T, np.maximum(L1 + 1, np.minimum(crest, T + 8))), T)
    T = np.where((X >= 3584) & (X <= LIP_X) & (side <= 1.5) & (d1 >= 0), L1 - 1, T)
    # beds
    T = np.where(d1 < 0, L1 - 1 - np.minimum(11, 0.55 * -d1), T)
    T = np.where((d2 < 0) & ~lake, L2 - 2 - np.minimum(7, 0.6 * -d2), T)
    # the rock face behind the fall
    T = np.where((X > LIP_X) & (X <= LIP_X + 5) & (np.abs(Z + 1165) <= 2), np.minimum(T, L2 - 4), T)
    k = M.smooth(M.box((hole | edge).astype(float), 5) * 1.4 - 0.15)
    Tn = np.where(hole | edge, T, g0 + (T - g0) * k)
    Tn = np.where((d1 < 9) | (d2 < 2), T, Tn)
    changed = (hole | edge | (np.abs(Tn - g0) > 1.5)) & (k > 0.02) | (d1 < 0)
    from mask import load
    road = (load()[1](X, Z) & 4) > 0
    plate = np.hypot(X - 3350, Z + 1350) <= 81
    keepold = (d2 < 0) & lake
    sel = changed & ~road & ~plate & ~keepold & inner
    Tn = np.floor(Tn + 0.5).astype(int)
    Tn = np.where(sel, Tn, g0)
    W = U.copy()
    W.X, W.Z = X, Z
    # old lake water outside the pool and the springs on the old walls go
    gone = wat & (sel & ~keepold)[None] & (Y >= 44)
    # lava (and any other flow) in rock that goes would hang in the air
    flow = U.is_(lambda n: tlib.short(n) in ("lava", "bubble_column") or n.startswith("minecraft:water"))
    gone |= flow & (sel & ~keepold)[None] & (Y >= np.minimum(Tn, g0)[None] - 4)
    W.v[gone] = V.i(M.AIR)
    W.__class__ = M.Vol
    scree = np.where(sel, np.clip(1.3 - np.abs(np.minimum(d1, d2) - 10) / 11, 0, 1) * (0.55 + 0.7 * M.vnoise(wx, wz, 22.0, 15)), 0)
    new, info = M.shape(W, Tn, sel, scree=scree, tree_share=0.10, tree_line=168, seed=70, snowline=172,
                        bare=(d1 < 1.5) | (d2 < 1.5))
    wid, air = V.i("minecraft:water[level=0]"), V.i(M.AIR)
    col = (Y > Tn[None]) & (Y <= L1) & ((d1 < 0) & sel)[None]
    new[col] = wid
    cove = (X > LIP_X) & (X <= LIP_X + 6) & (np.abs(Z + 1165) <= 3)
    new[(Y > Tn[None]) & (Y <= L2) & (((d2 < 0) | cove) & sel)[None]] = wid
    # bed of sand and gravel
    for z in range(FALL_Z[0], FALL_Z[1] + 1):
        a = z - U.z0
        for x in range(3584, LIP_X + 1):
            b = x - U.x0
            if d1[a, b] >= 0:
                new[L1 - M.Y0:L1 - M.Y0 + 12, a, b] = air
                new[L1 - M.Y0, a, b] = wid
                new[L1 - 1 - M.Y0, a, b] = V.i("minecraft:stone")
        b = LIP_X + 1 - U.x0
        new[L2 + 1 - M.Y0:L1 - M.Y0 + 12, a, b] = air
        new[L1 - M.Y0, a, b] = V.i("minecraft:water[level=1]")
        new[L2 + 1 - M.Y0:L1 - M.Y0, a, b] = V.i("minecraft:water[level=8]")
    # outside the design the box goes back to its state before phase 2
    back = ~inner
    new[:, back] = V.v[:, back]
    # checks: every still water cell has solid or water beside and under it
    src = new == wid
    def beside_air(ids):
        e = V.is_(lambda n: tlib.short(n) in ("air", "cave_air"), ids)
        return e[1:, :-2, 1:-1] | e[1:, 2:, 1:-1] | e[1:, 1:-1, :-2] | e[1:, 1:-1, 2:] | e[:-1, 1:-1, 1:-1]
    openside = src[1:, 1:-1, 1:-1] & beside_air(new) & ~((U.v == wid)[1:, 1:-1, 1:-1] & beside_air(U.v))
    # an opening left beside new still water (an old cave or a gap in the bank) is closed with stone
    closed = 0
    for y, z, x in zip(*np.nonzero(openside)):
        y, z, x = y + 1, z + 1, x + 1
        for a, b, c in ((y, z - 1, x), (y, z + 1, x), (y, z, x - 1), (y, z, x + 1), (y - 1, z, x)):
            if tlib.short(V.names.names[new[a, b, c]]) in ("air", "cave_air"):
                new[a, b, c] = V.i("minecraft:stone")
                closed += 1
    info["gaps_closed"] = closed
    openside = (new == wid)[1:, 1:-1, 1:-1] & beside_air(new) & ~((U.v == wid)[1:, 1:-1, 1:-1] & beside_air(U.v))
    info["open_water_cells"] = int(openside.sum())
    if openside.any():
        y, z, x = np.nonzero(openside)
        info["open_at"] = [(int(x[q] + U.x0 + 1), int(y[q] + M.Y0 + 1), int(z[q] + U.z0 + 1)) for q in range(0, len(x), max(1, len(x) // 6))][:6]
    info.update(M.save(V, new, out, "Great Holy Mountain: cirque with a tarn"))
    info["tarn_columns"] = int(((d1 < 0) & sel).sum())
    (Path(out) / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(info), flush=True)


VIEWS = {"fall": ((3660, 100, -1140), (3600, 88, -1166), 70), "above": ((3450, 420, -960), (3440, 160, -1240), 68), "lake": ((3590, 190, -1030), (3450, 140, -1200), 72),
         "shore": ((3572, 125, -1146), (3440, 158, -1215), 80), "east": ((3790, 170, -1120), (3560, 120, -1190), 62)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--live", required=True)
    ap.add_argument("--before", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--views")
    ap.add_argument("--only", nargs="*", default=list(VIEWS))
    ap.add_argument("--with-live", action="store_true")
    ap.add_argument("--ss", type=int, default=1)
    a = ap.parse_args(argv)
    plan(a.live, a.before, a.out)
    if a.views:
        W = render3d.Volume(*VIEW, a.live)
        for tag in (("live", "planned") if a.with_live else ("planned",)):
            if tag == "planned":
                W.overlay(a.out)
            for n in a.only:
                e, t, f = VIEWS[n]
                render3d.render(W, e, t, Path(a.views) / f"{n}_{tag}.png", fov=f, size=(1200, 800), ss=a.ss)
    return 0


if __name__ == "__main__":
    sys.exit(main())
