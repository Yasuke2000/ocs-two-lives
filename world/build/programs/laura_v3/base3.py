"""laura_v3 base world: the live capture (before3.npz) with the laura_v2 cells of every part that no longer fits put
back to their pre-v2 state (laura_v2/before_blocks.npz = the bridge snapshots' content, verified 100 % by laura_v2),
only where the live cell still holds the v2 block (a later job's change is kept).  -> World object used by gen3.py"""
import sys
import numpy as np
from lv3 import *
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
import engine as E2

V2 = 'world/build/programs/laura_v2/'
AIR = 'minecraft:air'

# v3 zone (columns where every v2 part is undone): the massif + palace basin, the road / village corridor
def in_zone3(x, z):
    x = np.asarray(x); z = np.asarray(z)
    # a: NE of eurazania_road (the v2 houses SW of it stay); b: the massif west of the basin; c: the road corridor
    a = (x >= 1284) & (x <= 1484) & (z >= 924) & (z <= 1250) & ((z <= 1205) | (z < 1213 + 1.03 * (x - 1282) - 2))
    b = (x >= 1196) & (x < 1284) & (z >= 924) & (z <= 1149)
    c = (x >= 1330) & (x <= 1372) & (z > 1250) & (z <= 1345)
    return a | b | c


class World:
    def __init__(self, npz='before3.npz'):
        D = np.load(HERE + npz, allow_pickle=True)
        self.LIVE = D['arr']
        self.Y0, self.X0, self.Z0 = int(D['y0']), int(D['x0']), int(D['z0'])
        self.pal = [str(p) for p in D['pal']]
        self.pidx = {s: i for i, s in enumerate(self.pal)}
        self.NY, self.NZ, self.NX = self.LIVE.shape
        self.W = self.LIVE.copy()
        self.notes = []

    def pid(self, s):
        i = self.pidx.get(s)
        if i is None:
            i = self.pidx[s] = len(self.pal)
            self.pal.append(s)
            self._cat = None
        return i

    def cat_table(self):
        if getattr(self, '_cat', None) is None or len(self._cat) != len(self.pal):
            self._cat = np.array([E2.category(s) for s in self.pal], np.uint8)
        return self._cat

    def inside(self, x, y, z):
        return 0 <= x - self.X0 < self.NX and 0 <= y - self.Y0 < self.NY and 0 <= z - self.Z0 < self.NZ

    def get(self, x, y, z):
        return self.pal[self.W[y - self.Y0, z - self.Z0, x - self.X0]]

    def live(self, x, y, z):
        return self.pal[self.LIVE[y - self.Y0, z - self.Z0, x - self.X0]]

    def set(self, x, y, z, s):
        self.W[y - self.Y0, z - self.Z0, x - self.X0] = self.pid(s)

    def revert_v2(self):
        plan = load_pkl('plan.pkl', V2)
        BF = np.load(V2 + 'before_blocks.npz', allow_pickle=True)
        BA, by0, bx0, bz0, bpal = BF['arr'], int(BF['y0']), int(BF['x0']), int(BF['z0']), [str(p) for p in BF['pal']]
        moved, kept = [], []
        margins = []
        for s in plan['structs']:
            if s['name'] == 'palace':
                continue
            ox, oy, oz = s['origin']; w, h, l = s['size']
            xs = np.arange(ox, ox + w); zs = np.arange(oz, oz + l)
            XX, ZZ = np.meshgrid(xs, zs)
            if in_zone3(XX, ZZ).any():
                moved.append(s)
                margins.append((ox - 4, oz - 4, ox + w + 3, oz + l + 3))
            else:
                kept.append(s)
        n = n_skip = 0
        for (x, y, z), s in plan['edits'].items():
            zone = bool(in_zone3(x, z)) or any(a <= x <= c and b <= z <= d for a, b, c, d in margins)
            if not zone or not self.inside(x, y, z):
                continue
            live = self.live(x, y, z)
            if live.split('[')[0] != s.split('{')[0].split('[')[0]:
                n_skip += 1
                continue
            yi, zi, xi = y - by0, z - bz0, x - bx0
            if not (0 <= yi < BA.shape[0] and 0 <= zi < BA.shape[1] and 0 <= xi < BA.shape[2]):
                continue
            self.set(x, y, z, bpal[BA[yi, zi, xi]])
            n += 1
        self.v2_moved, self.v2_kept = moved, kept
        self.notes.append(f'v2 revert: {n} cells back to pre-v2, {n_skip} kept (changed after v2), '
                          f'{len(moved)} v2 structures undone, {len(kept)} kept')
        return n

    def heights(self):
        C = self.cat_table()[self.W]
        ys = np.arange(self.NY)[:, None, None]
        g = C == E2.CAT_GROUND
        self.G = np.where(g.any(0), np.where(g, ys, -1).max(0) + self.Y0, self.Y0)
        w = C == E2.CAT_WATER
        tw = np.where(w.any(0), np.where(w, ys, -1).max(0) + self.Y0, -999)
        self.WS = np.where(tw > self.G, tw, -999)
        nonair = C != E2.CAT_AIR
        self.TOP = np.where(nonair.any(0), np.where(nonair, ys, -1).max(0) + self.Y0, self.Y0)
        self.C3 = C
        return self.G
