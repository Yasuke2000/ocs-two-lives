"""Shared helpers for the terrain tools (tools/terrain/, world/build/TERRAIN_STUDY.md section 9): region file reading,
block classes, the design rasters, and the live-server file access. numpy + stdlib; the NBT reader is
tools/lerfing/nbt.py. Read-only: nothing here writes to a world.

Coordinates: x east, z south, y up. A region file r.<rx>.<rz>.mca covers x 512*rx .. 512*rx+511 (same for z).
Arrays per region are indexed [z, x] (local 0..511), stacks [z, x, d] with d = 0 at the ground block going down.
"""
import gzip
import importlib.util
import os
import re
import struct
import subprocess
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "pack" / "config" / "ttl" / "world"
X0, Z0, PX = -7680, -6144, 4                     # design raster origin and pixel size (index.json "box")
YMIN, YMAX = -64, 320
NY = YMAX - YMIN

_spec = importlib.util.spec_from_file_location("ttl_lerfing_nbt", ROOT / "tools" / "lerfing" / "nbt.py")
nbt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nbt)

# ---------------------------------------------------------------- block classes
AIR, FLUID, PLANT, GROUND = 0, 1, 2, 3
_VEG = re.compile(r"(_leaves|_log|_wood|_stem|vine|fern|sapling|mushroom|bamboo|sugar_cane|cactus|kelp|seagrass|lily_pad|"
                  r"moss_carpet|dead_bush|bush|azalea|dripleaf|roots|tulip|poppy|dandelion|orchid|allium|bluet|daisy|"
                  r"cornflower|lily|peony|rose|lilac|sunflower|petals|berr|cocoa|melon|pumpkin|torchflower|pitcher|hyphae|"
                  r"fungus|sprouts|wheat|carrots|potatoes|beetroots|flower|blossom|spore|glow_lichen|sea_pickle|coral|"
                  r"bee_nest|cobweb|leaf_litter|short_grass|tall_grass|^grass$|firefly_bush|cactus_flower)")
# blocks that do not generate as natural terrain here: a chunk with one of these outside a receipt box is a build
# (a player's, or a generated structure: villages, ruins, mod structures)
BUILT = re.compile(r"(planks|_slab|_stairs|_fence|_door|trapdoor|glass|bricks|_wool|carpet|concrete|torch|lantern|"
                   r"_bed$|chest|barrel|crafting_table|furnace|smoker|anvil|bookshelf|ladder|_sign|banner|iron_bars|"
                   r"^chain$|scaffolding|rail|lever|_button|pressure_plate|cauldron|composter|lectern|loom|"
                   r"grindstone|stonecutter|bell$|campfire|flower_pot|polished_|smooth_|chiseled_|cut_|quartz_block|"
                   r"quartz_pillar|hay_block|farmland|beacon|_bricks|tile|wall_|stripped_)")
# mod blocks that generate as natural ground or plants (Create's stones and ores, Occultism's ores, Tensura's plants):
# no block entity, so terrain jobs may move, cut and restore them like vanilla stone
NATURAL_MOD = re.compile(r"(ore$|limestone|crimsite|ochrum|veridium|asurine|scoria|scorchia|grass|flower|bush|moss)")
SOIL = {"grass_block", "dirt", "coarse_dirt", "podzol", "rooted_dirt", "mycelium", "moss_block"}
ROCK = {"stone", "andesite", "diorite", "granite", "tuff", "deepslate", "calcite", "gravel"}
DOUBLE_PLANTS = {"tall_grass", "large_fern", "sunflower", "lilac", "rose_bush", "peony", "pitcher_plant", "tall_seagrass"}


def short(name):
    return name.split("[", 1)[0].split(":", 1)[-1]


def classify(name):
    s = short(name)
    if s in ("air", "cave_air", "void_air", "light", "barrier", "structure_void", "snow"):
        return AIR if s != "snow" else PLANT
    if s in ("water", "lava", "bubble_column", "ice", "frosted_ice", "packed_ice", "blue_ice"):
        return FLUID
    if s != "grass_block" and _VEG.search(s):
        return PLANT
    return GROUND


