"""Road regrade engine: lower (or raise) road columns to a target surface y, keep their surface block, add slabs on
one-block rises, fill holes under the new surface and grade the side columns 1:1. Reads the downloaded region files,
emits plain vanilla commands (clone/fill/setblock) for the live server.
"""
import mca, tops

OW = "execute in minecraft:overworld run "
NATURAL_FILL = "minecraft:dirt"


def top_road(x, z, lo=60, hi=320):
    """(y, state) of the top solid non-plant block in the column (trees/posts ignored)."""
    t = tops.top(x, z)
    return t[2], t[3]


def plan(columns, slab_for, along, side_cells=None, grade_sides=True, keep_above=None):
    """columns: {(x,z): T}  target y of the surface block.
    slab_for(x,z) -> slab state for a column that sits one below its neighbour along the road.
    along: function (x,z) -> list of neighbour columns along the road (to decide slabs).
    Returns (commands, notes)."""
    cmds, notes = [], []
    for (x, z), T in sorted(columns.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        yc, sc = top_road(x, z)
        src = yc - 1 if tops.short(sc).endswith("_slab") else yc   # a slab on top: the surface is the block under it
        if src > T:
            # keep the surface block: copy it down, then clear above (incl. a slab or post sitting on it)
            cmds.append(f"{OW}clone {x} {src} {z} {x} {src} {z} {x} {T} {z} replace force")
            cmds.append(f"{OW}fill {x} {T + 1} {z} {x} {yc + 1} {z} minecraft:air")
        elif src < T:
            cmds.append(f"{OW}fill {x} {src + 1} {z} {x} {T - 1} {z} {NATURAL_FILL}")
            cmds.append(f"{OW}clone {x} {src} {z} {x} {src} {z} {x} {T} {z} replace force")
            if yc > src: cmds.append(f"{OW}setblock {x} {yc} {z} minecraft:air")
        # holes right under the new surface
        holes = [y for y in range(T - 6, T) if tops.airlike(mca.block(x, y, z) or "minecraft:stone") or
                 tops.short(mca.block(x, y, z) or "") in ("water", "lava")]
        holes = [y for y in holes if y < min(src, T)]
        if holes:
            cmds.append(f"{OW}fill {x} {min(holes)} {z} {x} {max(holes)} {z} {NATURAL_FILL} replace minecraft:air")
            cmds.append(f"{OW}fill {x} {min(holes)} {z} {x} {max(holes)} {z} {NATURAL_FILL} replace minecraft:cave_air")
            notes.append(f"hole under ({x},{z}) y{min(holes)}..{max(holes)} filled")
    # slabs: a column one block lower than a neighbour along the road gets a bottom slab on top
    for (x, z), T in columns.items():
        if any(columns.get(n) == T + 1 for n in along(x, z)):
            cmds.append(f"{OW}setblock {x} {T + 1} {z} {slab_for(x, z)}")
    # side grading: every non-road neighbour within 3 must lie within T-d .. (no cut) of the nearest road column
    if grade_sides:
        need = {}
        for (x, z), T in columns.items():
            for dx in range(-3, 4):
                for dz in range(-3, 4):
                    p = (x + dx, z + dz)
                    if p in columns: continue
                    d = max(abs(dx), abs(dz))
                    lo = T - d
                    need[p] = max(need.get(p, -999), lo)
        for (x, z), lo in sorted(need.items()):
            if side_cells is not None and (x, z) not in side_cells: continue
            yg, sg = tops.top(x, z)[2], tops.top(x, z)[3]
            if yg < lo:
                if lo - 1 > yg:
                    for what in ("minecraft:air", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:snow"):
                        cmds.append(f"{OW}fill {x} {yg + 1} {z} {x} {lo - 1} {z} minecraft:dirt replace {what}")
                cmds.append(f"{OW}setblock {x} {lo} {z} minecraft:grass_block")
                if tops.short(sg) == "grass_block":
                    cmds.append(f"{OW}setblock {x} {yg} {z} minecraft:dirt")
                notes.append(f"side ({x},{z}) raised {yg}->{lo}")
    return cmds, notes
