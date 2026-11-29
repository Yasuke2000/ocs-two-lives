"""F4 shared helpers (reuses fix_eurazania/common.py: bridge, job encoding, region reads).
Run from anywhere: python world/build/programs/f4_anchors/<script>.py"""
import sys, json, pickle
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/fix_eurazania')
from common import *  # noqa: F401,F403
import common as _c

HERE = 'world/build/programs/f4_anchors/'
_c.STATE = HERE + 'state.json'

SITES = {  # id: (x, y, z) anchor from LOCATIONS.md / anchors.toml
    'el_dorado_volcano': (-4450, 206, 3390),
    'treyni_grove': (320, 72, 470),
    'spirit_gate': (-285, 70, 350),
    'shizu_spawn': (-420, 72, -80),
    'arrival': (0, 76, -1000),
    'outcast_road': (0, 70, 52),
}


def save_pkl(obj, name):
    pickle.dump(obj, open(HERE + name, 'wb'))


def load_pkl(name):
    return pickle.load(open(HERE + name, 'rb'))


def read_full(x1, z1, x2, z2, y1, y2):
    """-> (arr[y,z,x] of full states incl. properties, y1) for a box (<=64 high per call)"""
    import numpy as np
    w, l = x2 - x1 + 1, z2 - z1 + 1
    out = np.empty((y2 - y1 + 1, l, w), dtype=object)
    for ya in range(y1, y2 + 1, 64):
        yb = min(ya + 63, y2)
        d = B().get("region", dim="minecraft:overworld", x1=x1, y1=ya, z1=z1, x2=x2, y2=yb, z2=z2, mode="blocks", load="true")
        pal = np.array(list(d['palette']) + [None], dtype=object)
        flat = np.concatenate([np.full(c, v if v >= 0 else len(d['palette'])) for c, v in d['rle']])
        out[ya - y1:yb - y1 + 1] = pal[flat].reshape(yb - ya + 1, l, w)
    return out
