"""step 1: live terrain + world heightmaps of the site box (kept as before_site.pkl)"""
from lv import *
hm = heightmap(SX1, SZ1, SX2, SZ2, 'terrain')
hw = heightmap(SX1, SZ1, SX2, SZ2, 'world')
hm['hw'] = hw['h']; hm['bw'] = hw['b']
save_pkl(hm, 'before_site.pkl')
print('unloaded', int((hm['h'] == -9999).sum()), 'h', hm['h'].min(), hm['h'].max(), 'hw max', hw['h'].max())
