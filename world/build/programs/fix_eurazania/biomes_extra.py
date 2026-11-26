"""Leftover pass: quarts in the job boxes whose LIVE biome is still a wasteland / snow biome although biome.png (pre-F1 and
F1 alike) says otherwise: lore_west / R2 leftovers the raster diff could not select. Paint them to biome.png
(y lowest surface - 6 .. 300); old biomes -> extra_old_quarts.json.  python biomes_extra.py dry|place"""
import sys, json, pickle
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania'); sys.path.insert(1, 'world/build/programs/source_sync')
import common as C
import f1
mode = sys.argv[1]
new, pn = C.biome_raster(C.W_NEW); PN = np.array(pn, object)
P = json.load(open(C.HERE + 'plan.json'))
laura = {(x, z) for x, z, o, n in P['laura_v2_excluded']}
cfg = json.load(open('C:/ttl/own-world/server/config/ttl/bridge.json'))
PROT = [(p['from'][0], p['from'][2], p['to'][0], p['to'][2]) for p in cfg['protect']]
BAD = {'tensura:barren_land', 'tensura:desert_of_death', 'minecraft:badlands', 'minecraft:snowy_slopes', 'minecraft:snowy_plains',
       'minecraft:frozen_peaks', 'minecraft:jagged_peaks'}
BOXES = {'eur': [f1.ELLIPSE_BOX, f1.JUNGLE_BOX, f1.MASSIF_BOX], 'lub': [f1.LUB_BOX]}
todo = []
for area, boxes in BOXES.items():
    T = pickle.load(open(C.HERE + f'after_{area}.pkl', 'rb'))['T']; x0, z0 = T['x0'], T['z0']
    seen = set()
    for bx1, bz1, bx2, bz2 in boxes:
        for qz in range(bz1 - bz1 % 4, bz2 + 1, 4):
            for qx in range(bx1 - bx1 % 4, bx2 + 1, 4):
                if (qx, qz) in seen or (qx, qz) in laura:
                    continue
                seen.add((qx, qz))
                if any(not (qx + 3 < p[0] or qx > p[2] or qz + 3 < p[1] or qz > p[3]) for p in PROT):
                    continue
                if qz < z0 or qx < x0 or qz + 4 > z0 + T['h'].shape[0] or qx + 4 > x0 + T['h'].shape[1]:
                    continue
                q = T['bi'][qz - z0:qz - z0 + 4, qx - x0:qx - x0 + 4].ravel().astype(str)
                v, c = np.unique(q, return_counts=True)
                live = v[c.argmax()]
                tgt = PN[new[(qz - C.Z0) // 4, (qx - C.X0) // 4]]
                nbad = int(np.isin(q, list(BAD)).sum())
                if nbad >= 4 and tgt not in BAD and tgt != '#ocean':
                    live = v[np.isin(v, list(BAD))][c[np.isin(v, list(BAD))].argmax()]
                    lo = int(T['h'][qz - z0:qz - z0 + 4, qx - x0:qx - x0 + 4].min())
                    todo.append([qx, qz, live, tgt, lo])
print(mode, len(todo), 'quarts', {k: sum(1 for t in todo if t[2] == k) for k in BAD})
if mode == 'place':
    prev = json.load(open(C.HERE + 'extra_old_quarts.json')) if __import__('os').path.exists(C.HERE + 'extra_old_quarts.json') else []
    have = {(a[0], a[1]) for a in prev}
    json.dump(prev + [[x, z, o] for x, z, o, n, lo in todo if (x, z) not in have], open(C.HERE + 'extra_old_quarts.json', 'w'))
    for x, z, o, n, lo in todo:
        C.B().post('biome', {"dim": "minecraft:overworld", "from": [x, max(-64, min(45, lo - 6)), z], "to": [x + 3, 300, z + 3],
                             "biome": n, "dry_run": False})
    st = C.load_state(); st['biome_extra'] = len(json.load(open(C.HERE + 'extra_old_quarts.json'))); C.save_state(st)
    print('painted', len(todo))
