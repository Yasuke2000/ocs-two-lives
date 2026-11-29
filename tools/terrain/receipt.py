"""Write world/build/receipts/terrain_phase1.md from the live state of the phase 1 plan dir(s), and copy the undo pieces
(<name>_before.nbt) to world/build/terrain/phase1/undo/.

    python tools/terrain/receipt.py <plan dir> [<extra plan dir>...] [--stats <after report.json>]
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402

HEAD = """# Receipt: terrain phase 1, slope-based rock re-skin (live, 29/11/2026)

Plan: world/build/TERRAIN_STUDY.md (phases 0 and 1), owner decisions of 29/11/2026. Tools: tools/terrain/ (scan.py,
mask.py, reskin.py, phase1_live.py). Protection mask: world/build/terrain/protect_mask.png (+ .json); a piece never
writes into a pixel with a RECEIPT, ROAD, WATER, CLAIM, BUILD, CARVE or KEEP bit.

**What changed.** No shape change. On steep columns (5+ above the lowest neighbour) the exposed face cells that were
soil or plain rock became horizontal rock beds (stone, andesite, tuff, gray terracotta, deepslate); on 3-4 steps the top
became scree (gravel, coarse dirt, andesite, stone, tuff) over rock; at the foot of 8+ walls 60% of the tops became
scree; plants on a de-grassed top were removed. Gentle ground kept its grass. Ores, sand, snow, clay, terracotta and
built blocks were not touched.

**How it was placed.** Every piece is a structure file with only the changed cells (all other cells untouched), at
most 32,768 cells, uploaded to the live world's `generated/ttlterrain/structures/` and placed with
`place template ttlterrain:<name> <x> <y> <z>` after a forceload of its box, 2 s apart (6 s with a player online;
regions within 300 blocks of a player waited).

**How to undo.** Every piece has an undo piece `<name>_before` with the old state of exactly the same cells, made from
the region file fetched just before planning. It is already on the server and in the repo
(world/build/terrain/phase1/undo/). Undo one piece:

    execute in minecraft:overworld run forceload add <x1> <z1> <x2> <z2>
    execute in minecraft:overworld run place template ttlterrain:<name>_before <x> <y> <z>
    execute in minecraft:overworld run forceload remove <x1> <z1> <x2> <z2>

with the corner and size below (x2 = x + sx - 1, z2 = z + sz - 1). Undo newest first when pieces overlap (they do
not: each cell is in one piece).
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plans", nargs="+")
    ap.add_argument("--stats")
    ap.add_argument("--extra", help="a Markdown file appended before the piece list (biome repaints)")
    ap.add_argument("--out", default=str(tlib.ROOT / "world" / "build" / "receipts" / "terrain_phase1.md"))
    a = ap.parse_args(argv)
    undo = tlib.ROOT / "world" / "build" / "terrain" / "phase1" / "undo"
    undo.mkdir(parents=True, exist_ok=True)
    lines = [HEAD]
    allp = []
    for pd in a.plans:
        st = json.loads((Path(pd) / "live_state.json").read_text())["pieces"]
        for name, p in st.items():
            if p.get("placed"):
                allp.append((name, p, Path(pd)))
                src = Path(pd) / "pieces" / f"{name}_before.nbt"
                if src.is_file():
                    shutil.copyfile(src, undo / src.name)
    regions = {}
    for name, p, _ in allp:
        r = regions.setdefault(p["region"], {"pieces": 0, "cells": 0, "box": [10 ** 9, 10 ** 9, -10 ** 9, -10 ** 9]})
        r["pieces"] += 1
        r["cells"] += p["cells"]
        o, s = p["origin"], p["size"]
        r["box"] = [min(r["box"][0], o[0]), min(r["box"][1], o[2]), max(r["box"][2], o[0] + s[0] - 1),
                    max(r["box"][3], o[2] + s[2] - 1)]
    lines.append("## Regions\n")
    lines.append("| Region | Pieces | Cells changed | Extent of the pieces (x1 z1 .. x2 z2) |")
    lines.append("|---|---|---|---|")
    for k in sorted(regions, key=lambda k: min(p["time"] for _, p, _ in allp if p["region"] == k)):
        r = regions[k]
        lines.append(f"| {k} | {r['pieces']} | {r['cells']:,} | {r['box'][0]} {r['box'][1]} .. {r['box'][2]} {r['box'][3]} |")
    lines.append(f"| **total** | **{len(allp)}** | **{sum(p['cells'] for _, p, _ in allp):,}** | |\n")
    if a.stats:
        lines.append("## Before and after\n")
        lines.append(Path(a.stats).read_text(encoding="utf-8"))
    if a.extra:
        lines.append(Path(a.extra).read_text(encoding="utf-8"))
    lines.append("## Pieces (name, corner x y z, size, cells, placed at)\n")
    lines.append("| Piece | Corner | Size | Cells | Placed |")
    lines.append("|---|---|---|---|---|")
    for name, p, _ in sorted(allp, key=lambda t: t[1]["time"]):
        o, s = p["origin"], p["size"]
        lines.append(f"| {name} | {o[0]} {o[1]} {o[2]} | {s[0]} x {s[1]} x {s[2]} | {p['cells']} | {p['time']} |")
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(a.out, len(allp), "pieces")
    return 0


if __name__ == "__main__":
    sys.exit(main())
