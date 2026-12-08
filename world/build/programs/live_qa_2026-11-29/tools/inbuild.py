import re, glob, collections, site_access as S
NUM = re.compile(r"(?:setblock|fill|clone)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)(?:\s+(-?\d+)\s+(-?\d+)\s+(-?\d+))?")
hits = collections.defaultdict(list)
for f in sorted(glob.glob('log_rf_*.txt')) + sorted(glob.glob('log_flood*.txt')):
    for l in open(f):
        if not l.startswith('> ') or 'ttlcapture' in l or 'forceload' in l: continue
        m = NUM.search(l)
        if not m: continue
        v = [int(g) for g in m.groups() if g is not None]
        xs = [v[0]] + ([v[3]] if len(v) > 3 else []); zs = [v[2]] + ([v[5]] if len(v) > 3 else [])
        for site, (x1, z1, x2, z2, g) in S.SITES.items():
            if max(xs) >= x1 and min(xs) <= x2 and max(zs) >= z1 and min(zs) <= z2:
                hits[(site, f)].append(l.strip()[2:])
for k, v in sorted(hits.items()): print(k, len(v), v[0][-90:])
