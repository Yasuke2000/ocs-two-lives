"""Phase 2 of the terrain plan: sculpt walls into slopes (world/build/TERRAIN_STUDY.md 5(a), 8; docs/HANDOFF.md).

Same mask, piece and undo flow as phase 1 (tools/terrain/reskin.py): a plan is a set of cell edits per region
(<plan>/r.<rx>.<rz>.npz: x, y, z, new, old), placed live as structure pieces of at most 32,768 cells with an undo
piece `<name>_before` each (reskin.apply_live), or on the local server through the build bridge (reskin.apply_local).

The target surface T is computed on the height field of an area box (plus a margin read from the neighbours):

  fins    a column more than FIN blocks above the grey opening of the field (min then max filter, radius r) is a fin,
          spike or curtain thinner than 2r+1 blocks: it is cut down towards the opening, at most `fin_cut` blocks
  cut     optional: the lip of a wall is cut down to the erosion cone (slope `cut_slope`), at most `cut` blocks
  skirt   the field is raised to the dilation cone of slope s (blocks of rise per block, diagonals sqrt 2): every face
          steeper than s gets a scree foot. s varies with a ridged noise (0.65 s .. 1.35 s) so the skirt forms spurs
          and gullies instead of a cone
  pins    every protected pixel (tools/terrain/mask.py HARD bits), every chunk with a built block that is not inside a
          receipt box (fresh region data), every column under or next to water, the area outside the box and the
          `keep` boxes keep their height; the free field is also held under the cone of slope s above each pinned
          column (and over the cone below it), so a skirt never builds a new wall against a road or a build
  trees   a column with a log or leaves above its ground is never cut (it may be buried by a skirt)

Cells: a raised column gets new ground from its old top + 1 to T (top by the new slope: rock beds where 3+ steep,
scree at 2, scree or the native top at 1, the native top (grass, snow, sand, podzol...) on gentle ground; dirt or rock
beds under it, stone deeper); a lowered column gets air from T + 1 to its old top (and the plants above it) and a new
top. A column whose cells to change include a built block, a mod block or a fluid is left alone.

    python tools/terrain/sculpt.py plan <x1> <z1> <x2> <z2> --src <dir of .mca> --out <plan dir> [options]
    python tools/terrain/sculpt.py live <plan dir> --tag <tag> [--dry]
    python tools/terrain/sculpt.py measure <x1> <z1> <x2> <z2> --src <dir of .mca> [--json out]
    python tools/terrain/sculpt.py render <x1> <z1> <x2> <z2> --src <dir of .mca> <out.png>
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import scan  # noqa: E402
import reskin  # noqa: E402
from mask import HARD, RECEIPT, SITE, load as load_mask  # noqa: E402

MARGIN = 96
FIN = 6
TRUNK = ("_log", "_wood", "_stem", "mushroom_block", "hyphae", "_leaves")
NATIVE = {"grass_block", "snow_block", "sand", "red_sand", "podzol", "mycelium", "moss_block", "coarse_dirt",
          "powder_snow"}
SOILY = {"grass_block", "podzol", "mycelium", "moss_block"}
S2 = math.sqrt(2.0)
NB8 = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, S2), (-1, 1, S2), (1, -1, S2), (1, 1, S2)]
S5 = math.sqrt(5.0)
# cones use 16 directions (the 8 neighbours and the knight moves): with 8 only, a skirt of varying slope runs out in
# straight spurs along the axes and diagonals
NB16 = NB8 + [(a, b, S5) for a, b in ((-2, -1), (-2, 1), (2, -1), (2, 1), (-1, -2), (1, -2), (-1, 2), (1, 2))]


# ---------------------------------------------------------------- reading an area
def regions_of(x1, z1, x2, z2):
    return [(rx, rz) for rz in range(z1 // 512, z2 // 512 + 1) for rx in range(x1 // 512, x2 // 512 + 1)]


def fetch(x1, z1, x2, z2, out_dir):
    """fresh copies of every live region file overlapping the box -> list of paths"""
    got = []
    for rx, rz in regions_of(x1, z1, x2, z2):
        p = tlib.fetch_region(f"r.{rx}.{rz}", out_dir)
        if p:
            got.append(p)
    return got


class Area:
    """per-column arrays of a box read from region files: h, top (short name), tree (log/leaves above), wet, built
    chunk, inhabited chunk, loaded. Indexed [z - z0, x - x0]."""

    def __init__(self, x1, z1, x2, z2, src):
        self.x0, self.z0 = x1, z1
        w, l = x2 - x1 + 1, z2 - z1 + 1
        self.h = np.full((l, w), -999, np.int32)
        self.top = np.full((l, w), "", object)
        self.tree = np.zeros((l, w), bool)
        self.wet = np.zeros((l, w), bool)
        self.built = np.zeros((l, w), bool)
        self.inhabited = np.zeros((l, w), np.int64)
        self.loaded = np.zeros((l, w), bool)
        self.files = {}
        names = tlib.Names()
        for rx, rz in regions_of(x1, z1, x2, z2):
            f = Path(src) / f"r.{rx}.{rz}.mca"
            if not f.is_file():
                continue
            self.files[(rx, rz)] = f
            r = tlib.read_region(f, names)
            gx1, gz1 = max(x1, rx * 512), max(z1, rz * 512)
            gx2, gz2 = min(x2, rx * 512 + 511), min(z2, rz * 512 + 511)
            a = (slice(gz1 - z1, gz2 - z1 + 1), slice(gx1 - x1, gx2 - x1 + 1))
            b = (slice(gz1 - rz * 512, gz2 - rz * 512 + 1), slice(gx1 - rx * 512, gx2 - rx * 512 + 1))
            sh = np.array([tlib.short(n) for n in names.names] + [""], dtype=object)
            self.h[a] = r["h"][b]
            self.top[a] = sh[np.minimum(r["top"][b], len(names.names))]
            a1 = sh[np.minimum(r["above1"][b], len(names.names))]
            self.tree[a] = np.vectorize(lambda s: any(t in s for t in TRUNK), otypes=[bool])(a1)
            self.wet[a] = r["wet"][b]
            ch = np.kron(r["built"] > 0, np.ones((16, 16), bool))
            self.built[a] = ch[b]
            self.inhabited[a] = np.kron(r["inhabited"], np.ones((16, 16), np.int64))[b]
            self.loaded[a] = np.kron(r["loaded"], np.ones((16, 16), bool))[b]

    def xz(self):
        l, w = self.h.shape
        return np.meshgrid(np.arange(w) + self.x0, np.arange(l) + self.z0)


# ---------------------------------------------------------------- field operations
def _shift(P, dz, dx, pad=1):
    """view of the padded array P (pad `pad`) shifted by (dz, dx)"""
    l, w = P.shape[0] - 2 * pad, P.shape[1] - 2 * pad
    return P[pad + dz:pad + dz + l, pad + dx:pad + dx + w]


def dilate_cone(T0, free, slope, iters=600, nosrc=None):
    """smallest field >= T0 on free cells with D >= neighbour - slope * dist (pinned cells stay T0; `nosrc` cells,
    builds, cast no skirt)"""
    D = T0.astype(np.float32).copy()
    if nosrc is not None:
        D[nosrc & ~free] = -1e9
    for _ in range(iters):
        P = np.pad(D, 2, constant_values=-1e9)
        cand = np.max([_shift(P, dz, dx, 2) - slope * d for dz, dx, d in NB16], axis=0)
        new = np.where(free, np.maximum(D, cand), D)
        if np.abs(new - D).max() < 0.01:
            return new
        D = new
    return D


def cone_from(T0, pinned, slope, up=True, iters=600, floor=None):
    """U = min over pinned p of (T0[p] + slope * dist) (up) or L = max of (T0[p] - slope * dist) (down).
    floor (up only): U never drops under it, and the cone restarts from it, so the cap only bites next to a pinned
    column (a free cell already higher than the cone lifts the cone over its neighbours)"""
    big = np.float32(1e9)
    if up:
        U = np.where(pinned, T0, big).astype(np.float32)
        for _ in range(iters):
            P = np.pad(U, 2, constant_values=big)
            cand = np.min([_shift(P, dz, dx, 2) + slope * d for dz, dx, d in NB16], axis=0)
            new = np.minimum(U, cand)
            if floor is not None:
                new = np.maximum(new, floor)
            new = np.where(pinned, U, new)
            if np.abs(np.minimum(new, 1e6) - np.minimum(U, 1e6)).max() < 0.01:
                return new
            U = new
        return U
    L = np.where(pinned, T0, -big).astype(np.float32)
    for _ in range(iters):
        P = np.pad(L, 2, constant_values=-big)
        cand = np.max([_shift(P, dz, dx, 2) - slope * d for dz, dx, d in NB16], axis=0)
        new = np.maximum(L, cand)
        if floor is not None:
            new = np.minimum(new, floor)
        new = np.where(pinned, L, new)
        if np.abs(np.maximum(new, -1e6) - np.maximum(L, -1e6)).max() < 0.01:
            return new
        L = new
    return L


def minmax_filter(A, r, fn):
    out = A.copy()
    for axis in (0, 1):
        P = np.pad(out, [(r, r) if a == axis else (0, 0) for a in (0, 1)], mode="edge")
        n = out.shape[axis]
        sl = [P.take(range(k, k + n), axis=axis) for k in range(2 * r + 1)]
        out = fn(sl, axis=0)
    return out


def vnoise(X, Z, scale, seed):
    """vectorised smooth value noise in [-1, 1] (same hash family as reskin._h, numpy)"""
    fx, fz = X / scale, Z / scale
    ix, iz = np.floor(fx).astype(np.int64), np.floor(fz).astype(np.int64)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)

    def h(a, b):
        v = (a * 73856093) ^ (b * 19349663) ^ (seed * 83492791)
        v = (v ^ (v >> 13)) * 1274126177
        v = v ^ (v >> 16)
        return (v & 0xFFFFFF).astype(np.float64) / float(0xFFFFFF)
    v00, v10, v01, v11 = h(ix, iz), h(ix + 1, iz), h(ix, iz + 1), h(ix + 1, iz + 1)
    return (v00 * (1 - tx) * (1 - tz) + v10 * tx * (1 - tz) + v01 * (1 - tx) * tz + v11 * tx * tz) * 2 - 1


def ridged(X, Z, scale, seed):
    wx = X + 12 * vnoise(X, Z, scale * 1.7, seed + 1)
    wz = Z + 12 * vnoise(X, Z, scale * 1.7, seed + 2)
    return 1 - np.abs(vnoise(wx, wz, scale, seed))


def pits(area, mask_at, depth=6):
    """water standing in a pit (a cave mouth or ravine bottom): wet columns 6+ below the highest ground within 4 blocks
    and 32+ blocks away from designed water (water.png: sea, rivers, lakes keep their water)"""
    X, Z = area.xz()
    wa, _ = tlib.raster("water.png")
    j, i = tlib.px_of(X, Z)
    jj, ii = np.clip(j, 0, wa.shape[0] - 1), np.clip(i, 0, wa.shape[1] - 1)
    l, w = area.h.shape
    j0, i0 = int(jj.min()) - 8, int(ii.min()) - 8
    sub = (wa[max(j0, 0):int(jj.max()) + 9, max(i0, 0):int(ii.max()) + 9] > 0).astype(np.uint8)
    near = minmax_filter(sub, 8, np.max) > 0
    dw = near[jj - max(j0, 0), ii - max(i0, 0)]
    H = np.where(area.h <= -999, 63, area.h).astype(np.int32)
    hi = minmax_filter(H, 4, np.max)
    deep = (hi - H) >= depth
    p = area.wet & deep & ~dw
    return minmax_filter(p.astype(np.uint8), 2, np.max).astype(bool) & ~dw


def target(area, mask_at, box, slope=1.0, cut=0, cut_slope=1.6, fin_r=2, fin_cut=40, keep=(), extra_pins=None,
           allow_hard=None, noise=0.15, plug=None, pin_site=True, bank=False):
    """-> (T int32, free bool, info) on the area grid. plug: wet columns (pits) that may be filled."""
    H = area.h.astype(np.float32)
    X, Z = area.xz()
    m = mask_at(X, Z)
    hard = (m & HARD) > 0
    if allow_hard is not None:
        hard &= ~allow_hard
    if plug is not None:     # pit water is in the mask's WATER bit (live water of 29/11); only that bit is lifted
        hard &= ~(plug & ((m & (HARD & ~8)) == 0))
    if bank:                 # a dry column of the WATER bit's margin (not designed water) may be graded
        wa, _ = tlib.raster("water.png")
        j, i = tlib.px_of(X, Z)
        dw = wa[np.clip(j, 0, wa.shape[0] - 1), np.clip(i, 0, wa.shape[1] - 1)] > 0
        hard &= ~(~area.wet & ~dw & ((m & (HARD & ~8)) == 0))
    ww = 0 if bank else 2    # bank: only the wet columns keep still; T stays over the water surface (surf + 1)
    wetp = np.pad(area.wet & ~plug if plug is not None else area.wet, ww, mode="edge")
    wet_near = np.zeros_like(area.wet)
    for dz in range(-ww, ww + 1):
        for dx in range(-ww, ww + 1):
            wet_near |= wetp[ww + dz:ww + dz + area.wet.shape[0], ww + dx:ww + dx + area.wet.shape[1]]
    built = area.built & ((m & RECEIPT) == 0)
    if pin_site:      # a site plate keeps its level: walls round it are battered from the uphill side (cut) instead
        hard |= (m & SITE) > 0
    inbox = (X >= box[0]) & (X <= box[2]) & (Z >= box[1]) & (Z <= box[3])
    pinned = hard | wet_near | built | ~inbox | ~area.loaded | (area.h <= -999)
    for k in keep:
        pinned |= (X >= k[0]) & (X <= k[2]) & (Z >= k[1]) & (Z <= k[3])
    if extra_pins is not None:
        pinned |= extra_pins
    free = ~pinned
    Hc = np.where(area.h <= -999, np.float32(63), H)
    T0 = Hc.copy()
    nofin = free & ~area.tree
    if fin_r:
        op = minmax_filter(minmax_filter(Hc, fin_r, np.min), fin_r, np.max)
        fin = nofin & (Hc - op > FIN)
        T0 = np.where(fin, np.maximum(op, Hc - fin_cut), T0)
    # water surface near a shore: the lowest dry rim within 8 blocks; nothing near water is cut below it
    wpad = np.pad(area.wet, 1, mode="edge")
    rim = ~area.wet & (wpad[:-2, 1:-1] | wpad[2:, 1:-1] | wpad[1:-1, :-2] | wpad[1:-1, 2:])
    surf = minmax_filter(np.where(rim, Hc, np.float32(1e6)).astype(np.float32), 8, np.min)
    near_w = surf < 1e5
    if cut:
        E = np.where(area.wet & near_w, surf, Hc).astype(np.float32)
        for _ in range(400):
            P = np.pad(E, 1, mode="edge")
            cand = np.min([_shift(P, dz, dx) + cut_slope * d for dz, dx, d in NB8], axis=0)
            new = np.minimum(E, cand)
            if np.abs(new - E).max() < 0.01:
                break
            E = new
        depth = np.float32(cut)
        if bank:   # a shore wall is graded whole (within 48 blocks of water): a depth limit would leave a step
            w48 = minmax_filter(area.wet.astype(np.uint8), 48, np.max) > 0
            depth = np.where(w48, np.float32(1e4), depth)
        T0 = np.where(nofin, np.minimum(T0, np.maximum(E, Hc - depth)), T0)
    s = slope * (1.0 + noise - 2 * noise * ridged(X.astype(np.float64), Z.astype(np.float64), 40.0, 7))
    s = s.astype(np.float32)
    # a build (receipt box, built chunk, claim) casts no skirt: no scree cone round a tower or a wall
    nosrc = ((m & (RECEIPT | 16 | 32)) > 0) | built
    D = dilate_cone(T0, free, s, nosrc=nosrc)
    # the caps over and under the pinned columns are twice as steep as the skirt: a skirt may meet a road or a build at
    # 2:1 (no wall), and a skirt is not cut short by a pinned column far down the valley
    U = cone_from(Hc, pinned, 2 * slope, up=True)
    L = cone_from(Hc, pinned, 2 * slope, up=False)
    T = np.maximum(T0, np.minimum(D, U))                    # a skirt never rises over the cone above a pinned column
    T = np.where(area.tree, np.maximum(T, Hc), T)          # trees are never cut
    T = np.maximum(T, np.minimum(L, Hc))                     # a cut never digs under the cone below a pinned column
    T = np.where(near_w & free, np.maximum(T, np.minimum(surf + 1, Hc)), T)
    T = np.where(free, np.floor(T + 0.5), Hc).astype(np.int32)
    T = np.where(area.h <= -999, area.h, T)
    info = {"free_columns": int(free.sum()), "pinned_columns": int(pinned.sum()),
            "raised_columns": int(((T > area.h) & free).sum()), "lowered_columns": int(((T < area.h) & free).sum()),
            "fill_cells_est": int(np.clip(T - area.h, 0, None)[free].sum()),
            "cut_cells_est": int(np.clip(area.h - T, 0, None)[free].sum())}
    return T, free, info


# ---------------------------------------------------------------- cells
def _new_slope(T):
    P = np.pad(T, 1, mode="edge")
    return np.max([np.abs(_shift(P, dz, dx) - T) for dz, dx, _ in NB8[:4]], axis=0)


def top_material(x, y, z, sN, native, below_solid=True):
    if sN >= 3:
        return reskin.bed(x, y, z)
    if sN == 2:
        return reskin.scree(x, y, z, below_solid)
    if sN == 1 and reskin._h(x, z, 41) < 0.45:
        return reskin.scree(x, y, z, below_solid)
    if native == "snow_block" or native == "powder_snow":
        return "minecraft:snow_block"
    if native in ("sand", "red_sand"):
        return "minecraft:" + native
    if native in ("podzol", "mycelium", "moss_block", "coarse_dirt"):
        return "minecraft:" + native
    return "minecraft:grass_block[snowy=false]"


def sub_material(x, y, z, d, top):
    t = tlib.short(top)
    if d <= 3 and t in SOILY:
        return "minecraft:dirt"
    if d <= 2 and t in ("sand", "red_sand"):
        return "minecraft:" + t
    if d <= 2 and t == "snow_block":
        return "minecraft:snow_block" if d == 1 else reskin.bed(x, y, z)
    if d <= 4:
        return reskin.bed(x, y, z)
    return "minecraft:stone"


def plan_cells(area, T, free, x1, z1, x2, z2, plug=None, fill_fn=None):
    """walk the region files chunk by chunk and turn T into cell edits -> {region key: (edits, before, stats)}.
    fill_fn(x, y, z, d, sN): optional material of a raised column's cell d below its new top (Laura's strata)."""
    sN = _new_slope(T)
    change = free & (T != area.h) & (area.h > -999)
    out = {}
    for (rx, rz), f in sorted(area.files.items()):
        names = tlib.Names()
        cls_lut = None
        edits, before = {}, {}
        st = {"raised": 0, "lowered": 0, "skipped_columns": 0, "cells": 0}
        for c in tlib.iter_chunks(f):
            cx0, cz0 = c["xPos"] * 16, c["zPos"] * 16
            if cx0 + 15 < area.x0 or cz0 + 15 < area.z0 or cx0 > area.x0 + T.shape[1] - 1 or cz0 > area.z0 + T.shape[0] - 1:
                continue
            ga = (slice(max(cz0, area.z0) - area.z0, min(cz0 + 15, area.z0 + T.shape[0] - 1) - area.z0 + 1),
                  slice(max(cx0, area.x0) - area.x0, min(cx0 + 15, area.x0 + T.shape[1] - 1) - area.x0 + 1))
            if not change[ga].any():
                continue
            vol = tlib.chunk_volume(c, names, with_props=True)
            if vol is None:
                continue
            nm = names.names
            cls_lut = names.lut(tlib.classify, np.int8)
            # only water and lava flow: ice, packed ice and blue ice are solid here and may be cut or buried
            flow = names.lut(lambda n: tlib.short(n) in ("water", "lava", "bubble_column"), bool)
            for lz, lx in zip(*np.nonzero(change[ga])):
                gz, gx = lz + ga[0].start, lx + ga[1].start
                wx, wz = gx + area.x0, gz + area.z0
                bx, bz = wx - cx0, wz - cz0
                h, t = int(area.h[gz, gx]), int(T[gz, gx])
                col = vol[:, bz, bx]
                native = area.top[gz, gx] if area.top[gz, gx] in NATIVE else "grass_block"
                ce, cb = {}, {}
                ok = True
                if t > h:
                    newtop = top_material(wx, t, wz, int(sN[gz, gx]), native)
                    pit = plug is not None and plug[gz, gx]
                    if pit and native == "grass_block":
                        newtop = reskin.scree(wx, t, wz, True)
                    for y in range(h + 1, t + 1):
                        old = nm[col[y - tlib.YMIN]]
                        k = cls_lut[col[y - tlib.YMIN]]
                        if (flow[col[y - tlib.YMIN]] and not pit) or tlib.is_built(old) or tlib.foreign(old):
                            ok = False
                            break
                        d = t - y
                        if fill_fn is not None:
                            new = fill_fn(wx, y, wz, d, int(sN[gz, gx]))
                        else:
                            new = newtop if d == 0 else sub_material(wx, y, wz, d, newtop)
                        ce[y], cb[y] = new, old
                    for y in (t + 1, t + 2):       # loose plants left standing on the new ground
                        old = nm[col[y - tlib.YMIN]]
                        if cls_lut[col[y - tlib.YMIN]] == tlib.PLANT and not any(s in old for s in TRUNK):
                            ce[y], cb[y] = "minecraft:air", old
                    oldtop = nm[col[h - tlib.YMIN]]
                    if tlib.short(oldtop) == "grass_block" and t - h >= 1:
                        ce[h], cb[h] = "minecraft:dirt", oldtop
                    kind = "raised"
                else:
                    wetside = False      # a fluid beside a cell that becomes air would flow: leave the column
                    for ddz, ddx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        nz, nx = bz + ddz, bx + ddx
                        if 0 <= nz < 16 and 0 <= nx < 16:
                            wetside |= bool(flow[vol[t + 1 - tlib.YMIN:h + 1 - tlib.YMIN, nz, nx]].any())
                    if wetside:
                        st["skipped_columns"] += 1
                        continue
                    for y in range(t + 1, h + 4):
                        old = nm[col[y - tlib.YMIN]]
                        k = cls_lut[col[y - tlib.YMIN]]
                        if y > h and k in (tlib.AIR,):
                            continue
                        if y > h and any(s in old for s in TRUNK):
                            break               # a neighbour tree's canopy 2-3 over the ground stays where it is
                        if flow[col[y - tlib.YMIN]] or tlib.is_built(old) or tlib.foreign(old) \
                                or any(s in old for s in TRUNK):
                            ok = False
                            break
                        ce[y], cb[y] = "minecraft:air", old
                    # the new top and the 4 cells under it are ground: a cut never opens a cave roof (cave air or
                    # an air pocket there is filled; 15/12: the first cuts opened caves under thin roofs)
                    newtop = top_material(wx, t, wz, int(sN[gz, gx]), native, True)
                    for d in range(0, 5):
                        y = t - d
                        o2 = nm[col[y - tlib.YMIN]]
                        k2 = cls_lut[col[y - tlib.YMIN]]
                        if flow[col[y - tlib.YMIN]] or tlib.is_built(o2) or tlib.foreign(o2):
                            ok = False
                            break
                        if d == 0 or tlib.short(o2) in reskin.REPLACEABLE or k2 in (tlib.AIR, tlib.PLANT):
                            ce[y], cb[y] = (newtop if d == 0 else sub_material(wx, y, wz, d, newtop)), o2
                    kind = "lowered"
                if not ok:
                    st["skipped_columns"] += 1
                    continue
                for y, new in ce.items():
                    if new != cb[y]:
                        edits[(int(wx), int(y), int(wz))] = new
                        before[(int(wx), int(y), int(wz))] = cb[y]
                st[kind] += 1
        st["cells"] = len(edits)
        if edits:
            out[(rx, rz)] = (edits, before, st)
    return out


# ---------------------------------------------------------------- numbers and renders
def measure(area, mask_at, box, keep=(), only=None):
    """study gates on the box: walls (12+ above the lowest neighbour), steep columns (step >= 5) and their grass share,
    counted outside HARD pixels and keep boxes, plus the relief of section 2.1"""
    H = area.h.astype(np.int32)
    P = np.pad(H, 1, mode="edge")
    nb = np.stack([_shift(P, dz, dx) for dz, dx, _ in NB8[:4]])
    nb = np.where(nb <= -999, H[None], nb)
    step = np.abs(nb - H[None]).max(axis=0)
    drop = H - nb.min(axis=0)
    X, Z = area.xz()
    inbox = (X >= box[0]) & (X <= box[2]) & (Z >= box[1]) & (Z <= box[3])
    sel = inbox & ((mask_at(X, Z) & HARD) == 0) & ~area.wet & (H > -999)
    for k in keep:
        sel &= ~((X >= k[0]) & (X <= k[2]) & (Z >= k[1]) & (Z <= k[3]))
    if only is not None:
        sel &= only
    steep = sel & (step >= 5)
    grass = steep & (area.top == "grass_block")
    return {"columns": int(sel.sum()), "walls": int((sel & (drop >= 12)).sum()), "steep": int(steep.sum()),
            "steep_grass": int(grass.sum()),
            "steep_grass_pct": round(float(grass.sum()) / max(1, int(steep.sum())) * 100, 1),
            "step9_plus": int((sel & (step >= 9)).sum()), "max_step": int(step[sel].max()) if sel.any() else 0}


def render(area, path, box=None, scale=1):
    from PIL import Image
    H = area.h.astype(np.float64)
    H[H <= -999] = np.nan
    gz, gx = np.gradient(np.nan_to_num(H, nan=63))
    light = np.clip(0.55 + (-gx - gz) * 0.18, 0.15, 1.0)
    col = np.array([[scan.COLOURS.get(t, (150, 150, 120) if t else (0, 0, 0)) for t in row] for row in area.top],
                   np.float64)
    col[area.wet] = (50, 90, 170)
    img = np.clip(col * light[..., None], 0, 255).astype(np.uint8)
    if box:
        img = img[box[1] - area.z0:box[3] - area.z0 + 1, box[0] - area.x0:box[2] - area.x0 + 1]
    im = Image.fromarray(img)
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path)


# ---------------------------------------------------------------- commands
def near_roads(area, dist):
    """columns within `dist` blocks of a roads.json centre line"""
    roads = json.loads((tlib.WORLD / "roads.json").read_text(encoding="utf-8"))["roads"]
    l, w = area.h.shape
    out = np.zeros((l, w), bool)
    r = int(dist)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disc = (xx * xx + yy * yy) <= r * r
    for rr in roads:
        pts = [p[:2] for p in rr.get("points", [])]
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(xb - xa, zb - za) / 3))
            for t in np.linspace(0, 1, n + 1):
                cx, cz = int(round(xa + (xb - xa) * t)) - area.x0, int(round(za + (zb - za) * t)) - area.z0
                if cx < -r or cz < -r or cx >= w + r or cz >= l + r:
                    continue
                z1, z2, x1, x2 = max(cz - r, 0), min(cz + r + 1, l), max(cx - r, 0), min(cx + r + 1, w)
                out[z1:z2, x1:x2] |= disc[z1 - cz + r:z2 - cz + r, x1 - cx + r:x2 - cx + r]
    return out


def cmd_plan(a):
    box = a.box
    x1, z1, x2, z2 = box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN
    _, mask_at = load_mask(a.mask)
    area = Area(x1, z1, x2, z2, a.src)
    keep = [tuple(k) for k in (a.keep or [])]
    plug = pits(area, mask_at) if a.plug else None
    extra = None
    if a.near_roads:     # within N blocks of a road corridor (the mask's ROAD pixels) or of a centre line
        X, Z = area.xz()
        road = ((mask_at(X, Z) & 4) > 0).astype(np.uint8)
        band = (minmax_filter(road, a.near_roads, np.max) > 0) | near_roads(area, a.near_roads)
        # a hole that reaches into the band is taken whole (up to twice the distance): closing (r 20) depth 4+, plus 6 blocks
        H = np.where(area.h <= -999, 63, area.h).astype(np.int32)
        hole = (minmax_filter(minmax_filter(H, 20, np.max), 20, np.min) - H) >= 4
        hole = minmax_filter(hole.astype(np.uint8), 6, np.max) > 0
        wide = minmax_filter(road, 2 * a.near_roads, np.max) > 0
        extra = ~(band | (hole & wide))
    T, free, info = target(area, mask_at, box, slope=a.slope, cut=a.cut, cut_slope=a.cut_slope, fin_r=a.fin_r,
                           fin_cut=a.fin_cut, keep=keep,
                           noise=a.noise, extra_pins=extra, plug=plug, bank=a.bank)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    before = measure(area, mask_at, box, keep)
    sim = Area.__new__(Area)
    sim.__dict__.update(area.__dict__)
    sim.h = T
    sim.top = area.top.copy()
    sN = _new_slope(T)
    raised = free & (T != area.h)
    sim.top[raised & (sN >= 3)] = "stone"
    sim.top[raised & (sN == 2)] = "gravel"
    simulated = measure(sim, mask_at, box, keep)
    before_free, simulated_free = measure(area, mask_at, box, keep, free), measure(sim, mask_at, box, keep, free)
    render(area, out / "before.png", box)
    render(sim, out / "planned.png", box)
    plans = plan_cells(area, T, free, *box, plug=plug)
    total = {}
    for (rx, rz), (edits, bef, st) in plans.items():
        reskin.save_plan(out, f"r.{rx}.{rz}", edits, bef, st)
        for k, v in st.items():
            total[k] = total.get(k, 0) + v
    doc = {"box": box, "params": {"slope": a.slope, "cut": a.cut, "cut_slope": a.cut_slope, "fin_r": a.fin_r, "fin_cut": a.fin_cut,
                                  "noise": a.noise, "keep": keep, "near_roads": a.near_roads,
                                  "plug": bool(a.plug), "bank": bool(a.bank)},
           "target": info, "cells": total, "before": before, "planned": simulated,
           "before_free": before_free, "planned_free": simulated_free}
    (out / "plan.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc))


def verify(plan_dir, src):
    """read back: per region, how many planned cells hold the new state, the old state, or something else"""
    out = {}
    for f in sorted(Path(plan_dir).glob("r.*.npz")):
        new, old = reskin.load_plan(f)
        reg = Path(src) / (f.stem + ".mca")
        names = tlib.Names()
        want = {}
        for (x, y, z), s in new.items():
            want.setdefault((x // 16, z // 16), []).append((x, y, z))
        n = {"new": 0, "old": 0, "other": 0}
        for c in tlib.iter_chunks(reg):
            keys = want.get((c["xPos"], c["zPos"]))
            if not keys:
                continue
            vol = tlib.chunk_volume(c, names, with_props=True)
            for x, y, z in keys:
                s = names.names[vol[y - tlib.YMIN, z & 15, x & 15]]
                bare = lambda v: v.split("[")[0]
                if bare(s) == bare(new[(x, y, z)]):
                    n["new"] += 1
                elif bare(s) == bare(old[(x, y, z)]):
                    n["old"] += 1
                else:
                    n["other"] += 1
        out[f.stem] = n
    return out


def live(plan_dir, tag, dry, pause):
    """place a plan region by region; before each region wait while a human is online (heavy work only on an empty
    server), watching the overworld TPS"""
    import subprocess
    import time
    if dry:
        return reskin.apply_live(plan_dir, tag, True, 0, pause=pause)
    for f in sorted(Path(plan_dir).glob("r.*.npz")):
        while True:
            r = subprocess.run(["bash", str(tlib.ROOT / "tools" / "server.sh"), "who"], capture_output=True, text=True)
            who = [h for h in r.stdout.strip().split(",") if h.strip() and "websocket" not in h]
            if not who:
                break
            print(time.strftime("%H:%M:%S"), "online:", who, "- waiting", flush=True)
            time.sleep(60)
        tps = tlib.rcon("neoforge tps").splitlines()[:1]
        print(time.strftime("%H:%M:%S"), f.stem, tps, flush=True)
        reskin.apply_live(plan_dir, tag, False, 0, [f.stem], pause=pause, gate=wait_empty)


def replan(plan, src, mask=None):
    """the target of a plan again (plan.json params) on region files `src` -> (area, T, free, mask_at, box, params)"""
    doc = json.loads((Path(plan) / "plan.json").read_text(encoding="utf-8"))
    box, pr = doc["box"], doc["params"]
    _, mask_at = load_mask(mask)
    x1, z1, x2, z2 = box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN
    area = Area(x1, z1, x2, z2, src)
    plug = pits(area, mask_at) if pr.get("plug") else None
    extra = None
    if pr.get("near_roads"):
        X, Z = area.xz()
        road = ((mask_at(X, Z) & 4) > 0).astype(np.uint8)
        band = (minmax_filter(road, pr["near_roads"], np.max) > 0) | near_roads(area, pr["near_roads"])
        H = np.where(area.h <= -999, 63, area.h).astype(np.int32)
        hole = (minmax_filter(minmax_filter(H, 20, np.max), 20, np.min) - H) >= 4
        hole = minmax_filter(hole.astype(np.uint8), 6, np.max) > 0
        wide = minmax_filter(road, 2 * pr["near_roads"], np.max) > 0
        extra = ~(band | (hole & wide))
    T, free, _ = target(area, mask_at, box, slope=pr["slope"], cut=pr["cut"], cut_slope=pr.get("cut_slope", 1.6),
                        fin_r=pr["fin_r"], fin_cut=pr["fin_cut"], keep=[tuple(k) for k in pr["keep"]],
                        noise=pr["noise"], extra_pins=extra, plug=plug, bank=pr.get("bank", False))
    return area, T, free, mask_at, box, pr


def cmd_repair(a):
    """bring the columns a placed plan missed to its target: fill those left lower (a cut that opened a cave roof), cut
    those left higher (skipped lips) -> a new plan"""
    area, T, free, mask_at, box, pr = replan(a.plan, a.before, a.mask)
    after = Area(area.x0, area.z0, area.x0 + T.shape[1] - 1, area.z0 + T.shape[0] - 1, a.after)
    low = free & (after.h > -999) & (after.h < T - 1)
    high = free & (after.h > T + 1) & (T < area.h) & ~after.tree      # a lip the first pass skipped (mod stone in it)
    R = np.where(low | high, T, after.h)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    plans = plan_cells(after, R, low | high, *box)
    total = {"columns_below_target": int(low.sum()), "columns_above_target": int(high.sum())}
    for (rx, rz), (edits, bef, st) in plans.items():
        reskin.save_plan(out, f"r.{rx}.{rz}", edits, bef, st)
        for k, v in st.items():
            total[k] = total.get(k, 0) + v
    doc = {"box": box, "params": pr, "repair_of": str(a.plan), "cells": total}
    (out / "plan.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(total))


def cmd_gate(a):
    """the phase 2 gates of an area: walls and steep grass before (--before region files) and after (--after) on the
    columns the plan was free to change, and on the whole box outside HARD pixels"""
    area, _, free, mask_at, box, pr = replan(a.plan, a.before, a.mask)
    x1, z1, x2, z2 = box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN
    after = Area(x1, z1, x2, z2, a.after)
    keep = [tuple(k) for k in pr["keep"]]
    out = {"box": box, "free_before": measure(area, mask_at, box, keep, free),
           "free_after": measure(after, mask_at, box, keep, free),
           "box_before": measure(area, mask_at, box, keep), "box_after": measure(after, mask_at, box, keep)}
    fb, fa = out["free_before"], out["free_after"]
    out["walls_change_pct_free"] = round((fa["walls"] - fb["walls"]) / max(1, fb["walls"]) * 100, 1)
    render(after, Path(a.plan) / "after.png", box)
    (Path(a.plan) / "gate.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out))


def undo(plan_dirs, dry, pause, skip=(), limit=0):
    """put back the old state of every placed piece of the plans, newest first (`<name>_before` on the server); waits
    while a human is online. The state file keeps "undone", so a stopped run resumes. `skip`: piece name prefixes
    left alone (another area's pieces in a shared plan); `limit`: stop after that many pieces (a test on a small part)."""
    import time
    rows = []
    for p in plan_dirs:
        f = Path(p) / "live_state.json"
        st = json.loads(f.read_text(encoding="utf-8"))
        for n, r in st["pieces"].items():
            if any(n.startswith(s) for s in skip):
                continue
            if r.get("placed") and not r.get("undone"):
                rows.append((time.mktime(time.strptime(r["time"], "%d/%m/%Y %H:%M:%S")), n, r, f, st))
    rows.sort(key=lambda t: (-t[0], t[1]))
    if limit:
        rows = rows[:limit]
    print(len(rows), "pieces,", sum(r["cells"] for _, _, r, _, _ in rows), "cells, newest first", flush=True)
    for k, (_, n, r, f, st) in enumerate(rows):
        o, s = r["origin"], r["size"]
        if dry:
            print("  ", r["time"], n, o, s, r["cells"])
            continue
        if k % 10 == 0:
            wait_empty()
        box = f"{o[0]} {o[2]} {o[0] + s[0] - 1} {o[2] + s[2] - 1}"
        tlib.rcon(f"execute in minecraft:overworld run forceload add {box}")
        time.sleep(1.0)
        out = tlib.rcon(f"execute in minecraft:overworld run place template ttlterrain:{n}_before {o[0]} {o[1]} {o[2]}")
        tlib.rcon(f"execute in minecraft:overworld run forceload remove {box}")
        if "loaded template" not in out.lower():
            raise RuntimeError(f"undo {n}: {out.strip()[:200]}")
        r["undone"] = time.strftime("%d/%m/%Y %H:%M:%S")
        f.write_text(json.dumps(st, indent=0), encoding="utf-8", newline="\n")
        print(time.strftime("%H:%M:%S"), "undone", n, r["cells"], flush=True)
        time.sleep(pause)


def undo_check(plan_dirs, src, skip=()):
    """read back for an undo, per region file: of every cell the plans changed, how many hold the state of the LAST
    placed pass ("placed", before the undo), the state before the FIRST pass ("undone"), or something else (a player,
    a tree, fluid flow). Passes are ordered by the time of their first placed piece; a plan region whose pieces all
    match `skip` is left out."""
    import time
    runs = []
    for p in plan_dirs:
        st = json.loads((Path(p) / "live_state.json").read_text(encoding="utf-8"))["pieces"]
        for f in sorted(Path(p).glob("r.*.npz")):
            tag = f.stem.replace(".", "_").replace("-", "m")
            mine = {n: r for n, r in st.items() if f"_{tag}_" in n and r.get("placed")}
            if not mine or all(any(n.startswith(s) for s in skip) for n in mine):
                continue
            t0 = min(time.mktime(time.strptime(r["time"], "%d/%m/%Y %H:%M:%S")) for r in mine.values())
            runs.append((t0, str(p), f))
    runs.sort()
    by_reg = {}
    for order, (_, p, f) in enumerate(runs):
        by_reg.setdefault(f.stem, []).append((order, p, f))
    out = {}
    for reg, items in sorted(by_reg.items()):
        keys, news, olds, ords = [], [], [], []
        for order, p, f in items:
            d = np.load(f)
            pal = np.array([str(v).split("[")[0] for v in d["palette"]], dtype=object)
            c = d["cells"]
            keys.append((c[:, 0].astype(np.int64) + 2 ** 25) * 2 ** 36 + (c[:, 2].astype(np.int64) + 2 ** 25) * 2 ** 10
                        + (c[:, 1].astype(np.int64) + 512))
            news.append(pal[c[:, 3]])
            olds.append(pal[c[:, 4]])
            ords.append(np.full(len(c), order))
        K, N, O, R = (np.concatenate(v) for v in (keys, news, olds, ords))
        idx = np.lexsort((R, K))
        K, N, O = K[idx], N[idx], O[idx]
        first = np.r_[True, K[1:] != K[:-1]]
        last = np.r_[K[1:] != K[:-1], True]
        uk, latest, earliest = K[first], N[last], O[first]
        xs = uk // 2 ** 36 - 2 ** 25
        zs = (uk // 2 ** 10) % 2 ** 26 - 2 ** 25
        ys = uk % 2 ** 10 - 512
        names = tlib.Names()
        want = {}
        for i, (cx, cz) in enumerate(zip(xs // 16, zs // 16)):
            want.setdefault((int(cx), int(cz)), []).append(i)
        n = {"cells": int(len(uk)), "placed": 0, "undone": 0, "other": 0, "missing": 0}
        examples = {}
        regf = Path(src) / f"{reg}.mca"
        seen = set()
        for c in tlib.iter_chunks(regf):
            ii = want.get((c["xPos"], c["zPos"]))
            if not ii:
                continue
            seen.add((c["xPos"], c["zPos"]))
            vol = tlib.chunk_volume(c, names)
            if vol is None:
                continue
            for i in ii:
                s = tlib.short(names.names[vol[ys[i] - tlib.YMIN, zs[i] & 15, xs[i] & 15]])
                if s == tlib.short(earliest[i]):
                    n["undone"] += 1
                elif s == tlib.short(latest[i]):
                    n["placed"] += 1
                else:
                    n["other"] += 1
                    k = f"{tlib.short(latest[i])}->{s}"
                    examples[k] = examples.get(k, 0) + 1
        n["missing"] = int(sum(len(v) for k, v in want.items() if k not in seen))
        n["other_kinds"] = dict(sorted(examples.items(), key=lambda kv: -kv[1])[:8])
        out[reg] = n
        print(reg, json.dumps(n), flush=True)
    return out


def wait_empty():
    """return when no human is online"""
    import subprocess
    import time
    while True:
        r = subprocess.run(["bash", str(tlib.ROOT / "tools" / "server.sh"), "who"], capture_output=True, text=True)
        who = [h for h in r.stdout.strip().split(",") if h.strip() and "websocket" not in h]
        if r.returncode == 0 and not who:
            return
        print(time.strftime("%H:%M:%S"), "online or no answer:", who, "- waiting", flush=True)
        time.sleep(60)


def cmd_measure(a):
    _, mask_at = load_mask(a.mask)
    box = a.box
    area = Area(box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1, a.src)
    doc = measure(area, mask_at, box, [tuple(k) for k in (a.keep or [])])
    if a.render:
        render(area, a.render, box)
    if a.json:
        Path(a.json).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(doc))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("box", nargs=4, type=int)
    p.add_argument("--src", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--mask")
    p.add_argument("--slope", type=float, default=1.0)
    p.add_argument("--cut", type=int, default=0)
    p.add_argument("--cut-slope", type=float, default=1.6)
    p.add_argument("--fin-r", type=int, default=2)
    p.add_argument("--fin-cut", type=int, default=40)
    p.add_argument("--noise", type=float, default=0.15)
    p.add_argument("--keep", nargs=4, type=int, action="append")
    p.add_argument("--near-roads", type=int, default=0, help="only columns within this many blocks of a road")
    p.add_argument("--plug", action="store_true", help="fill water standing in pits (cave mouths, ravines)")
    p.add_argument("--bank", action="store_true", help="grade dry shore columns (the WATER bit's margin)")
    p = sub.add_parser("live")
    p.add_argument("plan")
    p.add_argument("--tag", required=True)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--pause", type=float, default=reskin.PAUSE)
    p = sub.add_parser("gate")
    p.add_argument("plan")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.add_argument("--mask")
    p = sub.add_parser("undo")
    p.add_argument("plans", nargs="+")
    p.add_argument("--dry", action="store_true")
    p.add_argument("--pause", type=float, default=reskin.PAUSE)
    p.add_argument("--skip", action="append", default=[], help="leave pieces with this name prefix alone")
    p.add_argument("--limit", type=int, default=0, help="only the newest N pieces (a test on a small part)")
    p = sub.add_parser("undo-check")
    p.add_argument("plans", nargs="+")
    p.add_argument("--src", required=True)
    p.add_argument("--skip", action="append", default=[])
    p.add_argument("--json")
    p = sub.add_parser("repair")
    p.add_argument("plan")
    p.add_argument("--before", required=True)
    p.add_argument("--after", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--mask")
    p = sub.add_parser("verify")
    p.add_argument("plan")
    p.add_argument("--src", required=True)
    p = sub.add_parser("measure")
    p.add_argument("box", nargs=4, type=int)
    p.add_argument("--src", required=True)
    p.add_argument("--mask")
    p.add_argument("--keep", nargs=4, type=int, action="append")
    p.add_argument("--json")
    p.add_argument("--render")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        cmd_plan(a)
    elif a.cmd == "gate":
        cmd_gate(a)
    elif a.cmd == "undo":
        undo(a.plans, a.dry, a.pause, a.skip, a.limit)
    elif a.cmd == "undo-check":
        doc = undo_check(a.plans, a.src, a.skip)
        if a.json:
            Path(a.json).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    elif a.cmd == "repair":
        cmd_repair(a)
    elif a.cmd == "verify":
        print(json.dumps(verify(a.plan, a.src)))
    elif a.cmd == "live":
        live(a.plan, a.tag, a.dry, a.pause)
    else:
        cmd_measure(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
