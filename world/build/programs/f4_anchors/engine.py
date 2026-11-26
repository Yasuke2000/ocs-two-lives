"""F4 site engine: read the site box once (before.pkl, the undo reference), collect edits on top of it, fell whole trees,
grade ground, preview through ttl-forge, post one bridge job (it snapshots for undo), then verify 1:1 + floating + walk.
"""
import sys, json, random
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/f4_anchors')
from f4 import *  # noqa
import numpy as np

AIRS = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')
PLANT_KEYS = ('short_grass', 'tall_grass', 'fern', 'flower', 'poppy', 'dandelion', 'bluet', 'orchid', 'allium', 'tulip',
              'daisy', 'cornflower', 'lily_of_the_valley', 'mushroom', 'bush', 'sapling', 'snow', 'vine', 'petals',
              'sweet_berry', 'rose', 'peony', 'lilac', 'sunflower', 'leaf_litter', 'firefly', 'glow_lichen', 'moss_carpet',
              'pointed_dripstone', 'cactus', 'sugar_cane', 'seagrass', 'kelp', 'lily_pad', 'carpet', 'button')
TREE_KEYS = ('_log', '_wood', 'mushroom_block', 'mushroom_stem', 'leaves', 'vine', 'bee_nest', 'cocoa')


def base(s):
    return s.split('[')[0].split('{')[0] if s else s


def is_air(s):
    return s is None or base(s) in AIRS


def is_plant(s):
    b = base(s) or ''
    return any(k in b for k in PLANT_KEYS) and not b.endswith('mushroom_block') and 'mushroom_stem' not in b


def is_tree(s):
    b = base(s) or ''
    return any(k in b for k in TREE_KEYS)


def is_ground(s):
    return not (is_air(s) or is_plant(s) or is_tree(s) or base(s) in ('minecraft:water', 'minecraft:lava'))


