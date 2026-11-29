"""live terrain + world heightmap of the v3 area -> site.pkl"""
from lv3 import *
x1, z1, x2, z2 = 1150, 830, 1660, 1480
hm = heightmap(x1, z1, x2, z2, 'terrain')
hw = heightmap(x1, z1, x2, z2, 'world')
hm['hw'] = hw['h']; hm['bw'] = hw['b']
save_pkl(hm, 'site.pkl')
print('unloaded', int((hm['h'] == -9999).sum()), 'h', hm['h'].min(), hm['h'].max())
