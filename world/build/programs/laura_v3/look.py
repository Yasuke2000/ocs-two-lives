"""renders of W3 (gen3 output): top view + perspective from the screenshot viewpoint. python look.py [tag]"""
import sys, json
import numpy as np
from lv3 import *
from base3 import World
import topview, view
tag = sys.argv[1] if len(sys.argv) > 1 else 'a'
SC = 'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/'
w = World()
w.W = np.load(HERE + 'W3.npy')
w.pal = json.load(open(HERE + 'W3_pal.json'))
w.pidx = {s: i for i, s in enumerate(w.pal)}
mode = sys.argv[2] if len(sys.argv) > 2 else 'all'
if mode in ('all', 'top'):
    topview.render_top(w, SC + f'top_{tag}.png', box=(1196, 924, 1484, 1364), sc=2)
    topview.render_top(w, SC + f'topz_{tag}.png', box=(1270, 1090, 1410, 1300), sc=4)
if mode in ('all', 'persp'):
    V = dict(arr=w.W, pal=w.pal, x0=w.X0, y0=w.Y0, z0=w.Z0)
    cam = [float(v) for v in (sys.argv[3:6] if len(sys.argv) > 5 else (1340, 100, 1395))]
    pitch = float(sys.argv[6]) if len(sys.argv) > 6 else 0.12
    view.persp(V, SC + f'persp_{tag}.png', cam, yaw=0.0, pitch=pitch, fov=1.15, W=960, H=600, maxd=600)
print('ok')
