"""Source sync, package F1 (24/11/2026): the PLANNED fixes of world/build/BUILD_AUDIT.md, so the rasters already match
once fix_eurazania and laura_v2 are applied live. Called by apply.py (one deterministic run from the sync_backup base;
`python world/build/programs/source_sync/f1.py` simply runs apply.py). Approved by the owner, except moving Heaven
Tower: it stays at (-4200,-200) (owner rule), so nothing here touches it.

Per audit item (rule per raster pixel = 4x4 blocks = one biome quart):
  E3  barren ellipse      every tensura:barren_land pixel of region B, its outline domain-warped by +-50 blocks:
                          minecraft:savanna where H < 90, minecraft:savanna_plateau where H >= 90; ellipse pixels the
                          warp leaves outside take the warped neighbour biome (plains etc.); 4 orchard pads (plains,
                          r 18) beside eurazania_road (ORCHARDS)
  E5  jungle rectangle    x 716..1068, z 1360..2256 (worked in x 600..1700, z 860..2290 so no window edge cuts the
                          jungle field): jungle/plains/sparse_jungle domain-warped by +-50, a 32..96-block (64 mean)
                          ecotone (savanna / sparse_jungle by noise) inside every jungle edge, jungle north of a warped
                          z 1800 line and west of x ~1100 -> sparse_jungle; savanna at H >= 90 -> savanna_plateau
  E6  snow cap            massif box x 1180..1660, z 820..1090: snowy/frozen biomes -> windswept_savanna (H < 200),
                          every land pixel with H >= 200 -> stony_peaks
  Laura v2                palace site r 85 round (1335,1115) -> savanna_plateau, flat plate at y 140 (sites.json);
                          town x 1230..1440 z 1170..1300 and fields x 1200..1460 z 1300..1450 -> plains; structure
                          exclusion (bit 1) over palace r + 64, town and fields; the old plate (1500,1600) stays as
                          site laura_farm_village (the old town becomes an unnamed farm village)
  Lubelius patch          x -3660..-3515, z -470..75, barren_land/desert_of_death/badlands -> forest west of a
                          warped x -3570 line, plains east of it (ecotone to the Coleus belt), Mirror Catchment clearing
                          r 40 plains; canon_map chunks that became mostly forest V -> L
  E-C road gap            new trail treyni_eurazania_link from treyni_marsh_trail (555.7,472.6) to eurazania_road
                          (516,612), terrain-following on height.png, 8+ blocks off the forest shrine and Treyni boxes
  E13 / section 3         canon_regions.json: J.zones.centre [0,0]; Laura landmark "Laura (Eurazania capital)" at
                          (1335,1110); Heaven Tower label without "Damargania" (it stays in Lubelius' land, region L)
Water, rivers, beaches and ocean pixels are never repainted. Noise is a hashed value noise (no RNG state): same input,
same output.
"""
import json
import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
X0, Z0, PX = -7680, -6144, 4
SEED = 20261124
NEW_BIOMES = {  # tools/world/svg2rasters.py BIOME_COLOURS
    "minecraft:savanna": (190, 180, 90),
    "minecraft:savanna_plateau": (170, 160, 90),
    "minecraft:windswept_savanna": (180, 170, 110),
}
ELLIPSE_BOX = (380, 830, 1260, 1410)
JUNGLE_BOX = (600, 860, 1700, 2290)       # the whole jungle field round the rectangle (no window edge in it)
JUNGLE_RECT = (716, 1360, 1068, 2256)
MASSIF_BOX = (1180, 820, 1660, 1090)
PALACE = (1335, 1115, 85)                     # centre x, z, site r (half the 97 x 110 footprint diagonal + 12)
PALACE_GROUND, PALACE_FADE, PALACE_MARGIN = 140, 48, 64
TOWN_BOX = (1230, 1170, 1440, 1300)
FIELDS_BOX = (1200, 1300, 1460, 1450)
LUB_BOX = (-3660, -470, -3515, 75)
LUB_SPLIT = -3570
MIRROR = (-3563, -357, 40)
LINK_ID = "treyni_eurazania_link"
LINK_CTRL = [(555.7, 472.6), (557.0, 492.0), (550.0, 528.0), (534.0, 564.0), (520.0, 592.0), (516.0, 612.0)]
ORCHARD_ARCS = (560, 640, 700, 780)           # arc positions along eurazania_road (blocks from its start)
ORCHARD_SIDE = (1, -1, 1, -1)
ORCHARD_OFF, ORCHARD_R = 36, 18
LAURA_LM = [1335, 1110]
# laura_v2 (live 25/11/2026): Laura's gate road, eurazania_road junction -> the market plaza at the stair foot
GATE_ID = "laura_gate_road"
GATE_CTRL = [(1341.0, 1276.0), (1347.0, 1274.0), (1360.0, 1264.0), (1371.0, 1253.0), (1378.0, 1240.0), (1380.0, 1228.0)]
FARM_ID = "laura_farm_village"


