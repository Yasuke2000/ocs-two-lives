import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
import numpy as np
from engine import Site, CAT_BUILT, CAT_GROUND
S = Site('../lubelius_v2/before_blocks.npz')
C3 = S.C3
built = (C3 == CAT_BUILT).any(0)
# precinct box
def box(m, x1, z1, x2, z2):
    return m[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1]
pb = box(built, -3830, -870, -3650, -700)
zz, xx = np.nonzero(pb)
print('built in precinct window: x', xx.min() - 3830, xx.max() - 3830, 'z', zz.min() - 870, zz.max() - 870)
# rows: x-extent of built per z (every 4)
for z in range(-870, -700, 4):
    r = np.nonzero(box(built, -3830, z, -3650, z)[0])[0]
    if len(r):
        segs = np.split(r, np.nonzero(np.diff(r) > 1)[0] + 1)
        print(z, [(int(s[0]) - 3830, int(s[-1]) - 3830) for s in segs][:8])
# top-built height per column near the west gate
print('G at temple west', S.g(-3806, -790), 'G at east', S.g(-3670, -790))
