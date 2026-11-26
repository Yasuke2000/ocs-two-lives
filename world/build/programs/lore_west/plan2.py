"""Lore west pass 2: organic borders. cur2.pkl (live state of the wide domain) + before.pkl (original sand) -> plan2.pkl.
Per originally-sandy, non-excluded column: target class 0 sand / 1 green / 2 barren from domain-warped, noise-mixed region scores.
python plan2.py fetch   (reads the live world into cur2.pkl)   |   python plan2.py plan
"""
import sys, json, pickle, math
from collections import deque
import numpy as np
sys.path.insert(0, 'world/build/programs/lore_west')

HERE = 'world/build/programs/lore_west/'
X1, X2, Z1, Z2 = [int(v) for v in open(HERE + 'domain.txt').read().split()]
L, WD = Z2 - Z1 + 1, X2 - X1 + 1
W_ECO = 64.0     # ecotone width (blocks) for every border
AMP = 50.0       # domain-warp amplitude
SAND = ['minecraft:sand', 'minecraft:red_sand']
SANDY = SAND + ['minecraft:sandstone', 'minecraft:cactus']
TERRA = ['minecraft:terracotta', 'minecraft:orange_terracotta', 'minecraft:red_terracotta', 'minecraft:brown_terracotta',
         'minecraft:light_gray_terracotta', 'minecraft:yellow_terracotta', 'minecraft:white_terracotta']
BN_TOP = ['minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:dirt'] + TERRA


def erf_vec(x):
    from math import erf
    return np.vectorize(erf)(x)


def vnoise(xs, zs, scale, seed):
    gx, gz = xs / scale, zs / scale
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


def uniformize(v, mean, std):
    """~uniform 0..1 from a smooth-noise value (gaussian-ish) via the normal CDF."""
    z = (v - mean) / (std * math.sqrt(2))
    return 0.5 * (1 + np.tanh(1.2 * z))  # tanh approximation of erf: close enough, keeps it vectorised


