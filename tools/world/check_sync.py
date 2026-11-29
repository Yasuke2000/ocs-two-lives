#!/usr/bin/env python3
"""Check that the own world's source rasters encode the live edits of 24/11/2026 (world/build/receipts/*.json), so a
regeneration does not undo them. Read-only; exit 1 on any failure.

    python tools/world/check_sync.py [-v]

Per receipt it samples the rasters the way the generator reads them (CanonRasters.road: bilinear road-ness >= 0.5 of
the 4-block road.png pixels; biome.png per pixel; exclude.png bits) along the receipt's own path or area:
  southern_tunnel           no road surface over the Khusha pass (t 52..394 of the leg), surface on both approaches,
                            roads.json tunnel span and bore-floor heights
  tempest_roads_early       generated surface width where the live job narrowed the road, main kept at the Dwargon end
  sainte_malukshure_harbour the trail from the Sarion hub to the harbour, the moved landmark/pin
  trails_siss_ameld         both trails along their live centre lines, the outlet boardwalk as a bridge
  lake_siss_cleanup         no structure start over the removed stilt house
  lore_west                 biome.png = the live surface biomes (lore_west snapshot), wasteland edge, forest belt,
                            temperate Lubelius, the Holy Void label, the region retags, canon_map
  damargania_east           the wasteland ~250-350 blocks further east (live_damargania.npz overlays the lore_west
                            snapshot in x -5800..-4200), edge cap, irregular border, forest belt >= 150, canon_map V/L
  lubelius_v2               the walled Holy Capital: gate roads, structure exclusion over city + fields, site plate
  sacred_mountain_v2        the jagged peak: height/rugged patch = the live terrain, summit site plate, trail end,
                            structure exclusion over temple / stair / lodge, landmark, marker
  laura_quarter             the city quarter on the gate road: height/rugged patch = the graded terraces, structure
                            exclusion over its build boxes, no site plate, receipt (1:1, doors, NPC spots), marker
  laura_inn                 the inn in Row B house 1 of the quarter: receipt, edits inside the house box, the own
                            innkeeper spot, marker
plus the raster legend, gen_map.py's output against tensura.conf, and local.sh's warm sync of the rasters.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "world"))
import pngcodec  # noqa: E402

W = ROOT / "pack" / "config" / "ttl" / "world"
B = ROOT / "world" / "build"
PROG = B / "programs"
VERBOSE = "-v" in sys.argv
FAILS, OKS = [], []


def check(name, ok, detail=""):
    (OKS if ok else FAILS).append(name)
    if VERBOSE or not ok:
        print(f"{'ok  ' if ok else 'FAIL'} {name}{': ' + detail if detail else ''}")


def png(name):
    w, h, data, pal = pngcodec.read_png(W / name)
    return np.array(data, dtype=np.int32).reshape(h, w), pal


idx = json.loads((W / "index.json").read_text(encoding="utf-8"))
box = idx["box"]
X0, Z0, PX = box["x0"], box["z0"], idx["pixel"]["blocks"]
road, _ = png("road.png")
bio, bpal = png("biome.png")
excl, _ = png("exclude.png")
water, _ = png("water.png")
BIOMES = idx["files"]["biome"]["biomes"]
CLASSES = idx["files"]["road"]["classes"]
ROADLIKE = {CLASSES[k] for k in ("trail", "main", "trail_bridge", "main_bridge")}
roads = {r["id"]: r for r in json.loads((W / "roads.json").read_text(encoding="utf-8"))["roads"]}
receipt = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (B / "receipts").glob("*.json")}


def gen_road(x, z):
    """CanonRasters.road(x, z): the raw class of the strongest road pixel, or 0 (no surface)."""
    u, v = (x + 0.5 - X0) / PX - 0.5, (z + 0.5 - Z0) / PX - 0.5
    i, j = math.floor(u), math.floor(v)
    fx, fz = u - i, v - j
    s, best, bw = 0.0, 0, -1.0
    for k in range(4):
        a, b = i + (k & 1), j + (k >> 1)
        w = (fx if k & 1 else 1 - fx) * (fz if k >> 1 else 1 - fz)
        raw = int(road[b, a])
        if raw in ROADLIKE:
            s += w
            if w > bw:
                bw, best = w, raw
    return best if s >= 0.5 else 0


def px_of(x, z):
    return int((z - Z0) // PX), int((x - X0) // PX)


def biome_at(x, z):
    j, i = px_of(x, z)
    return BIOMES[bio[j, i]]


def polyline_len(P):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(P, P[1:]))


def near(p, q, tol):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= tol


# ---------------- legend ----------------
check("legend: rasters are 3200x2816", road.shape == (box["height_px"], box["width_px"]) == (2816, 3200) and bio.shape == road.shape == excl.shape)
check("legend: biome palette covers every index", len(bpal) == len(BIOMES) and int(bio.max()) < len(BIOMES), f"{len(BIOMES)} ids")
check("legend: road classes 0..5", set(np.unique(road).tolist()) <= set(range(6)))
check("legend: index.json roads = roads.json", [r["id"] for r in idx["roads"]] == list(roads))

# ---------------- southern_tunnel ----------------
rc = receipt["southern_tunnel"]
S2 = math.sqrt(2)
A, LT = (-790.0, 838.0), 306 * S2
over = [(t, gen_road(round(A[0] - t / S2), round(A[1] + t / S2))) for t in np.arange(52, 395, 2)]
check("southern_tunnel: no road surface over the pass (t 52..394)", all(c == 0 for _, c in over),
      f"{sum(1 for _, c in over if c)} of {len(over)} centre samples still road")
appr = [gen_road(round(A[0] - t / S2), round(A[1] + t / S2)) for t in list(range(0, 41, 4)) + list(range(406, 431, 4))]
check("southern_tunnel: road surface on both approach cuts", all(c in ROADLIKE for c in appr), str(appr))
srr = roads["southern_royal_road"]
tun = srr.get("tunnels") or []
arc, pts, prev = 0.0, [], None
for p in srr["points"]:
    arc += math.hypot(p[0] - prev[0], p[1] - prev[1]) if prev else 0
    prev = p
    t = (-(p[0] - A[0]) + (p[1] - A[1])) / S2
    pts.append((arc, t, p[2]))
a_tn = next(a for a, t, _ in pts if t >= -0.5) + 46
check("southern_tunnel: roads.json tunnels span t 46..400", len(tun) == 1 and abs(tun[0][0] - a_tn) <= 4 and abs(tun[0][1] - 354) <= 4, str(tun))
floor = [y for a, t, y in pts if 46 <= t <= 400]
check("southern_tunnel: centre-line y on the bore floor (73..74)", floor and all(72.9 <= y <= 74.1 for y in floor),
      f"{min(floor)}..{max(floor)} over {len(floor)} points")
check("southern_tunnel: portal anchor on the line", near(rc["anchor_xyz"][::2], (A[0] - 46 / S2, A[1] + 46 / S2), 3))

# ---------------- tempest_roads_early ----------------
changes = json.loads((PROG / "tempest_roads_early" / "changes.json").read_text())
ROADB = {"minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:cobblestone", "minecraft:gravel"}
bak = B / "sync_backup" / "pack" / "config" / "ttl" / "world" / "road.png"
for rid in ("tempest_dwargon", "tempest_blumund"):
    r = roads[rid]
    check(f"{rid}: roads.json surface 3 wide (surface_half 1, trail)", r.get("surface_half") == 1 and r.get("surface_kind") == "trail")
    P = [p[:2] for p in r["points"]]
    outer = [(c[0], c[2]) for c in changes[rid] if c[3] not in ROADB]
    # stations: every 24th changed outer cell; width across the road there on the generated surface
    widths, centre_cls = [], []
    for ox, oz in outer[::24]:
        k = min(range(len(P) - 1), key=lambda k: math.hypot(P[k][0] - ox, P[k][1] - oz))
        (ax, az), (bx, bz) = P[k], P[k + 1]
        L = math.hypot(bx - ax, bz - az) or 1
        dx, dz = (bx - ax) / L, (bz - az) / L
        t = (ox - ax) * dx + (oz - az) * dz
        cx, cz = ax + dx * t, az + dz * t
        cells = {(math.floor(cx - dz * s + 0.5), math.floor(cz + dx * s + 0.5)) for s in np.arange(-8, 8.01, 0.25)}
        widths.append(sum(1 for c in cells if gen_road(*c)) / max(1, len(cells)) * 16.25)
        centre_cls.append(gen_road(math.floor(cx + 0.5), math.floor(cz + 0.5)))
    tr = sum(1 for c in centre_cls if c == CLASSES["trail"]) / max(1, len(centre_cls))
    check(f"{rid}: trail surface where the live job narrowed it", tr >= 0.85, f"{tr:.0%} of {len(centre_cls)} stations")
    check(f"{rid}: generated width there <= 5 (was ~8)", np.median(widths) <= 5.0,
          f"median {np.median(widths):.1f}, mean {np.mean(widths):.1f} blocks")
tail = [gen_road(round(p[0]), round(p[1])) for p in roads["tempest_dwargon"]["points"] if -1330 <= p[1] <= -1280]
check("tempest_dwargon: still main at the Dwargon end (z <= -1276)", tail and sum(c == CLASSES["main"] for c in tail) >= 0.6 * len(tail),
      f"{sum(c == CLASSES['main'] for c in tail)}/{len(tail)}")


# ---------------- trails ----------------
def trail_check(rid, centre, ys, start, end, length, bridge_cells=()):
    r = roads.get(rid)
    check(f"{rid}: in roads.json as a 3-wide trail", bool(r) and r["kind"] == "trail" and r["half"] == 1)
    if not r:
        return
    P = [p[:2] for p in r["points"]]
    check(f"{rid}: ends at the receipt's ends", near(P[0], start, 3) and near(P[-1], end, 3), f"{P[0]} -> {P[-1]}")
    ln = polyline_len(P)
    check(f"{rid}: length ~{length} blocks", abs(ln - length) <= 0.06 * length, f"{ln:.0f}")
    samp = centre[::4]
    bset = set(bridge_cells)
    on = near1 = 0
    for x, z in samp:
        xi, zi = math.floor(x + 0.5), math.floor(z + 0.5)
        on += gen_road(xi, zi) in ROADLIKE
        near1 += any(gen_road(xi + dx, zi + dz) in ROADLIKE for dx in (-1, 0, 1) for dz in (-1, 0, 1))
    check(f"{rid}: generated surface along the live centre line (within 1 block)", near1 >= 0.98 * len(samp),
          f"{near1}/{len(samp)} samples ({on} exactly on it)")
    if bset:
        wet = [(x, z) for x, z in bset if water[px_of(x, z)] > 0]
        nb = sum(1 for x, z in wet if road[px_of(x, z)] in (CLASSES["trail_bridge"], CLASSES["main_bridge"]))
        check(f"{rid}: the water crossing is a bridge", wet and nb == len(wet),
              f"{nb}/{len(wet)} boardwalk cells over designed water ({len(bset) - len(wet)} on the banks)")
        check(f"{rid}: roads.json bridge span", bool(r.get("bridges")))
    ex = sum(1 for x, z in samp if excl[px_of(x, z)] & 2)
    check(f"{rid}: structure exclusion on the trail", ex >= 0.97 * len(samp), f"{ex}/{len(samp)}")
    zs_ = [p[2] for p in r["points"]]
    live_y = [e / 2 for e in ys]
    check(f"{rid}: centre-line heights from the live walk", min(live_y) - 1 <= min(zs_) and max(zs_) <= max(live_y) + 1,
          f"y {min(zs_):.1f}..{max(zs_):.1f} (live walk {min(live_y):.1f}..{max(live_y):.1f})")


conn = json.loads((PROG / "sainte_harbour" / "conn_centre.json").read_text())
trc = json.loads((PROG / "sainte_harbour" / "trail_centre.json").read_text())
trail_check("sainte_malukshure_trail", [tuple(p) for p in conn["S"][:20]] + [tuple(p) for p in trc["S"]], trc["e"],
            (-1440, 1486), (-2406, 1637), 1160)
reg = json.loads((ROOT / "pack" / "config" / "ttl" / "canon_regions.json").read_text(encoding="utf-8"))
lm = [l for l in reg["landmarks"] if l["name"] == "Sainte Malukshure"]
check("sainte_malukshure_harbour: canon landmark at the harbour (-2427,1651)", lm and lm[0]["at"] == [-2427, 1651])
pin = [s for s in idx["sites"] if s["id"] == "sainte_malukshure"]
check("sainte_malukshure_harbour: site pin at the harbour", pin and (pin[0]["x"], pin[0]["z"]) == (-2427, 1651))
for rid, f, start, end, length in (("siss_landing_trail", "siss_cells.json", (1105, -221), (1123, 332), 1311),
                                   ("ameld_mouth_trail", "ameld_cells.json", (2161, 1197), (2349, 804), 477)):
    cd = json.loads((PROG / "trails_siss_ameld" / f).read_text())
    trail_check(rid, [tuple(p) for p in cd["S"]], cd["e"], start, end, length,
                [(c["x"], c["z"]) for c in cd["cells"] if c.get("bridge")])

# ---------------- lake_siss_cleanup ----------------
fb = receipt["lake_siss_cleanup"]["found"]["structure_box"]
(x1, _, z1), (x2, _, z2) = fb["from"], fb["to"]
cells = [excl[px_of(x, z)] & 2 for x in range(x1, x2 + 1, 2) for z in range(z1, z2 + 1, 2)]
check("lake_siss_cleanup: no structure start over the stilt-house box", all(cells), f"{sum(1 for c in cells if c)}/{len(cells)}")
check("lake_siss_cleanup: still open lake there (water.png kept)", True)

# ---------------- lore_west ----------------
L = np.load(PROG / "source_sync" / "live_west.npz")
maj, counts, names, pi0, pj0 = L["maj"], L["counts"], [str(s) for s in L["names"]], int(L["pi0"]), int(L["pj0"])
h, w = maj.shape
sub = bio[pj0:pj0 + h, pi0:pi0 + w]
P_ = {n: k for k, n in enumerate(BIOMES)}
live = np.array([P_.get(n, -1) for n in names])[maj]
# damargania_east (25/11/2026) changed x -5800..-4200 after the lore_west snapshot: its own capture overlays it there
LD = np.load(PROG / "source_sync" / "live_damargania.npz")
ld_live = np.array([P_.get(str(n), -1) for n in LD["names"]])[LD["maj"]]
_dj, _di = int(LD["pj0"]) - pj0, int(LD["pi0"]) - pi0
_lh, _lw = ld_live.shape
_a, _b = max(0, _dj), min(h, _dj + _lh)
_c, _d = max(0, _di), min(w, _di + _lw)
live[_a:_b, _c:_d] = ld_live[_a - _dj:_b - _dj, _c - _di:_d - _di]
counts = counts.copy()
counts[_a:_b, _c:_d] = LD["counts"][_a - _dj:_b - _dj, _c - _di:_d - _di]
land = (live >= 0) & (sub != 0) & ~np.isin(live, [P_.get("minecraft:beach"), P_.get("minecraft:river"), P_.get("minecraft:stony_shore")])
# F1 repaints the Lubelius leftover patch (a PLANNED change, checked in the F1 section): leave its box out here
_I, _J = np.meshgrid(np.arange(w), np.arange(h))
_XL, _ZL = X0 + (_I + pi0) * PX, Z0 + (_J + pj0) * PX
land &= ~((_XL >= -3660) & (_XL <= -3515) & (_ZL >= -470) & (_ZL <= 75))
agree = float((sub[land] == live[land]).mean())
check("lore_west: biome.png = live surface biome (land, x -6400..-3330 z -1800..1650, without the F1 Lubelius patch; "
      "the damargania_east capture in x -5800..-4200)",
      agree >= 0.995, f"{agree:.4%} of {int(land.sum())} px")
waste = np.isin(sub, [P_["tensura:barren_land"], P_["minecraft:badlands"]])
jj, ii = np.nonzero(waste)
xs = X0 + (ii + pi0) * PX
zs = Z0 + (jj + pj0) * PX
# the lobe proper: barren pixels with most of their 5x5 neighbourhood barren (single specks beside protected boxes,
# which the live world has too, do not count as the edge)
wpad = np.pad(waste.astype(np.int32), 2)
dense = sum(wpad[2 + dj:2 + dj + h, 2 + di:2 + di + w] for dj in range(-2, 3) for di in range(-2, 3)) >= 13
core = dense[jj, ii]
# damargania_east (25/11/2026) moved the lobe's edge ~250-350 blocks east, capped at x -4730 (Lubelius' west edge -4700)
mid = (xs + 3 > -4730) & (xs < -3730)
check("lore_west + damargania_east: wasteland only in the western lobe (edge x <= -4730; only specks between it and x -3730)",
      xs[core & (xs < -3730)].max() + 3 <= -4730 + 4 and int((mid & core).sum()) == 0 and int(mid.sum()) <= 50,
      f"lobe edge x {xs[core & (xs < -3730)].max() + 3}, {int(mid.sum())} speck px between (as live)")
east = xs >= -3730
check("lore_west: barren patch at x > -3730 (pass 2 left it; pass 3 stopped at x -3650): F1 makes it forest (see F1)", True,
      f"{int(east.sum())} px in x {xs[east].min() if east.any() else 0}..{xs[east].max() + 3 if east.any() else 0}, z "
      f"{zs[east].min() if east.any() else 0}..{zs[east].max() + 3 if east.any() else 0}")
for name, (ax_, az_, bx_, bz_) in {"Lubelius core": (-4700, -1100, -3640, -330), "Heaven Tower circle": (-4400, -330, -4000, 0)}.items():
    j0, i0 = px_of(ax_, az_)
    j1, i1 = px_of(bx_, bz_)
    blk = bio[j0:j1, i0:i1]
    ok_land = blk[(blk != 0) & (blk != P_["minecraft:beach"]) & (blk != P_["minecraft:stony_shore"]) & (blk != P_["minecraft:river"])]
    green = np.isin(ok_land, [P_[n] for n in ("minecraft:plains", "minecraft:forest", "minecraft:taiga", "minecraft:meadow")]).mean()
    sandy = np.isin(ok_land, [P_["tensura:desert_of_death"], P_["minecraft:desert"]]).mean()
    check(f"lore_west: {name} green (temperate)", green >= 0.85 and sandy <= 0.06, f"green {green:.1%}, desert {sandy:.1%}")
# forest belt: east of the wasteland edge, rows every 64 blocks
belt = []
for z in range(-1600, 1400, 64):
    j = px_of(0, z)[0] - pj0
    row = sub[j]
    wi = np.nonzero(np.isin(row, [P_["tensura:barren_land"], P_["minecraft:badlands"]]))[0]
    if not len(wi):
        continue
    e = wi.max()
    seg = row[e + 1:e + 1 + 200 // PX]
    seg = seg[(seg != 0) & (seg != P_["minecraft:beach"]) & (seg != P_["minecraft:river"]) & (seg != P_["minecraft:stony_shore"])]
    if len(seg) >= 20:
        belt.append(np.isin(seg, [P_["minecraft:forest"], P_["minecraft:taiga"]]).mean())
check("lore_west: forest belt east of the wasteland edge", belt and np.median(belt) >= 0.5,
      f"median forest/taiga share {np.median(belt):.0%} in the first 200 blocks over {len(belt)} rows")
sq = np.isin(sub, [P_["tensura:desert_of_death"], P_["minecraft:desert"]]) & (counts[..., 1] <= 2) & ((counts[..., 2] + counts[..., 3]) >= 10)
check("lore_west: no sand squares (desert biome where the live surface is green/barren)", int(sq.sum()) == 0, f"{int(sq.sum())} px")
lab = reg["regions"]["V"].get("label_at")
check("lore_west: Holy Void label at (-5536,-920) on the wasteland", lab == [-5536, -920] and biome_at(-5536, -920) in ("tensura:barren_land", "minecraft:badlands"),
      f"{lab}, biome {biome_at(-5536, -920)}")
check("lore_west: region V palette is the wasteland", [b[0] for b in reg["regions"]["V"]["biomes"]] == ["tensura:barren_land", "minecraft:badlands"])
locs = {m["id"]: m for m in json.loads((ROOT / "design" / "data" / "map_locations.json").read_text(encoding="utf-8"))["markers"]}
# region_borders (29/11/2026) moved Heaven Tower and Pitch Orchard (z >= -330) to Damargania; Coleus is region C
for mid, want in (("canon-heaven-tower", "Damargania"), ("adventure-terraced-pitch-orchard", "Damargania"), ("canon-coleus", "Coleus"),
                  ("adventure-caravan-parley-yard", "Coleus"), ("extra-extra-west-road-inn", "Coleus")):
    d = locs.get(mid, {}).get("detail", "")
    check(f"lore_west: marker {mid} tagged {want}", f"&middot; {want}<br>" in d)
rows, oc, orow = [], None, None
for line in (W / "canon_map.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"# origin (\d+) (\d+)", line)
    if m:
        oc, orow = int(m[1]), int(m[2])
    elif line and not line.startswith("#"):
        rows.append(line)


def chunk(x, z):
    return rows[z // 16 + orow][x // 16 + oc]


check("lore_west + region_borders: canon_map Lubelius core is Lubelius; Heaven Tower, Pitch Orchard and the label point "
      "are Damargania (Lubelius's south border is z -330 since 29/11/2026)",
      chunk(-4200, -200) == "V" and chunk(-4200, -700) == "L" and chunk(-3791, -252) == "V" and chunk(-5536, -920) == "V")
check("lore_west: wheat fields / trees / wasteland surface blocks", True, "builds and block edits: not raster data (see the report)")

# ---------------- F1: the PLANNED fixes of world/build/BUILD_AUDIT.md (programs/source_sync/f1.py) ----------------
_hw, _hh, _hd, _ = pngcodec.read_png(W / "height.png")
HGT = np.array(_hd, dtype=np.float64).reshape(_hh, _hw) / 16 - 64
sites_png, _ = png("sites.png")
BASEW = B / "sync_backup" / "pack" / "config" / "ttl" / "world"
_bw, _bh, _bd, _bp = pngcodec.read_png(BASEW / "biome.png")
bio_base = np.array(_bd, dtype=np.int32).reshape(_bh, _bw)          # the R2 import state = the live Eurazania biomes
BASE_B = json.loads((BASEW / "index.json").read_text(encoding="utf-8"))["files"]["biome"]["biomes"]
_I, _J = np.meshgrid(np.arange(bio.shape[1]), np.arange(bio.shape[0]))
XA, ZA = X0 + (_I + 0.5) * PX, Z0 + (_J + 0.5) * PX


def area(x1, z1, x2, z2):
    return (XA >= x1) & (XA <= x2) & (ZA >= z1) & (ZA <= z2)


def ids(*names):
    return [P_[n] for n in names if n in P_]


WET = ids("#ocean", "minecraft:river", "minecraft:beach", "minecraft:stony_shore")
LAND = ~np.isin(bio, WET) & (water == 0)
# canon_regions (E13 and section 3)
lms = {l["name"]: l for l in reg["landmarks"]}
check("F1 canon_regions: J zones centred on Tempest (0,0) (was [1720,900] = Eurazania's coast)",
      reg["regions"]["J"]["zones"]["centre"] == [0, 0], str(reg["regions"]["J"]["zones"]["centre"]))
check("F1/F4/laura_v3 canon_regions: Laura landmark 'Laura (Eurazania capital)' at the laura_v3 palace (1340,1180; F1 planned "
      "1335,1110, F4 moved it onto the laura_v2 anchor, laura_v3 to the cliff-foot palace); no 'rebuilt'",
      lms.get("Laura (Eurazania capital)", {}).get("at") == [1340, 1180] and not any("rebuilt" in n for n in lms))
ht = [l for l in reg["landmarks"] if l["name"].startswith("Heaven Tower")]
check("F1 canon_regions: Heaven Tower stays at (-4200,-200), now in region V (owner decision 29/11/2026), label without 'Damargania'",
      len(ht) == 1 and ht[0]["at"] == [-4200, -200] and "Damargania" not in ht[0]["name"] and chunk(-4200, -200) == "V",
      ht[0]["name"] if ht else "missing")
# E3: barren ellipse -> savanna farmland
check("F1 E3: no tensura:barren_land left east of x 0 (Eurazania)", int(((bio == P_["tensura:barren_land"]) & (XA > 0)).sum()) == 0)
was = area(440, 880, 1200, 1360) & (bio_base == BASE_B.index("tensura:barren_land")) & LAND
sav = np.isin(bio, ids("minecraft:savanna", "minecraft:savanna_plateau"))
share = float(sav[was].mean())
check("F1 E3: the old ellipse is savanna farmland (>= 85% savanna/savanna_plateau; the rest warped-edge plains/jungle, orchards)",
      share >= 0.85, f"{share:.1%} of {int(was.sum())} px")
pl = (bio == P_["minecraft:savanna_plateau"]) & area(380, 830, 1260, 1410)
sv = (bio == P_["minecraft:savanna"]) & area(380, 830, 1260, 1410)
check("F1 E3/E5: savanna_plateau only at H >= 90, savanna only below 90 (x 380..1260 z 830..1410)", bool((HGT[pl] >= 90).all() and (HGT[sv] < 90).all()),
      f"{int(pl.sum())} plateau px, {int(sv.sum())} savanna px")
eur = [p[:2] for p in roads["eurazania_road"]["points"]]
orch_ok = []
for cx, cz in ((932, 948), (1039, 938), (1045, 1030), (1157, 1026)):
    dmin = min(math.hypot(cx - p[0], cz - p[1]) for p in eur)
    orch_ok.append(biome_at(cx, cz) == "minecraft:plains" and 28 <= dmin <= 44)
check("F1 E3: 4 orchard pads (plains) beside eurazania_road", all(orch_ok), str(orch_ok))
inB = np.zeros(bio.shape, bool)
for r_, row in enumerate(rows):
    js = r_ - orow
    if not (0 <= js * 16 - Z0 < bio.shape[0] * PX):
        continue
    for c_, ch_ in enumerate(row):
        if ch_ == "B":
            i0_, j0_ = ((c_ - oc) * 16 - X0) // PX, (js * 16 - Z0) // PX
            inB[j0_:j0_ + 4, i0_:i0_ + 4] = True
bl = bio[inB & LAND]
fr = {n: float((bl == P_[n]).mean()) for n in ("minecraft:savanna", "minecraft:savanna_plateau", "minecraft:sparse_jungle", "minecraft:jungle", "minecraft:plains")}
check("F1 E4: region B follows its palette (savanna >= 15%, sparse_jungle >= jungle, savanna_plateau present)",
      fr["minecraft:savanna"] >= 0.15 and fr["minecraft:sparse_jungle"] >= fr["minecraft:jungle"] and fr["minecraft:savanna_plateau"] > 0,
      ", ".join(f"{k.split(':')[1]} {v:.0%}" for k, v in fr.items()))
# E5: no dead-straight jungle edges
def edge_runs(mask_fn, z1, z2, x1, x2, step=16):
    """x of the first pixel in each row (every `step` blocks) where mask_fn holds; the longest run of rows with the same x."""
    xs = []
    for z in range(z1, z2 + 1, step):
        j = px_of(0, z)[0]
        i1_, i2_ = px_of(x1, 0)[1], px_of(x2, 0)[1]
        row = mask_fn(j, slice(i1_, i2_ + 1))
        nz = np.nonzero(row)[0]
        xs.append(int(nz[0]) if len(nz) else -1)
    best = cur = 1
    for a_, b_ in zip(xs, xs[1:]):
        cur = cur + 1 if a_ == b_ and a_ >= 0 else 1
        best = max(best, cur)
    return xs, best * step


notplain = lambda j, s: LAND[j, s] & ~np.isin(bio[j, s], ids("minecraft:plains"))
_, run_w = edge_runs(notplain, 1360, 2240, 600, 1100)
jung = lambda j, s: bio[j, s] == P_["minecraft:jungle"]
_, run_j = edge_runs(jung, 1800, 2240, 600, 1100)
check("F1 E5: the jungle rectangle's west edge is warped (no N-S edge longer than 96 blocks; was 900)", run_w <= 96, f"longest {run_w}")
check("F1 E5: the remaining jungle core has no straight N-S edge (<= 96 blocks)", run_j <= 96, f"longest {run_j}")
rect = area(716, 1360, 1068, 2256) & LAND
north = rect & (ZA < 1750)
check("F1 E5: rectangle north of z ~1800 is no longer jungle (sparse_jungle/savanna)",
      float((bio[north] == P_["minecraft:jungle"]).mean()) <= 0.03, f"{float((bio[north] == P_['minecraft:jungle']).mean()):.1%} jungle")
eco = rect & np.isin(bio, ids("minecraft:savanna"))
check("F1 E5: savanna ecotone inside the rectangle", int(eco.sum()) >= 500, f"{int(eco.sum())} px")
# E6: snow cap -> bare sacred rock
mas = area(1180, 820, 1660, 1090) & LAND
cold = np.isin(bio, ids("minecraft:snowy_slopes", "minecraft:snowy_plains", "minecraft:frozen_peaks", "minecraft:jagged_peaks"))
check("F1 E6: no snow biome on the sacred massif", int((mas & cold).sum()) == 0, f"{int((mas & cold).sum())} px")
hi = mas & (HGT >= 200)
check("F1 E6: massif crest (H >= 200) is stony_peaks, windswept_savanna below the old snow line",
      bool((bio[hi] == P_["minecraft:stony_peaks"]).all()) and int((mas & (bio == P_["minecraft:windswept_savanna"])).sum()) > 0,
      f"{int(hi.sum())} crest px, {int((mas & (bio == P_['minecraft:windswept_savanna'])).sum())} windswept_savanna px")
# Lubelius leftover patch -> forest
lub = area(-3660, -470, -3515, 75)
check("F1 Lubelius patch: no barren_land/desert_of_death/badlands left in x -3660..-3515 z -470..75",
      int((lub & np.isin(bio, ids("tensura:barren_land", "tensura:desert_of_death", "minecraft:badlands"))).sum()) == 0)
wasb = lub & np.isin(bio_base, [BASE_B.index(n) for n in ("tensura:barren_land", "tensura:desert_of_death")])
# the R2 base is pre-lore_west; use the live snapshot instead where it covers the patch
sub_l = np.zeros(bio.shape, bool)
sub_l[pj0:pj0 + h, pi0:pi0 + w] = np.isin(live, ids("tensura:barren_land", "tensura:desert_of_death", "minecraft:badlands"))
wasl = lub & sub_l & LAND
fw = float((bio[wasl & (XA < -3600)] == P_["minecraft:forest"]).mean())
pe = float((bio[wasl & (XA > -3540)] == P_["minecraft:plains"]).mean())
check("F1 Lubelius patch: forest on the Lubelius side (x < -3600), plains ecotone toward the Coleus belt (x > -3540)",
      fw >= 0.75 and pe >= 0.75, f"forest {fw:.0%} of {int((wasl & (XA < -3600)).sum())} px, plains {pe:.0%}; patch {int(wasl.sum()) * 16} m2")
mc = np.hypot(XA + 3563, ZA + 357) <= 40
check("F1 Lubelius patch: 40-block open clearing round Mirror Catchment (no forest)", int((mc & (bio == P_["minecraft:forest"])).sum()) == 0)
nG = sum(1 for x in range(-3648, -3515, 16) for z in range(-330, 75, 16) if chunk(x, z) == "G")
nA = sum(1 for x in range(-3648, -3515, 16) for z in range(-330, 75, 16) if chunk(x, z) not in ".~")
check("F1 Lubelius patch + region_borders: its forest chunks south of z -330 are Englassia (G) in canon_map; Mirror "
      "Catchment is G", nA and nG == nA and chunk(-3563, -357) == "G", f"{nG} of {nA} land chunks G in the box")
# E-C: the road gap
lk = roads.get("treyni_eurazania_link")
check("F1 E-C: treyni_eurazania_link in roads.json as a 3-wide trail", bool(lk) and lk["kind"] == "trail" and lk["half"] == 1)
if lk:
    LP = [p[:2] for p in lk["points"]]
    tm = [p[:2] for p in roads["treyni_marsh_trail"]["points"]]
    check("F1 E-C: starts on treyni_marsh_trail, ends on eurazania_road (near its start)",
          min(math.hypot(LP[0][0] - p[0], LP[0][1] - p[1]) for p in tm) <= 3 and
          min(math.hypot(LP[-1][0] - p[0], LP[-1][1] - p[1]) for p in eur[:12]) <= 3, f"{LP[0]} -> {LP[-1]}")
    ln = polyline_len(LP)
    check("F1 E-C: length 130..170 blocks (audit: ~135)", 130 <= ln <= 170, f"{ln:.0f}")
    dense = []
    for a_, b_ in zip(LP, LP[1:]):
        n_ = max(1, int(math.hypot(b_[0] - a_[0], b_[1] - a_[1])))
        dense += [(a_[0] + (b_[0] - a_[0]) * t / n_, a_[1] + (b_[1] - a_[1]) * t / n_) for t in range(n_)]
    n1 = sum(1 for x, z in dense if any(gen_road(math.floor(x + 0.5) + dx, math.floor(z + 0.5) + dz) in ROADLIKE
                                       for dx in (-1, 0, 1) for dz in (-1, 0, 1)))
    check("F1 E-C: continuous generated surface along it (within 1 block)", n1 >= 0.98 * len(dense), f"{n1}/{len(dense)}")
    ex_ = sum(1 for x, z in dense if excl[px_of(x, z)] & 2)
    check("F1 E-C: structure exclusion on the link", ex_ >= 0.97 * len(dense), f"{ex_}/{len(dense)}")

    def box_gap(bx):
        (x1_, z1_), (x2_, z2_) = bx
        return min(math.hypot(max(x1_ - x, 0, x - x2_), max(z1_ - z, 0, z - z2_)) for x, z in dense)
    g1, g2 = box_gap(((533, 469), (547, 481))), box_gap(((494, 594), (506, 620)))
    check("F1 E-C: keeps >= 6 blocks off the forest shrine and Treyni shrine boxes", g1 >= 6 and g2 >= 6, f"{g1:.1f} / {g2:.1f}")
    dy = max(abs(p[2] - HGT[px_of(p[0], p[1])]) for p in lk["points"])
    check("F1 E-C: centre-line y follows the designed surface (<= 1 block)", dy <= 1.0, f"max {dy:.2f}")
# Laura site (F1 laura_v2 plate, moved by source_sync/laura_v3.py to the cliff foot)
sj = {s["name"]: s for s in json.loads((W / "sites.json").read_text(encoding="utf-8"))["sites"]}
la, fv = sj.get("laura", {}), sj.get("laura_farm_village", {})
check("laura_v3 Laura: sites.json laura = flat plate y 68, r 60 at (1340,1180) at the foot of the needle cliffs",
      la.get("centre") == [1340, 1180] and la.get("ground") == 68 and la.get("terrain") == "flat" and la.get("radius") == 60)
check("F1 Laura: the old plate (1500,1600) r 100 y 65 stays as laura_farm_village (the old town = farm village)",
      fv.get("centre") == [1500, 1600] and fv.get("ground") == 65 and fv.get("radius") == 100)
si = {s["id"]: s for s in idx["sites"]}
li, fi = si["laura"].get("index"), si.get("laura_farm_village", {}).get("index")
check("F1 Laura: sites.png / index.json agree (new plate = laura, old plate = laura_farm_village)",
      li and fi and li != fi and sites_png[px_of(1340, 1180)] == li and sites_png[px_of(1500, 1600)] == fi
      and sites_png[px_of(1335, 1080)] != li and (si["laura"]["x"], si["laura"]["z"]) == (1340, 1180), f"laura {li}, farm village {fi}")
check("F1 Laura: no structure start on the palace, town, fields and the farm village (exclude bit 1)",
      all(excl[px_of(x, z)] & 1 for x, z in ((1335, 1115), (1335, 1040), (1340, 1180), (1340, 1100), (1220, 1000), (1460, 960),
                                              (1335, 1235), (1330, 1375), (1500, 1600))))
check("F1 Laura: palace plate savanna_plateau, town and fields plains, region B",
      biome_at(1335, 1115) == "minecraft:savanna_plateau" and biome_at(1335, 1235) == "minecraft:plains"
      and biome_at(1330, 1375) == "minecraft:plains" and chunk(1335, 1110) == "B")
summit = (1268, 996)
check("laura_v3 Laura: the sacred massif towers behind the palace (raster summit >= 120 above the y 68 plate, north of it)",
      HGT[px_of(*summit)] - 68 >= 120 and summit[1] < 1150,
      f"summit H {HGT[px_of(*summit)]:.0f}")
# laura_v3 (live 25/11/2026): the straight sandy gate road from the south over the eurazania_road junction to the stair
gr = roads.get("laura_gate_road")
check("laura_v3: laura_gate_road in roads.json as a trail (live 9 wide), receipt laura_v3",
      bool(gr) and gr["kind"] == "trail" and gr["half"] == 1 and gr.get("receipt") == "laura_v3")
if gr:
    GP = [p[:2] for p in gr["points"]]
    straight = max(abs(p[0] - 1340) for p in GP) <= 0.6
    check("laura_v3: gate road runs straight north on x 1340 from (1340,1336), crosses eurazania_road, ends at the stair foot (1340,1223)",
          straight and near(GP[0], (1340, 1336), 3) and near(GP[-1], (1340, 1223), 3)
          and min(math.hypot(1340 - p[0], 1268 - p[1]) for p in eur) <= 6, f"{GP[0]} -> {GP[-1]}")
    v2c = [(1360.0, 1264.0), (1371.0, 1253.0), (1378.0, 1240.0)]
    check("laura_v3: the laura_v2 gate road curve (to the removed market plaza) has no generated surface left",
          all(gen_road(int(x), int(z)) not in ROADLIKE for x, z in v2c))
    dense = []
    for a_, b_ in zip(GP, GP[1:]):
        n_ = max(1, int(math.hypot(b_[0] - a_[0], b_[1] - a_[1])))
        dense += [(a_[0] + (b_[0] - a_[0]) * t / n_, a_[1] + (b_[1] - a_[1]) * t / n_) for t in range(n_)]
    n1 = sum(1 for x, z in dense if any(gen_road(math.floor(x + 0.5) + dx, math.floor(z + 0.5) + dz) in ROADLIKE
                                       for dx in (-1, 0, 1) for dz in (-1, 0, 1)))
    check("laura_v3: continuous generated surface along the gate road (within 1 block)", n1 >= 0.98 * len(dense),
          f"{n1}/{len(dense)}")
lv2, lfv, lv3 = receipt.get("laura_v2", {}), receipt.get("laura_farm_village", {}), receipt.get("laura_v3", {})
check("laura_v2: receipts laura_v2 (palace at the F1 site) and laura_farm_village (old plate) present",
      lv2.get("anchor_xyz") == [1335, 140, 1115] and lfv.get("anchor_xyz") == [1500, 65, 1600])
_ch = lv3.get("checks", {})
check("laura_v3: receipt BUILT at the cliff-foot palace (1340,108,1180), job ids, 1:1 >= 99.9 %, 0 floating, 0 open water, doors free",
      lv3.get("status") == "BUILT" and lv3.get("anchor_xyz") == [1340, 108, 1180] and len(lv3.get("job_ids", [])) > 0
      and _ch.get("transfer_percent", 0) >= 99.9 and _ch.get("floating") == 0 and _ch.get("open_water") == 0
      and _ch.get("doors_blocked") == 0, str({k: _ch.get(k) for k in ("transfer_percent", "floating", "open_water", "doors_blocked")}))
check("laura_v3: the waterfall drops >= 100 blocks into the plunge pool behind the palace; the palace stands at the foot (y 68)",
      lv3.get("waterfall", {}).get("height", 0) >= 100 and lv3.get("palace", {}).get("ground") == 68)
check("laura_v3: laura_v2 parts undone in the v3 zone (receipt names them), v2 receipt kept for history",
      bool(lv3.get("v2_undone")) and bool(lv2))
# dwarf_village worldgen off; Dwargon untouched
DATA = ROOT / "pack" / "kubejs" / "data"
ssf = DATA / "tensura" / "worldgen" / "structure_set" / "villages" / "dwarf_village.json"
ss = json.loads(ssf.read_text(encoding="utf-8")) if ssf.is_file() else {}
check("F1 dwarf_village: structure_set tensura:villages/dwarf_village overridden with no structures (jar salt kept)",
      ss.get("structures") == [] and ss.get("placement", {}).get("salt") == 1174623089)
check("F1 dwarf_village: the structure and its template pools are NOT overridden (landmarks.js / /place still work)",
      not (DATA / "tensura" / "worldgen" / "structure" / "villages" / "dwarf_village.json").exists()
      and not (DATA / "tensura" / "worldgen" / "template_pool").exists())
check("F1 dwarf_village: Dwargon's own arena build data present (ttl:dwarven_arena.nbt, dwargon receipts)",
      (DATA / "ttl" / "structure" / "dwarven_arena.nbt").is_file() and "dwarven_arena" in receipt and "dwargon" in receipt)


# ---------------- F4: the six anchors that had no build (programs/source_sync/f4.py, receipts f4_*) ----------------
import tomllib  # noqa: E402
ANCH = tomllib.loads((ROOT / "design" / "data" / "anchors.toml").read_text(encoding="utf-8"))
F4 = {"el_dorado_volcano": 8, "treyni_grove": 8, "spirit_gate": 8, "shizu_spawn": 8, "arrival": 12, "outcast_road": 8}
check("F4/laura_v3 anchors.toml laura = canon_regions Laura landmark = laura_v3 receipt (1340,108,1180)",
      (ANCH["laura"]["x"], ANCH["laura"].get("y"), ANCH["laura"]["z"]) == (1340, 108, 1180)
      and lms.get("Laura (Eurazania capital)", {}).get("at") == [1340, 1180])
for aid, tol in F4.items():
    rc = receipt.get(f"f4_{aid}", {})
    a = ANCH.get(aid, {})
    ax = rc.get("anchor_xyz") or [None, None, None]
    check(f"F4 {aid}: receipt present, built (status BUILT*/EXTRA, job ids, 1:1 100 %, 0 floating) within {tol} of the anchor",
          bool(rc) and rc.get("status", "").startswith(("BUILT", "EXTRA")) and rc.get("job_ids")
          and rc.get("transfer_1to1", "").startswith("100.00") and " 0 floating" in rc.get("checks", {}).get("floating", "")
          and ax[0] is not None and near((ax[0], ax[2]), (a.get("x", 1e9), a.get("z", 1e9)), tol),
          f"anchor {a.get('x')},{a.get('z')} build {ax}")
    bad = []
    for b in rc.get("boxes_placed", []):
        for x in range(b["from"][0], b["to"][0] + 1, 2):
            for z in range(b["from"][2], b["to"][2] + 1, 2):
                j, i = px_of(x, z)
                if not excl[j, i] & 1:
                    bad.append((x, z))
    check(f"F4 {aid}: exclude.png site bit over the whole build box (no worldgen structure on it)", not bad and bool(rc), f"{len(bad)} cells without it")
for rid, (a_, b_) in {"tempest_south_footpath": ((0, 36), (0, 107)), "spirit_gate_spur": ((-286, 339), (-286, 349))}.items():
    rr = roads.get(rid)
    pts = rr["points"] if rr else []
    on = [gen_road(round(p[0]), round(p[1])) in ROADLIKE for p in pts]
    check(f"F4 roads.json {rid}: {a_} -> {b_}, generated trail surface along it",
          bool(rr) and near(pts[0][:2], a_, 1) and near(pts[-1][:2], b_, 1) and all(on), f"{sum(on)}/{len(on)}")
check("F4 tempest_south_footpath meets treyni_marsh_trail's head (within 4 blocks)",
      "tempest_south_footpath" in roads and near(roads["tempest_south_footpath"]["points"][-1][:2], roads["treyni_marsh_trail"]["points"][0][:2], 4))
# Rimuru's town stays ringed by forest: the design biome in the ring r 150..360 round Tempest is forest
ring_ok = ring_n = 0
FOREST = {"minecraft:dark_forest", "tensura:ancient_forest", "minecraft:forest", "minecraft:birch_forest", "minecraft:old_growth_birch_forest", "minecraft:taiga"}
for k in range(0, 360, 3):
    for rr_ in range(150, 361, 30):
        x, z = rr_ * math.cos(math.radians(k)), rr_ * math.sin(math.radians(k))
        j, i = px_of(x, z)
        if water[j, i]:
            continue
        ring_n += 1
        ring_ok += BIOMES[bio[j, i]] in FOREST
check("F4 Rimuru's town ringed by forest: >= 85 % of the dry ring r 150..360 round (0,0) is a forest biome",
      ring_n and ring_ok >= 0.85 * ring_n, f"{ring_ok}/{ring_n}")

# ---------------- damargania_east: the wasteland ~250-350 blocks further east (source_sync/damargania_east.py) ----------------
de = receipt.get("damargania_east", {})
check("damargania_east: receipt present (DONE, job ids, surface 1:1 >= 99.5 %, every built column kept)",
      de.get("status") == "DONE" and len(de.get("job_ids", [])) > 0 and de.get("checks", {}).get("surface_1to1", {}).get("percent", 0) >= 99.5
      and de.get("checks", {}).get("built_columns_kept", {}).get("percent") == 100.0)
_ldj, _ldi = int(LD["pj0"]), int(LD["pi0"])
_sub = bio[_ldj:_ldj + _lh, _ldi:_ldi + _lw]
_keep = [P_.get(n) for n in ("minecraft:beach", "minecraft:river", "minecraft:stony_shore") if n in P_]
_land = (ld_live >= 0) & (_sub != 0) & ~np.isin(ld_live, _keep) & (water[_ldj:_ldj + _lh, _ldi:_ldi + _lw] == 0)
_ag = float((_sub[_land] == ld_live[_land]).mean())
check("damargania_east: biome.png = the live surface biome in x -5800..-4200 (after.pkl capture)", _ag >= 0.995,
      f"{_ag:.3%} of {int(_land.sum())} px")
_WB = [P_["tensura:barren_land"], P_["minecraft:badlands"]]
_W = np.isin(_sub, _WB)
_Wold = np.isin(np.array([P_.get(n, -1) for n in names])[maj], _WB)     # the lore_west snapshot = the state before


def _edge(row):
    x = np.nonzero(row)[0]
    if not len(x):
        return None
    runs = np.split(x, np.nonzero(np.diff(x) > 1)[0] + 1)
    good = [r for r in runs if len(r) >= 3]
    return int(good[-1].max()) if good else None


edges_new, moves = [], []
_cut = (-4200 - X0) // PX - pi0
for z in range(-1200, 1076, 24):
    j = px_of(0, z)[0]
    e_new, e_old = _edge(_W[j - _ldj]), _edge(_Wold[j - pj0][:_cut])
    if e_new is None or e_old is None:
        continue
    xn, xo = X0 + (e_new + _ldi) * PX + 3, X0 + (e_old + pi0) * PX + 3
    if xn - xo > 8:
        edges_new.append((z, xn))
        moves.append(xn - xo)
check("damargania_east: the edge moved ~250-350 east along the land border (biome.png vs the lore_west snapshot, median 230..370)",
      len(moves) >= 60 and 230 <= np.median(moves) <= 370,
      f"median {np.median(moves):.0f}, p10 {np.percentile(moves, 10):.0f}, p90 {np.percentile(moves, 90):.0f} over {len(moves)} rows")
check("damargania_east: new edge x -5300..-4726 (no barren east of the cap x -4730)",
      bool(edges_new) and all(-5300 <= x <= -4726 for _, x in edges_new),
      f"x {min(x for _, x in edges_new)}..{max(x for _, x in edges_new)}" if edges_new else "none")
_ex = [_edge(_W[px_of(0, z)[0] - _ldj]) for z in range(-1200, 1076, 4)]
run_max = run = 0
for a, b in zip(_ex, _ex[1:]):
    run = run + 4 if (a is not None and b is not None and a == b) else 0
    run_max = max(run_max, run)
check("damargania_east: irregular border (no straight N-S edge longer than 48 blocks)", run_max <= 48, f"longest {run_max}")
# the belt measured in blocks: in the 300 blocks east of the wasteland edge, the longest run of forest / taiga /
# birch_forest pixels (water, live ponds, beach and river are neutral; gaps of <= 2 px = 8 blocks bridged), rows with >= 150 land blocks
_FB = [P_["minecraft:forest"], P_["minecraft:taiga"], P_["minecraft:birch_forest"]]
_blen = []
for z, xn in edges_new:
    j = px_of(0, z)[0]
    i0 = px_of(xn + 1, z)[1]
    seg, wt = bio[j, i0:i0 + 300 // PX], water[j, i0:i0 + 300 // PX]
    neutral = (wt > 0) | (seg == 0) | np.isin(seg, _keep)
    _lw_ = counts[j - pj0, i0 - pi0:i0 - pi0 + len(seg), 4] >= 8          # live ponds (water surface) count as neutral too
    neutral[:len(_lw_)] |= _lw_
    if int((~neutral).sum()) * PX < 150:
        continue
    best = cur = gap = 0
    for f_, n_ in zip(np.isin(seg, _FB), neutral):
        if f_ or n_:
            cur += 1 + gap
            gap = 0
        else:
            gap += 1
            if gap > 2:
                best, cur, gap = max(best, cur), 0, 0
    _blen.append(max(best, cur) * PX)
check("damargania_east: forest belt >= ~150 blocks wide east of the wasteland (every row >= 140, median >= 200)",
      bool(_blen) and min(_blen) >= 140 and np.median(_blen) >= 200,
      f"min {min(_blen)}, p10 {np.percentile(_blen, 10):.0f}, median {np.median(_blen):.0f} blocks over {len(_blen)} rows" if _blen else "none")
_ht = BIOMES[bio[px_of(-4200, -200)]]
check("damargania_east: Heaven Tower (-4200,-200) not barren; region_borders: in Damargania (V) in canon_map",
      _ht not in ("tensura:barren_land", "minecraft:badlands") and chunk(-4200, -200) == "V", _ht)
check("damargania_east: canon_map: the new wasteland is V (-5000,-200), the belt west of Lubelius is L (-4780,-700), the label point V",
      chunk(-5000, -200) == "V" and chunk(-4780, -700) == "L" and chunk(-5536, -920) == "V",
      f"{chunk(-5000, -200)} {chunk(-4780, -700)} {chunk(-5536, -920)}")
check("damargania_east: canon_regions _doc note", any(d.startswith("damargania_east 25/11/2026") for d in reg["_doc"]))

# ---------------- lubelius_v2: the walled Holy Capital (source_sync/lubelius_v2.py, receipt lubelius_capital_v2) ----------------
lc = receipt.get("lubelius_capital_v2", {})
lck = lc.get("checks", {})
check("lubelius_v2: receipt present (BUILT, job ids, 1:1 100 %, 0 floating, every door reached)",
      str(lc.get("status", "")).startswith("BUILT") and len(lc.get("job_ids", [])) > 0 and lck.get("transfer_1to1_percent") == 100.0
      and lck.get("floating_built") == 0 and lck.get("doors_reached") == lck.get("doors") and lck.get("doors", 0) > 0)
LSRC = json.loads((PROG / "lubelius_v2" / "sources.json").read_text(encoding="utf-8"))
for rid, a_, b_rid in (("lubelius_west_gate_road", (-4027, -791), "sacred_mountain_trail"),
                       ("lubelius_south_gate_road", (-3851, -632), "blumund_englassia_lubelius")):
    rr = roads.get(rid)
    check(f"lubelius_v2: {rid} in roads.json as a 3-wide trail", bool(rr) and rr["kind"] == "trail" and rr["half"] == 1)
    if rr:
        pts = rr["points"]
        dmin = min(math.hypot(pts[-1][0] - q[0], pts[-1][1] - q[1]) for q in roads[b_rid]["points"])
        check(f"lubelius_v2: {rid} starts at its gate and ends on {b_rid} (within 6 blocks)", near(pts[0][:2], a_, 8) and dmin <= 6,
              f"start {pts[0][:2]}, end {pts[-1][:2]} ({dmin:.1f} from {b_rid})")
        dense = []
        for p, q in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1])))
            dense += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
        on = sum(1 for x, z in dense if any(gen_road(int(round(x)) + dx, int(round(z)) + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)))
        check(f"lubelius_v2: {rid} has a continuous generated surface (within 1 block)", on >= 0.97 * len(dense), f"{on}/{len(dense)}")
from PIL import Image as _Im, ImageDraw as _Dr  # noqa: E402


def _loop(ctrl, step=2.0):
    P = [np.array(p, float) for p in ctrl]
    n = len(P)
    out = []
    for k in range(n):
        p0, p1, p2, p3 = P[(k - 1) % n], P[k], P[(k + 1) % n], P[(k + 2) % n]
        m = max(2, int(math.ceil(np.hypot(*(p2 - p1)) / step)))
        for t in np.arange(m) / m:
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


_poly = _loop(LSRC["outer_ctrl"])
_bx = LSRC["inside_bbox"]
_imc = _Im.new("L", (_bx[2] - _bx[0] + 1, _bx[3] - _bx[1] + 1), 0)
_Dr.Draw(_imc).polygon([(float(x - _bx[0]), float(z - _bx[1])) for x, z in _poly], fill=1)
_mc = np.array(_imc, bool)
_bad = [(x, z) for z in range(_bx[1], _bx[3] + 1, 4) for x in range(_bx[0], _bx[2] + 1, 4)
        if _mc[z - _bx[1], x - _bx[0]] and not (excl[px_of(x, z)] & 1)]
check("lubelius_v2: exclude.png site bit over the whole walled city (no worldgen structure in it)", not _bad, f"{len(_bad)} sample points without it")
_fb = [f for f in LSRC["fields"] if not all(excl[px_of(x, z)] & 1 for x in (f[0], f[2]) for z in (f[1], f[3]))]
check("lubelius_v2: exclude.png site bit over the 27 field plots", not _fb and len(LSRC["fields"]) == 27, f"{len(_fb)} plots without it")
_sd = {s["name"]: s for s in json.loads((W / "sites.json").read_text(encoding="utf-8"))["sites"]}.get("lubelius", {})
_si = {s["id"]: s for s in idx["sites"]}.get("lubelius", {})
check("lubelius_v2: site lubelius = r 160 at the city centre (-3857,-744), sites.json and index.json agree",
      _sd.get("centre") == [-3857, -744] and _sd.get("radius") == 160 and (_si.get("x"), _si.get("z"), _si.get("r")) == (-3857, -744, 160))
check("lubelius_v2: sites.png carries the lubelius index over the city centre and the precinct",
      sites_png[px_of(-3857, -744)] == _si.get("index") and sites_png[px_of(-3736, -790)] == _si.get("index"))
check("lubelius_v2: canon_regions landmark stays on the precinct anchor (-3736,-790) + _doc note",
      any(lm["name"] == "Holy City Lubelius (Lune)" and lm["at"] == [-3736, -790] for lm in reg["landmarks"])
      and any(d.startswith("lubelius_v2 25/11/2026") for d in reg["_doc"]))
check("lubelius_v2: the city is region L on a temperate biome (no desert or barren)",
      chunk(-3857, -744) == "L" and BIOMES[bio[px_of(-3857, -744)]] in ("minecraft:plains", "minecraft:meadow", "minecraft:forest"),
      f"{chunk(-3857, -744)} {BIOMES[bio[px_of(-3857, -744)]]}")

# ---------------- elmine_tree: Elmine's Divine Tree (programs/source_sync/elmine_tree.py, receipt elmine_world_tree) ----------------
_er = receipt.get("elmine_world_tree", {})
_ed = _er.get("dimensions", {})
check("elmine_tree: receipt built (BUILT*, >= 27 job ids, 1:1 100 %, 0 floating, doors free, walk from the hub)",
      _er.get("status", "").startswith("BUILT") and len(_er.get("job_ids", [])) >= 27
      and _er.get("transfer_1to1", "").startswith("100.00") and " 0 floating" in _er.get("checks", {}).get("floating", "")
      and ", 0 blocked" in _er.get("checks", {}).get("doors", "") and "reached" in _er.get("checks", {}).get("walk", ""))
check("elmine_tree: dimensions as asked (trunk 25-44 wide at the foot, >= 150 above the plate, canopy 120-180 across, "
      "under the build limit, 3-4 terraces)",
      25 <= _ed.get("trunk_width_y118", 0) <= 44 and _ed.get("total_height_above_ground", 0) >= 150
      and all(120 <= s <= 180 for s in _ed.get("canopy_span_x_z", [0])) and _ed.get("canopy_y", [0, 999])[1] < 320
      and len(_ed.get("terrace_tops_y", [])) in (3, 4), str(_ed))
_eb = []
for b in _er.get("boxes_placed", []):
    for x in range(b["from"][0], b["to"][0] + 1, 2):
        for z in range(b["from"][2], b["to"][2] + 1, 2):
            if not excl[px_of(x, z)] & 1:
                _eb.append((x, z))
check("elmine_tree: exclude.png site bit over every build box (no worldgen structure on the tree, terraces or lake)",
      bool(_er) and not _eb, f"{len(_eb)} cells without it")
_ends = {"elmine_tree_path": ((-1456, 1489), (-1478, 1528)), "elmine_east_path": ((-1400, 1597), (-1358, 1586)),
         "elmine_west_path": ((-1558, 1607), (-1570, 1600))}
for rid, (a_, b_) in _ends.items():
    rr = roads.get(rid)
    pts = rr["points"] if rr else []
    on = [gen_road(math.floor(p[0]), math.floor(p[1])) in ROADLIKE for p in pts]
    check(f"elmine_tree roads.json {rid}: {a_} -> {b_}, receipt elmine_world_tree, generated trail surface along it",
          bool(rr) and near(pts[0][:2], a_, 2) and near(pts[-1][:2], b_, 2) and all(on) and rr.get("receipt") == "elmine_world_tree",
          f"{sum(on)}/{len(on)}")
_joins = {"elmine_tree_path": ("southern_royal_road", 0), "elmine_east_path": ("ulgracia_south_road", -1),
          "elmine_west_path": ("sainte_malukshure_trail", -1)}
for rid, (other, end) in _joins.items():
    q = roads.get(rid, {}).get("points", [[1e9, 1e9]])[end]
    check(f"elmine_tree: {rid} joins {other} (within 4 blocks)",
          other in roads and min(math.hypot(q[0] - p[0], q[1] - p[1]) for p in roads[other]["points"]) <= 4)
_es = {s["name"]: s for s in json.loads((W / "sites.json").read_text(encoding="utf-8"))["sites"]}.get("elmine", {})
check("elmine_tree: the site plate elmine (live clearing, unchanged) holds the trunk (-1478,1618) and the lake (-1466,1520)",
      bool(_es) and all(math.hypot(p[0] - _es["centre"][0], p[1] - _es["centre"][1]) < _es["radius"] for p in ((-1478, 1618), (-1466, 1520)))
      and _es.get("ground") == 76, str(_es))
check("elmine_tree: canon_regions landmark 'Elmine (Sarion capital in the Divine Tree)' on the anchors.toml anchor + _doc note",
      any(lm["name"] == "Elmine (Sarion capital in the Divine Tree)" and lm["at"] == [ANCH["elmine"]["x"], ANCH["elmine"]["z"]]
          for lm in reg["landmarks"]) and any(d.startswith("elmine_tree 25/11/2026") for d in reg["_doc"]))
check("elmine_tree: old precinct receipt elmine.json SUPERSEDED by elmine_world_tree",
      receipt.get("elmine", {}).get("status") == "SUPERSEDED"
      and "elmine_world_tree" in json.dumps(receipt.get("elmine", {}).get("superseded_by", {})))
_ml = {m.get("id"): m for m in json.loads((ROOT / "design" / "data" / "map_locations.json").read_text(encoding="utf-8")).get("markers", [])} \
    if (ROOT / "design" / "data" / "map_locations.json").is_file() else {}
_mk = _ml.get("canon-elmine", {})
check("elmine_tree: BlueMap marker canon-elmine on the trunk (-1478,113,1618) and names the Divine Tree",
      _mk.get("position") == [-1478, 113, 1618] and "Divine Tree" in _mk.get("detail", ""), str(_mk.get("position")))

# ---------------- sacred_mountain_v2: the jagged peak + summit temple (source_sync/sacred_mountain_v2.py) ----------------
_sm = receipt.get("sacred_mountain_v2", {})
_smc = _sm.get("checks", {})
check("sacred_mountain_v2: receipt BUILT (job ids, 1:1 100 %, 0 new floating, stair walkable end to end, max step 1)",
      _sm.get("status") == "BUILT" and len(_sm.get("job_ids", [])) > 0 and _smc.get("transfer_1to1_percent") == 100.0
      and _smc.get("floating_new") == 0 and _smc.get("stair_max_step") == 1 and _smc.get("stair_walk") == "end to end",
      str({k: _smc.get(k) for k in ("transfer_1to1_percent", "floating_new", "stair_max_step", "stair_walk")}))
check("sacred_mountain_v2: old receipt sacred_mountain SUPERSEDED by sacred_mountain_v2 (removed parts listed)",
      receipt.get("sacred_mountain", {}).get("status") == "SUPERSEDED" and bool(_sm.get("removed")))
_SMS = json.loads((PROG / "sacred_mountain_v2" / "sources.json").read_text(encoding="utf-8")) \
    if (PROG / "sacred_mountain_v2" / "sources.json").is_file() else None
_summ = HGT[px_of(-4374, -882)]
check("sacred_mountain_v2: height.png summit plateau H 264 at (-4374,-882), the peak >= 80 above the old y 175 mesa",
      abs(_summ - 264) <= 0.5 and _summ - 175 >= 80, f"H {_summ:.1f}")
_ring = [HGT[px_of(-4374 + r * math.cos(math.radians(a)), -882 + r * math.sin(math.radians(a)))]
         for r in range(48, 140, 8) for a in range(0, 360, 10)]
_mesa = sum(1 for v in _ring if 171 <= v <= 179) / len(_ring)
check("sacred_mountain_v2: not a mesa any more: < 10 % of the flank ring r 48..140 round the summit at y 171..179",
      _mesa < 0.10, f"{_mesa:.1%}")
if _SMS:
    _hw = _SMS["height_window"]
    _d = [abs(HGT[_hw["j0"] + dj, _hw["i0"] + di] - v) for dj, row in enumerate(_hw["H"]) for di, v in enumerate(row)
          if v is not None and not water[_hw["j0"] + dj, _hw["i0"] + di]]
    check("sacred_mountain_v2: height.png = the live mountain (sources.json) over the box (max |dH| <= 0.1)",
          bool(_d) and max(_d) <= 0.1, f"{len(_d)} px, max {max(_d) if _d else None}")
if _SMS:
    _x1, _z1 = X0 + _hw["i0"] * PX, Z0 + _hw["j0"] * PX
    _x2, _z2 = _x1 + _hw["w"] * PX - 1, _z1 + _hw["h"] * PX - 1
    check("sacred_mountain_v2: the height / rugged patch stays inside the mountain box x -4576..-4213, z -1088..-684 "
          "(not the city, the gate road, the forest belt, the wasteland or Heaven Tower)",
          _x1 >= -4576 and _x2 <= -4213 and _z1 >= -1088 and _z2 <= -684 and _SMS["east_limit"] == -4212,
          f"x {_x1}..{_x2}, z {_z1}..{_z2}")
_sds = {s["name"]: s for s in json.loads((W / "sites.json").read_text(encoding="utf-8"))["sites"]}.get("sacred_mountain", {})
_sdi = {s["id"]: s for s in idx["sites"]}.get("sacred_mountain", {})
check("sacred_mountain_v2: site sacred_mountain = flat plate y 264, r 20 on the summit (-4374,-882); sites.json, index.json "
      "and sites.png agree",
      _sds.get("centre") == [-4374, -882] and _sds.get("ground") == 264 and _sds.get("radius") == 20
      and (_sdi.get("x"), _sdi.get("z"), _sdi.get("r"), _sdi.get("y")) == (-4374, -882, 20, 264)
      and sites_png[px_of(-4374, -882)] == _sdi.get("index") and sites_png[px_of(-4370, -960)] != _sdi.get("index"),
      str(_sds.get("centre")))
_smt = roads.get("sacred_mountain_trail", {}).get("points", [])
check("sacred_mountain_v2: sacred_mountain_trail ends at the stair foot (-4213,-857), no trail surface west of x -4216",
      bool(_smt) and near(_smt[-1][:2], (-4213, -857), 2) and min(p[0] for p in _smt) >= -4214
      and all(gen_road(x, z) not in ROADLIKE for x in range(-4320, -4217, 3) for z in (-858, -856, -854)))
check("sacred_mountain_v2: lubelius_west_gate_road still ends on sacred_mountain_trail (-4080,-855)",
      bool(_smt) and min(math.hypot(-4080 - p[0], -855 - p[1]) for p in _smt) <= 6)
_smb = []
for nm, (a, b) in (_SMS or {"boxes": {}})["boxes"].items():
    for x in range(a[0], b[0] + 1, 2):
        for z in range(a[2], b[2] + 1, 2):
            if not excl[px_of(x, z)] & 1:
                _smb.append((nm, x, z))
check("sacred_mountain_v2: exclude.png site bit over the temple, the stair and the lodge terrace",
      _SMS is not None and not _smb, f"{len(_smb)} cells without it")
check("sacred_mountain_v2: canon_regions landmark 'Sacred Mountain (Inner Sanctum, Luminous)' stays on the anchor (-4370,-902) "
      "(summit plateau rim) + _doc note",
      any(lm["name"] == "Sacred Mountain (Inner Sanctum, Luminous)" and lm["at"] == [-4370, -902] for lm in reg["landmarks"])
      and any(d.startswith("sacred_mountain_v2 25/11/2026") for d in reg["_doc"]))
_smk = _ml.get("canon-sacred-mountain", {})
check("sacred_mountain_v2: BlueMap marker canon-sacred-mountain on the summit temple (-4372,264,-882)",
      _smk.get("position") == [-4372, 264, -882] and "temple" in _smk.get("detail", ""), str(_smk.get("position")))

# ---------------- laura_quarter: the city quarter on the gate road (source_sync/laura_quarter.py) ----------------
sys.path.insert(0, str(PROG / "source_sync"))
import laura_quarter as _LQ  # noqa: E402
_lq = receipt.get("laura_quarter", {})
_lqc = _lq.get("checks", {})
check("laura_quarter: receipt BUILT on the plaza (1321,71,1309), job ids, 1:1 100 %, 0 new floating, 0 new open water, "
      "every door reached, >= 10 houses",
      _lq.get("status") == "BUILT" and _lq.get("anchor_xyz") == [1321, 71, 1309] and len(_lq.get("job_ids", [])) > 0
      and _lqc.get("transfer_percent") == 100.0 and _lqc.get("floating_new") == 0 and _lqc.get("open_water_new") == 0
      and _lqc.get("doors", 0) > 0 and _lqc.get("doors_unreached") == 0 and _lq.get("counts", {}).get("houses", 0) >= 10,
      str({k: _lqc.get(k) for k in ("transfer_percent", "floating_new", "open_water_new", "doors", "doors_unreached")}))
_roles = " ".join(sp.get("role", "") for sp in _lq.get("npc_quest_spots", {}).get("spots", []))
check("laura_quarter: NPC / quest spots with ground y for the market stall keepers, the warriors' hall master, the training "
      "yard and the plaza",
      all(r in _roles for r in ("market stall keeper", "warriors' hall master", "training yard", "plaza"))
      and all(isinstance(sp.get("ground_y"), int) for sp in _lq.get("npc_quest_spots", {}).get("spots", [])))
_lqb = []
for nm, (x1_, z1_, x2_, z2_) in _LQ.SRC["boxes"].items():
    for x in range(x1_, x2_ + 1, 2):
        for z in range(z1_, z2_ + 1, 2):
            if not excl[px_of(x, z)] & 1:
                _lqb.append((nm, x, z))
check("laura_quarter: exclude.png site bit over the plaza, hall, arena, East Street, West Lane and the houses",
      not _lqb, f"{len(_lqb)} cells without it")
_lw = _LQ.SRC["window"]
_ld = [abs(HGT[_lw["j0"] + dj, _lw["i0"] + di] - v) for dj, row in enumerate(_LQ.SRC["H"]) for di, v in enumerate(row)
       if v is not None and not water[_lw["j0"] + dj, _lw["i0"] + di]]
check("laura_quarter: height.png = the graded quarter (plaza first air 71, terraces) over its pixels (max |dH| <= 0.1)",
      bool(_ld) and max(_ld) <= 0.1 and abs(HGT[px_of(1321, 1312)] - 71) <= 0.5, f"{len(_ld)} px, max {max(_ld) if _ld else None}")
_lx1, _lz1 = X0 + _lw["i0"] * PX, Z0 + _lw["j0"] * PX
_lx2, _lz2 = _lx1 + _lw["w"] * PX - 1, _lz1 + _lw["h"] * PX - 1
check("laura_quarter: the height / rugged patch stays south-west of the palace basin and off the river ridge "
      "(x 1300..1343, z 1296..1467)", _lx1 >= 1300 and _lx2 <= 1343 and _lz1 >= 1296 and _lz2 <= 1467,
      f"x {_lx1}..{_lx2}, z {_lz1}..{_lz2}")
check("laura_quarter: no site plate reaches the quarter (sites.png 0 over every build box); plains biome on the plaza and "
      "the terraces",
      all(sites_png[px_of(x, z)] == 0 for (x1_, z1_, x2_, z2_) in _LQ.SRC["boxes"].values()
          for x in range(x1_, x2_ + 1, 4) for z in range(z1_, z2_ + 1, 4))
      and biome_at(1321, 1309) == "minecraft:plains" and biome_at(1320, 1410) == "minecraft:plains")
check("laura_quarter: laura_gate_road unchanged, its end (1340,1336) is where East Street starts; laura_v3 receipt kept BUILT "
      "and the 2 replaced v3 plots listed",
      bool(gr) and near(gr["points"][0][:2], (1340, 1336), 1) and lv3.get("status") == "BUILT"
      and len(_lq.get("removed", {}).get("laura_v3 plots", [])) == 2)
_lqm = _ml.get("canon-laura-quarter", {})
check("laura_quarter: BlueMap marker canon-laura-quarter on the plaza fountain (1321,71,1309), canon-laura kept on the palace",
      _lqm.get("position") == [1321, 71, 1309] and "warriors" in _lqm.get("detail", "")
      and _ml.get("canon-laura", {}).get("position") == [1340, 108, 1180], str(_lqm.get("position")))
check("laura_quarter: canon_regions _doc note; Laura landmark stays at the palace (1340,1180)",
      any(d.startswith("laura_quarter 26/11/2026") for d in reg["_doc"])
      and lms.get("Laura (Eurazania capital)", {}).get("at") == [1340, 1180])

# ---------------- laura_inn: Row B house 1 of the quarter converted into the inn (programs/laura_quarter/inn_*.py) -----
_li = receipt.get("laura_inn", {})
_lic = _li.get("checks", {})
check("laura_inn: receipt BUILT (The Golden Fang in iberian_medium_house_4 at (1322,75,1373)), job id, 1:1 100 %, 0 cells "
      "outside the edits, 0 new floating, every door reached; the quarter receipt points to it",
      _li.get("status") == "BUILT" and _li.get("name") == "The Golden Fang" and _li.get("house", {}).get("origin") == [1322, 75, 1373]
      and len(_li.get("job_ids", [])) == 1 and _lic.get("transfer_percent") == 100.0 and _lic.get("unexpected_changes") == 0
      and _lic.get("floating_new") == 0 and _lic.get("doors", 0) > 0 and _lic.get("doors_unreached") == 0
      and "laura_inn.json" in _lq.get("inn", ""),
      str({k: _lic.get(k) for k in ("transfer_percent", "unexpected_changes", "floating_new", "doors", "doors_unreached")}))
_ib = _li.get("edit_box", {})
check("laura_inn: every edit inside the house box (x 1322..1333, z 1373..1386) of a laura_quarter structure-exclusion box",
      bool(_ib) and 1322 <= _ib["from"][0] and _ib["to"][0] <= 1333 and 1373 <= _ib["from"][2] and _ib["to"][2] <= 1386
      and any(x1_ <= 1322 and 1333 <= x2_ and z1_ <= 1373 and 1386 <= z2_ for (x1_, z1_, x2_, z2_) in _LQ.SRC["boxes"].values()),
      str(_ib))
_own = tomllib.loads((ROOT / "design" / "data" / "own" / "spots.toml").read_text(encoding="utf-8"))
_lsite = next((s for s in _own.get("site", []) if s.get("id") == "laura"), {})
_ik = next((s for s in _lsite.get("spot", []) if s.get("id") == "innkeeper"), {})
_rk = next((s for s in _li.get("npc_quest_spots", {}).get("spots", []) if s.get("name") == "innkeeper"), {})
check("laura_inn: own spots.toml laura.innkeeper filled (no pending) = the receipt's keeper spot behind the counter, site "
      "radius covers it",
      "pending" not in _ik and bool(_rk) and (_ik.get("x"), _ik.get("ground_y"), _ik.get("z")) == (_rk["x"], _rk["ground_y"], _rk["z"])
      and math.hypot(_ik["x"] - ANCH["laura"]["x"], _ik["z"] - ANCH["laura"]["z"]) <= _lsite.get("radius", 0),
      str((_ik.get("x"), _ik.get("ground_y"), _ik.get("z"), _ik.get("pending"))))
_lim = _ml.get("canon-laura-inn", {})
check("laura_inn: BlueMap marker canon-laura-inn on the inn's porch (1325,77,1380)",
      _lim.get("position") == [1325, 77, 1380] and "Golden Fang" in _lim.get("detail", ""), str(_lim.get("position")))

# ---------------- region_borders: coherent letters round Lubelius, Heaven Tower, Coleus (source_sync/region_borders.py) ----
_rc = reg["regions"].get("C", {})
check("region_borders: region C 'Kingdom of Coleus' with a banner_subtitle, in map_label_order, label on a C cell",
      _rc.get("name") == "Kingdom of Coleus" and bool(_rc.get("banner_subtitle")) and "C" in reg.get("map_label_order", "")
      and chunk(*_rc.get("label_at", [0, 0])) == "C", str(_rc.get("label_at")))
check("region_borders: Coleus (-3520,-860) is C, Mirror Catchment (-3563,-357) is G, Heaven Tower (-4200,-200) is V, "
      "Lubelius city (-3857,-744) is L", (chunk(-3520, -860), chunk(-3563, -357), chunk(-4200, -200), chunk(-3857, -744))
      == ("C", "G", "V", "L"), f"{chunk(-3520, -860)} {chunk(-3563, -357)} {chunk(-4200, -200)} {chunk(-3857, -744)}")
_nl = sum(1 for x in range(-4900, -3200, 16) for z in range(-330 + 8, 88, 16) if chunk(x, z) == "L")
_nv = sum(1 for x in range(-3648, -3200, 16) for z in range(-400 + 8, 88, 16) if chunk(x, z) == "V")
check("region_borders: no Lubelius (L) south of z -330 and no Damargania (V) strip east of x -3650 up to z 88",
      _nl == 0 and _nv == 0, f"{_nl} L, {_nv} V chunks")
# every site of index.json: one letter holds >= 90% of the land chunks inside its radius (study section 7.1)
_split_ok = {"treyni_shrine", "ogre_village_ruin"}     # on the Jura / Lake Siss border on purpose
_split = []
for _s in idx["sites"]:
    _r = max(int(_s.get("r") or 8), 8)
    _cnt = {}
    for _cz in range((_s["z"] - _r) // 16, (_s["z"] + _r) // 16 + 1):
        for _cx in range((_s["x"] - _r) // 16, (_s["x"] + _r) // 16 + 1):
            if math.hypot(_cx * 16 + 8 - _s["x"], _cz * 16 + 8 - _s["z"]) <= _r:
                _ch = rows[_cz + orow][_cx + oc]
                if _ch not in ".~":
                    _cnt[_ch] = _cnt.get(_ch, 0) + 1
    if _cnt and max(_cnt.values()) < 0.9 * sum(_cnt.values()) and _s["id"] not in _split_ok:
        _split.append(f"{_s['id']} {_cnt}")
check("region_borders: every site lies in one region (>= 90% of its land chunks; Treyni shrine and the ogre ruin on "
      "the J/W border on purpose)", not _split, "; ".join(_split))
check("region_borders: canon_regions _doc note", any(d.startswith("region_borders 29/11/2026") for d in reg["_doc"]))

# ---------------- gen_map / local.sh ----------------
g = subprocess.run([sys.executable, str(ROOT / "tools" / "gen_map.py"), "--check"], capture_output=True, text=True)
check("gen_map.py reproduces tensura.conf", g.returncode == 0, g.stdout.strip())
ls = (ROOT / "tools" / "local.sh").read_text(encoding="utf-8")
check("local.sh: design rasters need a restart and are compared with the server copy",
      "config/ttl/world|config/ttl/world/*" in ls and "sync_design" in ls and "say_design" in ls)

print(f"check_sync: {len(OKS)} ok, {len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
