"""Source sync, package region_borders (29/11/2026): coherent region letters round Lubelius, Heaven Tower and Coleus
(world/build/TERRAIN_STUDY.md section 7.1; owner decisions D1 and Heaven Tower, Yasuke 29/11/2026). Called last by
apply.py (canon_map after damargania_east, regions after laura_quarter); also runs on its own, in place:

    python world/build/programs/source_sync/region_borders.py          # rewrite canon_map.txt + canon_regions.json
    python world/build/programs/source_sync/region_borders.py --check  # report only, write nothing
    python world/build/programs/source_sync/region_borders.py --gate   # rewrite, then prove the sha256 gate

It rewrites LETTERS in canon_map.txt only (never '.' sea or '~' lake/river), deterministic and idempotent: a second run
changes nothing. No raster is read for writing: biome.png is read only to find the Coleus desert. height.png,
rugged.png, water.png, road.png, biome.png, sites.png, exclude.png, roads.json and sites.json stay byte-identical
(--gate proves it: sha256 of each before and after). Biomes inside the design box come from biome.png, so they do not change.

Rules, on the chunk centre (cx, cz) of every cell:
  C1 Coleus   a cell in x -3700..-3200, z -1000..-350 whose majority biome (its 4 x 4 biome.png pixels) is
              minecraft:desert, connected to the Coleus landmark cell (-3520, -860), becomes C ("Kingdom of Coleus",
              owner decision D1). Lubelius (L), Damargania (V) and Englassia (G) cells of the desert all go to C, so
              Coleus is no longer split.
  C2 strip    a V cell left in the eastern strip (x -3650..-3440, z -1000..-400) after C1 becomes C: the strip of
              Damargania that ran up the east side of Lubelius is the Coleus desert's western edge (study area 4, live
              desert biome there).
  B1 south    every L cell with cz >= -330 and -4900 <= cx < -3650 becomes V: Lubelius's south border is the line
              z -330 (the limit the damargania_east belt already used), Heaven Tower (-4200, -200) lies ~130 blocks
              inside Damargania, the southern band of V reaches up to it.
  B2 east     with -3650 <= cx <= -3200 and cz < 88: every V cell with cz >= -400 and every L cell with cz >= -330
              becomes G. The banner at Mirror Catchment (-3563, -357) reads Englassia, V no longer runs up the east
              side of Lubelius, and the F1 forest tongue east of x -3650 (L south of the new border) joins Englassia
              instead of leaving an L island; the V/G border is the straight line x -3650 down to z 88. The southern
              band of V (cz >= 88) is not touched (owner decision D2 open).
  S0/S1 specks inside x -3700..-3200, z -1000..88, before and after the rules: a land cell (not C) with at least 3
              land neighbours of one other letter takes that letter (old V dots inside Lubelius, cells the rules left).
canon_regions.json: region C (name, banner_subtitle, desert palette, label at the Coleus desert's centre), C in
map_label_order, and a _doc note.
"""
import json
import re
import sys
from collections import deque
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
W = ROOT / "pack" / "config" / "ttl" / "world"
REGIONS = ROOT / "pack" / "config" / "ttl" / "canon_regions.json"
X0, Z0, PX = -7680, -6144, 4

COLEUS_AT = (-3520, -860)
COLEUS_BOX = (-3700, -1000, -3200, -350)        # x1, z1, x2, z2 (chunk centres)
STRIP_X = (-3650, -3440)                        # the eastern V strip east of Lubelius
EAST_X = -3200                                  # B2: east limit (Englassia beyond)
STRIP_NORTH = (-1000, -400)                     # C2: z band of the strip that is Coleus desert edge
B1_Z, B1_X = -330, -4900                        # Lubelius south border, west limit of the rule
B2_Z = (-400, 88)                               # B2: z band of the strip that becomes Englassia
SPECK = (-3700, -1000, -3200, 88)               # S: window of the speck clean-up (x1, z1, x2, z2)

