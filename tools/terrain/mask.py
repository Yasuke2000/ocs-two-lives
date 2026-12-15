"""The ONE protection mask every terrain job uses (world/build/TERRAIN_STUDY.md section 8, "Protection").

    python tools/terrain/mask.py --cache <scan cache dir> [--extra-boxes <dir>]... [--claims <ftbchunks dir>|--claims-live]
                                 [--out world/build/terrain]

A raster on the design grid (4 x 4 blocks per pixel, origin -7680/-6144, 3200 x 2816 = the rasters in
pack/config/ttl/world), one byte of flags per pixel. A pixel is protected when any block in it is.

  bit   1  RECEIPT   every box of every receipt in world/build/receipts/*.json (boxes_placed, boxes, origin+size), the
                     anchors of receipts without boxes (r 40), the before-capture boxes under --extra-boxes (*.index:
                     "<piece> x1 y1 z1 x2 y2 z2", the live builds of 29/11/2026), plus a 12-block margin
  bit   2  SITE      exclude.png bit 1 (site discs; soft: see HARD)
  bit   4  ROAD      exclude.png bit 2 (road corridors), road.png surfaces, roads.json centre lines + half + 3 blocks
  bit   8  WATER     water.png, and live water at the surface (scan cache "wet"), plus one pixel
  bit  16  CLAIM     FTB Chunks claims (overworld), plus one chunk
  bit  32  BUILD     a chunk with blocks that do not generate as natural terrain (scan cache "built") outside receipt
                     boxes: the whole chunk. Listed in protect_mask.json as player builds (InhabitedTime > 0) or
                     generated structures (InhabitedTime 0: villages, ruins, mod structures)
  bit  64  CARVE     exclude.png bit 4 (carve cavities: Dwargon, Sealed Cave, Amrita, Lizardmen caverns) + 8 blocks
  bit 128  KEEP      hand-set keep boxes (KEEP below: intended cliffs and areas other agents own)

Outputs: <out>/protect_mask.png (8-bit grey, the flags), <out>/protect_mask.json (sources, coverage per bit and per
region, the build chunk lists). Terrain jobs test `mask_at(x, z) & HARD` and never write there; SITE is soft (see
HARD below).
"""
import argparse
import glob
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402

RECEIPT, SITE, ROAD, WATER, CLAIM, BUILD, CARVE, KEEP = 1, 2, 4, 8, 16, 32, 64, 128
# bits no terrain job may write into. SITE (the exclude.png structure-exclusion disc of a site, often hundreds of blocks
# wide round the plate) is soft: a plate is flat, so a slope job never touches it, and the walls round a plate are
# exactly what phases 1 and 2 must fix; the builds on it are RECEIPT and BUILD pixels.
HARD = RECEIPT | ROAD | WATER | CLAIM | BUILD | CARVE | KEEP
BIT_NAMES = {RECEIPT: "receipt", SITE: "site", ROAD: "road", WATER: "water", CLAIM: "claim", BUILD: "build",
             CARVE: "carve", KEEP: "keep"}
MARGIN = 12
# a receipt "box" larger than this (blocks of area) is the extent of a road or terrain program, not a build (e.g.
# tempest_roads_early, 2231 x 1281): its edits are road surfaces (ROAD bit) and builds (BUILD bit); listed, not masked
EXTENT_AREA = 1_000_000
# boxes nobody else may touch from a terrain job (x1, z1, x2, z2, why)
KEEP_BOXES = [
    (-392, 368, -276, 538, "goblin village riverbend_goblins (16/12/2026)"),
    (-474, -589, -354, -386, "goblin village stoneford_goblins (16/12/2026)"),
    (-14, -484, 204, -380, "goblin village thornwood_goblins (16/12/2026)"),
    (603, -1273, 623, -1253, "waystation trader at 613 102 -1263 (15/12/2026)"),
    (358, -1137, 378, -1117, "waystation trader at 368 80 -1127 (15/12/2026)"),
    (17, -640, 37, -620, "waystation trader at 27 70 -630 (15/12/2026)"),
    (-4600, -1100, -4190, -680, "Sacred Mountain v2 (builds agent owns the east ridge faces and the old-mesa strip)"),
    (-4380, -360, -4020, -40, "Heaven Tower and its surroundings (never touch the structure)"),
    (1150, 880, 1540, 1180, "Laura's needle massif: intended hand build, phase 2 thickens and backs it (owner D4)"),
]


