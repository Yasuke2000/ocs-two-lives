"""Phase 1 of the terrain plan: the slope-based rock re-skin of steep columns (world/build/TERRAIN_STUDY.md 5(a), 8).
No shape change: solid blocks are swapped for other solid blocks, and plants standing on a block that loses its
grass are removed. Materials by slope, as the old map did:

  face   a column at least 5 above its lowest neighbour: every exposed cell of the face (from the top down to the
         lowest neighbour's height, at most DMAX) that is soil (grass, dirt, coarse dirt, podzol, rooted dirt, moss,
         mycelium) or plain rock (stone, andesite, diorite, granite, tuff, deepslate, calcite) becomes a rock bed:
         stone, andesite, tuff, gray terracotta or deepslate in horizontal beds about 4 blocks thick, the bed chosen
         by a hash of (y + a slow 3-block warp), weighted by height, with a 12% speckle. Horizontal beds read as
         strata from afar instead of the vertical grass/dirt/stone bars of every column cap (study 3.1).
  slope  3 or 4 above the lowest neighbour: the top becomes scree (gravel only on a solid cell, coarse dirt,
         andesite, stone, tuff), the cells below it rock beds.
  foot   at most 2 above its lowest neighbour but with a neighbour 8 or more higher: the top becomes scree (60%).
  top    everything else keeps its grass.
Ores, sand, snow blocks, clay, terracotta, built blocks and every cell of a protected pixel (tools/terrain/mask.py)
are never touched; columns under or next to water and columns with a tree trunk on them are skipped.

    python tools/terrain/reskin.py plan  <region.mca>... --halo <dir of neighbour .mca> --out <plan dir> [--box x1 z1 x2 z2]
    python tools/terrain/reskin.py local <plan dir> [--dry]      # local own-world server, through the build bridge
    python tools/terrain/reskin.py live  <plan dir> --tag <tag> [--dry] [--limit N]   # live server, structure pieces

The live path writes every piece twice under <plan dir>/pieces/: <name>.nbt (the new blocks) and <name>_before.nbt
(the old blocks of the same cells, the undo), one piece per chunk-aligned 128 x 128 area and at most MAX_CELLS cells,
uploads both to generated/ttlterrain/structures/ and places the new one with `place template` (forceloading its box
first), PAUSE seconds apart. Undo a piece: `place template ttlterrain:<name>_before` at the same corner.
A region is planned once: re-planning after placing would capture the changed blocks as "before".
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import scan  # noqa: E402
from mask import HARD  # noqa: E402

DMAX = 64
MAX_CELLS = 32768
PAUSE = 2.0
TILE = 48
FACE, SLOPE, FOOT_RISE = 5, 3, 8
SOIL = {"grass_block", "dirt", "coarse_dirt", "podzol", "rooted_dirt", "mycelium", "moss_block"}
ROCK = {"stone", "andesite", "diorite", "granite", "tuff", "deepslate", "calcite"}
REPLACEABLE = SOIL | ROCK
TRUNK = ("_log", "_wood", "_stem", "mushroom_block", "hyphae")
BEDS = {  # weights per height band: low (< 90), mid (90..170), high (> 170)
    "low": [("minecraft:stone", 35), ("minecraft:andesite", 20), ("minecraft:tuff", 15),
            ("minecraft:deepslate", 20), ("minecraft:gray_terracotta", 10)],
    "mid": [("minecraft:stone", 30), ("minecraft:andesite", 20), ("minecraft:tuff", 15),
            ("minecraft:gray_terracotta", 25), ("minecraft:deepslate", 10)],
    "high": [("minecraft:stone", 40), ("minecraft:andesite", 25), ("minecraft:gray_terracotta", 15),
             ("minecraft:tuff", 10), ("minecraft:deepslate", 10)],
}
SCREE = [("minecraft:gravel", 30), ("minecraft:coarse_dirt", 25), ("minecraft:andesite", 20), ("minecraft:stone", 15),
         ("minecraft:tuff", 10)]
SPECKLE = [("minecraft:stone", 1), ("minecraft:andesite", 1)]


M64 = 0xFFFFFFFFFFFFFFFF


def _h(*ints):
    """deterministic hash of integers -> float in [0, 1) (FNV-1a style, pure Python)"""
    v = 1469598103934665603
    for k in ints:
        v = ((v ^ (int(k) & 0xFFFFFFFF)) * 1099511628211) & M64
        v ^= v >> 29
    v ^= v >> 30                                   # splitmix64 finaliser
    v = (v * 0xBF58476D1CE4E5B9) & M64
    v ^= v >> 27
    v = (v * 0x94D049BB133111EB) & M64
    v ^= v >> 31
    return (v >> 11) / float(1 << 53)


def _vnoise(x, z, scale, seed):
    """smooth value noise in [-1, 1] at one point"""
    fx, fz = x / scale, z / scale
    ix, iz = math.floor(fx), math.floor(fz)
    tx, tz = fx - ix, fz - iz
    tx, tz = tx * tx * (3 - 2 * tx), tz * tz * (3 - 2 * tz)
    v00, v10 = _h(ix, iz, seed), _h(ix + 1, iz, seed)
    v01, v11 = _h(ix, iz + 1, seed), _h(ix + 1, iz + 1, seed)
    return (v00 * (1 - tx) * (1 - tz) + v10 * tx * (1 - tz) + v01 * (1 - tx) * tz + v11 * tx * tz) * 2 - 1


def _pick(weights, u):
    tot = sum(w for _, w in weights)
    acc = 0.0
    for name, w in weights:
        acc += w / tot
        if u < acc:
            return name
    return weights[-1][0]


def bed(x, y, z):
    """rock bed material of one face cell"""
    warp = 3.0 * _vnoise(x, z, 48.0, 11) + 1.5 * _vnoise(x, z, 17.0, 12)
    k = int(math.floor((y + float(warp)) / 4.0))
    band = "low" if y < 90 else ("mid" if y <= 170 else "high")
    if _h(x, y, z, 99) < 0.12:
        return _pick(SPECKLE, _h(x, y, z, 98))
    return _pick(BEDS[band], _h(k, 7, band == "mid", band == "high"))


def scree(x, y, z, below_solid):
    m = _pick(SCREE, _h(x, y, z, 5))
    if m == "minecraft:gravel" and not below_solid:
        m = "minecraft:coarse_dirt"
    return m


def plan_region(r, names, H, mask_at, box=None, foot_rise=FOOT_RISE, foot_share=0.6):
    """r = tlib.read_region(..., depth=DMAX, with_props=True); H = heights with a one-block halo [514, 514].
    -> (edits {(x, y, z): new state}, before {(x, y, z): old state}, stats)"""
    rx, rz = r["rx"], r["rz"]
    step, drop, rise = scan.step_maps(H)
    me = H[1:-1, 1:-1]
    wetp = np.pad(r["wet"], 1, mode="edge")
    wet_near = r["wet"] | wetp[:-2, 1:-1] | wetp[2:, 1:-1] | wetp[1:-1, :-2] | wetp[1:-1, 2:]
    nm = names.names
    short = [tlib.short(n) for n in nm]
    cls = [tlib.classify(n) for n in nm]
    zz, xx = np.nonzero((me > -999) & ~wet_near & ((drop >= SLOPE) | (rise >= foot_rise)))
    X, Z = xx + rx * 512, zz + rz * 512
    keep = (mask_at(X, Z) & HARD) == 0
    if box:
        keep &= (X >= box[0]) & (X <= box[2]) & (Z >= box[1]) & (Z <= box[3])
    zz, xx, X, Z = zz[keep], xx[keep], X[keep], Z[keep]
    edits, before = {}, {}
    st = {"face_columns": 0, "slope_columns": 0, "foot_columns": 0, "skipped_trunk": 0, "plants_removed": 0,
          "grass_tops_replaced": 0}
    for z, x, wx, wz in zip(zz, xx, X, Z):
        h = int(me[z, x])
        dr, ri = int(drop[z, x]), int(rise[z, x])
        a1 = short[r["above1"][z, x]]
        if any(t in a1 for t in TRUNK):
            st["skipped_trunk"] += 1
            continue
        stack = r["stack"][z, x]
        top_s = short[stack[0]]
        if dr >= FACE:
            kind, depth = "face", min(dr, DMAX)
        elif dr >= SLOPE:
            kind, depth = "slope", dr
        elif ri >= foot_rise and top_s in SOIL and _h(wx, wz, 3) < foot_share:
            kind, depth = "foot", 1
        else:
            continue
        changed_top = False
        for d in range(depth):
            sid = int(stack[d])
            s = short[sid]
            if s not in REPLACEABLE:
                if cls[sid] != tlib.GROUND:
                    break          # an overhang or a cave: the face ends here
                continue
            y = h - d
            if d == 0 and kind in ("slope", "foot"):
                new = scree(wx, y, wz, cls[int(stack[1])] == tlib.GROUND)
            else:
                new = bed(wx, y, wz)
            if new == "minecraft:" + s:
                continue
            edits[(int(wx), y, int(wz))] = new
            before[(int(wx), y, int(wz))] = nm[sid]
            if d == 0:
                changed_top = True
                st["grass_tops_replaced"] += s == "grass_block"
        st[kind + "_columns"] += 1
        if changed_top and cls[r["above1"][z, x]] == tlib.PLANT and a1 != "snow" and "leaves" not in a1:
            edits[(int(wx), h + 1, int(wz))] = "minecraft:air"
            before[(int(wx), h + 1, int(wz))] = nm[r["above1"][z, x]]
            st["plants_removed"] += 1
            if a1 in tlib.DOUBLE_PLANTS:
                edits[(int(wx), h + 2, int(wz))] = "minecraft:air"
                before[(int(wx), h + 2, int(wz))] = nm[r["above2"][z, x]]
    st["cells"] = len(edits)
    return edits, before, st


def tiles_of(edits):
    t = {}
    for (x, y, z), s in edits.items():
        t.setdefault((x // TILE, z // TILE), {})[(x, y, z)] = s
    return t


def save_plan(out, region_key, edits, before, st):
    out.mkdir(parents=True, exist_ok=True)
    keys = sorted(edits)
    pal = sorted(set(edits.values()) | set(before.values()))
    pi = {p: i for i, p in enumerate(pal)}
    arr = np.array([(x, y, z, pi[edits[(x, y, z)]], pi[before[(x, y, z)]]) for x, y, z in keys], np.int32).reshape(-1, 5)
    np.savez_compressed(out / f"{region_key}.npz", cells=arr, palette=np.array(pal))
    (out / f"{region_key}.json").write_text(json.dumps(st, indent=1) + "\n", encoding="utf-8", newline="\n")


def load_plan(path):
    d = np.load(path)
    pal = [str(p) for p in d["palette"]]
    new, old = {}, {}
    for x, y, z, a, b in d["cells"]:
        new[(int(x), int(y), int(z))] = pal[a]
        old[(int(x), int(y), int(z))] = pal[b]
    return new, old


# ---------------------------------------------------------------- appliers
def structure(cells, name):
    """{(x, y, z): state} -> (origin, structure dict) with only these cells (all others untouched when placed)"""
    sys.path.insert(0, str(tlib.ROOT / "tools"))
    from blueprint import Blueprint
    xs, ys, zs = zip(*cells)
    o = (min(xs), min(ys), min(zs))
    size = (max(xs) - o[0] + 1, max(ys) - o[1] + 1, max(zs) - o[2] + 1)
    bp = Blueprint(name, size)
    for (x, y, z), s in cells.items():
        bp.blocks[(x - o[0], y - o[1], z - o[2])] = s
    return o, bp.to_structure()


PIECE = 128     # live pieces: chunk-aligned 128 x 128 areas (64 chunks to forceload), split at MAX_CELLS


def pieces(edits, before, prefix):
    """split by PIECE x PIECE area, then into <= MAX_CELLS cells -> [(name, new cells, old cells)]"""
    groups = {}
    for k in edits:
        groups.setdefault((k[0] // PIECE, k[2] // PIECE), []).append(k)
    out = []
    for (tx, tz), keys in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        keys.sort(key=lambda p: (p[1], p[2], p[0]))
        for n, i in enumerate(range(0, len(keys), MAX_CELLS)):
            part = keys[i:i + MAX_CELLS]
            name = f"{prefix}_{tx}_{tz}_{n}".replace("-", "m")
            out.append((name, {k: edits[k] for k in part}, {k: before[k] for k in part}))
    return out


def apply_local(plan_dir, dry):
    sys.path.insert(0, str(tlib.ROOT / "tools" / "forge"))
    import os
    os.environ.setdefault("TTL_LOCAL_DIR", "C:/ttl/own-world")
    import client
    b = client.Bridge(timeout=900)
    state_f = Path(plan_dir) / "local_state.json"
    state = json.loads(state_f.read_text()) if state_f.is_file() else {"jobs": {}}
    for f in sorted(Path(plan_dir).glob("r.*.npz")):
        new, old = load_plan(f)
        for (tx, tz), cells in sorted(tiles_of(new).items()):
            key = f"{f.stem}:{tx},{tz}"
            if key in state["jobs"]:
                continue
            xs, ys, zs = zip(*cells)
            ox, oy, oz = min(xs), min(ys), min(zs)
            w, hh, l = max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1
            pal, idx = [], {}
            arr = np.full((hh, l, w), -1, np.int32)
            for (x, y, z), s in cells.items():
                if s not in idx:
                    idx[s] = len(pal)
                    pal.append(s)
                arr[y - oy, z - oz, x - ox] = idx[s]
            flat = arr.ravel()
            starts = np.concatenate([[0], np.flatnonzero(np.diff(flat)) + 1])
            lens = np.diff(np.concatenate([starts, [len(flat)]]))
            job = {"dim": "minecraft:overworld", "origin": [ox, oy, oz], "size": [w, hh, l], "palette": pal,
                   "rle": [[int(a), int(flat[s])] for a, s in zip(lens, starts)], "dry_run": bool(dry),
                   "label": f"terrain phase1 reskin {key}", "updates": "quiet", "fix_shapes": False}
            res = b.post("jobs", job)
            if dry:
                print(key, {k: res.get(k) for k in ("cells", "cells_changed", "zone", "refused", "error")})
                return
            state["jobs"][key] = {"id": res.get("id"), "cells": len(cells), "origin": [ox, oy, oz], "size": [w, hh, l]}
            state_f.write_text(json.dumps(state, indent=0), encoding="utf-8", newline="\n")
            while b.get("health").get("queued_jobs", 0) > 4:
                time.sleep(0.5)
    print("local jobs:", len(state["jobs"]))


def _upload(paths):
    """upload structure files to generated/ttlterrain/structures in one tar stream"""
    import io
    import tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for p in paths:
            tf.add(p, arcname=p.name)
    buf.seek(0)
    d = "/data/world-ttl/generated/ttlterrain/structures"
    r = tlib.kube(["exec", "-i", "deploy/mc", "--", "sh", "-c", f"mkdir -p {d} && tar xf - -C {d}"],
                  input=buf.read(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"upload: {r.stderr[:300]}")


def apply_live(plan_dir, tag, dry, limit, regions=None, pause=PAUSE, gate=None):
    """gate: called before every piece (sculpt.wait_empty: hold while somebody is online)"""
    sys.path.insert(0, str(tlib.ROOT / "tools"))
    import nbt as nbtw
    plan_dir = Path(plan_dir)
    pdir = plan_dir / "pieces"
    pdir.mkdir(exist_ok=True)
    state_f = plan_dir / "live_state.json"
    state = json.loads(state_f.read_text()) if state_f.is_file() else {"pieces": {}}
    done = 0
    for f in sorted(plan_dir.glob("r.*.npz")):
        if regions and f.stem not in regions:
            continue
        new, old = load_plan(f)
        todo = []
        for name, cells, olds in pieces(new, old, f"{tag}_{f.stem.replace('.', '_')}"):
            if state["pieces"].get(name, {}).get("placed"):
                continue
            o, s_new = structure(cells, name)
            o2, s_old = structure(olds, name + "_before")
            assert o == o2
            nbtw.write_gzip(pdir / f"{name}.nbt", s_new)
            nbtw.write_gzip(pdir / f"{name}_before.nbt", s_old)
            rec = {"origin": list(o), "size": s_new["size"], "cells": len(cells), "region": f.stem,
                   "sha256": hashlib.sha256((pdir / f"{name}.nbt").read_bytes()).hexdigest()[:16]}
            state["pieces"][name] = rec
            todo.append(name)
        if dry:
            print("dry", f.stem, len(todo), "pieces", sum(state["pieces"][n]["cells"] for n in todo), "cells")
            continue
        if todo:   # the new pieces and their undo pieces: `place template ttlterrain:<name>_before` restores one
            _upload([pdir / f"{n}.nbt" for n in todo] + [pdir / f"{n}_before.nbt" for n in todo])
        for name in todo:
            if gate:
                gate()
            rec = state["pieces"][name]
            o, size = rec["origin"], rec["size"]
            x1, z1, x2, z2 = o[0], o[2], o[0] + size[0] - 1, o[2] + size[2] - 1
            fl = tlib.rcon(f"execute in minecraft:overworld run forceload add {x1} {z1} {x2} {z2}")
            time.sleep(1.0)
            out = tlib.rcon(f"execute in minecraft:overworld run place template ttlterrain:{name} {o[0]} {o[1]} {o[2]}")
            tlib.rcon(f"execute in minecraft:overworld run forceload remove {x1} {z1} {x2} {z2}")
            rec["placed"] = "loaded template" in out.lower() or "placed" in out.lower()
            rec["answer"] = out.strip()[:160]
            rec["time"] = time.strftime("%d/%m/%Y %H:%M:%S")
            state_f.write_text(json.dumps(state, indent=0), encoding="utf-8", newline="\n")
            print(name, rec["cells"], rec["answer"], flush=True)
            if not rec["placed"]:
                raise RuntimeError(f"place {name} failed: {out.strip()[:200]} (forceload: {fl.strip()[:120]})")
            done += 1
            time.sleep(pause)
            if limit and done >= limit:
                break
        if limit and done >= limit:
            break
    state_f.write_text(json.dumps(state, indent=0), encoding="utf-8", newline="\n")
    return state


def cmd_plan(a):
    from mask import load as load_mask
    _, mask_at = load_mask(a.mask)
    out = Path(a.out)
    names = tlib.Names()
    files = [Path(p) for p in a.regions]
    heights = {}
    halo_files = sorted(Path(a.halo).glob("r.*.mca")) if a.halo else []
    for f in set(files) | set(halo_files):
        rx, rz = tlib.region_xz(f)
        if f in files or any(abs(rx - tlib.region_xz(g)[0]) <= 1 and abs(rz - tlib.region_xz(g)[1]) <= 1 for g in files):
            heights[(rx, rz)] = None
    for (rx, rz) in list(heights):
        src = next((f for f in list(files) + halo_files if tlib.region_xz(f) == (rx, rz)), None)
        heights[(rx, rz)] = tlib.read_region(src, tlib.Names())["h"]
    halo = scan.mosaic_heights(heights)
    total = {}
    for f in files:
        rx, rz = tlib.region_xz(f)
        r = tlib.read_region(f, names, depth=DMAX, with_props=True)
        edits, before, st = plan_region(r, names, halo(rx, rz), mask_at, a.box, a.foot_rise, a.foot_share)
        save_plan(out, f"r.{rx}.{rz}", edits, before, st)
        print(f"r.{rx}.{rz}", json.dumps(st), flush=True)
        for k, v in st.items():
            total[k] = total.get(k, 0) + v
    print("total", json.dumps(total))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("regions", nargs="+")
    p.add_argument("--halo")
    p.add_argument("--out", required=True)
    p.add_argument("--mask")
    p.add_argument("--box", nargs=4, type=int)
    p.add_argument("--foot-rise", type=int, default=FOOT_RISE, help="scree at the foot of walls this high")
    p.add_argument("--foot-share", type=float, default=0.6, help="share of the foot columns that get scree")
    p = sub.add_parser("local")
    p.add_argument("plan")
    p.add_argument("--dry", action="store_true")
    p = sub.add_parser("live")
    p.add_argument("plan")
    p.add_argument("--tag", required=True)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--region", action="append")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        cmd_plan(a)
    elif a.cmd == "local":
        apply_local(a.plan, a.dry)
    else:
        apply_live(a.plan, a.tag, a.dry, a.limit, a.region)
    return 0


if __name__ == "__main__":
    sys.exit(main())
