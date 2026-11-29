"""Trail hub (-1458,1484) -> harbour (-2406,1637): smooth the A* route, give it a stepped profile, write seg_*.json + plan_trail.json."""
import sys, json, math, random
sys.path.insert(0, '.')
from terr import *
import numpy as np

raw = json.load(open('route_raw.json'))
P = np.array(raw, float)
# 1. smooth the polyline (moving average, ends fixed)
K = 7
Q = P.copy()
for i in range(len(P)):
    a, b = max(0, i - K), min(len(P), i + K + 1)
    Q[i] = P[a:b].mean(axis=0)
Q[0], Q[-1] = P[0], P[-1]
# 2. resample at 1 block
pts = [Q[0]]
acc = 0.0
for a, b in zip(Q, Q[1:]):
    d = float(np.hypot(*(b - a)))
    while acc + d >= 1.0:
        t = (1.0 - acc) / d
        a = a + (b - a) * t
        pts.append(a.copy())
        d = float(np.hypot(*(b - a)))
        acc = 0.0
    acc += d
pts.append(Q[-1])
S = np.array(pts)
n = len(S)
# 3. profile in half blocks: e = 2 * (walking surface height)
G = np.array([g(int(round(x)), int(round(z))) + 1 for x, z in S], float)
Gs = G.copy()
for i in range(n):
    a, b = max(0, i - 4), min(n, i + 5)
    Gs[i] = np.median(G[a:b]) * 0.5 + G[a:b].mean() * 0.5
e = np.round(Gs * 2).astype(int)
for _ in range(3):  # at most one block (2 half steps) per block of path; prefer half steps on gentle grades
    for i in range(1, n):
        e[i] = max(e[i - 1] - 2, min(e[i - 1] + 2, e[i]))
    for i in range(n - 2, -1, -1):
        e[i] = max(e[i + 1] - 2, min(e[i + 1] + 2, e[i]))
# hold a 1-block rise to half steps wherever the grade is gentle: rise of 2 half steps then 3 flats is avoided by smoothing
for i in range(1, n - 1):
    if abs(e[i] - e[i - 1]) == 2 and abs(e[i + 1] - e[i]) == 0 and abs(e[i - 1] - (e[i - 2] if i > 1 else e[i - 1])) == 0:
        pass
json.dump({'S': S.tolist(), 'e': e.tolist()}, open('trail_centre.json', 'w'))

# 4. cells within 1.5 of the centre line
rng = random.Random(7)
HALF = 1.5
BOX = [(-1513 - 3, 1557 - 3, -1427 + 3, 1643 + 3), (-1475 - 3, 1485 - 3, -1451 + 3, 1579 + 3)]  # elmine receipt boxes + 3
cell = {}
for i, (x, z) in enumerate(S):
    for cx in range(int(math.floor(x - 2)), int(math.ceil(x + 2)) + 1):
        for cz in range(int(math.floor(z - 2)), int(math.ceil(z + 2)) + 1):
            d = math.hypot(cx - x, cz - z)
            if d <= HALF and (cx, cz) not in cell or (d <= HALF and d < cell[(cx, cz)][0]):
                cell[(cx, cz)] = (d, i)
PATH = [(0.7, 'minecraft:dirt_path'), (0.2, 'minecraft:coarse_dirt'), (0.1, 'minecraft:gravel')]


def pick():
    t = rng.random()
    for p, b in PATH:
        if t < p:
            return b
        t -= p
    return PATH[-1][1]


segs = {}
SEG = 140
for (cx, cz), (d, i) in sorted(cell.items(), key=lambda kv: kv[1][1]):
    if any(a <= cx <= c and b <= cz <= dd for a, b, c, dd in BOX):
        continue
    if not (X0 <= cx <= X1 and Z0 <= cz <= Z1):
        continue
    if WATER[cz - Z0, cx - X0]:
        continue
    ev = int(e[i])
    top = ev // 2           # walking surface height (top face of the full block)
    slab = ev % 2 == 1
    yb = top - 1            # y of the path block
    h = g(cx, cz)           # y of the top ground block
    ops = []
    segs.setdefault(i // SEG, []).append((cx, cz, yb, slab, h))

plan = []
for k, cells in sorted(segs.items()):
    xs = [c[0] for c in cells]; zs = [c[1] for c in cells]
    ys = [min(c[2], c[4]) - 1 for c in cells] + [max(c[2], c[4]) + 6 for c in cells]
    ox, oy, oz = min(xs), min(ys), min(zs)
    ops = []
    for (cx, cz, yb, slab, h) in cells:
        lx, lz = cx - ox, cz - oz
        top_y = yb + (1 if slab else 0)
        if h > yb:     # cut: remove the ground above the path
            ops.append({"op": "clear", "from": [lx, yb + 1 - oy, lz], "to": [lx, max(h, top_y) + 2 - oy, lz]})
        if h < yb:     # fill: bank up to the path
            ops.append({"op": "fill", "from": [lx, h + 1 - oy, lz], "to": [lx, yb - 1 - oy, lz], "block": "minecraft:dirt"})
        ops.append({"op": "set", "at": [lx, yb - oy, lz], "block": pick()})
        if slab:
            ops.append({"op": "set", "at": [lx, yb + 1 - oy, lz], "block": "minecraft:cobblestone_slab[type=bottom]"})
        ops.append({"op": "clear", "from": [lx, top_y + 1 - oy, lz], "to": [lx, top_y + 3 - oy, lz]}) if h <= yb + 1 else None
    ops = [o for o in ops if o]
    size = [max(xs) - ox + 1, max(ys) - oy + 1, max(zs) - oz + 1]
    prog = {"name": f"sainte_trail_{k:02d}", "size": size, "ops": ops}
    fn = f'seg_{k:02d}.json'
    open(fn, 'w').write(json.dumps(prog))
    plan.append({"file": fn, "name": prog['name'], "origin": [ox, oy, oz], "size": size, "ops": len(ops), "cells": len(cells)})
    print(plan[-1])
json.dump(plan, open('plan_trail.json', 'w'), indent=1)
print('samples', n, 'length', n, 'cells', len(cell))
