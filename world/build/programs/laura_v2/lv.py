"""laura_v2 shared helpers (reuses fix_eurazania/common.py: bridge, job encoding, region reads).
Run from anywhere: python world/build/programs/laura_v2/<script>.py"""
import os, sys, json, pickle
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/fix_eurazania')
from common import *  # noqa: F401,F403  (chdir to repo root, bridge, encode/post_job, read_blocks, heightmap)
import common as _c

HERE = 'world/build/programs/laura_v2/'
STATE = HERE + 'state.json'
_c.STATE = STATE  # common.load_state/save_state/mark now use our state file


def save_pkl(obj, name):
    pickle.dump(obj, open(HERE + name, 'wb'))


def load_pkl(name):
    return pickle.load(open(HERE + name, 'rb'))
