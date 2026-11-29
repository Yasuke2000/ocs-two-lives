"""Terrain-aware placement helpers on top of kit.py (own code). A Site wraps a program whose origin is fixed in world
coords and a heightmap fetched once through the bridge; every piece gets its own ground level from the real terrain."""
import json, math, random, statistics, sys
sys.path.insert(0, r"C:\ttl\r2-src\tools\forge"); sys.path.insert(1, r"C:\ttl\r2-src\tools")
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
import client
from kit import P, house, cone, OPP

class Site:
    def __init__(self, name, x1, z1, x2, z2, y_lo=None, y_hi=None, pad=0):
        self.x1, self.z1, self.x2, self.z2 = x1, z1, x2, z2
        d = client.Bridge(timeout=900).get("region", dim="minecraft:overworld", x1=x1, y1=0, z1=z1, x2=x2, y2=0, z2=z2,
                                           mode="heightmap", surface="terrain")
        self.w, self.l = d["size"]
        blk = []
        for c, v in d["blocks_rle"]:
            blk.extend([v] * c)
        self.h = d["heights"]; self.b = [d["block_palette"][i] if i >= 0 else "" for i in blk]
        hs = [h for h in self.h if h is not None]
        self.OY = (y_lo if y_lo is not None else min(hs) - 6)
        top = (y_hi if y_hi is not None else max(hs) + 40)
        self.p = P(name, [x2 - x1 + 1, top - self.OY + 1, z2 - z1 + 1])
    # world <-> local
    def L(self, x, y, z):
        return [x - self.x1, y - self.OY, z - self.z1]
    def H(self, x, z):
        i = (z - self.z1) * self.w + (x - self.x1)
        return self.h[i], self.b[i]
    def ground(self, x1, z1, x2, z2, how="median"):
        hs = [self.H(x, z)[0] for x in range(x1, x2 + 1) for z in range(z1, z2 + 1)]
        hs = [h for h in hs if h is not None]
        if how == "min":
            return min(hs)
        if how == "max":
            return max(hs)
        return int(statistics.median(hs))
    def wet(self, x1, z1, x2, z2):
        return sum(1 for x in range(x1, x2 + 1) for z in range(z1, z2 + 1) if "water" in self.H(x, z)[1] or "lava" in self.H(x, z)[1])
    def house(self, x, z, w, d, door, rng, styles, floors=2):
        """house at world min corner (x,z); ground = median terrain top; foundations to the lowest column."""
        g = self.ground(x, z, x + w - 1, z + d - 1)
        lo = self.ground(x - 1, z - 1, x + w, z + d, "min")
        lx, ly, lz = self.L(x, g, z)
        house(self.p, lx, lz, w, d, ly, door, rng, styles, found_y=max(0, lo - 2 - self.OY), floors=floors)
        # clear terrain bumps right in front of the door and above the roofline footprint ring
        return g
    def pad(self, x1, z1, x2, z2, y, block, clear=4, found="minecraft:cobblestone"):
        """level platform at top y (world), filled down to the terrain, cleared above"""
        lo = self.ground(x1, z1, x2, z2, "min")
        p = self.p
        if lo < y:
            p.fill(self.L(x1, lo - 1, z1), self.L(x2, y - 1, z2), found)
        p.fill(self.L(x1, y, z1), self.L(x2, y, z2), block)
        if clear:
            p.clear(self.L(x1, y + 1, z1), self.L(x2, y + clear, z2))
    def dump(self, path):
        return self.p.dump(path)
    @property
    def origin(self):
        return [self.x1, self.OY, self.z1]

