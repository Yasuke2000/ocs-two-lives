"""Source sync, package laura_quarter (26/11/2026): Laura's city quarter on the gate road below the palace (market plaza
with fountain and stalls, warriors' hall, training arena, 11 houses, West Lane / East Street / Arena Street / Middle Walk),
built live by world/build/programs/laura_quarter (receipt world/build/receipts/laura_quarter.json). Called by apply.py
after sacred_mountain_v2; deterministic. Input: programs/laura_quarter/sources.json (make_sources.py), copied into SRC
below because programs/**/*.json is local-only.

  exclude.png             site bit (1) over the build boxes + 8 (no worldgen structure start in the quarter)
  height.png / rugged.png the quarter's pixels (x 1302..1341, z 1299..1466): 4 x 4 mean of the graded surface's first air
                          (top block + 1; plaza 71, hall plinth 72, arena floor 71, Row A 65..67, Middle Walk / Row B 76);
                          rugged 0.1 (flat class) on every patched pixel; water pixels never patched
  canon_regions.json      a _doc note; the Laura landmark stays at the palace (1340,1180)
Not touched: sites.json / sites.png / index.json sites (the quarter lies outside every plate: the laura plate is
(1340,1180) r 60, laura_farm_village (1500,1600) r 100; apply refuses if a plate reaches a build box), roads.json /
road.png (the quarter's streets are builds; laura_gate_road still ends at (1340,1336), where East Street starts),
biome.png (plains, as the F1 rows want), water.png, canon_map.txt, world/map.svg.
"""
import json

import numpy as np

X0, Z0, PX = -7680, -6144, 4
EXCL_SITE = 1
MARGIN = 8
NOTE = ("laura_quarter 26/11/2026 (world/build/programs/source_sync/laura_quarter.py): Laura's city quarter on the gate road "
        "below the palace, x 1302..1341, z 1299..1466: market plaza with fountain (1321,1309), warriors' hall, training arena, "
        "11 houses; height.png / rugged.png carry its terraces, exclude.png its build boxes; the landmark stays at the palace.")
SRC = json.loads(r'''{"window":{"i0":2245,"j0":1860,"w":11,"h":43},"H":[[null,null,70.31,70.81,71.0,71.56,71.75,71.75,71.5,null,null],[null,null,70.5,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,70.0,70.75,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,71.0,null,null],[null,71.0,72.0,72.0,72.0,72.0,72.0,72.0,71.81,null,null],[null,71.0,72.0,72.0,72.0,72.0,72.0,72.0,72.19,null,null],[null,71.0,72.0,72.0,72.0,72.0,72.0,72.0,72.5,null,null],[null,71.0,72.0,72.0,72.0,72.0,72.0,72.0,72.75,75.0,76.12],[null,71.0,71.75,71.75,71.75,71.75,71.75,71.75,72.56,75.0,79.44],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,72.12,75.5,81.62],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,72.25,76.0,83.31],[null,71.0,71.0,71.0,71.0,71.0,71.0,71.0,72.25,76.0,84.38],[69.25,71.0,71.0,71.0,71.0,71.0,71.0,71.0,72.25,76.0,85.69],[69.25,71.0,71.0,71.0,71.0,71.0,71.0,71.0,72.25,76.0,86.5],[69.12,70.75,71.0,71.0,71.0,71.0,71.0,71.0,72.25,76.0,86.69],[68.19,69.56,71.12,73.56,74.31,76.0,76.0,76.0,76.56,79.12,87.69],[null,68.25,67.0,67.0,69.25,76.0,76.0,76.0,78.25,null,null],[null,67.25,67.0,67.0,69.25,76.0,76.0,76.0,77.81,null,null],[null,67.0,67.0,67.0,69.25,76.0,76.0,76.0,76.69,null,null],[null,67.0,67.0,67.0,69.25,76.0,76.0,76.0,76.31,null,null],[null,67.0,67.0,67.0,69.25,76.0,76.0,76.0,78.31,null,null],[null,66.25,67.0,67.0,69.25,76.0,76.0,76.0,79.38,null,null],[null,66.0,67.0,67.0,69.25,76.0,76.0,76.0,79.5,null,null],[null,65.75,66.0,66.12,68.88,76.0,76.0,76.0,79.5,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,79.38,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.88,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.75,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.75,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.88,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,79.0,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,79.0,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,79.0,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.88,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.75,null,null],[null,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.75,null,null],[66.31,65.0,65.0,65.0,67.75,76.0,76.0,76.0,78.75,null,null],[66.75,65.0,66.88,69.88,73.38,76.12,77.5,79.62,83.0,null,null],[66.88,66.25,67.62,71.5,74.56,75.69,78.19,80.19,84.62,null,null],[null,null,67.62,70.62,72.25,73.5,77.06,null,null,null,null],[null,null,67.06,68.56,69.94,null,null,null,null,null,null]],"R":[[null,null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,null,null],[null,null,0.1,0.1,0.1,0.1,0.1,null,null,null,null],[null,null,0.1,0.1,0.1,null,null,null,null,null,null]],"boxes":{"plaza":[1305,1299,1335,1323],"hall":[1307,1320,1335,1343],"arena":[1308,1346,1334,1367],"east_street":[1335,1337,1341,1371],"residential":[1304,1368,1335,1456],"west_lane":[1304,1306,1307,1456]},"marker":[1321,71,1309],"changed_box":[1302,1299,1341,1466]}''')