def is_built(name):
    s = short(name)
    if not name.startswith("minecraft:"):
        return False      # mod blocks: unknown; mod structures are caught by their vanilla parts
    return bool(BUILT.search(s)) and s not in ("smooth_basalt", "polished_granite_never")


def foreign(name):
    """a mod block that may be part of a build or a machine: a column holding one is left alone"""
    return not name.startswith("minecraft:") and not NATURAL_MOD.search(short(name))


# ---------------------------------------------------------------- region files
def region_xz(path):
    m = re.search(r"r\.(-?\d+)\.(-?\d+)\.mca$", str(path))
    return int(m.group(1)), int(m.group(2))


def iter_chunks(path):
    """yield chunk dicts of a region file (truncated or broken chunks are skipped)"""
    blob = Path(path).read_bytes()
    for i in range(1024):
        off = int.from_bytes(blob[i * 4:i * 4 + 3], "big")
        if not off:
            continue
        o = off * 4096
        if o + 5 > len(blob):
            continue
        ln = struct.unpack(">i", blob[o:o + 4])[0]
        comp = blob[o + 4]
        raw = blob[o + 5:o + 4 + ln]
        if len(raw) < ln - 1:
            continue
        try:
            data = zlib.decompress(raw) if comp == 2 else gzip.decompress(raw) if comp == 1 else None
            if data is None:
                continue
            c = nbt.parse(data)
        except Exception:
            continue
        if isinstance(c, tuple):
            c = c[-1] if isinstance(c[-1], dict) else c[0]
        if c.get("xPos") is None:
            continue
        yield c


def _unpack(raw, bits, n):
    longs = np.frombuffer(raw, dtype=">u8").astype(np.uint64)
    per = 64 // bits
    shifts = np.arange(per, dtype=np.uint64) * np.uint64(bits)
    vals = (longs[:, None] >> shifts[None, :]) & np.uint64((1 << bits) - 1)
    return vals.reshape(-1)[:n].astype(np.int32)


class Names:
    """global block / biome name table shared by every chunk read in one run"""

    def __init__(self):
        self.ids, self.names = {}, []

    def id(self, name):
        i = self.ids.get(name)
        if i is None:
            i = self.ids[name] = len(self.names)
            self.names.append(name)
        return i

    def lut(self, fn, dtype=np.int16):
        return np.array([fn(n) for n in self.names] + [0], dtype=dtype)


def chunk_volume(c, names, with_props=False):
    """-> vol uint16 [NY, 16, 16] (y from YMIN, z, x) of global name ids (0 = air when absent), or None.
    with_props: names keep their block state properties (for writing back); otherwise the bare id."""
    vol = np.zeros((NY, 16, 16), np.uint16)
    air = names.id("minecraft:air")
    vol[:] = air
    any_ = False
    for s in c.get("sections", []):
        bs = s.get("block_states")
        if not bs:
            continue
        sy = s.get("Y", 0) * 16 - YMIN
        if not (0 <= sy < NY):
            continue
        pal = bs.get("palette", [])
        if not pal:
            continue
        gid = []
        for p in pal:
            n = p["Name"]
            if with_props and p.get("Properties"):
                n += "[" + ",".join(f"{k}={v}" for k, v in sorted(p["Properties"].items())) + "]"
            gid.append(names.id(n))
        gid = np.array(gid, np.uint16)
        d = bs.get("data")
        if d is None or len(pal) == 1:
            vol[sy:sy + 16] = gid[0]
        else:
            bits = max(4, (len(pal) - 1).bit_length())
            idx = _unpack(d, bits, 4096)
            if idx.size < 4096:
                continue
            vol[sy:sy + 16] = gid[idx].reshape(16, 16, 16)
        any_ = True
    return vol if any_ else None


