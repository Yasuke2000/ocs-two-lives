"""Per-column top blocks from the region reader: top_any (surface incl. trees/builds) and top_ground (natural ground)."""
import numpy as np, mca

AIRLIKE = ("air", "cave_air", "void_air", "short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy",
           "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip",
           "oxeye_daisy", "cornflower", "lily_of_the_valley", "sunflower", "lilac", "rose_bush", "peony", "snow",
           "vine", "sugar_cane", "dead_bush", "sweet_berry_bush", "leaf_litter", "pink_petals", "moss_carpet",
           "brown_mushroom", "red_mushroom", "torch", "wall_torch", "bush", "firefly_bush", "short_dry_grass",
           "tall_dry_grass", "wildflowers", "glow_lichen", "seagrass", "tall_seagrass", "kelp", "kelp_plant",
           "lily_pad", "cactus_flower", "pumpkin", "melon", "hanging_roots", "spore_blossom", "cobweb", "light")
TREE_HINT = ("leaves", "_log", "_wood", "mangrove_roots", "bamboo", "cactus", "mushroom_block", "mushroom_stem",
             "vines", "azalea", "lantern", "fence", "chain", "sign", "banner", "bee_nest", "cocoa")


def short(s):
    s = s.split("[")[0]
    return s.split(":", 1)[1] if ":" in s else s


def airlike(s):
    n = short(s)
    return n in AIRLIKE or n.startswith("tensura:") or (":" in s.split("[")[0] and not s.startswith("minecraft:") and
                                                        any(k in n for k in ("grass", "flower", "bush", "petal", "sprout")))


def treelike(s):
    n = short(s)
    return any(k in n for k in TREE_HINT)


_lut_air = np.zeros(0, bool)
_lut_tree = np.zeros(0, bool)


def luts():
    global _lut_air, _lut_tree
    n = len(mca.NAMES)
    if len(_lut_air) != n:
        _lut_air = np.array([airlike(s) for s in mca.NAMES], bool)
        _lut_tree = np.array([treelike(s) or airlike(s) for s in mca.NAMES], bool)
    return _lut_air, _lut_tree


_cache = {}


def chunk_tops(cx, cz):
    k = (cx, cz)
    if k in _cache: return _cache[k]
    c = mca.chunk(cx, cz)
    if c is None:
        _cache[k] = None; return None
    la, lt = luts()
    if c.max() >= len(la):
        la, lt = luts()
    solid_any = ~la[c]            # (384,16,16)
    solid_g = ~lt[c]
    def top(m):
        rev = m[::-1]
        has = rev.any(0)
        i = rev.argmax(0)
        y = np.where(has, 383 - i, -1)
        return y
    ya = top(solid_any); yg = top(solid_g)
    ba = np.take_along_axis(c, np.clip(ya, 0, 383)[None], 0)[0]
    bg = np.take_along_axis(c, np.clip(yg, 0, 383)[None], 0)[0]
    r = (ya + mca.MINY, ba, yg + mca.MINY, bg)
    _cache[k] = r
    return r


def top(x, z):
    """(y_any, name_any, y_ground, name_ground) of the topmost solid blocks, or None."""
    t = chunk_tops(x >> 4, z >> 4)
    if t is None: return None
    ya, ba, yg, bg = t
    i, j = z & 15, x & 15
    return int(ya[i, j]), mca.NAMES[ba[i, j]], int(yg[i, j]), mca.NAMES[bg[i, j]]
