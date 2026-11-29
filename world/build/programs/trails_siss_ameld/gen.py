"""python gen.py <name>: route_<name> raw A* polyline -> smoothed 3-wide trail with a stepped profile (half steps =
cobblestone slabs), footbridge decks (oak slab on stripped-log posts, like the lizardmen boardwalks) over the few water
cells. Writes <name>_seg_NN.json + <name>_plan.json + <name>_cells.json (for the walk test)."""
import sys, json, math, random
import numpy as np
from terr import load
from astar import masks, dilate
CFG = json.load(open('cfg.json'))[sys.argv[1]]
NAME = sys.argv[1]
X0, Z0, X1, Z1 = CFG['box']
H, B = load(CFG['tiles'], X0, Z0, X1, Z1)
nm, WATER, LOG, NONNAT = masks(B)
def g(x, z): return int(H[z - Z0, x - X0])
def wat(x, z): return bool(WATER[z - Z0, x - X0])
raw = json.load(open(f'{NAME}_route_raw.json'))
P = np.array(raw, float)
K = 6
Q = P.copy()
for i in range(len(P)):
    a, b = max(0, i - K), min(len(P), i + K + 1)
    Q[i] = P[a:b].mean(axis=0)
Q[0], Q[-1] = P[0], P[-1]
pts = [Q[0]]; acc = 0.0
for a, b in zip(Q, Q[1:]):
    d = float(np.hypot(*(b - a)))
    while acc + d >= 1.0:
        t = (1.0 - acc) / d; a = a + (b - a) * t; pts.append(a.copy()); d = float(np.hypot(*(b - a))); acc = 0.0
    acc += d
pts.append(Q[-1])
S = np.array(pts); n = len(S)
ix = [(int(round(x)), int(round(z))) for x, z in S]
DECK = CFG.get('deck_y', 66)
G = np.array([g(x, z) + 1 for x, z in ix], float)
Gs = G.copy()
for i in range(n):
    a, b = max(0, i - 4), min(n, i + 5)
    Gs[i] = np.median(G[a:b]) * 0.5 + G[a:b].mean() * 0.5
e = np.round(Gs * 2).astype(int)
SPANS = CFG.get('bridge_spans', [])
def inspan(i): return any(a <= i <= b for a, b in SPANS)
for i, (x, z) in enumerate(ix):
    if inspan(i): e[i] = 2 * DECK + 1
pin = CFG.get('pin', {})
for k, v in pin.items(): e[int(k) if int(k) >= 0 else n + int(k)] = v
fixed = {i for i in range(n) if inspan(i)} | {int(k) if int(k) >= 0 else n + int(k) for k in pin}
for _ in range(6):
    for i in range(1, n):
        if i not in fixed: e[i] = max(e[i - 1] - 2, min(e[i - 1] + 2, e[i]))
    for i in range(n - 2, -1, -1):
        if i not in fixed: e[i] = max(e[i + 1] - 2, min(e[i + 1] + 2, e[i]))
bad = [i for i in range(1, n) if abs(e[i] - e[i - 1]) > 2]
print('profile steps >1 block:', bad[:10])
rng = random.Random(CFG.get('seed', 11))
cell = {}
for i, (x, z) in enumerate(S):
    for cx in range(int(math.floor(x - 2)), int(math.ceil(x + 2)) + 1):
        for cz in range(int(math.floor(z - 2)), int(math.ceil(z + 2)) + 1):
            d = math.hypot(cx - x, cz - z)
            if d <= 1.5 and ((cx, cz) not in cell or d < cell[(cx, cz)][0]): cell[(cx, cz)] = (d, i)
BED = {}
for bf in CFG.get('bed_reads', []):
    import pickle
    dd = pickle.load(open(bf, 'rb')); aa = dd['a']; pp = dd['pal']; bx, by, bz = dd['o']
    solid = np.array([p.split('[')[0].split(':')[-1] not in ('air', 'water', 'seagrass', 'tall_seagrass', 'kelp', 'kelp_plant', 'lily_pad') for p in pp])
    for ii in range(aa.shape[0]):
        for kk in range(aa.shape[2]):
            col = solid[aa[ii, :, kk]]
            ys_ = [j for j in range(aa.shape[1]) if col[j] and by + j <= 65]
            if ys_: BED[(bx + ii, bz + kk)] = by + max(ys_)
