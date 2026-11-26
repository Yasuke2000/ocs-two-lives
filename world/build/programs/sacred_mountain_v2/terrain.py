"""sacred_mountain_v2 terrain design (25/11/2026): the Sacred Mountain as a solitary jagged rock peak (anime look) in place
of the y 174 mesa. Works on the before capture's ground (site.pkl from analyse.py). Pure design, nothing is sent.

  R      base land without the mesa: the old ground outside the mesa mask, a Laplace fill inside it (so the new foot
         meets the old ground exactly at the mask edge and the domain edge)
  Hn     designed surface (y of the first air block): R + (Y_TOP - R) * g, g = (1 - t)^P of the distance outside the
         summit plateau (a rounded rectangle at Y_TOP), stretched along five spurs, plus ridged noise, cliff bands and
         a few rock needles; the plateau stays flat for the temple
  Used by gen.py (the stair bench, materials, temple); terrain.py alone writes terrain.pkl + preview images.
"""
import sys, math
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *

S = load_pkl('site.pkl')
G0, WS, X0B, Z0B = S['G'].astype(float), S['WS'], S['x0'], S['z0']
NZ, NX = G0.shape
X, Z = np.meshgrid(np.arange(NX) + X0B, np.arange(NZ) + Z0B)

CX, CZ = -4374, -882                 # summit plateau centre (the anchor -4370,-902 is on the plateau's north rim)
HX, HZ, RC = 27, 20, 6               # plateau rounded rectangle: x -4401..-4347, z -902..-862
Y_TOP = 264                          # first air on the plateau (temple terrace top block y 263)
EAST_LIMIT = -4212                   # columns east of this are never changed (trail, gate road, city)
RIDGES = [  # crest lines [(x, z, crest y), ...] and side slope (blocks down per block out, before noise)
    ([(-4347, -872, 236), (-4330, -866, 190), (-4316, -862, 174), (-4296, -861, 152), (-4268, -858, 136), (-4240, -857, 124), (-4214, -856, 113)], 1.15),   # east ridge: the stair
    ([(-4378, -902, 240), (-4382, -918, 214), (-4386, -944, 232), (-4384, -962, 204), (-4398, -990, 212), (-4396, -1008, 170),
      (-4408, -1030, 128), (-4410, -1050, 96), (-4404, -1064, 76)], 1.35),  # north ridge: horn, col, horn, then down to the sea
    ([(-4380, -862, 242), (-4382, -846, 216), (-4382, -828, 238), (-4390, -812, 202), (-4394, -796, 214), (-4392, -778, 150),
      (-4402, -756, 112), (-4398, -730, 86)], 1.45),   # south ridge: horn, col, horn, steep fall
    ([(-4400, -880, 236), (-4420, -872, 212), (-4446, -870, 210), (-4466, -858, 178), (-4500, -862, 140), (-4524, -846, 108), (-4548, -852, 84)], 1.3),   # west ridge
    ([(-4398, -898, 232), (-4418, -920, 200), (-4442, -942, 196), (-4452, -966, 160), (-4480, -990, 126), (-4490, -1018, 96)], 1.35),   # north-west ridge
    ([(-4352, -898, 226), (-4336, -918, 194), (-4322, -942, 180), (-4312, -966, 138), (-4290, -984, 106), (-4284, -1004, 84)], 1.4),  # north-east rib
    ([(-4347, -893, 262), (-4330, -894, 238), (-4312, -892, 198), (-4296, -889, 162), (-4278, -886, 136)], 1.5),   # buttress north of the switchbacks
    ([(-4347, -851, 256), (-4330, -848, 230), (-4312, -848, 192), (-4296, -846, 158), (-4278, -845, 134)], 1.5),   # buttress south of them
    ([(-4366, -862, 222), (-4352, -830, 180), (-4326, -808, 136), (-4312, -786, 106), (-4290, -766, 84)], 1.45),   # south-east rib
]
PEAKS = [  # sub-summits: (x, z, top y, steepness)
    (-4386, -945, 236, 1.9), (-4398, -991, 214, 1.8), (-4382, -828, 240, 2.0), (-4394, -796, 216, 1.9), (-4446, -870, 212, 1.6),
    (-4442, -942, 198, 1.7), (-4322, -942, 182, 1.7), (-4478, -985, 150, 1.5),
]


