"""laura_v2 generator part 2 (run through gen.py): houses along the streets, farm belt, lantern posts, terrain solve,
tree felling, write plan.pkl."""
import math, random
import numpy as np
from lv import *  # noqa
from engine import *  # noqa


ZONES = [(1236, 1146, 1332, 1236), (1228, 1196, 1336, 1292), (1330, 1226, 1404, 1300), (1348, 1166, 1408, 1236)]


def bres(a, b):
    """4-connected staircase line from a to b (walkable, no diagonal gaps)"""
    x, z = a
    out = [(x, z)]
    while (x, z) != tuple(b):
        dx, dz = b[0] - x, b[1] - z
        if abs(dx) >= abs(dz) and dx:
            x += 1 if dx > 0 else -1
        else:
            z += 1 if dz > 0 else -1
        out.append((x, z))
    return out


def scatter(g, queue, zones, max_path=28):
    S, rect, VEC, DIRS = g['S'], g['rect'], g['VEC'], g['DIRS']
    oriented, front_door, place_template, footprint_ok = g['oriented'], g['front_door'], g['place_template'], g['footprint_ok']
    PATHC, SOLID, STREETS, mcells = g['PATHC'], g['SOLID'], g['STREETS'], g['mcells']
    paving = g['paving']
    block = SOLID.copy()

    def street_index():
        idx = dict(mcells)
        for st in STREETS.values():
            if st.get('_cells'):
                idx.update(st['_cells'])
        idx.update(PATHC)
        return idx

    placed = 0
    left = []
    order = sorted(queue, key=lambda n: -g['TP'][n]['size'][0] * g['TP'][n]['size'][2])
    for name in order:
        idx = street_index()
        keys = np.array(list(idx.keys()))
        best = None
        for (zx1, zz1, zx2, zz2) in zones:
            for cz in range(zz1, zz2 + 1, 3):
                for cx in range(zx1, zx2 + 1, 3):
                    d2 = (keys[:, 0] - cx) ** 2 + (keys[:, 1] - cz) ** 2
                    k = int(d2.argmin())
                    if d2[k] > (max_path + 8) ** 2:
                        continue
                    sx, sz = int(keys[k][0]), int(keys[k][1])
                    vx, vz = sx - cx, sz - cz
                    want = max(DIRS, key=lambda d: VEC[d][0] * vx + VEC[d][1] * vz)
                    t = oriented(name, want)
                    w, h, l = t['size']
                    x1, z1 = cx - w // 2, cz - l // 2
                    x2, z2 = x1 + w - 1, z1 + l - 1
                    if not footprint_ok(x1, z1, x2, z2, 2):
                        continue
                    sub = S.G[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1]
                    rng_ = int(sub.max() - sub.min())
                    if rng_ > (9 if max_path <= 28 else 12):
                        continue
                    dd = front_door(t)
                    fx, fz = VEC[want]
                    door = (x1 + dd[0], z1 + dd[2])
                    start = (door[0] + fx, door[1] + fz)
                    # nearest street cell to the door, path straight then diagonal (Bresenham)
                    d2b = (keys[:, 0] - start[0]) ** 2 + (keys[:, 1] - start[1]) ** 2
                    kk = int(d2b.argmin())
                    tgt = (int(keys[kk][0]), int(keys[kk][1]))
                    path = bres(start, tgt)[:-1] if start != tgt else []
                    if len(path) > max_path:
                        continue
                    if any(block[c[1] - S.z0, c[0] - S.x0] or S.WS[c[1] - S.z0, c[0] - S.x0] > -999 for c in path):
                        continue
                    if any(x1 - 1 <= c[0] <= x2 + 1 and z1 - 1 <= c[1] <= z2 + 1 for c in path[1:]):
                        continue
                    sy = idx[tgt]
                    pad_y = int(round(np.median(sub)))
                    # the door must be reachable: at most 1 block up/down per path cell
                    if abs(pad_y - sy) > len(path) + 1:
                        pad_y = sy + (len(path) + 1) * (1 if pad_y > sy else -1)
                    if abs(np.median(sub) - pad_y) > 4:
                        continue
                    score = rng_ + 0.25 * len(path) + abs(np.median(sub) - pad_y)
                    if best is None or score < best[0]:
                        best = (score, x1, z1, want, pad_y, path, tgt, sy)
        if best is None:
            left.append(name)
            continue
        _, x1, z1, want, pad_y, path, tgt, sy = best
        t, door = place_template(name, x1, z1, want, pad_y, label=f'town:{name}')
        w, h, l = t['size']
        block[z1 - S.z0 - 1:z1 - S.z0 + l + 1, x1 - S.x0 - 1:x1 - S.x0 + w + 1] = True
        n = len(path)
        PY = np.full((S.NZ, S.NX), -999)
        for i, (px, pz) in enumerate(path):
            yy = int(round(pad_y + (sy - pad_y) * (i + 1) / (n + 1)))
            PY[pz - S.z0, px - S.x0] = yy
            S.surface[(px, pz)] = paving(px, yy, pz)
            for k2 in range(1, 4):
                S.edits.setdefault((px, yy + k2, pz), 'minecraft:air')
            S.reserved[pz - S.z0, px - S.x0] = True
            PATHC[(px, pz)] = yy
        if n:
            S.add_pad(PY, 0, slope=1.0, R=3, kind='door path')
        placed += 1
    g['_left'] = left
    return placed


