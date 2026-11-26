# laura_quarter: Laura's city quarter on the gate road (26/11/2026, BUILT)

Owner request (Yasuke, 25/11/2026): bring back what laura_v2 / laura_v3 lost when the palace moved to the needle cliffs
(10 houses, the market plaza, the training yard, the warriors' hall) as a proper city quarter of the new Laura.
Receipt: `world/build/receipts/laura_quarter.json` (it lists NPC / quest spots for the follow-up job).

## Site choice

The palace basin (x 1284..1394, z 1127..1222, y 68) is full (palace, stream, pool). The road (x 1336..1344) from the stair
foot (z 1222) to its end (z 1336) is lined by the 8 laura_v3 houses up to z 1296. East of the road a 30-40 high ridge
carries a **perched river** (water at y 88..96, x >= 1344 south of z 1372): not touchable. The only flat free land on
the road was the laura_v3 field (1311..1332, 1302..1336) and orchard (1310..1334, 1339..1360) west of the road, y 69-70;
south of them the ridge foot rises from y 64 (x 1305) to y 88 (x 1338). So:

| Part | Box | Level |
|---|---|---|
| Market plaza (fountain, 6 stalls), opens onto the road | x 1305..1335, z 1299..1323 | 70 |
| Warriors' hall 27 x 19 + porch, gable to y 97 | x 1307..1335, z 1320..1343 | plinth 71 |
| Training arena 27 x 22 (floor 15 x 15, stands, rim) | x 1308..1334, z 1346..1367 | floor 70, rim 75 |
| East Street (continues the road from its end (1340,1336)) | x 1335..1340, z 1337..1370 | 74 -> 75 |
| West Lane (plaza -> south end) | x 1304..1307, z 1306..1456 | 70 -> 64 (slab steps) |
| Arena Street (stairs West Lane -> y 75) | x 1307..1340, z 1368..1370 | 66..75 |
| Row A: 6 houses, doors west to the West Lane | x 1308..1318, z 1373..1450 | 64-66 |
| Middle Walk (parapet) + Row B: 5 houses, doors west | x 1319..1334, z 1371..1456 | 75 |
| South stair lane | x 1307..1318, z 1454..1456 | 65..75 |

Locked (never graded): the road, the yellow field (1345..1360), the v2 / v3 houses round the plaza, the v2 farm plots
west of x 1300, everything north of z 1297 and the whole ridge east of x 1341 (no blend reaches the river).

## Pipeline (run from the repo root)

| Step | Script | Output (local, gitignored) |
|---|---|---|
| 1 | `fetch.py` | site.pkl: terrain / world heightmaps x 1150..1560, z 1100..1520 |
| 2 | `readall.py 1286 1268 1400 1484 before_blocks.npz 150` | live blocks of the box (undo reference, generator input) |
| 3 | `analyse.py` | analysis.pkl / .png: ground, water, built clusters |
| 4 | `gen.py` | plan.pkl (edits, structures, houses, stalls, NPC spots), vol_after.npy |
| 5 | `render_plan.py vol_after.npy <tag> [top|persp]`, `checks.py vol_after.npy` | renders (scratchpad), checks_vol_after.json |
| 6 | `apply.py plan.pkl main dry|place|wait` | one bridge job per 48 x 48 tile (state.json); refuses while `/c/ttl/own-world/state/lock` exists |
| 7 | `FULL=1 readall.py ... after_blocks.npz 150`, `verify.py plan.pkl after_blocks.npz`, `checks.py after_blocks.npz` | 1:1, walk / doors, floating, open water on the live capture |
| 8 | `make_sources.py`, paste into `source_sync/laura_quarter.py` (SRC), `python world/build/programs/source_sync/apply.py` | rasters |
| 9 | `make_receipt.py` | the receipt |

`gen.py` reuses `laura_v2/engine.py` (pads, terrain solve + grade with retaining walls, tree felling, support pass) and
`laura_v2/kit.py` (Towns and Towers templates, extracted by laura_v2 into its gitignored `templates/`).

## Design notes

- Palette: smooth / cut / chiseled sandstone, orange terracotta inlays, brick (terracotta red) roofs, dark oak posts, beams
  and doors, yellow banners (the palace's colour), lanterns on sandstone-wall posts or chains, acacias and flowers.
- Houses: T&T Iberian (6 medium, 2 small) and Mediterranean (large_house_1, library_1, leatherworker_1), geometry 1:1;
  bricks -> smooth sandstone except roof / eave bricks (a red cornice), quartz bricks -> smooth sandstone, andesite ->
  terracotta plinths, spruce / birch / jungle / oak -> dark oak.
- Warriors' hall: the Beast Warrior Corps' muster hall (our interpretation; Carrion's canon great hall stays in the palace):
  open great portal under a porch facing the plaza, side doors to the West Lane and the road, back doors to the arena yard,
  inside two column rows, chained lanterns, carpet runner, campfire braziers, tables and benches, the master's dais.
- Arena: sunk into the ridge foot on its east and south side, so the rim (y 75) is level with East Street and Arena Street;
  dummies, targets, weapon racks, banner poles.

## Done (26/11/2026)

- 4 tile jobs (`state.json` jobs.main), 33,858 cells. 1:1 100.00 % (13 structures 100 %), 0 changes outside the edits,
  0 new floating blocks, 0 new open water, 37 of 37 doors in and round the quarter reached from the road.
- check_sync 173 rows (9 new, section laura_quarter), map_check and validate green; BlueMap marker canon-laura-quarter.
- Rollback: bridge undo of the 4 jobs (brings back the laura_v3 field and orchard), then drop the laura_quarter calls from
  `source_sync/apply.py`, the marker and the check_sync section, and rerun `source_sync/apply.py` and `tools/gen_map.py`.

## Inn: The Golden Fang (26/11/2026, BUILT)

Owner request (Yasuke, 26/11/2026): one Row B house becomes the inn. Receipt `world/build/receipts/laura_inn.json`.
House: `iberian_medium_house_4` (origin (1322,75,1373), 12 x 11 x 14), the largest Row B house and the first on the terrace
(north side on Arena Street where East Street from the plaza ends). Converted, not rebuilt: the partitions of its four
small ground-floor rooms came out (lintels stay) -> taproom with a corner hearth, tables, a bar counter with kegs, bottles
and mugs (keeper at (1329, ground 75, 1383) facing north); the two bedrooms upstairs are the guest rooms; hanging inn sign
and lantern at the porch door (1325,76,1382), name sign towards Arena Street.

| Step | Script | Output |
|---|---|---|
| 1 | `inn_read.py inn_before.npz` | live capture x 1318..1336, z 1366..1390, y 70..90 |
| 2 | `inn_gen.py` | inn_plan.pkl (85 cells; refuses when a replaced cell is not what it expects) |
| 3 | `apply.py inn_plan.pkl inn dry|place` | 1 bridge job (state.json jobs.inn) |
| 4 | `inn_read.py inn_after.npz`, `FULL=1 readall.py 1286 1268 1400 1484 inn_after_blocks.npz 150`, `verify.py inn_plan.pkl inn_after_blocks.npz inn_verify.json`, `checks.py inn_after_blocks.npz` | 1:1 100 %, 0 outside, doors 34/34, 0 new floating |
| 5 | `inn_receipt.py` | the receipt |

Rollback: bridge undo of jobs.inn, innkeeper spot back to pending, drop marker canon-laura-inn and the check_sync laura_inn rows.
