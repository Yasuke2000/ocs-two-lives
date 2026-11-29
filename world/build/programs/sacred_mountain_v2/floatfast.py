"""fast floating-block check (26-connected flood from natural ground over solid blocks), accelerated by filling whole
vertical runs of solid blocks at once. floating(V, pal, y_lo_index=0) -> bool mask of solid cells not reached."""
import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
import numpy as np
from engine import category, CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT, CAT_GROUND


def floating(V, pal):
    cat = np.array([category(p) for p in pal])
    C3 = cat[V]
    S = ~np.isin(C3, [CAT_AIR, CAT_WATER, CAT_LAVA, CAT_PLANT])
    R = (C3 == CAT_GROUND) & S
    R[0] |= S[0]
    del C3
    NY = S.shape[0]
    starts = S.copy()
    starts[1:] &= ~S[:-1]
    run = np.cumsum(starts.reshape(NY, -1), axis=0).reshape(S.shape).astype(np.int64)
    col = np.arange(S.shape[1] * S.shape[2], dtype=np.int64).reshape(1, S.shape[1], S.shape[2])
    rid = np.where(S, run * (S.shape[1] * S.shape[2]) + col, 0)
    del run, starts
    nid = int(rid.max()) + 1
    for it in range(400):
        hit = np.zeros(nid, bool)
        hit[rid[R]] = True
        R = S & hit[rid]
        N = R.copy()
        for dz in (-1, 0, 1):
            b = np.roll(R, dz, 1)
            if dz == 1: b[:, 0] = False
            if dz == -1: b[:, -1] = False
            for dx in (-1, 0, 1):
                if dz == 0 and dx == 0:
                    continue
                c = np.roll(b, dx, 2)
                if dx == 1: c[:, :, 0] = False
                if dx == -1: c[:, :, -1] = False
                N |= c
                for dy in (1, -1):
                    d = np.roll(c, dy, 0)
                    if dy == 1: d[0] = False
                    else: d[-1] = False
                    N |= d
        N &= S
        if (N == R).all():
            break
        R = N
    return S & ~R
