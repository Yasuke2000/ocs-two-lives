"""walk.py y0 x1,z1 x2,z2 ... : walk a polyline on foot starting near feet height y0. Uses real block heights
(bottom slabs/stairs = +0.5, paths/farmland = +0.94) and reports rises > 1.25 (cannot jump), drops > 3, and
missing 2-block headroom. Reads blocks through the bridge in 32x32x32 tiles."""
import sys
sys.path.insert(0, r"C:\ttl\r2-src\tools\forge"); sys.path.insert(1, r"C:\ttl\r2-src\tools")
import client

PASS = ("air", "short_grass", "tall_grass", "fern", "flower", "dandelion", "poppy", "carpet", "torch", "lantern",
        "snow", "door", "pressure_plate", "rail", "button", "sign", "banner", "vine", "dead_bush", "sapling", "light", "tulip",
        "oxeye", "cornflower", "allium", "orchid", "lily_of", "bush", "seagrass", "kelp", "chain", "end_rod", "ladder", "lightning_rod")

def top_of(s):
    """height of the walkable top inside this block (0 = nothing to stand on)"""
    n = s.split("[")[0].split(":")[-1]
    if n == "air" or n == "cave_air":
        return 0.0
    if "water" in n or "lava" in n:
        return -1.0
    if "carpet" in n:
        return 0.0625
    if "slab" in n:
        return 1.0 if ("type=top" in s or "type=double" in s) else 0.5
    if "stairs" in n:
        return 1.0 if "half=top" in s else 0.75   # walk up stairs: treat as half step
    if n in ("dirt_path", "farmland"):
        return 0.94
    if "door" in n and "trapdoor" not in n:
        return 0.0
    if any(k in n for k in PASS) and "leaves" not in n:
        return 0.0
    return 1.0

def blocks_head(s):
    n = s.split("[")[0].split(":")[-1]
    if "door" in n and "trapdoor" not in n:
        return False
    if "carpet" in n:
        return False
    return top_of(s) != 0.0 or "leaves" in n

def main():
    y0 = int(sys.argv[1])
    pts = [tuple(map(int, a.split(","))) for a in sys.argv[2:]]
    br = client.Bridge(timeout=600)
    tiles = {}
    def at(x, yy, z):
        key = (x // 32, z // 32, yy // 32)
        if key not in tiles:
            tx, tz, ty = key
            d = br.get("region", dim="minecraft:overworld", x1=tx * 32, y1=ty * 32, z1=tz * 32, x2=tx * 32 + 31, y2=ty * 32 + 31, z2=tz * 32 + 31, mode="blocks")
            tiles[key] = (client.decode_blocks(d, "walk"), d["origin"])
        bp, (ox, oy, oz) = tiles[key]
        return bp.blocks.get((x - ox, yy - oy, z - oz), "minecraft:air")
    def surfaces(x, z, cur):
        """standing heights (float) in this column between cur-4 and cur+2 with 1.8 headroom"""
        out = []
        for yy in range(int(cur) + 2, int(cur) - 5, -1):
            t = top_of(at(x, yy, z))
            if t <= 0:
                continue
            h = yy + t
            # headroom: blocks whose space overlaps [h, h+1.8)
            ok = True
            for k in (1, 2):
                b = at(x, yy + k, z)
                if blocks_head(b) and not (k == 2 and h + 1.8 <= yy + 2):
                    ok = False
            if t < 1.0 and blocks_head(at(x, yy + 1, z)):
                ok = False
            if ok:
                out.append(h)
        return out
    cur = float(y0) - 0.0
    first = surfaces(pts[0][0], pts[0][1], y0)
    if first:
        cur = min(first, key=lambda h: abs(h - y0))
    bad = steps = 0; lo = hi = cur
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = max(abs(bx - ax), abs(bz - az))
        for i in range(1, n + 1):
            x = round(ax + (bx - ax) * i / n); z = round(az + (bz - az) * i / n)
            steps += 1
            c = [h for h in surfaces(x, z, cur) if h - cur <= 1.25 and cur - h <= 3.0]
            if not c:
                bad += 1
                if bad <= 60:
                    col = [at(x, int(cur) + k, z).split(":")[-1][:22] for k in (-1, 0, 1, 2)]
                    print(f"BLOCKED at {x},{z} from h={cur:.2f}: y{int(cur)-1}..{int(cur)+2} = {col}")
                anyh = surfaces(x, z, cur + 2) + surfaces(x, z, cur - 3)
                if anyh:
                    cur = min(anyh, key=lambda v: abs(v - cur))
                continue
            h = min(c, key=lambda v: abs(v - cur))
            if cur - h > 1.5 and bad <= 10:
                print(f"drop {cur - h:.1f} at {x},{z}")
            cur = h; lo = min(lo, cur); hi = max(hi, cur)
    print(f"steps={steps} blocked={bad} feet_range={lo:.1f}..{hi:.1f} end={cur:.1f}")

main()
