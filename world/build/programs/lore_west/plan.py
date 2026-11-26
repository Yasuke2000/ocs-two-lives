"""Lore-west plan: masks + per-column decisions from before.pkl -> plan.pkl. Pure numpy; nothing touches the world."""
import json, pickle, math
from collections import deque
import numpy as np

HERE = 'world/build/programs/lore_west/'
D = pickle.load(open(HERE + 'before.pkl', 'rb'))
T, W = D['T'], D['W']
X0, Z0 = T['x0'], T['z0']
H, B, BI = T['h'], T['b'], T['bi']
L, WD = H.shape
XS = np.arange(X0, X0 + WD)[None, :].repeat(L, 0)
ZS = np.arange(Z0, Z0 + L)[:, None].repeat(WD, 1)


def vnoise(scale, seed):
    """Smooth value noise in 0..1 over the whole grid (bilinear lattice, hashed)."""
    gx, gz = XS / scale, ZS / scale
    ix, iz = np.floor(gx).astype(np.int64), np.floor(gz).astype(np.int64)
    fx, fz = gx - ix, gz - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)

    def h(a, b):
        v = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        v = v ^ (v >> 16)
        return (v & 0xFFFF) / 65535.0
    a, b, c, d = h(ix, iz), h(ix + 1, iz), h(ix, iz + 1), h(ix + 1, iz + 1)
    return (a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz


def dilate(m, r):
    """Chebyshev dilation by r."""
    p = np.pad(m.astype(np.int32), ((r + 1, r), (r + 1, r)))
    c = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s[:L, :WD] > 0


def rect(x1, z1, x2, z2):
    return (XS >= x1) & (XS <= x2) & (ZS >= z1) & (ZS <= z2)


if __name__ == '__main__':
    NAT = {'minecraft:' + n for n in """sand red_sand grass_block dirt coarse_dirt gravel stone andesite diorite granite calcite tuff sandstone water
     cactus coal_ore iron_ore copper_ore gold_ore redstone_ore lapis_ore diamond_ore deepslate deepslate_coal_ore deepslate_iron_ore deepslate_copper_ore
     seagrass tall_seagrass kelp clay lava mud podzol red_sandstone terracotta orange_terracotta white_terracotta yellow_terracotta red_terracotta brown_terracotta
     light_gray_terracotta oak_log oak_leaves birch_log birch_leaves spruce_log spruce_leaves acacia_log acacia_leaves dark_oak_log dark_oak_leaves jungle_log jungle_leaves
     dripstone_block pointed_dripstone moss_block snow snow_block ice packed_ice blue_ice amethyst_block smooth_basalt bedrock magma_block obsidian
     short_grass tall_grass dead_bush sugar_cane azalea_leaves flowering_azalea_leaves mangrove_log cherry_log cherry_leaves bamboo sweet_berry_bush
     cobbled_deepslate infested_stone raw_iron_block""".split()}
    built = ~np.isin(B, list(NAT)) | ~np.isin(W['b'], list(NAT))
    Eb = dilate(built, 3)

    sel = json.load(open(HERE + 'boxes_raw.json'))
    boxes = [(x1, z1, x2, z2, s) for s, x1, z1, x2, z2, k in sel]
    for a, r, n in [((-3347, -609), 30, 'caravan'), ((-3563, -357), 30, 'mirror'), ((-3549, -561), 30, 'sandglass'), ((-3422, -656), 30, 'inn'),
                    ((-3520, -860), 40, 'coleus'), ((-3736, -790), 20, 'lubelius_anchor'), ((-4370, -902), 30, 'sacred'), ((-4200, -200), 40, 'heaven')]:
        boxes.append((a[0] - r, a[1] - r, a[0] + r, a[1] + r, n))
    protect = [(-3798, -252, -3778, -224, 'pitch_orchard'), (-3513, -252, -3494, -226, 'mud_lantern')]
    Es = np.zeros((L, WD), bool)
    for x1, z1, x2, z2, s in boxes:
        if (x2 - x1) * (z2 - z1) > 6000:
            continue  # sweeping path/road bounding boxes (sacred_mountain plateau path): the built-block detection covers the real blocks
        Es |= rect(x1 - 3, z1 - 3, x2 + 3, z2 + 3)
    Ep = np.zeros((L, WD), bool)
    for x1, z1, x2, z2, s in protect:
        Ep |= rect(x1 - 4, z1 - 4, x2 + 4, z2 + 4)

    roads = json.load(open('pack/config/ttl/world/roads.json'))['roads']
    Er = np.zeros((L, WD), bool)
    nroads = 0
    for r in roads:
        pts = r['points']
        rad = int(math.ceil(r.get('half', 2))) + 4
        hit = False
        for (xa, za, _, _), (xb, zb, _, _) in zip(pts, pts[1:]):
            if max(xa, xb) < X0 - 10 or min(xa, xb) > X0 + WD + 10 or max(za, zb) < Z0 - 10 or min(za, zb) > Z0 + L + 10:
                continue
            n = max(1, int(max(abs(xb - xa), abs(zb - za))))
            for i in range(n + 1):
                x = xa + (xb - xa) * i / n
                z = za + (zb - za) * i / n
                xi, zi = int(round(x)) - X0, int(round(z)) - Z0
                if -rad <= xi < WD + rad and -rad <= zi < L + rad:
                    Er[max(0, zi - rad):max(0, zi + rad + 1), max(0, xi - rad):max(0, xi + rad + 1)] = True
                    hit = True
        nroads += hit
    Er |= dilate(B == 'minecraft:dirt_path', 3)
    E = Eb | Es | Ep | Er
    E6 = dilate(E, 4)

    water = (B == 'minecraft:water')
    lab = np.zeros((L, WD), np.int32)
    sea = np.zeros((L, WD), bool)
    wz, wx = np.nonzero(water)
    nid = 0
    for z, x in zip(wz, wx):
        if lab[z, x]:
            continue
        nid += 1
        q = deque([(z, x)])
        lab[z, x] = nid
        comp = [(z, x)]
        while q:
            cz, cx = q.popleft()
            for dz, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nz, nx = cz + dz, cx + dx
                if 0 <= nz < L and 0 <= nx < WD and water[nz, nx] and not lab[nz, nx]:
                    lab[nz, nx] = nid
                    q.append((nz, nx))
                    comp.append((nz, nx))
        if len(comp) > 4000:
            for cz, cx in comp:
                sea[cz, cx] = True
    beach = dilate(sea, 3)

    A_dip = rect(-3950, -330, -3650, -150)
    A_lub = rect(-4700, -1100, -3640, -330) | A_dip
    A_circle = ((XS + 4200) ** 2 + (ZS + 200) ** 2 <= 250 ** 2) & (ZS >= -330) & ~A_lub
    A_band = rect(-6000, -1200, -4701, 400)
    A_waste = (A_band | A_circle) & ~A_lub
    A_belt = rect(-3650, -1000, -3330, -450)

    n_e = np.clip(0.5 + (0.6 * vnoise(14, 11) + 0.4 * vnoise(5, 12) - 0.5) * 2.4, 0, 1)
    n_m = vnoise(40, 13)
    t = np.clip((-3640 - XS) / 70.0, 0, 1)
    p_conv = np.clip(t + 0.9 * (n_m - 0.5), 0, 1)
    eco_zone = (XS > -3710) & A_lub
    lub_conv = A_lub & (~eco_zone | (n_e < p_conv))

    sandy = np.isin(B, ['minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone', 'minecraft:cactus'])
    ok = sandy & ~E & ~beach
    conv_lub = ok & lub_conv
    conv_waste = ok & A_waste
    kind = np.zeros((L, WD), np.int8)
    kind[conv_lub] = 1
    kind[conv_waste] = 2
    rng_ = np.random.default_rng(2026)
    hr0 = rng_.random((L, WD))
    p3 = 0.16 * np.sqrt(np.clip((-3640 - XS) / 60.0, 0, 1))
    kind[sandy & ok & eco_zone & ~lub_conv & (hr0 < p3) & (B != 'minecraft:cactus')] = 3  # ecotone: scattered coarse dirt on the remaining sand

    nb = 0.65 * vnoise(56, 21) + 0.35 * vnoise(20, 22)
    badl = nb > 0.69
    ng = vnoise(18, 23) * 0.6 + vnoise(7, 24) * 0.4
    gravel = (ng > 0.66) & ~badl
    rnd = rng_.random((L, WD))

    u, v = vnoise(90, 31), vnoise(55, 32)
    west = XS < (-4250 + (v - 0.5) * 140)
    bio = np.full((L, WD), 'minecraft:plains', dtype=object)
    bio[(u < 0.30)] = 'minecraft:meadow'
    bio[(u >= 0.30) & (u < 0.50) & (v > 0.30)] = 'minecraft:forest'
    bio[west & (u < 0.55)] = 'minecraft:taiga'
    bio[west & (u >= 0.55)] = 'minecraft:forest'
    bio[west & (v > 0.88)] = 'minecraft:meadow'

    pickle.dump(dict(E=E, E6=E6, beach=beach, sea=sea, kind=kind, badl=badl, gravel=gravel, rnd=rnd, bio=bio,
                     A_lub=A_lub, A_waste=A_waste, A_belt=A_belt, A_circle=A_circle, eco_zone=eco_zone, protect=protect, boxes=boxes),
                open(HERE + 'plan.pkl', 'wb'))
    print('roads hit', nroads, 'sea comps', nid)
    for name, m in [('lub area', A_lub), ('lub conv', conv_lub), ('waste area', A_waste), ('waste conv', conv_waste), ('E in lub', E & A_lub),
                    ('sandy&beach lub', sandy & beach & A_lub), ('sandy lub total', sandy & A_lub), ('sandy waste total', sandy & A_waste),
                    ('sandy excluded lub', sandy & E & A_lub), ('sandy excluded waste', sandy & E & A_waste)]:
        print(name, int(m.sum()))
