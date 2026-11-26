"""Second biome pass: changed quarts whose surface lies below y 45 (ravine / sinkhole floors) kept the old biome after the
y 45..300 fill. Paint those quarts from (lowest surface - 6) to y 44.  python biomes_low.py place"""
import sys, json, pickle
import numpy as np
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C
P = json.load(open(C.HERE + 'plan.json'))
skip = {tuple(q) for v in json.load(open(C.HERE + 'live_mismatch.json')).values() for q in v}
A = {n: pickle.load(open(C.HERE + f'after_{n}.pkl', 'rb')) for n in ('eur', 'lub')}
st = C.load_state()
done = st.get('biome_low', {})
n = 0
for job in ('e3', 'e6', 'e5', 'lub'):
    T = A['lub' if job == 'lub' else 'eur']['T']; x0, z0 = T['x0'], T['z0']
    for x, z, o, b in P[job]:
        if (x, z) in skip or f'{x},{z}' in done:
            continue
        h = T['h'][z - z0:z - z0 + 4, x - x0:x - x0 + 4]
        lo = int(h.min())
        if lo >= 45:
            continue
        args = {"dim": "minecraft:overworld", "from": [x, max(-64, lo - 6), z], "to": [x + 3, 44, z + 3], "biome": b,
                "dry_run": sys.argv[1] != 'place'}
        try:
            C.B().post('biome', args)
            done[f'{x},{z}'] = [b, max(-64, lo - 6)]; n += 1
        except Exception as e:
            print('skip', x, z, str(e)[:80])
st = C.load_state(); st['biome_low'] = done; C.save_state(st)
print('low quarts painted', n, 'total', len(done))