def _box_px(a):
    x1, z1, x2, z2 = a
    return ((z1 - MARGIN - Z0) // PX, (z2 + MARGIN - Z0) // PX + 1, (x1 - MARGIN - X0) // PX, (x2 + MARGIN - X0) // PX + 1)


def rasters(ctx):
    """ctx: excl, log (as the other packages)."""
    excl, log = ctx["excl"], ctx["log"]
    n = 0
    for name, b in SRC["boxes"].items():
        j1, j2, i1, i2 = _box_px(b)
        sub = excl[j1:j2, i1:i2]
        n += int(((sub & EXCL_SITE) == 0).sum())
        sub |= EXCL_SITE
    log.append(f"laura_quarter: exclude.png site bit over {len(SRC['boxes'])} build boxes + {MARGIN} ({n} px newly set)")


def terrain(W, pngcodec, log):
    """height.png and rugged.png patched in place (absolute values: idempotent); refuses if a site plate reaches the quarter."""
    w0, h0, sd, _ = pngcodec.read_png(W / "sites.png")
    sp = np.array(sd, dtype=np.int32).reshape(h0, w0)
    for name, b in SRC["boxes"].items():
        x1, z1, x2, z2 = b
        sub = sp[(z1 - Z0) // PX:(z2 - Z0) // PX + 1, (x1 - X0) // PX:(x2 - X0) // PX + 1]
        if (sub != 0).any():
            raise SystemExit(f"laura_quarter: site plate index {sorted(set(sub[sub != 0].tolist()))} reaches the {name} box")
    win = SRC["window"]
    w_, h_, data, _ = pngcodec.read_png(W / "height.png")
    H = np.array(data, dtype=np.int64).reshape(h_, w_)
    wa = np.array(pngcodec.read_png(W / "water.png")[2], dtype=np.int64).reshape(h_, w_)
    n = 0
    for dj, row in enumerate(SRC["H"]):
        for di, v in enumerate(row):
            j, i = win["j0"] + dj, win["i0"] + di
            if v is None or wa[j, i] > 0:
                continue
            H[j, i] = int(round((v + 64) * 16))
            n += 1
    pngcodec.write_png(W / "height.png", w_, h_, H.ravel().tolist(), 16)
    w2, h2, d2, _ = pngcodec.read_png(W / "rugged.png")
    R = np.array(d2, dtype=np.int64).reshape(h2, w2)
    nr = 0
    for dj, row in enumerate(SRC["R"]):
        for di, v in enumerate(row):
            if v is None:
                continue
            R[win["j0"] + dj, win["i0"] + di] = int(round(v * 255))
            nr += 1
    pngcodec.write_png(W / "rugged.png", w2, h2, R.astype(np.uint8).ravel().tolist())
    log.append(f"laura_quarter terrain: height.png {n} px from the graded quarter, rugged.png {nr} px -> 0.1 "
               f"(window i {win['i0']}..{win['i0'] + win['w'] - 1}, j {win['j0']}..{win['j0'] + win['h'] - 1})")


def regions(reg, log):
    if NOTE not in reg["_doc"]:
        reg["_doc"].append(NOTE)
    log.append("laura_quarter canon_regions: _doc note (Laura landmark unchanged)")