# ---------------- deterministic noise ----------------
def _lattice(ix, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFF) / 32767.5 - 1.0


def vnoise(X, Z, scale, seed):
    u, v = X / scale, Z / scale
    i, j = np.floor(u), np.floor(v)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b = _lattice(i, j, seed), _lattice(i + 1, j, seed)
    c, d = _lattice(i, j + 1, seed), _lattice(i + 1, j + 1, seed)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


def fbm(X, Z, scale, seed):
    return np.clip((vnoise(X, Z, scale, seed) + 0.5 * vnoise(X, Z, scale / 2, seed + 7)) / 1.1, -1, 1)


def warp(X, Z, amp, scale, seed):
    """a displacement of up to +-amp blocks: fbm stretched so the full amplitude is used, plus a component at a quarter
    of the scale so an edge never reads as a long smooth line."""
    return amp * np.clip(1.6 * fbm(X, Z, scale, seed) + 0.8 * vnoise(X, Z, scale / 4, seed + 13), -1, 1)


def blob(X, Z, cx, cz, rx, rz, amp, seed):
    """an ellipse whose outline is domain-warped by +-amp blocks (no straight or perfectly round edge)."""
    xw, zw = X + warp(X, Z, amp, 90, seed), Z + warp(X, Z, amp, 90, seed + 1)
    return ((xw - cx) / rx) ** 2 + ((zw - cz) / rz) ** 2 <= 1


# ---------------- helpers ----------------
def window(box):
    x1, z1, x2, z2 = box
    i0, j0 = (x1 - X0) // PX, (z1 - Z0) // PX
    i1, j1 = (x2 - X0) // PX, (z2 - Z0) // PX
    I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    return (slice(j0, j1 + 1), slice(i0, i1 + 1)), X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX


