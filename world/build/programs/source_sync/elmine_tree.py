"""Source sync, package elmine_tree (25/11/2026): Elmine as the Divine Tree capital of Sarion (owner reference image),
built live by world/build/programs/elmine_world_tree (receipt world/build/receipts/elmine_world_tree.json). Called by
apply.py after laura_v3; deterministic (the centre lines below are the generator's own, copied from its plan).

  roads.json / road.png   elmine_tree_path   road hub (-1456,1489) -> lake bridge -> north grand stair foot (-1478,1527)
                          elmine_east_path   east stair foot (-1400,1596) -> ulgracia_south_road (-1358,1586)
                          elmine_west_path   west stair foot (-1558,1606) -> sainte_malukshure_trail (-1570,1600)
                          (all 3 wide; walk y = first air above the path, 77 on the bridge deck)
  exclude.png             site bit (1) over every box of the receipt + 8 (no worldgen structure on the tree, terraces, lake)
  canon_regions.json      a _doc note; the landmark "Elmine (Sarion capital in the Divine Tree)" stays on the anchor
                          (-1456,1588) of design/data/anchors.toml (the trunk stands 37 blocks south-west of it)
Not touched: sites.json / sites.png (the site plate elmine, r 100 round (-1456,1588), ground 76, is the live clearing the
build stands on: no regrade beyond the build), height.png, water.png (the lake is part of the build: its bed was dug
below the plate, which the water raster cannot express without lowering height.png; a regeneration re-places it with the
build), biome.png.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
X0, Z0, PX = -7680, -6144, 4
EXCL_SITE = 1
MARGIN = 8
RECEIPT = "elmine_world_tree"
TRAILS = {  # id: (centre line [[x, z], ...], walk y per point)
    "elmine_tree_path": ([[-1456.0, 1489.0], [-1462.5, 1506.5], [-1471.5, 1523.5], [-1477.5, 1527.5]], [76.0, 77.0, 77.0, 76.0]),
    "elmine_east_path": ([[-1399.5, 1596.5], [-1385.5, 1596.5], [-1358.4, 1585.6]], [76.0, 76.0, 76.0]),
    "elmine_west_path": ([[-1557.5, 1606.5], [-1569.5, 1599.9]], [76.0, 76.0]),
}
NOTE = ("elmine_tree 25/11/2026 (world/build/programs/source_sync/elmine_tree.py): Elmine is the Divine Tree capital of "
        "Sarion (receipt elmine_world_tree): trunk at (-1478,1618), four rock terraces y 85..112 (r 77..25), canopy y 172..242 "
        "about 138 across, a lake in front (north) with the bridge of elmine_tree_path, paths to the hub, ulgracia_south_road "
        "and the Sainte trail; the landmark stays on the anchor (-1456,1588), the site plate is unchanged.")


def boxes():
    rc = json.loads((ROOT / "world" / "build" / "receipts" / f"{RECEIPT}.json").read_text(encoding="utf-8"))
    return [(b["from"], b["to"]) for b in rc["boxes_placed"]]


def rasters(ctx):
    """ctx as for f4.rasters (road, excl, roads_doc, trail, log)."""
    excl, log, docs = ctx["excl"], ctx["log"], ctx["roads_doc"]
    for rid, (pts, ys) in TRAILS.items():
        entry = ctx["trail"](rid, pts, ys, [], RECEIPT)
        entry["surface_note"] = f"elmine_tree (25/11/2026): 3-wide quartz/calcite path, built live (world/build/receipts/{RECEIPT}.json)"
        docs["roads"] = [rr for rr in docs["roads"] if rr["id"] != rid] + [entry]
    n = 0
    bx = boxes()
    for a, b in bx:
        i1, j1 = (a[0] - MARGIN - X0) // PX, (a[2] - MARGIN - Z0) // PX
        i2, j2 = (b[0] + MARGIN - X0) // PX, (b[2] + MARGIN - Z0) // PX
        sub = excl[j1:j2 + 1, i1:i2 + 1]
        n += int(((sub & EXCL_SITE) == 0).sum())
        sub |= EXCL_SITE
    log.append(f"elmine_tree: trails {', '.join(TRAILS)}; exclude.png site bit over {len(bx)} build boxes + {MARGIN} ({n} px newly set)")


def regions(reg, log):
    if NOTE not in reg["_doc"]:
        reg["_doc"].append(NOTE)
    log.append("elmine_tree canon_regions: _doc note (landmark unchanged)")
