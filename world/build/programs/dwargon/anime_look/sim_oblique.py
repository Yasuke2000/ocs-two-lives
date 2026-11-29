"""Oblique render of the simulated result: before heightmaps with columns re-topped from cache/after_blocks.pkl."""
import pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import view  # noqa
(WH, WB, WI), T = view.load("before")
A = pickle.load(open("cache/after_blocks.pkl", "rb"))
H2, B2 = dict(WH), dict(WB)
cols = {(x, z) for (x, y, z) in A}
for (x, z) in cols:
    h = WH.get((x, z))
    if h is None or h > 206:
        continue
    for y in range(h, 135, -1):
        s = A.get((x, y, z), "minecraft:air")
        if not (s.startswith("minecraft:air") or s.startswith("minecraft:cave_air")):
            H2[(x, z)], B2[(x, z)] = y, s
            break
xs = [k[0] for k in WH]; zs = [k[1] for k in WH]
print(view.oblique(view.HERE / "renders" / f"{sys.argv[1]}_oblique.png", H2, B2, min(xs), min(zs), max(xs), max(zs), ymin=60))