def smoothstep(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ridged(x, z, seed, scales=(96, 48, 24, 12), gains=(1.0, 0.55, 0.3, 0.16)):
    out = np.zeros(np.shape(x)); norm = 0
    for k, (s, g) in enumerate(zip(scales, gains)):
        n = vnoise(x, z, s, seed + 17 * k)
        out += g * (1 - np.abs(2 * n - 1)) ** 2
        norm += g
    return out / norm


def fbm(x, z, seed, scales=(64, 32, 16)):
    out = np.zeros(np.shape(x)); norm = 0
    for k, s in enumerate(scales):
        g = 0.5 ** k
        out += g * (vnoise(x, z, s, seed + 31 * k) - 0.5)
        norm += g
    return out / norm


def plateau_sdf(x, z):
    qx, qz = np.abs(x - CX) - HX + RC, np.abs(z - CZ) - HZ + RC
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - RC


def laplace_fill(B, mask, iters=3000):
    """harmonic fill of B inside mask (Dirichlet = B outside); coarse-to-fine Jacobi"""
    R = B.copy()
    if mask.any():
        R[mask] = B[~mask].mean()
    for scale in (8, 4, 2, 1):
        for _ in range(iters // scale):
            n = (np.roll(R, 1, 0) + np.roll(R, -1, 0) + np.roll(R, 1, 1) + np.roll(R, -1, 1)) / 4
            R[mask] = n[mask]
    return R


def design():
    land_top = np.maximum(G0 + 1, np.where(WS > -999, WS + 1, -999))      # first air (the convention of Hn)
    dom = (X <= EAST_LIMIT) & (X >= X0B + 6) & (Z >= Z0B + 6) & (Z <= Z0B + NZ - 7)
    # the mesa: everything above 92 that hangs together with the plateau, filled, grown by 4, inside the domain
    m = (G0 > 92) & dom
    for _ in range(4):
        n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n & dom
    er = dom.copy()
    for _ in range(2):
        n = er.copy(); n[1:] &= er[:-1]; n[:-1] &= er[1:]; n[:, 1:] &= er[:, :-1]; n[:, :-1] &= er[:, 1:]; er = n
    mask = m & (er | (X >= EAST_LIMIT - 3))
    mask &= X <= EAST_LIMIT
    B = np.where(WS > -999, np.maximum(WS + 1, 64), G0 + 1).astype(float)
    R = laplace_fill(B, mask)
    R = np.where(mask, np.maximum(R, 65), B)
    # distance outside the plateau
    dx, dz = X - CX, Z - CZ
    sd = plateau_sdf(X, Z)
    d = np.maximum(sd, 0)
    th = np.arctan2(dz, dx)
    WX = X + 26 * (vnoise(X, Z, 90, 81) - 0.5) + 10 * (vnoise(X, Z, 30, 82) - 0.5)
    WZ = Z + 26 * (vnoise(X, Z, 90, 83) - 0.5) + 10 * (vnoise(X, Z, 30, 84) - 0.5)
    # 1. broad massif (connective body, a little asymmetric: longer to the north and west)
    span = 120 + 22 * np.cos(th - math.radians(-110)) + 14 * np.sin(3 * th + 1.3) + 18 * fbm(X, Z, 5, (120, 60))
    t = np.clip(d / span, 0, 1)
    body = (1 - t) ** 1.9
    # 2. summit crag carrying the temple: near-vertical for ~30 blocks below the plateau rim
    t2 = np.clip(d / 30, 0, 1)
    crag = (1 - t2) ** 1.15
    g = np.maximum(0.62 * body + 0.38 * crag, 0)
    H = R + (Y_TOP - R) * g
    # 3. ridges (warped crest lines with gendarmes) and 4. sub-peaks: plain max -> sharp notches between them
    relief = np.full(H.shape, -1e9)
    for k, (pts, side) in enumerate(RIDGES):
        XX, ZZ = (X, Z) if k == 0 else (WX, WZ)
        for (xa, za, ya), (xb, zb, yb) in zip(pts, pts[1:]):
            vx, vz = xb - xa, zb - za
            L2 = vx * vx + vz * vz
            tt = np.clip(((XX - xa) * vx + (ZZ - za) * vz) / L2, 0, 1)
            lat = np.hypot(XX - (xa + tt * vx), ZZ - (za + tt * vz))
            crest = ya + (yb - ya) * tt + (4 if k == 0 else 12) * (ridged(X, Z, 41 + k, (36, 13), (1, 0.6)) - 0.5)
            relief = np.maximum(relief, crest - side * lat ** 1.1 * (0.75 + 0.6 * vnoise(X, Z, 33, 43 + k)))
    for px_, pz_, top, steep in PEAKS:
        q = np.hypot(WX - px_, WZ - pz_)
        relief = np.maximum(relief, top - steep * q ** 1.15 * (0.8 + 0.5 * vnoise(X, Z, 19, 91)))
    H = np.maximum(H, np.where(sd > 0, relief, H))
    frac = np.clip((H - R) / (Y_TOP - R + 1e-6), 0, 1)
    # 5. erosion-like ridged relief (branching ribs and gullies), strongest on the mid flanks
    amp = 42 * frac ** 0.6 * (1 - frac) ** 0.6 * smoothstep(0, 4, d)
    H += amp * (ridged(WX, WZ, 11, (64, 30, 14, 7), (1.0, 0.6, 0.35, 0.18)) - 0.5) + 2.5 * fbm(X, Z, 23, (10, 5))
    # 6. cliff bands: ledges every 7-11 blocks on the steeper rock
    band = 9.0 + 2 * (vnoise(X, Z, 90, 95) - 0.5)
    v = H / band
    terr = (np.floor(v) + smoothstep(0.5, 1.0, v - np.floor(v))) * band
    H = H + 0.55 * smoothstep(0.15, 0.45, frac) * (terr - H)
    g = frac
    # plateau exactly flat; the domain edge and the east limit blend back to the old ground
    H = np.where(sd <= 0, Y_TOP, H)
    H = np.where(sd <= 0, H, np.minimum(H, Y_TOP + 30))
    out = ~dom
    dist = np.full(H.shape, 99.0)
    cur = out.copy()
    for k in range(24):
        dist[cur & (dist == 99)] = k
        n = cur.copy(); n[1:] |= cur[:-1]; n[:-1] |= cur[1:]; n[:, 1:] |= cur[:, :-1]; n[:, :-1] |= cur[:, 1:]; cur = n
    w = smoothstep(0, 20, dist)
    Hn = R + (H - R) * w           # blend the relief out toward the base land (= the old ground outside the mask)
    # never lower the land below the sea next to water; keep water columns unless the rock rises clear of them
    water = WS > -999
    Hn = np.where(water & (Hn < WS + 3), land_top, Hn)
    Hn = np.where(~water & ~mask & (Hn < G0 + 1), G0 + 1, Hn)  # outside the mesa: only add
    Hn = np.where(dom, Hn, land_top)
    return dict(Hn=np.round(Hn).astype(np.int32), R=R, mask=mask, dom=dom, g=g, sd=sd, x0=X0B, z0=Z0B)


def render(T, path, marks=()):
    from PIL import Image, ImageDraw
    h = T['Hn'].astype(float)
    gz, gx = np.gradient(h)
    shade = np.clip(0.65 + (-gx - gz) * 0.06, 0, 1.2)
    base = np.clip((h - 60) / 240, 0, 1)
    rgb = np.stack([60 + base * 190, 90 + base * 160, 60 + base * 170], -1) * shade[..., None]
    cont = (np.floor(h / 20) != np.floor(np.roll(h, 1, 0) / 20)) | (np.floor(h / 20) != np.floor(np.roll(h, 1, 1) / 20))
    rgb[cont] *= 0.55
    rgb[WS > -999] = rgb[WS > -999] * 0.3 + np.array([40, 80, 160]) * 0.7
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for (x, z, c) in marks:
        dr.ellipse([x - X0B - 2, z - Z0B - 2, x - X0B + 2, z - Z0B + 2], outline=c)
    for x in range(-4550, -4190, 50):
        dr.text((x - X0B, 2), str(x), fill=(255, 255, 255))
    for z in range(-1050, -680, 50):
        dr.text((2, z - Z0B), str(z), fill=(255, 255, 255))
    im.save(HERE + path)


def profile_png(T, path):
    """skyline seen from the east (max height over z per x... and from the plaza direction): two silhouettes"""
    from PIL import Image, ImageDraw
    h = T['Hn']
    im = Image.new('RGB', (NX * 2 + 20, 320), (200, 220, 240))
    dr = ImageDraw.Draw(im)
    old = np.maximum(G0, 0)
    for i in range(NX):          # side view looking north (x across, max over z)
        dr.line([(i, 320), (i, 320 - old[:, i].max())], fill=(170, 170, 150))
        dr.line([(i, 320 - old[:, i].max()), (i, 320 - h[:, i].max())], fill=(90, 90, 100)) if h[:, i].max() > old[:, i].max() else None
        dr.point((i, 320 - h[:, i].max()), fill=(0, 0, 0))
    for j in range(NZ):          # looking west (z across, max over x)
        dr.line([(NX + 20 + j, 320), (NX + 20 + j, 320 - h[j, :].max())], fill=(90, 90, 100))
        dr.point((NX + 20 + j, 320 - old[j, :].max()), fill=(200, 60, 60))
    im.save(HERE + path)


if __name__ == '__main__':
    T = design()
    save_pkl(T, 'terrain.pkl')
    h = T['Hn']
    print('Hn max', h.max(), 'plateau', Y_TOP, 'changed columns', int((h != np.round(np.maximum(G0, np.where(WS > -999, WS, -999)))).sum()))
    render(T, 'terrain_top.png', [(-4213, -856, (255, 0, 0)), (-4370, -902, (255, 255, 0))])
    profile_png(T, 'terrain_side.png')
