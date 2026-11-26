"""Source sync: reduce the live damargania_east snapshot (programs/damargania_east/after.pkl, the state after the 25/11 expansion)
to raster pixels (4x4 blocks): majority surface biome and surface-block class counts -> live_damargania.npz (overlays live_west.npz in x -5800..-4200)."""
import os, pickle, numpy as np, collections
os.chdir('C:/ttl/r2-src')
HERE = 'world/build/programs/'
d = pickle.load(open(HERE + 'damargania_east/after.pkl', 'rb'))['T']
x0, z0 = d['x0'], d['z0']
X0, Z0 = -7680, -6144
# crop to whole pixels
i0 = -((x0 - X0) % 4) % 4
ox = (4 - (x0 - X0) % 4) % 4
oz = (4 - (z0 - Z0) % 4) % 4
bi, b = d['bi'][oz:, ox:], d['b'][oz:, ox:]
L, W = bi.shape
L, W = L // 4 * 4, W // 4 * 4
bi, b = bi[:L, :W], b[:L, :W]
pi0, pj0 = (x0 + ox - X0) // 4, (z0 + oz - Z0) // 4
names = sorted(set(v for v in np.unique(bi.astype(str))))
idx = {n: k for k, n in enumerate(names)}
BI = np.vectorize(lambda s: idx[str(s)])(bi).astype(np.int16)
SAND = {'minecraft:sand', 'minecraft:sandstone', 'minecraft:red_sand', 'minecraft:smooth_sandstone'}
GREEN = {'minecraft:grass_block', 'minecraft:podzol', 'minecraft:moss_block', 'minecraft:farmland'}
BARREN = {'minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:dirt', 'minecraft:terracotta', 'minecraft:red_terracotta',
          'minecraft:orange_terracotta', 'minecraft:brown_terracotta', 'minecraft:light_gray_terracotta', 'minecraft:yellow_terracotta'}
def cls(s):
    return 1 if s in SAND else 2 if s in GREEN else 3 if s in BARREN else 4 if s == 'minecraft:water' else 0
C = np.vectorize(cls)(b).astype(np.int8)
h, w = L // 4, W // 4
B4 = BI.reshape(h, 4, w, 4).transpose(0, 2, 1, 3).reshape(h, w, 16)
C4 = C.reshape(h, 4, w, 4).transpose(0, 2, 1, 3).reshape(h, w, 16)
maj = np.zeros((h, w), np.int16)
for j in range(h):
    for i in range(w):
        maj[j, i] = np.bincount(B4[j, i]).argmax()
counts = np.stack([(C4 == k).sum(-1) for k in range(5)], -1).astype(np.int8)
np.savez_compressed(HERE + 'source_sync/live_damargania.npz', maj=maj, counts=counts, names=np.array(names), pi0=pi0, pj0=pj0)
print('pixels', maj.shape, 'origin px', pi0, pj0, 'biomes', len(names))
