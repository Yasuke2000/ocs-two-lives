"""laura_quarter shared helpers (reuses fix_eurazania/common.py: bridge, job encoding, region reads).
Run from anywhere: python world/build/programs/laura_quarter/<script>.py"""
import os, sys, json, pickle
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/fix_eurazania')
from common import *  # noqa: F401,F403
import common as _c

HERE = 'world/build/programs/laura_quarter/'
STATE = HERE + 'state.json'
_c.STATE = STATE
LOCK = 'C:/ttl/own-world/state/lock'


def save_pkl(obj, name):
    pickle.dump(obj, open(HERE + name, 'wb'))


def load_pkl(name, here=None):
    return pickle.load(open((here or HERE) + name, 'rb'))
