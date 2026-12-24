"""The rock round the Dwargon gate. PLAN AND PICTURES ONLY; placing needs the owner's yes (the gate stands in the dwargon
receipt box and over the carve).

Source (dwargon.json, ep. 4): a steep, pointed sandstone peak with ridges on both sides, the pale gate at its foot, no snow,
no trees on the rock. Built was a low round dome with speckled blocks. This plan adds the mountain ON TOP of that dome:
rock is only ever added above the old ground and the old skin (3 blocks) is repainted in sandstone beds; no column gets
lower, nothing is written within 1 block of a building, and the cavern, the hall and the city keep every block.

    python tools/terrain/dwargate.py --src <dir of .mca> --out <plan dir> [--views dir]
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

BOX = (650, -1560, 920, -1330)
VIEW = (560, -1680, 1010, -1150)
# cx, cz, top, radius east-west, radius north-south
PEAKS = [(777, -1446, 256, 46, 52), (806, -1457, 236, 34, 40), (749, -1452, 232, 34, 42), (722, -1428, 200, 30, 36),
         (833, -1431, 204, 30, 36), (702, -1412, 172, 24, 26), (855, -1415, 176, 26, 26)]


def sandstone(V, x, y, z, seed=60):
    """uneven beds of sandstone, tilted and broken by joints"""
    tilt = 0.06 * x - 0.04 * z + 4 * M.vnoise(x, z, 40.0, seed) + 1.6 * M.vnoise(x, z, 9.0, seed + 1)
    b = (y + tilt)
    k = np.floor(b / 4.5 + 0.8 * M.vnoise(b, np.zeros_like(b), 11.0, seed + 2))
    h = M.vnoise(k * 17.3, k * 5.1, 1.0, seed + 3)
    g = M.vnoise3(x, y, z, 2.4, seed + 4)
    p = M.vnoise3(x, y * 1.5, z, 14.0, seed + 5)
    out = np.full(x.shape, V.i("minecraft:sandstone"), np.uint16)
    out[(h > 0.25) | (p > 0.5)] = V.i("minecraft:smooth_sandstone")
    out[(h < -0.55) & (g > -0.5)] = V.i("minecraft:white_terracotta")
    out[(h > -0.5) & (h < -0.40) & (g > 0.0)] = V.i("minecraft:packed_mud")
    out[(p < -0.55) & (g > 0.35)] = V.i("minecraft:terracotta")
    return out


def plan(src, out):
    V = M.Vol(*BOX, src)
    X, Z = V.X, V.Z
    XF, ZF = X.astype(float), Z.astype(float)
    now = V.ground()
    Y = np.arange(V.v.shape[0])[:, None, None] + M.Y0
    built = V.is_(lambda n: tlib.is_built(n) and tlib.short(n) not in ("smooth_sandstone", "cut_sandstone", "chiseled_sandstone"))
    surf_built = (built & (Y >= now[None] - 3)).any(0)
    # the gate, its towers, the plaza and the avenue as they stand, whatever they are made of
    gate = ((X >= 743) & (X <= 817) & (Z >= -1384) & (Z <= -1340)) | ((X >= 770) & (X <= 791) & (Z >= -1340))
    from mask import load
    road = (load()[1](X, Z) & 4) > 0
    pin = surf_built | gate | road
    for _ in range(2):
        p = np.pad(pin, 1)
        pin = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | pin
    wx = XF + 6 * M.vnoise(XF, ZF, 26.0, 1) + 2.5 * M.vnoise(XF, ZF, 9.0, 2)
    wz = ZF + 6 * M.vnoise(XF, ZF, 26.0, 3) + 2.5 * M.vnoise(XF, ZF, 9.0, 4)
    T = np.full(X.shape, -50.0)
    for k, (cx, cz, top, rx, rz) in enumerate(PEAKS):
        dx, dz = (wx - cx) / rx, (wz - cz) / rz
        a = np.arctan2(dz, dx)
        u = np.hypot(dx, dz) / (1 + 0.14 * np.cos(3 * a + 1.7 * k) + 0.08 * np.cos(5 * a + k))
        f = np.interp(u, [0, 0.10, 0.30, 0.55, 0.70, 1.0, 1.25, 1.7], [1.0, 0.94, 0.68, 0.46, 0.40, 0.10, -0.06, -0.5])
        T = np.maximum(T, 138 + (top - 138) * f)
    inner = M.smooth((T - now + 6) / 18)
    rib = 1 - np.abs(M.vnoise(wx, wz * 0.35, 15.0, 5)) * 2
    T = T + inner * (5 * rib - 1 + 1.6 * M.vnoise(XF, ZF, 5.5, 6))
    T = T * (1 - inner) + M.ledges(T, XF, ZF, 17.0, 0.85, 7) * inner
    # rock closes up to the towers, stays clear of the wall walk and falls away from the facade
    d = np.where(gate, 0.0, 60.0)
    cur = gate.copy()
    for n in range(1, 60):
        p = np.pad(cur, 1)
        cur = cur | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
        d[cur & (d == 60.0)] = n
    front = (Z > -1384) & ((X < 743) | (X > 817))
    reach = -1368 + 5 * M.vnoise(XF, ZF * 0, 12.0, 8)            # the cliff line beside the towers
    wide = np.clip((np.abs(XF - 780) - 50) / 40, 0, 1)           # further out the rock sinks in earlier and more gently
    T = T - (2.6 - 1.5 * wide) * np.clip(ZF - reach + 4 + 26 * wide, 0, None)
    over = (X >= 741) & (X <= 819) & (Z <= -1384) & (Z >= -1404)
    T = np.where(over, np.minimum(T, 180 + 3.4 * (-1386 - ZF) + 4 * M.vnoise(XF, ZF, 7.0, 9)), T)
    # only upwards, and gently into the old slopes
    k = 4.0
    T = np.where(T > now - 20, now + k * np.logaddexp(0, (T - now) / k) - k * np.log(2) * np.exp(-np.abs(T - now) / k), now)
    T = np.maximum(np.floor(T + 0.5).astype(int), now)
    dome = np.hypot((XF - 780) / 1.0, (ZF + 1440) / 1.15) < 66 + 6 * M.vnoise(XF, ZF, 20.0, 10)
    sel = ((T > now) | (dome & (Z < -1384))) & ~pin & (X > 654) & (X < 916) & (Z > -1552) & (Z < -1336)
    T = np.where(sel, T, now)
    W = V.copy()
    W.__class__ = M.Vol
    W.X, W.Z = X, Z
    spout = V.is_(lambda n: n.startswith("minecraft:water")) & (Y > now[None] - 1) & (Y <= T[None]) & sel[None]
    W.v[spout] = V.i(M.AIR)
    scree = np.clip(1 - np.abs(T - now - 7) / 9.0, 0, 1) * (T < 172) * (0.6 + 0.6 * M.vnoise(wx, wz, 15.0, 11))
    new, info = M.shape(W, T, sel, scree=scree, tree_share=0.03, tree_line=160, seed=80, keep=built, rock=sandstone, under=0,
                        moss=False)
    # scree and cobble of this rock are sandstone and gravel, not grey stone
    grey = np.isin(new, [V.i("minecraft:" + n) for n in ("cobblestone", "andesite", "stone")]) & (new != V.v) & sel[None]
    yy, zz, xx = np.nonzero(grey)
    new[yy, zz, xx] = sandstone(V, xx + float(V.x0), yy + float(M.Y0), zz + float(V.z0))
    # the cavern and the hall have 7+ blocks of rock over them: nothing deeper than 5 under the old ground is written
    deep = np.broadcast_to(Y < now[None] - 5, new.shape)
    new[deep] = V.v[deep]
    # seen from inside nothing changes: rock that borders a hollow under the old ground keeps its block, and where the
    # new rock closes an old hole in the roof its inner 2 blocks are plain stone like the cavern
    solid = V.is_(lambda n: tlib.classify(n) == tlib.GROUND)
    hollow = ~solid & (Y < now[None])
    for n in range(2):
        p = np.pad(hollow, 1)
        hollow = hollow | p[:-2, 1:-1, 1:-1] | p[2:, 1:-1, 1:-1] | p[1:-1, :-2, 1:-1] | p[1:-1, 2:, 1:-1] | p[1:-1, 1:-1, :-2] | p[1:-1, 1:-1, 2:]
    back = hollow & solid & (new != V.v)
    new[back] = V.v[back]
    lining = hollow & ~solid & (new != V.v) & V.is_(lambda n: tlib.classify(n) == tlib.GROUND, new)
    new[lining] = V.i("minecraft:stone")
    lowered = int((V.is_(lambda n: tlib.classify(n) == tlib.GROUND) & (new == V.i(M.AIR))).sum())
    info.update(M.save(V, new, out, "Dwargon gate: sandstone peak over the dome"))
    deep = (new != V.v) & (Y < now[None] - 5)
    info.update(roof_hole_lining=int(lining.sum()), changed_next_to_cavern=int((back & (new != V.v)).sum()),
                ground_cells_removed=lowered, cells_deeper_than_5=int(deep.sum()), columns=int(sel.sum()),
                buildings_changed=int((built & (new != V.v)).sum()))
    (Path(out) / "info.json").write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(info), flush=True)


VIEWS = {"south": ((785, 205, -1200), (780, 185, -1430), 66), "road": ((790, 160, -1290), (781, 180, -1430), 78),
         "above": ((660, 330, -1240), (782, 170, -1440), 60)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--views")
    ap.add_argument("--only", nargs="*", default=list(VIEWS))
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--ss", type=int, default=1)
    a = ap.parse_args(argv)
    plan(a.src, a.out)
    if a.views:
        W = render3d.Volume(*VIEW, a.src)
        for tag in (("before", "planned") if a.before else ("planned",)):
            if tag == "planned":
                W.overlay(a.out)
            for n in a.only:
                e, t, f = VIEWS[n]
                render3d.render(W, e, t, Path(a.views) / f"{n}_{tag}.png", fov=f, size=(1200, 800), ss=a.ss)
    return 0


if __name__ == "__main__":
    sys.exit(main())
