"""elmine_world_tree shared helpers (reuses fix_eurazania/common.py: bridge, job encoding, region reads).
Run from anywhere: python world/build/programs/elmine_world_tree/<script>.py"""
import os, sys, json, pickle
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/fix_eurazania')
from common import *  # noqa: F401,F403  (chdir to repo root, bridge, encode/post_job, read_blocks, heightmap)
import common as _c

HERE = 'world/build/programs/elmine_world_tree/'
STATE = HERE + 'state.json'
_c.STATE = STATE
# site box (everything this package reads or writes lies inside it)
SX1, SZ1, SX2, SZ2 = -1720, 1380, -1220, 1880


def save_pkl(obj, name):
    pickle.dump(obj, open(HERE + name, 'wb'))


def load_pkl(name):
    return pickle.load(open(HERE + name, 'rb'))
