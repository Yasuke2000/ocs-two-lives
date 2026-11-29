"""damargania_east biomes (adapted from lore_west/biomes3.py): tensura:barren_land / minecraft:badlands west of the new
border, forest / taiga / birch_forest in the forest belt where it was open grass or dry.
python world/build/programs/damargania_east/biomes.py dry|place   (old biome of every changed quart -> biomes_old_quarts.json
BEFORE any placement; bridge undo does not restore biomes)"""
import os, sys, json, pickle
os.chdir('C:/ttl/r2-src')
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
import numpy as np
sys.path.insert(0, 'tools/forge'); sys.path.insert(1, 'tools'); sys.path.insert(2, 'world/build/programs/lore_west')
import mcp_server
sys.path.insert(0, 'world/build/programs/damargania_east')
if 'plan' in sys.modules: del sys.modules['plan']
import plan as P

HERE = 'world/build/programs/damargania_east/'
PL = pickle.load(open(HERE + 'plan.pkl', 'rb'))
mode = sys.argv[1]
X1, Z1, L, WD = P.X1, P.Z1, P.L, P.WD
final, tgt, F, BI, B, protect, gb, water = PL['final'], PL['tgt'], PL['F'], PL['BI'], PL['B'], PL['protect'], PL['green_bio'], PL['water']
KEEP = {'minecraft:beach', 'minecraft:stony_shore', 'minecraft:river', 'minecraft:frozen_river', 'minecraft:ocean', 'minecraft:deep_ocean',
        'minecraft:warm_ocean', 'minecraft:lukewarm_ocean', 'minecraft:deep_lukewarm_ocean', 'minecraft:cold_ocean', 'minecraft:deep_cold_ocean',
        'minecraft:snowy_beach', 'minecraft:mushroom_fields'}
WASTE = {'tensura:barren_land', 'minecraft:badlands'}
DRY = WASTE | {'tensura:desert_of_death', 'minecraft:desert', 'minecraft:savanna', 'minecraft:windswept_savanna', 'minecraft:eroded_badlands'}
OPEN_GREEN = {'minecraft:plains', 'minecraft:meadow', 'minecraft:sunflower_plains', 'minecraft:forest', 'minecraft:taiga', 'minecraft:birch_forest'}
cls = np.where(final >= 0, final, tgt)
nqx, nqz = WD // 4, L // 4
target = np.full((nqz, nqx), None, dtype=object)
old = np.full((nqz, nqx), None, dtype=object)
for qz in range(nqz):
    z = qz * 4
    for qx in range(nqx):
        x = qx * 4
        wx, wz = X1 + x, Z1 + z
        if any(not (wx + 3 < p[0] - 4 or wx > p[2] + 4 or wz + 3 < p[1] - 4 or wz > p[3] + 4) for p in protect):
            continue
        if water[z:z + 4, x:x + 4].sum() >= 8:
            continue
        cur = BI[z + 2, x + 2]
        if cur in KEEP or cur is None:
            continue
        c = cls[z:z + 4, x:x + 4]
        nB, nG = int((c == 2).sum()), int((c == 1).sum())
        t = None
        if F['d'][z + 2, x + 2] < 40 and nB >= 8:
            t = 'minecraft:badlands' if F['badl'][z:z + 4, x:x + 4].sum() >= 8 else 'tensura:barren_land'
            if cur in WASTE:
                t = None
        elif nG >= 8 and F['d'][z + 2, x + 2] >= 40:
            g = gb[z + 2, x + 2]
            if cur in DRY:
                t = g
            elif F['belt'][z + 2, x + 2] and cur in OPEN_GREEN:
                t = g if g in ('minecraft:forest', 'minecraft:taiga', 'minecraft:birch_forest') else 'minecraft:forest'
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
if mode == 'place':
    json.dump([[X1 + qx * 4, Z1 + qz * 4, old[qz, qx]] for qz in range(nqz) for qx in range(nqx) if target[qz, qx] is not None],
              open(HERE + 'biomes_old_quarts.json', 'w'))
res = []
for qx1, qz1, qx2, qz2, b in (rects if mode == 'place' else rects[:3]):
    args = {"from": [X1 + qx1 * 4, 45, Z1 + qz1 * 4], "to": [X1 + qx2 * 4 + 3, 300, Z1 + qz2 * 4 + 3], "biome": b, "dry_run": mode != 'place'}
    out = mcp_server.call_tool("set_biome", args)
    res.append({"args": args, "reply": " ".join(c.get("text", "") for c in out if c.get("type") == "text")[:120]})
    if len(res) % 200 == 0:
        print(len(res), flush=True)
json.dump(dict(mode=mode, counts_new=cn, counts_old_surface=co, calls=res), open(HERE + f'biomes_{mode}.json', 'w'))
print('done', len(res), res[:2])
