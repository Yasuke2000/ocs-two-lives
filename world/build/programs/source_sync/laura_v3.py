"""Source sync, package laura_v3 (25/11/2026): Laura as the anime shows it (world/build/receipts/laura_v3.json,
programs/laura_v3). Called by apply.py after lubelius_v2; deterministic. Input: programs/laura_v3/sources.json (exported
from gen3.py's plan, copied into SRC below because programs/**/*.json is local-only: the gate road centre line with its
live surface y, the palace centre, the massif face box).

  roads.json / road.png   laura_gate_road   replaces the laura_v2 trail (eurazania_road -> the v2 market plaza): the
                          straight 9-wide sandy road (1340,1336) -> eurazania_road junction (1340,1268) -> the palace stair
                          foot (1340,1223); road.png keeps the 3-wide trail class (no worldgen lantern posts); the v2
                          curve's surface pixels that no other road uses are cleared
  exclude.png             site bit (1) over the palace basin and the needle face of the massif (no worldgen structure)
  sites.json / sites.png  site `laura` moves from the v2 flank plate (1335,1115) r 85 y 140 to the cliff foot:
  index.json              (1340,1180) r 60, ground 68 (the palace foot), fade 32; same site index
  canon_regions.json      Laura landmark at the v3 palace (1340,1180)
height.png is not touched: the needle spires are a live build (a regeneration would not recreate them; the receipt says so).
"""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = {"gate_road": [[1340, 1336, 74],
       [1340, 1330, 72],
       [1340, 1324, 70],
       [1340, 1318, 69],
       [1340, 1312, 69],
       [1340, 1306, 70],
       [1340, 1300, 70],
       [1340, 1294, 71],
       [1340, 1288, 71],
       [1340, 1282, 71],
       [1340, 1276, 70],
       [1340, 1270, 68],
       [1340, 1268, 68],
       [1340, 1246, 68],
       [1340, 1223, 68]], "palace_centre": [1340, 1180], "site_r": 60, "site_ground": 68, "site_fade": 32, "landmark": [1340, 1180], "anchor": [1340, 108, 1180], "massif_box": [1206, 932, 1478, 1130], "basin_box": [1284, 1127, 1394, 1222]}
X0, Z0, PX = -7680, -6144, 4
EXCL_SITE, EXCL_ROAD = 1, 2
GATE_ID = "laura_gate_road"
# the laura_v2 gate road (f1.GATE_CTRL) whose surface pixels go
V2_GATE = [(1341.0, 1276.0), (1347.0, 1274.0), (1360.0, 1264.0), (1371.0, 1253.0), (1378.0, 1240.0), (1380.0, 1228.0)]


def _src():
    return SRC


