"""Write the receipts of the owner-decision work of 24/11/2026 (lake siss cleanup, trails, rimuru lamps)."""
import json
R = 'C:/ttl/r2-src/world/build/'

plan = json.load(open(R + 'programs/lake_siss_cleanup/plan.json'))
json.dump({
    "id": "lake_siss_cleanup",
    "title": "Removal of the Iron's Spellbooks stilt house in Lake Siss (owner decision 2, 24/11/2026)",
    "status": "DONE", "anchor": [1293, 65, 88],
    "found": {
        "structure_box": {"from": [1280, 60, 81], "to": [1306, 86, 96]},
        "blocks": "1,857 structure blocks (spruce planks/stairs/slabs, mud bricks, packed mud, oak-log stilts down to the lakebed at y60, "
                  "brown mushroom blocks, glass panes, chains, alchemist_cauldron, bell, 2 black beds, inscription tables, chests/barrels, "
                  "pots, candles, lanterns) plus 19 decor cells (hanging roots, cave vines, persistent acacia leaves)",
        "terrain": "a rectangular structure mound (beardifier) under the house: lakebed raised to y60 over x1277..1310 z76..100, "
                   "5-6 blocks above the natural bed (y54-56)",
        "entities": "1 irons_spellbooks:apothecarist (spawn_type STRUCTURE, no CustomName) and 23 dropped items in the house box; "
                    "1 tensura Lizardman at (1328,42,67) outside the house, left alone"},
    "removed": {
        "cells_changed": 6472 + 39, "lowered_columns": plan['lowered'],
        "bed": "bed lowered to an inverse-distance interpolation of the surrounding natural bed (y54-56); top block sand 53% / gravel 31% / "
               "clay 16% (the measured mix of the surrounding bed), dirt below; water sources up to the lake surface y65; ~12% seagrass",
        "entities_killed": {"irons_spellbooks:apothecarist": 1, "minecraft:item": 83 + 36,
                            "note": "83 item entities after the block job (the 23 found + drops), then 36 = the apothecarist's death drops; "
                                    "all inside x1272..1314 y55..90 z74..104; nothing with a CustomName touched"},
        "also": "4 underwater stone/dirt stubs (y59-62) with submerged lily pads inside the work box at (1282,103), (1311,80), (1314,75), "
                "(1314,103) replaced by water"},
    "job_ids": ["j20261124-192039-3434", "j20261124-192152-3435"],
    "undo_order": ["j20261124-192152-3435", "j20261124-192039-3434"],
    "checks": {"structure_blocks_left_in_x1255..1335_z55..125": 0,
               "air_holes_below_y66_in_work_box": 0,
               "water_surface": "65 everywhere in the work box (lily pads at 66)",
               "non_player_entities_in_x1264..1327_y40..100_z64..111": "1 (the Lizardman at y42, not part of the house)",
               "render": "world/build/forge/read_region-192209-1.png (open water)"},
    "not_done": "Similar 4-block stone stubs with submerged lily pads (y59-62) exist elsewhere in Lake Siss, outside the house area "
                "(e.g. (1263,84), (1265,78), (1297,64), (1324,81)): a worldgen leftover of the lake carving, not part of the house, left as is.",
    "programs": "programs/lake_siss_cleanup/ (read.py, gen.py, prog_cleanup.json, prog_leftovers.json, before.pkl, after2.pkl)",
}, open(R + 'receipts/lake_siss_cleanup.json', 'w'), indent=1)


def jobs(n): return [j['id'] for j in json.load(open(R + f'programs/trails_siss_ameld/{n}_jobs.json'))]
def walk(n): return json.load(open(R + f'programs/trails_siss_ameld/{n}_walk.json'))


