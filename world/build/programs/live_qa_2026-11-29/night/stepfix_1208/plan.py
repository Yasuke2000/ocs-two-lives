"""Plan: corridor cells near a step, fix every 4-neighbour pair with a walking-height difference > 1 by lowering a local
maximum or raising the lower cell, in half-block steps (bottom slab / full block)."""
import json, math, sys
from collections import Counter
from steps import STEPS, box, load
from view import top
from prof import ROADS, samples, walkh
TERRAIN = {"dirt_path", "gravel", "coarse_dirt", "cobblestone", "mossy_cobblestone", "andesite", "tuff", "stone_bricks",
           "polished_tuff", "packed_mud", "rooted_dirt", "cobbled_deepslate", "stone", "dirt", "podzol", "grass_block",
           "cobblestone_slab", "andesite_slab", "stone_brick_slab", "mossy_cobblestone_slab", "tuff_slab", "snow_block",
           "cobbled_deepslate_slab", "stone_slab", "iron_ore", "coal_ore"}
FULL_ROAD = {"dirt_path", "gravel", "coarse_dirt", "cobblestone", "mossy_cobblestone", "andesite", "tuff", "stone_bricks", "cobbled_deepslate", "packed_mud"}
SLAB_FULL = {"cobblestone_slab": "cobblestone", "andesite_slab": "andesite", "stone_brick_slab": "stone_bricks",
             "mossy_cobblestone_slab": "mossy_cobblestone", "tuff_slab": "tuff", "cobbled_deepslate_slab": "cobbled_deepslate",
             "stone_slab": "stone"}
SOFT_ABOVE = ("air", "short_grass", "tall_grass", "fern", "large_fern", "snow", "dandelion", "poppy", "dead_bush", "cave_air",
              "cornflower", "oxeye_daisy", "azure_bluet", "allium", "blue_orchid", "sweet_berry_bush", "pink_petals")
def base(b): return b.split("[")[0]
def corridor(i, near):
    rid, x, y, z = STEPS[i]
    road = ROADS[rid]; w = road.get("surface_half", road.get("half", 1))
    x0, y0, z0, x1, y1, z1 = box(i)
    cells = set()
    for arc, sx, sz, tx, tz in samples(road["points"]):
        if math.hypot(sx - x, sz - z) > near + 1: continue
        nx, nz = -tz, tx
        for o in range(-w, w + 1):
            X, Z = int(math.floor(sx + nx * o + 0.5)), int(math.floor(sz + nz * o + 0.5))
            if x0 + 1 <= X <= x1 - 1 and z0 + 1 <= Z <= z1 - 1 and math.hypot(X - x, Z - z) <= near: cells.add((X, Z))
    return cells
def heights(i, blocks, cells):
    _, x, y, z = STEPS[i]
    x0, y0, z0, x1, y1, z1 = box(i)
    H = {}
    for c in cells:
        ty, b = top(blocks, c[0], c[1], y0, y1)
        if ty is None: continue
        H[c] = (ty, b, int(round((ty + walkh(b)) * 2)))  # half-block units
    return H
def nbrs(c):
    return [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
THR = 2
def violations(T):
    out = []
    for c in T:
        for n in nbrs(c):
            if n in T and c < n and abs(T[c] - T[n]) > THR: out.append((c, n))
    return out
def plan(i, tag="before", near=5, cap=6):
    blocks = load(i, tag)
    cells = corridor(i, near)
    H = heights(i, blocks, cells)
    T = {c: h[2] for c, h in H.items() if base(h[1]) in TERRAIN}
    T0 = dict(T)
    v0 = violations(T)
    for _ in range(400):
        v = violations(T)
        if not v: break
        c, n = v[0]
        hi, lo = (c, n) if T[c] > T[n] else (n, c)
        others = [T[m] for m in nbrs(hi) if m in T and m != lo]
        if others and all(T[hi] > o for o in others) and T0[hi] - T[hi] < cap:
            T[hi] -= 1
        elif T[lo] - T0[lo] < cap:
            T[lo] += 1
        else:
            return None, H, T0, v0, "cap"
    if violations(T): return None, H, T0, v0, "unsolved"
    return T, H, T0, v0, ""
def slabkind(H):
    c = Counter(base(h[1]) for h in H.values() if base(h[1]).endswith("_slab"))
    return c.most_common(1)[0][0] if c else "cobblestone_slab"
def column(i, c, t, H, blocks, sk):
    """{y: block} for cell c with walking height t (half units); plus blockers."""
    ty, b, h0 = H[c]
    bb = base(b)
    full_mat = bb if bb in FULL_ROAD else SLAB_FULL.get(bb, "dirt_path")
    slab = t % 2 == 1
    top_y = t // 2 if slab else t // 2 - 1
    want, why = {}, []
    lo, hi = min(ty, top_y) - 1, max(ty, top_y) + 2
    for y in range(lo, hi + 1):
        cur = blocks.get((c[0], y, c[1]), "air")
        if y < top_y:
            if y > ty or (y == ty and (bb.endswith("_slab") or bb == "dirt_path")):
                want[y] = "dirt"           # filled (raised) or covered top
            elif y == top_y - 1 and slab and base(cur).startswith(SOFT_ABOVE):
                want[y] = "dirt"
        elif y == top_y:
            want[y] = f"{sk}[type=bottom]" if slab else full_mat
        else:
            if y <= ty:
                if base(cur) not in TERRAIN: why.append(f"{cur} at {c[0]} {y} {c[1]}")
                want[y] = "air"
            elif not base(cur).startswith(SOFT_ABOVE):
                why.append(f"above: {cur} at {c[0]} {y} {c[1]}")
            elif base(cur) != "air" and base(cur) != "cave_air":
                want[y] = "air"
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for y in range(lo, hi + 1):
                s = blocks.get((c[0] + dx, y, c[1] + dz), "air")
                if base(s) in ("water", "lava") or "waterlogged=true" in s: why.append(f"water near {c}")
    out = {y: v for y, v in want.items() if base(blocks.get((c[0], y, c[1]), "air")) != base(v) or v != blocks.get((c[0], y, c[1]), "air").split("[")[0] and "slab" in v and v != blocks.get((c[0], y, c[1]))}
    return out, why
def commands(i, T, H, blocks):
    OW = "execute in minecraft:overworld run "
    sk = slabkind(H)
    cmds, why, expect = [], [], {}
    for c, t in sorted(T.items()):
        if t == H[c][2]: continue
        col, w = column(i, c, t, H, blocks, sk)
        why += w
        for y, v in sorted(col.items()):
            cmds.append(f"{OW}setblock {c[0]} {y} {c[1]} minecraft:{v}")
            expect[(c[0], y, c[1])] = v
    return cmds, why, expect
if __name__ == "__main__":
    for a in sys.argv[1:]:
        i = int(a)
        T, H, T0, v0, err = plan(i)
        print(f"#{i} {STEPS[i]}: {len(v0)} violations before, {err or 'solved'}")
        if T:
            ch = {c: (T0[c] / 2, T[c] / 2) for c in T if T[c] != T0[c]}
            print("  changes:", " ".join(f"{c[0]},{c[1]}:{a:+.1f}->{b:+.1f}".replace("+", "") for c, (a, b) in sorted(ch.items())))
            cmds, why, _ = commands(i, T, H, load(i, "before"))
            print(f"  {len(cmds)} commands; blockers: {sorted(set(why))[:6]}")
