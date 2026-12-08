"""The biome areas of TERRAIN_STUDY.md section 7.2, applied on the live server with a capture first.

    python tools/terrain/biome_areas.py <area> <fresh region dir> --out world/build/terrain/biomes [--dry]

  area3  Mirror Catchment patch (x -3568..-3213, z -484..-197): plains/forest biome on sand. Blocks, not biomes (the
         study's recommendation and the owner's old request to green the barren patch): every sand-topped column
         under a green biome (plains, forest, meadow ...), outside the hard mask and 8+ blocks from water gets a grass
         block on top (sand below stays); sand under the Coleus desert biome stays. Pieces as in
         reskin.py (tag b3), with undo pieces.
  area4  West edge of the Coleus desert (x -3676..-3613, z -868..-529): live minecraft:desert on green ground where
         biome.png says forest/plains: fillbiome every 4 x 4 column to biome.png's biome, replace minecraft:desert.
  area5  Great Holy Mountain summit plate (r 80 round 3350, -1350, y >= 236): minecraft:plains disc in the snow ->
         minecraft:snowy_slopes (replace minecraft:plains).
  area6  Mountain flanks titled plains: the Canaat (x -620..2010, z -2250..-1000). Per chunk with median ground
         >= 110 and a plains surface: stony_peaks where steep (25%+ of columns 3+ above a neighbour) or above y 150,
         meadow on gentle high ground (replace minecraft:plains, y 100..319).
  area7  Jia mesa (x -260..700, z 1950..2950): windswept_hills -> meadow on the gentle top (median ground >= 200),
         stony_peaks on the walls (median >= 112); plus the snow layers on the meadow top removed (blocks, tag b7).
Chunks with a RECEIPT, BUILD or KEEP pixel are skipped in areas 6 and 7. Every chunk touched keeps its old biomes in
<out>/<area>_before.npz (chunk -> [96, 4, 4] biome ids, palette), the commands in <out>/<area>_commands.json and the
answers in <out>/<area>_commands.log.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import scan  # noqa: E402
import biomes  # noqa: E402
import reskin  # noqa: E402
import mask as maskmod  # noqa: E402

AREAS = {
    "area3": (-3568, -484, -3213, -197),
    "area4": (-3676, -868, -3613, -529),
    "area5": (3270, -1430, 3430, -1270),
    "area6": (-620, -2250, 2010, -1000),
    "area7": (-260, 1950, 700, 2950),
}


def regions_of(box):
    x1, z1, x2, z2 = box
    return [(rx, rz) for rz in range(z1 // 512, z2 // 512 + 1) for rx in range(x1 // 512, x2 // 512 + 1)]


def fetch(box, fresh):
    for rx, rz in regions_of(box):
        tlib.fetch_region(f"r.{rx}.{rz}", fresh)


def chunk_table(box, fresh):
    """-> {(cx, cz): dict(h [16,16], top names, above1 names, biomes [96,4,4] names, drop [16,16])} for chunks in box"""
    names = tlib.Names()
    regs = {}
    for rx, rz in regions_of(box):
        regs[(rx, rz)] = tlib.read_region(Path(fresh) / f"r.{rx}.{rz}.mca", names, biomes=True)
    halo = scan.mosaic_heights({k: v["h"] for k, v in regs.items()})
    out = {}
    x1, z1, x2, z2 = box
    for (rx, rz), r in regs.items():
        step, drop, rise = scan.step_maps(halo(rx, rz))
        for (cx, cz), b in r["biomes"].items():
            wx, wz = rx * 512 + cx * 16, rz * 512 + cz * 16
            if wx + 15 < x1 or wx > x2 or wz + 15 < z1 or wz > z2:
                continue
            sl = (slice(cz * 16, cz * 16 + 16), slice(cx * 16, cx * 16 + 16))
            out[(wx // 16, wz // 16)] = {"h": r["h"][sl], "top": r["top"][sl], "above1": r["above1"][sl],
                                         "wet": r["wet"][sl], "drop": drop[sl], "biomes": b}
    return out, names


def save_before(path, table, names, chunks):
    if Path(path).is_file():      # a capture is taken once: a rerun would capture what the first run already changed
        print("capture kept:", path)
        return
    keys = sorted(chunks)
    arr = np.stack([table[k]["biomes"] for k in keys]) if keys else np.zeros((0, 96, 4, 4), np.uint16)
    np.savez_compressed(path, chunks=np.array(keys, np.int32).reshape(-1, 2), biomes=arr,
                        palette=np.array(names.names or [""]))


def run_cmds(cmds, out, area, dry):
    out = Path(out)
    (out / f"{area}_commands.json").write_text(json.dumps(cmds, indent=0) + "\n", encoding="utf-8", newline="\n")
    if dry:
        print(area, len(cmds), "commands (dry)")
        return
    log = out / f"{area}_commands.log"
    n = 0
    B = 30
    for i in range(0, len(cmds), B):
        part = cmds[i:i + B]
        seq = []
        for c in part:
            w = c.split()
            seq += [f"execute in minecraft:overworld run forceload add {w[1]} {w[3]} {w[4]} {w[6]}",
                    f"execute in minecraft:overworld run {c}",
                    f"execute in minecraft:overworld run forceload remove {w[1]} {w[3]} {w[4]} {w[6]}"]
        answers = tlib.rcon_batch(seq, pause=0.15)
        with open(log, "a", encoding="utf-8", newline="\n") as f:
            for k, c in enumerate(part):
                ans = answers[3 * k + 1] if 3 * k + 1 < len(answers) else ""
                f.write(json.dumps({"cmd": c, "answer": ans[:120]}) + "\n")
                w = ans.split()
                if w and w[0].isdigit():
                    n += int(w[0])
                elif "no biome" not in ans.lower():
                    print("!!", c, ans[:160], flush=True)
        time.sleep(biomes.PAUSE)
    print(area, len(cmds), "commands,", n, "biome entries set", flush=True)


def area4(fresh, out, dry):
    box = AREAS["area4"]
    table, names = chunk_table(box, fresh)
    bio, _ = tlib.raster("biome.png")
    pal = json.loads((tlib.WORLD / "index.json").read_text(encoding="utf-8"))["files"]["biome"]["biomes"]
    save_before(Path(out) / "area4_before.npz", table, names, list(table))
    x1, z1, x2, z2 = box
    cmds = []
    for z in range(z1 // 4 * 4, z2 + 1, 4):
        run = None
        for x in list(range(x1 // 4 * 4, x2 + 1, 4)) + [None]:
            want = None
            if x is not None:
                j, i = tlib.px_of(x, z)
                want = pal[int(bio[j, i])]
                if want in ("minecraft:desert", "minecraft:river") or "ocean" in want:
                    want = None
            if run and (want != run[1] or x is None or (x - run[0]) // 4 >= 5):
                cmds.append(f"fillbiome {run[0]} -64 {z} {run[2] + 3} 319 {z + 3} {run[1]} replace minecraft:desert")
                run = None
            if want and run is None:
                run = [x, want, x]
            elif want and run:
                run[2] = x
    run_cmds(cmds, out, "area4", dry)


def area5(fresh, out, dry):
    box = AREAS["area5"]
    table, names = chunk_table(box, fresh)
    save_before(Path(out) / "area5_before.npz", table, names, list(table))
    cx, cz, r = 3350, -1350, 80
    cmds = []
    for z in range((cz - r) // 4 * 4, cz + r + 1, 4):
        dz = abs(z + 2 - cz)
        if dz > r:
            continue
        half = int((r * r - dz * dz) ** 0.5)
        xa, xb = (cx - half) // 4 * 4, (cx + half) // 4 * 4 + 3
        for a in range(xa, xb + 1, 64):
            cmds.append(f"fillbiome {a} 236 {z} {min(a + 63, xb)} 319 {z + 3} minecraft:snowy_slopes replace minecraft:plains")
    run_cmds(cmds, out, "area5", dry)


def chunk_cmds(chunks_bio, y1=100):
    cmds = []
    for (cx, cz), biome, rep in chunks_bio:
        x, z = cx * 16, cz * 16
        for ya, yb in ((y1, y1 + 127), (y1 + 128, 319)):
            if ya <= 319:
                cmds.append(f"fillbiome {x} {ya} {z} {x + 15} {min(yb, 319)} {z + 15} {biome} replace {rep}")
    return cmds


def _skip_chunk(mask_flags, cx, cz):
    j, i = tlib.px_of(cx * 16, cz * 16)
    blk = mask_flags[j:j + 4, i:i + 4]
    return bool((blk & (maskmod.RECEIPT | maskmod.BUILD | maskmod.KEEP)).any())


def area6(fresh, out, dry):
    box = AREAS["area6"]
    table, names = chunk_table(box, fresh)
    flags, _ = maskmod.load()
    plains = names.ids.get("minecraft:plains")
    picked, before = [], []
    for k, c in table.items():
        h = c["h"][c["h"] > -999]
        if h.size < 128 or _skip_chunk(flags, *k):
            continue
        med = float(np.median(h))
        if med < 110:
            continue
        gy = int(max(0, min(95, (med - tlib.YMIN) // 4)))
        if plains is None or not (c["biomes"][gy] == plains).any():
            continue
        steep = float((c["drop"] >= 3).mean())
        biome = "minecraft:stony_peaks" if steep >= 0.25 or med >= 150 else "minecraft:meadow"
        picked.append((k, biome, "minecraft:plains"))
        before.append(k)
    save_before(Path(out) / "area6_before.npz", table, names, before)
    print("area6 chunks", len(picked), {b: sum(1 for p in picked if p[1] == b) for b in ("minecraft:stony_peaks", "minecraft:meadow")})
    run_cmds(chunk_cmds(picked), out, "area6", dry)


def area7(fresh, out, dry):
    box = AREAS["area7"]
    table, names = chunk_table(box, fresh)
    flags, mask_at = maskmod.load()
    wh = names.ids.get("minecraft:windswept_hills")
    picked, before = [], []
    snow_edits, snow_before = {}, {}
    for k, c in table.items():
        h = c["h"][c["h"] > -999]
        if h.size < 128 or wh is None or not (c["biomes"] == wh).any():
            continue
        med = float(np.median(h))
        if med < 112:
            continue
        steep = float((c["drop"] >= 3).mean())
        top = med >= 200 and steep < 0.25
        biome = "minecraft:meadow" if top else "minecraft:stony_peaks"
        skip = _skip_chunk(flags, *k)
        if not skip:
            picked.append((k, biome, "minecraft:windswept_hills"))
            before.append(k)
        if top:   # snow layers on the meadow top go (blocks), outside the hard mask
            zz, xx = np.nonzero(c["above1"] == names.ids.get("minecraft:snow", -1))
            for z, x in zip(zz, xx):
                X, Z = k[0] * 16 + x, k[1] * 16 + z
                if int(mask_at(X, Z)) & maskmod.HARD:
                    continue
                y = int(c["h"][z, x]) + 1
                snow_edits[(X, y, Z)] = "minecraft:air"
                snow_before[(X, y, Z)] = "minecraft:snow"
    save_before(Path(out) / "area7_before.npz", table, names, before)
    print("area7 chunks", len(picked), {b: sum(1 for p in picked if p[1] == b) for b in ("minecraft:stony_peaks", "minecraft:meadow")},
          "snow layers", len(snow_edits))
    run_cmds(chunk_cmds(picked, y1=104), out, "area7", dry)
    if snow_edits:
        pdir = Path(out).parent / "biome_blocks"
        reskin.save_plan(pdir, "area7_snow", snow_edits, snow_before, {"cells": len(snow_edits)})
        _place_plan(pdir, "area7_snow", "b7", dry)


def _place_plan(pdir, key, tag, dry):
    """place a saved {cell: state} plan as pieces (reskin.apply_live on a one-file plan dir)"""
    sub = Path(pdir) / key
    sub.mkdir(parents=True, exist_ok=True)
    for ext in ("npz", "json"):
        src = Path(pdir) / f"{key}.{ext}"
        dst = sub / f"r.{key}.{ext}"
        if src.is_file():
            dst.write_bytes(src.read_bytes())
    reskin.apply_live(sub, tag, dry, 0)


GREEN = {"minecraft:plains", "minecraft:forest", "minecraft:meadow", "minecraft:flower_forest", "minecraft:birch_forest",
         "minecraft:sunflower_plains", "minecraft:taiga", "minecraft:dark_forest"}


def area3(fresh, out, dry):
    box = AREAS["area3"]
    table, names = chunk_table(box, fresh)
    _, mask_at = maskmod.load()
    sand = {i for i, n in enumerate(names.names) if tlib.short(n) == "sand"}
    edits, before = {}, {}
    x1, z1, x2, z2 = box
    wet = {}
    for k, c in table.items():
        wet[k] = c["wet"]
    for k, c in table.items():
        zz, xx = np.nonzero(np.isin(c["top"], list(sand)) & (c["h"] > -999))
        for z, x in zip(zz, xx):
            X, Z = k[0] * 16 + x, k[1] * 16 + z
            if not (x1 <= X <= x2 and z1 <= Z <= z2):
                continue
            if int(mask_at(X, Z)) & maskmod.HARD:
                continue
            gy = int(max(0, min(95, (int(c["h"][z, x]) - tlib.YMIN) // 4)))
            if names.names[int(c["biomes"][gy, z // 4, x // 4])] not in GREEN:
                continue          # sand under a desert (Coleus) or beach biome stays sand
            near = False
            for dk in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                n = (k[0] + dk[0], k[1] + dk[1])
                if n in wet:
                    nz, nx = np.nonzero(wet[n])
                    if nz.size and (np.hypot(n[0] * 16 + nx - X, n[1] * 16 + nz - Z) < 8).any():
                        near = True
                        break
            if near:
                continue
            y = int(c["h"][z, x])
            edits[(X, y, Z)] = "minecraft:grass_block"
            before[(X, y, Z)] = names.names[int(c["top"][z, x])]
    print("area3 sand tops -> grass:", len(edits))
    pdir = Path(out).parent / "biome_blocks"
    reskin.save_plan(pdir, "area3_sand", edits, before, {"cells": len(edits)})
    _place_plan(pdir, "area3_sand", "b3", dry)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("area", choices=sorted(AREAS))
    ap.add_argument("fresh")
    ap.add_argument("--out", default=str(tlib.ROOT / "world" / "build" / "terrain" / "biomes"))
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-fetch", action="store_true")
    a = ap.parse_args(argv)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if not a.no_fetch:
        fetch(AREAS[a.area], a.fresh)
    globals()[a.area](a.fresh, a.out, a.dry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