def _seg_dist(P, X, Z):
    best = np.full(X.shape, 1e9)
    for a, b in zip(P, P[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dz * dz
        t = np.clip(((X - a[0]) * dx + (Z - a[1]) * dz) / ll, 0, 1) if ll > 0 else np.zeros(X.shape)
        best = np.minimum(best, np.hypot(X - (a[0] + t * dx), Z - (a[1] + t * dz)))
    return best


def _win(x1, z1, x2, z2):
    i0, j0 = int((x1 - X0) // PX), int((z1 - Z0) // PX)
    i1, j1 = int((x2 - X0) // PX), int((z2 - Z0) // PX)
    I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
    return (slice(j0, j1 + 1), slice(i0, i1 + 1)), X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX


def rasters(ctx):
    """ctx: road, excl, roads_doc, trail, log (as f4.rasters)."""
    road, excl, log, docs = ctx["road"], ctx["excl"], ctx["log"], ctx["roads_doc"]
    src = _src()
    # 1. clear the v2 curve where no other road runs
    sl, X, Z = _win(1320, 1210, 1400, 1295)
    d_old = _seg_dist(V2_GATE, X, Z)
    d_other = np.full(X.shape, 1e9)
    for r in docs["roads"]:
        if r["id"] == GATE_ID:
            continue
        P = [p[:2] for p in r["points"]]
        xs = [p[0] for p in P]; zs = [p[1] for p in P]
        if max(xs) < 1300 or min(xs) > 1420 or max(zs) < 1190 or min(zs) > 1315:
            continue
        d_other = np.minimum(d_other, _seg_dist(P, X, Z))
    gone = (d_old <= 6.5) & (d_other > 6.5)
    sub = road[sl]
    n_clear = int((gone & (sub > 0)).sum())
    sub[gone] = 0
    excl[sl][gone] &= ~EXCL_ROAD & 0xFF
    # 2. the straight road
    line = src["gate_road"]
    pts = [[float(p[0]), float(p[1])] for p in line]
    ys = [float(p[2]) for p in line]
    entry = ctx["trail"](GATE_ID, pts, ys, [], "laura_v3")
    entry["surface_note"] = ("laura_v3 (25/11/2026): Laura's straight sandy approach, 9 wide live (sand / dirt path / gravel / "
                             "coarse dirt), (1340,1336) -> eurazania_road junction (1340,1268) -> the palace stair foot "
                             "(1340,1223); road.png keeps the trail class (world/build/receipts/laura_v3.json)")
    docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != GATE_ID] + [entry]
    # 3. structure exclusion over the basin and the needle face
    n_ex = 0
    for box in (src["basin_box"], src["massif_box"]):
        x1, z1, x2, z2 = box
        s2, _, _ = _win(x1 - 8, z1 - 8, x2 + 8, z2 + 8)
        n_ex += int(((excl[s2] & EXCL_SITE) == 0).sum())
        excl[s2] |= EXCL_SITE
    log.append(f"laura_v3: {GATE_ID} straight (1340,1336) -> (1340,1223), {n_clear} v2 curve px cleared; exclude site bit "
               f"over the basin + massif face ({n_ex} px newly set)")


def sites(W, index, pngcodec, log):
    """runs after f1.sites / lubelius_v2.sites: edits W/sites.json + W/sites.png in place."""
    src = _src()
    doc = json.loads((W / "sites.json").read_text(encoding="utf-8"))
    w, h, data, _ = pngcodec.read_png(W / "sites.png")
    sp = np.array(data, dtype=np.int32).reshape(h, w)
    S = {s["id"]: s for s in index["sites"]}
    idx = S["laura"]["index"]
    cx, cz = src["palace_centre"]
    r, ground, fade = src["site_r"], src["site_ground"], src["site_fade"]
    I, J = np.meshgrid(np.arange(w), np.arange(h))
    X, Z = X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX
    disk = np.hypot(X - cx, Z - cz) <= r
    clash = sorted(set(sp[disk & (sp != 0) & (sp != idx)].tolist()))
    if clash:
        raise SystemExit(f"laura_v3: the palace site overlaps site index {clash}")
    sp[sp == idx] = 0
    sp[disk] = idx
    for s in doc["sites"]:
        if s["name"] == "laura":
            s.update(centre=[cx, cz], radius=r, fade=fade, terrain="flat", ground=ground)
    S["laura"].update(x=cx, z=cz, r=r, y=ground, fade=fade)
    (W / "sites.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    pngcodec.write_png(W / "sites.png", w, h, sp.astype(np.uint8).ravel().tolist())
    log.append(f"laura_v3 sites: laura -> ({cx},{cz}) r {r} ground {ground} fade {fade} (index {idx}; was (1335,1115) r 85 y 140)")


def regions(reg, log):
    src = _src()
    for lm in reg["landmarks"]:
        if lm["name"] == "Laura (Eurazania capital)":
            lm["at"] = list(src["landmark"])
    note = ("laura_v3 25/11/2026 (world/build/programs/source_sync/laura_v3.py): Laura as the anime shows it: the palace "
            "at the foot of the needle cliffs (1340,1180), the waterfall cleft behind it; landmark moved there.")
    if note not in reg["_doc"]:
        reg["_doc"].append(note)
    log.append(f"laura_v3 canon_regions: Laura landmark {src['landmark']}")
