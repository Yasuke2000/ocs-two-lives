"""sacred_mountain_v2 shared helpers (reuses fix_eurazania/common.py: bridge, heightmap, block reads, job encoding).
Run from anywhere: python world/build/programs/sacred_mountain_v2/<script>.py"""
import os, sys, json, pickle
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/fix_eurazania')
from common import *  # noqa: F401,F403
import common as _c

HERE = 'world/build/programs/sacred_mountain_v2/'
STATE = HERE + 'state.json'
_c.STATE = STATE


def save_pkl(obj, name):
    pickle.dump(obj, open(HERE + name, 'wb'), protocol=4)


def load_pkl(name):
    return pickle.load(open(HERE + name, 'rb'))
