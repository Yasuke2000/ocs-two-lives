"""live terrain + world heightmap of the Laura area -> site.pkl"""
from lq import *
x1, z1, x2, z2 = 1150, 1100, 1560, 1520
hm = heightmap(x1, z1, x2, z2, 'terrain')
hw = heightmap(x1, z1, x2, z2, 'world')
hm['hw'] = hw['h']; hm['bw'] = hw['b']
save_pkl(hm, 'site.pkl')
print('unloaded', int((hm['h'] == -9999).sum()), 'h', hm['h'].min(), hm['h'].max())
