import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_v2')
from lv3 import *
import render as R
import numpy as np
hm = load_pkl(sys.argv[1] if len(sys.argv) > 1 else 'site.pkl')
x1, z1, x2, z2 = [int(v) for v in (sys.argv[2:6] if len(sys.argv) > 5 else (1150, 830, 1660, 1480))]
sub = {k: (v[z1 - hm['z0']:z2 - hm['z0'] + 1, x1 - hm['x0']:x2 - hm['x0'] + 1] if isinstance(v, np.ndarray) else v) for k, v in hm.items()}
sub['x0'], sub['z0'] = x1, z1
boxes = json.loads(sys.argv[7]) if len(sys.argv) > 7 else []
sc = int(sys.argv[8]) if len(sys.argv) > 8 else 2
print(R.render(sub, sys.argv[6] if len(sys.argv) > 6 else 'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/site.png', boxes, scale=sc, contour=10))
