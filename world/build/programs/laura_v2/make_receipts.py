"""Write world/build/receipts/laura_v2.json and laura_farm_village.json from state.json, plan.pkl, farm_plan.pkl and the
verify / walk / check outputs.   python make_receipts.py"""
import json
from collections import Counter
from lv import *

st = load_state()
p = load_pkl('plan.pkl')
fp = load_pkl('farm_plan.pkl')
vt = json.load(open(HERE + 'verify_town.json'))
vf = json.load(open(HERE + 'verify_farm.json'))
wk = json.load(open(HERE + 'walk_plan.json'))
pl = p['placed']


def bb(qs):
    xs = [q['origin'][0] for q in qs] + [q['origin'][0] + q['size'][0] - 1 for q in qs]
    ys = [q['origin'][1] for q in qs] + [q['origin'][1] + q['size'][1] - 1 for q in qs]
    zs = [q['origin'][2] for q in qs] + [q['origin'][2] + q['size'][2] - 1 for q in qs]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


houses = [q for q in pl if not q['template'].startswith(('dwarf_', 'med_small_stall', 'iberian_meeting', 'iberian_temple'))]
fields = [q for q in pl if q['template'].startswith('dwarf_')]
kind = Counter('Towns and Towers Iberian' if q['template'].startswith('iberian') else 'our stone-house kit' if
               q['template'].startswith('kit') else 'Towns and Towers Mediterranean' for q in houses)
town_jobs = [j['id'] for k, j in sorted(st['jobs']['town'].items())]
farm_jobs = [j['id'] for k, j in sorted(st['jobs']['farm'].items())]
sheet_jobs = [j['id'] for k, j in sorted(st['jobs']['farm_sheet'].items())]
SRC = [
    {"url": "https://gcnovels.jp/reading/slime5.htm",
     "what": "LN vol. 5 sample: 「カリオンの居城」 Carrion's residence castle; 「城の背後に聳える霊峰を見上げ」 the sacred peak towers behind the "
             "castle and he looks up at it; 「城だけではなくその麓に広がる町並み」 the town spreads at the castle's foot; 「自然と調和する素朴な"
             "石造りの町並み」 a simple stone-built town in harmony with nature; 「大広間」 the great hall where the Three Beast Warriors and the "
             "Beast Warrior Corps assemble; 「国民の大半が戦士」 most citizens are warriors; 「数万の避難民」 tens of thousands of evacuees "
             "(capital scale)"},
    {"url": "https://www.ten-sura.com/map", "what": "official world guide: warm climate, many orchards (「温暖な気候で果実園が多い」)"},
    {"url": "https://www.ten-sura.com/anime/tensura/story/no28", "what": "anime #26: Eurazania's agricultural know-how (farm belt)"},
    {"url": "world/build/programs/laura_v2/PLAN.md", "what": "owner-approved apply plan (Yasuke, 24/11/2026)"},
    {"url": "world/build/BUILD_AUDIT.md", "what": "E2 (sacred peak not behind the castle), E7 (scale), E-B fix plan"}]