def receipt_boxes(receipt_dir):
    out = []
    for f in sorted(glob.glob(str(Path(receipt_dir) / "*.json"))):
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        found = []

        def walk(v):
            if isinstance(v, dict):
                fr, to = v.get("from"), v.get("to")
                if isinstance(fr, list) and isinstance(to, list) and len(fr) == 3 and len(to) == 3:
                    found.append((fr[0], fr[2], to[0], to[2]))
                o, s = v.get("origin"), v.get("size")
                if isinstance(o, list) and len(o) == 3:
                    if isinstance(s, list) and len(s) == 3:
                        found.append((o[0], o[2], o[0] + s[0] - 1, o[2] + s[2] - 1))
                    else:
                        found.append((o[0], o[2], o[0] + 64, o[2] + 64))
                for x in v.values():
                    walk(x)
            elif isinstance(v, list):
                for x in v:
                    walk(x)
        walk(d)
        if not found:
            a = d.get("anchor_xyz") or d.get("anchor")
            if isinstance(a, list) and len(a) >= 2:
                ax, az = a[0], a[-1]
                found.append((ax - 40, az - 40, ax + 40, az + 40))
        out += [(min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3]), Path(f).stem) for b in found]
    return out


def index_boxes(dirs):
    out = []
    for d in dirs:
        for f in sorted(glob.glob(str(Path(d) / "**" / "*.index"), recursive=True)):
            for line in Path(f).read_text(encoding="utf-8").splitlines():
                p = line.split()
                if len(p) == 7:
                    x1, _, z1, x2, _, z2 = map(int, p[1:])
                    out.append((min(x1, x2), min(z1, z2), max(x1, x2), max(z1, z2), Path(f).parent.name + "/" + p[0]))
    return out


def claims_from_snbt(texts):
    """FTB Chunks team files -> [(chunk x, chunk z)] in minecraft:overworld"""
    out = []
    for t in texts:
        m = re.search(r'chunks:\s*\{(.*)', t, re.S)
        if not m:
            continue
        body = m.group(1)
        ow = re.search(r'"?minecraft:overworld"?\s*:\s*\[(.*?)\]', body, re.S)
        if not ow:
            continue
        for x, z in re.findall(r'x:\s*(-?\d+)[^}]*?z:\s*(-?\d+)', ow.group(1)):
            out.append((int(x), int(z)))
    return out


def claims_live():
    cmd = "cd /data/world-ttl/ftbchunks && for f in *.snbt; do cat \"$f\"; echo '#--#'; done"
    r = tlib.kube(["exec", "deploy/mc", "--", "sh", "-c", cmd], capture_output=True, text=True)
    return claims_from_snbt(r.stdout.split("#--#"))


class Mask:
    def __init__(self, shape):
        self.a = np.zeros(shape, np.uint8)

    def box(self, x1, z1, x2, z2, bit, margin=0):
        j1, i1 = tlib.px_of(x1 - margin, z1 - margin)
        j2, i2 = tlib.px_of(x2 + margin, z2 + margin)
        j1, i1 = max(int(j1), 0), max(int(i1), 0)
        j2, i2 = min(int(j2), self.a.shape[0] - 1), min(int(i2), self.a.shape[1] - 1)
        if j2 >= j1 and i2 >= i1:
            self.a[j1:j2 + 1, i1:i2 + 1] |= bit

    def disc_line(self, pts, radius, bit):
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(xb - xa, zb - za) / 2))
            for t in np.linspace(0, 1, n + 1):
                x, z = xa + (xb - xa) * t, za + (zb - za) * t
                self.box(int(x - radius), int(z - radius), int(x + radius), int(z + radius), bit)


