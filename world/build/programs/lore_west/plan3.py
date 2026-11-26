"""Lore west pass 3: Dagruel's wasteland moves to the western lobe (organic border around x -5300), buffer + forest belt to Lubelius,
sand squares at exclusion margins take the surrounding class.  cur3.pkl (live) -> plan3.pkl (+ plan3_target.png).
python plan3.py plan
"""
import sys, json, pickle, math
from collections import deque
import numpy as np
sys.path.insert(0, 'world/build/programs/lore_west')
import plan2 as P2

HERE = 'world/build/programs/lore_west/'
X1, X2, Z1, Z2 = P2.X1, P2.X2, P2.Z1, P2.Z2
L, WD = P2.L, P2.WD
W_ECO = 64.0
AMP3 = 70.0
import os
BAYS = bool(os.environ.get('BAYS'))
STATE = os.environ.get('STATE', 'cur3')
OUT = os.environ.get('OUT', 'plan3')
BORDER_C = -5300            # mean border; low-frequency wander +-130, mid +-40, warp +-70 (see fields3)
SAND = ['minecraft:sand', 'minecraft:red_sand', 'minecraft:sandstone']
GREEN_TOP = ['minecraft:grass_block', 'minecraft:podzol', 'minecraft:mycelium', 'minecraft:moss_block', 'minecraft:rooted_dirt']
BN_TOP = P2.BN_TOP
vn = P2.vnoise


def clip1(v):
    return np.clip((v - 0.5) * 3.0, -1, 1)


def smooth(d, w=W_ECO):
    t = np.clip(0.5 + d / w, 0, 1)
    return t * t * (3 - 2 * t)


def border_x(xs, zs):
    b = BORDER_C + 130 * clip1(vn(xs, zs, 650, 75)) + 40 * clip1(vn(xs, zs, 240, 76))
    if BAYS:   # pass 3b: westward green bays / forest tongues so the long middle stretch is not a near-straight line
        b = b - 240 * np.clip((vn(xs, zs, 380, 81) - 0.42) * 3.5, 0, 1)
    return b


def fields3(xs, zs):
    # new west border (own warp)
    wx = clip1(vn(xs, zs, 300, 71) * 0.65 + vn(xs, zs, 130, 72) * 0.35)
    wz = clip1(vn(xs, zs, 300, 73) * 0.65 + vn(xs, zs, 130, 74) * 0.35)
    xw, zw = xs + AMP3 * wx, zs + AMP3 * wz
    d = xw - border_x(xw, zw)                     # >0: east of the border (green side)
    rB = smooth(-d)
    # Coleus belt edge exactly as pass 2 (same warp, same line) so the belt ecotone keeps its shape
    wx2 = np.clip((vn(xs, zs, 220, 41) * 0.65 + vn(xs, zs, 110, 42) * 0.35 - 0.5) * 3.2, -1, 1)
    xw2 = xs + P2.AMP * wx2
    rS = P2.smooth(xw2 + 3620)
    rG = (1 - rB) * (1 - rS)
    tot = rG + rB + rS + 1e-6
    pG, pB = rG / tot, rB / tot
    u0 = vn(xs, zs, 18, 51) * 0.55 + vn(xs, zs, 7, 52) * 0.30 + vn(xs, zs, 3, 53) * 0.15
    u = P2.uniformize(u0, 0.5, 0.115)
    tgt = np.where(u < pG, 1, np.where(u < pG + pB, 2, 0)).astype(np.int8)
    wb = 110 + 90 * vn(xs, zs, 320, 77)          # forest belt width 110..200
    belt = (d > W_ECO / 2 - 8) & (d < W_ECO / 2 + wb)
    nb = 0.65 * vn(xs, zs, 56, 21) + 0.35 * vn(xs, zs, 20, 22)
    ng = vn(xs, zs, 18, 23) * 0.6 + vn(xs, zs, 7, 24) * 0.4
    return dict(tgt=tgt, d=d.astype(np.float32), rS=rS.astype(np.float32), belt=belt, badl=(nb > 0.69), gravel=(ng > 0.66) & ~(nb > 0.69),
                rnd=P2.coordhash(xs, zs, 5).astype(np.float32))


