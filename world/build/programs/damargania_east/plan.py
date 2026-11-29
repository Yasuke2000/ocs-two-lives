"""damargania_east (25/11/2026): Dagruel's wasteland grows ~250-350 blocks east along its whole length.
before.pkl (live strip x -5800..-4200, z -1800..1650, fetch.py) -> plan.pkl (+ refs/damargania_east/plan_target.png).

Border = the lore_west pass-3b line (plan3.border_x with its westward bays, same domain warp amp 70) moved east by
SHIFT(x, z) = 300 +- 50 (value noise, wavelength 520), clamped so no barren column lies east of x -4730 (Lubelius' west
edge -4700 keeps a margin). Same 64-block noise-mixed ecotone and barren surface recipe as pass 3, plus rocky patches
(stone / andesite / tuff / cobblestone, ~7 %). A forest belt 160..230 blocks wide (>= 150 everywhere) runs east of the
ecotone; it is planted where the live ground has no trees yet.
Exclusions (never touched): built footprints (non-natural blocks + plazas they enclose) + BUF blocks of original ground,
protected r2 boxes and receipt boxes + 6, road surfaces + 2, water, sea beaches (3); trees also kept within 5 of builds.
python world/build/programs/damargania_east/plan.py
"""
import os, sys, json, pickle, math, glob
import numpy as np
os.chdir('C:/ttl/r2-src')
os.environ['BAYS'] = '1'
sys.path.insert(0, 'world/build/programs/lore_west')
import plan2 as P2
import plan3 as P3

HERE = 'world/build/programs/damargania_east/'
X1, X2, Z1, Z2 = [int(v) for v in open(HERE + 'domain.txt').read().split()]
L, WD = Z2 - Z1 + 1, X2 - X1 + 1
W_ECO = 64.0
SHIFT_MEAN, SHIFT_AMP = 300.0, 50.0
EAST_CAP = -4730          # no barren column east of this x (border + W_ECO/2 <= cap)
BUF = 4                   # original ground kept round every built footprint
vn = P2.vnoise
clip1 = P3.clip1


def shift(xs, zs):
    return SHIFT_MEAN + SHIFT_AMP * clip1(vn(xs, zs, 520, 95) * 0.7 + vn(xs, zs, 190, 96) * 0.3)


def old_field(xs, zs):
    """lore_west pass 3b border field (plan3: warp amp 70 + border_x with bays): > 0 east of the live border."""
    wx = clip1(vn(xs, zs, 300, 71) * 0.65 + vn(xs, zs, 130, 72) * 0.35)
    wz = clip1(vn(xs, zs, 300, 73) * 0.65 + vn(xs, zs, 130, 74) * 0.35)
    xw, zw = xs + P3.AMP3 * wx, zs + P3.AMP3 * wz
    return xw - P3.border_x(xw, zw)


def fields(xs, zs):
    dold = old_field(xs, zs)
    d = old_field(xs - shift(xs, zs), zs)              # the whole old field read SHIFT blocks west = the line moved east
    wx = clip1(vn(xs, zs, 300, 71) * 0.65 + vn(xs, zs, 130, 72) * 0.35)
    d = np.maximum(d, xs + P3.AMP3 * wx - (EAST_CAP - W_ECO / 2))   # cap (warped, so no straight seam)
    pB = P3.smooth(-d)
    u0 = vn(xs, zs, 18, 51) * 0.55 + vn(xs, zs, 7, 52) * 0.30 + vn(xs, zs, 3, 53) * 0.15
    u = P2.uniformize(u0, 0.5, 0.115)
    tgt = np.where(u < pB, 2, 1).astype(np.int8)
    tgt[xs > EAST_CAP] = 1
    wb = 160 + 70 * vn(xs, zs, 320, 77)                # forest belt width 160..230
    belt = (d > W_ECO / 2 - 8) & (d < W_ECO / 2 + wb)
    nb = 0.65 * vn(xs, zs, 56, 21) + 0.35 * vn(xs, zs, 20, 22)
    ng = vn(xs, zs, 18, 23) * 0.6 + vn(xs, zs, 7, 24) * 0.4
    nr = vn(xs, zs, 23, 97) * 0.6 + vn(xs, zs, 9, 98) * 0.4
    badl = nb > 0.69
    gravel = (ng > 0.66) & ~badl
    rock = (nr > 0.70) & ~badl & ~gravel
    return dict(tgt=tgt, d=d.astype(np.float32), dold=dold.astype(np.float32), belt=belt, badl=badl, gravel=gravel, rock=rock,
                rnd=P2.coordhash(xs, zs, 5).astype(np.float32), rS=np.zeros(xs.shape, np.float32))


FIELDS = ('tgt', 'd', 'dold', 'belt', 'badl', 'gravel', 'rock', 'rnd', 'rS')


