"""Surface man-made blocks per chunk over all downloaded regions (top_any column), for the structure sweep."""
import mca, tops, numpy as np, collections, json, glob, re
MM_KEYS = ("planks", "brick", "_stairs", "_slab", "_wall", "fence", "lantern", "barrel", "glass", "wool", "concrete",
           "deepslate_tile", "polished_", "chiseled", "cut_", "smooth_", "torch", "chest", "door", "trapdoor", "banner",
           "carpet", "bell", "anvil", "campfire", "chain", "sign", "hay_block", "bookshelf", "crafting", "furnace",
           "quartz", "copper", "stripped", "lectern", "bed", "pillar", "cobbled_deepslate", "tuff_bricks", "iron_bars")
ROADSLAB = ("cobblestone_slab", "andesite_slab", "smooth_sandstone_slab", "cut_sandstone_slab", "stone_slab")
def mm(n):
    s = tops.short(n)
    if s in ROADSLAB: return False
    return any(k in s for k in MM_KEYS)
res = {}
for f in sorted(glob.glob('regions/*.mca')):
    rx, rz = map(int, re.findall(r'r\.(-?\d+)\.(-?\d+)', f)[0])
    for cx in range(rx*32, rx*32+32):
        for cz in range(rz*32, rz*32+32):
            t = tops.chunk_tops(cx, cz)
            if t is None: continue
            ya, ba, yg, bg = t
            ids = np.unique(ba)
            mmids = [i for i in ids if mm(mca.NAMES[i])]
            if not mmids: continue
            m = np.isin(ba, mmids)
            n = int(m.sum())
            if n < 3: continue
            c = collections.Counter(tops.short(mca.NAMES[i]) for i in ba[m])
            res[f"{cx*16},{cz*16}"] = {"n": n, "y": int(np.median(ya[m])), "top": dict(c.most_common(5))}
json.dump(res, open('sweep_mm.json', 'w'))
print(len(res), "chunks with surface man-made blocks")
