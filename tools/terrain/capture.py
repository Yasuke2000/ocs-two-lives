"""Re-capture the live terrain into the design rasters' frame after a terrain job (TERRAIN_STUDY.md section 6; phase 2):
per design pixel (4 x 4 blocks) the mean first-air height of the live columns, for every pixel a plan changed (plus a
2-pixel margin), or for whole boxes. Writes world/build/terrain/captures/<name>.png (16-bit grey crop in height.png's
encoding round((H + 64) * 16), 0 = not captured) and <name>.json (crop origin, what it covers). The source_sync package
world/build/programs/source_sync/terrain_phase23.py writes them into height.png with a 20-block feather.

    python tools/terrain/capture.py <name> --src <dir of .mca> (--plan <plan dir>... | --box x1 z1 x2 z2 ...) [--water]

--water also writes <name>_water.png for a job that changed a lake: per pixel of the capture 1 = dry, else level + 64 (level =
first air over the still water, water.png's encoding), 0 = not captured.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402

OUT = tlib.ROOT / "world" / "build" / "terrain" / "captures"


def changed_pixels(plans):
    px = set()
    for p in plans:
        for f in sorted(Path(p).glob("r.*.npz")):
            c = np.load(f)["cells"]
            j, i = tlib.px_of(c[:, 0], c[:, 2])
            px |= set(zip(j.tolist(), i.tolist()))
    return px


def surface_level(path):
    """[z, x] of a region: y of the first air over still water that lies open to the sky, -999 where there is none"""
    names = tlib.Names()
    rx, rz = tlib.region_xz(path)
    out = np.full((512, 512), -999, np.int32)
    for c in tlib.iter_chunks(path):
        vol = tlib.chunk_volume(c, names, with_props=True)
        if vol is None:
            continue
        cls = names.lut(tlib.classify, np.int8)[vol]
        still = names.lut(lambda s: s in ("minecraft:water", "minecraft:water[level=0]"), bool)[vol]
        open_ = np.isin(cls, (tlib.AIR, tlib.PLANT))
        top = tlib.NY - 1 - np.argmax(~open_[::-1], axis=0)
        zz, xx = np.meshgrid(np.arange(16), np.arange(16), indexing="ij")
        z, x = (c["zPos"] - rz * 32) * 16, (c["xPos"] - rx * 32) * 16
        out[z:z + 16, x:x + 16] = np.where(still[top, zz, xx], top + tlib.YMIN + 1, -999)
    return out


def capture(name, src, plans=(), boxes=(), margin=2, water=False):
    want = changed_pixels(plans)
    for x1, z1, x2, z2 in boxes:
        j1, i1 = tlib.px_of(x1, z1)
        j2, i2 = tlib.px_of(x2, z2)
        want |= {(j, i) for j in range(int(j1), int(j2) + 1) for i in range(int(i1), int(i2) + 1)}
    if not want:
        raise SystemExit("nothing to capture")
    J = np.array([p[0] for p in want])
    I = np.array([p[1] for p in want])
    j0, i0 = int(J.min()) - margin, int(I.min()) - margin
    sel = np.zeros((int(J.max()) - j0 + 1 + margin, int(I.max()) - i0 + 1 + margin), bool)
    sel[J - j0, I - i0] = True
    if margin:
        from sculpt import minmax_filter
        sel = minmax_filter(sel.astype(np.uint8), margin, np.max) > 0
    out = np.zeros(sel.shape, np.uint16)
    x0, z0 = tlib.X0 + i0 * tlib.PX, tlib.Z0 + j0 * tlib.PX
    wet = np.zeros(sel.shape, np.uint16)
    names = tlib.Names()
    regs = {(x // 512, z // 512) for z in range(z0, z0 + sel.shape[0] * 4, 128) for x in range(x0, x0 + sel.shape[1] * 4, 128)}
    regs |= {((x0 + sel.shape[1] * 4 - 1) // 512, (z0 + sel.shape[0] * 4 - 1) // 512)}
    n = 0
    for rx, rz in sorted(regs):
        f = Path(src) / f"r.{rx}.{rz}.mca"
        if not f.is_file():
            continue
        r = tlib.read_region(f, names)
        h = r["h"].astype(np.float64) + 1                    # first air
        h[r["h"] <= -999] = np.nan
        blk = h.reshape(128, 4, 128, 4)
        mean = np.nanmean(blk, axis=(1, 3))
        rj0, ri0 = tlib.px_of(rx * 512, rz * 512)
        if water:
            level = surface_level(f)
        for a in range(128):
            jj = int(rj0) + a - j0
            if not (0 <= jj < sel.shape[0]):
                continue
            for b in range(128):
                ii = int(ri0) + b - i0
                if 0 <= ii < sel.shape[1] and sel[jj, ii] and np.isfinite(mean[a, b]):
                    out[jj, ii] = int(round((mean[a, b] + 64) * 16))
                    n += 1
                    if water:
                        lv = level[a * 4:a * 4 + 4, b * 4:b * 4 + 4]
                        lv = lv[lv > -999]
                        wet[jj, ii] = int(np.median(lv)) + 64 if lv.size >= 8 else 1
    OUT.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    Image.fromarray(out).save(OUT / f"{name}.png")
    if water:
        Image.fromarray(wet).save(OUT / f"{name}_water.png")
    meta = {"name": name, "j0": j0, "i0": i0, "shape": list(out.shape), "pixels": n, "plans": [Path(p).name for p in plans],
            "boxes": [list(b) for b in boxes], "water": water, "encoding": "round((H + 64) * 16), H = first air; 0 = not captured"}
    (OUT / f"{name}.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name")
    ap.add_argument("--src", required=True)
    ap.add_argument("--plan", action="append", default=[])
    ap.add_argument("--box", nargs=4, type=int, action="append", default=[])
    ap.add_argument("--water", action="store_true", help="capture the lake levels too")
    a = ap.parse_args(argv)
    print(json.dumps(capture(a.name, a.src, a.plan, a.box, water=a.water)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
