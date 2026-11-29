"""Read the live surface (terrain + world heightmaps: height, block, biome per column) of the job areas -> <tag>.npz.
python fetch.py before|after [eur|lub|link]"""
import sys, time, pickle
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C
AREAS = {'eur': (400, 850, 1700, 2310), 'lub': (-3700, -490, -3480, 90), 'link': (480, 440, 620, 650)}
tag = sys.argv[1]
names = sys.argv[2:] or list(AREAS)
for n in names:
    t = time.time()
    x1, z1, x2, z2 = AREAS[n]
    T = C.heightmap(x1, z1, x2, z2, 'terrain')
    Wd = C.heightmap(x1, z1, x2, z2, 'world')
    pickle.dump(dict(T=T, W=Wd, box=AREAS[n]), open(C.HERE + f'{tag}_{n}.pkl', 'wb'))
    print(tag, n, T['h'].shape, round(time.time() - t), 's', flush=True)