def sample(arr, X, Z):
    """arr at the pixel containing block (X, Z) (nearest-pixel lookup, clipped to the raster)."""
    h, w = arr.shape
    i = np.clip(((X - X0) // PX).astype(int), 0, w - 1)
    j = np.clip(((Z - Z0) // PX).astype(int), 0, h - 1)
    return arr[j, i]


def dilate_dist(src, steps):
    """8-neighbour step distance (in px) from `src`, capped at steps + 1."""
    d = np.where(src, 0, steps + 1)
    cur = src.copy()
    for k in range(1, steps + 1):
        n = cur.copy()
        n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]
        n[1:, 1:] |= cur[:-1, :-1]; n[:-1, :-1] |= cur[1:, 1:]; n[1:, :-1] |= cur[:-1, 1:]; n[:-1, 1:] |= cur[1:, :-1]
        d[n & ~cur] = k
        cur = n
    return d


def load_grid(text):
    rows, oc, orow = [], None, None
    for line in text.splitlines():
        m = re.match(r"# origin (\d+) (\d+)", line)
        if m:
            oc, orow = int(m[1]), int(m[2])
        elif line and not line.startswith("#"):
            rows.append(line)
    return rows, oc, orow


def region_of(rows, oc, orow, X, Z):
    out = np.full(X.shape, ".", dtype="<U1")
    ci = (np.floor_divide(X.astype(int), 16) + oc)
    rj = (np.floor_divide(Z.astype(int), 16) + orow)
    for (j, i), _ in np.ndenumerate(X):
        r, c = rj[j, i], ci[j, i]
        if 0 <= r < len(rows) and 0 <= c < len(rows[r]):
            out[j, i] = rows[r][c]
    return out


def catmull(ctrl, step=1.0):
    P = [ctrl[0]] + list(ctrl) + [ctrl[-1]]
    out = []
    for k in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[k + d], float) for d in (-1, 0, 1, 2))
        n = max(2, int(math.ceil(np.hypot(*(p2 - p1)) / step)))
        for m in range(n):
            t = m / n
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append([round(float(q[0]), 2), round(float(q[1]), 2)])
    out.append([float(ctrl[-1][0]), float(ctrl[-1][1])])
    return out


def height_bilinear(H, x, z):
    u, v = (x - X0) / PX - 0.5, (z - Z0) / PX - 0.5
    i, j = int(math.floor(u)), int(math.floor(v))
    fu, fv = u - i, v - j
    return float(H[j, i] * (1 - fu) * (1 - fv) + H[j, i + 1] * fu * (1 - fv) + H[j + 1, i] * (1 - fu) * fv + H[j + 1, i + 1] * fu * fv)


def road_point_at(points, arc):
    s = 0.0
    for a, b in zip(points, points[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if s + seg >= arc and seg > 0:
            t = (arc - s) / seg
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        s += seg
    raise ValueError("arc beyond the road")


# ---------------- 1. rasters ----------------
def rasters(ctx):
    """ctx: road, excl, bio, water (arrays), pal, colours (lists, extended in place), roads_doc, H (height in blocks),
    grid_text (canon_map.txt of the base), trail (apply.py's trail builder), log (list). Returns info for later steps."""
    bio, excl, water, H, pal, colours, log = ctx["bio"], ctx["excl"], ctx["water"], ctx["H"], ctx["pal"], ctx["colours"], ctx["log"]
    for n, col in NEW_BIOMES.items():
        if n not in pal:
            pal.append(n)
            colours += list(col)
    P = {n: k for k, n in enumerate(pal)}
    rows, oc, orow = load_grid(ctx["grid_text"])
    wetb = {P[n] for n in ("#ocean", "minecraft:river", "minecraft:beach", "minecraft:stony_shore") if n in P}
    land = ~np.isin(bio, list(wetb)) & (water == 0)
    bio0 = bio.copy()
    info = {}

    # E3: barren ellipse -> savanna / savanna_plateau
    sl, X, Z = window(ELLIPSE_BOX)
    regB = region_of(rows, oc, orow, X, Z) == "B"
    sub, L, HH = bio[sl], land[sl], H[sl]
    M = (sub == P["tensura:barren_land"]) & regB
    dX, dZ = warp(X, Z, 50, 160, SEED + 1), warp(X, Z, 50, 160, SEED + 2)
    S = sample(_full(M, sl, bio.shape), X + dX, Z + dZ) & regB
    warped_bio = sample(bio0, X + dX, Z + dZ)
    okset = [P[n] for n in ("tensura:barren_land", "minecraft:plains", "minecraft:jungle", "minecraft:sparse_jungle")]
    to_sav = S & L & np.isin(sub, okset)
    out_left = M & ~S & L
    fill = np.where(np.isin(warped_bio, [P[n] for n in ("minecraft:plains", "minecraft:jungle", "minecraft:sparse_jungle")]),
                    warped_bio, P["minecraft:plains"])
    sub[out_left] = fill[out_left]
    sub[to_sav & (HH < 90)] = P["minecraft:savanna"]
    sub[to_sav & (HH >= 90)] = P["minecraft:savanna_plateau"]
    ep = ctx["roads"]["eurazania_road"]["points"]
    orch = []
    orchard = np.zeros(bio.shape, bool)          # painted after E5 (its window overlaps the pads)
    for arc, side in zip(ORCHARD_ARCS, ORCHARD_SIDE):
        x, z, dx, dz = road_point_at(ep, arc)
        cx, cz = round(x - dz * ORCHARD_OFF * side), round(z + dx * ORCHARD_OFF * side)
        orchard[sl] |= blob(X, Z, cx, cz, ORCHARD_R, ORCHARD_R, 6, SEED + 20 + arc) & L
        orch.append([cx, cz])
    info["orchards"] = orch
    info["ellipse_px"] = int(M.sum())
    log.append(f"f1 E3: {int(M.sum())} barren px in region B; {int(to_sav.sum())} px -> savanna/plateau "
               f"({int((to_sav & (HH >= 90)).sum())} plateau), {int(out_left.sum())} px left outside the warped outline; "
               f"orchard pads {orch}")

    # E5: jungle rectangle -> warped edges, ecotone, north half sparse
    # (no region filter: the rectangle runs from region B into H south of z ~1600, as the biome raster does)
    sl, X, Z = window(JUNGLE_BOX)
    sub, L = bio[sl], land[sl]
    allowed = [P["minecraft:jungle"], P["minecraft:sparse_jungle"], P["minecraft:plains"]]
    mine = np.isin(sub, allowed) & L
    dX, dZ = warp(X, Z, 50, 160, SEED + 3), warp(X, Z, 50, 160, SEED + 4)
    wb = sample(bio0, X + dX, Z + dZ)
    wb = np.where(np.isin(wb, allowed), wb, sub)
    jung = (wb == P["minecraft:jungle"]) & mine
    edge_src = mine & ~jung
    dist = dilate_dist(edge_src, 24)
    # 64 blocks on average, 32..96 by noise: a fixed width would turn the core's edge into a smooth offset line
    eco = jung & (dist <= 16 + np.round(8 * np.clip(1.5 * vnoise(X, Z, 70, SEED + 9), -1, 1)))
    eco_sav = eco & (fbm(X, Z, 48, SEED + 5) > 0.0)
    north = jung & ~eco & (Z + warp(X, Z, 50, 120, SEED + 6) < 1800) & (X + warp(X, Z, 50, 120, SEED + 8) < JUNGLE_RECT[2] + 32)
    new = np.where(mine, wb, sub)
    new[eco] = P["minecraft:sparse_jungle"]
    new[eco_sav] = P["minecraft:savanna"]
    new[north] = P["minecraft:sparse_jungle"]
    hh_ = H[sl]
    new[(new == P["minecraft:savanna"]) & (hh_ >= 90)] = P["minecraft:savanna_plateau"]   # the E3 height rule
    ch = mine & (new != sub)
    sub[mine] = new[mine]
    bio[orchard] = P["minecraft:plains"]
    log.append(f"f1 E5: {int(ch.sum())} px changed in the jungle box ({int(eco.sum())} ecotone, {int(eco_sav.sum())} of it "
               f"savanna, {int(north.sum())} north-half jungle -> sparse_jungle)")

    # E6: snow cap -> stony_peaks / windswept_savanna
    sl, X, Z = window(MASSIF_BOX)
    sub, L, HH = bio[sl], land[sl], H[sl]
    cold = np.isin(sub, [P[n] for n in ("minecraft:snowy_slopes", "minecraft:snowy_plains", "minecraft:frozen_peaks",
                                        "minecraft:jagged_peaks") if n in P]) & L
    high = (HH >= 200) & L
    n_cold = int(cold.sum())
    sub[cold & (HH < 200)] = P["minecraft:windswept_savanna"]
    sub[high] = P["minecraft:stony_peaks"]
    log.append(f"f1 E6: {n_cold} snowy px -> {int((cold & ~high).sum())} windswept_savanna + {int((cold & high).sum())} "
               f"stony_peaks; {int((high & ~cold).sum())} other px at H >= 200 -> stony_peaks")

    # Laura v2: biomes and structure exclusion
    for k, box in enumerate((TOWN_BOX, FIELDS_BOX)):
        sl, X, Z = window(box)
        x1, z1, x2, z2 = box
        m = land[sl] & blob(X, Z, (x1 + x2) / 2, (z1 + z2) / 2, (x2 - x1) / 2, (z2 - z1) / 2, 18, SEED + 10 + 2 * k)
        bio[sl][m] = P["minecraft:plains"]
        excl[sl] |= 1
    cx, cz, r = PALACE
    sl, X, Z = window((cx - r - PALACE_MARGIN, cz - r - PALACE_MARGIN, cx + r + PALACE_MARGIN, cz + r + PALACE_MARGIN))
    d = np.hypot(X - cx, Z - cz)
    bio[sl][blob(X, Z, cx, cz, r, r, 15, SEED + 14) & land[sl]] = P["minecraft:savanna_plateau"]
    excl[sl][d <= r + PALACE_MARGIN] |= 1
    log.append(f"f1 Laura v2: palace site r {r} at ({cx},{cz}) savanna_plateau, town + fields plains, structure "
               f"exclusion palace r+{PALACE_MARGIN}, town {TOWN_BOX}, fields {FIELDS_BOX}")

    # Lubelius leftover patch -> forest / plains ecotone
    sl, X, Z = window(LUB_BOX)
    sub = bio[sl]
    sel = np.isin(sub, [P["tensura:barren_land"], P["tensura:desert_of_death"], P["minecraft:badlands"]]) & land[sl]
    west = (X + warp(X, Z, 40, 120, SEED + 7)) < LUB_SPLIT
    clearing = np.hypot(X - MIRROR[0], Z - MIRROR[1]) <= MIRROR[2]
    forest = sel & west & ~clearing
    sub[sel] = P["minecraft:plains"]
    sub[forest] = P["minecraft:forest"]
    sub[clearing & (sub == P["minecraft:forest"])] = P["minecraft:plains"]
    lub_forest = np.zeros(bio.shape, bool)
    lub_forest[sl] = forest
    info["lub_forest"] = lub_forest
    log.append(f"f1 Lubelius patch: {int(sel.sum())} px ({int(sel.sum()) * 16} m2) -> {int(forest.sum())} forest + "
               f"{int((sel & ~forest).sum())} plains (Mirror Catchment clearing r {MIRROR[2]})")

    # E-C: the road gap trail
    pts = catmull(LINK_CTRL)
    ys = [round(height_bilinear(H, x, z), 2) for x, z in pts]
    entry = ctx["trail"](LINK_ID, pts, ys, [], "fix_eurazania (planned, F1 source sync)")
    entry["surface_note"] = ("F1 (24/11/2026): planned link treyni_marsh_trail -> eurazania_road start (BUILD_AUDIT E8/E-C); "
                             "build it live with world/build/programs/fix_eurazania/PLAN.md")
    docs = ctx["roads_doc"]
    docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != LINK_ID] + [entry]
    # laura_v2: the 3-wide gate road from eurazania_road up to the new capital's plaza (programs/laura_v2/gen.py)
    gpts = catmull(GATE_CTRL)
    gys = [round(height_bilinear(H, x, z), 2) for x, z in gpts]
    gentry = ctx["trail"](GATE_ID, gpts, gys, [], "laura_v2")
    gentry["surface_note"] = ("laura_v2 (25/11/2026): Laura's gate road, eurazania_road (1341,1276) -> market plaza (1380,1228), "
                              "3 wide trail surface, built live (world/build/receipts/laura_v2.json)")
    docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != GATE_ID] + [gentry]
    info["changed_bio_px"] = int((bio != bio0).sum())
    log.append(f"f1: {info['changed_bio_px']} biome px changed in total")
    return info


def _full(win_mask, sl, shape):
    out = np.zeros(shape, bool)
    out[sl] = win_mask
    return out


# ---------------- 2. sites.json / sites.png / index.json sites ----------------
def sites(base, out, index, pngcodec, log):
    doc = json.loads((base / "sites.json").read_text(encoding="utf-8"))
    w, h, data, _ = pngcodec.read_png(base / "sites.png")
    sp = np.array(data, dtype=np.int32).reshape(h, w)
    S = {s["id"]: s for s in index["sites"]}
    lidx = S["laura"]["index"]
    old = next(s for s in doc["sites"] if s["name"] == "laura")
    farm = dict(old, name=FARM_ID)
    cx, cz, r = PALACE
    new = dict(old, centre=[cx, cz], radius=r, fade=PALACE_FADE, terrain="flat", ground=PALACE_GROUND,
               biomes=[["minecraft:savanna_plateau", 1]])
    doc["sites"] = [new if s["name"] == "laura" else s for s in doc["sites"] if s["name"] != FARM_ID] + [farm]
    fidx = max(s.get("index") or 0 for s in index["sites"] if s["id"] != FARM_ID) + 1
    if FARM_ID in S:
        fidx = S[FARM_ID]["index"]
    sl, X, Z = window((cx - r, cz - r, cx + r, cz + r))
    clash = sp[sl][(np.hypot(X - cx, Z - cz) <= r) & (sp[sl] != 0) & (sp[sl] != lidx)]
    if clash.size:
        raise SystemExit(f"f1: new Laura site overlaps site index {sorted(set(clash.tolist()))}")
    sp[sp == lidx] = fidx
    sp[sl][np.hypot(X - cx, Z - cz) <= r] = lidx
    lau = S["laura"]
    farm_i = dict(lau, id=FARM_ID, index=fidx, kind="village")
    lau.update(x=cx, z=cz, r=r, y=PALACE_GROUND, fade=PALACE_FADE, kind="plateau", margin=float(PALACE_MARGIN),
               biome="minecraft:savanna_plateau")
    index["sites"] = [s for s in index["sites"] if s["id"] != FARM_ID] + [farm_i]
    (out / "sites.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    pngcodec.write_png(out / "sites.png", w, h, sp.astype(np.uint8).ravel().tolist())
    log.append(f"f1 sites: laura -> ({cx},{cz}) r {r} plate y {PALACE_GROUND} (index {lidx}); old plate (1500,1600) r 100 "
               f"y 65 kept as {FARM_ID} (index {fidx})")


# ---------------- 3. canon_map.txt ----------------
def canon_map(lines, first, oc, orow, lub_forest, log):
    n = 0
    h, w = lub_forest.shape
    for k in range(first, len(lines)):
        row = lines[k]
        if not row or row.startswith("#"):
            continue
        cz0 = (k - first - orow) * 16
        if not (LUB_BOX[1] - 16 <= cz0 <= LUB_BOX[3]):
            continue
        chars = list(row)
        for c, ch in enumerate(chars):
            cx0 = (c - oc) * 16
            if ch != "V" or not (LUB_BOX[0] - 16 <= cx0 <= LUB_BOX[2]):
                continue
            i0, j0 = (cx0 - X0) // PX, (cz0 - Z0) // PX
            if lub_forest[j0:j0 + 4, i0:i0 + 4].sum() >= 8:
                chars[c] = "L"
                n += 1
        lines[k] = "".join(chars)
    log.append(f"f1 canon_map: {n} chunks of the Lubelius patch forest V -> L")


# ---------------- 4. canon_regions.json ----------------
def regions(reg, log):
    reg["regions"]["J"]["zones"]["centre"] = [0, 0]
    for lm in reg["landmarks"]:
        if lm["name"].startswith("Laura ("):
            lm["name"] = "Laura (Eurazania capital)"
            lm["at"] = list(LAURA_LM)
        elif lm["name"].startswith("Heaven Tower ("):
            lm["name"] = "Heaven Tower (Dagruel's seat)"     # stays at (-4200,-200), region L (owner rule)
    note = ("F1 24/11/2026 (world/build/programs/source_sync/f1.py): J zones centred on Tempest (0,0); Laura landmark at "
            "the planned palace on the sacred massif (laura_v2); Heaven Tower stays where it is (owner rule).")
    if note not in reg["_doc"]:
        reg["_doc"].append(note)
    log.append("f1 canon_regions: J.zones.centre [0,0], Laura landmark (1335,1110) 'Laura (Eurazania capital)', "
               "Heaven Tower label 'Heaven Tower (Dagruel's seat)'")


if __name__ == "__main__":
    import runpy
    runpy.run_path(str(HERE / "apply.py"), run_name="__main__")
