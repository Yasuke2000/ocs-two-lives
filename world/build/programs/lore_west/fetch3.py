"""Lore west pass 3: read the live wide domain (terrain + world heightmaps) -> <name>.pkl.  python fetch3.py cur3"""
import sys, pickle, time
sys.path.insert(0, 'world/build/programs/lore_west')
import lib
HERE = 'world/build/programs/lore_west/'
X1, X2, Z1, Z2 = [int(v) for v in open(HERE + 'domain.txt').read().split()]
t = time.time()
T = lib.fetch(X1, Z1, X2, Z2, 'terrain')
W = lib.fetch(X1, Z1, X2, Z2, 'world')
pickle.dump(dict(T=T, W=W), open(HERE + sys.argv[1] + '.pkl', 'wb'))
print('fetched', sys.argv[1], T['h'].shape, round(time.time() - t), 's')
