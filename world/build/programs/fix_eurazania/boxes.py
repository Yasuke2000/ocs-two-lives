"""Build boxes that this package must not write into: every receipt's job boxes (from the bridge job list) and explicit
from/to boxes, plus the 9 bridge protect boxes. Terrain-wide programs (lore_west tiles) are not builds. -> boxes.json"""
import sys, json, glob, os, re
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C
JOBS = {j['id']: j for j in json.load(open(C.HERE + 'jobs_live.json'))}
for j in json.load(open('world/build/review/jobs.json')):
    JOBS.setdefault(j['id'], j)
RX = re.compile(r'^j\d{8}-\d{6}-\d+$')
TERRAIN = ('lore_west', 'fix_eurazania')
out = []


def walk(o, rid, ids, boxes, key=None):
    if isinstance(o, dict):
        f = o.get('from') or o.get('min'); t = o.get('to') or o.get('max')
        if isinstance(f, list) and isinstance(t, list) and len(f) == 3 and len(t) == 3 and all(isinstance(v, (int, float)) for v in f + t):
            boxes.append([f[0], f[2], t[0], t[2], key or 'box'])
        for k, v in o.items():
            walk(v, rid, ids, boxes, k)
    elif isinstance(o, list):
        for v in o:
            walk(v, rid, ids, boxes, key)
    elif isinstance(o, str) and RX.match(o):
        ids.add(o)


for f in sorted(glob.glob('world/build/receipts/*.json')):
    rid = os.path.basename(f)[:-5]
    if rid in TERRAIN:
        continue
    rec = json.load(open(f, encoding='utf-8'))
    ids, boxes = set(), []
    walk(rec, rid, ids, boxes)
    for i in ids:
        j = JOBS.get(i)
        if not j or j['label'].startswith(TERRAIN) or j['label'].startswith('undo'):
            continue
        trail = any(t in j['label'].lower() for t in ('trail', 'path', 'road', 'link', 'lane'))
        out.append(dict(rid=rid, job=i, label=j['label'], box=[j['from'][0], j['from'][2], j['to'][0], j['to'][2]], trail=trail))
    for b in boxes:
        x1, x2 = sorted((b[0], b[2])); z1, z2 = sorted((b[1], b[3]))
        out.append(dict(rid=rid, job=None, label=b[4], box=[x1, z1, x2, z2], trail=False))
cfg = json.load(open('C:/ttl/own-world/server/config/ttl/bridge.json'))
for p in cfg['protect']:
    out.append(dict(rid='protect:' + p['name'], job=None, label='protect', box=[p['from'][0], p['from'][2], p['to'][0], p['to'][2]], trail=False))
json.dump(out, open(C.HERE + 'boxes.json', 'w'), indent=0)
AREAS = {'eur': (400, 850, 1700, 2310), 'lub': (-3700, -490, -3480, 90), 'link': (480, 440, 620, 650)}
for n, (a, b, c, d) in AREAS.items():
    sel = [o for o in out if not (o['box'][2] < a or o['box'][0] > c or o['box'][3] < b or o['box'][1] > d)]
    rids = {}
    for o in sel:
        r = rids.setdefault(o['rid'], [10**9, 10**9, -10**9, -10**9, 0, 0])
        r[0] = min(r[0], o['box'][0]); r[1] = min(r[1], o['box'][1]); r[2] = max(r[2], o['box'][2]); r[3] = max(r[3], o['box'][3])
        r[4] += 1; r[5] += o['trail']
    print(n, len(sel), 'boxes')
    for k, v in sorted(rids.items()):
        print('  ', k, v)