def run(g):
    S, STREETS, TP = g['S'], g['STREETS'], g['TP']
    houses_along, mcells, mline, mh = g['houses_along'], g['mcells'], g['mline'], g['mh']
    footprint_ok, rect, PLACED = g['footprint_ok'], g['rect'], g['PLACED']
    HOUSES, PLAZA, PLAZA_Y, PAL_BOX = g['HOUSES'], g['PLAZA'], g['PLAZA_Y'], g['PAL_BOX']

    def run_street(name, side, queue, **kw):
        st = STREETS[name]
        cells = st.get('_cells') or mcells
        line = st.get('_line') or mline
        h = st.get('_h') if st.get('_h') is not None else mh
        return houses_along(name, cells, line, h, side, queue, **kw)

    q_ib, q_med, q_kit = HOUSES['iberian'], HOUSES['med'], HOUSES['kit']
    counts = {}
    mixed_main = []
    for k in range(40):
        if k % 2 == 0 and q_ib:
            mixed_main.append(q_ib.pop(0))
        elif q_med:
            mixed_main.append(q_med.pop(0))
    left = mixed_main[0::2]; right = mixed_main[1::2]
    counts['main_left'] = run_street('main_street', 1, left, setback=2, step_gap=3)
    counts['main_right'] = run_street('main_street', -1, right, setback=2, step_gap=3)
    rest = left + right
    q_med[:0] = [n for n in rest if 'med' in n]
    q_ib[:0] = [n for n in rest if n.startswith('iberian')]
    counts['south_lane_r'] = run_street('south_lane', -1, q_ib, setback=1)
    for nm, sd in (('south_lane', -1), ('west_street', 1), ('west_street', -1), ('laura_gate_road', 1),
                   ('laura_gate_road', -1), ('east_street', 1), ('east_street', -1)):
        counts[f'{nm}{sd:+d}'] = run_street(nm, sd, q_med, setback=1) + (run_street(nm, sd, q_ib, setback=1) if q_ib else 0)
    # the rest: scattered on the town terraces, each facing and joined to its nearest street or lane (organic lanes)
    counts['scatter'] = scatter(g, q_ib + q_med, ZONES)
    q_ib[:] = [n for n in q_ib if n in g['_left']]; q_med[:] = [n for n in q_med if n in g['_left']]
    if q_ib or q_med:   # second pass, wider zones and longer lanes
        counts['scatter2'] = scatter(g, q_ib + q_med, ZONES + [(1226, 1140, 1345, 1300), (1340, 1170, 1410, 1300)], max_path=40)
        q_ib[:] = [n for n in q_ib if n in g['_left']]; q_med[:] = [n for n in q_med if n in g['_left']]
    counts['farm_ib_l'] = run_street('farm_lane', 1, q_ib, setback=1, step_gap=3, max_dh=5)
    counts['farm_ib_r'] = run_street('farm_lane', -1, q_ib, setback=1, step_gap=3, max_dh=5)
    counts['farm_l'] = run_street('farm_lane', 1, q_kit, setback=1, step_gap=4, max_dh=4)
    counts['farm_r'] = run_street('farm_lane', -1, q_kit, setback=1, step_gap=4, max_dh=4)
    S.notes.append(f'houses per street {counts}; not placed {q_ib + q_med + q_kit}')

    # farm belt: Tensura dwarf-village plots + farm hut along the farm lane, 3 fenced orchards
    fields = ['dwarf_field_wheat_1', 'dwarf_field_carrot_1', 'dwarf_field_potato_1', 'dwarf_field_beetroot_1',
              'dwarf_field_wheat_2', 'dwarf_field_carrot_2', 'dwarf_field_potato_2', 'dwarf_field_beetroot_2',
              'dwarf_village_farm_hut']
    nf = run_street('farm_lane', 1, fields, setback=1, step_gap=2, max_dh=3)
    nf += run_street('farm_lane', -1, fields, setback=1, step_gap=2, max_dh=3)
    if fields:
        nf += scatter(g, fields, [(1196, 1288, 1336, 1450)], max_path=30)
        fields[:] = list(g['_left'])
    S.notes.append(f'farm plots placed {nf}, left {fields}')

    ORCH = []

    def orchard(cx, cz, half=9):
        x1, z1, x2, z2 = cx - half, cz - half, cx + half, cz + half
        if not footprint_ok(x1, z1, x2, z2, 1):
            return False
        sub = S.G[z1 - S.z0:z2 - S.z0 + 1, x1 - S.x0:x2 - S.x0 + 1]
        gy = int(np.median(sub))
        if sub.max() - sub.min() > 6:
            return False
        S.add_pad(np.where(rect(x1, z1, x2, z2), gy, -999), 0, slope=1.0, R=6, kind='orchard')
        S.reserved |= rect(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
        lane_x = 1284
        gate_side = 'west' if cx > lane_x else 'east'
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for k in range(1, 8):
                    S.edits[(x, gy + k, z)] = 'minecraft:air'
                if x in (x1, x2) or z in (z1, z2):
                    gx = x1 if gate_side == 'west' else x2
                    if x == gx and z == cz:
                        S.edits[(x, gy + 1, z)] = f'minecraft:oak_fence_gate[facing={gate_side},open=false,in_wall=false,powered=false]'
                    else:
                        S.edits[(x, gy + 1, z)] = 'minecraft:oak_fence'
        r = random.Random(cx * 7919 + cz)
        for a in (-6, -2, 2, 6):
            for b in (-6, -2, 2, 6):
                tx, tz = cx + a, cz + b
                hgt = r.randint(4, 5)
                logs = {(tx, gy + 1 + k, tz) for k in range(hgt)}
                for c in logs:
                    S.edits[c] = 'minecraft:oak_log[axis=y]'
                for dy, rad in ((hgt - 1, 2), (hgt, 2), (hgt + 1, 1), (hgt + 2, 0)):
                    for u in range(-rad, rad + 1):
                        for v in range(-rad, rad + 1):
                            if rad == 2 and abs(u) == 2 and abs(v) == 2:
                                continue
                            if rad == 1 and abs(u) == 1 and abs(v) == 1 and r.random() < 0.5:
                                continue
                            c = (tx + u, gy + dy, tz + v)
                            if c in logs:
                                continue
                            S.edits[c] = ('minecraft:flowering_azalea_leaves[distance=1,persistent=true,waterlogged=false]'
                                          if r.random() < 0.35 else 'minecraft:oak_leaves[distance=1,persistent=true,waterlogged=false]')
        ORCH.append([x1, gy, z1, x2, z2])
        return True

    for (cx, cz) in [(1262, 1300), (1306, 1330), (1262, 1340), (1306, 1372), (1262, 1384), (1306, 1410), (1262, 1420),
                     (1240, 1300), (1240, 1350)]:
        if len(ORCH) < 3:
            orchard(cx, cz)
    S.notes.append(f'orchards {ORCH}')

    # lantern posts: andesite wall x2 with the lantern sitting on top (owner rule: posts or chains, never floating)
    LAMPS = []

    def lamp(x, z, y):
        S.edits[(x, y + 1, z)] = 'minecraft:andesite_wall'
        S.edits[(x, y + 2, z)] = 'minecraft:andesite_wall'
        S.edits[(x, y + 3, z)] = 'minecraft:lantern[hanging=false,waterlogged=false]'
        LAMPS.append([x, y + 1, z])

    for name in ('east_street', 'west_street', 'south_lane', 'laura_gate_road'):
        st = STREETS[name]
        line, h, cells = st['_line'], st['_h'], st['_cells']
        half = st['width'] / 2
        for i in range(4, len(line) - 2, 12):
            (ax, az) = line[max(i - 1, 0)]; (bx, bz) = line[min(i + 1, len(line) - 1)]
            tx, tz = bx - ax, bz - az; L_ = math.hypot(tx, tz) or 1
            for side in ((1, -1) if (i // 12) % 2 else (-1, 1)):
                nx, nz = -tz / L_ * side, tx / L_ * side
                x, z = int(round(line[i][0] + nx * (half + 1))), int(round(line[i][1] + nz * (half + 1)))
                a = S.ix(x, z)
                if (x, z) in cells or S.reserved[a] or S.WS[a] > -999:
                    continue
                lamp(x, z, int(h[i]))
                S.add_pad(np.where(rect(x, z, x, z), int(h[i]), -999), 0, slope=1.0, R=2, kind='lamp')
                S.reserved[a] = True
                break
    for (x, z) in [(PLAZA[0], PLAZA[1]), (PLAZA[2], PLAZA[1]), (PLAZA[0], PLAZA[3]), (PLAZA[2], PLAZA[3])]:
        lamp(x, z, PLAZA_Y)

    # terrain, trees, write
    S.solve_terrain()
    n_cut, n_fill = S.grade()
    dist = (S.T != S.G) | S.reserved
    dist = dist | np.roll(dist, 1, 0) | np.roll(dist, -1, 0) | np.roll(dist, 1, 1) | np.roll(dist, -1, 1)
    dist |= rect(PAL_BOX[0] - 2, PAL_BOX[1] - 2, PAL_BOX[2] + 2, PAL_BOX[3] + 2)
    nlog, nleaf = S.fell(dist)
    S.write_walls()
    S.write_surface()
    S.write_structs()
    # lanterns: street posts re-asserted; a template lantern that hangs straight under a block gets a chain when
    # there is head room (owner rule: hang from chains or sit on posts)
    nchain = 0
    for (x, y, z), s_ in list(S.edits.items()):
        if 'lantern' in s_ and 'hanging=true' in s_:
            below = [S.edits.get((x, y - k, z), S.orig(x, y - k, z)) for k in (1, 2, 3)]
            above = S.edits.get((x, y + 1, z), S.orig(x, y + 1, z))
            if all(b.endswith(':air') for b in below) and not above.endswith(':air') and 'chain' not in above:
                S.edits[(x, y, z)] = 'minecraft:chain[axis=y,waterlogged=false]'
                S.edits[(x, y - 1, z)] = s_
                nchain += 1
    for (x, y, z) in LAMPS:
        S.edits[(x, y, z)] = 'minecraft:andesite_wall'
        S.edits[(x, y + 1, z)] = 'minecraft:andesite_wall'
        S.edits[(x, y + 2, z)] = 'minecraft:lantern[hanging=false,waterlogged=false]'
    sp = S.support_pass()
    S.notes.append(f'lanterns given a chain {nchain}; support pass {sp}')
    S.notes.append(f'terrain: cut {n_cut}, fill {n_fill}, retaining-wall cells {S.n_retain}, conflicts {S.conflicts}; felled {nlog} log + {nleaf} leaf cells')
    return dict(lamps=LAMPS, orchards=ORCH, counts=counts)
