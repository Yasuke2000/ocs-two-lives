"""Batch-4 adventure trails: new trails to the moved sites, old trails retired to natural ground, one junction sign moved."""
import json, collections, math
import mca
mca.RDIR = r"C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/regions_site"
import tops, route, lay, audit

OW = "execute in minecraft:overworld run "
NAT = ("grass_block", "dirt", "podzol", "coarse_dirt", "sand", "gravel", "snow_block", "stone", "moss_block", "dirt_path", "mud", "clay", "mycelium", "rooted_dirt")
orig_ok = route.ok


def ok_natural(goal):
    def f(x, z):
        h = orig_ok(x, z)
        if h is None: return None
        t = tops.top(x, z)
        if math.hypot(x - goal[0], z - goal[1]) <= 2: return h
        if t[0] > t[2] + 0 and not tops.treelike(t[1]): return None          # something built on the column
        if tops.short(t[3]) not in NAT and not tops.short(t[3]).startswith("tensura:"): return None
        return h
    return f


def trail(a, b, box):
    route.FOOT = 1
    route.ok = ok_natural(b)
    p = route.route(a, b, box)
    if p is None:
        route.FOOT = 2; p = route.route(a, b, box)
    route.ok = orig_ok
    return p


TRAILS = {   # name: (start, goal)
    "silt_gate_chamber": ((-3173, -684), (-3113, -714)),
    "trembling_bridge_house": ((-1211, 1484), (-1218, 1501)),
    "night_ferry_signal": ((-654, -660), (-661, -684)),
    "under_ice_cache": ((-1981, -3296), (-1996, -3287)),
}
cmds = []; rep = {}
new_cells = set()
for name, (a, b) in TRAILS.items():
    box = (min(a[0], b[0]) - 30, min(a[1], b[1]) - 30, max(a[0], b[0]) + 30, max(a[1], b[1]) + 30)
    p = trail(a, b, box)
    if p is None:
        rep[name] = "no route"; continue
    skip = lambda x, z: tops.short(tops.top(x, z)[3]) in ("water", "ice", "packed_ice") or (tops.top(x, z)[0] > tops.top(x, z)[2] and not tops.treelike(tops.top(x, z)[1]))
    c, cells = lay.lay(p, skip)
    cmds += c; new_cells |= set(cells)
    rep[name] = {"from": list(p[0]), "to": list(p[-1]), "length": len(p), "cells": len(cells)}

# retire old trails (cells not reused): silt gate, trembling bridge (99 blocks from the old sign), lantern coast stub
P = 'C:/ttl/r2-src/world/build/programs/adventures/'
OLD = {"trembling_bridge_house": (-1076, 67, 1483), "lantern_coast_station": (-431, 61, 1307)}
for name, o in OLD.items():
    d = json.loads(open(P + name + '_trail.json', 'rb').read().decode('cp1252'))
    cells = [(o[0] + op['at'][0], o[1] + op['at'][1], o[2] + op['at'][2], op['block'].split('[')[0]) for op in d['ops']
             if op['op'] == 'set' and op['block'].split('[')[0] in ('minecraft:dirt_path', 'minecraft:oak_planks', 'minecraft:gravel', 'minecraft:coarse_dirt')]
    trailxz = {(x, z) for x, y, z, bb in cells}
    n = 0
    for x, y, z, bb in cells:
        if (x, z) in new_cells: continue
        if name == "lantern_coast_station" and z >= 1318: continue          # the road and the spur south of it stay
        cur = (mca.block(x, y, z) or '').split('[')[0]
        if cur != bb: continue
        if bb == 'minecraft:oak_planks':
            below = mca.block(x, y - 1, z) or ''
            new = 'minecraft:air' if tops.airlike(below) or 'water' in below else 'minecraft:grass_block'
        else:
            cnt = collections.Counter()
            for dx in range(-2, 3):
                for dz in range(-2, 3):
                    if (x + dx, z + dz) in trailxz: continue
                    t = tops.top(x + dx, z + dz)
                    if t and abs(t[2] - y) <= 1 and tops.short(t[3]) in ('grass_block', 'podzol', 'coarse_dirt', 'dirt', 'moss_block', 'sand', 'mycelium', 'snow_block'):
                        cnt[t[3].split('[')[0]] += 1
            new = cnt.most_common(1)[0][0] if cnt else 'minecraft:grass_block'
        cmds.append(f"{OW}setblock {x} {y} {z} {new}"); n += 1
    rep["retired_" + name] = n
# trembling bridge junction sign: from (-1070, 72..73, 1484) to beside the new trail head
cmds.append(f"{OW}clone -1070 72 1484 -1070 73 1484 -1214 75 1484 replace force")
cmds.append(f"{OW}fill -1070 72 1484 -1070 73 1484 minecraft:air")
print(json.dumps(rep))
open('cmd_b4_trails.txt', 'w').write("\n".join(cmds) + "\n")