rec = {
    "id": "laura_v2",
    "title": "Laura, capital of Eurazania: Carrion's palace on the sacred massif's flank, gate stairs, capital town at its foot, "
             "warriors' hall and training yard, farm belt",
    "status": "BUILT",
    "anchor_xyz": [1335, 140, 1115],
    "date": "25/11/2026",
    "boxes_placed": [
        {"what": "palace: handover Lion Court model (programs/laura_v2/palace.json = programs/laura/palace.json + the 3 review fixes: "
                 "184 eave cells, 24 wing posts, 73 floating hall-ceiling cells removed), gate south, deck y 140; podium fit "
                 "(71,240 stone-brick cells from the live ground to the deck underside)", "from": [1287, 130, 1060], "to": [1383, 179, 1169]},
        {"what": "retaining terraces cut into the slope behind and west of the palace: walkway y 140, three masonry walls of up to 16 "
                 "(2 thick, parapets) with 3-deep grass terraces, then a 2:1 rocky slope to the live ground (the summit is not touched)",
         "from": [1240, 140, 1020], "to": [1383, 196, 1149]},
        {"what": "gate landing y 133 and two flights (stone-brick stairs, balustrade, lantern posts) down the bastion front to the west "
                 "foot (1291,101) and the east foot (1381,99)", "from": [1291, 99, 1153], "to": [1383, 136, 1174]},
        {"what": "pond: the 30-deep sink hole in front of the gate filled and turned into a pond, water y 80..82",
         "from": [1318, 42, 1176], "to": [1372, 86, 1210]},
        {"what": "market plaza y 85 (Towns and Towers Iberian meeting point + 4 Mediterranean stalls, lantern posts)",
         "from": [1357, 85, 1191], "to": [1398, 92, 1227]},
        {"what": "capital town: %d houses (%s), streets, door paths, terrace retaining walls, lantern posts" %
                 (len(houses), ', '.join(f'{n} {k}' for k, n in kind.items())), "from": bb(houses)[0], "to": bb(houses)[1]},
        {"what": "training yard 30 x 20 (our interpretation: a warrior people) and the warriors' hall (Towns and Towers Iberian "
                 "temple; our interpretation: the Beast Warrior Corps' muster hall, the canon great hall stays inside the palace)",
         "from": [1337, 68, 1233], "to": [1369, 84, 1268]},
        {"what": "farm belt: 9 Tensura dwarf-village plots (8 fields + the farm hut) along the 3-wide farm lane, 2 fenced orchards "
                 "(oak + flowering azalea)", "from": [1231, 62, 1291], "to": [1300, 76, 1449]},
        {"what": "laura_gate_road: eurazania_road (1341,1276) -> plaza (1380,1228), 3 wide, Tempest trail surface (dirt_path 70 % / "
                 "coarse dirt 20 % / gravel 10 %, cobblestone-slab half steps); in roads.json", "from": [1339, 69, 1227], "to": [1382, 86, 1277]}],
    "job_ids": town_jobs,
    "job_files": ["world/build/programs/laura_v2/state.json (key jobs.town: 60 tile jobs, 48 x 48 columns)"],
    "reused_structures": {
        "palace": "programs/laura/palace.json (handover Lion Court, 46 .nbt stamps from C:/ttl/r2-handover/05-canonlocaties/Eurazania)",
        "towns_and_towers_1.13.11": sorted({q['template'] for q in pl if q['template'].startswith(('iberian', 'regular_med', 'corner_med', 'med_small'))}),
        "tensura_2.0.1.5": sorted({q['template'] for q in pl if q['template'].startswith('dwarf_')}),
        "our_kit": sorted({q['template'] for q in pl if q['template'].startswith('kit_')}) + ['programs/laura/town.json house groups'],
        "extraction": "world/build/programs/laura_v2/templates.py: .nbt from the jars into templates/ (gitignored), jigsaw -> final_state, "
                      "structure_void and entities dropped; Iberian roofs spruce slab/stairs -> brick slab/stairs (our interpretation: "
                      "the set was 52-64 % wood, the owner rule rejects mostly-wood houses; geometry kept 1:1)",
        "lanterns": "street and plaza lanterns sit on andesite-wall posts; the stall lanterns and 11 template lanterns with head room "
                    "now hang from a chain; 91 template lanterns hang straight under a ceiling block (attached, none floating)"},
    "counts": {"cells_changed": sum(j.get('changed') or 0 for j in st['jobs']['town'].values()), "houses": len(houses),
               "houses_by_kind": dict(kind), "stalls": 4, "warriors_hall": 1, "farm_plots": len(fields), "orchards": len(p['orchards']),
               "lantern_posts": len(p['lamps']) + 4, "biome_quarts": 4077},
    "sources": SRC,
    "literal": "Castle with the sacred peak towering right behind it; a simple stone-built town spreading at its foot; a great hall "
               "for the Three Beast Warriors and the Beast Warrior Corps; a warrior people; a great power with rich land, warm, many "
               "orchards; capital scale (tens of thousands of evacuees). Intact (our era is before Milim's attack).",
    "interpretation": "Our interpretation throughout (no canon source shows Laura's architecture): the palace geometry is the handover "
                      "model; the double flight down the bastion, the pond, the terraces, the market square, the warriors' hall + "
                      "training yard, the house mix (Towns and Towers Iberian/Mediterranean houses, our kit), streets and farm belt "
                      "are ours. The summit (1268,235,996) is ~96 blocks behind the rear terrace and ~95 higher, inside view-distance 8.",
    "deviations_from_plan": [
        "town layout follows the live terrain, not 4 straight terraces: the plan's raster heights were 10-40 blocks off (front of the "
        "palace y 95-125 live, not 140; a 30-deep sink hole in front of the gate); houses sit on graded pads with dry-stone retaining "
        "walls (9,664 cells) on every step of 2+",
        "grand stair: two flights along the bastion front (west / east) instead of one straight 9-wide stair south, which would have "
        "run into the sink hole; the hole became a pond",
        "46 houses (12 Iberian, 22 Mediterranean, 12 kit) instead of 44 + 4 stalls, hall and 9 farm plots as planned; 2 orchards "
        "instead of 3 (no third flat free spot west of the lane)",
        "rear retaining walls: 3 tiers of up to 16 + a 2:1 slope (a 1:1 slope from the plan's 2 walls would have cut 30+ blocks into "
        "the summit's flank)",
        "Iberian roofs stone (brick slab/stairs) instead of spruce (owner rule: no mostly-wood houses)",
        "anchors.toml moved, but generated anchors.js/data.js NOT regenerated: tools/gen_data.py stops on the working-tree "
        "canon_regions.json (no 'lerfing' key since the own-world source sync); regenerate once that is fixed"],
    "checks": {
        "transfer_1to1": f"live capture (bridge read of x1180..1470, z1000..1460, y14..252, after all jobs) vs every edited cell with "
                         f"tools/verify_build.py's compare: {vt['all_edits']['percent']:.2f} % of {vt['all_edits']['defined']:,} cells, "
                         f"0 unexpected fluids; palace solid cells {vt['palace_solid']['percent']:.2f} % of {vt['palace_solid']['defined']:,}; "
                         f"{len(vt['structures'])} structures min {vt['structures_min']} % (the only differences to the raw templates are the "
                         f"lantern-on-chain swaps)",
        "no_floating": "26-connected ground flood fill of the live capture: 0 floating cells within 1 block of any edit (support pass "
                       "removed 703 orphan leaves, 512 vines, 133 plants, 12 lanterns; 1,517 log + 15,708 leaf cells of disturbed trees felled whole)",
        "doors": f"{wk['doors']} placed doors, 0 with both sides blocked, {wk['doors_reached']} reached by the walk test",
        "walk_test": f"3D walk from eurazania_road (1341,70,1276), climbs <= 1: plaza {wk['targets']['plaza']} steps, gate landing "
                     f"{wk['targets']['landing']}, great hall {wk['targets']['great_hall']}, rear terrace {wk['targets']['rear_terrace']}, "
                     f"training yard {wk['targets']['training_yard']}; all {wk['doors']} doors reached",
        "view_test": "rear terrace (1335,141,1065) -> summit (1268,235,996): 96 blocks horizontal, 94 higher (view-distance 8 = 128)",
        "terrain": "graded pads with euclidean 1:1 blends run out on the live ground; steps of 2+ are dry-stone walls, rear cut is masonry "
                   "+ rocky 2:1 slope; 3 exposed lava pools next to the works turned to water (189 cells); 0 lava open to the sky",
        "biomes": "4,077 of fix_eurazania's 4,078 deferred quarts painted to the F1 biome.png targets (1 skipped: live biome matched "
                  "neither old nor target); old biomes in programs/laura_v2/biomes_old_quarts.json (set_biome has no undo)",
        "other_builds": "no cell of another job's snapshot touched (hamlets north/west, the old town, cottages, treyni_eurazania_link "
                        "checked); 108 terrain-blend cells (grass/dirt/air) lie on natural ground at the west edge of the "
                        "eurazania_hamlet_north receipt box, none of its built cells; the 9 protected sites and Heaven Tower untouched",
        "old_worldgen": "a Tensura worldgen thatch-hut cluster stood in the palace footprint (1300..1330, 1080..1110); cleared by the palace "
                        "program's clear (no receipt owned it)"},
    "undo": "bridge undo of the 60 tile jobs in jobs_ids, any order (tiles are disjoint); biomes from biomes_old_quarts.json",
    "before_capture": "programs/laura_v2/before_blocks.npz + before_site.pkl (gitignored, local)",
    "programs": ["world/build/programs/laura_v2/" + f for f in (
        "PLAN.md", "lv.py", "fetch.py", "readall.py", "templates.py", "kit.py", "palace_prep.py", "engine.py", "gen.py", "gen2.py",
        "check_model.py", "apply.py", "verify.py", "walk.py", "lava_check.py", "biomes.py", "farm.py", "make_receipts.py",
        "render.py", "render_plan.py")],
    "bluemap": {"server": "http://localhost:8101", "look_at": {"palace + gate stairs": [1335, 140, 1115], "market plaza": [1377, 86, 1209],
                "town / main street": [1290, 85, 1225], "training yard + warriors' hall": [1352, 69, 1250],
                "farm belt": [1284, 68, 1380], "summit behind the palace": [1268, 235, 996]},
                "render": "bluemap update/force-update tensura round (1330,1240) r 250"}}
