import grade, tops, json
cols = {}
def Tc(z):
    return 141 if z <= -1326 else 140 if z <= -1318 else 139
for z in range(-1340, -1296):
    for x in range(776, 784):
        cols[(x, z)] = Tc(z)
TG = {759: 144, 760: 144, 761: 143, 762: 143, 763: 142, 764: 142, 765: 141, 766: 141, 767: 140, 768: 140}
for z in range(-1304, -1296):
    for x in range(759, 776):
        cols[(x, z)] = TG.get(x, 139)
cols[(775, -1305)] = 139
# skip columns already at/below target and not road (e.g. (783,-1340) at 141)
def along(x, z):
    if 776 <= x <= 783 and z <= -1305: return [(x, z - 1), (x, z + 1)]
    if 776 <= x <= 783: return [(x, z - 1), (x, z + 1), (x - 1, z)]
    return [(x - 1, z), (x + 1, z)]
def slab(x, z):
    return "minecraft:smooth_sandstone_slab[type=bottom]" if x >= 776 else "minecraft:andesite_slab[type=bottom]"
before = {p: tops.top(*p)[2:] for p in cols}
cmds, notes = grade.plan(cols, slab, along)
open('cmd_dwargon.txt', 'w').write("\n".join(cmds) + "\n")
json.dump({"targets": {f"{x},{z}": T for (x, z), T in cols.items()}, "before": {f"{x},{z}": [b[0], b[1]] for (x, z), b in before.items()}}, open('dwargon_before.json', 'w'))
print(len(cmds), "commands"); print("\n".join(notes[:80]))