NATS = {'minecraft:' + n for n in """sand red_sand grass_block dirt coarse_dirt gravel stone andesite diorite granite calcite tuff sandstone water
 cactus coal_ore iron_ore copper_ore gold_ore redstone_ore lapis_ore emerald_ore diamond_ore deepslate deepslate_coal_ore deepslate_iron_ore deepslate_copper_ore
 seagrass tall_seagrass kelp kelp_plant clay lava mud podzol mycelium rooted_dirt red_sandstone terracotta orange_terracotta white_terracotta yellow_terracotta
 red_terracotta brown_terracotta light_gray_terracotta oak_log oak_leaves birch_log birch_leaves spruce_log spruce_leaves acacia_log acacia_leaves dark_oak_log
 dark_oak_leaves jungle_log jungle_leaves dripstone_block pointed_dripstone moss_block moss_carpet snow snow_block powder_snow ice packed_ice blue_ice
 amethyst_block smooth_basalt bedrock magma_block obsidian short_grass tall_grass dead_bush sugar_cane azalea_leaves flowering_azalea_leaves azalea
 flowering_azalea mangrove_log mangrove_leaves mangrove_roots cherry_log cherry_leaves bamboo sweet_berry_bush cobbled_deepslate infested_stone raw_iron_block
 fern large_fern dandelion poppy cornflower azure_bluet oxeye_daisy allium blue_orchid red_tulip orange_tulip white_tulip pink_tulip lily_of_the_valley
 sunflower lilac rose_bush peony pink_petals brown_mushroom red_mushroom pumpkin melon lily_pad bee_nest vine glow_lichen cave_vines cave_vines_plant
 hanging_roots big_dripleaf big_dripleaf_stem small_dripleaf sea_pickle bubble_column torchflower pitcher_plant
 brown_mushroom_block red_mushroom_block mushroom_stem""".split()} | {"tensura:hipokute_grass", "tensura:palm_leaves", "tensura:palm_log", "tensura:loose_dirt", "tensura:quicksand"}
FIELDS = ('tgt', 'd', 'rS', 'belt', 'badl', 'gravel', 'rnd')


def compute_fields():
    XS = np.arange(X1, X2 + 1)[None, :]
    out = {k: None for k in FIELDS}
    parts = {k: [] for k in FIELDS}
    for z in range(0, L, 300):
        zs = np.arange(Z1 + z, min(Z1 + z + 300, Z2 + 1))[:, None].repeat(WD, 1)
        f = fields3(XS.repeat(zs.shape[0], 0), zs)
        for k in FIELDS:
            parts[k].append(f[k])
    for k in FIELDS:
        out[k] = np.concatenate(parts[k], 0)
    return out


def sea_mask(water):
    lab = np.zeros(water.shape, np.int32)
    sea = np.zeros(water.shape, bool)
    nid = 0
    for z, x in zip(*np.nonzero(water)):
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
                if 0 <= nz < water.shape[0] and 0 <= nx < water.shape[1] and water[nz, nx] and not lab[nz, nx]:
                    lab[nz, nx] = nid
                    q.append((nz, nx))
                    comp.append((nz, nx))
        if len(comp) > 4000:
            zz, xx = zip(*comp)
            sea[list(zz), list(xx)] = True
    return sea


def orig_sandy():
    """Columns that were sand before lore west (before.pkl where it reaches, cur2.pkl = pass-2 input elsewhere)."""
    try:
        return np.load(HERE + 'orig3_sandy.npy')
    except FileNotFoundError:
        pass
    C = pickle.load(open(HERE + 'cur2.pkl', 'rb'))['T']['b']
    O = pickle.load(open(HERE + 'before.pkl', 'rb'))['T']
    oz, ox = O['z0'] - Z1, O['x0'] - X1
    C[oz:oz + O['b'].shape[0], ox:ox + O['b'].shape[1]] = O['b']
    s = np.isin(C, P2.SANDY)
    np.save(HERE + 'orig3_sandy.npy', s)
    return s


def enclosed(bm, max_hole=4000):
    """Columns fully enclosed (4-conn) by the 1-dilated footprint mask, holes <= max_hole columns: plazas and courts inside site walls."""
    from PIL import Image, ImageDraw
    closed = P2.dilate(bm, 1)
    im = Image.fromarray(closed.astype(np.int32), mode='I')
    ImageDraw.floodfill(im, (0, 0), 2)
    a = np.array(im)
    out = np.zeros(bm.shape, bool)
    k = 3
    while True:
        zz, xx = np.nonzero(a == 0)
        if not len(zz):
            break
        ImageDraw.floodfill(im, (int(xx[0]), int(zz[0])), k)
        a = np.array(im)
        m = a == k
        if m.sum() <= max_hole:
            out |= m
        k += 1
    return out & ~bm