json.dump(rec, open('world/build/receipts/laura_v2.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

fs = fp['stats']
frec = {
    "id": "laura_farm_village",
    "title": "laura_farm_village (EXTRA): the old Laura town as an unnamed farm village, with a village green where the palace stood",
    "status": "EXTRA",
    "anchor_xyz": [1500, 65, 1600],
    "date": "25/11/2026",
    "boxes_placed": [
        {"what": "old palace box: only the palace part removed (every cell of job j20261124-001741-1 put back from its own undo "
                 "snapshot, except the 99 cells the later town job set); the lava pool (1517,1577) is water", "from": [1462, 55, 1508],
         "to": [1558, 109, 1617]},
        {"what": "kept: 15 stone houses, plaza + well, streets, 5 fields, 2 orchards, gravel ring path (job j20261124-002047-5)",
         "from": [1420, 60, 1495], "to": [1604, 79, 1704]},
        {"what": "kept: field-mason cottage (j20261124-002118-7)", "from": [1439, 64, 1629], "to": [1449, 74, 1641]},
        {"what": "kept: orchard-keeper cottage (j20261124-002120-9)", "from": [1569, 65, 1613], "to": [1577, 73, 1623]},
        {"what": "centrepiece: village green with the town kit's well (lantern on a chain) and a gravel ring, 4 lantern posts, 2 Tensura "
                 "dwarf-village plots, the dwarf farm hut with hay bales as a barn, a 3-wide lane from the eurazania_road end",
         "from": [1477, 60, 1504], "to": [1526, 72, 1556]}],
    "job_ids": farm_jobs + sheet_jobs,
    "kept_job_ids": ["j20261124-002047-5", "j20261124-002118-7", "j20261124-002120-9", "j20261124-005226-506", "j20261124-005336-512"],
    "superseded_job_ids": ["j20261124-001741-1 (palace)", "j20261124-020325-739 (roof fix)", "j20261124-021712-869 (wing posts)",
                           "j20261124-020620-759 (floating hall-ceiling cleanup)"],
    "sources": [{"url": "https://www.ten-sura.com/anime/tensura/story/no28", "what": "Eurazania as a farming realm"},
                {"url": "world/build/programs/laura_v2/PLAN.md", "what": "step 7 (owner-approved)"}],
    "literal": "None: not a canon location (rich farmland of Eurazania).",
    "interpretation": "EXTRA, our interpretation: the first Laura town stays as an unnamed farm village (no name signs).",
    "checks": {
        "transfer_1to1": f"live capture vs every edited cell (verify_build compare): {vf['all_edits']['percent']:.2f} % of "
                         f"{vf['all_edits']['defined']:,}; well, plots and barn {vf['structures_min']} %",
        "palace_removed": f"{fs['palace_cells']:,} palace-job cells restored, {fs['kept_town']} town cells kept, {fs['tree_parts_dropped']:,} "
                          f"worldgen tree parts of the snapshot not put back, the town's rear stair to the palace terrace "
                          f"({fs['rear_stair_cells']} cells) taken out",
        "lava": f"{fs['lava_to_water']} lava cells of the pool came back as water; 0 lava in x1500..1535, y50..70, z1560..1595 (live)",
        "no_floating": "ground flood fill of the live capture: 0 floating cells near the edits; a pre-existing floating stone sheet "
                       "(4,961 cells, y 150, x1440..1560, z1480..1520, no bridge job owned it) removed (jobs %s)" % ', '.join(sheet_jobs),
        "hamlet_west": "its lane still ends at the ring path (untouched)"},
    "undo": "bridge undo of job_ids newest first (puts the palace-less state back to the palace; the palace itself would need "
            "programs/laura/palace.json at (1462,60,1508) and the lava sealed again)",
    "programs": ["world/build/programs/laura_v2/farm.py", "world/build/programs/laura_v2/apply.py"],
    "bluemap": {"look_at": {"village green": [1505, 64, 1548], "pond (was lava)": [1517, 64, 1577]}}}
json.dump(frec, open('world/build/receipts/laura_farm_village.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('receipts written', len(town_jobs), len(farm_jobs) + len(sheet_jobs))
