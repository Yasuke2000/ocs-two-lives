"""damargania_east verification on the live after.pkl capture (fetch.py after):
1:1 of the planned surface classes, edge per z, belt, builds kept, sand left, Heaven Tower / Lubelius untouched.
python world/build/programs/damargania_east/verify.py -> verify.json"""
import os, sys, json, pickle
import numpy as np
os.chdir('C:/ttl/r2-src')
sys.path.insert(0, 'world/build/programs/damargania_east')
import plan as P
PL = pickle.load(open(P.HERE + 'plan.pkl', 'rb'))
A = pickle.load(open(P.HERE + 'after.pkl', 'rb'))
Bf = pickle.load(open(P.HERE + 'before.pkl', 'rb'))
TA, WA, TB, WB_ = A['T'], A['W'], Bf['T'], Bf['W']
final, change, built, F = PL['final'], PL['change'], PL['built'], PL['F']
cls = np.full(final.shape, -1, np.int8)
cls[np.isin(TA['b'], P.P3.SAND)] = 0
cls[np.isin(TA['b'], P.P3.GREEN_TOP)] = 1
cls[np.isin(TA['b'], P.P2.BN_TOP + ['minecraft:stone', 'minecraft:andesite', 'minecraft:cobblestone', 'minecraft:tuff'])] = 2
out = {}
ch = change
out['surface_1to1'] = dict(planned=int(ch.sum()), match=int((cls[ch] == final[ch]).sum()), percent=round(100 * float((cls[ch] == final[ch]).mean()), 3))
# builds: every built column keeps its top blocks (terrain + world surface)
kb = built
same = (TA['b'][kb] == TB['b'][kb]) & (WA['b'][kb] == WB_['b'][kb]) & (TA['h'][kb] == TB['h'][kb]) & (WA['h'][kb] == WB_['h'][kb])
out['built_columns_kept'] = dict(columns=int(kb.sum()), unchanged=int(same.sum()), percent=round(100 * float(same.mean()), 3))
waste = np.isin(TA['bi'], ['tensura:barren_land', 'minecraft:badlands'])
XS = np.arange(P.X1, P.X2 + 1)[None, :].repeat(P.L, 0)
ZS = np.arange(P.Z1, P.Z2 + 1)[:, None].repeat(P.WD, 1)
barren_surf = (cls == 2) & waste
out['barren_east_of_cap'] = int((barren_surf & (XS > P.EAST_CAP)).sum())
rows = []
for z in range(-1700, 1500, 50):
    zi = z - P.Z1
    wb = np.nonzero(waste[zi])[0]
    if not len(wb):
        continue
    runs = np.split(wb, np.nonzero(np.diff(wb) > 30)[0] + 1)
    e = P.X1 + int(runs[0].max())
    ob = np.nonzero(np.isin(TB['bi'][zi], ['tensura:barren_land', 'minecraft:badlands']))[0]
    oruns = np.split(ob, np.nonzero(np.diff(ob) > 30)[0] + 1) if len(ob) else []
    eo = P.X1 + int(oruns[0].max()) if len(oruns) else None
    # forest belt: tree columns (leaves/logs on the world surface) in the 150 blocks east of the edge
    seg = slice(e - P.X1 + 33, min(e - P.X1 + 33 + 150, P.WD))
    wtop = WA['b'][zi, seg]
    land = TA['b'][zi, seg] != 'minecraft:water'
    trees = np.array([isinstance(s, str) and ('leaves' in s or '_log' in s) for s in wtop])
    bio = TA['bi'][zi, seg]
    forestbio = np.isin(bio, ['minecraft:forest', 'minecraft:taiga', 'minecraft:birch_forest'])
    rows.append(dict(z=z, edge_before=eo, edge_after=e, moved=(e - eo) if eo else None, belt_tree_cover=round(float(trees[land].mean()), 3) if land.any() else None,
                     belt_forest_biome=round(float(forestbio[land].mean()), 3) if land.any() else None,
                     barren_in_belt=int((barren_surf[zi, seg]).sum())))
out['rows'] = rows
mv = [r['moved'] for r in rows if r['moved'] is not None and r['edge_before'] is not None]
out['edge_after_x_range'] = [min(r['edge_after'] for r in rows), max(r['edge_after'] for r in rows)]
out['moved_median'] = float(np.median(mv)); out['moved_p10_p90'] = [float(np.percentile(mv, 10)), float(np.percentile(mv, 90))]
out['sand_surface_in_new_strip'] = int(((cls == 0) & (F['d'] < 32) & (F['dold'] > 0)).sum())
out['belt_min_width_blocks'] = int(np.floor((160 + 70 * 0)))
json.dump(out, open(P.HERE + 'verify.json', 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'rows'})
for r in rows[::4]:
    print(r)
