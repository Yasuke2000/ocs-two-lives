import re, importlib, sys
import mca as M1
cur = M1
cur.RDIR = r'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/regions_fix'
# a second, independent reader on the pre-night copy
import importlib.util
spec = importlib.util.spec_from_file_location("mca_pre", "mca.py"); pre = importlib.util.module_from_spec(spec); spec.loader.exec_module(pre)
pre.RDIR = r'C:/Users/david/AppData/Local/Temp/claude/ad12e9aba770b614/9dc9ac34-8c09-422e-a0a9-bffc4e93e1bc/scratchpad/preplan/regions'
OW = "execute in minecraft:overworld run "
out = []; n = 0
for l in open('log_rf_western_belt_road_p1.txt'):
    if not l.startswith('> ') or 'clone' not in l: continue
    x, y, z, _, _, _, x2, T, z2 = map(int, re.findall(r'clone (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+)', l)[0])
    orig = pre.block(x, y, z); now = cur.block(x, T, z)
    n += 1
    if now and now.split('[')[0] in ('minecraft:air', 'minecraft:cave_air') or (now and now.split('[')[0] == 'minecraft:dirt' and orig and 'dirt' not in orig):
        out.append(f"{OW}setblock {x} {T} {z} {orig}")
print(n, 'doubled cells,', len(out), 'to repair'); print("\n".join(out[:5]))
open('cmd_fix_double_western.txt', 'w').write("\n".join(out) + "\n")