BAN = [tuple(b) for b in CFG.get('skip_boxes', [])]
PATH = [(0.75, 'minecraft:dirt_path'), (0.20, 'minecraft:coarse_dirt'), (0.05, 'minecraft:gravel')]
def pick():
    t = rng.random()
    for p, b in PATH:
        if t < p: return b
        t -= p
    return PATH[-1][1]
segs = {}; out_cells = []
SEG = 140
for (cx, cz), (d, i) in sorted(cell.items(), key=lambda kv: kv[1][1]):
    if any(a <= cx <= c and b <= cz <= dd for a, b, c, dd in BAN): continue
    if NONNAT[cz - Z0, cx - X0] and nm[cz - Z0, cx - X0] not in ('dirt_path',): continue
    if LOG[cz - Z0, cx - X0]: continue
    ev = int(e[i]); top = ev // 2; slab = ev % 2 == 1; yb = top - 1; h = g(cx, cz)
    bridge = inspan(i)
    if wat(cx, cz) and not bridge: continue
    segs.setdefault(i // SEG, []).append((cx, cz, yb, slab, h, bridge, i, d))
    out_cells.append({'x': cx, 'z': cz, 'walk': ev / 2, 'i': i, 'bridge': bridge})
plan = []
for k, cells in sorted(segs.items()):
    xs = [c[0] for c in cells]; zs = [c[1] for c in cells]
    ys = [min(c[2], c[4], BED.get((c[0], c[1]), 999)) - 1 for c in cells] + [max(c[2], c[4]) + 6 for c in cells]
    ox, oy, oz = min(xs), min(ys), min(zs)
    ops = []
    for (cx, cz, yb, slab, h, bridge, i, d) in cells:
        lx, lz = cx - ox, cz - oz
        top_y = yb + (1 if slab else 0)
        if bridge:
            # deck at the boardwalk height; posts every third sample on the deck edge, down to the bed
            ops.append({"op": "set", "at": [lx, top_y - oy, lz], "block": "minecraft:oak_slab[type=bottom]"})
            if wat(cx, cz) and d > 0.9 and i % 3 == 0 and (cx, cz) in BED:
                ops.append({"op": "fill", "from": [lx, BED[(cx, cz)] + 1 - oy, lz], "to": [lx, top_y - 1 - oy, lz], "block": "minecraft:stripped_oak_log[axis=y]"})
            ops.append({"op": "clear", "from": [lx, top_y + 1 - oy, lz], "to": [lx, top_y + 3 - oy, lz]})
            continue
        if h > yb:
            ops.append({"op": "clear", "from": [lx, yb + 1 - oy, lz], "to": [lx, max(h, top_y) + 2 - oy, lz]})
        if h < yb:
            ops.append({"op": "fill", "from": [lx, h + 1 - oy, lz], "to": [lx, yb - 1 - oy, lz], "block": "minecraft:dirt"})
        ops.append({"op": "set", "at": [lx, yb - oy, lz], "block": pick()})
        if slab:
            ops.append({"op": "set", "at": [lx, yb + 1 - oy, lz], "block": "minecraft:cobblestone_slab[type=bottom]"})
        if h <= yb + 1:
            ops.append({"op": "clear", "from": [lx, top_y + 1 - oy, lz], "to": [lx, top_y + 3 - oy, lz]})
    size = [max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1]
    prog = {"name": f"{NAME}_trail_{k:02d}", "size": size, "ops": ops}
    fn = f'{NAME}_seg_{k:02d}.json'
    open(fn, 'w').write(json.dumps(prog))
    plan.append({"file": fn, "name": prog['name'], "origin": [ox, oy, oz], "size": size, "ops": len(ops), "cells": len(cells)})
json.dump(plan, open(f'{NAME}_plan.json', 'w'), indent=1)
json.dump({'S': S.tolist(), 'e': e.tolist(), 'cells': out_cells}, open(f'{NAME}_cells.json', 'w'))
L = sum(math.hypot(*(S[i + 1] - S[i])) for i in range(n - 1))
print(NAME, 'samples', n, 'length', round(L), 'cells', len(out_cells), 'bridge cells', sum(c['bridge'] for c in out_cells), 'segments', len(plan))
