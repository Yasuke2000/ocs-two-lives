"""laura_inn: live capture of the inn house's box (Row B house 1, iberian_medium_house_4) with full block states.
python world/build/programs/laura_quarter/inn_read.py <out.npz>   (x 1318..1336, z 1366..1390, y 70..90)"""
import sys
import numpy as np
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *

BOX = (1318, 70, 1366, 1336, 90, 1390)
x1, y1, z1, x2, y2, z2 = BOX
d = B().get("region", dim="minecraft:overworld", x1=x1, y1=y1, z1=z1, x2=x2, y2=y2, z2=z2, mode="blocks", load="true")
pal = list(d['palette']) + ['?unloaded']
flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
arr = flat.reshape(y2 - y1 + 1, z2 - z1 + 1, x2 - x1 + 1).astype(np.uint16)
np.savez_compressed(HERE + sys.argv[1], arr=arr, y0=y1, x0=x1, z0=z1, pal=np.array(pal, dtype=object))
print('read', arr.shape, 'palette', len(pal))
