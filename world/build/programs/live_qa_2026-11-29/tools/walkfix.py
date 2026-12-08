"""Find adjacent path cells whose walking heights differ by > 1.25 and fix the lower one: slab first, else raise it."""
OW = "execute in minecraft:overworld run "
PATH = ("dirt_path", "coarse_dirt", "gravel", "cobblestone", "andesite", "tuff", "stone", "smooth_sandstone", "cut_sandstone", "sandstone", "cobblestone_stairs", "mossy_cobblestone")
def walk_map(get, cells, ymax, ymin):
    W = {}
    for (x, z) in cells:
        for y in range(ymax, ymin, -1):
            s = get(x, y, z); n = s.split('[')[0].split(':')[1]
            if n in ('air', 'cave_air', 'short_grass', 'tall_grass', 'snow', 'fern', 'dandelion', 'poppy'): continue
            if n.endswith('_slab'): W[(x, z)] = [y + 0.5, 'slab', y]
            elif n.endswith('_stairs'): W[(x, z)] = [y + 1.0, 'stair', y]
            else: W[(x, z)] = [y + 1.0, 'full', y]
            break
    return W
def fixes(W, slab="minecraft:cobblestone_slab[type=bottom]", fill="minecraft:dirt", top="minecraft:dirt_path"):
    cmds = []
    for _ in range(6):
        changed = False
        for (x, z), (w, kind, y) in list(W.items()):
            for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
                if n not in W: continue
                if W[n][0] - w > 1.25:
                    if kind == 'full':
                        cmds.append(f"{OW}setblock {x} {y + 1} {z} {slab}"); W[(x, z)] = [w + 0.5, 'slab', y + 1]
                    elif kind == 'slab':
                        cmds.append(f"{OW}setblock {x} {y} {z} {top}")
                        cmds.append(f"{OW}setblock {x} {y - 1} {z} {fill}")
                        W[(x, z)] = [y + 1.0, 'full', y]
                    changed = True; break
        if not changed: break
    return cmds
