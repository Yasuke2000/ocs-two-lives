"""damargania_east: read the live strip (terrain + world heightmaps) -> <name>.pkl (undo/before snapshot of the surface).
python world/build/programs/damargania_east/fetch.py before|after"""
import os, sys, pickle, time
os.chdir('C:/ttl/r2-src')
os.environ.setdefault('TTL_LOCAL_DIR', 'C:/ttl/own-world')
sys.path.insert(0, 'world/build/programs/lore_west')
import lib
HERE = 'world/build/programs/damargania_east/'
X1, X2, Z1, Z2 = [int(v) for v in open(HERE + 'domain.txt').read().split()]
t = time.time()
T = lib.fetch(X1, Z1, X2, Z2, 'terrain')
W = lib.fetch(X1, Z1, X2, Z2, 'world')
pickle.dump(dict(T=T, W=W), open(HERE + sys.argv[1] + '.pkl', 'wb'), protocol=4)
print('fetched', sys.argv[1], T['h'].shape, round(time.time() - t), 's')
