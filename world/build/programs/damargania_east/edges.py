"""print per z row: live barren edge (dense barren, biome barren_land/badlands), old border line, new border line"""
import os, sys, pickle
import numpy as np
os.chdir('C:/ttl/r2-src')
sys.path.insert(0, 'world/build/programs/damargania_east')
import plan as P
PL = pickle.load(open(P.HERE + (sys.argv[1] if len(sys.argv) > 1 else 'plan.pkl'), 'rb'))
BI, F, final = PL['BI'], PL['F'], PL['final']
waste = np.isin(BI, ['tensura:barren_land', 'minecraft:badlands'])
for z in range(-1700, 1500, 100):
    zi = z - P.Z1
    row = waste[zi]
    xs = np.nonzero(row)[0]
    # edge = east end of the westmost long barren run
    edge = None
    if len(xs):
        run = np.split(xs, np.nonzero(np.diff(xs) > 20)[0] + 1)
        edge = P.X1 + run[0].max()
    d, dold = F['d'][zi], F['dold'][zi]
    bnew = P.X1 + int(np.argmin(np.abs(d))) if (np.abs(d) < 3).any() else None
    bold = P.X1 + int(np.argmin(np.abs(dold))) if (np.abs(dold) < 3).any() else None
    fb = np.nonzero(final[zi] == 2)[0]
    fr = np.split(fb, np.nonzero(np.diff(fb) > 20)[0] + 1) if len(fb) else []
    print(z, 'live edge', edge, 'old line', bold, 'new line', bnew, 'planned barren run end', P.X1 + fr[0].max() if len(fr) else None)
