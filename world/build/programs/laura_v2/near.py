import json, glob, os, sys
A = [int(v) for v in sys.argv[1:5]] if len(sys.argv) > 4 else (1180, 980, 1620, 1660)
for f in glob.glob('C:/ttl/r2-src/world/build/receipts/*.json'):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    if not isinstance(d, dict):
        continue
    for b in d.get('boxes_placed', []) or []:
        fr, to = b.get('from'), b.get('to')
        if not fr or not to or len(fr) < 3:
            continue
        if fr[0] <= A[2] and to[0] >= A[0] and fr[2] <= A[3] and to[2] >= A[1]:
            print(os.path.basename(f), fr, to, str(b.get('what'))[:70])
