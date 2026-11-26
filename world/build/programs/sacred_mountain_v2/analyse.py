"""before_blocks.npz -> site.pkl: top ground G, water surface WS, built-cell mask summary, fluids"""
import sys, collections
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2'); sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_BUILT, CAT_GROUND, CAT_LOG, CAT_LEAF
D = np.load(HERE + 'before_blocks.npz', allow_pickle=True)
A, y0, x0, z0, pal = D['arr'], int(D['y0']), int(D['x0']), int(D['z0']), list(D['pal'])
cat = np.array([category(s) for s in pal], np.uint8)
C3 = cat[A]
NY = A.shape[0]
ys = np.arange(NY)[:, None, None]
g = C3 == CAT_GROUND
G = np.where(g.any(0), np.where(g, ys, -1).max(0) + y0, y0)
w = C3 == CAT_WATER
TW = np.where(w.any(0), np.where(w, ys, -1).max(0) + y0, -999)
WS = np.where(TW > G, TW, -999)
b = C3 == CAT_BUILT
bz = np.nonzero(b)
print('built cells', b.sum())
cnt = collections.Counter(pal[i] .split('[')[0] for i in A[b].ravel().tolist())
print(cnt.most_common(40))
# built bbox clusters (coarse)
bx = bz[2] + x0; bzz = bz[1] + z0; by = bz[0] + y0
print('built x', bx.min(), bx.max(), 'z', bzz.min(), bzz.max(), 'y', by.min(), by.max())
lav = C3 == CAT_LAVA
print('lava cells', lav.sum(), 'water cells', w.sum())
if lav.sum():
    lz = np.nonzero(lav); print('lava sample', list(zip(lz[2][:10] + x0, lz[0][:10] + y0, lz[1][:10] + z0)))
save_pkl(dict(G=G, WS=WS, x0=x0, z0=z0, y0=y0), 'site.pkl')
