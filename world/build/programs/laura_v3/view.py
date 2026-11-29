"""quick software views of a cell dict {(x,y,z): state} (optionally over a base block array): front elevation looking
north (first non-air from the south), top view, and a simple perspective from a camera point. -> PNG"""
import numpy as np
from PIL import Image

COL = [('water', (50, 100, 210)), ('lava', (255, 120, 0)), ('leaves', (40, 110, 40)), ('grass_block', (95, 150, 60)),
       ('short_grass', (95, 160, 60)), ('tall_grass', (95, 160, 60)), ('fern', (70, 130, 60)), ('moss', (90, 130, 50)),
       ('sandstone', (225, 210, 160)), ('sand', (220, 205, 150)), ('quartz', (240, 236, 228)), ('calcite', (230, 230, 225)),
       ('copper', (80, 160, 140)), ('terracotta', (170, 100, 70)), ('brick', (150, 80, 60)), ('dirt_path', (150, 125, 75)),
       ('coarse_dirt', (110, 80, 55)), ('dirt', (120, 85, 60)), ('farmland', (100, 70, 45)), ('gravel', (130, 125, 120)),
       ('_log', (95, 70, 45)), ('_wood', (95, 70, 45)), ('planks', (160, 120, 75)), ('tuff', (110, 110, 100)),
       ('andesite', (135, 135, 135)), ('deepslate', (75, 75, 80)), ('diorite', (200, 200, 200)), ('granite', (150, 105, 90)),
       ('cobble', (115, 115, 115)), ('stone_brick', (125, 125, 125)), ('stone', (125, 125, 125)), ('glass', (170, 200, 220)),
       ('lantern', (255, 210, 90)), ('chain', (60, 60, 60)), ('wheat', (210, 190, 80)), ('hay', (210, 180, 60)),
       ('azalea', (90, 140, 60)), ('wool', (200, 60, 60)), ('carpet', (200, 60, 60)), ('banner', (230, 190, 40)),
       ('gold', (240, 200, 60)), ('fence', (150, 110, 70)), ('door', (130, 90, 55)), ('mud', (110, 90, 70))]
_cache = {}


def colour(s):
    if s in _cache:
        return _cache[s]
    n = s.split('[')[0].split(':')[-1]
    c = None
    if n in ('air', 'cave_air', 'void_air'):
        c = None
    else:
        for k, v in COL:
            if k in n:
                c = v
                break
        if c is None:
            c = (180, 80, 160)
    _cache[s] = c
    return c


def to_array(cells, base=None):
    """-> dict with arr (y,z,x) of palette idx, pal, x0,y0,z0"""
    ks = np.array(list(cells.keys()))
    x0, y0, z0 = ks.min(0); x1, y1, z1 = ks.max(0)
    pal = ['minecraft:air']; idx = {'minecraft:air': 0}
    A = np.zeros((y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1), np.int32)
    for (x, y, z), s in cells.items():
        i = idx.get(s)
        if i is None:
            i = idx[s] = len(pal); pal.append(s)
        A[y - y0, z - z0, x - x0] = i
    return dict(arr=A, pal=pal, x0=x0, y0=y0, z0=z0)


def front(V, out, scale=2, look='north', zmin=None, zmax=None):
    A, pal = V['arr'], V['pal']
    cols = np.array([colour(p) or (0, 0, 0) for p in pal], float)
    isair = np.array([colour(p) is None for p in pal])
    NY, NZ, NX = A.shape
    img = np.zeros((NY, NX, 3)) + [175, 205, 235]
    done = np.zeros((NY, NX), bool)
    rng = range(NZ - 1, -1, -1) if look == 'north' else range(NZ)
    for k, zi in enumerate(rng):
        z = zi + V['z0']
        if zmin is not None and z < zmin or zmax is not None and z > zmax:
            continue
        sl = A[:, zi, :]
        hit = ~isair[sl] & ~done
        shade = 1.0 - 0.5 * min(k, 220) / 220
        img[hit] = cols[sl[hit]] * shade
        done |= hit
    img = img[::-1]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((NX * scale, NY * scale), Image.NEAREST).save(out)
    return out


def top(V, out, scale=2):
    A, pal = V['arr'], V['pal']
    cols = np.array([colour(p) or (0, 0, 0) for p in pal], float)
    isair = np.array([colour(p) is None for p in pal])
    NY, NZ, NX = A.shape
    img = np.zeros((NZ, NX, 3))
    done = np.zeros((NZ, NX), bool)
    for yi in range(NY - 1, -1, -1):
        sl = A[yi]
        hit = ~isair[sl] & ~done
        sh = 0.55 + 0.45 * yi / max(NY - 1, 1)
        img[hit] = cols[sl[hit]] * sh
        done |= hit
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((NX * scale, NZ * scale), Image.NEAREST).save(out)
    return out


def persp(V, out, cam, yaw=0.0, pitch=-0.12, fov=1.1, W=900, H=560, maxd=700):
    """ray-marched perspective view; cam (x,y,z) world, yaw 0 = looking north (-z)."""
    A, pal = V['arr'], V['pal']
    cols = np.array([colour(p) or (0, 0, 0) for p in pal], float)
    isair = np.array([colour(p) is None for p in pal])
    solid = ~isair[A]
    NY, NZ, NX = A.shape
    ys, xs = np.mgrid[0:H, 0:W]
    u = (xs - W / 2) / (W / 2) * np.tan(fov / 2)
    v = -(ys - H / 2) / (W / 2) * np.tan(fov / 2)
    # camera basis
    fx, fy, fz = np.sin(yaw) * np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)
    rx, rz = np.cos(yaw), np.sin(yaw)
    ux, uy, uz = -np.sin(pitch) * np.sin(yaw), np.cos(pitch), np.sin(pitch) * np.cos(yaw)
    dx = fx + u * rx + v * ux; dy = fy + v * uy; dz = fz + u * rz + v * uz
    n = np.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
    img = np.zeros((H, W, 3)) + [175, 205, 235]
    hit = np.zeros((H, W), bool)
    px_, py_, pz_ = cam[0] - V['x0'], cam[1] - V['y0'], cam[2] - V['z0']
    step = 0.5
    t = 0.0
    while t < maxd:
        t += step if t < 200 else 1.0
        X = (px_ + dx * t).astype(int); Y = (py_ + dy * t).astype(int); Z = (pz_ + dz * t).astype(int)
        inb = (X >= 0) & (X < NX) & (Y >= 0) & (Y < NY) & (Z >= 0) & (Z < NZ) & ~hit
        if not inb.any():
            if t > 50 and not ((X >= -50) & (X < NX + 50)).any():
                break
            continue
        Xi, Yi, Zi = X[inb], Y[inb], Z[inb]
        s = solid[Yi, Zi, Xi]
        if s.any():
            idx = np.flatnonzero(inb)[s]
            c = cols[A[Yi[s], Zi[s], Xi[s]]]
            fog = np.clip(t / maxd, 0, 1)[None] if np.isscalar(t) else 0
            c = c * (1 - 0.55 * min(t / maxd, 1)) + np.array([175, 205, 235]) * 0.55 * min(t / maxd, 1)
            # crude shading by face: top faces brighter
            img.reshape(-1, 3)[idx] = c
            hit.reshape(-1)[idx] = True
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)
    return out
