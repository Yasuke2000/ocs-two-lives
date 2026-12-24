"""Redesigns for the areas whose phase 2 was undone on 22/12/2026. PLANS AND PICTURES ONLY; placing needs the owner's yes.

Not a rule per column: a few ridges are drawn by hand (polylines with heights), the surface is what their flanks carry,
broken by gullies and ledges, and it only replaces the parts of the restored mountain that look made.

  canaat     the Dragon's Nest stands on a drum with a sheer, striped wall 100 to 190 high. Its rim becomes the broken rim of
             an old crater and spurs run down from it to the pass, the sea side and the eastern valley; the plate, the nest,
             the pass road and its trail stay. The boulder floating over the Canaat's south summit becomes a horn.
  eldorado   the smooth dome of the volcano gets a main crest, spurs with gullies between them and a broken summit; the
             straight calcite stripe goes; the crater marker and the road stay.

    python tools/terrain/redesign.py canaat|eldorado --src <dir of .mca> --out <plan dir> [--views dir]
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

AREAS = {
    "canaat": dict(
        box=(230, -2110, 780, -1560), view=(60, -2170, 800, -1440), snowline=214, tree_line=190, ledge=0.7, trees=0.06,
        # polylines (x, z, y) from the rim outwards; the last number is the steepness of the flanks
        ridges=[
            ([(668, -1962, 291), (694, -1984, 236), (716, -2006, 176), (738, -2024, 112), (752, -2034, 74)], 1.5),
            ([(692, -1908, 300), (724, -1914, 232), (752, -1908, 172), (776, -1896, 118)], 1.45),
            ([(696, -1866, 276), (728, -1856, 214), (758, -1842, 150), (780, -1832, 112)], 1.5),
            ([(590, -1788, 294), (598, -1762, 236), (590, -1732, 204), (604, -1700, 178)], 1.35),
            ([(530, -1798, 299), (516, -1772, 242), (522, -1742, 222), (500, -1712, 206)], 1.35),
            ([(482, -1836, 288), (464, -1816, 250), (452, -1790, 232)], 1.4),
            ([(494, -1978, 280), (474, -1998, 206), (456, -2016, 140), (442, -2030, 84)], 1.6),
            ([(556, -2002, 301), (548, -2026, 206), (536, -2042, 124), (528, -2054, 70)], 1.75),
            ([(622, -2010, 293), (630, -2032, 196), (640, -2048, 108)], 1.75),
            # the rim itself, broken into crests between the notches
            ([(488, -1984, 286), (520, -2000, 270), (556, -2008, 314), (588, -2014, 276), (622, -2016, 304),
              (652, -1996, 270), (674, -1968, 306), (694, -1938, 272), (700, -1908, 315), (708, -1886, 272), (702, -1862, 292)], 1.15),
            ([(474, -1836, 300), (496, -1806, 274), (530, -1792, 313), (562, -1782, 274), (590, -1782, 306)], 1.15),
            # the horn on the south summit
            ([(290, -1628, 262), (300, -1652, 308), (318, -1678, 272), (322, -1700, 256)], 1.7),
        ],
        horn=(300, -1652, 34), plate=(594, -1908, 88), cut=0,
        views={"south": ((470, 330, -1500), (560, 205, -1850), 66), "north": ((470, 260, -2230), (560, 180, -1960), 70),
               "east": ((900, 260, -1760), (620, 195, -1900), 62), "above": ((560, 520, -1560), (540, 200, -1850), 62), "horn": ((440, 330, -1500), (330, 235, -1690), 62)}),
    "eldorado": dict(
        box=(-4720, 3190, -4110, 3570), view=(-4860, 3040, -4100, 3700), snowline=None, tree_line=140, ledge=0.35, trees=0.018,
        ridges=[
            # main crest, west foot to the summit and on to the east
            ([(-4682, 3392, 74), (-4648, 3376, 124), (-4610, 3352, 184), (-4574, 3352, 214), (-4530, 3344, 246), (-4496, 3338, 270),
              (-4470, 3330, 256), (-4440, 3322, 262), (-4404, 3318, 238)], 1.25),
            # spurs to the north
            ([(-4574, 3352, 214), (-4584, 3314, 166), (-4604, 3278, 112), (-4618, 3252, 74)], 1.25),
            ([(-4530, 3344, 246), (-4524, 3304, 188), (-4540, 3266, 128), (-4548, 3232, 76)], 1.25),
            ([(-4470, 3330, 256), (-4462, 3294, 200), (-4474, 3254, 136), (-4470, 3218, 78)], 1.25),
            # spurs to the south
            ([(-4610, 3352, 184), (-4616, 3392, 142), (-4632, 3432, 92), (-4636, 3452, 70)], 1.2),
            ([(-4552, 3350, 228), (-4550, 3396, 176), (-4566, 3440, 120), (-4572, 3482, 72)], 1.2),
            ([(-4506, 3342, 262), (-4498, 3390, 204), (-4508, 3438, 146), (-4500, 3496, 76)], 1.2),
        ],
        horn=None, plate=None, cut=26, soft=(-4540, 3340, -4370, 3470, 34),
        views={"north": ((-4600, 230, 3080), (-4540, 140, 3340), 66), "south": ((-4640, 220, 3640), (-4530, 140, 3370), 66),
               "west": ((-4850, 190, 3330), (-4580, 135, 3350), 62), "above": ((-4640, 430, 3560), (-4520, 130, 3350), 60)}),
}


def ridge_surface(X, Z, pts, slope, V):
    """height carried by one ridge: its crest line minus the flanks (steep below the crest, easing out)"""
    best = np.full(X.shape, -1e3)
    for (ax, az, ay), (bx, bz, by) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        d = np.hypot(X - ax - t * dx, Z - az - t * dz)
        fall = slope * (1.25 * np.minimum(d, 16) + 1.0 * np.clip(d - 16, 0, 26) + 0.72 * np.clip(d - 42, 0, None))
        best = np.maximum(best, ay + t * (by - ay) - fall)
    return best


def distance(m, n):
    d = np.full(m.shape, float(n))
    cur = m.copy()
    d[cur] = 0
    for k in range(1, n):
        p = np.pad(cur, 1)
        cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        if k % 2 == 0:
            p = np.pad(cur, 1)
            cur = cur | p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
        d[cur & (d == n)] = k
    return d


def plan(name, src, out):
    A = AREAS[name]
    V = M.Vol(*A["box"], src)
    X, Z = V.X, V.Z
    XF, ZF = X.astype(float), Z.astype(float)
    now = V.ground()
    n = M.vnoise
    wx = XF + 9 * n(XF, ZF, 37.0, 201) + 4 * n(XF, ZF, 14.0, 202) + 1.5 * n(XF, ZF, 5.0, 203)
    wz = ZF + 9 * n(XF, ZF, 37.0, 204) + 4 * n(XF, ZF, 14.0, 205) + 1.5 * n(XF, ZF, 5.0, 206)
    T = np.full(X.shape, -1e3)
    for k, (pts, slope) in enumerate(A["ridges"]):
        T = np.maximum(T, ridge_surface(wx, wz, pts, slope * (1 + 0.12 * n(XF, ZF, 50.0, 210 + k)), V))
    if A["plate"]:        # the drum's own wall leans back into cliffs and steep chutes between the spurs
        cx, cz, r = A["plate"]
        top = (now > 258) & (np.hypot(XF - cx, ZF - cz) < 135)
        dw = distance(top, 110) + 5 * n(XF, ZF, 16.0, 220) + 2 * n(XF, ZF, 6.0, 221)
        steep = 2.1 + 1.0 * n(XF, ZF, 44.0, 222)
        wall = 266 - np.clip(dw, 0, None) * 0.9 - np.clip(dw - 5, 0, 22) * steep - np.clip(dw - 27, 0, None) * 0.75
        T = np.maximum(T, np.where(dw < 100, wall, -1e3))
    # crests are uneven, gullies run down the flanks
    body = M.smooth((T - now + 14) / 22)
    relief = 26 * np.abs(n(wx, wz, 30.0, 234)) + 12 * np.abs(n(wx, wz, 12.0, 235)) - 13
    tall = M.smooth((T - now - 12) / 40) * body
    T = T + body * (5 * n(wx, wz, 19.0, 230) + 2 * n(XF, ZF, 7.0, 231)) + (tall if A["plate"] else M.smooth((np.maximum(T, now) - 90) / 40) * body) * (relief if not A["plate"] else 11 * np.abs(n(wx, wz, 23.0, 234)) - 5)
    if A["plate"]:        # on the tall outer flanks ribs and chutes run straight down, away from the plate
        cx, cz, _ = A["plate"]
        a, rad = np.arctan2(ZF - cz, XF - cx), np.hypot(XF - cx, ZF - cz)
        arc = a * 118 + 5 * n(XF, ZF, 24.0, 245)
        rib = np.abs(n(arc, rad * 0.22, 27.0, 246)) + 0.45 * np.abs(n(arc, rad * 0.35, 11.0, 247))
        relief = 62 * rib - 30
        T = T + tall * np.clip((rad - 100) / 14, 0, 1) * relief
    gully = np.clip(1 - np.abs(n(wx, wz, 27.0, 232)) * 4.5, 0, 1)
    T = T - 8 * gully * body
    T = T * (1 - body) + M.ledges(T, XF, ZF, 15.0, A["ledge"], 233) * body
    base = now.astype(float)
    if A["cut"]:          # the old smooth face may sink to the new surface, never deeper than `cut`
        low = np.maximum(T, base - A["cut"] * M.smooth((base - 86) / 40))
        s = M.smooth((base - 84) / 26)
        base = base * (1 - s) + np.minimum(base, low) * s
    if A["plate"]:        # chutes cut back into the drum between the spurs, so the rim is no circle any more
        cx, cz, r = A["plate"]
        a = np.arctan2(ZF - cz, XF - cx)
        rad = np.hypot(XF - cx, ZF - cz)
        chute = np.clip(1 - np.abs(n(a * 60 + 0.12 * rad + 3 * n(XF, ZF, 15.0, 242), rad * 0.10, 9.0, 243)) * 3.2, 0, 1)
        back = np.clip((rad - r - 7) / 12, 0, 1) * np.clip((145 - rad) / 20, 0, 1) * M.smooth((now - 150) / 50)
        base = base - 34 * M.smooth(chute) * back
    k = 3.0
    T = np.where(T > base - 18, base + k * np.logaddexp(0, (T - base) / k), base)
    # ---- what stays: roads, builds, water, receipt boxes, the plate
    from mask import load
    mask = load()[1](X, Z)
    Y = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    wet = (V.is_(lambda s: tlib.short(s) == "water" and ("level=0" in s or "[" not in s)) & (Y > now[None])).any(0)
    wet &= now < 66            # the sea and ponds stay; springs on the old walls go under the new rock
    built = V.is_(tlib.is_built)
    pin = ((mask & (1 | 4 | 16 | 64)) > 0) | wet | (built & (Y >= now[None] - 6)).any(0)
    if A["plate"]:
        cx, cz, r = A["plate"]
        pin |= np.hypot(XF - cx, ZF - cz) < r + 5 * n(XF, ZF, 22.0, 240)
    pin |= (X < V.x0 + 4) | (X > V.x0 + X.shape[1] - 5) | (Z < V.z0 + 4) | (Z > V.z0 + X.shape[0] - 5) | (now <= -999)
    # a road, a build or a stream gets a slope of 1.3 and more room further off; the sea may have cliffs. The plate itself
    # is no reason to stay low
    low = pin & ~wet & ~((now > 258) if A["plate"] else np.zeros(pin.shape, bool))
    g0 = np.maximum(now, 40).astype(np.float32)
    d = distance(low, 90)
    cap = M.sculpt.cone_from(g0, low, 1.3, up=True) + 2.6 * np.clip(M.box(d, 4) - 14, 0, None)
    if wet.any():
        cap = np.minimum(cap, M.sculpt.cone_from(np.maximum(g0, 62), wet, 3.4, up=True) + 4 * n(XF, ZF, 9.0, 244))
        d = np.minimum(d, distance(wet, 90))
    cap = cap + np.where(relief > 0, 1.0, 1.5) * relief * np.clip((d - 4) / 26, 0, 1)      # the limit has ribs too
    cap = np.where(d > 3, M.box(cap, 2), cap)
    T = np.where(T > now, np.minimum(T, np.maximum(cap, now)), T)
    T = np.where(d < 5, np.maximum(T, now - np.clip(d - 1, 0, None)), T)
    if A.get("soft"):     # the lowering starts at an uneven distance from a road or build and grows with it: no wall along the mask
        x1, z1, x2, z2, reach = A["soft"]
        near = distance(low, reach + 16)
        inside = np.clip(np.minimum.reduce([X - x1, x2 - X, Z - z1, z2 - Z]) / 12, 0, 1)
        f = M.smooth((near - 2 + 5 * n(XF, ZF, 13.0, 246) + 3 * n(XF, ZF, 6.0, 247)) / (reach * (1 + 0.35 * n(XF, ZF, 31.0, 248))))
        T = np.where(T < now, now - (now - T) * (1 - inside * (1 - f)), T)
    T = np.floor(T + 0.5).astype(int)
    sel = (np.abs(T - now) >= 2) & ~pin
    if A["horn"]:         # the boulder over the summit goes, the horn stands in its place
        cx, cz, r = A["horn"]
        rock = V.is_(lambda s: tlib.classify(s) == tlib.GROUND)
        near = np.hypot(XF - cx, ZF - cz) < r + 14
        # ground under the boulder: the top of the first solid run from below that has 6+ open cells over it
        openv = ~rock
        run = np.zeros(X.shape, int)
        under = now.copy()
        found = np.zeros(X.shape, bool)
        for y in range(225 - M.Y0, V.v.shape[0]):
            run = np.where(openv[y], run + 1, 0)
            hit = near & ~found & (run == 6) & (now > y + M.Y0)
            under[hit] = y + M.Y0 - 6
            found |= hit
        hx = np.full(X.shape, -1e3)
        pts, slope = A["ridges"][-1]
        hx = ridge_surface(wx, wz, pts, slope, V) + 3 * n(wx, wz, 11.0, 241)
        T = np.where(near & found, np.maximum(under, np.floor(hx + 0.5).astype(int)), T)
        joined = near & ~found & (now > 266) & (np.hypot(XF - cx, ZF - cz) < r)
        T = np.where(joined, np.maximum(262, np.floor(hx + 0.5).astype(int)), T)
        found |= joined
        sel |= near & (found | (np.abs(T - now) >= 2)) & ~pin
    T = np.where(sel, T, now)
    foot = M.smooth((12 - (T - now)) / 10) * (T > now) * (T < (A["snowline"] or 400) - 20)
    scree = foot * np.clip(0.55 + 0.7 * n(wx, wz, 24.0, 250), 0, 1)
    W = V.copy()
    W.__class__, W.X, W.Z = M.Vol, X, Z
    flow = V.is_(lambda s: tlib.short(s) in ("water", "lava", "bubble_column")) & sel[None] & (Y >= np.minimum(T, now)[None] - 6)
    W.v[flow] = V.i(M.AIR)
    new, info = M.shape(W, T, sel, scree=scree, tree_share=A["trees"], tree_line=A["tree_line"], seed=95, snowline=A["snowline"],
                        keep=built)
    info.update(M.save(V, new, out, f"redesign {name}: picture plan"))
    info.update(columns=int(sel.sum()), highest_added=int((T - now).max()), deepest_cut=int((now - T).max()),
                buildings_changed=int((built & (new != V.v)).sum()), road_cells=int(((new != V.v).any(0) & ((mask & 4) > 0)).sum()))
    (Path(out) / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(info), flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("area", choices=list(AREAS))
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--views")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--ss", type=int, default=1)
    a = ap.parse_args(argv)
    plan(a.area, a.src, a.out)
    if a.views:
        A = AREAS[a.area]
        W = render3d.Volume(*A["view"], a.src)
        P = W.copy().overlay(a.out)
        for v in a.only or A["views"]:
            e, t, f = A["views"][v]
            sun = (-0.55, 0.62, -0.56) if v in ("north", "east") else (-0.55, 0.62, 0.56)     # light on the side shown
            if v == "east":
                sun = (0.6, 0.62, 0.4)
            ims = [render3d.render(q, e, t, Path(a.out) / f"{v}_{s}.png", fov=f, size=(1200, 800), ss=a.ss, sun=sun)
                   for q, s in ((W, "now"), (P, "planned"))]
            render3d.pair(*ims, Path(a.views) / f"5_redesign_{a.area}_{v}_before_planned.png", ("restored, now on live", "planned, not placed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
