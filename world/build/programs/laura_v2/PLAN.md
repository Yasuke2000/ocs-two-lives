# laura_v2: live apply plan (written 24/11/2026, NOT executed)

Scope: BUILD_AUDIT.md E-B (E2, E7): move Carrion's palace from the flat coast plain to the flank of the sacred massif,
build a capital-scale stone town at its foot, turn the old town into an unnamed farm village, and turn the lava pool at
(1517,1577) into water when the undo brings it back. Approved by the owner (24/11). The biome rebiome around it is
`../fix_eurazania/PLAN.md`; run that first or in the same session (it is independent of this package).

**Sources already synced (F1).** `pack/config/ttl/world/sites.json`: site `laura` = flat plate **y 140, r 85 at
(1335,1115)** (fade 48, savanna_plateau); site `laura_farm_village` = the old plate (1500,1600) r 100 y 65.
`sites.png` index 31 = new plate, 39 = old plate. `exclude.png` bit 1 over the palace (r 85 + 64), the town
x 1230..1440 z 1170..1300 and the fields x 1200..1460 z 1300..1450. `canon_regions.json`: landmark
"Laura (Eurazania capital)" at (1335,1110). `check_sync.py` (F1 Laura lines) checks all of it. NOT yet changed (they
drive live placement and protection, so they change with this package, step 9): `design/data/anchors.toml` `laura`,
the generated `anchors.js`/`data.js`, `receipts/laura.json`, `LOCATIONS.md`, `design/data/map_locations.json`.

## Canon (what the build must show)

| Fact | Source |
|---|---|
| 「獣王国ユーラザニアは、豊かな国土を持つ列強国である」: a great power with rich land; 「国民の大半が戦士」: most citizens are warriors; 「軍事強国」 | LN vol. 5 sample, https://gcnovels.jp/reading/slime5.htm |
| 「カリオンの居城」: Carrion's castle (residence castle) | same |
| 「城の背後に聳える霊峰を見上げ」: the sacred peak towers right **behind** the castle; Carrion looks **up** at it | same |
| 「城だけではなくその麓に広がる町並み」: the town spreads **at the castle's foot** | same |
| 「自然と調和する素朴な石造りの町並み」: a **simple stone-built** town in harmony with nature | same |
| 「大広間」: a great hall in which the Three Beast Warriors and the Beast Warrior Corps assemble (inside the castle) | same |
| 「数万の避難民」: **tens of thousands** of evacuees leave the country → capital scale, not a hamlet | same |
| 「温暖な気候で果実園が多い」: warm climate, many orchards | official world guide, https://www.ten-sura.com/map |
| Milim destroys castle and town in vol. 5: our era shows them **intact** (no ruins, no evacuation) | LN vol. 5 sample; BUILD_AUDIT.md §1.1 |

No canon source gives the castle's architecture (the fandom wiki returns 402; the anime stills are close-ups): the palace
geometry stays the handover's Lion Court model (our interpretation), as in `receipts/laura.json`.

## Mods first (owner rule): what can be reused

| Need | Source checked | Verdict |
|---|---|---|
| Castle | `programs/laura/palace.json` (handover Lion Court, 97 x 50 x 110, 96,158 cells at the old site incl. 69,455 podium stone bricks) | **Reuse as is**, plus the two review roof fixes (step 2) |
| Beastfolk town buildings | Tensura 2.0.1.5 jar: structures are only goblin / dwarf / lizardmen / orc villages, ruins, nests | No Eurazania set. Reuse only `tensura:dwarf_village/farms/dwarf_field_{wheat,carrot,potato,beetroot}_{1,2}` (8 field plots) and `dwarf_village_farm_hut` for the farm belt |
| Warm-climate stone houses | Towns and Towers 1.13.11 (in the pack, namespace `kaisyn`): `village/exclusives/iberian/houses/*` (2 large 16–17 wide, 8 medium 11–15, 3 small 8, temple 15 x 16 x 11), `iberian/town_centers/iberian_meeting_point_1` (17 x 17), 12 Iberian profession houses; `village/exclusives/mediterranean/houses/*` (25 houses and stalls, 5–10 wide) | **Reuse** (stone/terracotta, warm): extract the `.nbt` from the jar into `programs/laura_v2/templates/`, replace every jigsaw block by its `final_state`, drop entities; dry-run render each and reject any that is mostly wood |
| Rural houses, fields, orchards | `programs/laura/town.json` (our stone-house kit: 15 houses, 5 fields, 2 orchards) | Reuse the house op groups for the remaining houses and the orchard pattern |

