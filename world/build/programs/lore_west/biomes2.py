"""Lore west pass 2 biomes: follow the new surface. python biomes2.py dry|place"""
import sys, json, pickle
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
import plan2 as P

HERE = 'world/build/programs/lore_west/'
PL = pickle.load(open(HERE + 'plan2.pkl', 'rb'))
mode = sys.argv[1]
X1, Z1, L, WD = P.X1, P.Z1, P.L, P.WD
final, badl, rG, BI, OBI, B, protect = PL['final'], PL['badl'], PL['rG'], PL['BI'], PL['OBI'], PL['B'], PL['protect']
nqx, nqz = WD // 4, L // 4
xc = (X1 + np.arange(nqx) * 4 + 2)[None, :].repeat(nqz, 0)
zc = (Z1 + np.arange(nqz) * 4 + 2)[:, None].repeat(nqx, 1)
u, v = P.vnoise(xc, zc, 90, 31), P.vnoise(xc, zc, 55, 32)
west = xc < (-4250 + (v - 0.5) * 140)
green = np.full((nqz, nqx), 'minecraft:plains', dtype=object)
green[u < 0.30] = 'minecraft:meadow'
green[(u >= 0.30) & (u < 0.50) & (v > 0.30)] = 'minecraft:forest'
green[west & (u < 0.55)] = 'minecraft:taiga'
green[west & (u >= 0.55)] = 'minecraft:forest'
green[west & (v > 0.88)] = 'minecraft:meadow'
rGc = rG[2::4, 2::4][:nqz, :nqx]
green = np.where(rGc < 0.8, 'minecraft:plains', green)   # green side of the ecotone: plain grassland only
target = np.full((nqz, nqx), None, dtype=object)
old = np.full((nqz, nqx), None, dtype=object)
for qz in range(nqz):
    z = qz * 4
    for qx in range(nqx):
        x = qx * 4
        f = final[z:z + 4, x:x + 4]
        if not (f >= 0).any():
            continue
        wx, wz = X1 + x, Z1 + z
        if any(not (wx + 3 < p[0] - 4 or wx > p[2] + 4 or wz + 3 < p[1] - 4 or wz > p[3] + 4) for p in protect):
            continue
        if (B[z:z + 4, x:x + 4] == 'minecraft:water').sum() >= 8:
            continue
        cur = BI[z + 2, x + 2]
        nG, nB, nS = int((f == 1).sum()), int((f == 2).sum()), int((f == 0).sum())
        t = None
        if nG >= 8:
            t = green[qz, qx]
        elif nB >= 8:
            t = 'minecraft:badlands' if badl[z:z + 4, x:x + 4].sum() >= 8 else 'tensura:barren_land'
        elif nS >= 8 and cur != OBI[z + 2, x + 2] and cur in ('minecraft:plains', 'minecraft:forest', 'minecraft:taiga', 'minecraft:meadow', 'minecraft:badlands', 'tensura:barren_land'):
            t = OBI[z + 2, x + 2]
        if t is not None and t != cur:
            target[qz, qx] = t
            old[qz, qx] = cur

rects, open_runs = [], {}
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
    for key, z1 in open_runs.items():
        if key in runs:
            nxt[key] = z1
        else:
            rects.append((key[0], z1, key[1], qz - 1, key[2]))
    for key in runs:
        if key not in nxt:
            nxt[key] = qz
    open_runs = nxt
cn, co = {}, {}
for qz in range(nqz):
    for qx in range(nqx):
        if target[qz, qx] is not None:
            cn[target[qz, qx]] = cn.get(target[qz, qx], 0) + 1
            co[old[qz, qx]] = co.get(old[qz, qx], 0) + 1
print('rects', len(rects), 'new', cn, 'old', co, flush=True)
res = []
for qx1, qz1, qx2, qz2, b in rects:
    args = {"from": [X1 + qx1 * 4, 45, Z1 + qz1 * 4], "to": [X1 + qx2 * 4 + 3, 300, Z1 + qz2 * 4 + 3], "biome": b, "dry_run": mode != 'place'}
    out = mcp_server.call_tool("set_biome", args)
    res.append({"args": args, "reply": " ".join(c.get("text", "") for c in out if c.get("type") == "text")[:120]})
    if len(res) % 200 == 0:
        print(len(res), flush=True)
json.dump(dict(mode=mode, counts_new=cn, counts_old_surface=co, calls=res), open(HERE + f'biomes2_{mode}.json', 'w'))
json.dump([[X1 + qx * 4, Z1 + qz * 4, old[qz, qx]] for qz in range(nqz) for qx in range(nqx) if target[qz, qx] is not None], open(HERE + 'biomes2_old_quarts.json', 'w'))
print('done', len(res))
