"""survey heightmaps (terrain + world surface, blocks, biomes) round the Sacred Mountain -> survey.pkl"""
import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import *
x1, z1, x2, z2 = -4900, -1300, -3900, -500
T = heightmap(x1, z1, x2, z2, 'terrain')
Wd = heightmap(x1, z1, x2, z2, 'world')
save_pkl(dict(T=T, W=Wd), sys.argv[1] if len(sys.argv) > 1 else 'survey.pkl')
h = T['h']
print('h range', h[h > -999].min(), h.max())
