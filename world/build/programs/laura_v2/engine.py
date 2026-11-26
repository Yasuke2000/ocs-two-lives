"""laura_v2 site engine: live block snapshot -> ground model -> pads (target surfaces) -> graded terrain + structures +
streets -> one edit dict {(x, y, z): state}. Used by gen.py (new capital) and farm.py (old site)."""
import math
import re
import numpy as np
from lv import *  # noqa: F401,F403
import common as C

AIRS = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
WATERS = {'minecraft:water', 'minecraft:bubble_column', 'minecraft:seagrass', 'minecraft:tall_seagrass', 'minecraft:kelp',
          'minecraft:kelp_plant'}
GROUND_KEYS = ('stone', 'dirt', 'grass_block', 'podzol', 'mud', 'clay', 'sand', 'gravel', 'andesite', 'diorite', 'granite',
               'tuff', 'deepslate', 'calcite', '_ore', 'dripstone_block', 'moss_block', 'dirt_path', 'farmland', 'mycelium',
               'cobblestone', 'obsidian', 'magma_block', 'terracotta', 'sandstone', 'bedrock', 'amethyst', 'raw_')
NOT_GROUND = ('_slab', '_stairs', '_wall', 'button', 'pressure_plate', 'stone_bricks', 'brick', 'polished', 'chiseled',
              'smooth_', 'cut_', 'pointed_dripstone')
PLANT_KEYS = ('short_grass', 'tall_grass', 'fern', 'dandelion', 'poppy', 'orchid', 'allium', 'bluet', 'tulip', 'daisy',
              'cornflower', 'lily_of_the_valley', 'sunflower', 'lilac', 'rose_bush', 'peony', 'dead_bush', 'sweet_berry_bush',
              'sugar_cane', 'bamboo', 'mushroom', 'sapling', 'lily_pad', 'snow', 'moss_carpet', 'pink_petals', 'torchflower',
              'pitcher', 'melon', 'pumpkin', 'azalea', 'leaf_litter', 'bush', 'firefly', 'cactus', 'wildflowers', 'grass')
LOG_KEYS = ('_log', '_wood', 'bee_nest', 'mangrove_roots', 'mushroom_stem', 'mushroom_block')
VINE_KEYS = ('vine', 'cocoa', 'glow_lichen', 'spore_blossom', 'hanging_roots')
CAT_AIR, CAT_GROUND, CAT_WATER, CAT_LAVA, CAT_LOG, CAT_LEAF, CAT_VINE, CAT_PLANT, CAT_BUILT = range(9)


def category(state):
    n = state.split('[')[0].split('{')[0]
    if n in AIRS:
        return CAT_AIR
    if n in WATERS:
        return CAT_WATER
    if n == 'minecraft:lava':
        return CAT_LAVA
    if n.endswith('_leaves'):
        return CAT_LEAF
    if n.startswith('minecraft:') and any(k in n for k in LOG_KEYS) and 'stripped' not in n:
        return CAT_LOG
    if any(k in n for k in VINE_KEYS):
        return CAT_VINE
    if n == 'minecraft:cobblestone_slab':   # eurazania_road half steps count as the road surface
        return CAT_GROUND
    if any(k in n for k in GROUND_KEYS) and not any(k in n for k in NOT_GROUND):
        return CAT_GROUND
    if any(k in n for k in PLANT_KEYS):
        return CAT_PLANT
    return CAT_BUILT