REGION_C = {
    "banner_subtitle": "A desert kingdom of oases between Englassia, Lubelius and the Holy Void",
    "biomes": [["minecraft:desert", 6], ["minecraft:badlands", 1]],
    "colour": [214, 184, 112],
    "erosion": 0.3,
    "name": "Kingdom of Coleus",
    "strength": 0.6,
    "temperature": 0.9,
    "vegetation": -0.6,
    "label_at": [-3480, -664],
}
NOTE = ("region_borders 29/11/2026 (world/build/programs/source_sync/region_borders.py; TERRAIN_STUDY.md 7.1, owner "
        "decisions 29/11/2026): new region C 'Kingdom of Coleus' = the Coleus desert (majority minecraft:desert, "
        "connected to Coleus) plus the old V strip at its west edge; Lubelius's south border is z -330, so Heaven Tower "
        "(-4200,-200) is in Damargania (V); the V strip east of Lubelius south of z -400 is Englassia (G), so Mirror "
        "Catchment (-3563,-357) is G. Letters only: biomes come from biome.png and are unchanged.")


def _grid(lines):
    oc = orow = first = None
    for k, line in enumerate(lines):
        mm = re.match(r"# origin (\d+) (\d+)", line)
        if mm:
            oc, orow = int(mm[1]), int(mm[2])
        elif line and not line.startswith("#") and first is None:
            first = k
    return first, oc, orow