## Measured terrain (raster H; the audit's live reading in brackets; re-read live in step 1)

| Point | XYZ | Note |
|---|---|---|
| Sacred summit | (1268, 225 [235], 996) | 132 blocks from the palace centre, 92 behind the rear terrace (z 1060): within view-distance 8 from the castle; 186 from the gate (Distant Horizons shows it from the town) |
| Palace footprint (97 x 110, gate south) | x 1287..1383, z 1060..1169 | H 151–172 at the rear → 84–105 at the front [165 → 120] |
| Gate / top of the grand stair | (1335, 140, 1170) | deck = plate y 140 |
| Town terraces | x 1230..1440, z 1170..1300 | H 111 → 66 [120 → 75]; stream at ≈ (1438,1200) and (1414,1272) |
| Fields and orchards | x 1200..1460, z 1300..1450 | H 63–105, plains; a lava pond at (1220,1336) was already turned to water (review job) |
| `eurazania_road` through the town | (1282,1213) → (1317,1246) → (1345,1278) → (1402,1355) | becomes the main street |

## Steps (in order)

| # | Step | Blocks (estimate) | Effort |
|---|---|---|---|
| 1 | Preflight: nobody online; bridge `zones` cover x 1180..1620, z 980..1660; `protect` lifted only for the old palace box during step 7 (restore byte-identical, as rimuru_lamps did); live `read_region mode=heightmap surface=terrain` of x 1200..1460, z 1040..1460 saved as `before_site.json` | 0 | S |
| 2 | Program prep: copy `palace.json` → `programs/laura_v2/palace.json`; add the roof fixes of `j20261124-020325-739` (184 eave cells) and `j20261124-021712-869` (24 hidden posts) as `set` ops, converted from the old origin (1462,60,1508); generate `podium_fit.json` from the step-1 heightmap (stone-brick fill from the live ground up to y 139 under every deck column whose ground is below 131) and `rear_wall.json` | 0 | S |
| 3 | **Palace** at origin **(1287,130,1060)**, same rotation as the old site (gate south). The program's `clear` (y 135..179 in the footprint) cuts the rear terrace into the slope; podium_fit only at the front (≈ the southern 40 rows). Rear retaining wall 2 thick on z 1058..1059, x 1285..1385, stepped, stone bricks with mossy patches | 96,158 program cells + ≈ 27,000 podium + ≈ 5,000 wall; ≈ 150,000 terrain cells cut to air | M |
| 4 | **Grand stair and plaza**: 9-wide stair from the gate (1335,140,1170) down ≈ 22 steps with 2 landings to the plaza at ≈ (1335,118,1205) (35 x 25, stone bricks + polished andesite, a fountain); flanked by 2 walled orchards (canon: orchards) x 1250..1300 and 1370..1420, z 1172..1200 | ≈ 2,500 stair + ≈ 3,000 plaza + ≈ 3,500 orchards | S |
| 5 | **Town at the foot** (capital scale, 4 terraces stepping ≈ 10 blocks: T1 z 1175..1205, T2 1205..1235, T3 1235..1265, T4 1265..1300), all stone: **48 houses** = 10 Iberian (2 large, 6 medium, 2 small), 22 Mediterranean, 12 from our kit, + 4 market stalls round the Iberian meeting point (market square on T2), the Iberian temple re-used as the **warriors' hall** (our interpretation: the Beast Warrior Corps' muster hall; the canon great hall stays inside the palace), a **training yard** 30 x 20 on T3 (canon: a warrior people). Streets: the `eurazania_road` stretch (1282,1213)→(1402,1355) is the main street (cobble/stone-brick, 5 wide inside the town), a 40-block spur from (1317,1246) up to the plaza; cross lanes 3 wide. Two stone arch bridges (5 wide) over the stream at (1438,1200) and (1414,1272). Retaining walls on the terrace steps | ≈ 19,000 houses + ≈ 1,800 hall + ≈ 8,000 streets + ≈ 12,000 terraces + ≈ 600 bridges ≈ **41,000** | L |
| 6 | **Farm belt** x 1200..1460, z 1300..1450: 8 Tensura dwarf-village field plots + farm hut, 3 more fenced orchards (oak + flowering azalea, as the old town's), irrigation rows, hay; lanes to the main street | ≈ 12,000 | S |
| 7 | **Old site → farm village**: undo, newest first, every job touching the old palace box x 1462..1558, y 60..109, z 1508..1617: `j20261124-021712-869`, `j20261124-020325-739`, then any later cleanup job in that box (check `j20261124-005226-506`, `cleanup_laura`, with `job_status`; do not trust `list_jobs` phases, audit §3), then `j20261124-001741-1` (the palace). **At once afterwards**: read x 1505..1530, y 55..66, z 1565..1590 and turn every lava cell (source and flowing) into water, as the review did for the other pools; re-read: 0 lava. Then on the freed footprint: a village green with a well (old kit), 2 more fields, a hay barn; a 3-wide lane from the road end (1500,1500) to the green (≈ 60 blocks). **Keep** the 15 houses, 5 fields, 2 orchards, both cottages and the ring path; the west hamlet's lane keeps its destination. No name signs (unnamed EXTRA village) | undo ≈ 96,000 cells back; ≈ 3,000 new | S |
| 8 | Verify (below) | – | S |
| 9 | Records: `receipts/laura.json` (new boxes, job ids, sources above, interpretation), new `receipts/eurazania_farm_village.json` (EXTRA, the old boxes), `design/data/anchors.toml` `laura` → x 1335, z 1115, y 140 and regenerate `anchors.js`/`data.js` with their generator (the canon-build protection square moves with it; check `check_domains` and the arrival rule), `LOCATIONS.md`, `design/data/map_locations.json` (move `laura`, add the farm village as an extra) then `python tools/gen_map.py`, BlueMap re-render x 1180..1620, z 980..1660; `BUILD_AUDIT.md` E2/E7/E9 → FIXED | – | S |

**Total ≈ 190,000 placed cells** (palace ≈ 128,000, town ≈ 56,000 incl. stair/plaza/orchards/farm belt, farm village
≈ 3,000) plus ≈ 150,000 terrain cells cut and ≈ 96,000 cells undone. **Effort L** (two long sessions: palace + stair,
then town + farm village). Scale check: the town zone (27,300 m²) plus the farm belt (39,000 m²) is 1.7 times the old
184 x 210 box (38,640 m²), with 3 times its houses, and the old town survives beside it as the farm village; Englassia's district is 190 x 160.

## Verification

1. 1:1: compile each program/template and compare with `read_region mode=blocks` at its origin (method of the audit):
   palace ≥ 98 % (roof fix included), every house ≥ 98 %.
2. Ground flood fill (method of `review/scan.py`) over palace, stair, town and farm village boxes with a box tall enough
   not to clip (audit lesson): 0 floating cells; every door with at least one open side.
3. Walk test: `treyni_marsh_trail` → `treyni_eurazania_link` → `eurazania_road` → main street → spur → plaza → grand
   stair → gate → great hall, counting steps; no climb over 1 block without a stair or slab.
4. View test: from the rear terrace (1335,140,1065) the summit (1268,235,996) is ≤ 128 blocks away and ≈ 95 higher
   (visible at view-distance 8); from the plaza the slope rises behind the palace.
5. Old site: 0 lava in x 1500..1535, y 50..70, z 1560..1595; the 15 houses, fields, orchards and cottages still match
   their programs (town.json ≥ 99 %, cottages 100 %); the lane reaches the road end.
6. Sources: `python tools/world/check_sync.py` green (the F1 Laura lines describe exactly this layout);
   `python tools/validate.py` after step 9.

Rollback: bridge `undo` of the new jobs, newest first; the old palace can be re-placed from `programs/laura/palace.json`
at its old origin (1462,60,1508) if the owner wants it back (the lava then has to be sealed again).
