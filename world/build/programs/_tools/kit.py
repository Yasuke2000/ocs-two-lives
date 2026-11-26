"""Shared op generators for the Western Nations builds (own code; no external templates)."""
import json, random, math
from pathlib import Path

class P:
    def __init__(self, name, size, palette=None):
        self.name, self.size, self.ops, self.palette = name, list(size), [], dict(palette or {})
    def op(self, **kw):
        self.ops.append(kw); return self
    def fill(self, a, b, block): return self.op(op="fill", **{"from": list(a), "to": list(b)}, block=block)
    def clear(self, a, b): return self.op(op="clear", **{"from": list(a), "to": list(b)})
    def set(self, at, block): return self.op(op="set", at=list(at), block=block)
    def walls(self, a, b, block): return self.op(op="walls", **{"from": list(a), "to": list(b)}, block=block)
    def line(self, a, b, block): return self.op(op="line", **{"from": list(a), "to": list(b)}, block=block)
    def path(self, pts, y, width, block): return self.op(op="path", points=[list(p) for p in pts], y=y, width=width, block=block)
    def cyl(self, c, y1, y2, r, block, hollow=False): return self.op(op="cylinder", center=list(c), y=[y1, y2], radius=r, block=block, hollow=hollow)
    def roof(self, a, b, style, stairs, axis=None, fill=None, ridge=None):
        o = dict(op="roof", style=style, stairs=stairs, **{"from": list(a), "to": list(b)})
        if axis: o["axis"] = axis
        if fill: o["fill"] = fill
        if ridge: o["ridge"] = ridge
        return self.op(**o)
    def windows(self, a, b, block, **kw): return self.op(op="window_grid", **{"from": list(a), "to": list(b)}, block=block, **kw)
    def door(self, at, facing, block, hinge="left"): return self.op(op="door", at=list(at), facing=facing, block=block, hinge=hinge)
    def scatter(self, a, b, block, density, seed=1, on=None):
        o = dict(op="scatter", **{"from": list(a), "to": list(b)}, block=block, density=density, seed=seed)
        if on: o["on"] = on
        return self.op(**o)
    def dump(self, path):
        prog = {"name": self.name, "size": self.size, "palette": self.palette, "ops": self.ops}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(prog, separators=(",", ":")), encoding="utf-8")
        return prog

OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}

def cone(p, cx, cz, y, r, block, steep=2):
    """Stacked discs: a pointed tower cap."""
    rr = r
    while rr > 0.4:
        p.cyl([cx, cz], y, y + steep - 1, rr, block)
        y += steep; rr -= 1
    p.set([round(cx), y, round(cz)], "minecraft:lightning_rod")
    return y

