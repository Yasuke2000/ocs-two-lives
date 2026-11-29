"""survey heightmap of the Lubelius core -> survey.pkl + survey.png"""
import sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import *
import numpy as np
from PIL import Image
x1, z1, x2, z2 = -4800, -1400, -3400, -200
T = heightmap(x1, z1, x2, z2, 'terrain')
Wd = heightmap(x1, z1, x2, z2, 'world')
save_pkl(dict(T=T, W=Wd), 'survey.pkl')
h = T['h'].astype(float)
print('h range', h[h > -999].min(), h.max())
