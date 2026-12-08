import json, glob, os
mm = json.load(open('sweep_mm.json'))
boxes = []
for f in glob.glob('C:/ttl/r2-src/world/build/receipts/*.json'):
    try: d = json.load(open(f))
    except Exception: continue
    for key in ('boxes', 'boxes_placed'):
        for b in d.get(key) or []:
            if isinstance(b, dict) and 'from' in b:
                a, c = b['from'], b['to']
                boxes.append((min(a[0], c[0]), min(a[2], c[2]), max(a[0], c[0]), max(a[2], c[2]), os.path.basename(f)))
M = 24
out = []
for k, v in mm.items():
    x, z = map(int, k.split(','))
    if any(a - M <= x + 15 and x <= c + M and b - M <= z + 15 and z <= d + M for a, b, c, d, _ in boxes): continue
    out.append((v['n'], x, z, v['y'], v['top']))
out.sort(reverse=True)
print(len(mm), 'chunks with surface man-made;', len(out), 'outside receipt boxes')
for o in out[:80]: print(o)
json.dump(out, open('mm_outside.json', 'w'))
