"""Fit the handover sealed-cave carve (3 stitched pieces) into the real hill near (-120,-400)."""
import sys, json, pickle
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
import jt, program
D = "C:/ttl/r2-handover/05-canonlocaties/Dwargon-en-Sealed-Cave/"
cells = {}
for i, off in ((0, 0), (1, 30), (2, 60)):
    bp = program.load_structure(D + f"cave-recreated-{i}.nbt")
    for (x, y, z), s in bp.blocks.items():
        cells[(x, y, z + off)] = s
air = [(x, y, z) for (x, y, z), s in cells.items() if "air" in s]
H, BL, _ = jt.hm(-230, -510, -10, -290, "terrain")
pickle.dump((cells, H, BL), open("fit_data.pkl", "wb"))
def rot(x, z, r):  # clockwise quarter turns within 88x88
    for _ in range(r):
        x, z = 87 - z, x
    return x, z
best = []
cols = {}
for (x, y, z) in air:
    cols[(x, z)] = max(cols.get((x, z), 0), y)
# tunnel mouth = the air column with greatest z (south tip)
mz = max(z for (x, z) in cols); mouth = [c for c in cols if c[1] == mz]
for r in range(4):
    for ox in range(-190, -50, 4):
        for oz in range(-470, -330, 4):
            for floor in range(60, 96, 2):
                oy = floor - 3   # design floor solid at y=3 -> walking at y=4
                bad = 0; cover = []
                for (x, z), ytop in cols.items():
                    rx, rz = rot(x, z, r); wx, wz = ox + rx - 44, oz + rz - 44
                    h = H.get((wx, wz))
                    if h is None: bad += 999; break
                    c = h - (oy + ytop)
                    if (x, z) in mouth: continue
                    if c < 4: bad += 1
                    cover.append(c)
                if bad > 6: continue
                # mouth should be at ground: ground near mouth ~ floor
                mx, mz2 = rot(mouth[0][0], mouth[0][1], r); wx, wz = ox + mx - 44, oz + mz2 - 44
                # look 1..6 beyond mouth in the outward direction
                dx, dz = rot(mouth[0][0], mouth[0][1] + 1, r)
                dx, dz = dx - mx, dz - mz2
                gaps = [H.get((wx + dx * k, wz + dz * k), 999) - (oy + 3) for k in range(1, 8)]
                if not any(-1 <= g <= 1 for g in gaps[2:]): continue
                dist = abs(ox + 0 - (-120)) + abs(oz - (-400))
                best.append((bad, dist, -min(cover), r, ox, oz, floor, gaps))
best.sort()
for b in best[:15]: print(b)
