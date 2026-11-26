import sys
from lv import *
import numpy as np
from PIL import Image
p = load_pkl('plan.pkl'); T, G = p['T'], p['G']; x0, z0 = p['x0'], p['z0']
wc = p['water_cols']
graded = T != G
dT = np.maximum(np.abs(np.diff(T, axis=0, prepend=T[:1])), np.abs(np.diff(T, axis=1, prepend=T[:, :1])))
img = np.zeros(T.shape + (3,), np.uint8) + 40
img[graded] = (80, 80, 160)
img[graded & (dT >= 3)] = (255, 60, 60)
img[graded & (dT == 2)] = (255, 200, 60)
img[wc] = (0, 0, 255)
res = p['reserved']; img[res & ~graded] = (90, 90, 90)
xa, za, xb, zb = [int(v) for v in sys.argv[1:5]]
sc = int(sys.argv[5])
print('cliff cells (>=3) in view', int((graded & (dT >= 3))[za - z0:zb - z0, xa - x0:xb - x0].sum()))
im = Image.fromarray(img[za - z0:zb - z0, xa - x0:xb - x0]).resize(((xb - xa) * sc, (zb - za) * sc), Image.NEAREST)
im.save('C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/cliffs.png')
