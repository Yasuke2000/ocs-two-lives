"""Read every block of the Dwargon front work area (64^3 chunks) into cache/<tag>_blocks.pkl (own file)."""
import pickle, sys
sys.path.insert(0, "C:/ttl/r2-src/world/build/jura_tools")
import jt  # noqa
tag = sys.argv[1]
X1, X2, Z1, Z2, Y1, Y2 = 700, 860, -1445, -1296, 136, 206
out = {}
for x in range(X1, X2 + 1, 64):
    for z in range(Z1, Z2 + 1, 64):
        for y in range(Y1, Y2 + 1, 64):
            out.update(jt.blocks(x, y, z, min(x + 63, X2), min(y + 63, Y2), min(z + 63, Z2)))
pickle.dump(out, open(f"cache/{tag}_blocks.pkl", "wb"))
print(len(out))
