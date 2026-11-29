"""Source sync (24/11/2026): make pack/config/ttl/world/* and canon_regions.json describe the live world's edits of
today, so a regeneration does not undo them. Run from the repo root:

    python world/build/programs/source_sync/live_west.py    # once: lore_west snapshot -> live_west.npz
    python world/build/programs/source_sync/apply.py         # edits the rasters in place (idempotent)

Ground truth per item (world/build/receipts/<id>.json and the programs named there):
  southern_tunnel           programs/southern_tunnel/gen.py constants (leg A (-790,838) -> B (-1096,1144), portals t 46/400,
                            floor 72 + t/LT, old trail removed for 48 < t < 398)
  tempest_roads_early       programs/tempest_roads_early/changes.json (the exact outer-edge cells turned back to ground)
  sainte_malukshure_harbour programs/sainte_harbour/conn_centre.json + trail_centre.json (centre line, e = 2 * walk y)
  trails_siss_ameld         programs/trails_siss_ameld/siss_cells.json + ameld_cells.json (centre line S/e, bridge cells)
  lake_siss_cleanup         the receipt's structure box (no structure start there any more)
  lore_west                 programs/lore_west/biomes*_place.json (every set_biome rectangle, in order) + live_west.npz
                            (after3b.pkl = the live state after pass 3b, checked equal to the live world on 6 tiles)
Nothing here touches height.png, rugged.png, water.png, sites.json or sites.png (the live terrain was not regraded).

Packages damargania_east and lubelius_v2 (25/11/2026, damargania_east.py / lubelius_v2.py, called after F4): the live
expansion of Dagruel's wasteland and the walled Holy Capital of Lubelius.
Package laura_v3 (25/11/2026, laura_v3.py, called last): Laura's palace at the foot of the needle cliffs, the straight
gate road, site laura moved to the cliff foot.
Package elmine_tree (25/11/2026, elmine_tree.py, called after laura_v3): Elmine's Divine Tree (three 3-wide paths,
worldgen exclusion over the build boxes, canon_regions note).
Package sacred_mountain_v2 (25/11/2026, sacred_mountain_v2.py, called last): the Sacred Mountain as a jagged rock peak
with the summit temple; the only package that patches height.png and rugged.png (the mountain box, from the live terrain).
Package laura_quarter (26/11/2026, laura_quarter.py, called after sacred_mountain_v2): Laura's city quarter on the gate
road below the palace (exclude.png site bit over its build boxes, height.png / rugged.png over its terraces).
Package region_borders (29/11/2026, region_borders.py, called last for canon_map.txt and canon_regions.json): coherent
region letters round Lubelius, Heaven Tower and Coleus (new region C); letters only, no raster.
Package F4 (25/11/2026, f4.py, called after F1): the six anchor builds (two footpaths, worldgen exclusion, Laura
landmark at the built palace anchor).

Package F1 (same day, f1.py, called from main() below): the PLANNED fixes of world/build/BUILD_AUDIT.md (Eurazania
rebiome, the road gap trail, the Lubelius forest, the Laura v2 site, canon_regions E13; Heaven Tower stays). f1.py does
write sites.json and sites.png (from the same base). Live apply plans: world/build/programs/{fix_eurazania,laura_v2}/PLAN.md.
"""
import json
import os
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools" / "world"))
import pngcodec  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import f1  # noqa: E402
import f4  # noqa: E402
import damargania_east  # noqa: E402
import lubelius_v2  # noqa: E402
import laura_v3  # noqa: E402
import elmine_tree  # noqa: E402
import sacred_mountain_v2  # noqa: E402
import laura_quarter  # noqa: E402
import region_borders  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
W = ROOT / "pack" / "config" / "ttl" / "world"
PROG = ROOT / "world" / "build" / "programs"
REGIONS = ROOT / "pack" / "config" / "ttl" / "canon_regions.json"
# Inputs come from the pre-sync copies (world/build/sync_backup, the R2 import state) so a re-run gives the same result.
BAK = ROOT / "world" / "build" / "sync_backup"
BASE = BAK / "pack" / "config" / "ttl" / "world" if (BAK / "pack" / "config" / "ttl" / "world" / "road.png").is_file() else W
BASE_REGIONS = BAK / "pack" / "config" / "ttl" / "canon_regions.json" if BASE != W else REGIONS
BASE_CONF = (BAK if BASE != W else ROOT) / "pack" / "config" / "bluemap" / "maps" / "tensura.conf"
X0, Z0, PX = -7680, -6144, 4
ROAD_CLASS = {"none": 0, "corridor": 1, "trail": 2, "main": 3, "trail_bridge": 4, "main_bridge": 5}
EXCL_ROAD = 2
# Surface pixels: centre within SURF blocks of the centre line. svg2rasters uses half + 2 (3 for a trail), which the
# generator's bilinear >= 0.5 rule turns into 4-8 blocks; 2.5 gives ~4 blocks (nearest to the live 3) and still keeps
# the surface continuous on diagonals (2.0 left ~10% of the live centre line just off the 1-pixel band).
SURF = float(os.environ.get("TTL_SYNC_SURF", "2.5"))
S2 = math.sqrt(2)

