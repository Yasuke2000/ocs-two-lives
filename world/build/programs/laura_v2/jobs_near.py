import sys, json
from lv import *
box = [int(v) for v in sys.argv[1:7]]  # x1 y1 z1 x2 y2 z2
d = B().get('jobs', limit=5000)
js = d['jobs']
print('total jobs listed', len(js))
for j in js:
    f, t = j.get('from'), j.get('to')
    if not f:
        continue
    if f[0] <= box[3] and t[0] >= box[0] and f[1] <= box[4] and t[1] >= box[1] and f[2] <= box[5] and t[2] >= box[2]:
        print(j['id'], j['label'][:50], f, t, j['phase'], j.get('changed'))