sj = jobs('siss') + ['j20261124-193234-3450']
aj = jobs('ameld')
json.dump({
    "id": "trails_siss_ameld",
    "title": "Trails: Lake Siss landing to the lizardmen village, Ameld mouth to the milim_river_road (owner decision 4, 24/11/2026)",
    "status": "BUILT",
    "style": "3 wide, terrain-following, dirt_path 75% / coarse_dirt 20% / gravel 5%, half steps with cobblestone_slab; "
             "cuts and fills only under the 3-wide strip",
    "trails": [
        {"name": "siss_landing_trail",
         "from": "Lake Siss landing, jetty foot (1105,66,-221)",
         "to": "junction with siss_cavern_and_orc_trail at (1123,69,332), about 30 blocks from the lizardmen village south entrance (1100,316)",
         "route": "from the jetty up the north bank (ramp east of the landing sign and lookout), east along the north shore (inland up to "
                  "z -293 where the shore is steep or wooded), round the east tip of the lake, over the outlet, then south-west along the "
                  "south-east shore to the village trail",
         "length_blocks": 1311, "cells": 3870,
         "why_longer_than_600": "600 was the straight-line estimate across the lake; any land route round Lake Siss is about 1,300 blocks. "
                                "The east side was chosen because an inflow river enters just west of the landing jetty.",
         "water_crossing": "one unavoidable crossing: the shallow lake outlet (1-3 deep) at x1552..1556 z-40..-22. Boardwalk deck of oak "
                           "bottom slabs at y66, like the lizardmen village boardwalks, stripped-oak-log posts to the bed every third step, "
                           "and an oak-fence lantern post at each end: (1557,66..68,-41) and (1551,67..69,-23)",
         "jobs": sj, "walk_test": walk('siss')},
        {"name": "ameld_mouth_trail",
         "from": "Ameld mouth jetty (2161,63,1197)", "to": "milim_river_road at (2349,69,804)",
         "route": "north from the fishers' jetty between the two shore trees, along the east shore of the estuary bay (the lagoon of the "
                  "river mouth), then north over the hills to the road's straight east-west section",
         "length_blocks": 477, "cells": 1442, "water_crossing": "none",
         "deviation": "It follows the estuary bay rather than the main river channel: keeping to the channel would need a crossing of the "
                      "bay mouth.",
         "jobs": aj, "walk_test": walk('ameld')}],
    "avoided": "no trail cell within 3 of any non-natural surface block (builds), tree trunks +1, the landing receipt box, the lizardmen "
               "village boxes (+2) and the Ameld jetty; no protected box nearby",
    "checks": "walk test (programs/trails_siss_ameld/verify.py) reads every trail cell back: surface found for all cells, 2 blocks headroom "
              "everywhere, no water underfoot except the deck, no step over 1 block between neighbouring trail cells (one 1.5 step at the "
              "south deck end was fixed in j20261124-193234-3450). The 2 'centre jumps' listed for siss are cells skipped beside the "
              "landing sign box, not real steps; the ramp beside them rises 1 per block.",
    "bluemap": "not added: the tensura.conf marker sets contain POIs only, no trail or road markers",
    "images": ["programs/trails_siss_ameld/siss_route.png", "programs/trails_siss_ameld/ameld_route.png"],
    "programs": "programs/trails_siss_ameld/ (fetch.py, terr.py, astar.py, route_siss.py, route_ameld.py, gen.py, cfg.json, apply.py, verify.py)",
}, open(R + 'receipts/trails_siss_ameld.json', 'w'), indent=1)

J = json.load(open(R + 'programs/rimuru_lamps/jobs.json'))
json.dump({
    "id": "rimuru_lamps",
    "title": "Rimuru Village: 9 floating hanging lamps hung on chains (owner decision 5, 24/11/2026)",
    "status": "DONE",
    "lamps": [{"lantern": j['lantern'], "log": [j['lantern'][0], j['lantern'][1] + 1, j['lantern'][2]],
               "chain_cells": {"from": j['from'], "to": j['to']}, "chains": j['chains'], "job": j['id']} for j in J],
    "chains_total": sum(j['chains'] for j in J),
    "not_changed": "(-17,72,-6): a 10th hanging lamp whose log touches a stripped spruce beam, so it is supported. No lamp or log moved.",
    "protection": {
        "before_sha256": "61c16334afee7cf8b423146f23e338e6cde29bf7cc30d9835641da1d092ac99b",
        "exception": "rimuru_r2_settlement temporarily split into 46 boxes that cover the original box minus exactly the 41 chain cells "
                     "(programs/rimuru_lamps/protect_exception.py, bridge.exception.json; volume check: parts = box - 41 cells); /ttlbridge reload",
        "narrowness_proof": "with the exception active, a dry run one cell larger than each chain column (including the lamp log) was "
                            "refused for all 9 lamps",
        "restored": "bridge.json copied back from the backup (cmp byte-identical, same sha256), /ttlbridge reload, live bridge_status "
                    "protect list identical to the one recorded before (9 boxes), chain-cell dry run refused again by 'rimuru_r2_settlement'",
        "backup": "programs/rimuru_lamps/bridge.json.bak",
        "status_snapshots": ["programs/rimuru_lamps/status_before.json", "programs/rimuru_lamps/status_after.json"]},
    "checks": "read back x-47..47 y60..110 z-59..35: exactly 41 cells changed, all air -> chain[axis=y], identical to the planned chain cells",
    "job_ids": [j['id'] for j in J],
}, open(R + 'receipts/rimuru_lamps.json', 'w'), indent=1)
print('ok', len(sj), len(aj), len(J))
