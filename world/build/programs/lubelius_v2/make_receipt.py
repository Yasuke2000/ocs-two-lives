"""write world/build/receipts/lubelius_capital_v2.json from the plan, state, verify, walk and floating results.
python world/build/programs/lubelius_v2/make_receipt.py"""
import json, sys, collections
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/lubelius_v2')
from lb import load_pkl, HERE

p = load_pkl('plan.pkl')
st = json.load(open(HERE + 'state.json'))
jobs = [j['id'] for j in st['jobs']['main'].values()]
ver = json.load(open(HERE + 'verify.json'))
walk = json.load(open(HERE + 'walk_plan.json'))
fl = json.load(open(HERE + 'floating.json'))
c = collections.Counter(q['template'] for q in p['placed'])
med = sorted({t for t in c if t.startswith(('regular_med', 'corner_med'))})
ib = sorted({t for t in c if t.startswith('iberian')})
fd = sorted({t for t in c if 'dwarf' in t})
n_med, n_ib, n_fd = sum(c[t] for t in med), sum(c[t] for t in ib), sum(c[t] for t in fd)
houses = n_med + n_ib - 1          # the plaza meeting point is not a house
G = p['gates']
rc = {
    "id": "lubelius_capital_v2",
    "title": "Holy Capital of Lubelius (神聖法皇国ルベリオス; map: Holy City Lubelius (Lune)): walled great-power city at the foot of the Sacred Mountain round the church precinct",
    "status": "BUILT", "date": "25/11/2026", "requested_by": "Yasuke (owner)", "anchor_xyz": [-3736, 68, -790],
    "naming": "Ruberios = Lubelius (GC Novels' English rendering of ルベリオス). On our map: region L 'Holy Empire of Lubelius' (banner 神聖法皇国ルベリオス); landmark/anchor 'Holy City Lubelius (Lune)' (LOCATIONS.md, anchors.toml lubelius).",
    "size": {"outer_ring": "x -4026..-3688 (338 blocks E-W), z -848..-639 (209 N-S), oval; its east front is the existing Church HQ + Holy Gate",
             "inner_ring": "oval 136 x 88 round (-3900,-772)", "walled_area_m2": int(p['inside'].sum()),
             "centre_plaza": "x -3924..-3876, z -806..-776 (48 x 30, y %d): Towns and Towers Iberian meeting point (fountain) + 4 gold-capped white obelisks" % p['plaza'][1]},
    "boxes_placed": [
        {"what": "outer ring wall (3 thick, walkway 10 above the smoothed ground, calcite/diorite on a stone-brick footing, crenellated outer parapet) + %d round towers with orange-terracotta cone roofs and gold finials" % len(p['towers']),
         "from": [-4030, 60, -852], "to": [-3684, 92, -634]},
        {"what": "gatehouses: West Gate %s (faces the Sacred Mountain), South Gate %s, north postern %s on the precinct's road_west; inner-ring gates E/W/S/N; gold lintels, lanterns on chains under the arches" % (G['west_gate']['centre'], G['south_gate']['centre'], G['north_postern']['centre']),
         "from": [-4035, 58, -856], "to": [-3790, 92, -628]},
        {"what": "inner ring wall (2 thick, walkway 7 above ground) round the central plaza district", "from": [-3970, 60, -818], "to": [-3830, 80, -726]},
        {"what": "streets: 5-wide central avenue on the precinct axis z -791 (Holy Temple west gate -> inner ring -> plaza -> West Gate), 5-wide cross street plaza -> South Gate, 3-wide ring streets (inside the outer wall, round the inner wall, a middle ring, a lane inside the inner ring), radials, the postern lane; %d lantern posts" % len(p['lamps']),
         "from": [-4022, 60, -846], "to": [-3700, 80, -640]},
        {"what": "%d houses: Towns and Towers Mediterranean (%d) and Iberian (%d incl. the temple as a chapel in the inner district; roofs brick per the laura_v2 kit), terracotta/brick roofs, each with a door path to its street" % (houses, n_med, n_ib - 1),
         "from": [-4020, 60, -846], "to": [-3700, 90, -640]},
        {"what": "gate roads (3 wide, trail surface): lubelius_west_gate_road West Gate -> sacred_mountain_trail (-4080,-855); lubelius_south_gate_road South Gate -> blumund_englassia_lubelius (-3690,-629); farm lanes",
         "from": [-4085, 60, -860], "to": [-3686, 75, -525]},
        {"what": "farm belt south-west of the walls: %d Tensura dwarf-village field plots and farm huts along farm_lane_w and the south gate road (the anime's green farmland)" % n_fd,
         "from": [-4045, 60, -640], "to": [-3790, 75, -560]}],
    "kept_unchanged": [
        "church precinct (receipts/lubelius.json: Holy Gate, HQ square + wings, great cathedral, domed Holy Temple, west gate, road_west, east road): 0 of its blocks changed (before/after capture: 0 non-natural cells changed anywhere in x -4120..-3630, z -880..-480); the outer wall abuts the HQ wings, the north postern spans road_west without touching its paving",
        "Sacred Mountain builds (receipts/sacred_mountain.json: pilgrims' stair tower, lodge, sealed court, summit Inner Sanctum)",
        "sacred_mountain_trail and blumund_englassia_lubelius (locked in the generator)"],
    "reused_structures": {
        "inventory": "checked: Towns and Towers 1.13.11 jar (village exclusives mediterranean / iberian / classic / rustic / tudor / swedish / nilotic / piglin, outposts, towers: no cathedral or city-wall pieces; mediterranean + iberian have terracotta/brick roofs), Tensura 2.0.1.5 jar and C:/ttl/tensura-structures (dwarf / goblin / orc / lizardman villages, ruins, nests, labyrinth: only the dwarf-village field plots fit), the existing Lubelius precinct + Sacred Mountain builds (kept as they are), the repo kit (programs/laura_v2: engine.py, kit.py, gen2.py, the extracted T&T templates; its stone-house kit was left out for its grey roofs). Third-party .nbt stay out of git (laura_v2/templates is gitignored).",
        "towns_and_towers_1.13.11": med + ib, "tensura_2.0.1.5": fd,
        "repo": ["world/build/programs/laura_v2/engine.py (site model, pads, terrain solve, felling, support pass)", "laura_v2/kit.py + templates/",
                 "laura_v2/walk.py and verify.py (tools/verify_build.py compare), adapted copies in programs/lubelius_v2"],
        "template_counts": dict(c)},
    "counts": {"cells_changed": len(p['edits']), "placements": len(p['placed']), "houses": houses, "towers": len(p['towers']),
               "gatehouses_outer": 3, "gates_inner": 4, "lantern_posts": len(p['lamps']), "field_plots_and_huts": n_fd},
    "sources": [
        {"url": "https://gcnovels.jp/reading/slime6.htm", "what": "LN vol. 6 sample (official): 「神聖法皇国ルベリオスにその本拠地を置き」 (the Western Holy Church is based in Ruberios); 「西方聖教会の本部敷地を抜け、真っ直ぐ進むと聖神殿がある」 (past the HQ grounds, straight on, is the Holy Temple, with the 法皇庁 inside); the 大聖堂; 「霊峰の頂上に向かえば…〝奥の院〟」 (the Inner Sanctum on the sacred peak's summit); 「石階段が設えられた山道」 (a stone-stair mountain path) to the summit shrine, smaller than the cathedral but far more splendid"},
        {"url": "https://tensura.fandom.com/wiki/Holy_Empire_of_Lubelius", "what": "fan wiki, search snippet only (the page answers HTTP 402): capital Lune, one of the most developed human cities, a city-wide barrier round the capital; the Sacred Mountain's Inner Sanctum is Luminous Valentine's main base and the Holy Empire's holiest site"},
        {"url": "https://tensura.fandom.com/wiki/Western_Holy_Church", "what": "fan wiki, search snippet: Lubelius is the Western Holy Church's theocratic seat, recognised as holy land; Luminous rules behind the Pope"},
        {"url": "https://www.tvmaze.com/seasons/165414/that-time-i-got-reincarnated-as-a-slime-season-3/episodeguide", "what": "anime season 3 episode guide: Hinata's war council in the Holy Empire of Lubelius (the arc of the owner's establishing shot)"},
        {"url": "owner reference screenshot (anime, title card 神聖法皇国ルベリオス)", "what": "a huge solitary rocky mountain with a white temple complex on the summit; at its foot a large oval walled city with concentric ring walls, dense buildings with terracotta/orange roofs, a central avenue and plaza toward the mountain, a gate; green farmland and rolling hills"}],
    "literal": "LN 6: the Holy Temple with the Pope's chancery past the HQ grounds; a cathedral; a stone-stair mountain path to the Inner Sanctum on the sacred peak's summit. Anime shot: an oval walled city with concentric rings, orange roofs, an avenue and plaza toward the mountain, a gate, farmland. Fan wiki: capital Lune, very developed, city-wide barrier.",
    "interpretation": "Our interpretation throughout: the oval outer and inner rings, the wall materials (white calcite/diorite to match the precinct), the tower cone roofs, the 5-wide avenue on the existing precinct axis, the plaza with the Towns and Towers fountain and obelisks, the house mix, the gates (West Gate faces the Sacred Mountain; South Gate to the farmland and the Englassia road; a north postern on the pilgrims' road), the field belt. No barrier effect, no NPCs, no Luminous/Hinata/later events (timeframe ep. 10). Scale ours (338 x 209 walled, %d houses)." % houses,
    "deviations": [
        "the city wraps the existing precinct instead of putting the temple district at the far (mountain) end: the precinct is kept unchanged and its Holy Gate is the city's east front",
        "the Sacred Mountain is not reshaped into the anime's peaked rock: it stays the flat y 174 mesa with the summit Inner Sanctum (sacred_mountain receipt), ~190 blocks west of the West Gate; reshaping would mean ~1M terrain cells and rebuilding the mountain builds",
        "density: %d houses on the street fronts with green lots between them; the anime shot is denser (a later fill pass can add houses on the free lots without touching the rest)" % houses,
        "Iberian houses keep the laura_v2 roof swap (brick slabs/stairs, reddish) instead of spruce",
        "the generator could not lay a door path for 3 houses within 14 blocks; the walk test still reaches all %d doors" % walk['doors']],
    "checks": {
        "transfer_1to1_percent": round(ver['all_edits']['percent'], 3),
        "transfer_1to1": "live capture (bridge read of x -4120..-3630, z -880..-480, y 20..140 after all jobs) vs every edited cell with tools/verify_build.py's compare: %.2f %% of %d cells, %d unexpected fluids; %d structures (each template + walls/gates/towers) min %.2f %%" % (ver['all_edits']['percent'], ver['all_edits']['defined'], ver['all_edits']['fluids'], len(ver['structures']), ver['structures_min']),
        "floating_built": fl['floating_built'],
        "floating": "26-connected ground flood over the after capture (y 55..105): %d floating built cells" % fl['floating_built'],
        "doors": walk['doors'], "doors_reached": walk['doors_reached'],
        "walk": "3D walk from blumund_englassia_lubelius (-3688,70,-660): every gate, the plaza, the Holy Temple's west gate and %d/%d doors reached (steps: South Gate %s, plaza %s, West Gate %s)" % (walk['doors_reached'], walk['doors'], walk['targets']['south_gate'], walk['targets']['plaza'], walk['targets']['west_gate']),
        "existing_builds": "0 non-natural cells changed anywhere in the capture (precinct, roads, other builds)",
        "lanterns": "only on posts (diorite-wall posts) or on chains (gate arches, template lanterns re-hung on chains)",
        "roads": "gate roads 3 wide, joined to sacred_mountain_trail and blumund_englassia_lubelius; inside the city a 5-wide avenue and cross street, 3-wide lanes",
        "sources": "python tools/world/check_sync.py green (lubelius_v2 section): gate roads in roads.json + road.png surface, exclude.png site bit over the walled city and the 27 field plots, site lubelius r 160 at (-3857,-744), canon_regions note"},
    "job_ids": jobs,
    "job_files": ["world/build/programs/lubelius_v2/state.json (key jobs.main: %d tile jobs, 48 x 48 columns)" % len(jobs)],
    "undo": "bridge undo of the tile jobs (disjoint tiles, any order); before_blocks.npz holds every block of the area before",
    "before_capture": "programs/lubelius_v2/before_blocks.npz + survey.pkl (local, not in git); after_blocks.npz",
    "programs": ["world/build/programs/lubelius_v2/lb.py", "survey.py", "readall.py", "inspect_precinct.py", "gen.py", "check_plan.py", "apply.py",
                 "verify.py", "walk.py", "floating.py", "make_receipt.py", "sources.json", "world/build/programs/source_sync/lubelius_v2.py"],
    "images": ["world/build/refs/lubelius_v2/plan_top.png", "world/build/refs/lubelius_v2/bluemap_city.png"],
    "bluemap": {"server": "http://localhost:8101",
                "look_at": {"central plaza": [-3900, 70, -791], "West Gate (mountain side)": [-4021, 66, -791], "South Gate": [-3851, 68, -638],
                            "north postern": [-3800, 68, -845], "Holy Gate / church precinct": [-3736, 68, -790], "field belt": [-3950, 68, -590],
                            "Sacred Mountain summit": [-4455, 215, -810]},
                "render": "bluemap update tensura round (-3856,-742) r 260 after the jobs"}}
json.dump(rc, open('C:/ttl/r2-src/world/build/receipts/lubelius_capital_v2.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('houses', houses, 'med', n_med, 'ib', n_ib, 'fields', n_fd, 'jobs', len(jobs), rc['checks']['transfer_1to1'][:100])