class Site:
    def __init__(self, name, x1, z1, x2, z2, y1, y2, seed=1):
        self.name, self.box = name, (x1, z1, x2, z2, y1, y2)
        self.x1, self.z1, self.y1 = x1, z1, y1
        f = HERE + f'before_{name}.pkl'
        try:
            self.A = pickle.load(open(f, 'rb'))
            assert self.A.shape == (y2 - y1 + 1, z2 - z1 + 1, x2 - x1 + 1)
        except (FileNotFoundError, AssertionError):
            self.A = read_full(x1, z1, x2, z2, y1, y2)
            pickle.dump(self.A, open(f, 'wb'))
        self.E = {}
        self.rng = random.Random(seed)
        self.notes = []

    # --- world access -------------------------------------------------------------------------------------------
    def inside(self, x, y, z):
        x1, z1, x2, z2, y1, y2 = self.box
        return x1 <= x <= x2 and z1 <= z <= z2 and y1 <= y <= y2

    def before(self, x, y, z):
        if not self.inside(x, y, z):
            return None
        return self.A[y - self.y1, z - self.z1, x - self.x1]

    def at(self, x, y, z):
        return self.E.get((x, y, z), self.before(x, y, z))

    def ground(self, x, z):
        """y of the top natural ground block (trees, plants, water excluded) in the before-state"""
        for y in range(self.box[5], self.box[4] - 1, -1):
            if is_ground(self.before(x, y, z)):
                return y
        return None

    def set(self, x, y, z, s):
        if not self.inside(x, y, z):
            raise ValueError(f'{self.name}: edit outside the box {(x, y, z)}')
        if self.before(x, y, z) == s:
            self.E.pop((x, y, z), None)
        else:
            self.E[(x, y, z)] = s

    def air(self, x, y, z):
        if not is_air(self.at(x, y, z)):
            self.set(x, y, z, 'minecraft:air')

    # --- helpers ------------------------------------------------------------------------------------------------
    def clear_above(self, x, z, y_from, h=6, keep_trees=False):
        """air from y_from up h cells (plants always, tree parts unless keep_trees)"""
        for y in range(y_from, min(y_from + h, self.box[5] + 1)):
            s = self.at(x, y, z)
            if is_air(s):
                continue
            if is_plant(s) or (is_tree(s) and not keep_trees) or not keep_trees:
                self.air(x, y, z)

    def column(self, x, z, top, block, fill='minecraft:dirt', clear_h=5):
        """make the column's surface `block` at y=top: fill up from ground with `fill`, or cut down; clear above"""
        g = self.ground(x, z)
        if g is None:
            raise ValueError((x, z))
        for y in range(g + 1, top):
            self.set(x, y, z, fill)
        for y in range(top + 1, g + 1):
            self.air(x, y, z)
        self.set(x, top, z, block)
        self.clear_above(x, z, top + 1, clear_h)

    def fell(self, cx, cz, r, ymin=None, why=''):
        """remove every tree / huge mushroom with a trunk or stem cell within r of (cx,cz): logs and stems flood-filled
        (26-connected over log/wood/stem/cap), then leaves left without a log within 5 (non-persistent only)"""
        x1, z1, x2, z2, y1, y2 = self.box
        ymin = ymin if ymin is not None else y1
        seeds = []
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                if (x - cx) ** 2 + (z - cz) ** 2 > r * r or not (x1 <= x <= x2 and z1 <= z <= z2):
                    continue
                for y in range(ymin, y2 + 1):
                    b = base(self.at(x, y, z)) or ''
                    if b.endswith('_log') or b.endswith('_wood') or 'mushroom_stem' in b or b.endswith('mushroom_block'):
                        seeds.append((x, y, z))
        wood = set()
        stack = list(seeds)
        while stack:
            p = stack.pop()
            if p in wood or not self.inside(*p):
                continue
            b = base(self.at(*p)) or ''
            if not (b.endswith('_log') or b.endswith('_wood') or 'mushroom_stem' in b or b.endswith('mushroom_block')):
                continue
            if 'stripped' in b:
                continue
            wood.add(p)
            x, y, z = p
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        if dx or dy or dz:
                            stack.append((x + dx, y + dy, z + dz))
        if len(wood) > 6000:
            raise RuntimeError(f'{self.name}: fell flood too large ({len(wood)}), check seeds')
        for p in wood:
            self.air(*p)
        # orphaned leaves: within 6 of a removed log and no remaining log within 5
        if wood:
            remaining = set()
            xs = [p[0] for p in wood]; zs = [p[2] for p in wood]; ys = [p[1] for p in wood]
            bx1, bx2, bz1, bz2 = min(xs) - 11, max(xs) + 11, min(zs) - 11, max(zs) + 11
            for x in range(max(x1, bx1), min(x2, bx2) + 1):
                for z in range(max(z1, bz1), min(z2, bz2) + 1):
                    for y in range(max(y1, min(ys) - 2), min(y2, max(ys) + 8) + 1):
                        b = base(self.at(x, y, z)) or ''
                        if b.endswith('_log') or b.endswith('_wood'):
                            remaining.add((x, y, z))
            rem = np.array(sorted(remaining)) if remaining else np.zeros((0, 3))
            wd = np.array(sorted(wood))
            for x in range(max(x1, bx1 + 5), min(x2, bx2 - 5) + 1):
                for z in range(max(z1, bz1 + 5), min(z2, bz2 - 5) + 1):
                    for y in range(max(y1, min(ys) - 1), min(y2, max(ys) + 7) + 1):
                        s = self.at(x, y, z) or ''
                        if 'leaves' not in s or 'persistent=true' in s:
                            continue
                        p = np.array((x, y, z))
                        if np.abs(wd - p).max(axis=1).min() > 6:
                            continue
                        if len(rem) and np.abs(rem - p).max(axis=1).min() <= 5:
                            continue
                        self.air(x, y, z)
                        # vines hanging from it
                        yy = y - 1
                        while self.inside(x, yy, z) and 'vine' in (self.at(x, yy, z) or ''):
                            self.air(x, yy, z); yy -= 1
        self.notes.append(f'felled {len(wood)} log/stem/cap cells near ({cx},{cz}) r{r} {why}'.strip())
        return len(wood)

    def clear_canopy(self, x, z, y_from, y_to):
        for y in range(y_from, y_to + 1):
            s = self.at(x, y, z) or ''
            if 'leaves' in s or 'vine' in s:
                self.air(x, y, z)

    # --- bridge -------------------------------------------------------------------------------------------------
    def program(self):
        """the edits as a ttl-forge program (set ops) + origin, for preview_build / export"""
        xs = [p[0] for p in self.E]; ys = [p[1] for p in self.E]; zs = [p[2] for p in self.E]
        o = (min(xs), min(ys), min(zs))
        size = [max(xs) - o[0] + 1, max(ys) - o[1] + 1, max(zs) - o[2] + 1]
        ops = [{'op': 'set', 'at': [x - o[0], y - o[1], z - o[2]], 'block': s} for (x, y, z), s in sorted(self.E.items())]
        return {'name': f'f4_{self.name}', 'size': size, 'palette': {}, 'clear': False, 'ops': ops}, list(o)

    def save(self):
        prog, o = self.program()
        json.dump({'origin': o, 'program': prog}, open(HERE + f'{self.name}_program.json', 'w'))
        pickle.dump({'edits': self.E, 'notes': self.notes, 'box': self.box}, open(HERE + f'{self.name}_plan.pkl', 'wb'))
        return prog, o


def walkable(get, x, y, z):
    """standing at floor y (block y solid, y+1 and y+2 passable)"""
    def passable(s):
        b = base(s) or ''
        return is_air(s) or is_plant(s) or 'sign' in b or 'carpet' in b or 'rail' in b or b.endswith('_button')
    fl = get(x, y, z)
    return fl is not None and not passable(fl) and base(fl) != 'minecraft:water' and passable(get(x, y + 1, z)) and passable(get(x, y + 2, z))


def floating(get, cells, box):
    """edited solid cells not connected (26) to the box floor through solid cells (air/plants/water = gaps)"""
    x1, z1, x2, z2, y1, y2 = box
    def solid(s):
        b = base(s) or ''
        if 'lantern' in b or b.endswith(':chain') or 'carpet' in b:
            return True
        return not (is_air(s) or b in ('minecraft:water', 'minecraft:lava') or is_plant(s))
    targets = {p for p, s in cells.items() if solid(s)}
    seen = set()
    from collections import deque
    q = deque()
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if solid(get(x, y1, z)):
                q.append((x, y1, z)); seen.add((x, y1, z))
    while q:
        x, y, z = q.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    p = (x + dx, y + dy, z + dz)
                    if p in seen or not (x1 <= p[0] <= x2 and z1 <= p[2] <= z2 and y1 <= p[1] <= y2):
                        continue
                    if solid(get(*p)):
                        seen.add(p); q.append(p)
    return sorted(targets - seen)