def coordhash(xs, zs, seed):
    v = (xs.astype(np.int64) * 374761393 + zs.astype(np.int64) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    v = v ^ (v >> 16)
    v = ((v * 2246822519) & 0xFFFFFFFF) ^ (v >> 15)
    return (v & 0xFFFFFF) / float(0x1000000)


def smooth(d):
    t = np.clip(0.5 + d / W_ECO, 0, 1)
    return t * t * (3 - 2 * t)


def fields(xs, zs):
    """-> dict of per-column fields for a band of the grid: target class, barren surface helpers."""
    wx = vnoise(xs, zs, 220, 41) * 0.65 + vnoise(xs, zs, 110, 42) * 0.35
    wz = vnoise(xs, zs, 220, 43) * 0.65 + vnoise(xs, zs, 110, 44) * 0.35
    wx = np.clip((wx - 0.5) * 3.2, -1, 1)
    wz = np.clip((wz - 0.5) * 3.2, -1, 1)
    xw, zw = xs + AMP * wx, zs + AMP * wz
    box1 = np.minimum(np.minimum(smooth(xw + 4700), smooth(-3640 - xw)), smooth(-330 - zw))
    dip = np.minimum(np.minimum(smooth(xw + 3950), smooth(-3650 - xw)), smooth(-150 - zw))
    dip_top = dip * smooth(zw + 420)
    rG = np.maximum(box1, dip_top)
    south = smooth(zw + 330) * smooth(-3600 - xw) * smooth(1500 - zw) * (1 - dip)
    rB = np.maximum(smooth(-4700 - xw), south)
    rS = smooth(xw + 3620)
    tot = rG + rB + rS + 1e-6
    pG, pB = rG / tot, rB / tot
    u0 = vnoise(xs, zs, 18, 51) * 0.55 + vnoise(xs, zs, 7, 52) * 0.30 + vnoise(xs, zs, 3, 53) * 0.15
    u = uniformize(u0, 0.5, 0.115)
    tgt = np.where(u < pG, 1, np.where(u < pG + pB, 2, 0)).astype(np.int8)
    nb = 0.65 * vnoise(xs, zs, 56, 21) + 0.35 * vnoise(xs, zs, 20, 22)
    ng = vnoise(xs, zs, 18, 23) * 0.6 + vnoise(xs, zs, 7, 24) * 0.4
    return dict(tgt=tgt, rG=rG.astype(np.float32), badl=(nb > 0.69), gravel=(ng > 0.66) & ~(nb > 0.69), rnd=coordhash(xs, zs, 5).astype(np.float32))


def dilate(m, r):
    Lh, Wh = m.shape
    p = np.pad(m.astype(np.int32), ((r + 1, r), (r + 1, r)))
    c = p.cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32)
    k = 2 * r + 1
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s[:Lh, :Wh] > 0


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'fetch':
        import lib
        T = lib.fetch(X1, Z1, X2, Z2, 'terrain')
        W = lib.fetch(X1, Z1, X2, Z2, 'world')
        pickle.dump(dict(T=T, W=W), open(HERE + 'cur2.pkl', 'wb'))
        print('fetched', T['h'].shape)
        sys.exit()
    D = pickle.load(open(HERE + 'cur2.pkl', 'rb'))
    T, W = D['T'], D['W']
    B, BI, H = T['b'], T['bi'], T['h']
    XS = np.arange(X1, X2 + 1)[None, :].repeat(L, 0)
    ZS = np.arange(Z1, Z2 + 1)[:, None].repeat(WD, 1)
    # original surface = live surface, overlaid with the pre-lore-west scan where we have it
    O = pickle.load(open(HERE + 'before.pkl', 'rb'))['T']
    oz, ox = O['z0'] - Z1, O['x0'] - X1
    OB = B.copy(); OBI = BI.copy()
    OB[oz:oz + O['b'].shape[0], ox:ox + O['b'].shape[1]] = O['b']
    OBI[oz:oz + O['b'].shape[0], ox:ox + O['b'].shape[1]] = O['bi']
    del O
    # exclusions (same recipe and margins as pass 1)
    old = pickle.load(open(HERE + 'plan.pkl', 'rb'))
    boxes, protect = old['boxes'], old['protect']
    del old
    NATS = {'minecraft:' + n for n in """sand red_sand grass_block dirt coarse_dirt gravel stone andesite diorite granite calcite tuff sandstone water
     cactus coal_ore iron_ore copper_ore gold_ore redstone_ore lapis_ore diamond_ore deepslate deepslate_coal_ore deepslate_iron_ore deepslate_copper_ore
     seagrass tall_seagrass kelp clay lava mud podzol red_sandstone terracotta orange_terracotta white_terracotta yellow_terracotta red_terracotta brown_terracotta
     light_gray_terracotta oak_log oak_leaves birch_log birch_leaves spruce_log spruce_leaves acacia_log acacia_leaves dark_oak_log dark_oak_leaves jungle_log jungle_leaves
     dripstone_block pointed_dripstone moss_block snow snow_block ice packed_ice blue_ice amethyst_block smooth_basalt bedrock magma_block obsidian
     short_grass tall_grass dead_bush sugar_cane azalea_leaves flowering_azalea_leaves mangrove_log cherry_log cherry_leaves bamboo sweet_berry_bush
     cobbled_deepslate infested_stone raw_iron_block fern dandelion poppy cornflower azure_bluet oxeye_daisy""".split()}
    nat = list(NATS)
    built = ~np.isin(B, nat) | ~np.isin(W['b'], nat)
    E = dilate(built, 3)
    del built

    def rect(x1, z1, x2, z2):
        return (XS >= x1) & (XS <= x2) & (ZS >= z1) & (ZS <= z2)
    for x1, z1, x2, z2, s in boxes:
        if (x2 - x1) * (z2 - z1) > 6000:
            continue
        E |= rect(x1 - 3, z1 - 3, x2 + 3, z2 + 3)
    for x1, z1, x2, z2, s in protect:
        E |= rect(x1 - 4, z1 - 4, x2 + 4, z2 + 4)
    roads = json.load(open('pack/config/ttl/world/roads.json'))['roads']
    Er = np.zeros((L, WD), bool)
    for r in roads:
        pts = r['points']
        rad = int(math.ceil(r.get('half', 2))) + 4
        for (xa, za, _, _), (xb, zb, _, _) in zip(pts, pts[1:]):
            if max(xa, xb) < X1 - 10 or min(xa, xb) > X2 + 10 or max(za, zb) < Z1 - 10 or min(za, zb) > Z2 + 10:
                continue
            n = max(1, int(max(abs(xb - xa), abs(zb - za))))
            for i in range(n + 1):
                xi, zi = int(round(xa + (xb - xa) * i / n)) - X1, int(round(za + (zb - za) * i / n)) - Z1
                if -rad <= xi < WD + rad and -rad <= zi < L + rad:
                    Er[max(0, zi - rad):max(0, zi + rad + 1), max(0, xi - rad):max(0, xi + rad + 1)] = True
    Er |= dilate(B == 'minecraft:dirt_path', 3)
    E |= Er
    del Er
    # sea / beach (large water bodies; beaches within 3 blocks stay sand)
    water = (OB == 'minecraft:water')
    lab = np.zeros((L, WD), np.int32)
    sea = np.zeros((L, WD), bool)
    wz_, wx_ = np.nonzero(water)
    nid = 0
    for z, x in zip(wz_.tolist(), wx_.tolist()):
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
    del lab, water
    ok = np.isin(OB, SANDY) & ~E & ~beach
    # fields band by band (memory)
    tgt = np.zeros((L, WD), np.int8); rG = np.zeros((L, WD), np.float32)
    badl = np.zeros((L, WD), bool); gravel = np.zeros((L, WD), bool); rnd = np.zeros((L, WD), np.float32)
    for z in range(0, L, 400):
        f = fields(XS[z:z + 400], ZS[z:z + 400])
        tgt[z:z + 400], rG[z:z + 400], badl[z:z + 400], gravel[z:z + 400], rnd[z:z + 400] = f['tgt'], f['rG'], f['badl'], f['gravel'], f['rnd']
    cur = np.full((L, WD), -1, np.int8)
    cur[np.isin(B, SANDY)] = 0
    cur[B == 'minecraft:grass_block'] = 1
    cur[np.isin(B, BN_TOP)] = 2
    change = ok & (cur >= 0) & (cur != tgt)
    final = np.where(ok & (cur >= 0), tgt, -1).astype(np.int8)    # class after the job (only for managed columns)
    final[ok & (cur < 0)] = -2                                       # managed but covered (tree trunk...): unchanged
    print('domain', X1, X2, Z1, Z2, 'ok', int(ok.sum()), 'change', int(change.sum()))
    for a in (0, 1, 2):
        for b2 in (0, 1, 2):
            if a != b2:
                print(' cur', a, '->', b2, int((change & (cur == a) & (tgt == b2)).sum()))
    pickle.dump(dict(ok=ok, tgt=tgt, cur=cur, change=change, final=final, rG=rG, badl=badl, gravel=gravel, rnd=rnd, E=E, beach=beach, OBI=OBI, BI=BI, B=B,
                     H=H, protect=protect), open(HERE + 'plan2.pkl', 'wb'))