def chapel(s, x, z, facing="south", g=None, wall="minecraft:calcite", roof="minecraft:deepslate_tile_stairs"):
    """Small Western-Church chapel 7x11 with a bell turret. (x,z) min corner; long axis along z; door on `facing` end."""
    w, d = 7, 11
    g = g or s.ground(x, z, x + w - 1, z + d - 1)
    lo = s.ground(x - 1, z - 1, x + w, z + d, "min")
    p, L = s.p, s.L
    p.fill(L(x, lo - 2, z), L(x + w - 1, g - 1, z + d - 1), "minecraft:stone_bricks")
    p.fill(L(x, g, z), L(x + w - 1, g, z + d - 1), "minecraft:polished_andesite")
    p.walls(L(x, g + 1, z), L(x + w - 1, g + 6, z + d - 1), wall)
    p.clear(L(x + 1, g + 1, z + 1), L(x + w - 2, g + 6, z + d - 2))
    for zz in range(z + 2, z + d - 2, 3):
        p.fill(L(x, g + 2, zz), L(x, g + 4, zz), "minecraft:light_blue_stained_glass_pane")
        p.fill(L(x + w - 1, g + 2, zz), L(x + w - 1, g + 4, zz), "minecraft:light_blue_stained_glass_pane")
    p.roof(L(x - 1, g + 7, z - 1), L(x + w, 0, z + d), "gable", roof, axis="z", fill=wall)
    dz = z + d - 1 if facing == "south" else z
    p.door(L(x + 3, g + 1, dz), facing, "minecraft:spruce_door")
    p.set(L(x + 3, g + 3, dz), wall)
    az = z + 1 if facing == "south" else z + d - 2
    p.fill(L(x + 2, g + 1, az), L(x + 4, g + 1, az), "minecraft:quartz_bricks")
    p.set(L(x + 3, g + 2, az), "minecraft:gold_block")
    for zz in range(z + 3, z + d - 3, 2):
        p.set(L(x + 1, g + 1, zz), f"minecraft:spruce_stairs[facing={facing}]")
        p.set(L(x + 5, g + 1, zz), f"minecraft:spruce_stairs[facing={facing}]")
    p.set(L(x + 3, g + 6, z + d // 2), "minecraft:lantern[hanging=true]")
    # bell turret over the door end
    tz = dz
    p.fill(L(x + 2, g + 7, tz), L(x + 4, g + 11, tz), wall)
    p.clear(L(x + 3, g + 9, tz), L(x + 3, g + 10, tz))
    p.set(L(x + 3, g + 10, tz), "minecraft:bell[attachment=ceiling,facing=north]")
    p.set(L(x + 3, g + 12, tz), "minecraft:quartz_slab")
    p.set(L(x + 3, g + 13, tz), "minecraft:gold_block")
    oz = 1 if facing == "south" else -1
    p.set(L(x + 3, g, dz + oz), "minecraft:polished_andesite"); p.clear(L(x + 3, g + 1, dz + oz), L(x + 3, g + 3, dz + oz))
    return g

def well(s, x, z, g=None):
    g = g or s.ground(x - 2, z - 2, x + 2, z + 2)
    p, L = s.p, s.L
    p.fill(L(x - 1, g - 3, z - 1), L(x + 1, g, z + 1), "minecraft:cobblestone")
    p.set(L(x, g - 1, z), "minecraft:water"); p.set(L(x, g, z), "minecraft:water")
    p.walls(L(x - 1, g + 1, z - 1), L(x + 1, g + 1, z + 1), "minecraft:cobblestone_wall")
    p.set(L(x, g + 1, z), "minecraft:air")
    for (a, b) in ((x - 1, z - 1), (x + 1, z + 1), (x - 1, z + 1), (x + 1, z - 1)):
        p.fill(L(a, g + 2, b), L(a, g + 3, b), "minecraft:spruce_fence")
    p.fill(L(x - 1, g + 4, z - 1), L(x + 1, g + 4, z + 1), "minecraft:spruce_slab")
    p.set(L(x, g + 3, z), "minecraft:chain")
    return g

def watchtower(s, x, z, h=12, g=None, roof="minecraft:spruce_stairs"):
    """5x5 stone-and-timber watchtower with a ladder and lookout, centre (x,z)."""
    g = g or s.ground(x - 2, z - 2, x + 2, z + 2)
    lo = s.ground(x - 3, z - 3, x + 3, z + 3, "min")
    p, L = s.p, s.L
    p.fill(L(x - 2, lo - 2, z - 2), L(x + 2, g, z + 2), "minecraft:cobblestone")
    p.walls(L(x - 2, g + 1, z - 2), L(x + 2, g + h, z + 2), "minecraft:stone_bricks")
    p.clear(L(x - 1, g + 1, z - 1), L(x + 1, g + h, z + 1))
    for (a, b) in ((x - 2, z - 2), (x + 2, z - 2), (x - 2, z + 2), (x + 2, z + 2)):
        p.fill(L(a, g + 1, b), L(a, g + h + 3, b), "minecraft:spruce_log")
    p.fill(L(x - 1, g + h, z - 1), L(x + 1, g + h, z + 1), "minecraft:spruce_planks")
    for yy in range(g + 1, g + h + 1):
        p.set(L(x, yy, z + 1), "minecraft:ladder[facing=north]")
    p.fill(L(x - 2, g + h + 1, z - 2), L(x + 2, g + h + 1, z + 2), "minecraft:spruce_fence")
    p.clear(L(x - 1, g + h + 1, z - 1), L(x + 1, g + h + 2, z + 1))
    p.set(L(x, g + h + 1, z + 1), "minecraft:ladder[facing=north]") if False else None
    p.roof(L(x - 3, g + h + 4, z - 3), L(x + 3, 0, z + 3), "hip", roof, fill="minecraft:spruce_planks")
    p.clear(L(x, g + 1, z - 2), L(x, g + 2, z - 2))  # door gap (north)
    p.set(L(x, g + 5, z + 2), "minecraft:air"); p.set(L(x - 2, g + 8, z), "minecraft:air"); p.set(L(x + 2, g + 8, z), "minecraft:air")
    p.set(L(x, g + h - 1, z - 1), "minecraft:lantern[hanging=true]") if False else None
    return g

def stall(s, x, z, color, g=None, axis="x"):
    g = g or s.ground(x - 1, z - 1, x + 1, z + 1)
    p, L = s.p, s.L
    if axis == "x":
        p.fill(L(x - 1, g + 1, z), L(x + 1, g + 1, z), "minecraft:spruce_slab[type=top]")
        p.fill(L(x - 1, g + 2, z), L(x - 1, g + 3, z), "minecraft:spruce_fence"); p.fill(L(x + 1, g + 2, z), L(x + 1, g + 3, z), "minecraft:spruce_fence")
        p.fill(L(x - 1, g + 4, z - 1), L(x + 1, g + 4, z + 1), color)
        p.set(L(x, g + 2, z), "minecraft:barrel[facing=up]") if False else None
    else:
        p.fill(L(x, g + 1, z - 1), L(x, g + 1, z + 1), "minecraft:spruce_slab[type=top]")
        p.fill(L(x, g + 2, z - 1), L(x, g + 3, z - 1), "minecraft:spruce_fence"); p.fill(L(x, g + 2, z + 1), L(x, g + 3, z + 1), "minecraft:spruce_fence")
        p.fill(L(x - 1, g + 4, z - 1), L(x + 1, g + 4, z + 1), color)
    return g

def farm(s, x1, z1, x2, z2, crop="minecraft:wheat[age=7]"):
    g = s.ground(x1, z1, x2, z2)
    p, L = s.p, s.L
    s.pad(x1, z1, x2, z2, g, "minecraft:farmland[moisture=7]", clear=3, found="minecraft:dirt")
    p.fill(L(x1, g + 1, z1), L(x2, g + 1, z2), crop)
    mz = (z1 + z2) // 2
    p.fill(L(x1, g, mz), L(x2, g, mz), "minecraft:water")
    p.fill(L(x1, g + 1, mz), L(x2, g + 1, mz), "minecraft:air")
    p.fill(L(x1 - 1, g + 1, z1 - 1), L(x2 + 1, g + 1, z1 - 1), "minecraft:oak_fence")
    p.fill(L(x1 - 1, g + 1, z2 + 1), L(x2 + 1, g + 1, z2 + 1), "minecraft:oak_fence")
    p.fill(L(x1 - 1, g + 1, z1 - 1), L(x1 - 1, g + 1, z2 + 1), "minecraft:oak_fence")
    p.fill(L(x2 + 1, g + 1, z1 - 1), L(x2 + 1, g + 1, z2 + 1), "minecraft:oak_fence")
    p.set(L(x1 - 1, g + 1, mz + 1), "minecraft:oak_fence_gate[facing=west]")
    return g

def hall(s, x, z, w, d, door, wall="minecraft:spruce_planks", frame="minecraft:stripped_spruce_log", roof="minecraft:spruce_stairs", h=6, g=None, base="minecraft:cobblestone"):
    """Big single-storey hall (market hall, mill hall, guild hall, inn common room)."""
    g = g or s.ground(x, z, x + w - 1, z + d - 1)
    lo = s.ground(x - 1, z - 1, x + w, z + d, "min")
    p, L = s.p, s.L
    x2, z2 = x + w - 1, z + d - 1
    p.fill(L(x, lo - 2, z), L(x2, g - 1, z2), base)
    p.fill(L(x, g, z), L(x2, g, z2), "minecraft:spruce_planks")
    p.walls(L(x, g + 1, z), L(x2, g + h, z2), wall)
    p.walls(L(x, g + 1, z), L(x2, g + 1, z2), base)
    p.clear(L(x + 1, g + 1, z + 1), L(x2 - 1, g + h, z2 - 1))
    for xx in range(x, x2 + 1, 4):
        p.fill(L(xx, g + 1, z), L(xx, g + h, z), frame); p.fill(L(xx, g + 1, z2), L(xx, g + h, z2), frame)
    for zz in range(z, z2 + 1, 4):
        p.fill(L(x, g + 1, zz), L(x, g + h, zz), frame); p.fill(L(x2, g + 1, zz), L(x2, g + h, zz), frame)
    for face in ((x, z, x2, z), (x, z2, x2, z2), (x, z, x, z2), (x2, z, x2, z2)):
        p.windows(L(face[0], g + 2, face[1]), L(face[2], g + 4, face[3]), "minecraft:glass_pane", spacing=3, height=2, margin=2)
    axis = "x" if w >= d else "z"
    p.roof(L(x - 1, g + h + 1, z - 1), L(x2 + 1, 0, z2 + 1), "gable", roof, axis=axis, fill=wall)
    if door in ("north", "south"):
        dz = z if door == "north" else z2
        p.clear(L(x + w // 2 - 1, g + 1, dz), L(x + w // 2 + 1, g + 3, dz))
        oz = -1 if door == "north" else 1
        p.fill(L(x + w // 2 - 1, g, dz + oz), L(x + w // 2 + 1, g, dz + oz), base)
        p.clear(L(x + w // 2 - 1, g + 1, dz + oz), L(x + w // 2 + 1, g + 3, dz + oz))
    else:
        dx = x if door == "west" else x2
        p.clear(L(dx, g + 1, z + d // 2 - 1), L(dx, g + 3, z + d // 2 + 1))
        ox = -1 if door == "west" else 1
        p.fill(L(dx + ox, g, z + d // 2 - 1), L(dx + ox, g, z + d // 2 + 1), base)
        p.clear(L(dx + ox, g + 1, z + d // 2 - 1), L(dx + ox, g + 3, z + d // 2 + 1))
    for xx in range(x + 2, x2 - 1, 5):
        p.set(L(xx, g + h, (z + z2) // 2), "minecraft:lantern[hanging=true]")
    return g

def road_cells(margin=3, box=None):
    """(x,z) cells within `margin` of any worldgen road centreline (roads.json), optionally limited to box (x1,z1,x2,z2)."""
    import math as _m
    roads = json.load(open(r"C:\ttl\r2-handover\02-kaart-en-terrein\terrain\roads.json"))["roads"]
    out = set()
    for r in roads:
        pts = r["points"]
        for (ax, az, *_), (bx, bz, *_) in zip(pts, pts[1:]):
            if box and (max(ax, bx) < box[0] - 10 or min(ax, bx) > box[2] + 10 or max(az, bz) < box[1] - 10 or min(az, bz) > box[3] + 10):
                continue
            n = max(1, int(max(abs(bx - ax), abs(bz - az))))
            for k in range(n + 1):
                x = ax + (bx - ax) * k / n; z = az + (bz - az) * k / n
                rr = r.get("half", 1) + margin
                for dx in range(-int(rr) - 1, int(rr) + 2):
                    for dz in range(-int(rr) - 1, int(rr) + 2):
                        if dx * dx + dz * dz <= rr * rr:
                            out.add((round(x) + dx, round(z) + dz))
    return out

def clash(cells, x1, z1, x2, z2):
    return any((x, z) in cells for x in range(x1, x2 + 1) for z in range(z1, z2 + 1))