def desert_major(bio, biomes):
    """-> f(cx, cz): True when minecraft:desert is the most common biome.png pixel of the chunk with centre (cx, cz)."""
    if "minecraft:desert" not in biomes:
        return lambda cx, cz: False
    d = biomes.index("minecraft:desert")

    def f(cx, cz):
        x0, z0 = cx - 8, cz - 8
        i0, j0 = (x0 - X0) // PX, (z0 - Z0) // PX
        blk = bio[j0:j0 + 16 // PX, i0:i0 + 16 // PX].ravel()
        if blk.size == 0:
            return False
        vals, counts = np.unique(blk, return_counts=True)
        return int(vals[counts.argmax()]) == d and counts.max() * 2 > blk.size
    return f


def canon_map(lines, first, oc, orow, log, is_desert):
    rows = [k for k in range(first, len(lines)) if lines[k] and not lines[k].startswith("#")]
    grid = [list(lines[k]) for k in rows]

    def centre(r, c):
        return (c - oc) * 16 + 8, (r - orow) * 16 + 8

    def cell_of(x, z):
        return z // 16 + orow, x // 16 + oc

    counts = {}

    def put(r, c, ch, rule):
        old = grid[r][c]
        if old in ".~" or old == ch:
            return
        grid[r][c] = ch
        counts[(rule, old, ch)] = counts.get((rule, old, ch), 0) + 1

    def despeckle(rule):
        """a land cell (not C) whose land neighbours are at least 3 of one other letter takes that letter"""
        for _ in range(3):
            changed = 0
            for r in range(1, len(grid) - 1):
                for c in range(1, len(grid[r]) - 1):
                    ch = grid[r][c]
                    cx, cz = centre(r, c)
                    if ch in ".~C" or not (SPECK[0] <= cx <= SPECK[2] and SPECK[1] <= cz <= SPECK[3]):
                        continue
                    nb = [grid[r + dr][c + dc] for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                    nb = [n for n in nb if n not in ".~C"]
                    best = max(set(nb), key=nb.count) if nb else ch
                    if best != ch and nb.count(best) >= 3:
                        put(r, c, best, rule)
                        changed += 1
            if not changed:
                break

    # S0: old single-cell specks in the window (V dots inside Lubelius, L dots inside the strip)
    despeckle("S0")
    # C1: the Coleus desert, flood-filled from the Coleus cell over desert-majority land cells inside the box
    r0, c0 = cell_of(*COLEUS_AT)
    seen, q = {(r0, c0)}, deque([(r0, c0)])
    blob = []
    while q:
        r, c = q.popleft()
        cx, cz = centre(r, c)
        if grid[r][c] in ".~" or not (COLEUS_BOX[0] <= cx <= COLEUS_BOX[2] and COLEUS_BOX[1] <= cz <= COLEUS_BOX[3]):
            continue
        if not is_desert(cx, cz) and (r, c) != (r0, c0):
            continue
        blob.append((r, c))
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (r + dr, c + dc)
            if n not in seen:
                seen.add(n)
                q.append(n)
    for r, c in blob:
        put(r, c, "C", "C1")
    # C2 and B1, then B2 on the result
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            cx, cz = centre(r, c)
            if ch == "V" and STRIP_X[0] <= cx <= STRIP_X[1] and STRIP_NORTH[0] <= cz < STRIP_NORTH[1]:
                put(r, c, "C", "C2")
            elif ch == "L" and cz >= B1_Z and B1_X <= cx < STRIP_X[0]:
                put(r, c, "V", "B1")
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            cx, cz = centre(r, c)
            if not (STRIP_X[0] <= cx <= EAST_X and cz < B2_Z[1]):
                continue
            if (ch == "V" and cz >= B2_Z[0]) or (ch == "L" and cz >= B1_Z):
                put(r, c, "G", "B2")
    # S1: single cells the rules left
    despeckle("S1")
    for k, row in zip(rows, grid):
        lines[k] = "".join(row)
    total = sum(counts.values())
    detail = ", ".join(f"{rule} {a}->{b} {n}" for (rule, a, b), n in sorted(counts.items()))
    log.append(f"region_borders canon_map: {total} cells rewritten ({detail or 'none: already applied'})")
    return counts


def regions(reg, log):
    if "C" not in reg["regions"] or reg["regions"]["C"] != REGION_C:
        reg["regions"]["C"] = dict(REGION_C)
    order = reg.get("map_label_order", "")
    if "C" not in order:
        # after L (Lubelius) and before V (Damargania): its neighbours on the map
        reg["map_label_order"] = order.replace("LV", "LCV") if "LV" in order else order + "C"
    if NOTE not in reg["_doc"]:
        reg["_doc"].append(NOTE)
    log.append("region_borders canon_regions: region C 'Kingdom of Coleus', map_label_order, _doc note")


def index_note(index):
    index.setdefault("source_sync", {})["region_borders"] = (
        "coherent region letters round Lubelius, Heaven Tower and Coleus (29/11/2026, owner decisions): canon_map "
        "letters only (new region C Kingdom of Coleus, Lubelius south border z -330 so Heaven Tower is V, the V strip "
        "east of Lubelius south of z -400 is G); no raster changed: source_sync/region_borders.py; "
        "world/build/TERRAIN_STUDY.md 7.1")


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


GATE = ["height.png", "rugged.png", "water.png", "road.png", "biome.png", "sites.png", "exclude.png", "roads.json",
        "sites.json"]


def sha_all():
    import hashlib
    return {n: hashlib.sha256((W / n).read_bytes()).hexdigest() for n in GATE}


def main(argv):
    sys.path.insert(0, str(ROOT / "tools" / "world"))
    before = sha_all()
    import pngcodec  # noqa: E402
    check_only = "--check" in argv
    index = json.loads((W / "index.json").read_text(encoding="utf-8"))
    w, h, d, _ = pngcodec.read_png(W / "biome.png")
    bio = np.array(d, dtype=np.int32).reshape(h, w)
    is_desert = desert_major(bio, index["files"]["biome"]["biomes"])
    log = []
    text = (W / "canon_map.txt").read_text(encoding="utf-8")
    lines = text.split("\n")
    first, oc, orow = _grid(lines)
    canon_map(lines, first, oc, orow, log, is_desert)
    reg = json.loads(REGIONS.read_text(encoding="utf-8"))
    regions(reg, log)
    index_note(index)
    if not check_only:
        _write(W / "canon_map.txt", "\n".join(lines))
        _write(REGIONS, json.dumps(reg, indent=2) + "\n")
        _write(W / "index.json", json.dumps(index, indent=1) + "\n")
    print("\n".join(log))
    if "--gate" in argv:
        import hashlib
        import subprocess
        after = sha_all()
        bad = []
        for n in GATE:
            rel = (W / n).relative_to(ROOT).as_posix()
            try:   # the committed blob (git HEAD), when this runs in a checkout
                head = hashlib.sha256(subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True,
                                                     check=True).stdout).hexdigest()
            except (OSError, subprocess.CalledProcessError):
                head = before[n]
            ok = before[n] == after[n] == head
            bad += [] if ok else [n]
            print(f"  gate {n:12s} {after[n][:16]} {'same as before and as HEAD' if ok else 'CHANGED'}")
        if bad:
            print("GATE FAILED:", ", ".join(bad))
            return 1
        print("gate ok: only canon_map.txt, canon_regions.json and index.json (source_sync note) may differ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