def dilate(m, n):
    out = m.copy()
    for _ in range(n):
        p = np.pad(out, 1)
        out = out | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return out


def load(path=None):
    """-> (flags array, mask_at(x, z) -> int) for terrain jobs"""
    from PIL import Image
    path = path or (tlib.ROOT / "world" / "build" / "terrain" / "protect_mask.png")
    a = np.array(Image.open(path))

    def mask_at(x, z):
        j, i = tlib.px_of(x, z)
        inside = (j >= 0) & (j < a.shape[0]) & (i >= 0) & (i < a.shape[1])
        return np.where(inside, a[np.clip(j, 0, a.shape[0] - 1), np.clip(i, 0, a.shape[1] - 1)], 255)
    return a, mask_at


def build(cache_dirs, extra_dirs, claims, out_dir):
    excl, _ = tlib.raster("exclude.png")
    road, _ = tlib.raster("road.png")
    water, _ = tlib.raster("water.png")
    m = Mask(excl.shape)
    src = {}
    # receipts
    rb = receipt_boxes(tlib.ROOT / "world" / "build" / "receipts")
    ib = index_boxes(extra_dirs)
    bridge_local = Path("C:/ttl/own-world/server/config/ttl/bridge.json")
    pb = []
    if bridge_local.is_file():
        for p in json.loads(bridge_local.read_text(encoding="utf-8")).get("protect", []):
            pb.append((p["from"][0], p["from"][2], p["to"][0], p["to"][2], "bridge protect " + p["name"]))
    extent = [b for b in rb if (b[2] - b[0] + 1) * (b[3] - b[1] + 1) > EXTENT_AREA]
    for b in rb + ib + pb:
        if b not in extent:
            m.box(b[0], b[1], b[2], b[3], RECEIPT, MARGIN)
    src["receipt_boxes"] = len(rb) - len(extent)
    src["receipt_extent_boxes_not_masked"] = [list(b) for b in extent]
    src["live_build_boxes"] = len(ib)
    src["bridge_protect_boxes"] = len(pb)
    receipt_px = (m.a & RECEIPT) > 0
    # exclude.png bits, roads
    m.a[(excl & 1) > 0] |= SITE
    m.a[(excl & 2) > 0] |= ROAD
    m.a[road > 0] |= ROAD
    roads = json.loads((tlib.WORLD / "roads.json").read_text(encoding="utf-8"))["roads"]
    for rr in roads:
        pts = [p[:2] for p in rr.get("points", [])]
        if len(pts) >= 2:
            m.disc_line(pts, int(rr.get("half", 1)) + 3, ROAD)
    src["roads"] = len(roads)
    carve = dilate((excl & 4) > 0, 2)
    m.a[carve] |= CARVE
    # water: design + live
    wet = water > 0
    built_chunks, struct_chunks, nregions = [], [], 0
    for cd in cache_dirs:
        for f in sorted(Path(cd).glob("r.*.npz")):
            d = np.load(f, allow_pickle=False)
            rx, rz = int(d["rx"]), int(d["rz"])
            nregions += 1
            w = d["wet"]
            for cz in range(32):
                for cx in range(32):
                    x0, z0 = rx * 512 + cx * 16, rz * 512 + cz * 16
                    j, i = tlib.px_of(x0, z0)
                    if not (0 <= j < wet.shape[0] - 4 and 0 <= i < wet.shape[1] - 4):
                        continue
                    blk = w[cz * 16:cz * 16 + 16, cx * 16:cx * 16 + 16].reshape(4, 4, 4, 4).any(axis=(1, 3))
                    wet[j:j + 4, i:i + 4] |= blk
                    nb = int(d["built"][cz, cx])
                    if nb > 0 and not receipt_px[j:j + 4, i:i + 4].all():
                        rec = {"chunk": [rx * 32 + cx, rz * 32 + cz], "x": x0, "z": z0, "built_blocks": nb,
                               "inhabited_ticks": int(d["inhabited"][cz, cx])}
                        (built_chunks if rec["inhabited_ticks"] > 0 else struct_chunks).append(rec)
                        m.a[j:j + 4, i:i + 4] |= BUILD
    m.a[dilate(wet, 1)] |= WATER
    src["scanned_regions"] = nregions
    # claims
    for cx, cz in claims:
        m.box(cx * 16 - 16, cz * 16 - 16, cx * 16 + 31, cz * 16 + 31, CLAIM)
    src["claimed_chunks"] = len(claims)
    for x1, z1, x2, z2, why in KEEP_BOXES:
        m.box(x1, z1, x2, z2, KEEP)
    # outputs
    from PIL import Image
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(m.a).save(out_dir / "protect_mask.png", optimize=True)
    land = (tlib.design_height() >= 63) & ~(water > 0)
    cov = {BIT_NAMES[b]: int(((m.a & b) > 0).sum()) for b in BIT_NAMES}
    per_region = {}
    for cd in cache_dirs:
        for f in sorted(Path(cd).glob("r.*.npz")):
            rx, rz = map(int, re.findall(r"-?\d+", f.stem))
            j0, i0 = tlib.px_of(rx * 512, rz * 512)
            blk = m.a[j0:j0 + 128, i0:i0 + 128]
            if blk.size:
                per_region[f.stem] = round(float((blk > 0).mean()) * 100, 1)
    doc = {"what": "protection mask for terrain jobs (tools/terrain/mask.py, TERRAIN_STUDY.md section 8)",
           "grid": {"x0": tlib.X0, "z0": tlib.Z0, "px": tlib.PX, "shape": list(m.a.shape)},
           "bits": {str(b): n for b, n in BIT_NAMES.items()}, "margin_receipts": MARGIN,
           "keep_boxes": [{"box": list(b[:4]), "why": b[4]} for b in KEEP_BOXES],
           "sources": src, "pixels_per_bit": cov, "pixels_any": int((m.a > 0).sum()),
           "land_pixels_protected_pct": round(float(((m.a > 0) & land).sum()) / max(1, land.sum()) * 100, 2),
           "per_scanned_region_protected_pct": per_region,
           "player_build_chunks": sorted(built_chunks, key=lambda r: -r["inhabited_ticks"]),
           "generated_structure_chunks": len(struct_chunks),
           "generated_structure_chunk_list": [r["chunk"] for r in struct_chunks]}
    (out_dir / "protect_mask.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", action="append", default=[])
    ap.add_argument("--extra-boxes", action="append", default=[])
    ap.add_argument("--claims")
    ap.add_argument("--claims-live", action="store_true")
    ap.add_argument("--out", default=str(tlib.ROOT / "world" / "build" / "terrain"))
    a = ap.parse_args(argv)
    claims = []
    if a.claims:
        claims = claims_from_snbt([Path(f).read_text(encoding="utf-8") for f in glob.glob(str(Path(a.claims) / "*.snbt"))])
    elif a.claims_live:
        claims = claims_live()
    extra = a.extra_boxes or [str(tlib.ROOT / "world" / "build" / "receipts" / "live_builds")]
    doc = build(a.cache, [e for e in extra if Path(e).is_dir()], claims, a.out)
    print(json.dumps({k: doc[k] for k in ("sources", "pixels_per_bit", "pixels_any", "land_pixels_protected_pct",
                                          "generated_structure_chunks")}, indent=1))
    print("player build chunks:", len(doc["player_build_chunks"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
