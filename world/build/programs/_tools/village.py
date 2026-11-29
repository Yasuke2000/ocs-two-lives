"""Auto-layout for small settlements: fixed features first, then houses on a jittered grid around the centre,
skipping worldgen road corridors, water/lava, steep plots and occupied plots. Doors face the nearest road cell or
the centre. Own code."""
import math, random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from kit2 import Site, road_cells, clash

class Village:
    def __init__(self, name, cx, cz, r, seed=1, y_hi=None):
        self.cx, self.cz, self.r = cx, cz, r
        self.s = Site(name, cx - r - 12, cz - r - 12, cx + r + 12, cz + r + 12, y_hi=y_hi)
        self.rng = random.Random(seed)
        self.roads = road_cells(3, (cx - r - 12, cz - r - 12, cx + r + 12, cz + r + 12))
        self.busy = []
    def free(self, x1, z1, x2, z2, pad=2, steep=3):
        s = self.s
        if x1 - pad < s.x1 or z1 - pad < s.z1 or x2 + pad > s.x2 or z2 + pad > s.z2:
            return False
        for (a, b, c, d) in self.busy:
            if not (x2 + pad < a or x1 - pad > c or z2 + pad < b or z1 - pad > d):
                return False
        if clash(self.roads, x1 - 1, z1 - 1, x2 + 1, z2 + 1):
            return False
        if s.wet(x1 - 1, z1 - 1, x2 + 1, z2 + 1):
            return False
        if s.ground(x1, z1, x2, z2, "max") - s.ground(x1, z1, x2, z2, "min") > steep:
            return False
        return True
    def take(self, x1, z1, x2, z2):
        self.busy.append((x1, z1, x2, z2))
    def door_to(self, x1, z1, x2, z2):
        mx, mz = (x1 + x2) / 2, (z1 + z2) / 2
        best, bd = None, 1e9
        for (x, z) in self.roads:
            d = (x - mx) ** 2 + (z - mz) ** 2
            if d < bd:
                bd, best = d, (x, z)
        tx, tz = (best if best and bd < 60 ** 2 else (self.cx, self.cz))
        dx, dz = tx - mx, tz - mz
        if abs(dx) > abs(dz):
            return "east" if dx > 0 else "west"
        return "south" if dz > 0 else "north"
    def houses(self, n, styles, sizes=((7, 8), (8, 8), (8, 9), (9, 7)), floors=(1, 2, 2), spacing=12, rmin=10):
        pts = []
        for gx in range(-self.r, self.r + 1, spacing):
            for gz in range(-self.r, self.r + 1, spacing):
                d = math.hypot(gx, gz)
                if rmin <= d <= self.r:
                    pts.append((d + self.rng.random() * 6, gx, gz))
        pts.sort()
        placed = []
        for _, gx, gz in pts:
            if len(placed) >= n:
                break
            w, d = self.rng.choice(sizes)
            x = self.cx + gx + self.rng.randint(-2, 2); z = self.cz + gz + self.rng.randint(-2, 2)
            if not self.free(x, z, x + w - 1, z + d - 1):
                continue
            door = self.door_to(x, z, x + w - 1, z + d - 1)
            self.s.house(x, z, w, d, door, self.rng, styles, floors=self.rng.choice(floors))
            self.take(x, z, x + w - 1, z + d - 1)
            placed.append((x, z, w, d, door))
        return placed

COUNTRY = [
    {"wall": "minecraft:white_terracotta", "frame": "minecraft:spruce_log", "roof": "minecraft:spruce_stairs"},
    {"wall": "minecraft:spruce_planks", "frame": "minecraft:dark_oak_log", "roof": "minecraft:dark_oak_stairs"},
    {"wall": "minecraft:smooth_sandstone", "frame": "minecraft:oak_log", "roof": "minecraft:spruce_stairs"},
    {"wall": "minecraft:mud_bricks", "frame": "minecraft:spruce_log", "roof": "minecraft:dark_oak_stairs"},
    {"wall": "minecraft:cobblestone", "frame": "minecraft:oak_log", "roof": "minecraft:spruce_stairs", "base": "minecraft:mossy_cobblestone"},
]
