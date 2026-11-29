"""Before/after surface + biome counts per area and images. python verify.py <after_name>"""
import sys, pickle, json, collections
import numpy as np
sys.path.insert(0, 'world/build/programs/lore_west')
import render
HERE = 'world/build/programs/lore_west/'
after = sys.argv[1]
b = pickle.load(open(HERE + 'before.pkl', 'rb'))['T']
a = pickle.load(open(HERE + after + '.pkl', 'rb'))['T']
aw = pickle.load(open(HERE + after + '.pkl', 'rb'))['W']
PL = pickle.load(open(HERE + 'plan.pkl', 'rb'))
X0, Z0 = b['x0'], b['z0']
areas = {'lubelius_temperate': PL['A_lub'], 'dagruel_band_and_tower': PL['A_waste'], 'coleus_belt_untouched': PL['A_belt'],
         'tower_circle_r250': PL['A_circle']}
out = {}
for n, m in areas.items():
    r = {'columns': int(m.sum())}
    for key, T in (('before', b), ('after', a)):
        sb = collections.Counter(T['b'][m]); bi = collections.Counter(T['bi'][m])
        r[key] = {'surface': dict(sb.most_common(14)), 'biomes': dict(bi.most_common(12))}
    out[n] = r
    print(n, r['columns'])
    for k in ('before', 'after'):
        print('  ', k, 'sand', sum(v for kk, v in r[k]['surface'].items() if 'sand' in kk and 'stone' not in kk), r[k]['surface'])
        print('  ', k, r[k]['biomes'])
# unintended changes: columns outside both areas whose surface block changed
chg = (a['b'] != b['b'])
inside = PL['A_lub'] | PL['A_waste']
print('surface changed outside areas:', int((chg & ~inside).sum()), ' changed inside E (excluded):', int((chg & PL['E'] & inside).sum()))
# changed columns whose before-surface was not sand-like (should be only plants/trees above: these are not surface changes)
nonsand = chg & ~np.isin(b['b'], ['minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone', 'minecraft:cactus'])
print('changed surface from a non sandy block:', int(nonsand.sum()), collections.Counter(zip(b['b'][nonsand], a['b'][nonsand])).most_common(8))
json.dump(out, open(HERE + 'verify_counts.json', 'w'), indent=1)