def compute_fields():
    XS = np.arange(X1, X2 + 1)[None, :]
    parts = {k: [] for k in FIELDS}
    for z in range(0, L, 300):
        zs = np.arange(Z1 + z, min(Z1 + z + 300, Z2 + 1))[:, None].repeat(WD, 1)
        f = fields(XS.repeat(zs.shape[0], 0), zs)
        for k in FIELDS:
            parts[k].append(f[k])
    return {k: np.concatenate(parts[k], 0) for k in FIELDS}


def odilate(m, r):
    """octagonal dilation by r (alternating 4- and 8-neighbour steps): no square halo round a footprint"""
    c = m.copy()
    for k in range(r):
        n = c.copy()
        n[1:] |= c[:-1]; n[:-1] |= c[1:]; n[:, 1:] |= c[:, :-1]; n[:, :-1] |= c[:, 1:]
        if k % 2:
            n[1:, 1:] |= c[:-1, :-1]; n[:-1, :-1] |= c[1:, 1:]; n[1:, :-1] |= c[:-1, 1:]; n[:-1, 1:] |= c[1:, :-1]
        c = n
    return c


def receipt_boxes():
    out = []

    def walk(o, src):
        if isinstance(o, dict):
            f = o.get('from') or o.get('min'); t = o.get('to') or o.get('max')
            if isinstance(f, list) and isinstance(t, list) and len(f) == 3 and len(t) == 3 and all(isinstance(v, (int, float)) for v in f + t):
                out.append((min(f[0], t[0]), min(f[2], t[2]), max(f[0], t[0]), max(f[2], t[2]), src))
            for v in o.values():
                walk(v, src)
        elif isinstance(o, list):
            for v in o:
                walk(v, src)
    for f in glob.glob('world/build/receipts/*.json'):
        if os.path.basename(f).startswith(('damargania_east', 'lore_west', 'fix_eurazania', 'probe', 'magicule')):
            continue          # area passes, not build boxes
        try:
            walk(json.load(open(f, encoding='utf-8')), os.path.basename(f))
        except Exception:
            pass
    man = json.load(open('C:/ttl/r2-import/manifest.json', encoding='utf-8'))
    for p in man['policy']['placements']:
        b = p['box']
        out.append((min(b[0], b[2]), min(b[1], b[3]), max(b[0], b[2]), max(b[1], b[3]), 'protected:' + p['id']))
    return [b for b in out if b[2] >= X1 - 10 and b[0] <= X2 + 10 and b[3] >= Z1 - 10 and b[1] <= Z2 + 10]


