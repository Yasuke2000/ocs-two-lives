"""Source sync, package damargania_east (25/11/2026): Dagruel's wasteland moved ~250-350 blocks east along its whole
length (world/build/receipts/damargania_east.json, programs/damargania_east). Called by apply.py after F4; deterministic
(no RNG): same inputs, same rasters.

  biome.png      every set_biome rectangle of programs/damargania_east/biomes_place.json + biomes_belt2{,b,c}_place.json
                 (in order), then the pixels within
                 2 px of a rectangle set to the live majority surface biome of live_damargania.npz (the after.pkl capture,
                 live_damargania.py), as the lore_west step does with live_west.npz
  canon_map.txt  in x -5800..-4200: a chunk whose centre lies on the wasteland side of the new border (the plan's own
                 border field, d < 32 = barren incl. the ecotone) is V (Damargania); a V chunk east of it in the band
                 z -1100..-330 and west of x -4700 (the forest belt between the wasteland and Lubelius) becomes L
  canon_regions  a _doc note; V keeps its palette and label (-5536,-920) (still deep in the wasteland)
Water, rivers, beaches and ocean pixels are never repainted.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROG = ROOT / "world" / "build" / "programs"
X0, Z0, PX = -7680, -6144, 4
DOMAIN = (-5800, -1800, -4200, 1650)          # x1, z1, x2, z2 (programs/damargania_east/domain.txt)
BELT_BAND = (-1100, -330)                     # z band where the belt lies between the wasteland and Lubelius (region L)
LUB_WEST = -4700
W_ECO = 64.0


def _border_d(X, Z):
    """the plan's border field (programs/damargania_east/plan.py fields(): old pass-3b field read SHIFT blocks west, capped)"""
    sys.path.insert(0, str(PROG / "lore_west"))
    sys.path.insert(0, str(PROG / "damargania_east"))
    import os
    cwd = os.getcwd()
    try:
        os.chdir(ROOT)
        if "plan" in sys.modules:
            del sys.modules["plan"]
        import plan as DP  # noqa: E402  (damargania_east/plan.py; its __main__ part does not run on import)
        d = DP.old_field(X - DP.shift(X, Z), Z)
        wx = DP.clip1(DP.vn(X, Z, 300, 71) * 0.65 + DP.vn(X, Z, 130, 72) * 0.35)
        return np.maximum(d, X + DP.P3.AMP3 * wx - (DP.EAST_CAP - W_ECO / 2))
    finally:
        os.chdir(cwd)
        sys.path.remove(str(PROG / "damargania_east"))
        sys.path.remove(str(PROG / "lore_west"))
        sys.modules.pop("plan", None)


