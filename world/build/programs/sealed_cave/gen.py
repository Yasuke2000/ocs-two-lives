"""Sealed cave (Veldora's cave, vacant after ep. 2): handover carve + crystal light, magic ore, hipokute, pond, mouth."""
import json, pickle, random
cells, H, BL = pickle.load(open("fit_data.pkl", "rb"))
D = "C:/ttl/r2-handover/05-canonlocaties/Dwargon-en-Sealed-Cave/"
ORIGIN = [-162, 69, -486]
rng = random.Random(7)
ops = [{"op": "stamp", "structure": D + "cave-recreated-0.nbt", "at": [0, 0, 0]},
       {"op": "stamp", "structure": D + "cave-recreated-1.nbt", "at": [0, 0, 30]},
       {"op": "stamp", "structure": D + "cave-recreated-2.nbt", "at": [0, 0, 60]},
       # mouth: open the last lip of hillside so the tunnel walks straight out (floor 73, ground 72 beyond)
       {"op": "clear", "from": [42, 5, 88], "to": [46, 8, 89]},
       {"op": "fill", "from": [42, 4, 88], "to": [46, 4, 88], "block": "minecraft:mossy_cobblestone"}]
air = {k for k, s in cells.items() if "air" in s}
solid = {k: s for k, s in cells.items() if "air" not in s}
def is_air(p): return p in air
sets = {}
for (x, y, z) in air:
    below, above = (x, y - 1, z), (x, y + 1, z)
    # floor details
    if below in solid and not is_air(below):
        fb = solid[below]
        r = rng.random()
        big = z < 36   # Veldora's great chamber (north)
        if "moss_block" in fb and r < 0.55:
            sets[(x, y, z)] = f"tensura:hipokute_grass[age={rng.choice([2, 3, 3])}]"
        elif r < (0.05 if big else 0.025):
            q = rng.choice(["low", "low", "medium"] + (["high"] if big else []))
            sets[(x, y, z)] = f"tensura:{q}_quality_magic_crystal_block[facing=up]"
        elif r < 0.07:
            sets[(x, y, z)] = "minecraft:amethyst_cluster[facing=up]"
    # ceiling glow (natural rock above, cover >= 7 from the fit)
    if above not in air and above not in solid and rng.random() < 0.10:
        sets[(x, y, z)] = "minecraft:glow_lichen[up=true]"
    if above not in air and above not in solid and rng.random() < 0.02:
        sets[(x, y, z)] = "minecraft:pointed_dripstone[vertical_direction=down,thickness=tip]"
# walls: magic ore and crystal growths on cells of the shell that touch air sideways
for (x, y, z), s in solid.items():
    side = [(x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)]
    if any(p in air for p in side) and (x, y + 1, z) not in air:
        r = rng.random()
        if r < 0.07:
            sets[(x, y, z)] = "tensura:magic_ore"
        elif r < 0.10:
            sets[(x, y, z)] = "minecraft:calcite"
        else:
            continue
        for p, f in zip(side, ["east", "west", "south", "north"]):
            if p in air and p not in sets and rng.random() < 0.35:
                sets[p] = f"tensura:low_quality_magic_crystal_block[facing={f}]"
# pond in the first chamber: a disc where every cell and ring sits on floor level 4 (air from y=5)
cols = {}
for (x, y, z) in air:
    cols.setdefault((x, z), []).append(y)
# sunken pool one block below the walking floor inside the basin (floor solid at y=4 all around)
P = set()
for (cx, cz) in sorted(cols, key=lambda c: (abs(c[0] - 43), abs(c[1] - 62))):
    disc = [(cx + dx, cz + dz) for dx in range(-2, 3) for dz in range(-2, 3) if dx * dx + dz * dz <= 5]
    ring = [(cx + dx, cz + dz) for dx in range(-3, 4) for dz in range(-3, 4) if dx * dx + dz * dz <= 10]
    if all(c in cols and min(cols[c]) == 5 for c in disc) and all((c[0], 4, c[1]) in solid or c in disc for c in ring):
        P = set(disc); break
pond = sorted(P)
for (x, z) in P:
    sets.pop((x, 5, z), None)
    sets[(x, 4, z)] = "minecraft:water"
    sets[(x, 3, z)] = "minecraft:clay" if rng.random() < 0.5 else "minecraft:gravel"
for (x, y, z), s in sorted(sets.items()):
    ops.append({"op": "set", "at": [x, y, z], "block": s})
prog = {"name": "sealed_cave", "size": [88, 50, 90], "ops": ops}
json.dump(prog, open("sealed_cave.json", "w"), separators=(",", ":"))
print(len(sets), "details; pond", len(pond), "origin", ORIGIN)