if __name__ == '__main__':
    D = pickle.load(open(HERE + 'before.pkl', 'rb'))
    T, W = D['T'], D['W']
    B, BI, H, WB, WH = T['b'], T['bi'], T['h'], W['b'], W['h']
    del D
    XS = np.arange(X1, X2 + 1)[None, :].repeat(L, 0)
    ZS = np.arange(Z1, Z2 + 1)[:, None].repeat(WD, 1)
    NATS = P3.NATS | {'minecraft:stripped_oak_log', 'minecraft:stripped_birch_log', 'minecraft:stripped_spruce_log',
                      'minecraft:stripped_dark_oak_log', 'minecraft:stripped_acacia_log', 'minecraft:stripped_jungle_log'}
    built = ~np.isin(B, list(NATS)) | ~np.isin(WB, list(NATS))
    built &= B != None  # noqa: E711
    boxes = receipt_boxes()
    Ep = np.zeros((L, WD), bool)
    for x1, z1, x2, z2, s in boxes:
        Ep |= (XS >= x1 - 6) & (XS <= x2 + 6) & (ZS >= z1 - 6) & (ZS <= z2 + 6)
    roads = json.load(open('pack/config/ttl/world/roads.json', encoding='utf-8'))['roads']
    core = np.zeros((L, WD), bool)
    for r in roads:
        pts = r['points']
        rad = int(math.ceil(r.get('half', 2)))
        for (xa, za, *_), (xb, zb, *_) in zip(pts, pts[1:]):
            if max(xa, xb) < X1 - 10 or min(xa, xb) > X2 + 10 or max(za, zb) < Z1 - 10 or min(za, zb) > Z2 + 10:
                continue
            n = max(1, int(max(abs(xb - xa), abs(zb - za))))
            for i in range(n + 1):
                xi, zi = int(round(xa + (xb - xa) * i / n)) - X1, int(round(za + (zb - za) * i / n)) - Z1
                if -rad <= xi < WD + rad and -rad <= zi < L + rad:
                    core[max(0, zi - rad):max(0, zi + rad + 1), max(0, xi - rad):max(0, xi + rad + 1)] = True
    Er = (B == 'minecraft:dirt_path') | (core & built) | (core & np.isin(B, ['minecraft:coarse_dirt', 'minecraft:gravel', 'minecraft:dirt']))
    water = B == 'minecraft:water'
    sea = P3.sea_mask(water)
    beach = P2.dilate(sea, 3)
    holes = P3.enclosed(built & ~Er & (B != 'minecraft:dirt_path'))
    built = built | holes
    print('built columns', int(built.sum()), 'enclosed', int(holes.sum()), 'boxes', len(boxes), flush=True)
    bb = built & ~Er
    nz = vn(XS, ZS, 6, 99)
    halo = odilate(bb, BUF - 1) | (odilate(bb, BUF + 2) & (nz > 0.45))   # 3..6 blocks of original ground, ragged
    EX = halo | Ep | P2.dilate(Er, 1) | beach | water
    ET = P2.dilate(built, 5) | Ep | P2.dilate(Er, 2)
    EP = ET | P2.dilate(water, 2)
    F = compute_fields()
    tgt = F['tgt']
    cur = np.full((L, WD), -1, np.int8)
    cur[np.isin(B, P3.SAND)] = 0
    cur[np.isin(B, P3.GREEN_TOP)] = 1
    cur[np.isin(B, P2.BN_TOP)] = 2
    ok = ~EX & (cur >= 0)
    ch_g2b = ok & (cur == 1) & (tgt == 2)
    ch_sand = ok & (cur == 0) & ~beach
    ch_b2g = ok & (cur == 2) & (tgt == 1) & (F['d'] > W_ECO / 2) & (F['dold'] < 0) & np.isin(B, ['minecraft:coarse_dirt', 'minecraft:gravel'])
    change = ch_g2b | ch_sand | ch_b2g
    final = np.where(change, tgt, cur).astype(np.int8)
    final[~ok] = -1
    for zc in range(-1800, 1650, 150):
        m = (ZS >= zc) & (ZS < zc + 150)
        bo = (cur == 2) & m
        bn = (final == 2) & m
        print(f'  z {zc:5d}: barren max x before', int(XS[bo].max()) if bo.any() else '-', 'after', int(XS[bn].max()) if bn.any() else '-')
    print('changes g2b', int(ch_g2b.sum()), 'sand->', {t: int((ch_sand & (tgt == t)).sum()) for t in (1, 2)}, 'b2g (east specks)', int(ch_b2g.sum()))
    treeN = [b for b in set(np.unique(WB[WB != None]).tolist()) if b and (('leaves' in b) or (b.endswith('_log') and 'stripped' not in b) or b.endswith('_wood'))]  # noqa: E711
    treecol = np.isin(WB, treeN)
    treezone = F['d'] < W_ECO / 2 + 4
    treework = P2.dilate(treecol & treezone & (tgt == 2) & ~ET & (F['dold'] > -40), 6) & treecol
    print('tree columns', int(treecol.sum()), 'in work set', int(treework.sum()))
    gb = np.empty((L, WD), dtype=object)
    for z in range(0, L, 300):
        xs = XS[z:z + 300]; zs = ZS[z:z + 300]
        u, v = vn(xs, zs, 90, 31), vn(xs, zs, 55, 32)
        g = np.full(xs.shape, 'minecraft:plains', dtype=object)
        g[u < 0.30] = 'minecraft:meadow'
        g[(u >= 0.30) & (u < 0.50) & (v > 0.30)] = 'minecraft:forest'
        bz = F['belt'][z:z + 300]
        g[bz & (u < 0.40)] = 'minecraft:forest'
        g[bz & (u >= 0.40) & (u < 0.70)] = 'minecraft:taiga'
        g[bz & (u >= 0.70)] = 'minecraft:birch_forest'
        gb[z:z + 300] = g
    pickle.dump(dict(change=change, cur=cur, tgt=tgt, final=final, F=F, EX=EX, ET=ET, H=H, WH=WH, protect=[b[:4] for b in boxes],
                     ch=dict(g2b=ch_g2b, b2g=ch_b2g, sand=ch_sand), water=water, built=built,
                     treecol_near=P2.dilate(treecol, 3), treecol=treecol, EP=EP, treezone=treezone, treework=treework,
                     green_bio=gb, BI=BI, B=B), open(HERE + 'plan.pkl', 'wb'), protocol=4)
    from PIL import Image
    os.makedirs('world/build/refs/damargania_east', exist_ok=True)
    img = np.zeros((L, WD, 3), np.uint8)
    img[:] = (90, 90, 90)
    img[water] = (50, 90, 190)
    col = {0: (230, 215, 150), 1: (96, 150, 60), 2: (120, 85, 55)}
    for c, v in col.items():
        img[final == c] = v
    img[(final == 1) & F['belt']] = (40, 100, 40)
    img[treecol & (final != 2)] = (20, 70, 20)
    img[built] = (220, 0, 220)
    img[change & (final == 2)] = (170, 110, 70)
    img[change & (final == 2) & F['rock']] = (150, 150, 150)
    Image.fromarray(img).resize((WD // 3, L // 3), Image.NEAREST).save('world/build/refs/damargania_east/plan_target.png')
    print('ok')
