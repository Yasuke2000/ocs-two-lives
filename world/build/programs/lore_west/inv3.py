"""Pass 3 inventory of cur3.pkl: surface/top/biome counts west of x -5000 and in the whole domain."""
import pickle, collections, sys
import numpy as np
HERE = 'world/build/programs/lore_west/'
D = pickle.load(open(HERE + 'cur3.pkl', 'rb'))
T, W = D['T'], D['W']
X0 = T['x0']
for name, xa, xb in (('west<-5000', -6400, -5000), ('mid -5000..-3650', -5000, -3650)):
    sl = np.s_[:, xa - X0:xb - X0]
    tb, wb, bi = T['b'][sl], W['b'][sl], T['bi'][sl]
    print('==', name)
    print('terrain', collections.Counter(tb.ravel()).most_common(40))
    top = wb[(W['h'][sl] != T['h'][sl])]
    print('world-top where differs', collections.Counter(top.ravel()).most_common(60))
    print('biomes', collections.Counter(bi.ravel()).most_common(40))
    print('tree cols', int(np.isin(top, [b for b in set(top.ravel()) if b and ('leaves' in b or '_log' in b)]).sum()))
