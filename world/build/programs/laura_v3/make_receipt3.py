"""receipts/laura_v3.json from plan3.pkl, state.json, verify3.json, check_live.json"""
import json, sys
from lv3 import *
from base3 import World

p = load_pkl('plan3.pkl')
st = json.load(open(HERE + 'state.json'))
jobs = st['jobs']['main']
ver = json.load(open(HERE + 'verify3.json'))
chk = json.load(open(HERE + 'check_live.json'))
w = World(); w.revert_v2()
undone = [f"{s['name']} at {tuple(s['origin'])}" for s in w.v2_moved]
R = {
 "id": "laura_v3",
 "title": "Laura, capital of Eurazania, as the anime shows it: needle spires behind, a waterfall in the central cleft, "
          "the cream terrace palace at the cliff foot, a straight sandy road between village houses and fields",
 "status": "BUILT",
 "anchor_xyz": [1340, 108, 1180],
 "date": "25/11/2026",
 "basis": "owner Yasuke's anime screenshot (described by the coordinator, 25/11/2026) + LN vol. 5; supersedes the laura_v2 "
          "palace position (flank, deck y 140)",
 "boxes_placed": [
  {"what": "massif south face: 123 needle spires (heightfield, radius 5-12.5, tops up to y 291; half flat-topped with trees, "
           "half pointed; shoulders on ~45 %) + the two cleft-wall groups; stone with andesite streaks, tuff strata, calcite "
           "strata above y 195, moss on the lower faces; the forest between the needles kept, 87 new trees (oak, spruce, "
           "jungle) where the works felled old ones", "from": [1206, 42, 932], "to": [1478, 291, 1130]},
  {"what": "central cleft x 1334..1346 z 1102..1128 between the two central groups; spring basin 7 x 9 (water y 204..206) at "
           "z 1093..1101; waterfall x 1337..1343 at z 1102 from y 206 (lip, water level 1) as falling water down to the "
           "plunge pool (y 64..67) = 139 blocks", "from": [1334, 63, 1093], "to": [1346, 206, 1128]},
  {"what": "plunge pool x 1318..1362 z 1129..1146 (+ the cleft floor) drains by a 3-wide stream (water y 66..67, banks y 68) "
           "east, round the palace's east side, along the palace front, then south behind the east village row into a "
           "village pond x 1363..1378 z 1253..1266; all water static (sources / falling column) and contained",
   "from": [1318, 63, 1102], "to": [1391, 67, 1266]},
  {"what": "palace at the cliff foot (ground y 68): 4 sandstone terraces 91 x 63 -> 43 x 33, tops y 78/88/98/108, each face a "
           "2-deep loggia (quartz-pillar column row every 4 with chiseled sandstone base/capital, cut-sandstone back wall, "
           "alcoves with lanterns on chains), sandstone-wall balustrades with lantern posts; central stair 11 wide x 1335..1345 "
           "from z 1221 (y 69) to the top deck (y 108) with parapets and lantern posts; temple hall 31 x 23 on top "
           "(peristyle of quartz pillars, cella with a 7-wide portal, Carrion's throne on a dais, yellow banners, carpet, "
           "lanterns on chains, stepped roof to y 129)", "from": [1295, 68, 1150], "to": [1385, 129, 1223]},
  {"what": "west tower 7 x 7 to y 157 (ladder, floors every 12 with lanterns, birch door on the south, open belvedere, "
           "stepped cap with a lantern on top) = the slender tower on the left", "from": [1285, 68, 1157], "to": [1291, 157, 1163]},
  {"what": "basin graded flat to y 68 (x 1284..1394, z 1127..1222) with steep natural rock faces up to the town plateau "
           "(west), the east ridge and the massif; forecourt sandstone paving and walkways round the palace",
   "from": [1260, 52, 1110], "to": [1420, 140, 1240]},
  {"what": "laura_gate_road: straight sandy road 9 wide x 1336..1344 (sand 42 % / dirt path 28 % / gravel 14 % / coarse dirt "
           "10 % / smooth sandstone 6 %, ragged grass edges) from (1340,1336) over the eurazania_road junction (1340,1268) to "
           "the stair foot (1340,1222); 14 lantern posts (sandstone wall + lantern)", "from": [1335, 66, 1222], "to": [1345, 77, 1336]},
  {"what": "village: 8 laura_v2 houses moved to line the road (doors on the road side, a path to it); the rest of the v2 town "
           "stays as the larger quarter SW of eurazania_road", "from": [1316, 66, 1230], "to": [1361, 82, 1296]},
  {"what": "2 crop fields (wheat / carrots / potatoes / beetroots on moist farmland with water rows) and 2 orchards (oak + "
           "flowering azalea), each edged by an oak-leaf hedgerow", "from": [1310, 68, 1225], "to": [1393, 84, 1360]}],
 "job_ids": [j['id'] for j in jobs.values()],
 "job_files": ["world/build/programs/laura_v3/state.json (key jobs.main: 48 tile jobs, 48 x 48 columns)"],
 "v2_undone": undone,
 "v2_undo_method": ("the v2 tile jobs mix palace, town and terrain in one 48 x 48 box, so whole-job undos would also have "
                    "removed the v2 houses that stay: every v2 cell in the v3 zone was put back from laura_v2/before_blocks.npz "
                    "(the content of those jobs' undo snapshots, verified 1:1 by laura_v2), only where the live cell still held "
                    "the v2 block (2 cells changed later were kept), and folded into the v3 jobs, which snapshot all they change"),
 "v2_not_replaced": {"houses": p['unplaced'], "why": "no free plot left on the road between eurazania_road, the stream and "
                     "the fields; the v2 market plaza (meeting point + 4 stalls) and training yard went with the plateau the "
                     "palace basin replaced; the templates stay in programs/laura_v2/templates"},
 "houses_on_the_road": p['placed'],
 "fields": p['fields'],
 "palace": {"ground": 68, "tiers": [[1295, 1150, 1385, 1212, 78], [1303, 1150, 1377, 1202, 88], [1311, 1150, 1369, 1192, 98],
                                     [1319, 1150, 1361, 1182, 108]], "hall": [1325, 1155, 1355, 1177], "top_y": 129,
            "stair": {"x": [1335, 1345], "z": [1183, 1221]}, "tower": {"box": [1285, 1157, 1291, 1163], "top_y": 157}},
 "waterfall": {"x": [1337, 1343], "z": 1102, "top": 206, "pool_surface": 67, "height": 139, "spring_basin": [1337, 1093, 1343, 1101]},
 "massif": {"spires": len(p['spires']), "tallest": 291, "box": [1206, 932, 1478, 1130]},
 "mods_first": {
  "checked": "all 71 jars in C:/ttl/own-world/server/mods, C:/ttl/tensura-structures, Towns and Towers 1.13.11",
  "found": ["kaisyn desert_temple_mimic/pyramid_main (21 x 35 x 21 sandstone pyramid with a TNT trap)",
            "kaisyn nilotic houses + nilotic_temple_1 (mangrove wood / packed mud huts, 7-9 wide)",
            "kaisyn iberian_temple_1 (the v2 warriors' hall)", "irons_spellbooks catacombs throne room parts",
            "tensura lizardmen_village_throne_room"],
  "verdict": "no stepped palace or terrace piece and nothing cream sandstone at this scale: the palace is our program; the v2 "
             "Lion Court model (stone-brick podium + copper-roofed pavilions, 97 x 110) does not fit the 4-tier cream "
             "ziggurat and stays as rollback in programs/laura_v2/palace.json; reused: 8 v2 houses (Towns and Towers "
             "Mediterranean), the v2 tree / orchard patterns"},
 "sources": [
  {"url": "https://gcnovels.jp/reading/slime5.htm",
   "what": "LN vol. 5 sample: 「カリオンの居城」 Carrion's castle; 「城の背後に聳える霊峰を見上げ」 the sacred peak towers right behind the "
           "castle; 「城だけではなくその麓に広がる町並み」 the town at its foot; 「自然と調和する素朴な石造りの町並み」 a simple stone town in "
           "harmony with nature; 「大広間」 the great hall"},
  {"url": "https://www.ten-sura.com/map", "what": "official world guide: warm climate, many orchards"},
  {"url": "owner screenshot (anime), described by the coordinator 25/11/2026",
   "what": "needle peaks filling the horizon with forested lower slopes; a waterfall in the central cleft landing behind the "
           "palace; a wide symmetrical stepped cream terrace palace with column rows, a temple hall on top, a central stair, "
           "a slender tower on the left; a straight sandy road between village houses, fields, orchards and hedgerows"}],
 "interpretation": "Our interpretation: the sources fix the castle with the sacred peak behind it and the town at its foot; "
                   "the needle forms, the cleft and waterfall, the terrace architecture, materials, tower, road, houses, "
                   "fields and the stream follow the anime screenshot and are ours in every detail.",
 "deviations": [
  "8 of the 23 undone v2 structures are back on the road; 10 houses, the market plaza and the training yard are not "
  "re-placed (no free plot); the rest of the v2 town (38 structures) is untouched",
  "the warriors' hall (Iberian temple) found no plot on the road; Carrion's great hall is the palace's top hall",
  "the waterfall's spring is a static basin (no river reaches that high on the massif)",
  "biomes unchanged (savanna_plateau / plains / sparse_jungle quarts; set_biome has no undo)",
  "height.png not regraded: a regeneration of these chunks would not recreate the spires or the basin (only the site "
  "plate y 68 r 60 is in sites.json)",
  "the v2 west_street now ends on the rim above the basin's west rock face (its lower part was in the basin)"],
 "checks": {
  "transfer_percent": round(ver['all_edits']['percent'], 3),
  "transfer_1to1": (f"bridge capture after all jobs vs every edited cell (tools/verify_build.py compare): "
                    f"{ver['all_edits']['percent']:.3f} % of {ver['all_edits']['defined']:,}; the 52 misses are pre-v2 lava cells "
                    f"the revert brought back that turned to obsidian beside water (safe); structures min {ver['structures_min']} %"),
  "floating": chk['n_floating'], "open_water": chk['n_open_water'], "doors": chk['doors'],
  "doors_blocked": len(chk['doors_blocked']),
  "no_floating": "26-connected flood fill from the ground over the live capture: 0 loose cells at or next to an edit (253 "
                 "leaf / vine cells cut loose by the works dropped in the generator)",
  "water": "0 water cells with an open side or below (the fall is falling water by design); fluids in the 1:1 = 0",
  "lava": "0 lava next to an edited air / water cell; 0 lava open to the sky in the capture box",
  "lanterns": "all lanterns stand on sandstone-wall posts / floors or hang from chains (alcoves, great hall, tower)"},
 "undo": "bridge undo of the 48 tile jobs (state.json jobs.main), any order (tiles are disjoint); that also brings back the "
         "v2 parts undone here",
 "before_capture": "programs/laura_v3/before3.npz, after3.npz (local)",
 "programs": ["world/build/programs/laura_v3/" + f for f in ("lv3.py", "fetch.py", "readall3.py", "base3.py", "gen3.py",
              "apply3.py", "verify3.py", "check3.py", "view.py", "topview.py", "look.py", "make_receipt3.py", "sources.json")]
             + ["world/build/programs/source_sync/laura_v3.py"],
 "bluemap": {"server": "http://localhost:8101",
             "look_at": {"palace": [1340, 108, 1180], "waterfall lip": [1340, 206, 1102], "plunge pool": [1340, 67, 1138],
                         "tower": [1288, 157, 1160], "road / village": [1340, 68, 1250], "tallest needles": [1340, 280, 1060]},
             "viewpoint": {"camera": [1340, 110, 1400], "look": "north along the road"},
             "render": "bluemap force-update tensura 1340 1140 260"}}
json.dump(R, open('world/build/receipts/laura_v3.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('receipt written', len(R['job_ids']), 'jobs')
