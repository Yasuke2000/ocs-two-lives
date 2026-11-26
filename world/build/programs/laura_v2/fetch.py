"""step 1: live terrain heightmap of the whole package area (kept as before_site.pkl)"""
import sys
from lv import *
x1, z1, x2, z2 = 1180, 980, 1620, 1660
hm = heightmap(x1, z1, x2, z2, 'terrain')
hw = heightmap(x1, z1, x2, z2, 'world')
hm['hw'] = hw['h']; hm['bw'] = hw['b']
save_pkl(hm, 'before_site.pkl')
import numpy as np
print('unloaded', int((hm['h'] == -9999).sum()), 'h', hm['h'].min(), hm['h'].max())
