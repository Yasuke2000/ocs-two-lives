"""Minimal read-only Anvil (.mca) reader for 1.21 chunks: block states per column. Scratch tool."""
import struct, zlib, os, numpy as np

RDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "regions")
MINY = -64


class NBT:
    def __init__(self, data):
        self.d = data; self.p = 0

    def u(self, fmt, n):
        v = struct.unpack_from(fmt, self.d, self.p); self.p += n; return v[0]

    def string(self):
        n = self.u(">H", 2); s = self.d[self.p:self.p + n].decode("utf-8", "replace"); self.p += n; return s

    def payload(self, t):
        if t == 1: return self.u(">b", 1)
        if t == 2: return self.u(">h", 2)
        if t == 3: return self.u(">i", 4)
        if t == 4: return self.u(">q", 8)
        if t == 5: return self.u(">f", 4)
        if t == 6: return self.u(">d", 8)
        if t == 7:
            n = self.u(">i", 4); v = self.d[self.p:self.p + n]; self.p += n; return v
        if t == 8: return self.string()
        if t == 9:
            et = self.u(">B", 1); n = self.u(">i", 4); return [self.payload(et) for _ in range(n)]
        if t == 10:
            out = {}
            while True:
                tt = self.u(">B", 1)
                if tt == 0: return out
                k = self.string(); out[k] = self.payload(tt)
        if t == 11:
            n = self.u(">i", 4); v = np.frombuffer(self.d, ">i4", n, self.p); self.p += 4 * n; return v
        if t == 12:
            n = self.u(">i", 4); v = np.frombuffer(self.d, ">i8", n, self.p); self.p += 8 * n; return v
        raise ValueError(t)

    def root(self):
        t = self.u(">B", 1); self.string(); return self.payload(t)


def state_str(e):
    n = e["Name"]
    pr = e.get("Properties")
    if pr: n += "[" + ",".join(f"{k}={v}" for k, v in sorted(pr.items())) + "]"
    return n


GLOBAL = {}   # state string -> id
NAMES = []


def gid(s):
    if s not in GLOBAL:
        GLOBAL[s] = len(NAMES); NAMES.append(s)
    return GLOBAL[s]


gid("minecraft:air")
_regions = {}
_chunks = {}


def region(rx, rz):
    k = (rx, rz)
    if k not in _regions:
        f = os.path.join(RDIR, f"r.{rx}.{rz}.mca")
        _regions[k] = open(f, "rb").read() if os.path.exists(f) else None
    return _regions[k]


def chunk(cx, cz):
    """(384,16,16) uint16 array of global ids indexed [y-MINY, z, x], or None."""
    k = (cx, cz)
    if k in _chunks: return _chunks[k]
    data = region(cx >> 5, cz >> 5)
    arr = None
    if data:
        i = 4 * ((cx & 31) + (cz & 31) * 32)
        off = int.from_bytes(data[i:i + 3], "big"); cnt = data[i + 3]
        if off and cnt:
            p = off * 4096
            ln = struct.unpack_from(">i", data, p)[0]; comp = data[p + 4]
            raw = data[p + 5:p + 4 + ln]
            raw = zlib.decompress(raw) if comp == 2 else raw
            root = NBT(raw).root()
            if root.get("Status", "").endswith("full"):
                arr = np.zeros((384, 16, 16), np.uint16)
                for sec in root.get("sections", []):
                    sy = sec["Y"]
                    if not -4 <= sy < 20: continue
                    bs = sec.get("block_states")
                    if not bs: continue
                    pal = [gid(state_str(e)) for e in bs["palette"]]
                    y0 = (sy * 16) - MINY
                    if len(pal) == 1 or "data" not in bs:
                        arr[y0:y0 + 16] = pal[0]; continue
                    bits = max(4, (len(pal) - 1).bit_length())
                    per = 64 // bits
                    longs = bs["data"].astype(np.uint64)
                    idx = np.arange(4096)
                    li = idx // per; sh = ((idx % per) * bits).astype(np.uint64)
                    vals = (longs[li] >> sh) & np.uint64((1 << bits) - 1)
                    arr[y0:y0 + 16] = np.array(pal, np.uint16)[vals.astype(np.int64)].reshape(16, 16, 16)
    _chunks[k] = arr
    return arr


def block(x, y, z):
    c = chunk(x >> 4, z >> 4)
    if c is None: return None
    return NAMES[c[y - MINY, z & 15, x & 15]]


def column(x, z):
    c = chunk(x >> 4, z >> 4)
    if c is None: return None
    return c[:, z & 15, x & 15]


def box(x1, y1, z1, x2, y2, z2):
    """dict-free numpy box [y, z, x] of global ids (0 where chunk missing)."""
    out = np.zeros((y2 - y1 + 1, z2 - z1 + 1, x2 - x1 + 1), np.uint16)
    for cx in range(x1 >> 4, (x2 >> 4) + 1):
        for cz in range(z1 >> 4, (z2 >> 4) + 1):
            c = chunk(cx, cz)
            if c is None: continue
            ax1, ax2 = max(x1, cx * 16), min(x2, cx * 16 + 15)
            az1, az2 = max(z1, cz * 16), min(z2, cz * 16 + 15)
            out[:, az1 - z1:az2 - z1 + 1, ax1 - x1:ax2 - x1 + 1] = c[y1 - MINY:y2 - MINY + 1, az1 & 15:(az2 & 15) + 1, ax1 & 15:(ax2 & 15) + 1]
    return out


def name(i):
    return NAMES[i]


def base(i):
    return NAMES[i].split("[")[0]
