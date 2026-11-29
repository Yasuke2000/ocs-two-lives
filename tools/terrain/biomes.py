"""Biome repaints on the live world with a capture first (TERRAIN_STUDY.md section 7.2; set_biome / fillbiome has no undo).

    python tools/terrain/biomes.py capture <name> <x1> <z1> <x2> <z2> <y1> <y2> <region dir> --out <dir>
    python tools/terrain/biomes.py apply <commands.json> [--dry]

capture: the stored biome of every 4 x 4 x 4 cell in the box, read from the region files (fetched fresh with
tools/terrain/tlib.fetch_region), saved as <out>/<name>_before.npz (ids [y, z, x] on the 4-block grid, the palette and
the box) and a JSON summary. undo_commands() turns a capture back into fillbiome commands.

Commands are vanilla `fillbiome x1 y1 z1 x2 y2 z2 <biome> [replace <filter>]`, each box at most 32,768 blocks (the
server's commandModificationBlockLimit, and the owner's pacing rule), sent through RCON PAUSE seconds apart. Biomes
change grass and sky colour, precipitation, ambient particles and spawns; blocks do not change.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402

LIMIT = 32768
PAUSE = 0.4


def capture(x1, z1, x2, z2, y1, y2, region_dir):
    x1, z1, y1 = x1 // 4 * 4, z1 // 4 * 4, y1 // 4 * 4
    x2, z2, y2 = x2 // 4 * 4 + 3, z2 // 4 * 4 + 3, y2 // 4 * 4 + 3
    nx, nz, ny = (x2 - x1 + 1) // 4, (z2 - z1 + 1) // 4, (y2 - y1 + 1) // 4
    names = tlib.Names()
    out = np.full((ny, nz, nx), 65535, np.uint16)
    regs = {(x // 512, z // 512) for x in (x1, x2) for z in (z1, z2)}
    regs |= {(rx, rz) for rx in range(x1 // 512, x2 // 512 + 1) for rz in range(z1 // 512, z2 // 512 + 1)}
    for rx, rz in sorted(regs):
        f = Path(region_dir) / f"r.{rx}.{rz}.mca"
        if not f.is_file():
            raise FileNotFoundError(f)
        for c in tlib.iter_chunks(f):
            cx, cz = c["xPos"], c["zPos"]
            if cx * 16 + 15 < x1 or cx * 16 > x2 or cz * 16 + 15 < z1 or cz * 16 > z2:
                continue
            b = tlib.chunk_biomes(c, names)
            if b is None:
                continue
            for qy in range(ny):
                gy = (y1 + qy * 4 - tlib.YMIN) // 4
                for qz in range(4):
                    wz = cz * 16 + qz * 4
                    if not (z1 <= wz <= z2):
                        continue
                    for qx in range(4):
                        wx = cx * 16 + qx * 4
                        if x1 <= wx <= x2:
                            out[qy, (wz - z1) // 4, (wx - x1) // 4] = b[gy, qz, qx]
    return {"box": [x1, y1, z1, x2, y2, z2], "ids": out, "palette": names.names}


def save_capture(cap, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, ids=cap["ids"], palette=np.array(cap["palette"] or [""]), box=np.array(cap["box"]))
    ids = cap["ids"]
    vals, counts = np.unique(ids[ids != 65535], return_counts=True)
    summ = {cap["palette"][v]: int(n) for v, n in zip(vals, counts)}
    path.with_suffix(".json").write_text(json.dumps({"box": cap["box"], "cells_4x4x4": summ,
                                                     "missing": int((ids == 65535).sum())}, indent=1) + "\n",
                                         encoding="utf-8", newline="\n")
    return summ


def boxes(x1, y1, z1, x2, y2, z2):
    """split a box (block coords, inclusive) into boxes of at most LIMIT blocks, aligned to 4"""
    out = []
    dy = y2 - y1 + 1
    # columns per box so that w * l * dy <= LIMIT, with w, l multiples of 4
    side = 4
    while (side + 4) * (side + 4) * min(dy, 384) <= LIMIT:
        side += 4
    if side * side * dy > LIMIT:            # too tall even for 4 x 4: split y too
        ystep = max(4, LIMIT // (side * side) // 4 * 4)
    else:
        ystep = dy
    for ya in range(y1, y2 + 1, ystep):
        yb = min(ya + ystep - 1, y2)
        for za in range(z1, z2 + 1, side):
            for xa in range(x1, x2 + 1, side):
                out.append((xa, ya, za, min(xa + side - 1, x2), yb, min(za + side - 1, z2)))
    return out


def commands_for(x1, y1, z1, x2, y2, z2, biome, replace=None):
    return [f"fillbiome {a} {b} {c} {d} {e} {f} {biome}" + (f" replace {replace}" if replace else "")
            for a, b, c, d, e, f in boxes(x1, y1, z1, x2, y2, z2)]


def undo_commands(cap_path):
    """fillbiome commands that restore a capture (runs of equal biome along x, per 4-block row and layer)"""
    d = np.load(cap_path)
    ids, pal, (x1, y1, z1, x2, y2, z2) = d["ids"], [str(p) for p in d["palette"]], [int(v) for v in d["box"]]
    out = []
    ny, nz, nx = ids.shape
    for qy in range(ny):
        for qz in range(nz):
            row = ids[qy, qz]
            i = 0
            while i < nx:
                j = i
                while j + 1 < nx and row[j + 1] == row[i]:
                    j += 1
                if row[i] != 65535:
                    wx, wz, wy = x1 + i * 4, z1 + qz * 4, y1 + qy * 4
                    out.append(f"fillbiome {wx} {wy} {wz} {x1 + j * 4 + 3} {wy + 3} {wz + 3} {pal[row[i]]}")
                i = j + 1
    return out


def run(commands, dry=False, log=None):
    done = []
    for c in commands:
        if dry:
            print("dry", c)
            continue
        ans = tlib.rcon(f"execute in minecraft:overworld run {c}").strip()
        done.append({"cmd": c, "answer": ans[:120]})
        if log:
            with open(log, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(done[-1]) + "\n")
        if "error" in ans.lower() or "unknown" in ans.lower() or "<--[here]" in ans.lower():
            raise RuntimeError(f"{c}: {ans}")
        time.sleep(PAUSE)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("capture")
    p.add_argument("name")
    for k in ("x1", "z1", "x2", "z2", "y1", "y2"):
        p.add_argument(k, type=int)
    p.add_argument("regions")
    p.add_argument("--out", required=True)
    p = sub.add_parser("apply")
    p.add_argument("commands")
    p.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "capture":
        cap = capture(a.x1, a.z1, a.x2, a.z2, a.y1, a.y2, a.regions)
        print(save_capture(cap, Path(a.out) / f"{a.name}_before.npz"))
    else:
        cmds = json.loads(Path(a.commands).read_text(encoding="utf-8"))
        run(cmds, a.dry, log=str(Path(a.commands).with_suffix(".log")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
