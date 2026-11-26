"""Source sync, package sacred_mountain_v2 (25/11/2026): the Sacred Mountain of Lubelius reshaped into the anime look (a
solitary jagged rock peak with the white temple complex on its summit plateau, first air y 264), built live by
world/build/programs/sacred_mountain_v2 (receipt world/build/receipts/sacred_mountain_v2.json). Called by apply.py after
elmine_tree; deterministic. Input: programs/sacred_mountain_v2/sources.json (make_sources.py: the live terrain after the
build, the stair centre line, the build boxes; local like lubelius_v2/sources.json).

  height.png / rugged.png the mountain box x -4574..-4216, z -1084..-688 (4 x 4 mean of the live first-air height per
                          pixel; water pixels and everything east of the stair foot x -4213 untouched); rugged 0.1
                          (flat class: the generator hugs the designed surface) on every pixel the build changed
  sites.json / sites.png  site sacred_mountain moves from the y 175 mesa plate (-4370,-902) r 95 to the summit plateau
  index.json              (-4374,-882) r 20, ground 264, fade 8 (same site index)
  roads.json / road.png   sacred_mountain_trail ends at the stair foot (-4213,-857): its raster tail over the old mesa
                          (x -4318..-4214) is dropped, road.png trail / corridor px west of x -4214 in the box -> none
                          (the pilgrims' stair is a build, not a generator road)
  exclude.png             site bit (1) over the temple, the stair corridor and the lodge terrace + 8
  canon_regions.json      a _doc note; the landmark "Sacred Mountain (Inner Sanctum, Luminous)" stays on the anchor
                          (-4370,-902), which lies on the summit plateau's north rim
Not touched: biome.png (the peak keeps the live plains / forest / taiga biomes: the rock is placed blocks; the lore_west
biome checks stay valid), water.png, canon_map.txt, world/map.svg (out of sync with the live world here anyway).
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "world" / "build" / "programs" / "sacred_mountain_v2" / "sources.json"
X0, Z0, PX = -7680, -6144, 4
EXCL_SITE = 1
ROAD_NONE = 0
MARGIN = 8
SITE_ID = "sacred_mountain"
RECEIPT = "sacred_mountain_v2"
TRAIL = "sacred_mountain_trail"
NOTE = ("sacred_mountain_v2 25/11/2026 (world/build/programs/source_sync/sacred_mountain_v2.py): the Sacred Mountain is a "
        "solitary jagged rock peak (anime look) instead of the y 174 mesa: summit plateau first air y 264 at (-4374,-882) "
        "with the white temple complex and the Inner Sanctum, the pilgrims' stair from the trail end (-4213,-857), "
        "site sacred_mountain r 20 on the plateau; the landmark stays on the anchor (-4370,-902) on the plateau rim.")


def _src():
    return json.loads(SRC.read_text(encoding="utf-8"))


def rasters(ctx):
    """ctx: road, excl, roads_doc, log (as f4.rasters)."""
    road, excl, docs, log = ctx["road"], ctx["excl"], ctx["roads_doc"], ctx["log"]
    src = _src()
    lim = src["east_limit"]
    # the trail ends at the stair foot
    end = src["trail_end"]
    for rr in docs["roads"]:
        if rr["id"] == TRAIL:
            pts = [p for p in rr["points"] if p[0] >= end[0]]
            if not pts or pts[-1][0] != end[0] or pts[-1][1] != end[1]:
                pts.append([float(end[0]), float(end[1]), float(end[2]), 0])
            n_cut = len(rr["points"]) - len(pts) + 1
            rr["points"] = pts
            rr["surface_note"] = ("sacred_mountain_v2 (25/11/2026): ends at the pilgrims' stair foot (-4213,-857); the stair "
                                  "to the summit temple is a build (world/build/receipts/sacred_mountain_v2.json)")
    hw = src["height_window"]
    i0, j0, w, h = hw["i0"], hw["j0"], hw["w"], hw["h"]
    sub = road[j0:j0 + h, i0:i0 + w]
    I = np.arange(i0, i0 + w)[None, :]
    xs = X0 + I * PX
    m = (sub > 0) & (xs + PX - 1 < lim - 1)
    n_road = int(m.sum())
    sub[m] = ROAD_NONE
    # structure exclusion over the build boxes
    n = 0
    for name, (a, b) in src["boxes"].items():
        i1, j1 = (a[0] - MARGIN - X0) // PX, (a[2] - MARGIN - Z0) // PX
        i2, j2 = (b[0] + MARGIN - X0) // PX, (b[2] + MARGIN - Z0) // PX
        s2 = excl[j1:j2 + 1, i1:i2 + 1]
        n += int(((s2 & EXCL_SITE) == 0).sum())
        s2 |= EXCL_SITE
    log.append(f"sacred_mountain_v2: {TRAIL} ends at the stair foot ({end[0]},{end[1]}) ({n_cut} tail points dropped), "
               f"{n_road} road px west of x {lim - 1} -> none; exclude.png site bit over {len(src['boxes'])} build boxes + "
               f"{MARGIN} ({n} px newly set)")


def terrain(W, pngcodec, log):
    """height.png and rugged.png patched in place (absolute values: idempotent)."""
    src = _src()
    hw, rw = src["height_window"], src["rugged_window"]
    w_, h_, data, _ = pngcodec.read_png(W / "height.png")
    H = np.array(data, dtype=np.int64).reshape(h_, w_)
    wa = np.array(pngcodec.read_png(W / "water.png")[2], dtype=np.int64).reshape(h_, w_)
    n = 0
    for dj, row in enumerate(hw["H"]):
        for di, v in enumerate(row):
            j, i = hw["j0"] + dj, hw["i0"] + di
            if v is None or wa[j, i] > 0:
                continue
            H[j, i] = int(round((v + 64) * 16))
            n += 1
    pngcodec.write_png(W / "height.png", w_, h_, H.ravel().tolist(), 16)
    w2, h2, d2, _ = pngcodec.read_png(W / "rugged.png")
    R = np.array(d2, dtype=np.int64).reshape(h2, w2)
    nr = 0
    for dj, row in enumerate(rw["R"]):
        for di, v in enumerate(row):
            if v is None:
                continue
            R[rw["j0"] + dj, rw["i0"] + di] = int(round(v * 255))
            nr += 1
    pngcodec.write_png(W / "rugged.png", w2, h2, R.astype(np.uint8).ravel().tolist())
    log.append(f"sacred_mountain_v2 terrain: height.png {n} px from the live peak, rugged.png {nr} px -> 0.1 "
               f"(window i {hw['i0']}..{hw['i0'] + hw['w'] - 1}, j {hw['j0']}..{hw['j0'] + hw['h'] - 1})")


def sites(W, index, pngcodec, log):
    """runs after f1.sites / lubelius_v2.sites / laura_v3.sites: moves the plate onto the summit plateau."""
    src = _src()["site"]
    doc = json.loads((W / "sites.json").read_text(encoding="utf-8"))
    w, h, data, _ = pngcodec.read_png(W / "sites.png")
    sp = np.array(data, dtype=np.int32).reshape(h, w)
    S = {s["id"]: s for s in index["sites"]}
    idx = S[SITE_ID]["index"]
    cx, cz = src["centre"]
    r = src["radius"]
    I, J = np.meshgrid(np.arange(w), np.arange(h))
    X, Z = X0 + (I + 0.5) * PX, Z0 + (J + 0.5) * PX
    disk = np.hypot(X - cx, Z - cz) <= r
    clash = sorted(set(sp[disk & (sp != 0) & (sp != idx)].tolist()))
    if clash:
        raise SystemExit(f"sacred_mountain_v2: the summit site overlaps site index {clash}")
    sp[sp == idx] = 0
    sp[disk] = idx
    for s in doc["sites"]:
        if s["name"] == SITE_ID:
            s.update(centre=[cx, cz], radius=r, fade=src["fade"], terrain="flat", ground=src["ground"])
    S[SITE_ID].update(x=cx, z=cz, r=r, y=src["ground"], fade=src["fade"])
    (W / "sites.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    pngcodec.write_png(W / "sites.png", w, h, sp.astype(np.uint8).ravel().tolist())
    log.append(f"sacred_mountain_v2 sites: {SITE_ID} -> ({cx},{cz}) r {r} ground {src['ground']} fade {src['fade']} "
               f"(index {idx}; was the y 175 mesa plate (-4370,-902) r 95)")


def regions(reg, log):
    if NOTE not in reg["_doc"]:
        reg["_doc"].append(NOTE)
    log.append("sacred_mountain_v2 canon_regions: _doc note (landmark unchanged)")
