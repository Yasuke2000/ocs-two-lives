#!/usr/bin/env python3
"""Civic templates for construction sites (CL2, world/build/ECONOMY_POLITICS_DESIGN.md §6.4.2): blueprints -> layers + bill
of materials. Stdlib only.

Reads blueprints/civic/<name>.py (SIZE, build(bp), optional FROM = the blueprint of the level below; see blueprints/civic/
_civic.py) and writes:
  pack/kubejs/data/ttl/structure/civic/<name>.nbt   the whole building as a vanilla structure (`/place template
                                                    ttl:civic/<name>`; shareable as a Create schematic for hand-builders)
  pack/kubejs/server_scripts/ttl/generated/civic.js `TtlCivic` for settle/site.js (also rendered by tools/gen_data.py, so
                                                    `gen_data.py --check` keeps it fresh)
TtlCivic = {templates: {<name>: {size, from, layers: [[[x, y, z, state], ...], ...], need: [{item: n}, ...], bom: {item: n},
blocks}}}: one layer per y that has something to place, bottom-up; for an upgrade only the cells that differ from FROM (a
cell FROM fills and the new level leaves empty is set to air). In a layer, plain blocks come first and the blocks that hang
on others (doors, beds, torches, ladders, lanterns, panes, pressure plates) last, a bed's foot right before its head, so a
setblock's neighbour updates never pop half a bed or door.

The bill of materials folds blocks into the items a player brings (counted in half items, rounded up per layer group so the
layer needs add up to the total): a slab is half its full block (oak_slab -> 0.5 oak_planks), a stair one full block, a
double slab one full block; the head of a bed and the upper half of a door are not counted (the item places both); a wall
torch is a torch; `*_wood` folds to its log; properties are dropped (oak_log[axis=x] -> oak_log). need[i] is what layer i
takes from the Site Chest.
Usage: civic_bom.py            write the structures and civic.js
       civic_bom.py --check    exit 1 when one is out of date (tools/validate.py)
       civic_bom.py --bom      print each template's bill of materials
"""
import importlib.util
import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from blueprint import AIR, Blueprint, parse_state  # noqa: E402
import nbt  # noqa: E402

CIVIC = ROOT / "blueprints" / "civic"
STRUCTURES = ROOT / "pack" / "kubejs" / "data" / "ttl" / "structure" / "civic"
TARGET = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "generated" / "civic.js"

WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry")
# Slab and stair stems -> the full block they are cut from (only what the templates use; an unknown stem fails loudly).
BASE = {**{w: f"minecraft:{w}_planks" for w in WOODS},
        "stone_brick": "minecraft:stone_bricks", "mossy_stone_brick": "minecraft:mossy_stone_bricks", "brick": "minecraft:bricks",
        "cobblestone": "minecraft:cobblestone", "stone": "minecraft:stone", "smooth_stone": "minecraft:smooth_stone",
        "sandstone": "minecraft:sandstone", "deepslate_brick": "minecraft:deepslate_bricks", "mud_brick": "minecraft:mud_bricks"}
HANGING = ("_door", "_bed", "torch", "ladder", "lantern", "_pane", "pressure_plate", "_carpet", "_button", "_sign")


def names() -> list[str]:
    return sorted(p.stem for p in CIVIC.glob("*.py") if not p.stem.startswith("_"))


