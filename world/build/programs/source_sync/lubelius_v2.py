"""Source sync, package lubelius_v2 (25/11/2026): the walled Holy Capital of Lubelius round the existing church precinct
(world/build/receipts/lubelius_capital_v2.json, programs/lubelius_v2). Called by apply.py after F4; deterministic. Inputs:
programs/lubelius_v2/sources.json (exported from the generator's plan: gate-road centre lines with their live surface y,
the outer wall's control points, the 27 field plots).

  roads.json / road.png   lubelius_west_gate_road   West Gate (-4027,-791) -> sacred_mountain_trail (-4080,-855), 3 wide
                          lubelius_south_gate_road  South Gate (-3851,-632) -> blumund_englassia_lubelius (-3690,-629), 3 wide
  exclude.png             site bit (1) over the walled city (the outer wall loop, closed through the precinct front) + 16,
                          and over every field plot + 4 (no worldgen structure in the city or the fields)
  sites.json / sites.png  site `lubelius` grows from r 97 round the precinct (-3736,-790) to r 160 round the city centre
  index.json              (-3857,-744), ground = the city's median live ground (67), fade 48; same site index
  canon_regions.json      a _doc note; the "Holy City Lubelius (Lune)" landmark stays on the precinct anchor (-3736,-790)
Water, rivers and the coast are not repainted; height.png is not touched (the city sits on the live terrain).
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / "world" / "build" / "programs" / "lubelius_v2" / "sources.json"
X0, Z0, PX = -7680, -6144, 4
EXCL_SITE = 1
CITY_MARGIN, FIELD_MARGIN = 16, 4
SITE_ID = "lubelius"
SITE_C, SITE_R, SITE_FADE = (-3857, -744), 160, 48
GATE_ROADS = {"lubelius_west_gate_road": "West Gate -> sacred_mountain_trail",
              "lubelius_south_gate_road": "South Gate -> blumund_englassia_lubelius"}


def _src():
    return json.loads(SRC.read_text(encoding="utf-8"))


def _loop(ctrl, step=2.0):
    P = [np.array(p, float) for p in ctrl]
    n = len(P)
    out = []
    for k in range(n):
        p0, p1, p2, p3 = P[(k - 1) % n], P[k], P[(k + 1) % n], P[(k + 2) % n]
        m = max(2, int(math.ceil(np.hypot(*(p2 - p1)) / step)))
        for j in range(m):
            t = j / m
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append(q)
    return out


def rasters(ctx):
    """ctx: road, excl, roads_doc, trail, log (as f4.rasters)."""
    excl, log, docs = ctx["excl"], ctx["log"], ctx["roads_doc"]
    src = _src()
    for rid, what in GATE_ROADS.items():
        line = src["roads"][rid]
        pts = [[float(p[0]), float(p[1])] for p in line]
        ys = [float(p[2]) for p in line]
        entry = ctx["trail"](rid, pts, ys, [], "lubelius_v2")
        entry["surface_note"] = f"lubelius_v2 (25/11/2026): {what}, 3 wide trail surface, built live (world/build/receipts/lubelius_capital_v2.json)"
        docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != rid] + [entry]
    # walled city: the wall loop polygon, dilated by CITY_MARGIN
    poly = _loop(src["outer_ctrl"])
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    i0, j0 = int((min(xs) - CITY_MARGIN - X0) // PX) - 1, int((min(zs) - CITY_MARGIN - Z0) // PX) - 1
    i1, j1 = int((max(xs) + CITY_MARGIN - X0) // PX) + 1, int((max(zs) + CITY_MARGIN - Z0) // PX) + 1
    im = Image.new("L", (i1 - i0 + 1, j1 - j0 + 1), 0)
    ImageDraw.Draw(im).polygon([((x - X0) / PX - i0, (z - Z0) / PX - j0) for x, z in poly], fill=1, outline=1)
    m = np.array(im, bool)
    r = CITY_MARGIN // PX
    for _ in range(r):
        n2 = m.copy()
        n2[1:] |= m[:-1]; n2[:-1] |= m[1:]; n2[:, 1:] |= m[:, :-1]; n2[:, :-1] |= m[:, 1:]
        m = n2
    sub = excl[j0:j1 + 1, i0:i1 + 1]
    new = int((m & ((sub & EXCL_SITE) == 0)).sum())
    sub[m] |= EXCL_SITE
    nf = 0
    for x1, z1, x2, z2 in src["fields"]:
        a, b = (x1 - FIELD_MARGIN - X0) // PX, (z1 - FIELD_MARGIN - Z0) // PX
        c, d = (x2 + FIELD_MARGIN - X0) // PX, (z2 + FIELD_MARGIN - Z0) // PX
        s2 = excl[b:d + 1, a:c + 1]
        nf += int(((s2 & EXCL_SITE) == 0).sum())
        s2 |= EXCL_SITE
    log.append(f"lubelius_v2: trails {', '.join(GATE_ROADS)}; exclude.png site bit over the walled city + {CITY_MARGIN} "
               f"({new} px newly set) and {len(src['fields'])} field plots + {FIELD_MARGIN} ({nf} px)")


def sites(W, index, pngcodec, log):
    """runs after f1.sites (which wrote W/sites.json and W/sites.png from the base): edits them in place."""
    src = _src()
    doc = json.loads((W / "sites.json").read_text(encoding="utf-8"))
    w, h, data, _ = pngcodec.read_png(W / "sites.png")
    sp = np.array(data, dtype=np.int32).reshape(h, w)
    S = {s["id"]: s for s in index["sites"]}
    idx = S[SITE_ID]["index"]
    cx, cz = SITE_C
    ground = int(src["ground_median"])
    I, J = np.meshgrid(np.arange(w), np.arange(h))
    X, Z = X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX
    disk = np.hypot(X - cx, Z - cz) <= SITE_R
    clash = sorted(set(sp[disk & (sp != 0) & (sp != idx)].tolist()))
    if clash:
        raise SystemExit(f"lubelius_v2: the city site overlaps site index {clash}")
    sp[sp == idx] = 0
    sp[disk] = idx
    for s in doc["sites"]:
        if s["name"] == SITE_ID:
            s.update(centre=[cx, cz], radius=SITE_R, fade=SITE_FADE, terrain="flat", ground=ground)
    S[SITE_ID].update(x=cx, z=cz, r=SITE_R, y=ground, fade=SITE_FADE)
    (W / "sites.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    pngcodec.write_png(W / "sites.png", w, h, sp.astype(np.uint8).ravel().tolist())
    log.append(f"lubelius_v2 sites: {SITE_ID} -> ({cx},{cz}) r {SITE_R} ground {ground} fade {SITE_FADE} (index {idx}; was r 97 "
               f"round the precinct (-3736,-790))")


def regions(reg, log):
    note = ("lubelius_v2 25/11/2026 (world/build/programs/source_sync/lubelius_v2.py): the Holy Capital of Lubelius is a "
            "walled city round the church precinct (outer ring x -4026..-3688, z -848..-639, inner ring round the central "
            "plaza, West Gate toward the Sacred Mountain, South Gate, north postern); site lubelius r 160 at (-3857,-744); "
            "the landmark stays on the precinct anchor (-3736,-790).")
    if note not in reg["_doc"]:
        reg["_doc"].append(note)
    log.append("lubelius_v2 canon_regions: _doc note (landmark unchanged)")
