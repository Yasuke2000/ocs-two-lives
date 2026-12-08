"""New water near a road: cells whose top was dry before tonight (pre-plan copy) and is water now. Prints a fix:
the cell becomes solid at the water level (road material back for road cells, grass otherwise)."""
import sys, json, math, importlib.util
def load(d, nm):
    spec = importlib.util.spec_from_file_location(nm, "mca.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.RDIR = d; return m
pre = load(r'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/preplan/regions', 'mpre')
cur = load(r'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/regions', 'mcur')
ROADS = {r['id']: r for r in json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))['roads']}
AIR = ('minecraft:air', 'minecraft:cave_air', 'minecraft:short_grass', 'minecraft:tall_grass', 'minecraft:snow', 'minecraft:fern')
def top(m, x, z):
    c = m.column(x, z)
    if c is None: return None
    for y in range(319, -60, -1):
        s = m.NAMES[c[y + 64]]
        if s.split('[')[0] not in AIR: return y, s
OW = "execute in minecraft:overworld run "
cmds = []; found = []
for rid in sys.argv[1:]:
    seen = set()
    pts = ROADS[rid]['points']
    for a, b in zip(pts, pts[1:]):
        L = max(1, int(math.dist(a[:2], b[:2])))
        for i in range(L + 1):
            x0 = a[0] + (b[0] - a[0]) * i / L; z0 = a[1] + (b[1] - a[1]) * i / L
            for dx in range(-6, 7):
                for dz in range(-6, 7):
                    c = (int(x0) + dx, int(z0) + dz)
                    if c in seen: continue
                    seen.add(c)
                    tc = top(cur, *c)
                    if tc is None or not tc[1].startswith('minecraft:water'): continue
                    tp = top(pre, *c)
                    if tp is None or tp[1].startswith('minecraft:water') or tp[1].startswith('minecraft:ice'): continue
                    wy = tc[0]
                    if wy - tp[0] > 2 or wy < tp[0]: continue          # a stream finding its way down a gorge: leave it
                    old = tp[1]; n = old.split('[')[0].split(':')[1]
                    roadish = n in ('dirt_path', 'coarse_dirt', 'gravel', 'cobblestone', 'mossy_cobblestone', 'andesite', 'tuff', 'stone') or n.endswith('_slab')
                    blk = old if roadish and not n.endswith('_slab') else ('minecraft:dirt_path' if roadish else 'minecraft:grass_block')
                    found.append((rid, c[0], wy, c[1], n))
                    for y in range(tp[0] + 1, wy):
                        cmds.append(f"{OW}setblock {c[0]} {y} {c[1]} minecraft:dirt")
                    cmds.append(f"{OW}setblock {c[0]} {wy} {c[1]} {blk}")
print(len(found), 'flooded cells'); 
import collections
print(collections.Counter(f[0] for f in found))
for f in found[:10]: print(f)
open('cmd_flood.txt', 'w').write("\n".join(cmds) + ("\n" if cmds else ""))
