import json, numpy as np
def load(names, X0, Z0, X1, Z1):
    W, L = X1 - X0 + 1, Z1 - Z0 + 1
    H = np.zeros((L, W), np.int16); BLK = np.full((L, W), 'minecraft:air', object)
    for n in names:
        T = json.load(open(f'hm_{n}.json')); fx, fz = T['from']; w, l = T['size']; P = T['palette']
        h = np.array(T['heights'], np.int16).reshape(l, w); b = np.array(T['blocks']).reshape(l, w)
        nm = np.array(P, object)[b]
        ax, bx = max(fx, X0), min(fx + w - 1, X1); az, bz = max(fz, Z0), min(fz + l - 1, Z1)
        if ax > bx or az > bz: continue
        H[az - Z0:bz - Z0 + 1, ax - X0:bx - X0 + 1] = h[az - fz:bz - fz + 1, ax - fx:bx - fx + 1]
        BLK[az - Z0:bz - Z0 + 1, ax - X0:bx - X0 + 1] = nm[az - fz:bz - fz + 1, ax - fx:bx - fx + 1]
    return H, BLK