# southern_tunnel (programs/southern_tunnel/gen.py)
TUN_A, TUN_LT, TUN_TN, TUN_TS = (-790.0, 838.0), 306 * S2, 46.0, 400.0
TUN_OLD = (48.0, 398.0)          # the old trail over the pass was replaced for TN + 2 < t < TS - 2
# lake_siss_cleanup: the Iron's Spellbooks stilt house box (structure exclusion, road bit: no dry mask over the lake)
SISS_HOUSE = (1280, 81, 1306, 96)
# lore_west (receipt pass 1 areas, retag of Heaven Tower / Pitch Orchard to Lubelius)
LUB_RECTS = [(-4700, -1100, -3640, -330), (-3950, -330, -3650, -150)]
HEAVEN = (-4200, -200, 250)
VOID_LABEL = [-5536, -920]
NEW_BIOMES = ["minecraft:taiga", "minecraft:badlands"]
NEW_COLOURS = [(49, 85, 74), (217, 69, 21)]     # vanilla map colours of taiga / badlands


def px(x, z):
    return int((x - X0) // PX), int((z - Z0) // PX)


def centre(i, j):
    return X0 + (i + 0.5) * PX, Z0 + (j + 0.5) * PX


def load_png(name):
    im = Image.open(BASE / name)
    return im, np.array(im)


def resample(pts, ys, step=4.0):
    """[[x, z, y, 0]] every `step` blocks of arc along a dense centre line (ends kept), like svg2rasters' densify."""
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total, out, k = arc[-1], [], 0
    n = max(1, int(math.ceil(total / step)))
    for m in range(n + 1):
        s = total * m / n
        while k < len(pts) - 2 and arc[k + 1] < s:
            k += 1
        seg = max(1e-9, arc[k + 1] - arc[k])
        t = min(1.0, max(0.0, (s - arc[k]) / seg))
        x = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t
        z = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t
        y = ys[k] + (ys[k + 1] - ys[k]) * t
        out.append([round(x, 1), round(z, 1), round(y, 2), 0])
    return out


def seg_dist_arr(P, X, Z):
    """distance and arc position of every (X, Z) to the polyline P [[x, z], ...] (numpy)."""
    best = np.full(X.shape, 1e9)
    arcpos = np.zeros(X.shape)
    s = 0.0
    for a, b in zip(P, P[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dz * dz
        seg = math.sqrt(ll)
        t = np.clip(((X - a[0]) * dx + (Z - a[1]) * dz) / ll, 0, 1) if ll > 0 else np.zeros(X.shape)
        d = np.hypot(X - (a[0] + t * dx), Z - (a[1] + t * dz))
        m = d < best
        best = np.where(m, d, best)
        arcpos = np.where(m, s + t * seg, arcpos)
        s += seg
    return best, arcpos


def window(P, pad):
    xs = [p[0] for p in P]
    zs = [p[1] for p in P]
    i0, j0 = px(min(xs) - pad, min(zs) - pad)
    i1, j1 = px(max(xs) + pad, max(zs) + pad)
    I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    return j0, i0, X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX


def main():
    roads_doc = json.loads((BASE / "roads.json").read_text(encoding="utf-8"))
    roads = {r["id"]: r for r in roads_doc["roads"]}
    index = json.loads((BASE / "index.json").read_text(encoding="utf-8"))
    road_im, road = load_png("road.png")
    ex_im, excl = load_png("exclude.png")
    bio_im, bio = load_png("biome.png")
    water = np.array(Image.open(BASE / "water.png"))
    road0, excl0, bio0 = road.copy(), excl.copy(), bio.copy()
    log = []

    # ---------------- 1. southern_tunnel ----------------
    r = roads["southern_royal_road"]
    ax, az = TUN_A
    arc, prev, tun_arc = 0.0, None, None
    for p in r["points"]:
        if prev is not None:
            arc += math.hypot(p[0] - prev[0], p[1] - prev[1])
        prev = p
        t, d = (-(p[0] - ax) + (p[1] - az)) / S2, ((p[0] - ax) + (p[1] - az)) / S2
        if abs(d) < 3 and -2 <= t <= 2 and tun_arc is None:
            tun_arc = arc - t
        if abs(d) < 3 and TUN_TN <= t <= TUN_TS:
            p[2] = round(72 + max(0.0, min(1.0, t / TUN_LT)) + 1, 2)   # first air on the bore floor
    a0 = int(round(tun_arc + TUN_TN))
    r["tunnels"] = [[a0, int(round(TUN_TS - TUN_TN))]]
    j0, i0, X, Z = window([[-790, 838], [-1096, 1144]], 12)
    T = (-(X - ax) + (Z - az)) / S2
    D = ((X - ax) + (Z - az)) / S2
    sub = road[j0:j0 + X.shape[0], i0:i0 + X.shape[1]]
    m = (sub == ROAD_CLASS["trail"]) & (T > TUN_OLD[0] + 2) & (T < TUN_OLD[1] - 2) & (np.abs(D) <= 7)
    sub[m] = ROAD_CLASS["corridor"]
    log.append(f"southern_tunnel: tunnels {r['tunnels']}, {int(m.sum())} trail px over the pass -> corridor")

    # ---------------- 2. tempest_roads_early ----------------
    changes = json.loads((PROG / "tempest_roads_early" / "changes.json").read_text())
    ROADB = {"minecraft:dirt_path", "minecraft:coarse_dirt", "minecraft:cobblestone", "minecraft:gravel"}
    others = {k: [p[:2] for p in v["points"]] for k, v in roads.items()}
    for rid in ("tempest_dwargon", "tempest_blumund"):
        P = others[rid]
        outer = np.array([[c[0], c[2]] for c in changes[rid] if c[3] not in ROADB], float)
        j0, i0, X, Z = window(P, 8)
        d, apos = seg_dist_arr(P, X, Z)
        dother = np.full(X.shape, 1e9)
        for k, Q in others.items():
            if k != rid:
                dq, _ = seg_dist_arr(Q, X, Z)
                dother = np.minimum(dother, dq)
        # a pixel is narrowed where the live job turned outer-edge cells back to ground within 4.5 blocks of its centre
        narrowed = np.zeros(X.shape, bool)
        for ox_, oz_ in outer:
            jj, ii = int((oz_ - Z0) // PX) - j0, int((ox_ - X0) // PX) - i0
            narrowed[max(0, jj - 2):jj + 3, max(0, ii - 2):ii + 3] |= (
                np.hypot(X[max(0, jj - 2):jj + 3, max(0, ii - 2):ii + 3] - ox_ - 0.5,
                         Z[max(0, jj - 2):jj + 3, max(0, ii - 2):ii + 3] - oz_ - 0.5) <= 4.5)
        sub = road[j0:j0 + X.shape[0], i0:i0 + X.shape[1]]
        mine = (sub == ROAD_CLASS["main"]) & (d <= 4.5) & (d < dother) & narrowed
        to_trail = mine & (d <= SURF)
        to_corr = mine & (d > SURF)
        sub[to_trail] = ROAD_CLASS["trail"]
        sub[to_corr] = ROAD_CLASS["corridor"]
        rr = roads[rid]
        rr["surface_kind"] = "trail"
        rr["surface_half"] = 1
        rr["surface_note"] = ("tempest_roads_early (24/11/2026): surface narrowed to 3 wide (road.png trail class); kind/half "
                              "stay main/2 so the lantern posts keep their places; still 5 wide at junctions, bridges, "
                              "the Tempest box and the last ~60 blocks at Dwargon (z <= -1276)")
        log.append(f"{rid}: {int(to_trail.sum())} main px -> trail, {int(to_corr.sum())} -> corridor, "
                   f"kept main {int(((sub == 3) & (d <= 4.5) & (d < dother)).sum())}")

    # ---------------- 3./4. new trails ----------------
    def trail(rid, pts, ys, bridge_cells, receipt):
        P = resample(pts, ys)
        if bridge_cells:
            bc = np.array(bridge_cells, float)
            for p in P:
                if np.hypot(bc[:, 0] - p[0], bc[:, 1] - p[1]).min() <= 2.5:
                    p[3] = 1
        j0, i0, X, Z = window([q[:2] for q in P], 10)
        d, _ = seg_dist_arr([q[:2] for q in P], X, Z)
        sub = road[j0:j0 + X.shape[0], i0:i0 + X.shape[1]]
        es = excl[j0:j0 + X.shape[0], i0:i0 + X.shape[1]]
        wet = water[j0:j0 + X.shape[0], i0:i0 + X.shape[1]] > 0
        near_bridge = np.zeros(X.shape, bool)
        if bridge_cells:
            for bx, bz in bridge_cells:
                near_bridge |= np.hypot(X - bx, Z - bz) <= 4.0
        c = np.zeros(X.shape, np.uint8)
        c[d <= 6.0] = ROAD_CLASS["corridor"]
        c[d <= SURF] = ROAD_CLASS["trail"]
        c[(d <= 4.0) & wet & near_bridge] = ROAD_CLASS["trail_bridge"]
        skipped = (d <= SURF) & wet & ~near_bridge
        c[wet & ~near_bridge] = 0          # no surface on water away from the real crossing
        upd = c > sub
        sub[upd] = c[upd]
        es[d <= 6.0] |= EXCL_ROAD
        brs, run = [], None
        for k, p in enumerate(P):
            if p[3] and run is None:
                run = k
            if (not p[3] or k == len(P) - 1) and run is not None:
                end = k if p[3] else k - 1
                brs.append([run * PX, (end - run + 1) * PX])
                run = None
        entry = {"id": rid, "kind": "trail", "half": 1, "corridor": 4, "margin": 2.0, "points": P, "bridges": brs,
                 "receipt": receipt}
        log.append(f"{rid}: {len(P)} points, {int((c == 2).sum())} trail px, {int((c == 4).sum())} bridge px, "
                   f"{int(skipped.sum())} wet px left without surface, bridges {brs}")
        return entry

    conn = json.loads((PROG / "sainte_harbour" / "conn_centre.json").read_text())
    tr = json.loads((PROG / "sainte_harbour" / "trail_centre.json").read_text())
    # the connector from the road end (-1440,1486) runs beside the trail's first stretch: join where they meet
    tp = np.array(tr["S"])
    k_join = 0
    for k, p in enumerate(conn["S"]):
        if np.hypot(tp[:, 0] - p[0], tp[:, 1] - p[1]).min() <= 2.5:
            k_join = k
            break
    jt = int(np.argmin(np.hypot(tp[:, 0] - conn["S"][k_join][0], tp[:, 1] - conn["S"][k_join][1])))
    pts = [list(p) for p in conn["S"][:k_join + 1]] + [list(p) for p in tr["S"][jt + 1:]]
    ys = [e / 2 for e in conn["e"][:k_join + 1]] + [e / 2 for e in tr["e"][jt + 1:]]
    new_roads = [trail("sainte_malukshure_trail", pts, ys, [], "sainte_malukshure_harbour")]
    for rid, f in (("siss_landing_trail", "siss_cells.json"), ("ameld_mouth_trail", "ameld_cells.json")):
        cd = json.loads((PROG / "trails_siss_ameld" / f).read_text())
        bcs = [(c["x"], c["z"]) for c in cd["cells"] if c.get("bridge")]
        new_roads.append(trail(rid, cd["S"], [e / 2 for e in cd["e"]], bcs, "trails_siss_ameld"))
    ids = {r["id"] for r in new_roads}
    roads_doc["roads"] = [r for r in roads_doc["roads"] if r["id"] not in ids] + new_roads

    # ---------------- 5. lake_siss_cleanup ----------------
    x1, z1, x2, z2 = SISS_HOUSE
    (a, b), (c_, d_) = px(x1, z1), px(x2, z2)
    excl[b:d_ + 1, a:c_ + 1] |= EXCL_ROAD
    log.append(f"lake_siss_cleanup: structure exclusion over x {x1}..{x2} z {z1}..{z2} ({(c_ - a + 1) * (d_ - b + 1)} px)")

    # ---------------- 6. lore_west biomes ----------------
    pal = index["files"]["biome"]["biomes"]
    colours = bio_im.getpalette()[:3 * len(pal)]
    for n, col in zip(NEW_BIOMES, NEW_COLOURS):
        if n not in pal:
            pal.append(n)
            colours += list(col)
    P_ = {n: k for k, n in enumerate(pal)}
    painted = np.zeros(bio.shape, bool)
    for f in ("biomes_place", "biomes2_place", "biomes3_place", "biomes3_place_3b"):
        for call in json.loads((PROG / "lore_west" / f"{f}.json").read_text())["calls"]:
            ar = call["args"]
            (bx1, _, bz1), (bx2, _, bz2) = ar["from"], ar["to"]
            (ia, ja), (ib, jb) = px(bx1, bz1), px(bx2, bz2)
            bio[ja:jb + 1, ia:ib + 1] = P_[ar["biome"]]
            painted[ja:jb + 1, ia:ib + 1] = True
    L = np.load(PROG / "source_sync" / "live_west.npz")
    maj, counts, names, pi0, pj0 = L["maj"], L["counts"], [str(s) for s in L["names"]], int(L["pi0"]), int(L["pj0"])
    h, w = maj.shape
    sub = bio[pj0:pj0 + h, pi0:pi0 + w]
    near = painted[pj0:pj0 + h, pi0:pi0 + w].copy()
    for _ in range(2):   # within 2 px of a set_biome rectangle
        n2 = near.copy()
        n2[1:] |= near[:-1]; n2[:-1] |= near[1:]; n2[:, 1:] |= near[:, :-1]; n2[:, :-1] |= near[:, 1:]
        near = n2
    live_idx = np.array([P_.get(n, -1) for n in names])[maj]
    fix = near & (live_idx >= 0) & (sub != live_idx) & (sub != 0)
    sub[fix] = live_idx[fix]
    # sand squares: pixels the generator would still make sand (desert biomes) where the live surface is green/barren
    sandy = np.isin(sub, [P_["tensura:desert_of_death"], P_["minecraft:desert"]])
    sq = sandy & (counts[..., 1] <= 2) & ((counts[..., 2] + counts[..., 3]) >= 10)
    nsq = 0
    for j, i in zip(*np.nonzero(sq)):
        if counts[j, i, 3] > counts[j, i, 2]:
            sub[j, i] = P_["tensura:barren_land"]
        else:
            win = sub[max(0, j - 4):j + 5, max(0, i - 4):i + 5].ravel()
            ok = [v for v in win if pal[v] in ("minecraft:plains", "minecraft:forest", "minecraft:taiga", "minecraft:meadow")]
            sub[j, i] = max(set(ok), key=ok.count) if ok else P_["minecraft:plains"]
        nsq += 1
    log.append(f"lore_west: {int((bio != bio0).sum())} biome px changed ({int(painted.sum())} by the set_biome rectangles, "
               f"{int(fix.sum())} matched to the live majority beside them, {nsq} sand squares)")

    # ---------------- 7. F1: planned fixes (f1.py) ----------------
    hw, hh_, hdata, _ = pngcodec.read_png(W / "height.png")
    f1_info = f1.rasters({"road": road, "excl": excl, "bio": bio, "water": water, "pal": pal, "colours": colours,
                          "roads_doc": roads_doc, "roads": roads,
                          "H": np.array(hdata, dtype=np.float64).reshape(hh_, hw) / 16 - 64,
                          "grid_text": (BASE / "canon_map.txt").read_text(encoding="utf-8"), "trail": trail, "log": log})
    # ---------------- 8. F4: the six anchor builds (f4.py) ----------------
    f4.rasters({"road": road, "excl": excl, "roads_doc": roads_doc, "trail": trail, "log": log})
    # ---------------- 9. damargania_east + lubelius_v2 (25/11/2026; damargania_east.py, lubelius_v2.py) ----------------
    damargania_east.rasters({"bio": bio, "pal": pal, "colours": colours, "water": water, "log": log})
    lubelius_v2.rasters({"road": road, "excl": excl, "roads_doc": roads_doc, "trail": trail, "log": log})
    # ---------------- 10. laura_v3 (25/11/2026; laura_v3.py) ----------------
    laura_v3.rasters({"road": road, "excl": excl, "roads_doc": roads_doc, "trail": trail, "log": log})
    # ---------------- 11. elmine_tree (25/11/2026; elmine_tree.py) ----------------
    elmine_tree.rasters({"road": road, "excl": excl, "roads_doc": roads_doc, "trail": trail, "log": log})
    # ---------------- 12. sacred_mountain_v2 (25/11/2026; sacred_mountain_v2.py) ----------------
    sacred_mountain_v2.rasters({"road": road, "excl": excl, "roads_doc": roads_doc, "log": log})
    # ---------------- 13. laura_quarter (26/11/2026; laura_quarter.py) ----------------
    laura_quarter.rasters({"excl": excl, "log": log})

    # ---------------- write rasters ----------------
    hh, ww = road.shape
    pngcodec.write_png(W / "road.png", ww, hh, road.astype(np.uint8).ravel().tolist())
    pngcodec.write_png(W / "exclude.png", ww, hh, excl.astype(np.uint8).ravel().tolist())
    pngcodec.write_png(W / "biome.png", ww, hh, bio.astype(np.uint8).ravel().tolist(),
                       palette=[tuple(colours[k:k + 3]) for k in range(0, len(colours), 3)])
    log.append(f"road.png px changed {int((road != road0).sum())}, exclude.png px changed {int((excl != excl0).sum())}")

    (W / "roads.json").write_text(json.dumps(roads_doc, indent=1) + "\n", encoding="utf-8")
    sacred_mountain_v2.terrain(W, pngcodec, log)

    # ---------------- index.json ----------------
    meta = []
    for rr in roads_doc["roads"]:
        meta.append({k: v for k, v in rr.items() if k != "points"})
    index["roads"] = meta
    for s in index["sites"]:
        if s["id"] == "sainte_malukshure":     # the canon pin moves to the harbour; (112,1980) is an unnamed waystation now
            s["x"], s["z"], s["y"] = -2427, 1651, 64
    f1.sites(BASE, W, index, pngcodec, log)
    lubelius_v2.sites(W, index, pngcodec, log)
    laura_v3.sites(W, index, pngcodec, log)
    sacred_mountain_v2.sites(W, index, pngcodec, log)
    laura_quarter.terrain(W, pngcodec, log)
    index["source_sync"] = {
        "date": "24/11/2026",
        "what": "hand edits on top of the svg2rasters output, to match the live world (world/build/programs/source_sync/apply.py)",
        "receipts": ["southern_tunnel", "tempest_roads_early", "sainte_malukshure_harbour", "trails_siss_ameld",
                     "lake_siss_cleanup", "lore_west"],
        "f1": "PLANNED fixes of world/build/BUILD_AUDIT.md, not yet live (Eurazania rebiome, treyni_eurazania_link, "
              "Lubelius forest, Laura v2 site + laura_farm_village, canon_regions E13; Heaven Tower stays): source_sync/f1.py; "
              "live plans programs/fix_eurazania/PLAN.md and programs/laura_v2/PLAN.md",
        "f4": "the six map anchors that had no build (BUILD_AUDIT section 3), built live 25/11/2026: trails "
              "tempest_south_footpath + spirit_gate_spur, exclude site bit over the build boxes, Laura landmark (1335,1115): "
              "source_sync/f4.py; receipts world/build/receipts/f4_*.json",
        "damargania_east": "Dagruel's wasteland moved ~250-350 blocks east (live 25/11/2026): biome.png from its set_biome "
                           "rectangles + live_damargania.npz, canon_map V/L: source_sync/damargania_east.py; receipt "
                           "world/build/receipts/damargania_east.json",
        "lubelius_v2": "the walled Holy Capital of Lubelius (live 25/11/2026): gate roads, exclude site bit over the city and "
                       "fields, site lubelius r 160: source_sync/lubelius_v2.py; receipt world/build/receipts/lubelius_capital_v2.json",
        "laura_v3": "Laura as the anime shows it (live 25/11/2026): straight laura_gate_road to the palace stair, site laura "
                    "(1340,1180) r 60 y 68, exclude site bit over the basin and the needle face, landmark (1340,1180): "
                    "source_sync/laura_v3.py; receipt world/build/receipts/laura_v3.json",
        "elmine_tree": "Elmine's Divine Tree (live 25/11/2026): elmine_tree_path (hub -> lake bridge -> north stair), "
                       "elmine_east_path, elmine_west_path, exclude site bit over the build boxes; site plate and landmark "
                       "unchanged: source_sync/elmine_tree.py; receipt world/build/receipts/elmine_world_tree.json",
        "sacred_mountain_v2": "the Sacred Mountain as the anime's jagged rock peak with the white summit temple (live "
                              "25/11/2026): height.png + rugged.png over the mountain box from the live terrain, site "
                              "sacred_mountain on the summit plateau (-4374,-882) r 20 y 264, sacred_mountain_trail ends at "
                              "the stair foot, exclude site bit over temple / stair / lodge: source_sync/sacred_mountain_v2.py; "
                              "receipt world/build/receipts/sacred_mountain_v2.json",
        "laura_quarter": "Laura's city quarter on the gate road below the palace (live 26/11/2026): market plaza, warriors' "
                         "hall, training arena, 11 houses; exclude site bit over the build boxes, height.png + rugged.png over "
                         "its terraces (x 1302..1341, z 1299..1466); sites and roads unchanged: source_sync/laura_quarter.py; "
                         "receipt world/build/receipts/laura_quarter.json",
        "note": "world/map.svg does not have these yet: a svg2rasters/build.py --apply run would undo them"}
    region_borders.index_note(index)
    (W / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")

    # ---------------- canon_map.txt: Heaven Tower and the temperate Lubelius area are Lubelius ----------------
    lines = (BASE / "canon_map.txt").read_text(encoding="utf-8").split("\n")
    oc = orow = None
    first = None
    for k, line in enumerate(lines):
        mm = re.match(r"# origin (\d+) (\d+)", line)
        if mm:
            oc, orow = int(mm[1]), int(mm[2])
        elif line and not line.startswith("#") and first is None:
            first = k
    nre = 0
    for k in range(first, len(lines)):
        row = lines[k]
        if not row or row.startswith("#"):
            continue
        rz = (k - first - orow) * 16 + 8
        chars = list(row)
        for c, ch in enumerate(chars):
            if ch != "V":
                continue
            cx = (c - oc) * 16 + 8
            inside = any(a <= cx <= b_ and z1_ <= rz <= z2_ for a, z1_, b_, z2_ in LUB_RECTS) or \
                math.hypot(cx - HEAVEN[0], rz - HEAVEN[1]) <= HEAVEN[2]
            if inside:
                chars[c] = "L"
                nre += 1
        lines[k] = "".join(chars)
    f1.canon_map(lines, first, oc, orow, f1_info["lub_forest"], log)
    damargania_east.canon_map(lines, first, oc, orow, log)
    region_borders.canon_map(lines, first, oc, orow, log, region_borders.desert_major(np.asarray(bio, dtype=np.int32), pal))
    (W / "canon_map.txt").write_text("\n".join(lines), encoding="utf-8")
    log.append(f"canon_map.txt: {nre} chunks V -> L (temperate Lubelius + Heaven Tower circle)")

    # ---------------- canon_regions.json ----------------
    reg = json.loads(BASE_REGIONS.read_text(encoding="utf-8"))
    for lm in reg["landmarks"]:
        if lm["name"] == "Sainte Malukshure":
            lm["at"] = [-2427, 1651]
            lm["kind"] = "harbour town"
    conf = BASE_CONF.read_text(encoding="utf-8")
    order = []
    pat = r'      region-([a-z]): \{\n        type: "html"\n        position: \{ x: (-?\d+), y: \d+, z: (-?\d+) \}'
    for mm in re.finditer(pat, conf):
        key = mm[1].upper()
        reg["regions"][key]["label_at"] = [int(mm[2]), int(mm[3])]
        order.append(key)
    reg["regions"]["V"]["label_at"] = VOID_LABEL
    reg["map_label_order"] = "".join(order)
    v = reg["regions"]["V"]
    v["biomes"] = [["tensura:barren_land", 6], ["minecraft:badlands", 1]]
    f1.regions(reg, log)
    f4.regions(reg, log)
    damargania_east.regions(reg, log)
    lubelius_v2.regions(reg, log)
    laura_v3.regions(reg, log)
    elmine_tree.regions(reg, log)
    sacred_mountain_v2.regions(reg, log)
    laura_quarter.regions(reg, log)
    region_borders.regions(reg, log)
    REGIONS.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    log.append("canon_regions.json: Sainte Malukshure landmark -> harbour, V palette -> barren_land/badlands")

    print("\n".join(log))


if __name__ == "__main__":
    main()
