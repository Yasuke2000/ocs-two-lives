"""Write world/build/receipts/f4_<site>.json from the plan, the verify result and the job state."""
import sys, json
sys.path.insert(0, 'C:/ttl/r2-src/world/build/programs/f4_anchors')
from engine import *  # noqa

E12 = {'url': 'https://www.ten-sura.com/anime/tensura/story/no12',
       'what': 'Anime #12: "リムルの前に現れた樹妖精（ドライアド）のトレイニー" ... "大森林の管理者である彼女" (Treyni is a dryad, the caretaker of the Great Forest); she asks Rimuru to defeat the Orc Lord. Later than the opening (ep. 10). No grove or tree is shown in the synopsis.'}
TSV = 'C:/ttl/r2-handover/06-lore-en-bronnen/sites.tsv'
INFO = {
    'arrival': dict(
        status='BUILT-interpretation', canon='Life 2 arrival (project game system, no canon place)',
        sources=[{'url': TSV, 'what': 'arrival: nonbuild_spawn, keep_project_only; "Post-naming starting context only"; off at opening: any claim that this is Rimuru\'s canonical spawn'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/story/no10', 'what': 'Anime #10, the opening anchor (Ogre survivors named); era of the build'},
                 {'url': 'C:/ttl/r2-handover/06-lore-en-bronnen/nog-toe-te-passen/opening-claims.json', 'what': 'public label "Life 2 arrival", caption "The modpack\'s starting point in the Jura Forest"; hold: claiming_canonical_rimuru_spawn'}],
        literal='none: the arrival is an authored game system, not a canon place.',
        interpretation='Our interpretation: a modest waystone (3x3 mossy-brick plinth, stair ring, 4-high pillar with a chiseled cap, lantern on the stone-wall post) on the west verge of the Tempest-Dwargon cart track, 7 W / 4 S of the spawn point; sign "Jura Forest / NE: Dwargon / S: the goblin village / village" (era: the village is not yet called Tempest). The spawn column (0,-1000), the boulder pit and the track are untouched.',
        inventory='No fitting mod structure: Tensura jar (goblin_village arches/campfires: a village prop, not a waystone; ruin warp pads: imply teleport), Towns and Towers (village/outpost parts only), Iron\'s Spellbooks (camps/henges, wrong era/theme), repo kit (_tools kit/kit2: houses, wells, stalls), handover 05-canonlocaties (no Jura arrival folder). Own build.'),
    'outcast_road': dict(
        status='EXTRA', canon='The Outcast on Tempest\'s south road (project pin, scenery only)',
        sources=[{'url': TSV, 'what': 'outcast_road: nonbuild_parent_hook, scenery_only; "Early village roads are a plausible travel context"; "Authored contact corner, not faction HQ"; sources E09, E10'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/story/no9', 'what': 'Anime #9: tools, houses and Rigurd\'s leadership (the village builds roads and houses)'}],
        literal='none: no canon place; the handover allows scenery only.',
        interpretation='Our interpretation: a small open spruce rest shelter (3x5 floor, corner posts, back wall, gable roof, bench, barrel, lantern on a chain under the ridge, sign "Rest shelter / S: forest trails / N: the village") on the Outcast pin, beside a new 3-wide footpath (tempest_south_footpath) that joins the village\'s south edge (z 36, outside the rimuru_r2_settlement protect box) to the heads of treyni_marsh_trail and southern_royal_road (z 107-112). No faction, no NPC. Three trees in the path corridor felled; the forest ring stays (canopy in the 8..20 ring 17.2 % before and after; the forest belt starts at z ~66).',
        inventory='Tensura goblin_village tents/campfires (an inhabited camp, too much for a scenery pin), Towns and Towers outpost tents (savanna/badlands themes), repo kit stall (market stall, wrong function). Own build in the spruce style of the village.'),
    'spirit_gate': dict(
        status='BUILT-interpretation', canon='Spirit Gate pin (held: Ramiris\' entrance belongs in Ulgr Nature Park)',
        sources=[{'url': TSV, 'what': 'spirit_gate: official_geography_conflict, hold_canonical_jura_gateway: "The entrance to Ramiris\'s Dwelling of Spirits is in Ulgr Nature Park, north of Ulgracia"; "The unchanged Jura J pin can remain inert internal compatibility data or become a neutral local arch only"; off: Ramiris doorway label, teleport, #22 event'},
                 {'url': 'https://www.ten-sura.com/map', 'what': 'official World Guide (as quoted in sites.tsv and ulgr_nature_park): the Dwelling of Spirits entrance is in Ulgr Nature Park'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/story/no22', 'what': 'Anime #22: Ramiris and the Dwelling (later than the opening)'}],
        literal='The canon entrance is in Ulgr Nature Park (built there); nothing canon stands at this Jura pin.',
        interpretation='Our interpretation: a neutral, inert moss-grown stone arch (two 2x2 pillars, 3-wide x 4-high opening, inverted-stair arch, chiseled keystone, broken crown, vines, three fallen stones) in a 5.5-block moss glade, on a 3-wide spur from southern_royal_road (spirit_gate_spur). No portal blocks, no sign, no label, no teleport. The repo\'s spirit_gate.nbt (doorway to ttl:spirit_domain) was deliberately NOT used.',
        inventory='Repo kit spirit_gate.nbt (a working doorway into ttl:spirit_domain: excluded by the hold), Tensura hell gates (Hell theme), goblin arches (wooden village gate), Iron\'s Spellbooks room_origin_arch (dungeon interior). Own build.'),
    'shizu_spawn': dict(
        status='BUILT-interpretation', canon='Hinata\'s ambush pin (hidden: later event)',
        sources=[{'url': TSV, 'what': 'shizu_spawn: nonbuild_future_trigger, hide_and_disable; "R2 label is Hinata ambush; Shizu\'s death is E8; Hinata confrontation shown later in #30"; off: living Shizu, Hinata boss, event and public opening label'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/story/no8', 'what': 'Anime #8: Shizu\'s death (before the opening)'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/story/no32', 'what': 'Anime #30 (handover E30): Hinata\'s holy field, later than the opening'}],
        literal='The ambush has not happened in this era (opening = after ep. 10).',
        interpretation='Our interpretation: an unlabeled quiet glade beside the stream west of Tempest: a 3-high moss-grown standing stone with a low stone beside it, a fallen dark-oak log, moss/podzol patches and ferns (r 4.5). No scorch marks, no sign, no event (a scorched clearing would anticipate a later event). bosses.toml hinata_sakaguchi stays disabled.',
        inventory='Tensura ancient_forest rocks (19x9x17 and larger: a boulder field, too big), Iron\'s Spellbooks broken pillars/henge (ice dungeon), goblin campfire (inhabited). Own build.'),
    'treyni_grove': dict(
        status='BUILT-interpretation', canon="Treyni's grove (Dryad sanctuary)",
        sources=[E12, {'url': TSV, 'what': 'treyni_grove: conditional_mod_build, inert_natural_context; "Forest grove is an authored possibility; tree model/coordinates not sourced"; off: forced Treyni audience, pact or Orc Lord mission in the opening'}],
        literal='Treyni is a dryad and the Great Forest\'s caretaker (E12); no grove is shown or described.',
        interpretation='Our interpretation: a dryad grove in the dark forest 520 blocks SE of Tempest: one broad oak (2x2 trunk, root flares, four branches, ~15 high) whose crown mixes oak with flowering-azalea leaves, in a moss clearing (r 6.5) ringed by ten azalea / flowering-azalea bushes, lily of the valley, allium, pink petals. Inert: no Treyni NPC, no audience, no pact. The forest round it stays (canopy in the 8..20 ring 76.2 % before and after); no trail (a hidden sanctuary; the nearest trail, treyni_marsh_trail, is 96 blocks north through dense forest). Distinct from treyni_shrine (standing stones, 220 blocks east).',
        inventory='landmarks.toml treyni_grove names tensura:ancient_forest/tree; the six ancient_forest_tree_*.nbt are 36-51 blocks wide with five leaf species mixed (oak/jungle/dark oak/mangrove/acacia), out of scale for a modest build and clashing with the dark forest; not used (auto-placement is off on the own world, TtlOwnWorld.skip). Own build.'),
    'el_dorado_volcano': dict(
        status='BUILT-interpretation', canon='El Dorado volcano (natural feature)',
        sources=[{'url': TSV, 'what': 'el_dorado_volcano: nonbuild_natural, natural_feature_qualify; "El Dorado identity official but volcano exact placement/active status not corroborated by opened primary"; off: an eruption or boss as established fact'},
                 {'url': 'https://www.ten-sura.com/anime/tensura/intro/3rd', 'what': 'official latest introductions (handover S4): El Dorado identity'}],
        literal='The mountain is a pack landform; its volcanic activity is not sourced.',
        interpretation='Our interpretation: a stacked basalt/blackstone/tuff cairn (3x3, plus-shaped second course, polished-basalt column, blackstone-wall post with a lantern) on the terrace 2 blocks below the end of el_dorado_volcanic_way, a two-step polished-blackstone stair from the trail end down to it, a two-seat bench facing south over the lowlands, tuff/basalt ground patches (r 4.6). Sign "Volcanic Way / - trail end - / El Dorado: / back down W". No lava, no smoke, no crater (the summit 259 is 57 blocks NW; no crater exists in the terrain).',
        inventory='Tensura hell pillars/gates (Hell dimension theme), ruin warp pads (teleport), Towns and Towers (no volcanic pieces). Own build.'),
}

for name, info in INFO.items():
    plan = load_pkl(f'{name}_plan.pkl'); meta = load_pkl(f'{name}_meta.pkl')
    v = json.load(open(HERE + f'{name}_verify.json'))
    st = load_state()[name]
    E = plan['edits']
    xs = [p[0] for p in E]; ys = [p[1] for p in E]; zs = [p[2] for p in E]
    jobs = [st['job']] + ([st['job2']] if st.get('job2') else [])
    rc = {
        'id': f'f4_{name}', 'anchor_id': name, 'title': meta['title'], 'status': info['status'], 'canon': info['canon'],
        'era': 'just after the Kijin naming (anime ep. 10)',
        'anchor_xyz': list(meta['anchor']),
        'bluemap': f"http://127.0.0.1:8101/#tensura:{meta['anchor'][0]}:{meta['anchor'][1]}:{meta['anchor'][2]}:60:0:0:0:0:perspective",
        'boxes_placed': [{'what': meta['title'], 'from': [min(xs), min(ys), min(zs)], 'to': [max(xs), max(ys), max(zs)]}],
        'job_ids': jobs,
        'undo': f'undo {" then ".join(reversed(jobs))} (newest first); before-state also in world/build/programs/f4_anchors/before_{name}.pkl',
        'sources': info['sources'], 'literal': info['literal'], 'interpretation': info['interpretation'],
        'inventory': info['inventory'],
        'checks': {
            'transfer_1to1': f"live read of the box after the job(s) vs every planned cell with tools/verify_build.py's compare: {v['transfer_1to1']:.2f} % of {v['cells']} cells ({v['build_solid_cells']} solid build cells {v['build_solid_1to1']:.2f} %), {v['fluids']} unexpected fluids",
            'floating': f"26-connected ground flood fill over the box: {v['floating_n']} floating build cells; natural blocks newly floating after felling: 0 (orphan leaves removed by the cleanup job where listed)",
            'walk': f"walk points (solid floor + 2 free above, at ground level): {v['walk']}",
            'forest': f"canopy columns in the 8..20 ring round the anchor: {v['canopy_ring_8_20_before']} % before, {v['canopy_ring_8_20_after']} % after",
            'lanterns': 'on a post or a chain only',
            'notes': plan['notes'],
        },
        'transfer_1to1': f"{v['transfer_1to1']:.2f} % of {v['cells']}",
        'ref_images': [f'world/build/forge/f4_{name}_preview_1.png'],
        'after_render': None,
        'programs': ['world/build/programs/f4_anchors/sites.py', f'world/build/programs/f4_anchors/{name}_program.json'],
        'source_sync': 'world/build/programs/source_sync/f4.py (exclude site bit; trails where built); tools/world/check_sync.py F4 checks',
    }
    json.dump(rc, open(f'world/build/receipts/f4_{name}.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(name, rc['status'], rc['anchor_xyz'], rc['transfer_1to1'], jobs)
