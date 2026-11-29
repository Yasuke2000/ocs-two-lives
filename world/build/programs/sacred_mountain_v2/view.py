"""perspective views of a designed heightmap (terrain.pkl Hn, or the after capture) inside the survey heightmap:
from the city plaza and the West Gate toward the peak. python view.py [terrain.pkl] -> view_plaza.png, view_gate.png"""
import sys, math
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
from PIL import Image
D = load_pkl('survey.pkl')
W = D['W']['h'].astype(float); sx0, sz0 = D['W']['x0'], D['W']['z0']
T = load_pkl(sys.argv[1] if len(sys.argv) > 1 else 'terrain.pkl')
if 'Hn' in T:
    Hn = T['Hn']; tx0, tz0 = T['x0'], T['z0']
    ch = (Hn != 0)
    W[tz0 - sz0:tz0 - sz0 + Hn.shape[0], tx0 - sx0:tx0 - sx0 + Hn.shape[1]] = np.where(T['dom'], np.maximum(Hn - 1, 0) + 1, W[tz0 - sz0:tz0 - sz0 + Hn.shape[0], tx0 - sx0:tx0 - sx0 + Hn.shape[1]])
    extra = T.get('extra')          # optional building heights (temple) [z, x] -> top y
    if extra is not None:
        sub = W[tz0 - sz0:tz0 - sz0 + Hn.shape[0], tx0 - sx0:tx0 - sx0 + Hn.shape[1]]
        np.maximum(sub, extra, out=sub)


def render(cam, look, name, fov=60, Wd=900, Hd=450, pitch=12):
    cx, cy, cz = cam
    yaw0 = math.atan2(look[1] - cz, look[0] - cx)
    img = np.zeros((Hd, Wd, 3), np.uint8)
    img[:] = (170, 200, 235)
    f = (Wd / 2) / math.tan(math.radians(fov / 2))
    for i in range(Wd):
        yaw = yaw0 + math.atan((i - Wd / 2) / f)
        dx, dz = math.cos(yaw), math.sin(yaw)
        ybuf = Hd
        for s in np.arange(2, 900, 0.7 if True else 1):
            x, z = cx + dx * s, cz + dz * s
            ix, iz = int(round(x)) - sx0, int(round(z)) - sz0
            if not (0 <= ix < W.shape[1] and 0 <= iz < W.shape[0]):
                break
            h = W[iz, ix]
            ang = math.atan2(h - cy, s)
            v = Hd / 2 - f * math.tan(ang - math.radians(pitch)) if abs(ang - math.radians(pitch)) < 1.5 else -1
            v = int(max(v, 0))
            if v < ybuf:
                gx = W[iz, min(ix + 1, W.shape[1] - 1)] - W[iz, max(ix - 1, 0)]
                gz = W[min(iz + 1, W.shape[0] - 1), ix] - W[max(iz - 1, 0), ix]
                shade = np.clip(0.75 + 0.06 * (-gx + gz), 0.35, 1.2)
                fog = min(s / 1400, 0.6)
                base = np.array((120, 150, 95)) if h < 120 else np.array((150, 150, 150)) if h < 255 else np.array((230, 230, 225))
                col = base * shade * (1 - fog) + np.array((170, 200, 235)) * fog
                img[v:ybuf, i] = np.clip(col, 0, 255)
                ybuf = v
    Image.fromarray(img).save(HERE + name)


render((-3900, 71.6, -791), (-4372, -880), 'view_plaza.png')
render((-4040, 66.6, -797), (-4372, -880), 'view_gate.png')
render((-4050, 140, -560), (-4372, -880), 'view_se.png', fov=70, pitch=5)
