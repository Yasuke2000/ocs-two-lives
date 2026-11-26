"""Source sync, package F4 (25/11/2026): the six map anchors that had no build (BUILD_AUDIT section 3, "Every anchor has a
build"), built live by world/build/programs/f4_anchors (receipts world/build/receipts/f4_<id>.json). Called by apply.py
after F1, so a regeneration keeps them:

  roads.json / road.png   tempest_south_footpath  village south edge (0,36) -> treyni_marsh_trail head (0,107), 3 wide
                          spirit_gate_spur        southern_royal_road (-286,339) -> the arch's north face (-286,349)
  exclude.png             site bit (1) over every F4 build box + 8 (no worldgen structure on them)
  canon_regions.json      Laura landmark at the BUILT palace anchor (1335,1115) (laura_v2 receipt, anchors.toml laura);
                          F1 had the planned (1335,1110)
Nothing here touches height.png, water.png, biome.png, sites.json or sites.png: the six builds sit on the live terrain
(no regrade beyond their own footprint).
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
X0, Z0, PX = -7680, -6144, 4
EXCL_SITE = 1
LAURA_LM = (1335, 1115)
TRAILS = {  # id: (centre line [[x, z], ...], walk y = first air above the path, receipt)
    "tempest_south_footpath": ([[0.0, 36.0], [0.0, 107.0]], [70.0, 70.0], "f4_outcast_road"),
    "spirit_gate_spur": ([[-286.0, 339.0], [-286.0, 349.0]], [70.0, 70.0], "f4_spirit_gate"),
}
RECEIPTS = ["f4_el_dorado_volcano", "f4_treyni_grove", "f4_spirit_gate", "f4_shizu_spawn", "f4_arrival", "f4_outcast_road"]
MARGIN = 8


def boxes():
    out = []
    for rid in RECEIPTS:
        rc = json.loads((ROOT / "world" / "build" / "receipts" / f"{rid}.json").read_text(encoding="utf-8"))
        for b in rc["boxes_placed"]:
            out.append((rid, b["from"], b["to"]))
    return out


def rasters(ctx):
    """ctx as for f1.rasters (road, excl, roads_doc, trail, log)."""
    excl, log, docs = ctx["excl"], ctx["log"], ctx["roads_doc"]
    for rid, (pts, ys, receipt) in TRAILS.items():
        entry = ctx["trail"](rid, pts, ys, [], receipt)
        entry["surface_note"] = f"F4 (25/11/2026): built live, world/build/receipts/{receipt}.json"
        docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != rid] + [entry]
    n = 0
    for rid, a, b in boxes():
        i1, j1 = (a[0] - MARGIN - X0) // PX, (a[2] - MARGIN - Z0) // PX
        i2, j2 = (b[0] + MARGIN - X0) // PX, (b[2] + MARGIN - Z0) // PX
        sub = excl[j1:j2 + 1, i1:i2 + 1]
        n += int(((sub & EXCL_SITE) == 0).sum())
        sub |= EXCL_SITE
    log.append(f"f4: trails {', '.join(TRAILS)}; exclude.png site bit over {len(RECEIPTS)} build boxes + {MARGIN} ({n} px newly set)")


def regions(reg, log):
    for lm in reg["landmarks"]:
        if lm["name"] == "Laura (Eurazania capital)":
            lm["at"] = list(LAURA_LM)
    note = ("F4 25/11/2026 (world/build/programs/source_sync/f4.py): Laura landmark at the built palace anchor (1335,1115) "
            "(laura_v2); the six F4 anchor builds excluded from worldgen structures.")
    if note not in reg["_doc"]:
        reg["_doc"].append(note)
    log.append("f4 canon_regions: Laura landmark (1335,1115)")