class Site:
    def __init__(self, npz):
        D = np.load(HERE + npz, allow_pickle=True)
        self.A = D['arr']; self.y0 = int(D['y0']); self.x0 = int(D['x0']); self.z0 = int(D['z0'])
        self.pal = list(D['pal'])
        self.cat = np.array([category(s) for s in self.pal], np.uint8)
        NY, NZ, NX = self.A.shape
        self.NY, self.NZ, self.NX = NY, NZ, NX
        C3 = self.cat[self.A]
        ys = np.arange(NY)[:, None, None]
        gmask = C3 == CAT_GROUND
        self.G = np.where(gmask.any(0), (np.where(gmask, ys, -1)).max(0) + self.y0, self.y0)   # top ground y
        wmask = C3 == CAT_WATER
        top_w = np.where(wmask.any(0), (np.where(wmask, ys, -1)).max(0) + self.y0, -999)
        self.WS = np.where(top_w > self.G, top_w, -999)      # water surface above the ground, else -999
        self.C3 = C3
        self.edits = {}
        self.pads = []         # dict(mask, y, slope, R, blend)
        self.lock = np.zeros((NZ, NX), bool)      # columns the terrain pass must not change
        self.walls = {}        # (x,z) -> (y_from, y_to, block-fn) masonry columns
        self.surface = {}      # (x,z) -> block for the top cell (streets, plaza)
        self.structs = []      # placed templates: dict(name, origin, size, blocks)
        self.reserved = np.zeros((NZ, NX), bool)  # footprints + streets (house placement)
        self.notes = []

    # ---------- access ----------
    def ix(self, x, z):
        return z - self.z0, x - self.x0

    def state(self, x, y, z):
        if (x, y, z) in self.edits:
            return self.edits[(x, y, z)]
        zi, xi = z - self.z0, x - self.x0
        yi = y - self.y0
        if yi < 0:
            return 'minecraft:stone'
        if yi >= self.NY:
            return 'minecraft:air'
        return self.pal[self.A[yi, zi, xi]]

    def orig(self, x, y, z):
        yi = y - self.y0
        if yi < 0:
            return 'minecraft:stone'
        if yi >= self.NY:
            return 'minecraft:air'
        return self.pal[self.A[yi, z - self.z0, x - self.x0]]

    def g(self, x, z):
        return int(self.G[z - self.z0, x - self.x0])

    def mask(self):
        return np.zeros((self.NZ, self.NX), bool)

    def coords(self):
        return np.meshgrid(np.arange(self.NX) + self.x0, np.arange(self.NZ) + self.z0)

    # ---------- pads ----------
    def add_pad(self, mask, y, slope=1.0, R=8, blend=True, kind=''):
        """mask: bool (NZ, NX) or array of target heights (int, -999 = not in pad)."""
        if mask.dtype == bool:
            Y = np.where(mask, int(y), -999)
        else:
            Y = mask
        self.pads.append(dict(Y=Y, slope=slope, R=R, blend=blend, kind=kind))

    def solve_terrain(self, noise_seed=7):
        NZ, NX = self.NZ, self.NX
        X, Z = self.coords()
        L = np.full((NZ, NX), -10 ** 6, float)
        U = np.full((NZ, NX), 10 ** 6, float)
        fixed = np.full((NZ, NX), -999)
        sl_noise = 1.0 + 0.35 * (C.vnoise(X, Z, 9.0, noise_seed) - 0.5)
        for p in self.pads:
            inpad = p['Y'] > -999
            if not inpad.any():
                continue
            fixed[inpad] = p['Y'][inpad]
            if not p['blend']:
                continue
            zz, xx = np.nonzero(inpad)
            # blend far enough that the bound runs out on the live ground (no step at the edge of the blend)
            ext = 0
            for (zq, xq) in zip(zz[::7], xx[::7]):
                win = self.G[max(zq - 12, 0):zq + 13, max(xq - 12, 0):xq + 13]
                ext = max(ext, int(np.abs(win - p['Y'][zq, xq]).max()))
            R = int(min(32, max(p['R'], ext / max(p['slope'], 0.5) + 3)))
            za, zb = max(zz.min() - R, 0), min(zz.max() + R + 1, NZ)
            xa, xb = max(xx.min() - R, 0), min(xx.max() + R + 1, NX)
            sub = inpad[za:zb, xa:xb]
            # boundary cells of the pad (with their heights)
            edge = sub & ~(np.roll(sub, 1, 0) & np.roll(sub, -1, 0) & np.roll(sub, 1, 1) & np.roll(sub, -1, 1))
            ez, ex = np.nonzero(edge)
            ey = p['Y'][za:zb, xa:xb][ez, ex].astype(float)
            WZ, WX = np.mgrid[za:zb, xa:xb]
            dmin = np.full(WZ.shape, 1e9); ylo = np.full(WZ.shape, -1e9); yhi = np.full(WZ.shape, 1e9)
            for k in range(0, len(ez), 256):
                dz = WZ[..., None] - (ez[k:k + 256] + za)
                dx = WX[..., None] - (ex[k:k + 256] + xa)
                d = np.sqrt(dz * dz + dx * dx)
                s = p['slope'] * sl_noise[za:zb, xa:xb][..., None]
                ylo = np.maximum(ylo, (ey[k:k + 256] - s * d).max(-1))
                yhi = np.minimum(yhi, (ey[k:k + 256] + s * d).min(-1))
                dmin = np.minimum(dmin, d.min(-1))
            out = (~sub) & (dmin <= R)
            Ls = L[za:zb, xa:xb]; Us = U[za:zb, xa:xb]
            Ls[out] = np.maximum(Ls[out], ylo[out])
            Us[out] = np.minimum(Us[out], yhi[out])
        G = self.G.astype(float)
        T = np.clip(G, L, U)
        conflict = L > U
        T[conflict] = np.round((L[conflict] + U[conflict]) / 2)
        T = np.round(T).astype(int)
        has = fixed > -999
        T[has] = fixed[has]
        T[self.lock & ~has] = self.G[self.lock & ~has]
        # never cut or fill a column that holds water (except pads that say so) or touches water from the side
        wet = self.WS > -999
        near_wet = wet | np.roll(wet, 1, 0) | np.roll(wet, -1, 0) | np.roll(wet, 1, 1) | np.roll(wet, -1, 1)
        keep = near_wet & ~has
        T[keep] = self.G[keep]
        self.T = T
        self.conflicts = int((conflict & ~has).sum())
        return T

    # ---------- terrain edits ----------
    def grade(self, top_block='minecraft:grass_block'):
        """terrain cells for every column whose target differs from the live ground; never overrides an edit made
        earlier (structures, masonry, posts, pond)"""
        T, G = self.T, self.G
        E = self.edits
        zz, xx = np.nonzero(T != G)
        n_cut = n_fill = 0
        steep = self.steep if hasattr(self, 'steep') else None
        for zi, xi in zip(zz, xx):
            x, z = xi + self.x0, zi + self.z0
            t, g = int(T[zi, xi]), int(G[zi, xi])
            top = top_block
            if steep is not None and steep[zi, xi]:
                r = hashf(x, t, z, 13)
                top = 'minecraft:stone' if r < 0.6 else ('minecraft:andesite' if r < 0.8 else 'minecraft:gravel')
            if t < g:
                for y in range(t + 1, g + 3):
                    c = self.cat[self.A[y - self.y0, zi, xi]] if y - self.y0 < self.NY else CAT_AIR
                    if y <= g or c in (CAT_PLANT, CAT_VINE):
                        if (x, y, z) not in E:
                            E[(x, y, z)] = 'minecraft:air'
                            n_cut += 1
                E.setdefault((x, t, z), top)
                if top == top_block:
                    for y in (t - 1, t - 2):
                        if self.cat[self.A[y - self.y0, zi, xi]] != CAT_GROUND or 'stone' in self.orig(x, y, z):
                            E.setdefault((x, y, z), 'minecraft:dirt')
            else:
                for y in range(g + 1, t):
                    if (x, y, z) not in E:
                        E[(x, y, z)] = 'minecraft:dirt' if t - y <= 3 else 'minecraft:stone'
                        n_fill += 1
                if g >= self.y0 and 'grass_block' in self.orig(x, g, z):
                    E.setdefault((x, g, z), 'minecraft:dirt')
                E.setdefault((x, t, z), top)
                for y in range(t + 1, t + 3):
                    if self.cat[self.A[min(y - self.y0, self.NY - 1), zi, xi]] in (CAT_PLANT, CAT_VINE):
                        E.setdefault((x, y, z), 'minecraft:air')
        # retaining walls: where our grading leaves a step of 2 or more to a neighbour, the face of the higher column is
        # dry-stone masonry (terrace walls), not a cut dirt cliff
        Tm = T.copy()
        wet = self.WS > -999
        lowN = Tm.copy()
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            nb = np.roll(Tm, sh, ax)
            lowN = np.minimum(lowN, nb)
        mod = (T != G)
        for p in self.pads:
            mod |= p['Y'] > -999
        ret = mod & (Tm - lowN >= 2) & ~wet
        self.retain = ret
        nret = 0
        soft = (None, 'minecraft:dirt', 'minecraft:stone', top_block, 'minecraft:air')
        for zi, xi in zip(*np.nonzero(ret)):
            x, z = xi + self.x0, zi + self.z0
            t, lo = int(Tm[zi, xi]), int(lowN[zi, xi])
            for y in range(lo + 1, t):
                if E.get((x, y, z)) in soft:
                    r = hashf(x, y, z, 17)
                    E[(x, y, z)] = ('minecraft:mossy_cobblestone' if r < 0.3 else 'minecraft:cobblestone' if r < 0.65
                                    else 'minecraft:stone_bricks' if r < 0.85 else 'minecraft:mossy_stone_bricks')
                    nret += 1
        self.n_retain = nret
        return n_cut, n_fill

    def support_pass(self, box=None):
        """after all edits: decay worldgen leaves left without a log, drop plants standing on nothing, vines with
        nothing to hang on, lanterns with nothing to hang from / stand on (the game would drop them)"""
        E = self.edits
        ks = np.array(list(E.keys()))
        x1, y1, z1 = ks.min(0) - 8; x2, y2, z2 = ks.max(0) + 8
        x1, z1, y1 = max(x1, self.x0), max(z1, self.z0), max(y1, self.y0)
        x2, z2, y2 = min(x2, self.x0 + self.NX - 1), min(z2, self.z0 + self.NZ - 1), min(y2, self.y0 + self.NY - 1)
        sl = (slice(y1 - self.y0, y2 - self.y0 + 1), slice(z1 - self.z0, z2 - self.z0 + 1), slice(x1 - self.x0, x2 - self.x0 + 1))
        A = self.A[sl].copy()
        pal = list(self.pal); pidx = {s: i for i, s in enumerate(pal)}
        for (x, y, z), s in E.items():
            if x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2:
                if s not in pidx:
                    pidx[s] = len(pal); pal.append(s)
                A[y - y1, z - z1, x - x1] = pidx[s]
        cat = np.array([category(s) for s in pal], np.uint8)
        persistent = np.array(['persistent=true' in s for s in pal])
        C3 = cat[A]
        logs = C3 == CAT_LOG
        leaves = (C3 == CAT_LEAF) & ~persistent[A]
        d = np.where(logs, 0, 99).astype(np.int16)
        allleaf = C3 == CAT_LEAF
        for k in range(1, 7):
            prev = d == k - 1
            nb = np.zeros_like(prev)
            nb[1:] |= prev[:-1]; nb[:-1] |= prev[1:]; nb[:, 1:] |= prev[:, :-1]; nb[:, :-1] |= prev[:, 1:]
            nb[:, :, 1:] |= prev[:, :, :-1]; nb[:, :, :-1] |= prev[:, :, 1:]
            d[nb & allleaf & (d == 99)] = k
        orphan = leaves & (d == 99)
        # only leaves that our edits orphaned (were attached before): compare with the snapshot
        C0 = self.cat[self.A[sl]]
        d0 = np.where(C0 == CAT_LOG, 0, 99).astype(np.int16)
        lf0 = C0 == CAT_LEAF
        for k in range(1, 7):
            prev = d0 == k - 1
            nb = np.zeros_like(prev)
            nb[1:] |= prev[:-1]; nb[:-1] |= prev[1:]; nb[:, 1:] |= prev[:, :-1]; nb[:, :-1] |= prev[:, 1:]
            nb[:, :, 1:] |= prev[:, :, :-1]; nb[:, :, :-1] |= prev[:, :, 1:]
            d0[nb & lf0 & (d0 == 99)] = k
        # worldgen leaves without a log within 6 (also the ones earlier jobs left floating) decay
        n = {'leaves': 0, 'plants': 0, 'vines': 0, 'lanterns': 0}
        for (y, z, x) in np.argwhere(orphan):
            E[(x + x1, y + y1, z + z1)] = 'minecraft:air'; n['leaves'] += 1
            C3[y, z, x] = CAT_AIR
        solidish = lambda c: c not in (CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_VINE)
        for it in range(60):
            changed = 0
            for (y, z, x) in np.argwhere(C3 == CAT_PLANT):
                if y == 0:
                    continue
                below = C3[y - 1, z, x]
                nm = pal[A[y, z, x]]
                if 'lily_pad' in nm:
                    continue
                if not solidish(below) and not (below == CAT_PLANT and ('upper' in nm or 'bamboo' in nm or 'sugar_cane' in nm)):
                    E[(x + x1, y + y1, z + z1)] = 'minecraft:air'; C3[y, z, x] = CAT_AIR; n['plants'] += 1; changed += 1
            for (y, z, x) in np.argwhere(C3 == CAT_VINE):
                nb = [C3[y + a, z + b, x + c] for a, b, c in ((1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
                      if 0 <= y + a < C3.shape[0] and 0 <= z + b < C3.shape[1] and 0 <= x + c < C3.shape[2]]
                if not any(solidish(q) or q == CAT_LEAF for q in nb) and not (y + 1 < C3.shape[0] and C3[y + 1, z, x] == CAT_VINE):
                    E[(x + x1, y + y1, z + z1)] = 'minecraft:air'; C3[y, z, x] = CAT_AIR; n['vines'] += 1; changed += 1
            if not changed:
                break
        for (x, y, z), s in list(E.items()):
            if 'lantern' in s and x1 < x < x2 and y1 < y < y2 and z1 < z < z2:
                if 'hanging=true' in s:
                    ab = C3[y + 1 - y1, z - z1, x - x1]
                    if ab in (CAT_AIR, CAT_WATER, CAT_PLANT):
                        E[(x, y, z)] = 'minecraft:air'; n['lanterns'] += 1
                else:
                    be = C3[y - 1 - y1, z - z1, x - x1]
                    if be in (CAT_AIR, CAT_WATER, CAT_PLANT):
                        E[(x, y, z)] = 'minecraft:air'; n['lanterns'] += 1
        return n

    # ---------- trees ----------
    def fell(self, disturbed):
        """fell every tree (26-connected log component) with a log in a disturbed column; then decay leaves that lose
        their log (distance > 6 through leaves), as the game would. disturbed: bool (NZ, NX)."""
        C3 = self.C3
        logs = C3 == CAT_LOG
        leaves = C3 == CAT_LEAF
        NY, NZ, NX = C3.shape
        dist3 = np.broadcast_to(disturbed[None], logs.shape)
        seeds = np.argwhere(logs & dist3)
        felled = np.zeros(logs.shape, bool)
        from collections import deque
        q = deque(map(tuple, seeds))
        for s in seeds:
            felled[tuple(s)] = True
        while q:
            y, z, x = q.popleft()
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        a, b, c = y + dy, z + dz, x + dx
                        if 0 <= a < NY and 0 <= b < NZ and 0 <= c < NX and logs[a, b, c] and not felled[a, b, c]:
                            felled[a, b, c] = True
                            q.append((a, b, c))

        def leaf_dist(src, lv):
            d = np.where(src, 0, 99).astype(np.int16)
            for k in range(1, 7):
                nb = np.zeros_like(src)
                prev = d == k - 1
                nb[1:] |= prev[:-1]; nb[:-1] |= prev[1:]
                nb[:, 1:] |= prev[:, :-1]; nb[:, :-1] |= prev[:, 1:]
                nb[:, :, 1:] |= prev[:, :, :-1]; nb[:, :, :-1] |= prev[:, :, 1:]
                d[nb & lv & (d == 99)] = k
            return d
        if not felled.any():
            return 0, 0
        ys, zs, xs = np.nonzero(felled)
        sl = (slice(max(ys.min() - 8, 0), ys.max() + 9), slice(max(zs.min() - 8, 0), zs.max() + 9),
              slice(max(xs.min() - 8, 0), xs.max() + 9))
        lv_ = leaves[sl]
        before = leaf_dist(logs[sl], lv_) <= 6
        after = leaf_dist(logs[sl] & ~felled[sl], lv_) <= 6
        decay = lv_ & before & ~after
        nlog = nlf = 0
        for (y, z, x) in np.argwhere(felled):
            self.edits.setdefault((x + self.x0, y + self.y0, z + self.z0), 'minecraft:air'); nlog += 1
        oy, oz, ox = sl[0].start, sl[1].start, sl[2].start
        for (y, z, x) in np.argwhere(decay):
            self.edits.setdefault((x + ox + self.x0, y + oy + self.y0, z + oz + self.z0), 'minecraft:air'); nlf += 1
        # vines / cocoa on felled logs or decayed leaves, and the vine chains below them
        rem = felled.copy()
        rem[sl] |= decay
        vines = C3 == CAT_VINE
        nb = np.zeros_like(rem)
        nb[:, 1:] |= rem[:, :-1]; nb[:, :-1] |= rem[:, 1:]; nb[:, :, 1:] |= rem[:, :, :-1]; nb[:, :, :-1] |= rem[:, :, 1:]
        nb[:-1] |= rem[1:]
        hit = nb & vines
        for k in range(40):
            down = np.zeros_like(hit); down[:-1] = hit[1:]
            new = hit | (down & vines)
            if (new == hit).all():
                break
            hit = new
        for (y, z, x) in np.argwhere(hit):
            self.edits.setdefault((x + self.x0, y + self.y0, z + self.z0), 'minecraft:air')
        return nlog, nlf

    # ---------- structures ----------
    def place(self, t, origin, label=None):
        ox, oy, oz = origin
        cells = {}
        for (x, y, z), s in t['blocks'].items():
            cells[(ox + x, oy + y, oz + z)] = s
        self.structs.append(dict(name=label or t['name'], template=t['name'], origin=list(origin), size=list(t['size']),
                                 cells=cells))
        return cells

    def write_structs(self):
        for s in self.structs:
            self.edits.update(s['cells'])

    def write_walls(self):
        for (x, z), (ya, yb, fn) in self.walls.items():
            for y in range(ya, yb + 1):
                self.edits[(x, y, z)] = fn(x, y, z)

    def write_surface(self):
        for k, b in self.surface.items():
            x, z = k[0], k[1]
            zi, xi = z - self.z0, x - self.x0
            t = int(self.T[zi, xi])
            if isinstance(b, tuple):          # (block, y) explicit
                self.edits[(x, b[1], z)] = b[0]
            else:
                self.edits[(x, t, z)] = b

    def diff(self):
        """only the cells whose state really changes"""
        out = {}
        for k, s in self.edits.items():
            x, y, z = k
            zi, xi, yi = z - self.z0, x - self.x0, y - self.y0
            if 0 <= zi < self.NZ and 0 <= xi < self.NX and 0 <= yi < self.NY:
                o = self.pal[self.A[yi, zi, xi]]
                if o == s or (o.split('[')[0] == s and '[' not in s and o.split('[')[0] in AIRS):
                    continue
            out[k] = s
        return out


def hashf(x, y, z, seed=0):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def masonry(x, y, z, seed=3):
    r = hashf(x, y, z, seed)
    if r < 0.14:
        return 'minecraft:mossy_stone_bricks'
    if r < 0.24:
        return 'minecraft:cracked_stone_bricks'
    return 'minecraft:stone_bricks'


def paving(x, y, z, seed=5):
    r = hashf(x, y, z, seed)
    if r < 0.40:
        return 'minecraft:cobblestone'
    if r < 0.62:
        return 'minecraft:stone_bricks'
    if r < 0.80:
        return 'minecraft:andesite'
    if r < 0.90:
        return 'minecraft:mossy_cobblestone'
    return 'minecraft:gravel'


def trail_mix(x, y, z, seed=11):
    r = hashf(x, y, z, seed)
    if r < 0.70:
        return 'minecraft:dirt_path'
    if r < 0.90:
        return 'minecraft:coarse_dirt'
    return 'minecraft:gravel'
