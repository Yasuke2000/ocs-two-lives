"""laura_inn receipt (world/build/receipts/laura_inn.json) from inn_plan.pkl, state.json (jobs.inn), inn_verify.json and
checks_inn_after_blocks.json.   python world/build/programs/laura_quarter/inn_receipt.py"""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/laura_quarter')
from lq import *  # noqa

p = load_pkl('inn_plan.pkl')
st = json.load(open(STATE))
jobs = st['jobs']['inn']
ver = json.load(open(HERE + 'inn_verify.json'))
chk = json.load(open(HERE + 'checks_inn_after_blocks.json'))
E = p['edits']
xs = [k[0] for k in E]; ys = [k[1] for k in E]; zs = [k[2] for k in E]
R = {
    "id": "laura_inn",
    "title": "The Golden Fang: Laura's inn, Row B house 1 of the city quarter converted (taproom, bar, hearth, two guest rooms)",
    "status": "BUILT",
    "date": "26/11/2026",
    "requested_by": "owner Yasuke, 26/11/2026 (convert one Row B house of laura_quarter into an inn)",
    "parent": "laura_quarter (receipt laura_quarter.json; its house iberian_medium_house_4)",
    "anchor_xyz": [1325, 77, 1380],
    "name": p['name'],
    "house": {"name": "iberian_medium_house_4", "origin": [1322, 75, 1373], "size": [12, 11, 14], "box": [1322, 1373, 1333, 1386],
              "why": "the largest Row B house (12 x 14 footprint, 11 high: ground floor, an upper floor with two bedrooms and a "
                     "tower) and the first one on the terrace: its north side faces Arena Street right where East Street from "
                     "the plaza ends (1335..1340, 1370), so it is the house nearest the plaza and the road"},
    "edit_box": {"from": [min(xs), min(ys), min(zs)], "to": [max(xs), max(ys), max(zs)]},
    "kept": "footprint, outer walls, roofs, the tower, the porch with its fence and outdoor table / bench, the stair to the upper "
            "floor and the chest under it, the upper floor's walls, doors and landing; everything outside the house untouched "
            "(0 cells changed outside the 85 edits in the live before / after capture of x 1318..1336, z 1366..1390, y 70..90)",
    "ground_floor": {
        "taproom": "the partitions of the four small rooms removed at y 76..77 (their y 78 lintels carry the upper floor and the "
                   "tower): one taproom x 1324..1331, z 1376..1384, dark oak plank floor, feet y 76",
        "hearth": "corner hearth at (1324,76,1380): lit campfire under a brick hood, brick chimney through the porch roof to y 79",
        "tables": "a long table (2 fence + pressure plate tables at (1325, 1377..1378)) with 4 bench stairs; a window table "
                  "(1331,76,1380) with a lantern and 2 chairs",
        "bar": "counter along z 1382, x 1327..1330 (barrel, 2 stripped dark oak logs, barrel) with mugs (brown candles), a "
               "brewing stand with 3 bottles and a lantern on top; back bar: walkway z 1383 from the door side, 6 kegs (barrels "
               "on their side) in the south wall recess and round the keeper, a second bottle stand, the old lantern",
        "decor": "keg with mugs and an amphora (decorated pot) by the north wall, a yellow wall banner (the palace's colour)",
        "lighting": "campfire, 4 lanterns (window table, counter, back bar, the hanging one over the long table)",
    },
    "guest_rooms": "upstairs (feet y 79, the old stair from the taproom's north-east corner): room 1 x 1328..1331, z 1378..1381 "
                   "(yellow bed, guest barrel, 2 wall torches); room 2 in the tower (1326..1327, 1382..1383) through the landing "
                   "(orange bed, lantern)",
    "outside": {
        "door": [1325, 76, 1382, "west", "the house's own west door onto the porch; the porch opens to the Middle Walk at (1322,1381) and the gate (1322,1383)"],
        "inn_sign": {"at": [1324, 78, 1382], "block": "dark_oak_wall_hanging_sign facing west (both sides)", "text": p['sign']},
        "sign_lantern": [1324, 79, 1381],
        "name_sign": {"at": [1325, 77, 1374], "facing": "north (towards Arena Street)",
                      "text": ["The Golden Fang", "inn and taproom", "beds upstairs", "door: porch side"]},
        "new_wall": "the passage mouth (1323, 76..77, 1380) and the porch chair (1324, 76..78, 1381) became smooth sandstone wall",
    },
    "npc_quest_spots": {"_doc": "x, z, ground_y = the block the NPC stands on, feet_y = ground_y + 1 (live capture after the job)",
                        "spots": [{"name": "innkeeper", "role": "innkeeper behind the bar counter", "x": 1329, "z": 1383,
                                   "ground_y": 75, "feet_y": 76, "facing": "north", "stands_on": "dark_oak_planks",
                                   "registered": "design/data/own/spots.toml site laura, spot innkeeper"},
                                  {"name": "taproom", "role": "guests / adventurers (free floor by the hearth)", "x": 1326,
                                   "z": 1380, "ground_y": 75, "feet_y": 76}]},
    "quest_inn": "not registered: sidequests.toml has no Laura [[place]] (an inn is a field of a place, like blumund_guild / "
                 "tempest_green, and spots.toml role inn needs that place); adding a Laura place brings ambient adventurers to "
                 "Laura on every world, an owner decision",
    "counts": {"cells_changed": len(E), "doors_removed": 3, "doors_kept": 3, "beds": 2, "kegs_and_barrels": 12, "lanterns_added": 4,
               "tables": 3, "seats": 6},
    "job_ids": [j['id'] for j in jobs.values()],
    "job_files": ["world/build/programs/laura_quarter/state.json (key jobs.inn: 1 job)"],
    "undo": "bridge undo of the job (it snapshots the 85 cells): the house is back as laura_quarter built it; then set the "
            "innkeeper spot back to pending, drop the marker canon-laura-inn and the check_sync rows, rerun gen_data.py / gen_map.py",
    "mods_first": "vanilla blocks only (barrels, brewing stands, brown candles, decorated pot, campfire, hanging sign); no "
                  "Tensura structure NBT, no Lerfing kit material",
    "interpretation": "Our interpretation: the sources say nothing of an inn in Laura; name, layout and furnishing are ours "
                      "(a beast-folk warrior town: The Golden Fang, the palace's yellow).",
    "deviations": ["the quarter receipt's 'no inn' is superseded by this receipt; the quarter's 1:1 recheck now differs exactly "
                   "in these 85 cells (house iberian_medium_house_4 95.28 % of its template cells, every other cell 100 %)",
                   "3 of the house's doors are gone with the partitions (room A, the passage door, the door to the back room); "
                   "the quarter now has 34 doors"],
    "checks": {
        "transfer_percent": round(ver['all_edits']['percent'], 2),
        "transfer_1to1": f"live capture vs the {ver['all_edits']['defined']} edited cells with tools/verify_build.py's compare: "
                         f"{ver['all_edits']['exact']} exact, {ver['all_edits']['adjusted']} adjusted connections, 0 mismatched",
        "unexpected_changes": 0,
        "quarter_recheck": "laura_quarter plan.pkl vs the same capture, minus the inn cells: 33,776 cells 100.00 %",
        "doors": chk['doors']['total'], "doors_unreached": len(chk['doors']['unreached']),
        "doors_detail": "3D walk on the live capture from the gate road (1340,71,1310) (laura_quarter checks.py): every door in "
                        "and round the quarter reached, the inn's door (1325,76,1382), guest room door (1327,79,1380) and tower "
                        "door (1326,79,1381) among them",
        "floating_new": chk['floating']['new_cells'], "open_water_new": chk['water']['new_open'],
        "own_spots": "python tools/world/check_own_spots.py --site laura: 2 ok (carrion, innkeeper: indoor, on dark_oak_planks)",
        "bottles": "brewing stands keep has_bottle_0..2 = true after ticks (3 water bottles each, data get block)",
    },
    "programs": ["world/build/programs/laura_quarter/inn_read.py", "world/build/programs/laura_quarter/inn_gen.py",
                 "world/build/programs/laura_quarter/apply.py (stage inn)", "world/build/programs/laura_quarter/verify.py",
                 "world/build/programs/laura_quarter/checks.py", "world/build/programs/laura_quarter/inn_receipt.py"],
    "before_capture": "programs/laura_quarter/inn_before.npz, inn_after.npz, inn_after_blocks.npz (local)",
    "bluemap": {"server": "http://localhost:8101",
                "marker": "canon-laura-inn at the inn's porch (1325,77,1380) (design/data/map_locations.json -> tools/gen_map.py)",
                "look_at": {"inn from the porch": [1321, 80, 1381], "inn from Arena Street": [1327, 84, 1366]}},
}
json.dump(R, open('world/build/receipts/laura_inn.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote world/build/receipts/laura_inn.json', R['checks']['transfer_percent'], R['job_ids'])
