import json, re
A = json.load(open('audit_out.json')); Hh = json.load(open('hang_out.json'))
FIXED = [(759, -1341, 784, -1296, 'fixed 01'), (676, -1306, 692, -1295, 'fixed 05'), (560, -1835, 650, -1775, 'fixed 02'),
         (650, -1585, 700, -1550, 'fixed 04'), (640, -1470, 675, -1440, 'fixed 03: trail now linked')]
def fixed(x, z):
    for a, b, c, d, t in FIXED:
        if a <= x <= c and b <= z <= d: return t
    return None
def num(s):
    m = re.search(r'(\d+)(?:\.\.(\d+))?', s); return int(m.group(2) or m.group(1)) if m else 0
lines = []; tot = {}
for road in A:
    runs = A[road]['runs']; hang = Hh.get(road, [])
    items = []
    for r in hang:
        if r['n'] < 5: continue
        f = fixed(r['from'][0], r['from'][2])
        items.append((r['arc'], f"hanging dirt fill over a gap: ({r['from'][0]},{r['from'][1]},{r['from'][2]}) -> ({r['to'][0]},{r['to'][1]},{r['to'][2]}), {r['len']} long, gap up to {r['max_gap']} deep" + (f" [{f}]" if f else "")))
    for r in runs:
        k = r['kind']; x, y, z = r['frm']; f = fixed(x, z)
        if k == 'raised' and r['n'] >= 3:
            items.append((r['arc'], f"causeway {r['n']} long at ({x},{y},{z}) -> ({r['to'][0]},{r['to'][1]},{r['to'][2]}): {r['detail']}" + (f" [{f}]" if f else "")))
        elif k == 'raised_side' and r['n'] >= 5 and num(r['detail']) >= 4:
            items.append((r['arc'], f"one-sided wall {r['n']} long at ({x},{y},{z}) -> ({r['to'][0]},{r['to'][1]},{r['to'][2]}): {r['detail']}" + (f" [{f}]" if f else "")))
        elif k == 'trench' and r['n'] >= 4:
            items.append((r['arc'], f"cut/trench {r['n']} long at ({x},{y},{z}) -> ({r['to'][0]},{r['to'][1]},{r['to'][2]}): {r['detail']}" + (f" [{f}]" if f else "")))
        elif k == 'step':
            items.append((r['arc'], f"step >= 2 at ({x},{y},{z}): {r['detail']}" + (f" [{f}]" if f else "")))
        elif k == 'gap' and r['n'] >= 3:
            items.append((r['arc'], f"no surface {r['n']} blocks at ({x},{y},{z}) -> ({r['to'][0]},{r['to'][1]},{r['to'][2]}): {r['detail']}" + (f" [{f}]" if f else "")))
        elif k == 'wet' and r['n'] >= 1:
            items.append((r['arc'], f"water on the line at ({x},{y},{z})" + (f" [{f}]" if f else "")))
    # merge consecutive wet singles
    items.sort()
    c = {}
    for r in runs: c[r['kind']] = c.get(r['kind'], 0) + r['n']
    nh = sum(r['n'] for r in hang)
    lines.append(f"\n#### `{road}` ({A[road]['samples']} samples; hanging-fill cells {nh}; " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())) + ")\n")
    if not items: lines.append("- no significant defect\n")
    last_wet = None
    for arc, t in items:
        if t.startswith('water on the line'):
            if last_wet is not None and arc - last_wet < 3: last_wet = arc; continue
            last_wet = arc
        lines.append(f"- arc {arc:.0f}: {t}\n")
open('defects.md', 'w').write("".join(lines))
print(len(lines))