if __name__ == '__main__':
    D = pickle.load(open(HERE + STATE + '.pkl', 'rb'))
    T, W = D['T'], D['W']
    B, BI, H, WB, WH = T['b'], T['bi'], T['h'], W['b'], W['h']
    del D
    OS = orig_sandy()
    old = pickle.load(open(HERE + 'plan.pkl', 'rb'))
    protect = old['protect']
    k1 = old['kind']                               # pass-1 kinds on the before.pkl grid; 3 = Lubelius/Coleus ecotone speckle (leave)
    eco1 = np.zeros((L, WD), bool)
    O = pickle.load(open(HERE + 'before.pkl', 'rb'))['T']
    oz, ox = O['z0'] - Z1, O['x0'] - X1
    eco1[oz:oz + k1.shape[0], ox:ox + k1.shape[1]] = (k1 == 3)
    A_lub_eco = np.zeros((L, WD), bool)
    A_lub_eco[oz:oz + k1.shape[0], ox:ox + k1.shape[1]] = old['eco_zone']
    del old, O, k1
    XS = np.arange(X1, X2 + 1)[None, :].repeat(L, 0)
    ZS = np.arange(Z1, Z2 + 1)[:, None].repeat(WD, 1)

    unknown = set(np.unique(B[~np.isin(B, list(NATS))]).tolist()) | set(np.unique(WB[~np.isin(WB, list(NATS))]).tolist())
    built = ~np.isin(B, list(NATS)) | ~np.isin(WB, list(NATS))
    def rect(x1, z1, x2, z2):
        return (XS >= x1) & (XS <= x2) & (ZS >= z1) & (ZS <= z2)
    Ep = np.zeros((L, WD), bool)
    for x1, z1, x2, z2, s in protect:
        Ep |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
    roads = json.load(open('pack/config/ttl/world/roads.json'))['roads']
    Er = np.zeros((L, WD), bool)
    for r in roads:
        pts = r['points']
        rad = int(math.ceil(r.get('half', 2)))
        for (xa, za, _, _), (xb, zb, _, _) in zip(pts, pts[1:]):
            if max(xa, xb) < X1 - 10 or min(xa, xb) > X2 + 10 or max(za, zb) < Z1 - 10 or min(za, zb) > Z2 + 10:
                continue
            n = max(1, int(max(abs(xb - xa), abs(zb - za))))
            for i in range(n + 1):
                xi, zi = int(round(xa + (xb - xa) * i / n)) - X1, int(round(za + (zb - za) * i / n)) - Z1
                if -rad <= xi < WD + rad and -rad <= zi < L + rad:
                    Er[max(0, zi - rad):max(0, zi + rad + 1), max(0, xi - rad):max(0, xi + rad + 1)] = True
    core = Er
    # road surface = dirt_path, built road blocks, and the road's coarse dirt / gravel / dirt inside the corridor; sand shoulders are not road
    Er = (B == 'minecraft:dirt_path') | (core & built) | (core & np.isin(B, ['minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:dirt']))
    water = (B == 'minecraft:water')
    sea = sea_mask(water)
    beach = P2.dilate(sea, 3)
    holes = enclosed(built & ~Er & (B != 'minecraft:dirt_path'))
    print('enclosed footprint columns (plazas/courts inside site walls)', int(holes.sum()))
    built = built | holes
    EX = P2.dilate(built & ~Er, 1) | Ep | Er | beach      # surface never touched (1-block margin around footprints, none along roads)
    ET = P2.dilate(built, 4) | P2.dilate(Ep, 3) | P2.dilate(Er, 2)      # no tree removal
    EP = ET | P2.dilate(water, 2)                                         # no tree planting
    F = compute_fields()
    tgt, rS = F['tgt'], F['rS']

    cur = np.full((L, WD), -1, np.int8)
    cur[np.isin(B, SAND)] = 0
    cur[np.isin(B, GREEN_TOP)] = 1
    cur[np.isin(B, BN_TOP)] = 2
    ok = ~EX & (cur >= 0)
    ch_g2b = ok & (cur == 1) & (tgt == 2)
    if STATE != 'cur3':    # delta run on a later live state: pass-3 green->barren columns (green in cur3) may go back to green
        B3 = pickle.load(open(HERE + 'cur3.pkl', 'rb'))['T']['b']
        OS = OS | np.isin(B3, GREEN_TOP)
        del B3
    ch_b2g = ok & (cur == 2) & (tgt == 1) & OS & ~eco1
    ch_b2s = ok & (cur == 2) & (tgt == 0) & OS & ~eco1 & ~A_lub_eco
    ch_sand = ok & (cur == 0) & (tgt > 0) & (rS < 0.02)
    change = ch_g2b | ch_b2g | ch_b2s | ch_sand
    final = np.where(change, tgt, cur).astype(np.int8)
    final[~ok] = -1
    # sanity: distance between barren and Lubelius' core

    bx = XS[final == 2]
    print('final barren max x', int(bx.max()) if bx.size else None)
    for zc in range(-1700, 1650, 150):
        m = (final == 2) & (ZS >= zc) & (ZS < zc + 150)
        print(f'  z {zc:5d}: barren max x', int(XS[m].max()) if m.any() else '-')
    print('changes g2b', int(ch_g2b.sum()), 'b2g', int(ch_b2g.sum()), 'b2s', int(ch_b2s.sum()), 'sand->', {t: int((ch_sand & (tgt == t)).sum()) for t in (1, 2)})
    leftover_barren_east = (cur == 2) & OS & (F['d'] > 40) & ~change
    print('leftover OS barren east of border (excluded or speckle):', int(leftover_barren_east.sum()))
    print('unknown (built) palette sample', sorted(unknown)[:80])
    # trees: which columns carry trees, which are judged for removal (barren side), green biome palette per column
    treeN = [b for b in set(np.unique(WB).tolist()) | set(np.unique(B).tolist()) if b and (('leaves' in b) or b.endswith('_log') or b.endswith('_wood'))]
    print('tree blocks', treeN)
    treecol = np.isin(WB, treeN) | np.isin(B, treeN)
    treezone = F['d'] < W_ECO / 2 + 4
    treework = P2.dilate(treecol & treezone & (tgt == 2) & ~ET, 6) & treecol
    print('tree columns', int(treecol.sum()), 'in work set', int(treework.sum()))
    gb = np.empty((L, WD), dtype=object)
    for z in range(0, L, 300):
        xs = XS[z:z + 300]; zs = ZS[z:z + 300]
        u, v = vn(xs, zs, 90, 31), vn(xs, zs, 55, 32)
        west = xs < (-4250 + (v - 0.5) * 140)
        g = np.full(xs.shape, 'minecraft:plains', dtype=object)
        g[u < 0.30] = 'minecraft:meadow'
        g[(u >= 0.30) & (u < 0.50) & (v > 0.30)] = 'minecraft:forest'
        g[west & (u < 0.55)] = 'minecraft:taiga'
        g[west & (u >= 0.55)] = 'minecraft:forest'
        g[west & (v > 0.88) & ~F['belt'][z:z + 300]] = 'minecraft:meadow'
        bz = F['belt'][z:z + 300] & ~west
        g[bz & (u < 0.5)] = 'minecraft:forest'
        g[bz & (u >= 0.5)] = 'minecraft:birch_forest'
        gb[z:z + 300] = g
    pickle.dump(dict(change=change, cur=cur, tgt=tgt, final=final, F=F, EX=EX, ET=ET, H=H, WH=WH, protect=protect, OS=OS,
                     ch=dict(g2b=ch_g2b, b2g=ch_b2g, b2s=ch_b2s, sand=ch_sand), water=water, built=built,
                     treecol_near=P2.dilate(treecol, 3), EP=EP, treezone=treezone, treework=treework, green_bio=gb, BI=BI, B=B),
                open(HERE + OUT + '.pkl', 'wb'), protocol=4)
    # preview: current state recoloured with the planned surface classes
    from PIL import Image
    img = np.zeros((L, WD, 3), np.uint8)
    img[:] = (90, 90, 90)
    img[water] = (50, 90, 190)
    col = {0: (230, 215, 150), 1: (96, 150, 60), 2: (120, 85, 55)}
    for c, v in col.items():
        img[final == c] = v
    img[(final == 1) & F['belt']] = (40, 100, 40)
    img[built] = (220, 0, 220)
    img[change & (final == 1) & ~F['belt']] = (140, 200, 90)
    img[change & (final == 2)] = (170, 110, 70)
    img[(cur == 0) & ~change & ~beach & ~water] = (255, 240, 0)
    Image.fromarray(img).resize((WD // 3, L // 3), Image.NEAREST).save(f'world/build/refs/lore_west/{OUT}_target.png')
    print('ok')
