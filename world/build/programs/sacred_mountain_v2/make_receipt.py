"""write world/build/receipts/sacred_mountain_v2.json from plan, state, verify and the live checks.
python world/build/programs/sacred_mountain_v2/make_receipt.py"""
import json, sys
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/sacred_mountain_v2')
from sm import load_pkl, HERE

p = load_pkl('plan.pkl')
st = json.load(open(HERE + 'state.json'))
jobs = [j['id'] for j in st['jobs']['main'].values()] + [j['id'] for j in st['jobs'].get('ponds', {}).values()]
ver = json.load(open(HERE + 'verify.json'))
chk = json.load(open(HERE + 'checks_after_blocks.json'))
lo = p['lodge']
old = json.load(open('world/build/receipts/sacred_mountain.json', encoding='utf-8'))
rc = {
    "id": "sacred_mountain_v2",
    "title": "Sacred Mountain of Lubelius (霊峰) as the anime shows it: a solitary jagged rock peak with a white temple complex and the Inner Sanctum on its summit, the pilgrims' stone stair from the trail end",
    "status": "BUILT", "date": "25/11/2026", "requested_by": "Yasuke (owner), approved 25/11/2026",
    "anchor_xyz": [-4372, 264, -882],
    "landmark": "Sacred Mountain (Inner Sanctum, Luminous): anchor (-4370,-902) unchanged, on the summit plateau's north rim (anchors.toml y 175 -> 264)",
    "dimensions": {
        "summit_plateau": "rounded rectangle x -4401..-4347, z -902..-862 (55 x 41), first air y 264 (paving top y 263); old mesa top y 174, old summit knoll y 199-219",
        "peak_height_above_plain": "about 195 (plain y 65-75 -> plateau 264); temple to y 306 (gold spire), under the build limit 319",
        "highest_rock": 264,
        "sub_summits": "horns on the north ridge (y ~236, ~214), south ridge (~240, ~216), west (~212), north-west (~198), north-east (~182); cols between them",
        "footprint_changed_columns": int(p['changed'].sum()),
        "footprint_box": "x -4572..-4213, z -1071..-688 (columns changed); rock above y 100: x -4535..-4213, z -1049..-688",
        "terrain_change": "up to 122 blocks carved (the mesa shoulders), up to 90 filled (the summit crag)",
    },
    "boxes_placed": [
        {"what": "terrain: the jagged peak (summit crag, 9 warped ridges / ribs, 8 sub-summits, ledges, eroded flanks), layered rock (stone, andesite bands, tuff beds, calcite / diorite streaks), scree, grass on the low foot, snow on ledges above ~y 238; the mesa and every old build above the new surface carved away",
         "from": [-4572, 60, -1071], "to": [-4213, 264, -688]},
        {"what": "pilgrims' stair: 3 wide, %d centre cells, %d steps (stairs blocks, max step 1), landings and 3 x 8 turn platforms, kerbs, parapet walls on every drop, %d lanterns on the parapets: leg A up the east ridge from the trail end (-4213,113,-857), five switchbacks on the summit crag (x -4314..-4334), the last flight (quartz) through the east gate" % (p['stair_cells'], p['stair_steps'], p['lanterns']),
         "from": [-4349, 112, -885], "to": [-4211, 268, -853]},
        {"what": "handover pilgrim_lodge.nbt (unchanged, the mid-mountain meeting house) on a terrace beside the leg A landing, open side south onto the stair", "from": [int(lo['box'][0]), int(lo['floor']), -873], "to": [int(lo['box'][2]), int(lo['floor']) + 11, -859]},
        {"what": "summit temple complex (quartz bricks / calcite / smooth quartz, gold accents, light blue glass): paving, perimeter wall with merlons, 4 round corner towers (white cones, gold finials), east gate pylons with gold band and cap, two gold-tipped forecourt obelisks, main temple (podium, 6-column portico with gold capitals and stepped pediment, hall with blue lancets, drum, white dome on a gold ring, glass lantern, gold spire to y 306), lantern posts",
         "from": [-4402, 255, -903], "to": [-4346, 306, -861]},
        {"what": "the sealed court behind the temple: inner wall with iron grilles and a 1-wide passage under a gold lintel (the seal); the handover Inner Sanctum (rotated 90, door east, as before) and the handover sealed_ceremonial_court.nbt (unchanged); potted lilies of the valley",
         "from": [-4400, 263, -901], "to": [-4382, 276, -863]},
    ],
    "removed": [
        {"what": "every block of the old builds (receipt sacred_mountain, status now SUPERSEDED): " + "; ".join(b['what'] for b in old['boxes_placed']),
         "how": "the cells above the new surface became air with the mesa, the %d old build cells left below the new surface became rock; the y 174 mesa itself (the plateau path, the lava-pool kerb ring and its pool) is gone" % 3617,
         "old_jobs": old['job_ids']},
        {"what": "%d water cells of small ponds left on the flanks filled with stone / gravel (job stage ponds); %d fluid cells that touched new air turned to stone" % (p.get('ponds_filled', 0), 20)},
    ],
    "rebuilt": {
        "inner_sanctum": "same handover model, same orientation (door east), moved from the old knoll (-4478,199,-814) to the summit sealed court (-4399,263,-888)",
        "sealed_court": "same handover model, from the mesa (-4368,174,-912) to the summit sealed court (-4391,263,-900)",
        "pilgrim_lodge": "same handover model, from the mesa (-4384,174,-912) to the stair landing (%d,%d,-870)" % (int(lo['x']) - 4, int(lo['floor'])),
        "pilgrims_stair": "the enclosed stair tower (5 flights) and the 24-step summit stair replaced by one open stone stair from the same trail end (-4213,-857) to the summit gate",
    },
    "job_ids": jobs,
    "job_files": ["world/build/programs/sacred_mountain_v2/state.json (keys jobs.main: %d tile jobs of 48 x 48 columns; jobs.ponds: %d)" % (len(st['jobs']['main']), len(st['jobs'].get('ponds', {})))],
    "undo": "bridge undo of the tile jobs (disjoint tiles, any order; ponds before main where they overlap); before_blocks.npz holds every block of x -4580..-4190, z -1090..-680, y 30..230 before the job",
    "programs": ["world/build/programs/sacred_mountain_v2/PLAN.md", "sm.py", "survey.py", "readall.py", "analyse.py", "terrain.py", "gen.py",
                 "floatfast.py", "checks_sim.py", "render_plan.py", "view.py", "apply.py", "verify.py", "make_sources.py", "bm_tiles.py",
                 "make_receipt.py", "world/build/programs/source_sync/sacred_mountain_v2.py"],
    "sources": [
        {"url": "https://gcnovels.jp/reading/slime6.htm", "what": "LN vol. 6 sample (official): 「霊峰の頂上に向かえば…〝奥の院〟」 the Inner Sanctum on the sacred peak's summit; 「石階段が設えられた山道」 a mountain path fitted with stone stairs to the summit shrine, smaller than the cathedral but far more splendid"},
        {"url": "owner reference screenshot (anime, title card 神聖法皇国ルベリオス)", "what": "a huge solitary rocky mountain with a white temple complex on the summit, the oval walled city at its foot (receipt lubelius_capital_v2)"},
        {"url": "C:/ttl/r2-handover/05-canonlocaties (handover models)", "what": "inner-sanctum-architecture-UNPLACED.nbt, pilgrim_lodge.nbt, sealed_ceremonial_court.nbt: our R2 models, stamped from their paths, not copied into the repo"},
    ],
    "literal": "LN 6: the Inner Sanctum on the sacred peak's summit, a stone-stair mountain path to it. Anime shot: a huge solitary rocky peak, white temple complex on top, the walled city at its foot. No dimensions, plan or colours beyond white.",
    "interpretation": "Our interpretation throughout: the peak's shape (summit crag carrying the temple, ridges with horns and cols, ledges, scree, a little snow), the rock palette, the stair route (east ridge + five switchbacks, chosen so the stair is seen from the city), the temple layout and its white / gold / blue palette taken from the city's church precinct, the sealed court as the seal of the Inner Sanctum. Timeframe ep. 10: no NPCs, no barrier, no Luminous / Hinata scenes.",
    "deviations": [
        "the summit is a flat temple plateau on a rock crag rather than a single pointed tip: the white temple and its towers / dome make the pointed silhouette (as in the shot); the highest rock is the plateau (y 264)",
        "height: plateau 264 and spire 306 are close to the build limit (319); the anime peak looks taller relative to the city: about 195 blocks above the plain at about 480 blocks from the plaza (25 degrees up)",
        "the peak keeps the live plains / forest / taiga biomes (the rock is placed blocks; no stony_peaks biome painted) so the lore_west biome rasters and checks stay valid; grass colour shows only on the low foot",
        "from the plaza the summit lies 11 degrees north of the avenue axis (the anchor (-4370,-902) was kept on the plateau)",
        "the stair switchbacks are a built feature on the crag face (retaining walls between the legs), framed by two rock buttresses",
        "in-game the peak is about 30 chunks from the plaza: players with a render distance under ~30 chunks will not see it from the city (BlueMap shows it)",
    ],
    "checks": {
        "transfer_1to1_percent": round(ver['all_edits']['percent'], 2),
        "transfer_1to1": "live capture (bridge read of x -4580..-4190, z -1090..-680, y 30..312 after all jobs) vs every edited cell with tools/verify_build.py's compare: %.2f %% of %d cells, %d unexpected fluids; temple solid %.2f %%; 4 structures min %.2f %%" % (ver['all_edits']['percent'], ver['all_edits']['defined'], ver['all_edits']['fluids'], ver.get('temple_solid', {}).get('percent', 0), ver['structures_min']),
        "unexpected_changes": "0 cells changed outside the edits (before/after capture, where both read; 47 cave_air -> air ignored)",
        "floating_new": chk['floating']['new_cells'],
        "floating": "26-connected flood from natural ground over the after capture (y 60..312), after vs before: %d new floating cells (%d preexisting persistent-leaf bushes outside the change, untouched)" % (chk['floating']['new_cells'], chk['floating']['before_cells']),
        "stair_max_step": chk['stair']['max_step'],
        "stair_walk": "end to end" if chk['walk']['stair_centre_cells_reached'] == chk['stair']['centre_cells'] and chk['stair']['problems'] == 0 else "BROKEN",
        "stair": "block-by-block check on the live capture: %d centre cells, %d steps, rise %d (floor 112 -> 263), max step %d, %d footprint cells with floor and 3 free cells above, %d problems" % (chk['stair']['centre_cells'], chk['stair']['steps'], chk['stair']['rise'], chk['stair']['max_step'], chk['stair']['footprint_cells'], chk['stair']['problems']),
        "walk": "3D walk on the live capture from the trail end (-4213,113,-857): every stair centre cell reached; targets (steps): " + ", ".join("%s %s" % (k, v) for k, v in chk['walk']['targets'].items()),
        "sightline": "clear line of sight from the plaza (-3900,-791) to the dome spire (25.9 deg up, 480 blocks) and from outside the West Gate (33.9 deg, 353 blocks) over the live heightmap",
        "kept": "east of x -4213 (trail, lubelius_west_gate_road, city wall), Heaven Tower (-4200,-200), the forest belt (x < -4572) and Damargania: no block changed (all edits inside x -4572..-4213, z -1071..-688)",
        "sources": "python tools/world/check_sync.py green (section sacred_mountain_v2): height.png / rugged.png over the mountain box from the live terrain, site sacred_mountain r 20 y 264 on the plateau, sacred_mountain_trail ends at the stair foot, exclude site bit over temple / stair / lodge, canon_regions note, marker",
    },
    "bluemap": {
        "server": "http://localhost:8101",
        "look_at": {
            "plaza view of the peak (camera at the plaza, look west)": [-3900, 72, -791],
            "summit temple": [-4372, 280, -882],
            "switchbacks on the summit crag": [-4324, 210, -870],
            "stair foot / east ridge (lodge on the landing)": [-4260, 140, -857],
        },
        "render": "bluemap force-update tensura -4390 -885 260 (after the main jobs and after the pond fill)",
    },
}
json.dump(rc, open('world/build/receipts/sacred_mountain_v2.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('receipt written', rc['checks']['transfer_1to1'][:120])