def chunk_biomes(c, names):
    """-> uint16 [NY // 4, 4, 4] biome ids per 4 x 4 x 4 cell (y, z, x), or None"""
    out = None
    for s in c.get("sections", []):
        b = s.get("biomes")
        if not b:
            continue
        sy = (s.get("Y", 0) * 16 - YMIN) // 4
        if not (0 <= sy < NY // 4):
            continue
        pal = [names.id(p) for p in b.get("palette", [])]
        if not pal:
            continue
        if out is None:
            out = np.zeros((NY // 4, 4, 4), np.uint16)
        d = b.get("data")
        if d is None or len(pal) == 1:
            out[sy:sy + 4] = pal[0]
        else:
            bits = (len(pal) - 1).bit_length()
            idx = _unpack(d, bits, 64)
            out[sy:sy + 4] = np.array(pal, np.uint16)[idx].reshape(4, 4, 4)
    return out


def columns(vol, cls_lut):
    """ground height (absolute y, -999 = none), the class volume and the top ground index per column of one chunk"""
    k = cls_lut[vol]                                     # [NY, 16, 16]
    solid = k == GROUND
    anys = solid.any(axis=0)
    top = NY - 1 - np.argmax(solid[::-1], axis=0)
    h = np.where(anys, top + YMIN, -999)
    return h, k, top, anys


def read_region(path, names, depth=0, with_props=False, biomes=False):
    """Read one region file into per-column arrays.

    Returns dict: rx, rz, h [512,512] int16 ground y (-999 none), top [512,512] uint16 id of the ground block,
    above1/above2 ids of the blocks one and two above the ground, wet (fluid above the ground), canopy (plant cover
    above the ground: leaves, logs, plants), loaded [32,32] chunk present, built [32,32] columns with a BUILT block in their top 8 cells,
    inhabited [32,32] InhabitedTime, and with depth > 0 stack [512,512,depth] ids from the ground down."""
    rx, rz = region_xz(path)
    out = {"rx": rx, "rz": rz,
           "h": np.full((512, 512), -999, np.int16), "top": np.zeros((512, 512), np.uint16),
           "above1": np.zeros((512, 512), np.uint16), "above2": np.zeros((512, 512), np.uint16),
           "wet": np.zeros((512, 512), bool), "canopy": np.zeros((512, 512), bool),
           "loaded": np.zeros((32, 32), bool), "built": np.zeros((32, 32), np.int32),
           "inhabited": np.zeros((32, 32), np.int64)}
    if depth:
        out["stack"] = np.zeros((512, 512, depth), np.uint16)
    if biomes:
        out["biomes"] = {}
    cls_lut = names.lut(classify, np.int8)
    built_lut = names.lut(is_built, bool)
    for c in iter_chunks(path):
        cx, cz = c["xPos"] - rx * 32, c["zPos"] - rz * 32
        if not (0 <= cx < 32 and 0 <= cz < 32):
            continue
        vol = chunk_volume(c, names, with_props=with_props)
        if vol is None:
            continue
        if vol.max() >= len(cls_lut) - 1:
            cls_lut = names.lut(classify, np.int8)
            built_lut = names.lut(is_built, bool)
        h, k, top, anys = columns(vol, cls_lut)
        zs, xs = slice(cz * 16, cz * 16 + 16), slice(cx * 16, cx * 16 + 16)
        zz, xx = np.meshgrid(np.arange(16), np.arange(16), indexing="ij")
        t = np.clip(top, 0, NY - 1)
        out["h"][zs, xs] = h
        out["top"][zs, xs] = np.where(anys, vol[t, zz, xx], 0)
        out["above1"][zs, xs] = np.where(anys, vol[np.clip(t + 1, 0, NY - 1), zz, xx], 0)
        out["above2"][zs, xs] = np.where(anys, vol[np.clip(t + 2, 0, NY - 1), zz, xx], 0)
        above = np.arange(NY)[:, None, None] > top[None]
        out["wet"][zs, xs] = ((k == FLUID) & above).any(axis=0)
        out["canopy"][zs, xs] = ((k == PLANT) & above).any(axis=0)
        out["loaded"][cz, cx] = True
        # built blocks near the surface only (the top 8 cells of a column: roofs, walls, paths, fences), so that
        # mineshafts, strongholds and other buried structures do not count
        win = (np.arange(NY)[:, None, None] <= top[None]) & (np.arange(NY)[:, None, None] >= top[None] - 8)
        out["built"][cz, cx] = int(((built_lut[vol] & win).any(axis=0) & anys).sum())
        out["inhabited"][cz, cx] = int(c.get("InhabitedTime", 0) or 0)
        if depth:
            dd = np.arange(depth)[None, None, :]
            ys = np.clip(t[:, :, None] - dd, 0, NY - 1)
            st = vol[ys, zz[:, :, None], xx[:, :, None]]
            st[~anys] = 0
            out["stack"][zs, xs] = st
        if biomes:
            b = chunk_biomes(c, names)
            if b is not None:
                out["biomes"][(cx, cz)] = b
    return out


# ---------------------------------------------------------------- design rasters
def raster(name):
    """-> (array [rows, cols], palette or None) of a design raster in pack/config/ttl/world"""
    import sys
    sys.path.insert(0, str(ROOT / "tools" / "world"))
    import pngcodec
    w, h, d, pal = pngcodec.read_png(WORLD / name)
    return np.array(d).reshape(h, w), pal


def design_height():
    a, _ = raster("height.png")
    return a.astype(np.float64) / 16 - 64


def px_of(x, z):
    """design pixel (row, col) of a block column"""
    return (np.asarray(z) - Z0) // PX, (np.asarray(x) - X0) // PX


# ---------------------------------------------------------------- live server files (read-only)
NS = "ocs-two-lives"


def _kubectl():
    for c in ("kubectl", r"C:\Program Files\Docker\Docker\resources\bin\kubectl.exe"):
        try:
            subprocess.run([c, "version", "--client"], capture_output=True, check=True)
            return c
        except (OSError, subprocess.CalledProcessError):
            continue
    raise RuntimeError("kubectl not found")


def kube(args, **kw):
    kc = os.environ.get("TTL_KUBECONFIG", str(Path.home() / ".kube" / "ocs-two-lives.yaml"))
    return subprocess.run([_kubectl(), "--kubeconfig", kc, "-n", NS] + args, **kw)


def fetch_region(name, out_dir, world="/data/world-ttl"):
    """Copy region file <name> (e.g. 'r.0.-1') inside the pod first, then stream that copy (a file being written by the
    server can arrive truncated: TERRAIN_STUDY.md section 1). -> local path, or None when it does not exist."""
    out = Path(out_dir) / f"{name}.mca"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = (f"test -f {world}/region/{name}.mca || exit 3; mkdir -p /tmp/ttlterrain && "
           f"cp {world}/region/{name}.mca /tmp/ttlterrain/cur.mca && cat /tmp/ttlterrain/cur.mca")
    with open(out, "wb") as f:
        r = kube(["exec", "deploy/mc", "--", "sh", "-c", cmd], stdout=f, stderr=subprocess.PIPE)
    if r.returncode == 3:
        out.unlink()
        return None
    if r.returncode != 0:
        raise RuntimeError(f"fetch {name}: {r.stderr.decode(errors='replace')[:300]}")
    return out


def rcon(cmd):
    """one RCON command on the live server through tools/server.sh (never prints the password)"""
    env = {k: v for k, v in os.environ.items() if k != "MSYS2_ARG_CONV_EXCL"}
    r = subprocess.run(["bash", str(ROOT / "tools" / "server.sh"), "rcon", cmd], capture_output=True, text=True, env=env)
    return ((r.stdout or "") + (r.stderr or "")).replace("[0m", "")


def rcon_batch(cmds, pause=0.3):
    """several RCON commands in one kubectl exec (rcon-cli inside the pod, which reads its own password), PAUSE seconds
    apart -> list of answers. Commands must not contain a single quote."""
    if not cmds:
        return []
    for c in cmds:
        if "'" in c:
            raise ValueError(f"quote in command: {c}")
    script = "; ".join(f"rcon-cli '{c}'; echo '@@SEP@@'; sleep {pause}" for c in cmds)
    r = kube(["exec", "deploy/mc", "--", "sh", "-c", script], capture_output=True, text=True)
    outs = (r.stdout or "").replace("\x1b[0m", "").split("@@SEP@@")
    return [o.strip() for o in outs[:len(cmds)]]