def house(p, x, z, w, d, g, door, rng, styles, found_y=0, floors=2):
    """Timber-framed townhouse. (x,z) min corner, w along x, d along z, g = ground (floor) y. door = side facing the street."""
    st = rng.choice(styles)
    wall, frame, roofs, base = st["wall"], st["frame"], st["roof"], st.get("base", "minecraft:cobblestone")
    H = 4 * floors  # wall height above floor
    x2, z2 = x + w - 1, z + d - 1
    p.fill([x, found_y, z], [x2, g - 1, z2], "minecraft:cobblestone")
    p.fill([x, g, z], [x2, g, z2], base)
    p.fill([x + 1, g, z + 1], [x2 - 1, g, z2 - 1], st.get("floor", "minecraft:spruce_planks"))
    p.clear([x + 1, g + 1, z + 1], [x2 - 1, g + H, z2 - 1])
    p.walls([x, g + 1, z], [x2, g + H, z2], wall)
    p.walls([x, g + 1, z], [x2, g + 1, z2], base)
    for cx, cz in ((x, z), (x2, z), (x, z2), (x2, z2)):
        p.fill([cx, g + 1, cz], [cx, g + H, cz], frame)
    for f in range(1, floors):
        yb = g + 4 * f
        p.line([x, yb, z], [x2, yb, z], f"{frame}[axis=x]".replace("log[axis=x]", "log[axis=x]"))
        p.line([x, yb, z2], [x2, yb, z2], f"{frame}[axis=x]")
        p.line([x, yb, z], [x, yb, z2], f"{frame}[axis=z]")
        p.line([x2, yb, z], [x2, yb, z2], f"{frame}[axis=z]")
        p.fill([x + 1, yb, z + 1], [x2 - 1, yb, z2 - 1], "minecraft:spruce_planks")
    for f in range(floors):
        yb = g + 1 + 4 * f
        p.windows([x, yb, z], [x2, yb + 2, z], "minecraft:glass_pane", spacing=2, bottom=1, height=2, margin=2)
        p.windows([x, yb, z2], [x2, yb + 2, z2], "minecraft:glass_pane", spacing=2, bottom=1, height=2, margin=2)
        p.windows([x, yb, z], [x, yb + 2, z2], "minecraft:glass_pane", spacing=2, bottom=1, height=2, margin=2)
        p.windows([x2, yb, z], [x2, yb + 2, z2], "minecraft:glass_pane", spacing=2, bottom=1, height=2, margin=2)
    # stairs up (ladder) to upper floor in a back corner, hole in the floor
    if floors > 1:
        lx, lz = (x + 1, z2 - 1) if door != "south" else (x + 1, z + 1)
        face = "north" if door != "south" else "south"
        p.clear([lx, g + 4, lz], [lx, g + 4, lz])
        for yy in range(g + 1, g + 5):
            p.set([lx, yy, lz], f"minecraft:ladder[facing={face}]")
    # door
    if door in ("north", "south"):
        dx, dz = x + w // 2, (z if door == "north" else z2)
    else:
        dx, dz = (x if door == "west" else x2), z + d // 2
    p.fill([dx, g + 1, dz], [dx, g + 3, dz], frame) if False else None
    p.door([dx, g + 1, dz], OPP[door], st.get("door", "minecraft:spruce_door"))
    p.set([dx, g + 3, dz], wall)
    ox, oz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[door]
    p.set([dx + ox, g, dz + oz], "minecraft:cobblestone")
    p.clear([dx + ox, g + 1, dz + oz], [dx + ox, g + 2, dz + oz])
    # furniture (ground floor)
    ix, iz = x2 - 1, (z + 1 if door != "north" else z2 - 1)
    p.set([ix, g + 1, iz], "minecraft:barrel[facing=up]")
    p.set([ix - 1, g + 1, iz], "minecraft:crafting_table")
    p.set([x + w // 2, g + 1, z + d // 2], "minecraft:oak_fence")
    p.set([x + w // 2, g + 2, z + d // 2], "minecraft:spruce_pressure_plate")
    p.set([x + w // 2, g + H, z + d // 2], "minecraft:lantern[hanging=true]") if False else None
    # ceiling under the roof + lantern
    p.fill([x + 1, g + H, z + 1], [x2 - 1, g + H, z2 - 1], "minecraft:spruce_planks")
    p.set([x + w // 2, g + H - 1, z + d // 2], "minecraft:lantern[hanging=true]")
    if floors > 1:
        p.set([x + w // 2 + 1, g + 4 - 1, z + d // 2 + 1], "minecraft:lantern[hanging=true]") if False else None
        bx, bz = x2 - 1, z + d // 2
        p.set([bx, g + 5, bz - 1], "minecraft:white_bed[facing=north,part=head]") if d >= 6 else None
        p.set([bx, g + 5, bz], "minecraft:white_bed[facing=north,part=foot]") if d >= 6 else None
    axis = "x" if w >= d else "z"
    p.roof([x - 1, g + H + 1, z - 1], [x2 + 1, 0, z2 + 1], "gable", roofs, axis=axis, fill=wall)
    return st
