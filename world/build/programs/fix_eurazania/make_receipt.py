"""Write world/build/receipts/fix_eurazania.json from state.json, plan.json, verify.json and the sample files."""
import json, collections, sys
sys.path.insert(0, 'world/build/programs/fix_eurazania')
import common as C
st = C.load_state()
P = json.load(open(C.HERE + 'plan.json'))
V = json.load(open(C.HERE + 'verify.json'))
FS = json.load(open(C.HERE + 'float_sample.json'))
FS2 = json.load(open(C.HERE + 'float_sample_after_cleanup.json'))
RS = json.load(open(C.HERE + 'raster_sample.json'))
TR = json.load(open(C.HERE + 'trail_cells.json'))


def counts(job, k):
    return dict(collections.Counter(q[k] for q in P[job]).most_common())


def stats(area):
    c = collections.Counter()
    for v in st['surf:' + area].values():
        c.update(v['stats'])
    return dict(c)


se, sl = stats('eur'), stats('lub')
rec = {
    "id": "fix_eurazania",
    "title": "Fix package F2: Eurazania rebiome (barren ellipse, jungle rectangle, snow cap), Lubelius barren patch -> forest, "
             "road-gap trail treyni_eurazania_link, 4 orchards",
    "status": "BUILT",
    "date": "24/11/2026",
    "approved": "Yasuke (owner), 24/11/2026: every BUILD_AUDIT fix except moving Heaven Tower (it stays at (-4200,73,-200))",
    "plan": "world/build/programs/fix_eurazania/PLAN.md",
    "audit_items": ["E3", "E4", "E5", "E6", "E8 / E-C", "E11 (host biome)", "section 2 (Lubelius patch)"],
    "not_in_scope": ["laura_v2 (palace move, capital town, its 4,078 biome quarts: palace savanna_plateau blob, town + fields plains blobs)",
                     "Heaven Tower (owner rule: stays)", "Laura's current town and palace (untouched; inside their build boxes)"],
    "source_of_truth": "pack/config/ttl/world/biome.png + roads.json as written by F1 (world/build/programs/source_sync/f1.py); "
                       "target quarts = biome.png pixels that differ from world/build/sync_backup/f1/.../biome.png, minus laura_v2's blobs",
    "areas": {
        "e3_ellipse": "x 420..1183, z 868..1359 (+ 73 warped-edge quarts at x 420..475, z 1100..1139)",
        "e6_massif": "x 1180..1627, z 868..1091",
        "e5_jungle": "x 640..1675, z 1092..2291",
        "lubelius_patch": "x -3656..-3521, z -464..67",
        "trail": "(555.7,472.6) on treyni_marsh_trail -> (516,612) on eurazania_road, 147 blocks"},
    "biomes": {
        "method": "read-before-write: live surface biome of every target quart checked against the pre-F1 raster (all match "
                  "except BiomeManager fuzz at quart edges; 1 Lubelius quart is desert_of_death instead of barren_land, both in "
                  "F1's selector, painted); old biome per quart saved BEFORE any call; set_biome y 45..300 row-merged per "
                  "64 x 64 tile (state.json), then y (lowest surface - 6)..44 for 341 quarts whose ravine / sinkhole floor lies "
                  "below y 45, then 30 leftover quarts (live desert_of_death / barren_land where biome.png was already green: "
                  "lore_west leftovers in the Lubelius box, fuzz ties)",
        "calls": {"e3": 1080, "e6": 473, "e5": 1769, "lub": 186, "low_floors": 341, "leftovers": 31},
        "quarts": {j: dict(n=len(P[j]), frm=counts(j, 2), to=counts(j, 3)) for j in ('e3', 'e6', 'e5', 'lub')},
        "old_quarts": ["programs/fix_eurazania/e3_old_quarts.json", "e6_old_quarts.json", "e5_old_quarts.json", "lub_old_quarts.json",
                       "extra_old_quarts.json (sampled live biome)", "state.json biome_low (same quarts as the job files)"],
        "skipped_protect": "35 e3 quarts touching the protected box shaded_cistern_r2 (951..972, 977..994) stay tensura:barren_land "
                           "(the bridge refuses writes there); its surface is untouched too",
        "laura_v2_deferred_quarts": len(P['laura_v2_excluded'])},
    "surface": {
        "e3_ground": {"sand_to_grass": se['to_grass'], "sand_to_coarse_dirt": se['to_coarse'], "sand_below_to_dirt": se['dirt_below'],
                      "short_grass_tufts": se['tufts'], "dead_bushes_removed": se['dead_bush_removed'],
                      "selector": "sand / sandstone surface in the old barren quarts + 12 blocks (blended edge), not beach / river; "
                                  "coarse-dirt patches by value noise (10.0 %)"},
        "e6_snow": {"columns": se['snow_columns'], "snow_layers_removed": se['snow_layers'], "snow_blocks_replaced": se['snow_blocks'],
                    "powder_snow_replaced": se['powder_snow'],
                    "method": "snow layers -> air; snow_block / powder_snow replaced in place (keeps the terrain shape, no pits): "
                              "y >= 200 stone with 10 % gravel + 10 % andesite, below 200 grass_block (coarse_dirt on > 1:1 slopes) "
                              "over dirt; the Laura headwater lake and stream (water + 2) untouched"},
        "lub_ground": {"sand_to_grass": sl['to_grass'], "sand_below_to_dirt": sl['dirt_below'], "tufts_short_grass_fern": sl['tufts'],
                       "dead_bushes_removed": sl['dead_bush_removed'],
                       "selector": "sand in the F1 box + 10 where a 5-block blur of the green raster (+ noise) > 0.5: an organic "
                                   "edge toward the Coleus desert instead of a quart-grid seam"}},
    "trees": {
        "e3": {"acacia": se['trees_acacia'], "oak": se['trees_oak'], "plan": "~490 (464 from the final quart count); clumps of 2-5, "
               "trunks >= 7 apart, acacia vanilla-like (bent trunk, flat crown, ~55 % with a second fork), oak 5-7 high"},
        "e5": {"mega_jungle_trunks_in_scanned_tiles": se['mega_found_in_tile'], "mega_trunks_in_new_savanna_quarts": se['mega_in_savanna'],
               "felled": se['mega_felled'], "log_cells_removed": se['mega_log_cells'], "leaf_cells_removed": se['mega_leaf_cells'],
               "acacia_planted": se['trees_acacia_e5'], "acacia_target": 131, "small_jungle_trees": "kept"},
        "lub": {"oak": sl['trees_oak'], "birch": sl['trees_birch'], "plan": "83 forest (3 / 1000 m2) + 15 plains strip (1 / 1000 m2), "
                "clusters, 5-7 high, no palms, none in the Mirror Catchment clearing (r 40)"},
        "cleanup": {"boxes_flood_filled": len(st['cleanup']), "floating_clusters_removed": 21, "cells": 58,
                    "what": "vine curtains and a few leaves left hanging after felling (E5 tiles, trail corridor, orchard 1)"}},
    "orchards": {
        "pads": [{"centre": [int(k.split(',')[0]), int(k.split(',')[1])], "gate": v['gate'], "job": v['job'], **v['stats']}
                 for k, v in st['orchards'].items()],
        "layout": "24 x 24 oak-fence plot, gate on the side facing eurazania_road, 1-wide dirt_path lane to the road, 4 x 4 fruit trees "
                  "(oak trunk 4-5, oak leaves with ~35 % flowering azalea leaves)",
        "moved_from_f1": "F1 pads (1039,938) (a 45-block ravine) and (1157,1026) (32-block jungle slope) moved to (991,902) (arc 580, "
                         "north side) and (1090,1065) (arc 760); pad (1045,1030) moved to (1037,1024) (arc 690) to keep 5+ blocks off "
                         "a worldgen sandstone warp pad at (1050..1055, 1041..1046). The F1 plains blobs stay as open meadow pads."},
    "trail": {"id": "treyni_eurazania_link", "job": st['trail']['job'], **TR['stats'], "felled_tree_bases": TR['felled'],
              "note": "7 path cells at the north end lie in review_fix_extra_forest_shrine_11_9's box and are the existing "
                      "treyni_marsh_trail path; 1 spruce in that box kept (2.4 blocks off the centre line, not in the path)",
              "sign_text": "front (west) 'Eurazania →' / 'Tempest ←', back (east) '← Eurazania' / 'Tempest →', waxed"},
    "exclusions": {
        "surface": "build boxes (compact receipt job boxes + explicit receipt boxes) + 2..5 blocks (noise fade, no sand squares), "
                   "exact build cells from the bridge snapshots of every receipt job + 1, protect boxes + 2..5, water + 3, path / built "
                   "surfaces themselves (lore_west pass-3 rule; PLAN's 'roads half-width + 4' would have left sand stripes)",
        "trees": "build boxes / cells / protect + 4, path or built surfaces + 3, roads.json centre lines half + 4, water + 2, "
                 "3 x 3 relief > 2, existing canopy overhead",
        "never_written": "any column in a receipt build box or on a cell a receipt job changed (+1); the 9 protect boxes"},
    "verification": {
        "biomes_vs_biome_png": {j: {k: v for k, v in V['biomes'][j].items() if k != 'examples'} for j in V['biomes']},
        "biomes_note": "target present in every changed quart (16 column samples); majority 99.2-99.8 %, the rest is BiomeManager "
                       "fuzz at quart edges",
        "random_sample_vs_biome_png": {a: {k: v for k, v in RS[a].items() if k != 'bad'} for a in RS},
        "random_sample_note": "eur misses outside the 3 x 3 fuzz window are ocean / beach / river pixels (pre-existing coast "
                              "differences, not in this package); lub sampled before the leftover pass",
        "ellipse": V['ellipse'], "massif": V['massif'], "lubelius_patch": V['lubelius_patch'],
        "lubelius_patch_kept_sand": "837 in/around the Mirror Catchment build box, 133 at water, 101 at the Coleus edge, 36 on build cells",
        "trees_planned_vs_placed": "e3 457 / 464 (-1.5 %), e5 acacia 121 / 131 (-7.6 %), lub 98 / 98",
        "tree_violations": V['tree_violations'],
        "floating_flood_fill": {"boxes": len(FS2), "before_cleanup": sum(r['floating_tree'] for r in FS),
                                "after_cleanup": sum(r['floating_tree'] for r in FS2),
                                "trunk_gaps": sum(r['trunk_gaps'] for r in FS2)},
        "roads_bfs": V['roads_bfs'],
        "roads_bfs_note": "BFS over path cells from treyni_marsh_trail (540,470); the last ~24 blocks of eurazania_road into Laura "
                          "(1494..1500, 1476..1500) are a natural stone surface",
        "trail_samples_every_8": V['trail_samples_every_8'],
        "check_sync": "92 ok, 0 failed (tools/world/check_sync.py; sources unchanged by this package)",
        "no_build_touched": "all 412 job snapshots intersected with the build masks: 1,279,667 cells changed, 0 on any receipt job's own "
                            "cells, 0 in the 9 protect boxes; 3 natural spruce leaves of a felled trail tree at (554,74..80,479) lay on "
                            "the edge of review_fix_extra_forest_shrine_11_9's box (a leaf-clearing fix whose own cells were not touched)",
        "bluemap": "re-rendered 23:03 (lowres tiles x1..x2 z0..z3 and x-8 z-1/z0 checked): the pale oval and the snow blob are gone"},
    "job_ids": {
        "surface_eur": [j for v in st['surf:eur'].values() for j in v['jobs']],
        "surface_lub": [j for v in st['surf:lub'].values() for j in v['jobs']],
        "orchards": [v['job'] for v in st['orchards'].values()],
        "trail": [st['trail']['job']],
        "cleanup": [v['job'] for v in st['cleanup'].values() if v['job']]},
    "undo": "blocks: bridge undo per job id, newest first (cleanup, trail, orchards, then surface tiles); biomes: set_biome per quart "
            "from the *_old_quarts.json files (set_biome has no bridge undo)",
    "programs": ["world/build/programs/fix_eurazania/plan.py", "boxes.py", "footprint.py", "fetch.py", "biomes.py", "plan_surface.py",
                 "gen.py", "orchard.py", "trail.py", "biomes_low.py", "biomes_extra.py", "cleanup.py", "verify.py", "float_check.py",
                 "make_receipt.py", "common.py", "state.json (resumable tile log)"],
    "bluemap": {"server": "http://localhost:8101 (tailnet: the owner's BlueMap over the tailnet)",
                "look_at": {"former barren ellipse + orchards": [900, 70, 1000],
                            "orchard pads": [[932, 948], [991, 902], [1037, 1024], [1090, 1065]],
                            "sacred massif (snow cap gone)": [1400, 200, 950], "jungle rectangle edges / ecotone": [900, 70, 1800],
                            "Lubelius patch forest": [-3590, 70, -200], "Mirror Catchment clearing": [-3563, 70, -357],
                            "trail treyni_eurazania_link + sign": [540, 71, 540]},
                "render": "bluemap update tensura (full) + targeted updates round (1050,1550) r 820, (-3590,-200) r 350, (540,540) r 120"}}
json.dump(rec, open('world/build/receipts/fix_eurazania.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('receipt written', sum(len(v) for v in rec['job_ids'].values()), 'job ids')
