"""Western extras (status EXTRA): road inn, Western Church wayside chapel, falmuth_road watchtower, belt-road farm
hamlet, ruined wizard tower (Tensura mod structure, pasted unchanged). Usage: gen_extras.py <name>"""
import json, random, sys
sys.path.insert(0, r"C:\ttl\r2-src\world\build\programs\_tools")
from village import Village, COUNTRY
from kit2 import chapel, well, hall, watchtower, farm, stall

name = sys.argv[1]
out = rf"C:\ttl\r2-src\world\build\programs\extras\{name}.json"
info = {}
if name == "inn_lubelius_road":
    v = Village("extra_road_inn", -3420, -645, 22, seed=31)
    s, p, L = v.s, v.s.p, v.s.L
    x, z, w, d = -3430, -662, 17, 11
    assert v.free(x, z, x + w - 1, z + d - 1), "inn plot not free"
    g = hall(s, x, z, w, d, "south", wall="minecraft:white_terracotta", frame="minecraft:dark_oak_log", roof="minecraft:dark_oak_stairs", h=8)
    p.fill(L(x + 1, g + 5, z + 1), L(x + w - 2, g + 5, z + d - 2), "minecraft:spruce_planks")
    p.clear(L(x + 1, g + 5, z + 2), L(x + 1, g + 5, z + 2))
    for yy in range(g + 1, g + 6):
        p.set(L(x + 1, yy, z + 2), "minecraft:ladder[facing=east]")
    p.fill(L(x + 3, g + 1, z + 2), L(x + 9, g + 1, z + 2), "minecraft:spruce_slab[type=top]")   # bar counter
    for k in range(x + 4, x + w - 2, 4):
        p.set(L(k, g + 1, z + 6), "minecraft:spruce_fence"); p.set(L(k, g + 2, z + 6), "minecraft:spruce_pressure_plate")
        p.set(L(k - 1, g + 1, z + 6), "minecraft:spruce_stairs[facing=east]"); p.set(L(k + 1, g + 1, z + 6), "minecraft:spruce_stairs[facing=west]")
    for k in range(x + 3, x + w - 2, 4):
        p.set(L(k, g + 6, z + 3), "minecraft:white_bed[facing=north,part=head]"); p.set(L(k, g + 6, z + 4), "minecraft:white_bed[facing=north,part=foot]")
    p.set(L(x + w - 3, g + 1, z + 2), "minecraft:barrel[facing=up]"); p.set(L(x + w - 4, g + 1, z + 2), "minecraft:barrel[facing=up]")
    p.fill(L(x + w // 2, g + 1, z + d), L(x + w // 2, g + 3, z + d), "minecraft:air")
    p.fill(L(x - 2, g + 1, z + d + 1), L(x - 2, g + 3, z + d + 1), "minecraft:dark_oak_fence")
    p.set(L(x - 2, g + 4, z + d + 1), "minecraft:lantern")
    v.take(x - 3, z - 1, x + w, z + d + 2)
    # stable
    sx, sz = x + w + 3, z + 2
    if v.free(sx, sz, sx + 7, sz + 7):
        gg = s.ground(sx, sz, sx + 7, sz + 7)
        p.fill(L(sx, gg, sz), L(sx + 7, gg, sz + 7), "minecraft:coarse_dirt")
        for (a, b) in ((sx, sz), (sx + 7, sz), (sx, sz + 7), (sx + 7, sz + 7)):
            p.fill(L(a, gg + 1, b), L(a, gg + 3, b), "minecraft:spruce_log")
        p.roof(L(sx - 1, gg + 4, sz - 1), L(sx + 8, 0, sz + 8), "gable", "minecraft:spruce_stairs", axis="x", fill="minecraft:spruce_planks")
        p.walls(L(sx, gg + 1, sz), L(sx + 7, gg + 1, sz + 7), "minecraft:spruce_fence")
        p.clear(L(sx + 3, gg + 1, sz + 7), L(sx + 4, gg + 1, sz + 7))
        p.set(L(sx + 2, gg + 1, sz + 2), "minecraft:hay_block"); p.set(L(sx + 5, gg + 1, sz + 2), "minecraft:hay_block")
        v.take(sx, sz, sx + 7, sz + 7)
    info["door"] = [x + w // 2, z + d]
elif name == "chapel_englassia_road":
    v = Village("extra_wayside_chapel", -3100, -642, 20, seed=32)
    s = v.s
    X, Z = -3101, -647
    assert v.free(X, Z, X + 6, Z + 10), "chapel plot not free"
    dz = v.door_to(X, Z, X + 6, Z + 10)
    face = dz if dz in ("north", "south") else "south"
    chapel(s, X, Z, facing=face)
    v.take(X, Z, X + 6, Z + 10)
    info["door"] = [X + 3, Z + 10 if face == "south" else Z]
    info["facing"] = face
elif name == "watchtower_falmuth_road":
    v = Village("extra_falmuth_watchtower", -2060, -1150, 14, seed=33)
    assert v.free(-2063, -1153, -2057, -1147), "tower plot not free"
    watchtower(v.s, -2060, -1150, h=14)
    v.take(-2063, -1153, -2057, -1147)
    info["door"] = [-2060, -1153]
elif name == "hamlet_belt_road":
    v = Village("extra_belt_farm_hamlet", -3130, 150, 26, seed=34)
    s = v.s
    for (a, b, c, d) in ((-3146, 160, -3134, 170), (-3120, 160, -3108, 170)):
        if v.free(a, b, c, d, pad=1):
            farm(s, a, b, c, d); v.take(a, b, c, d)
    well(s, -3128, 146); v.take(-3130, 144, -3126, 148)
    v.houses(3, COUNTRY, rmin=6, spacing=11)
    info["door"] = [-3128, 146]
elif name == "ruin_wizard_tower":
    v = Village("extra_ruined_wizard_tower", -2587, -611, 14, seed=35, y_hi=140)
    s, p, L = v.s, v.s.p, v.s.L
    X, Z = -2592, -616
    assert v.free(X, Z, X + 10, Z + 10), "ruin plot not free"
    g = s.ground(X, Z, X + 10, Z + 10)
    lo = s.ground(X - 1, Z - 1, X + 11, Z + 11, "min")
    p.fill(L(X, lo - 2, Z), L(X + 10, g - 1, Z + 10), "minecraft:mossy_cobblestone")
    p.op(op="stamp", structure="C:/ttl/tensura-structures/data/tensura/structure/ruin/tower/ruined_wizard_tower.nbt", at=L(X, g, Z))
    v.take(X, Z, X + 10, Z + 10)
    info["door"] = [X + 5, Z + 11]
else:
    raise SystemExit("unknown")
v.s.dump(out)
print(json.dumps({"origin": v.s.origin, "busy": v.busy, **info}))
