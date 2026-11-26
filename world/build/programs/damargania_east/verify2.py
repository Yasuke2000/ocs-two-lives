"""damargania_east verification 2 on the live captures: edge per z (east end of the last barren run >= 12 columns,
barren surface in a barren biome), barren east of the cap, sand left in the new strip by cause.
python -u world/build/programs/damargania_east/verify2.py -> verify2.json"""
import os, sys, json, pickle
import numpy as np
os.chdir('C:/ttl/r2-src')
sys.path.insert(0, 'world/build/programs/damargania_east')
import plan as P
A = pickle.load(open(P.HERE + 'after.pkl', 'rb'))['T']
Bf = pickle.load(open(P.HERE + 'before.pkl', 'rb'))['T']
F = P.compute_fields()
BAR = P.P2.BN_TOP + ['minecraft:stone', 'minecraft:andesite', 'minecraft:cobblestone', 'minecraft:tuff']


def barren(T):
    return np.isin(T['b'], BAR) & np.isin(T['bi'], ['tensura:barren_land', 'minecraft:badlands'])


ba, bb = barren(A), barren(Bf)


def edge(row):
    x = np.nonzero(row)[0]
    if not len(x):
        return None
    runs = np.split(x, np.nonzero(np.diff(x) > 1)[0] + 1)
    good = [r for r in runs if len(r) >= 12]
    return P.X1 + int(good[-1].max()) if good else None


res = []
for z in range(-1650, 1450, 25):
    zi = z - P.Z1
    ea, eb = edge(ba[zi]), edge(bb[zi])
    if ea is not None:
        res.append(dict(z=z, before=eb, after=ea, moved=(ea - eb) if eb is not None else None))
mv = [r['moved'] for r in res if r['moved'] is not None]
XS = np.arange(P.X1, P.X2 + 1)[None, :].repeat(P.L, 0)
ZS = np.arange(P.Z1, P.Z2 + 1)[:, None].repeat(P.WD, 1)
e = ba & (XS > P.EAST_CAP)
sand = np.isin(A['b'], ['minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone']) & (F['d'] < 32) & (F['dold'] > 0)
water = A['b'] == 'minecraft:water'
nearw = P.P2.dilate(water, 3)
out = dict(rows=len(res), edge_after_x=[min(r['after'] for r in res), max(r['after'] for r in res)],
           moved_median=float(np.median(mv)), moved_p10=float(np.percentile(mv, 10)), moved_p90=float(np.percentile(mv, 90)),
           moved_min=int(min(mv)), moved_max=int(max(mv)), small_moves=[r for r in res if r['moved'] is not None and r['moved'] < 200],
           barren_east_of_cap=int(e.sum()), barren_east_of_cap_at=list(zip(XS[e][:10].tolist(), ZS[e][:10].tolist())),
           sand_in_strip=int(sand.sum()), sand_within_3_of_water=int((sand & nearw).sum()),
           sand_away_from_water_at=list(zip(XS[sand & ~nearw][::100].tolist(), ZS[sand & ~nearw][::100].tolist()))[:20],
           per_z=res)
json.dump(out, open(P.HERE + 'verify2.json', 'w'), indent=1)
print({k: v for k, v in out.items() if k != 'per_z'})
