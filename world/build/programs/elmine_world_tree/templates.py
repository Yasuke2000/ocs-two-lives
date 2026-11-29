"""elmine_world_tree (copied from laura_v2/templates.py). Mods first: extract the reused structure files (Towns and Towers Iberian/Mediterranean, Tensura dwarf farms) into
templates/ (gitignored), replace jigsaw blocks by their final_state, drop structure_void and entities, and print a
material verdict per template (stone/terracotta share vs wood) so mostly-wood houses can be rejected."""
import sys, zipfile, io, gzip, json, os, re
from collections import Counter
sys.path.insert(0, 'C:/ttl/r2-src/tools')
import nbt

JAR = 'C:/ttl/own-world/server/mods/t_and_t-fabric-neoforge-1.13.11.jar'
TENS = 'C:/ttl/tensura-structures/data/tensura/structure/'
OUT = 'C:/ttl/r2-src/world/build/programs/elmine_world_tree/templates/'
PFX = 'data/kaisyn/structure/village/'
WOOD = ('_planks', '_log', '_wood', 'oak_', 'spruce_', 'birch_', 'jungle_', 'acacia_', 'dark_oak', 'mangrove', 'cherry', 'bamboo')
STONE = ('stone', 'brick', 'terracotta', 'andesite', 'diorite', 'granite', 'cobble', 'sandstone', 'calcite', 'tuff', 'deepslate', 'quartz', 'mud', 'concrete', 'clay')


def state_of(e):
    p = e.get('Properties') or {}
    return e['Name'] + ('[' + ','.join(f'{k}={v}' for k, v in sorted(p.items())) + ']' if p else '')


JIG = []


def clean(root):
    pal = [state_of(e) for e in (root.get('palette') or root['palettes'][0])]
    blocks, jig = [], 0
    newpal, idx = [], {}
    for b in root['blocks']:
        s = pal[b['state']]
        if s.startswith('minecraft:structure_void'):
            continue
        if s.startswith('minecraft:jigsaw'):
            jig += 1
            JIG.append([b['pos'], s, (b.get('nbt') or {}).get('pool', ''), (b.get('nbt') or {}).get('name', '')])
            s = (b.get('nbt') or {}).get('final_state', 'minecraft:air')
            if s.startswith('minecraft:structure_void'):
                continue
        name = s.split('[')[0]
        props = dict(p.split('=') for p in s[len(name) + 1:-1].split(',')) if '[' in s else {}
        key = s
        if key not in idx:
            idx[key] = len(newpal)
            newpal.append({'Name': name, 'Properties': props} if props else {'Name': name})
        blocks.append({'pos': b['pos'], 'state': idx[key]})
    return {'DataVersion': root.get('DataVersion', 3955), 'size': root['size'], 'palette': newpal, 'blocks': blocks, 'entities': []}, jig


def verdict(root):
    pal = [state_of(e) for e in root['palette']]
    c = Counter(pal[b['state']].split('[')[0] for b in root['blocks'])
    solid = {k: v for k, v in c.items() if not k.endswith(':air') and 'cave_air' not in k}
    n = sum(solid.values()) or 1
    wood = sum(v for k, v in solid.items() if any(w in k for w in WOOD))
    stone = sum(v for k, v in solid.items() if any(w in k.split(':')[1] for w in STONE) and not any(w in k for w in WOOD))
    return n, wood / n, stone / n, [k.split(':')[1] for k, _ in Counter(solid).most_common(5)]


META = {}


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    z = zipfile.ZipFile(JAR)
    for name in z.namelist():
        if not name.endswith('.nbt') or not name.startswith(PFX):
            continue
        rel = name[len(PFX):]
        if not re.match(r'(birch_forest_romanian/(houses|town_centers|birch_forest_decor)|flower_forest_japanese/(houses|town_centers|flower_forest_)|mushroom_fields_fantasy/houses)', rel):
            continue
        root = nbt._read(io.BytesIO(gzip.decompress(z.read(name)))) if hasattr(nbt, '_read') else None
        if root is None:
            tmp = OUT + '_tmp.nbt'; open(tmp, 'wb').write(z.read(name)); root = nbt.read_gzip(tmp); os.remove(tmp)
        out, jig = clean(root)
        key = 'tt_' + rel.replace('/', '_').replace('.nbt', '')
        nbt.write_gzip(OUT + key + '.nbt', out)
        META[key] = list(JIG); JIG.clear()
        rows.append((key, out['size'], jig) + verdict(out))
    for f in []:
        root = nbt.read_gzip(TENS + 'dwarf_village/farms/' + f)
        out, jig = clean(root)
        key = 'tensura_' + f.replace('.nbt', '')
        nbt.write_gzip(OUT + key + '.nbt', out)
        META[key] = list(JIG); JIG.clear()
        rows.append((key, out['size'], jig) + verdict(out))
    json.dump(META, open(OUT + 'meta.json', 'w'), indent=0)
    for r in rows:
        print(f'{r[0]:58s} {str(r[1]):14s} jig{r[2]:2d} n{r[3]:5d} wood{r[4]:.2f} stone{r[5]:.2f} {",".join(r[6])}')


if __name__ == '__main__':
    main()