def module(name: str):
    if str(CIVIC) not in sys.path:
        sys.path.insert(0, str(CIVIC))
    path = CIVIC / f"{name}.py"
    if not path.is_file():
        raise SystemExit(f"civic_bom: no blueprint blueprints/civic/{name}.py")
    spec = importlib.util.spec_from_file_location(f"civic_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def blueprint(name: str) -> tuple[Blueprint, str | None]:
    mod = module(name)
    bp = Blueprint(name, mod.SIZE)
    mod.build(bp)
    return bp, getattr(mod, "FROM", None)


def fold(state: str) -> tuple[str, int] | None:
    """A block state -> (item, halves) it costs, or None when it costs nothing."""
    name, props = parse_state(state)
    if name in (AIR, "minecraft:cave_air"):
        return None
    if name.endswith("_bed") and props.get("part") == "head":
        return None
    if name.endswith("_door") and props.get("half") == "upper":
        return None
    if name == "minecraft:wall_torch":
        return "minecraft:torch", 2
    for suffix, halves in (("_slab", 1), ("_stairs", 2)):
        if name.endswith(suffix):
            stem = name.split(":", 1)[1][: -len(suffix)]
            if stem not in BASE:
                raise SystemExit(f"civic_bom: no full block known for {name} (add {stem!r} to BASE)")
            return BASE[stem], 2 if suffix == "_slab" and props.get("type") == "double" else halves
    if name.endswith("_wood"):
        return name[: -len("_wood")] + "_log", 2
    return name, 2


def order(cells: list) -> list:
    """Plain blocks first, hanging ones last; a bed's foot right before its head."""
    def key(c):
        x, y, z, s = c
        name, props = parse_state(s)
        hang = any(h in name for h in HANGING)
        if name.endswith("_bed"):
            # the pair: the foot's position and then 0 (foot) / 1 (head)
            dx, dz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[props.get("facing", "north")]
            fx, fz = (x - dx, z - dz) if props.get("part") == "head" else (x, z)
            return (2, fz, fx, 1 if props.get("part") == "head" else 0)
        return (1 if hang else 0, z, x, 0)
    return sorted(cells, key=key)


def template(name: str) -> dict:
    bp, base_name = blueprint(name)
    cells = dict(bp.blocks)
    if base_name:
        base, _ = blueprint(base_name)
        diff = {}
        for pos in set(cells) | set(base.blocks):
            new = cells.get(pos, AIR)
            old = base.blocks.get(pos, AIR)
            if new != old:
                diff[pos] = new
        cells = diff
    by_y: dict[int, list] = {}
    for (x, y, z), s in cells.items():
        by_y.setdefault(y, []).append([x, y, z, s])
    layers = [order(by_y[y]) for y in sorted(by_y)]
    cum: dict[str, int] = {}
    need = []
    for layer in layers:
        before = {k: math.ceil(v / 2) for k, v in cum.items()}
        for c in layer:
            f = fold(c[3])
            if f:
                cum[f[0]] = cum.get(f[0], 0) + f[1]
        row = {}
        for k, v in cum.items():
            n = math.ceil(v / 2) - before.get(k, 0)
            if n > 0:
                row[k] = n
        need.append(dict(sorted(row.items())))
    bom = {k: math.ceil(v / 2) for k, v in sorted(cum.items())}
    return {"size": list(bp.size), "from": base_name or "", "layers": layers, "need": need, "bom": bom,
            "blocks": sum(len(l) for l in layers)}


def render_js() -> str:
    data = {"templates": {n: template(n) for n in names()}}
    body = json.dumps(data, separators=(",", ":"), sort_keys=True)
    return ("// priority: 200\n"
            "// GENERATED by tools/civic_bom.py (also via tools/gen_data.py) from blueprints/civic/*.py. Do not edit.\n"
            f"const TtlCivic = {body}\n")


def main() -> None:
    check = "--check" in sys.argv
    if "--bom" in sys.argv:
        for n in names():
            t = template(n)
            print(f"{n} ({t['blocks']} blocks, {len(t['layers'])} layers{', from ' + t['from'] if t['from'] else ''}): "
                  + ", ".join(f"{v} {k.split(':', 1)[1]}" for k, v in t["bom"].items()))
        return
    stale = []
    js = render_js()
    if check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != js:
            stale.append(str(TARGET.relative_to(ROOT)))
    else:
        TARGET.write_text(js, encoding="utf-8", newline="\n")
    for n in names():
        bp, _ = blueprint(n)
        out = STRUCTURES / f"{n}.nbt"
        if check:
            with tempfile.TemporaryDirectory() as tmp:
                fresh = Path(tmp) / "x.nbt"
                nbt.write_gzip(fresh, bp.to_structure())
                if not out.is_file() or out.read_bytes() != fresh.read_bytes():
                    stale.append(str(out.relative_to(ROOT)))
            continue
        STRUCTURES.mkdir(parents=True, exist_ok=True)
        nbt.write_gzip(out, bp.to_structure())
        print(f"{n}: {len(bp.blocks)} blocks, size {bp.size} -> {out.relative_to(ROOT)}")
    if stale:
        print("FAIL civic templates out of date: " + ", ".join(stale) + " (run python tools/civic_bom.py)")
        sys.exit(1)


if __name__ == "__main__":
    main()
