"""Lay a 3-wide trail along a centreline on the terrain: trail mix surface, plants off, trunks on the line felled,
cobblestone slabs on 1-block rises. lay(centre, skip=set()) -> (cmds, cells)"""
import mca, tops, audit
OW = "execute in minecraft:overworld run "
def H(*a):
    v = 2166136261
    for k in a: v = ((v ^ (k & 0xffffffff)) * 16777619) & 0xffffffff
    return (v >> 8) / (1 << 24)
def trail(x, z):
    r = H(x, z, 7)
    return "minecraft:dirt_path" if r < 0.6 else "minecraft:coarse_dirt" if r < 0.85 else "minecraft:gravel"
def lay(centre, skip=lambda x, z: False, width=1):
    cells = {}
    for (x, z) in centre:
        for a in range(-width, width + 1):
            for b in range(-width, width + 1):
                c = (x + a, z + b)
                if c in cells or skip(*c): continue
                t = tops.top(*c)
                if audit.roadmat(t[3]) and tops.short(t[3]) in ("dirt_path", "coarse_dirt", "gravel", "cobblestone", "andesite", "tuff", "stone") and not skip(*c):
                    pass
                cells[c] = t[2]
    cmds = []
    for (x, z), y in sorted(cells.items()):
        t = tops.top(x, z)
        if tops.short(t[3]) in ("water", "lava"): continue
        cmds.append(f"{OW}setblock {x} {y} {z} {trail(x, z)}")
        # plants and snow layers directly on top
        above = mca.block(x, y + 1, z) or "minecraft:air"
        if tops.airlike(above) and tops.short(above) not in ("air", "cave_air"):
            n = tops.short(above)
            cmds.append(f"{OW}setblock {x} {y + 1} {z} minecraft:air")
            if n in ("tall_grass", "large_fern", "sunflower", "lilac", "rose_bush", "peony"):
                cmds.append(f"{OW}setblock {x} {y + 2} {z} minecraft:air")
        # a trunk standing on the path goes (its leaves decay)
        if tops.short(above).endswith("_log"):
            top = y + 1
            while (mca.block(x, top + 1, z) or "").split("[")[0].endswith("_log"): top += 1
            cmds.append(f"{OW}fill {x} {y + 1} {z} {x} {top} {z} minecraft:air")
    for (x, z), y in sorted(cells.items()):
        if any(cells.get(n) == y + 1 for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1))):
            if (mca.block(x, y + 1, z) or "minecraft:air").split("[")[0] in ("minecraft:air",) or tops.airlike(mca.block(x, y + 1, z) or "minecraft:air"):
                cmds.append(f"{OW}setblock {x} {y + 1} {z} minecraft:cobblestone_slab[type=bottom]")
    return cmds, cells
