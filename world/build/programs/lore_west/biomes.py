"""Lore west biomes: quart-level target map -> merged rectangles -> set_biome calls. python biomes.py dry|place"""
import sys, json, pickle, os
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools')
sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
import plan as P

HERE = 'world/build/programs/lore_west/'
PL = pickle.load(open(HERE + 'plan.pkl', 'rb'))
X0, Z0, L, WD = P.X0, P.Z0, P.L, P.WD
kind, badl, bio, A_lub, E = PL['kind'], PL['badl'], PL['bio'], PL['A_lub'], PL['E']
B, BI = P.B, P.BI
DESERTISH = {'minecraft:desert', 'tensura:desert_of_death', 'minecraft:savanna', 'minecraft:windswept_savanna', 'minecraft:badlands',
             'minecraft:eroded_badlands', 'tensura:barren_land'}
protect = PL['protect']
mode = sys.argv[1]

qx0, qz0 = (X0 + 3) // 4, (Z0 + 3) // 4          # first full quart inside the arrays (X0, Z0 are multiples of 4: -6000, -1200)
nqx, nqz = WD // 4, L // 4
target = np.full((nqz, nqx), None, dtype=object)
old = np.full((nqz, nqx), None, dtype=object)
for qz in range(nqz):
    z = qz * 4
    for qx in range(nqx):
        x = qx * 4
        wx, wz = X0 + x, Z0 + z
        if any(not (wx + 3 < p[0] - 4 or wx > p[2] + 4 or wz + 3 < p[1] - 4 or wz > p[3] + 4) for p in protect):
            continue
        k = kind[z:z + 4, x:x + 4]
        cur = BI[z + 2, x + 2]
        water = (B[z:z + 4, x:x + 4] == 'minecraft:water').sum()
        if water >= 8:
            continue
        in_lub = A_lub[z + 2, x + 2]
        n1 = int((k == 1).sum()); n2 = int((k == 2).sum())
        if in_lub:
            eco = PL['eco_zone'][z + 2, x + 2]
            if n1 >= 8 or (not eco and cur in DESERTISH and wx <= -3650):
                target[qz, qx] = bio[z + 2, x + 2]
        elif n2 >= 8:
            target[qz, qx] = 'minecraft:badlands' if badl[z:z + 4, x:x + 4].sum() >= 8 else 'tensura:barren_land'
        if target[qz, qx] is not None:
            old[qz, qx] = cur

# merge: horizontal runs, then identical runs on consecutive rows
rects = []
open_runs = {}
for qz in range(nqz + 1):
    runs = {}
    if qz < nqz:
        qx = 0
        while qx < nqx:
            t = target[qz, qx]
            if t is None:
                qx += 1
                continue
            e = qx
            while e + 1 < nqx and target[qz, e + 1] == t:
                e += 1
            runs[(qx, e, t)] = True
            qx = e + 1
    nxt = {}
    for key, (z1) in list(open_runs.items()):
        if key in runs:
            nxt[key] = z1
        else:
            rects.append((key[0], z1, key[1], qz - 1, key[2]))
    for key in runs:
        if key not in nxt:
            nxt[key] = qz
    open_runs = nxt

counts_new, counts_old = {}, {}
for qz in range(nqz):
    for qx in range(nqx):
        if target[qz, qx] is not None:
            counts_new[target[qz, qx]] = counts_new.get(target[qz, qx], 0) + 1
            counts_old[old[qz, qx]] = counts_old.get(old[qz, qx], 0) + 1
print('rects', len(rects), 'quarts new', counts_new, 'old', counts_old)
res = []
for qx1, qz1, qx2, qz2, b in rects:
    args = {"from": [X0 + qx1 * 4, 45, Z0 + qz1 * 4], "to": [X0 + qx2 * 4 + 3, 300, Z0 + qz2 * 4 + 3], "biome": b, "dry_run": mode != 'place'}
    out = mcp_server.call_tool("set_biome", args)
    text = " ".join(c.get("text", "") for c in out if c.get("type") == "text")
    res.append({"args": args, "reply": text[:160]})
    if len(res) % 50 == 0:
        print(len(res), flush=True)
json.dump(dict(mode=mode, counts_new=counts_new, counts_old_surface=counts_old, calls=res), open(HERE + f'biomes_{mode}.json', 'w'))
# old surface biome per changed quart (for a manual revert)
chg = [[X0 + qx * 4, Z0 + qz * 4, old[qz, qx]] for qz in range(nqz) for qx in range(nqx) if target[qz, qx] is not None]
json.dump(chg, open(HERE + 'biomes_old_quarts.json', 'w'))
print(res[0], res[-1])
