import json, glob, re, os, collections
B = {json.loads(l)['road']: json.loads(l) for l in open('before.jsonl')}
F = {json.loads(l)['road']: json.loads(l) for l in open('final.jsonl')}
cmds = collections.Counter(); passes = collections.defaultdict(set)
for f in glob.glob('log_rf_*.txt'):
    m = re.match(r'log_rf_(.+?)(?:_p(\d))?\.txt$', os.path.basename(f)); road = m.group(1); passes[road].add(m.group(2) or '1')
    cmds[road] += sum(1 for l in open(f) if l.startswith('> ') and 'ttlcapture' not in l and 'forceload' not in l and ' if loaded' not in l and l.strip() != '> list')
K = ('raised', 'raised_side', 'floating', 'step', 'gap')
def w(d): return ", ".join(f"{k} {d['walk'][k]}" for k in K if d['walk'].get(k)) or "none"
print("| Road | Before: hanging fill cells (open gorge); walk flags | Commands (passes) | After: hanging (open); walk flags; planner leftovers |")
print("|---|---|---|---|")
for r, b in B.items():
    a = F[r]; left = {k: v for k, v in a['still_planned'].items() if k != 'keep'}
    print(f"| `{r}` | {b['hanging_cells']} ({b['hanging_open']}); {w(b)} | {cmds.get(r, 0)} ({','.join(sorted(passes.get(r, []))) or '-'}) | {a['hanging_cells']} ({a['hanging_open']}); {w(a)}; {sum(left.values())} samples ({a['planned_commands']} cmds) |")
tb = sum(b['hanging_cells'] for b in B.values()); ta = sum(a['hanging_cells'] for a in F.values())
ob = sum(b['hanging_open'] for b in B.values()); oa = sum(a['hanging_open'] for a in F.values())
print(f"\nTotals: hanging fill cells {tb} -> {ta}; over an open gorge {ob} -> {oa}; commands {sum(cmds.values())}.")
