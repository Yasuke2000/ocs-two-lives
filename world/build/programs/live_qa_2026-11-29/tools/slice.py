"""ASCII slice. python slice.py x|z <fixed> <from> <to> <y1> <y2>  (x: fixed x, horizontal axis z)"""
import sys, mca, tops
ax, f, a, b, y1, y2 = sys.argv[1], *map(int, sys.argv[2:7])
CH = {}
def ch(s):
    n = tops.short(s)
    if tops.airlike(s): return "." if n in ("air", "cave_air") else ","
    m = {"grass_block": "g", "dirt": "d", "coarse_dirt": "c", "dirt_path": "p", "stone": "s", "cobblestone": "o", "gravel": "v",
         "sandstone": "S", "smooth_sandstone": "M", "cut_sandstone": "C", "water": "~", "andesite": "a", "tuff": "t",
         "snow_block": "w", "deepslate_bricks": "B", "deepslate_tiles": "T", "lantern": "L", "barrel": "R"}
    if n in m: return m[n]
    if n.endswith("_slab"): return "_"
    if n.endswith("_stairs"): return "/"
    if "leaves" in n: return "*"
    if n.endswith("_log"): return "|"
    if "fence" in n or n.endswith("_wall"): return "#"
    CH.setdefault(n, chr(ord("A") + len(CH) % 26).lower() if False else str(len(CH) % 10))
    return CH[n]
print("     " + "".join(str(abs(v) % 10) for v in range(a, b + 1)))
for y in range(y2, y1 - 1, -1):
    row = ""
    for v in range(a, b + 1):
        s = mca.block(f, y, v) if ax == "x" else mca.block(v, y, f)
        row += ch(s) if s else " "
    print(f"{y:4} {row}")
print({v: k for k, v in CH.items()})
