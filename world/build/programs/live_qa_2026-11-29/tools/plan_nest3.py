import json, math, mca, tops
OW = "execute in minecraft:overworld run "
steps = json.load(open('nest_steps.json'))
cmds = []; notes = []
def H(*a):
    v = 2166136261
    for k in a: v = ((v ^ (k & 0xffffffff)) * 16777619) & 0xffffffff
    return (v >> 8) / (1 << 24)
def trail(x, z):
    r = H(x, z, 7)
    return "minecraft:dirt_path" if r < 0.6 else "minecraft:coarse_dirt" if r < 0.85 else "minecraft:gravel"
# 1. cliff stair (cobblestone stairs ascending west, rock-cut; open cut where the rock above is <= 14 thick)
for s in steps:
    x, h, o, ttop, drop = s['x'], s['h'], s['o'], s['ttop'], s['drop']
    z1, z2 = o - 3, o
    if ttop - h <= 14:
        cmds.append(f"{OW}fill {x} {h + 1} {z1} {x} {ttop + 1} {z2} minecraft:air")
    else:
        cmds.append(f"{OW}fill {x} {h + 1} {z1} {x} {h + 3} {z2} minecraft:air")
    if s['air_under']:
        cmds.append(f"{OW}fill {x} {h - 3} {z1} {x} {h - 1} {z2} minecraft:stone replace minecraft:air")
        cmds.append(f"{OW}fill {x} {h - 3} {z1} {x} {h - 1} {z2} minecraft:stone replace minecraft:cave_air")
    cmds.append(f"{OW}fill {x} {h} {z1} {x} {h} {z2} minecraft:cobblestone_stairs[facing=west,half=bottom]")
    if drop >= 2:
        cmds.append(f"{OW}setblock {x} {h + 1} {z2} minecraft:cobblestone_wall")
# 2. rim pit and lump at the zigzag's south tip: level to the plate (surface block y271)
for z in range(-1829, -1825):
    for x in range(597, 608):
        t = tops.top(x, z)
        y = t[2]
        if y > 271:
            cmds.append(f"{OW}fill {x} 272 {z} {x} {y + 1} {z} minecraft:air")
            cmds.append(f"{OW}setblock {x} 271 {z} {trail(x, z)}")
        elif y < 271:
            cmds.append(f"{OW}fill {x} {y} {z} {x} 270 {z} minecraft:stone")
            cmds.append(f"{OW}setblock {x} 271 {z} {trail(x, z)}")
            cmds.append(f"{OW}fill {x} 272 {z} {x} 274 {z} minecraft:air")
# 3. plate path: zigzag tip -> stair top, 3 wide, on the surface (snow layers off), slabs on 1-block rises
poly = [(602, -1825), (590, -1813), (579, -1801), (572, -1792), (570, -1787)]
cells = {}
for (ax, az), (bx, bz) in zip(poly, poly[1:]):
    L = math.hypot(bx - ax, bz - az); n = int(L * 2) + 1
    for i in range(n + 1):
        px, pz = ax + (bx - ax) * i / n, az + (bz - az) * i / n
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = (round(px + dx), round(pz + dz))
                if c not in cells: cells[c] = len(cells)
stair_cells = {(s['x'], z) for s in steps for z in range(s['o'] - 3, s['o'] + 1)}
for (x, z) in sorted(cells):
    if (x, z) in stair_cells or (597 <= x <= 607 and -1829 <= z <= -1826): continue
    t = tops.top(x, z); y = t[2]
    if y < 266: continue
    cmds.append(f"{OW}setblock {x} {y} {z} {trail(x, z)}")
    cmds.append(f"{OW}fill {x} {y + 1} {z} {x} {y + 2} {z} minecraft:air replace minecraft:snow")
for (x, z) in sorted(cells):
    if (x, z) in stair_cells: continue
    y = tops.top(x, z)[2]
    if y < 266: continue
    if any(n in cells and tops.top(*n)[2] == y + 1 for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1))):
        cmds.append(f"{OW}setblock {x} {y + 1} {z} minecraft:cobblestone_slab[type=bottom]")
    hi = [tops.top(*n)[2] - y for n in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)) if n in cells]
    if hi and max(hi) >= 2: notes.append(f"plate path step >=2 at {x},{y},{z}")
open('cmd_nest.txt', 'w').write("\n".join(cmds) + "\n")
print(len(cmds), "commands;", len(steps), "stair steps;", len(cells), "plate path cells"); print("\n".join(notes))