def px(x, z):
    return int((x - X0) // PX), int((z - Z0) // PX)


def rasters(ctx):
    """ctx: bio (array), pal, colours (lists), water (array), log (list)."""
    bio, pal, water, log = ctx["bio"], ctx["pal"], ctx["water"], ctx["log"]
    P = {n: k for k, n in enumerate(pal)}
    bio0 = bio.copy()
    painted = np.zeros(bio.shape, bool)
    calls = json.loads((PROG / "damargania_east" / "biomes_place.json").read_text())["calls"] +         json.loads((PROG / "damargania_east" / "biomes_belt2_place.json").read_text())["calls"] +         json.loads((PROG / "damargania_east" / "biomes_belt2b_place.json").read_text())["calls"] +         json.loads((PROG / "damargania_east" / "biomes_belt2c_place.json").read_text())["calls"]  # belt passes 2 / 2b / 2c (belt2.py)
    for call in calls:
        ar = call["args"]
        (bx1, _, bz1), (bx2, _, bz2) = ar["from"], ar["to"]
        (ia, ja), (ib, jb) = px(bx1, bz1), px(bx2, bz2)
        wet = water[ja:jb + 1, ia:ib + 1] > 0
        sub = bio[ja:jb + 1, ia:ib + 1]
        sub[~wet] = P[ar["biome"]]
        painted[ja:jb + 1, ia:ib + 1] = True
    L = np.load(HERE / "live_damargania.npz")
    maj, names, pi0, pj0 = L["maj"], [str(s) for s in L["names"]], int(L["pi0"]), int(L["pj0"])
    h, w = maj.shape
    sub = bio[pj0:pj0 + h, pi0:pi0 + w]
    near = painted[pj0:pj0 + h, pi0:pi0 + w].copy()
    for _ in range(2):
        n2 = near.copy()
        n2[1:] |= near[:-1]; n2[:-1] |= near[1:]; n2[:, 1:] |= near[:, :-1]; n2[:, :-1] |= near[:, 1:]
        near = n2
    keep = {P.get(n) for n in ("#ocean", "minecraft:river", "minecraft:beach", "minecraft:stony_shore") if n in P}
    live_idx = np.array([P.get(n, -1) for n in names])[maj]
    fix = near & (live_idx >= 0) & (sub != live_idx) & ~np.isin(sub, list(keep)) & ~np.isin(live_idx, list(keep)) & \
        (water[pj0:pj0 + h, pi0:pi0 + w] == 0)
    sub[fix] = live_idx[fix]
    # sand squares (as the lore_west step): a desert pixel where the live surface is now green/barren takes the live class
    counts = L["counts"]
    sandy = np.isin(sub, [P[n] for n in ("tensura:desert_of_death", "minecraft:desert") if n in P])
    sq = sandy & (counts[..., 1] <= 2) & ((counts[..., 2] + counts[..., 3]) >= 10)
    for j, i in zip(*np.nonzero(sq)):
        if counts[j, i, 3] > counts[j, i, 2]:
            sub[j, i] = P["tensura:barren_land"]
        else:
            win = sub[max(0, j - 4):j + 5, max(0, i - 4):i + 5].ravel()
            ok = [v for v in win if pal[v] in ("minecraft:plains", "minecraft:forest", "minecraft:taiga", "minecraft:meadow")]
            sub[j, i] = max(set(ok), key=ok.count) if ok else P["minecraft:plains"]
    log.append(f"damargania_east: {int((bio != bio0).sum())} biome px changed ({len(calls)} set_biome rectangles, "
               f"{int(fix.sum())} matched to the live majority beside them, {int(sq.sum())} sand squares)")


def canon_map(lines, first, oc, orow, log):
    nv = nl = 0
    rows = [k for k in range(first, len(lines)) if lines[k] and not lines[k].startswith("#")]
    for r, k in enumerate(rows):
        cz = (r - orow) * 16 + 8
        if not (DOMAIN[1] <= cz <= DOMAIN[3]):
            continue
        chars = list(lines[k])
        cols = [c for c in range(len(chars)) if DOMAIN[0] <= (c - oc) * 16 + 8 <= DOMAIN[2] and chars[c] in "VL"]
        if not cols:
            continue
        X = np.array([(c - oc) * 16 + 8 for c in cols], float)[None, :]
        Zc = np.full(X.shape, float(cz))
        d = _border_d(X, Zc)[0]
        for c, dv in zip(cols, d):
            cx = (c - oc) * 16 + 8
            if dv < W_ECO / 2 and chars[c] == "L":
                chars[c] = "V"; nv += 1
            elif dv >= W_ECO / 2 + 8 and chars[c] == "V" and BELT_BAND[0] <= cz <= BELT_BAND[1] and cx < LUB_WEST:
                chars[c] = "L"; nl += 1
        lines[k] = "".join(chars)
    log.append(f"damargania_east canon_map: {nv} chunks L -> V (wasteland), {nl} chunks V -> L (forest belt west of Lubelius, "
               f"z {BELT_BAND[0]}..{BELT_BAND[1]})")


def regions(reg, log):
    note = ("damargania_east 25/11/2026 (world/build/programs/source_sync/damargania_east.py): Dagruel's wasteland (V) "
            "moved ~250-350 blocks east along its whole length (edge x -5100..-4880 in the north, cap x -4730); a 160-230 "
            "block forest belt (region L in z -1100..-330) separates it from Lubelius; Heaven Tower untouched (owner rule).")
    if note not in reg["_doc"]:
        reg["_doc"].append(note)
    log.append("damargania_east canon_regions: _doc note (V palette and label unchanged)")
