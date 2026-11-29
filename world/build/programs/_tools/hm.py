"""hm.py x1 z1 x2 z2 [terrain|world] [step] -> saves heights json, prints coarse grid of heights (and water/lava marks)."""
import json, sys
from pathlib import Path
sys.path.insert(0, r"C:\ttl\r2-src\tools\forge"); sys.path.insert(1, r"C:\ttl\r2-src\tools")
import client
x1, z1, x2, z2 = map(int, sys.argv[1:5])
surf = sys.argv[5] if len(sys.argv) > 5 else "terrain"
step = int(sys.argv[6]) if len(sys.argv) > 6 else 8
d = client.Bridge(timeout=600).get("region", dim="minecraft:overworld", x1=x1, y1=0, z1=z1, x2=x2, y2=0, z2=z2, mode="heightmap", surface=surf)
w, l = d["size"]
blocks = []
for c, v in d["blocks_rle"]:
    blocks.extend([v] * c)
pal = d["block_palette"]
out = Path(r"C:\ttl\r2-src\world\build\programs\_tools\cache") ; out.mkdir(exist_ok=True)
f = out / f"hm_{x1}_{z1}_{x2}_{z2}_{surf}.json"
f.write_text(json.dumps({"from": [x1, z1], "size": [w, l], "h": d["heights"], "b": [pal[i] if i >= 0 else None for i in blocks]}))
print("saved", f)
print("     " + " ".join(f"{x1+i:>5}"[-5:] for i in range(0, w, step)))
for z in range(0, l, step):
    row = []
    for x in range(0, w, step):
        i = z * w + x
        h = d["heights"][i]; b = blocks[i]
        m = ""
        if b >= 0 and ("water" in pal[b]): m = "~"
        if b >= 0 and ("lava" in pal[b]): m = "!"
        row.append(f"{h}{m}".rjust(5))
    print(f"{z1+z:>5}" + " ".join(row))
