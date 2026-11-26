# Build audit of the live Tensura world (24/11/2026)

Auditor: Claude (read-only agent). Nothing in the world, the server or the repo was changed, except that this file was written. Server: the local `C:\ttl\own-world\server` (bridge 25599, RCON 25576 used only for `locate`, BlueMap 8101 tiles read from disk). Scratch scripts and raw data stayed in the agent's temp folder.

> **Owner decision (Yasuke, 24/11/2026):** every fix in this audit is approved, **except moving Heaven Tower. Heaven Tower stays where it is, at (-4200,73,-200) (owner rule).** Its move is not planned or prepared; the items below that proposed it are struck. Package F1 (source and config only) put the approved fixes into the generator sources: `programs/source_sync/f1.py`, checked by `tools/world/check_sync.py`. The live plans are `programs/fix_eurazania/PLAN.md` and `programs/laura_v2/PLAN.md`.

> **25/11/2026 (owner, Yasuke): Damargania grown east, Lubelius' capital rebuilt.** `damargania_east`: the wasteland's edge moved
> ~250-350 blocks east along its whole length (land-border edge x -5229..-4837, cap x -4730), forest belt regrown east of it
> (>= 164 blocks wide), Heaven Tower untouched (receipts/damargania_east.json). `lubelius_capital_v2`: the walled Holy Capital round
> the unchanged church precinct, 338 x 209, 137 houses, 1:1 100 %, 0 floating, 137/137 doors (receipts/lubelius_capital_v2.json).
> Both are in the sources (source_sync/damargania_east.py, lubelius_v2.py; check_sync green).

**Result:** 118 receipts: **109 OK, 9 ISSUE**. There are also 4 rule or config findings that do not belong to one receipt (section 3). Eurazania is wrong in four ways:
- The capital is in the wrong place relative to its sacred peak.
- Its northern third is a sand-desert ellipse in a Damargania biome.
- The "sacred peak" is a snow blob.
- The road into the kingdom is not connected to the network.

Every in-world build is still there almost 1:1. Every program-backed build matches at least 97% (Dwargon tiles 81–87% because of the documented anime-look material swaps). None is floating, and no door is blocked.

## How it was checked

- **1:1:** for each receipt I compiled the program behind its biggest jobs (`tools/forge/program.py`, matched by job label, file stem or receipt `programs`) and compared it block by block with `read_region mode=blocks` at the job's origin. Score = share of placed non-air cells that match (grass/dirt variants and leaf types count as equal). 98 receipts have a score. The 20 without one are receipts for mod-NBT pastes, tile programs that could not be matched, or pure bookkeeping. For those I checked presence by counting built (non-natural) blocks in their boxes, and all have them.
- **Floating/buried:** I ran a 26-connected ground flood fill over every receipt box (the method of `review/scan.py`). I also checked doors with both sides blocked. The three hits (Laura town, Lubelius, Dwargon throne hall) disappeared when I re-read a taller box: they were caused by the box clipping the build.
- **Biome:** I recorded the surface biome of each box. I surveyed Eurazania (x 300..2400, z 400..2300) and the west (x -6200..-1600, z -2800..600) every 64 x 16 blocks, and compared them with `pack/config/ttl/world/biome.png`.
- **Roads:** I sampled all 27 roads in `roads.json` every 40 blocks for path blocks. For suspicious ends I ran a BFS over path blocks.
- **Canon:**
  - The official world guide, https://www.ten-sura.com/map, both its text and its chapter-4 world map image (`portal-map/world/chapter/4/map.webp`).
  - The GC Novels LN vol. 5 sample: https://gcnovels.jp/reading/slime5.htm.
  - The fandom wiki returns HTTP 402 (the same as in REVIEW.md), so it could not be used.

---

## 1. Eurazania (priority)

### 1.1 What canon says

| Fact | Source |
|---|---|
| 獣王国ユーラザニア: 魔王カリオンが実力至上主義をもって治める獣人中心の国家。**温暖な気候で果実園が多い** ("warm climate, many orchards") | official world guide, https://www.ten-sura.com/map |
| On the official map (chapter 4), Eurazania lies **south-east of the Great Forest of Jura**, **east of Fulbrosia** (天翼国フルブロジア, "寒冷な高山地帯", cold highlands) and **south-west of the Forgotten City of the Dragon**. The river out of Jura forms its northern edge and runs into a bay on its north-east side. Its east and south faces are coast. | same page, map image |
| "獣王国ユーラザニアは、**豊かな国土を持つ列強国**である" (a great power with rich land); most citizens are warriors | LN vol. 5 sample, https://gcnovels.jp/reading/slime5.htm |
| "**城の背後に聳える霊峰**を見上げ" (the sacred peak *towers* right behind the castle); "自然と調和する**素朴な石造りの町並み**" (a simple stone town in harmony with nature); "城だけではなく**その麓に広がる町並み**" (the town spreads at the castle's foot) | same |
| Milim destroys the castle and the town in vol. 5. An intact Laura is therefore right for the early era of this world. The canon_regions label "Laura (Eurazania capital, **rebuilt**)" is the wrong era. | same; `pack/config/ttl/canon_regions.json` |

### 1.2 What is in the world, and what is wrong

| # | Finding | Evidence | Verdict |
|---|---|---|---|
| E1 | **Placement relative to Jura/Tempest is right.** Laura (1500,65,1600) is SE of Tempest (0,0), Jia/Fulbrosia (202,2450) lies to its WSW, the Forgotten Dragon City (2650,800) to its NE, and the bay is on its east side. | `canon_regions.json` landmarks; live survey | OK |
| E2 | **The sacred peak is not behind the castle.** The only high ground is the massif at x 1200..1620, z 850..1060 (crest y 215–235). It is about 600 blocks north of the palace. With `view-distance=8` (128 blocks) it is never visible from Laura. The palace stands on a 4–6 block podium on flat ground at y 64. The receipt admits this ("only visible at high render distance / on BlueMap"). Canon has the peak *towering* behind the castle and the town at the castle's foot. | heightmap x 1150..1650, z 840..1400; `server.properties` view-distance=8; `receipts/laura.json` interpretation | ~~ISSUE (main)~~ **FIXED 25/11/2026 (laura_v2)**: palace re-placed at origin (1287,130,1060) on the massif's flank, deck y 140, rear terrace cut into the slope with 3 masonry tiers; summit (1268,235,996) 96 blocks behind the rear terrace and 94 higher (inside view-distance 8); town at its foot (gate stairs -> plaza y 85 -> streets down to eurazania_road); 1:1 live capture vs the plan 100.00 % of 411,513 cells, palace solid 100 % of 96,683, 0 floating, 56/56 doors reached by the walk test. `receipts/laura_v2.json` **laura_v3 (25/11/2026, owner's anime screenshot):** the massif's south face reshaped into needle spires (to y 291) with a central cleft and a 139-block waterfall; the palace rebuilt at the cliff foot (ground y 68, terraces to y 108, hall y 129) with the spires rising straight behind it (receipts/laura_v3.json). |
| E3 | **The north of the kingdom is a sand desert.** A geometric ellipse of `tensura:barren_land` covers x 460..1180, z 910..1330 (about 240,000 m², 97% sand surface, mean y 72). It is the pale oval on BlueMap. `barren_land` is the Damargania biome (region V = barren_land 6). It contradicts "warm, orchards, rich land", and the owner rule that Damargania is only the far-west lobe. Echo Ash Kiln (1075,71,1179) was placed there because of it. | survey: 235 samples barren_land, all inside region B; live = `biome.png` raster exactly | ~~ISSUE~~ **FIXED 24/11/2026 (fix_eurazania)**: 16,756 quarts painted to F1's savanna / savanna_plateau / warped-edge plains (0 mismatches vs `biome.png`; 35 quarts round the protected shaded_cistern_r2 stay barren); sand left 0.01 % outside exclusions (234,437 → 1,838 columns, the rest at water / builds), 9.9 % coarse dirt, 457 acacia/oak trees, 4 orchards. `receipts/fix_eurazania.json` |
| E4 | **Biomes do not follow the region's own palette.** Region B asks for sparse_jungle 3, savanna 3, jungle 2, plains 1, bamboo 1, savanna_plateau 1. Live inside B: plains 42%, sparse_jungle 20%, jungle 16%, barren_land 15%, swamp 4%, snowy_slopes 1%, **savanna 0%**, savanna_plateau 0%, bamboo 0%. | 1,525 survey samples inside B (`canon_map.txt`) | ~~ISSUE~~ **FIXED 24/11/2026 (F1 + fix_eurazania)**: the live biomes now equal F1's `biome.png` (check_sync "F1 E4: region B follows its palette" ok; live sampled 3,000 points in x 420..1680 z 868..2292: 92.3 % exact, 93.4 % within the 4-block fuzz, the misses are pre-existing coast pixels). `receipts/fix_eurazania.json` |
| E5 | **Straight-edged biome blocks.** A jungle rectangle at x 716..1068, z 1360..2256 has dead-straight N–S edges 900 blocks long. The plains around Laura are round ovals. It looks generated, not natural. | survey + BlueMap lowres tiles | ~~ISSUE (cosmetic)~~ **FIXED 24/11/2026 (fix_eurazania)**: 22,286 quarts painted to F1's warped jungle field + ecotone (longest straight N-S edge ≤ 96 blocks, check_sync E5 ok; 0 mismatches live); 206 mega jungle trees felled in the new savanna, 121 acacias planted; ground flood fill 0 floating after cleanup. `receipts/fix_eurazania.json` |
| E6 | **The sacred peak is a snow blob.** The massif crest is `snowy_slopes` (white patch x 1280..1620, z 850..990 on BlueMap). Region B's peak palette is stony_peaks/windswept_savanna (`replace_peaks: true`). A snow cap reads as cold, which is wrong for warm Eurazania. | survey; `canon_regions.json` B.peaks | ~~ISSUE~~ **FIXED 24/11/2026 (fix_eurazania)**: 3,635 massif quarts painted (stony_peaks 833, windswept_savanna 281, ...; 0 mismatches); 12,969 snow columns cleared (snow blocks replaced in place by stone above y 200, grass/dirt below), 0 snow / powder snow left at the surface. `receipts/fix_eurazania.json` |
| E7 | **Scale.** The capital of a great power has 15 small houses, 5 fields and 2 orchards in a 184 x 210 box. Englassia's district alone is 190 x 160. | `receipts/laura.json` boxes | ~~ISSUE (part of the E2 rebuild)~~ **FIXED 25/11/2026 (laura_v2)**: capital town x 1233..1401, z 1150..1426 (~170 x 280): 46 stone houses (22 Towns and Towers Mediterranean, 12 Iberian with stone roofs, 12 of our kit), market plaza with the Iberian meeting point + 4 stalls, warriors' hall + 30 x 20 training yard, 9 Tensura dwarf-village farm plots, 2 orchards, gate road; the old town stays as `laura_farm_village` (EXTRA). Every structure >= 98.86 % vs its template (the difference: lanterns now on chains). `receipts/laura_v2.json`, `receipts/laura_farm_village.json` |
| E8 | **The road is disconnected.** `eurazania_road` (500,600)→(1500,1500) is present along its whole length (35/35 samples have path blocks). Its start at (500,600) (treyni_shrine) does not link to any road: a BFS over path blocks stops about 130–145 blocks short of `treyni_marsh_trail` at (540,470). Players coming from Tempest have no visible route into Eurazania. | `roads.json`; BFS over a heightmap of x 420..700, z 380..700 | ~~ISSUE~~ **FIXED 24/11/2026 (fix_eurazania)**: trail `treyni_eurazania_link` built (job j20261124-224435-391, 442 path cells, 147 blocks, junction sign at (560,70,477)); BFS over path cells from (540,470) reaches (500,600), (516,612) and (1500,1500); 17/17 samples every 8 blocks on the trail are path. `receipts/fix_eurazania.json` |
| E9 | **The Laura build itself is sound.** The palace matches 99.9%, the town 99.4%, both cottages 100%. No floating build parts (the 118 flagged cells were a box-clip artefact). 15 doors, none blocked. The gate faces the town. The lava pool at (1517,1577) is sealed under the podium. | program compare (jobs j20261124-001741-1, -002047-5, -002118-7, -002120-9) | OK; **25/11/2026**: the palace moved (laura_v2). At the old site only the palace job's cells went back to its undo snapshot (town cells kept), the lava pool (1517,1577) is water (72 cells), 0 lava in the pool box, farm village 1:1 100 % of 97,443 |
| E10 | **Hamlets: in-world OK.** North (1478,64,1412): 97.7% (11 spruce stairs and 6 hay blocks replaced by ground), sparse_jungle, on the road, path link present. West (1290,66,1610): 100%, plains, lane and bridge to Laura's ring path. Mossy cobble and hay thatch fits a rural beastfolk style. | program compare, scan | OK |
| E11 | **Echo Ash Kiln: in-world OK** (100%, 0 floating, trail 158 blocks to the road). Only its host biome is wrong (E3). | receipt + compare | ~~ISSUE via E3~~ **FIXED with E3**: host biome now minecraft:savanna; its box and trail untouched. |
| E12 | **Borders.** Region B (x ≈ 430..1650 plus the bay's north shore to x 2200, z 650..2130) borders Jura in the west, the Siss marsh in the north, Fulbrosia in the SW and Milim in the NE. That matches the map. Small deviation: on the official map the river out of Jura forms Eurazania's northern edge and ends at the bay's NW corner. Ours (the Ameld mouth at (2161,1205)) ends about 550 blocks further east, inside Milim's land. | `canon_map.txt`, `roads.json`, map image | Note only (moving a river is L and not worth it) |
| E13 | **Config.** `canon_regions.json`: the Laura label says "rebuilt" (wrong era). `J.zones.centre` is [1720,900], which would centre Jura's ancient-forest core and dark-forest band on Eurazania's coast if regenerated (the live biomes round Tempest are correct). None of the Eurazania fixes below exist in the rasters yet. **F1 (24/11): fixed in the sources** (`programs/source_sync/f1.py`). | file | ISSUE (S), source fixed |

### 1.3 Fix plan for Eurazania

Order: E-A (biomes) can run in parallel with E-B (Laura). E-C is independent. Record the old biomes per 4x4 quart, as lore_west did (`programs/lore_west/biomes_old_quarts.json`), because bridge `undo` does not restore biomes.

**E-A. Rebiome and resurface (M–L)**
1. **Barren ellipse → savanna farmland.** Area: the `tensura:barren_land` columns in x 460..1180, z 900..1340.
   - Turn sand into grass_block with 3 dirt below (the lore_west pass-1 method). Leave about 10% as coarse-dirt patches.
   - Biome: `minecraft:savanna` (y < 90) and `minecraft:savanna_plateau` (y ≥ 90). Blend into the plains with 50-block domain-warped edges.
   - Trees: acacia 60% / oak 40% in clumps, about 2 trunks per 1000 m², plus 3–4 fenced fruit orchards (oak/azalea leaves) along `eurazania_road`.
   - Exclusions: Echo Ash Kiln box + 3, roads (half-width + 4), dirt_path + 3, water.
2. **Snow cap → bare sacred rock.** Area: `snowy_slopes` x 1280..1620, z 850..990.
   - Biome: `minecraft:stony_peaks` at y ≥ 200 and `minecraft:windswept_savanna` below.
   - Remove surface `snow`, `snow_block` and `powder_snow` (to stone/gravel/grass by depth).
3. **Break the jungle rectangle.** Warp its west and east edges (x≈716 and x≈1068, z 1360..2256) by ±50 blocks. Add a 64-wide ecotone of sparse_jungle and savanna. Change the northern half of the rectangle (z < 1800) to sparse_jungle, so savanna and sparse_jungle become the main tones as the palette asks.
4. Afterwards, sync `biome.png` and `canon_regions.json` (handoff item 2). Otherwise a regeneration brings the desert back.

**E-B. Move the palace to the foot of the sacred peak (L).** This is the canon fix: castle on the mountain's flank, peak towering behind, simple stone town at its foot. Measured terrain:

| Point | XYZ | Note |
|---|---|---|
| Sacred summit | (1268, 235, 996) | second crest (1296, 233, 954) |
| New palace footprint (97 x 110, gate south) | x 1287..1383, z 1060..1170 | slope y ≈165 (rear) → 120 (front); cut the rear terrace into the slope, podium only at the front |
| New gate / front stair | ≈ (1335, 140, 1170) | the summit is about 115 blocks NNW and ~95 higher, so it is visible within view-distance 8 |
| Town terraces ("at its foot") | x 1230..1440, z 1170..1300 | terrain y 120 → 75. The source-lake stream is at about (1438,1200) and (1414,1272), so bridges are needed |
| Fields and orchards | x 1200..1460, z 1300..1450 | plains y 66–80 |

Steps:
1. Re-apply `programs/laura/palace.json` at the new origin with a new terrain-fit podium. Take the roof fix from `review_fixes.json` into the program first.
2. Build the town with the same stone-house kit, but at capital scale: 40–60 houses, a plaza at the stair foot, a great hall court, and the two flanking orchards.
3. `eurazania_road` already runs (1276,1208)→(1342,1275)→(1402,1355). Make that stretch the main street and add a ~30-block spur up to the gate.
4. Old site: undo only the palace (job j20261124-001741-1, plus any later review/roof jobs in its box, newest first).
   - **The undo brings back the lava pool at (1517,1577). Turn it into water at once**, as the review did for the other pools.
   - Keep the 15 houses, fields, orchards and cottages as an unnamed EXTRA farm village (it fits "rich farmland"). The west hamlet's lane keeps its destination.
5. Update the Laura landmark in `canon_regions.json` to about (1335,1110), label "Laura (Eurazania capital)", and update the receipt, `LOCATIONS.md` and the BlueMap marker.
6. Walk test (road → gate → hall) and run the scan again.

*Alternative (not advised):* keep the palace and raise a fake peak north of it at z 1380..1480. This breaks the handover's "no fake peak" rule and would sit between Laura and the north hamlet. It is also L effort.

**E-C. Connect the road (S).** Build a 3-wide terrain-following trail (dirt_path/coarse_dirt/gravel, cobblestone-slab half steps) from `treyni_marsh_trail` at (540,470) to the `eurazania_road` start at (500,600), about 135 blocks. Add a junction sign. Add it to `roads.json`.

**E-D. Config (S).** Change the Laura label (drop "rebuilt"), set `J.zones.centre` to [0,0], and add the B palette fixes to the generator inputs.

---

## 2. Leftover barren patch near Lubelius → forest (owner request; spec for the fix agent)

> **FIXED 24/11/2026 (fix_eurazania, `receipts/fix_eurazania.json`):** 2,676 quarts painted to F1's forest (1,724) / plains (952) plus 9 live desert_of_death leftover quarts; 0 mismatches vs `biome.png`, 12 wasteland columns left in x -3660..-3515 z -470..75 (fuzz). Sand 28,964 → 1,107 columns (0.0 % outside exclusions: 837 in/around the Mirror Catchment box, 133 at water, 101 at the Coleus edge, 36 on build cells), 4,245 grass/fern tufts, 98 oak/birch trees (60/38), none in the Mirror Catchment clearing; sampled flood fill 0 floating.

Owner (via coordinator): turn the leftover barren patch near Lubelius (left by lore_west pass 2) into forest that matches the surrounding forest belt. All values below were measured in the live world: heightmap x -3800..-3440, z -520..80, terrain and world surface.

**Exact area.** 42,218 columns of `tensura:barren_land` / `tensura:desert_of_death`. The main body is x **-3655..-3519**, z **-465..+70**. X-extent per row:

| z | x from | x to | | z | x from | x to |
|---|---|---|---|---|---|---|
| -464 | -3654 | -3654 | | -144 | -3651 | -3545 |
| -424 | -3644 | -3597 | | -104 | -3652 | -3561 |
| -384 | -3640 | -3547 | | -64 | -3629 | -3576 |
| -344 | -3649 | -3534 | | -24 | -3651 | -3609 |
| -304 | -3650 | -3520 | | 16 | -3652 | -3616 |
| -264 | -3641 | -3520 | | 56 | -3651 | -3640 |
| -224 | -3639* | -3525 | | | | |
| -184 | -3639 | -3535 | | | | |

\* A few stray cells reach x -3800 at z ≈ -224, beside the protected `pitch_orchard_r2_terraces` box. Leave them.

Easiest selector: every column in x -3660..-3515, z -470..75 whose biome is barren_land or desert_of_death. The coordinator's x -3720..-3570 is slightly too far west: the patch actually lies at x -3655..-3519.

**Current surface:** sand 29,390, grass_block 10,831, dirt_path 636, coarse_dirt 264, stone 254, cobblestone_slab 209, dead bushes about 270.

**Surroundings (the belt to match):**

| Side | Biomes | Trees |
|---|---|---|
| West, x -3760..-3660 (Lubelius side) | plains 61%, forest 20%, meadow 18% | Leaves by column: oak 653, birch 523, palm 39. Trunk columns: oak 29, birch 24, palm 4. In the forest biome: about 7% canopy, about 3.2 trunk columns per 1000 m². Small trees in clusters (lore_west pass 1 planted ~2,000 small oak/birch/spruce trees). |
| East, x -3515..-3445 | plains 83%, desert 17% (Coleus belt) | Very sparse oak (5 trunks) |
| North, z -520..-470 | desert 65%, plains 35% | — |

**Recipe:**
- **Ground:** sand to grass_block with 3 dirt below (pass-1 method). Remove dead bushes. Add short grass/fern tufts on about 15% of columns.
- **Biome:**
  - `minecraft:forest` for x < -3570.
  - `minecraft:plains` for x -3570..-3515, as an ecotone toward the Coleus belt.
  - 30–50-block domain-warped edges.
- **Trees:**
  - Species: oak 55% / birch 45%, small (5–7 high), in clusters.
  - Forest part: about 3 trunks per 1000 m² (about one tree per 18 x 18 blocks on average, denser inside clusters).
  - Plains strip: about 1 tree per 1000 m².
  - Every trunk rooted to its own ground. No palms (the 4 nearby are worldgen strays).
- **Exclusions:**
  - `western_desert_caravan` (crosses at z ≈ -296, x -3700..-3480): half-width + 4.
  - dirt_path cells + 3, water.
  - **Mirror Catchment** adventure (-3563,70,-357): keep a 40-block open clearing (plains/meadow, no trees). It has an `open_dry` habitat contract and a 34-block trail.
  - Protected boxes + 4: `mud_lantern_r2_posts` (-3513..-3494, -252..-226) and `pitch_orchard_r2_terraces` (-3798..-3778, -252..-224).
- Save the old biome per 4x4 quart, then add the change to `source_sync`.
- Effort: **M**.

---

## 3. Owner rules and world-wide checks

| Rule / check | Result | Evidence | Fix | Effort |
|---|---|---|---|---|
| Every anchor has a build | ~~**ISSUE**: 51 of 57 map anchors are built. Six are SKIPPED: El Dorado volcano (-4450,206,3390), Treyni's grove (320,72,470), Spirit Gate (-285,70,350), Hinata's ambush (-420,72,-80), Life 2 arrival (0,71,-1000), the Outcast (0,70,52).~~ **FIXED 25/11/2026 (F4, `programs/f4_anchors`)**: 57 of 57 built, 0 SKIPPED in `LOCATIONS.md`. Each is small, inert and era-safe (after ep. 10), one bridge job each (+ an orphan-leaf cleanup job at the Outcast and Treyni), live capture vs plan **100.00 %** with tools/verify_build.py's compare, 0 floating build cells, 0 natural blocks left floating, walk points reached, forest-ring canopy unchanged: volcano: basalt/tuff cairn + lantern post + south bench at the end of `el_dorado_volcanic_way` (-4454,204,3389), no lava/smoke, 71 cells; Treyni's grove: dryad oak with flowering-azalea crown in a moss clearing ringed by azaleas (320,72,470), 989 cells, canopy 8..20 ring 76.2 % before = after; Spirit Gate: inert moss-grown stone arch, no portal/label, spur `spirit_gate_spur` to southern_royal_road (-286,70,350), 651 cells; Hinata pin: unlabeled glade with a standing stone and fallen log, no scorch/event (-419,70,-80), 366 cells; Life 2 arrival: waystone with lantern and sign beside the cart track, spawn column untouched (-7,71,-996), 27 cells; the Outcast: roadside rest shelter (lantern on a chain) + `tempest_south_footpath` village (0,36) -> treyni_marsh_trail head (0,107) (4,70,52), 530 cells. Sources synced (`programs/source_sync/f4.py`: 2 trails, exclude site bit over the 6 boxes, Laura landmark 1335,1115); `check_sync.py` 113 ok incl. the F4 checks; BlueMap markers added. `receipts/f4_*.json` | `LOCATIONS.md` statuses; nearest build to Treyni's grove is 220 blocks away, to the volcano 353 | Give each a small, inert, era-safe build: volcano crater-rim cairn with a viewpoint at the end of `el_dorado_volcanic_way`; a dryad ring of flowering azalea at Treyni's grove; a moss-grown stone arch at the Spirit Gate (no portal); a roadside shelter at the Outcast pin; a waystone at the Life 2 arrival. Leave the Hinata pin as scenery with a broken cart. Or have the owner confirm that the skips stand. | S each |
| Rimuru's town is ringed by forest | OK | Canopy 3% at r0–60 (village), 20% at r60–120, 55–65% at r120–360, 72–76% beyond. Biomes at r90–300: dark_forest 941, ancient_forest 747, plains 93. The WSW sector is only 28% (lake and southern road). | — | — |
| dwarf_arena only inside Dwargon | In-world OK. **Worldgen ISSUE.** | The arena is under the Dwargon city floor (y120–146). The old anchor (1100,-980) is untouched (stone/dirt/meadow only). But `tensura:villages/dwarf_village`, whose pool contains `dwarf_village/building/dwarf_arena`, still generates: `/locate` found (7744,-5136) and (5344,6336), outside the designed continent. There is no structure_set override in `pack/`. Natural goblin villages also generate, the nearest at (-896,256) in Jura. | Datapack override that empties the structure_set holding `tensura:villages/dwarf_village` (look up its id in the jar; do not guess). Decide the same for goblin/orc/lizardmen villages. | S |
| The tunnel | OK | 19 samples along the bore (-790,838)→(-1095,1143): floor y73–74 on path/gravel/cobble slab, roofed from t48 to t384, open cuts at both portals, no water. `southern_tunnel` jobs match 100%. | — | — |
| Lubelius is green | OK, but see section 2 | Within 350 blocks: plains 148, forest 46, meadow 27, desert 88 (the Coleus belt starts about 100 blocks east, x ≥ -3640, backed by the OVA notice); surface grass 208 vs sand 71. Program match 100%. | Section 2 | M |
| Damargania only the far-west lobe | ~~ISSUE (3 places)~~ **(a) and (c) FIXED 24/11/2026 (fix_eurazania); (b) accepted (owner rule)** | The lobe is right: barren from the coast to x ≈ -5240, edge x -5113..-5530 (**25/11/2026 damargania_east, owner request: grown ~250-350 east, edge x -5229..-4837, cap -4730, forest belt regrown east of it**). But: (a) the leftover V strip near Lubelius (section 2); (b) Heaven Tower (-4200,73,-200), Dagruel's seat, stands in plains/forest about 900 blocks east of the lobe: **accepted, the tower stays (owner rule)**; (c) Damargania's `barren_land` covers 240,000 m² of Eurazania (E3). | (a) section 2. (b) None: Heaven Tower stays where it is (owner rule, 24/11); no move is planned or prepared. F1 only dropped "Damargania" from its `canon_regions.json` label ("Heaven Tower (Dagruel's seat)"); its `canon_map.txt` cell stays Lubelius (L), as lore_west retagged it. (c) E-A. | M / – / M–L |
| Sainte-Malukshure is a harbour | OK | The harbour at (-2427,64,1651) is on the beach (match 99.4–100%). The old inland post (112,64,1980) has no name sign (6 block entities, no signs), but its receipt title still says "Sainte Malukshure - roadside trading post". | Retitle the receipt | S |
| Bridge job log | ISSUE (tooling) | 2,743 of 3,662 job records are stuck at phase "place", progress 0.3, changed 0: all lore_west tiles, 118 undos and the 9 rimuru_lamp chains. The world shows them applied (lamp chains 100%, the lobe and Lubelius as described). The records were not finalised, probably because of a restart. | Have the bridge finalise or reconcile job records on load. Until then, do not trust `list_jobs` phases. | S |

### Roads (27 in `roads.json`)

All 27 are present in the world: path blocks found at every 40-block sample, except where noted.

| Road | Note |
|---|---|
| `eurazania_road` | Present end to end; connected at its start since 24/11/2026 by `treyni_eurazania_link` (E8 FIXED, fix_eurazania). |
| `southern_royal_road` | 7 samples on the old mountain-pass line are grass. This is expected: the road now runs through the tunnel, and `roads.json` still has the old line (handoff item 2, source sync). |
| `canaat_high_pass` | 2 samples near the peak are snow_block (known, REVIEW.md). |
| `sacred_mountain_trail` | 2 samples at x -4236..-4276 are grass on the cliff. The real route climbs the pilgrims' stair tower (receipt walk test, 136 + 293 steps). OK. |
| `siss_landing_trail`, `ameld_mouth_trail` | OK (trails_siss_ameld). |

### Config and sources (not builds, but they will undo fixes)

- **Rasters out of sync.** `biome.png`, `roads.json` and `canon_regions.json` still hold the pre-lore_west and pre-tunnel layout (handoff item 2). Every fix in this file must also go into the rasters, or a regeneration reverts it.
- **`canon_regions.json` errors:**
  - The Laura label says "rebuilt".
  - `J.zones.centre` is [1720,900].
  - Region B's palette is not reflected in the raster (savanna 0%).
  - ~~The `canon_map.txt` cell under Heaven Tower is Lubelius (L), not Damargania (V).~~ Not an error: Heaven Tower stays in Lubelius' land (owner rule); F1 fixed the label instead.

---

## 4. Top fixes, in order

1. **DONE 25/11/2026 (laura_v2; redone as laura_v3 the same day: the palace at the foot of the needle cliffs, waterfall cleft, straight road, receipts/laura_v3.json)** — **E-B: rebuild Laura's palace on the flank of the sacred massif** (≈1335,140,1110; summit 1268,235,996), with a capital-scale stone town at its foot. Keep the old town as a farm village, and turn the lava pool at (1517,1577) into water after the undo. **L**
2. **DONE 24/11/2026 (fix_eurazania)** — **E-A: rebiome Eurazania.**
   - Sand/barren ellipse (x 460..1180, z 900..1340) → grass + savanna/savanna_plateau with acacia and oak orchards.
   - Snow cap → stony_peaks/windswept_savanna.
   - Warp the jungle rectangle's straight edges.

   **M–L**
3. **DONE 24/11/2026 (fix_eurazania)** — **Lubelius leftover patch → forest**, per section 2 (x -3655..-3519, z -465..70; oak/birch 55:45, about 3 trunks per 1000 m²; clearing round Mirror Catchment). **M**
4. ~~Heaven Tower into the Damargania lobe~~: **rejected by the owner, Heaven Tower stays where it is (owner rule).** Nothing to do.
5. **DONE 24/11/2026 (fix_eurazania)** — **E-C: trail (540,470)→(500,600)** so `eurazania_road` joins the network. **S**

Then:
- Switch off natural `dwarf_village` worldgen (S).
- Give the 6 skipped anchors their builds, or get the owner's sign-off (S each).
- Retitle the old Sainte post (S).
- Fix the canon_regions labels and the Jura zone centre (S).
- Fix bridge job-record finalisation (S).
- Make the cosmetic rebiomes at Clayman's castle, El Dorado and the Great Holy Mountain summit (S).

---

## 5. Every build (118 receipts)

Columns: receipt · region (from `canon_map.txt` at the build) · status · problem or note · evidence (XYZ, 1:1 score = lowest match of the checked jobs, floating build cells, doors, surface biome) · proposed fix · effort · canon source (from the receipt; adventures and EXTRAs make no canon claim).

| Build | Region | Status | Problem / note | Evidence | Fix | Effort | Canon source |
|---|---|---|---|---|---|---|---|
| adv_bell_slate_crevice | Milim | OK |  | (3259,62,-29); match min 100.0% (451 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_breaker_steps | Jura | OK |  | (-193,64,1331); match min 98.5% (69 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_brine_furnace | Falmuth | OK |  | (-1949,66,-1021); match min 100.0% (28 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_broken_cable_platform | Falmuth | OK |  | (-2061,65,-1134); presence: built blocks found; floating built 0; biome plains | - | - | original project adventure |
| adv_cairn_of_crosswinds | Fulbrosia | OK |  | (343,69,2151); match min 100.0% (225 blocks, 2 jobs); floating built 0; biome windswept_hills | - | - | original project adventure |
| adv_caravan_parley_yard | Englassia | OK |  | (-3347,68,-609); match min 100.0% (9 blocks, 2 jobs); floating built 0; biome desert | - | - | original project adventure |
| adv_echo_ash_kiln | Eurazania | ISSUE | Build is fine, but its host biome is a 720x390 tensura:barren_land sand ellipse in fertile Eurazania | (1075,71,1179); match min 100.0% (265 blocks, 2 jobs); floating built 0; biome barren_land | Rebiome the ellipse to savanna and plains, turn sand into grass; the kiln stays (warm_dry fits savanna) | M | original project adventure |
| adv_empty_posting_house | Blumund | OK |  | (-2011,70,-695); match min 100.0% (16 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_hail_granary | Ice | OK |  | (-2461,79,-3755); match min 100.0% (214 blocks, 2 jobs); floating built 0; biome snowy_plains | - | - | original project adventure |
| adv_lantern_coast_station | Sarion | OK |  | (-441,63,1285); match min 100.0% (20 blocks, 1 jobs); floating built 0; biome old_growth_birch_forest | - | - | original project adventure |
| adv_mirror_catchment | Damargania | OK | Sits inside the Lubelius leftover patch; keep a 40-block open clearing when it is forested | (-3563,70,-357); match min 100.0% (72 blocks, 2 jobs); floating built 0; biome desert_of_death | - | - | original project adventure |
| adv_missing_bread_cellar | El Dorado | OK |  | (-4459,68,3037); match min 100.0% (28 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_night_ferry_signal | Jura | OK |  | (-665,63,-681); match min 100.0% (425 blocks, 2 jobs); floating built 0; biome forest | - | - | original project adventure |
| adv_oxbow_ferry_barn | El Dorado | OK |  | (-4023,72,3249); match min 100.0% (26 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_pressed_leaf_shelter | Sarion | OK |  | (-669,63,1493); match min 100.0% (35 blocks, 2 jobs); floating built 0; biome old_growth_birch_forest | - | - | original project adventure |
| adv_quartz_adit | Milim | OK |  | (3659,64,241); match min 100.0% (1046 blocks, 2 jobs); floating built 0; biome wooded_badlands | - | - | original project adventure |
| adv_reedpipe_house | Englassia | OK |  | (-3235,76,-3); match min 100.0% (94 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_rooffall_quarry | Fulbrosia | OK |  | (351,64,2741); match min 100.0% (242 blocks, 2 jobs); floating built 0; biome windswept_hills | - | - | original project adventure |
| adv_root_culvert | Sarion | OK |  | (-1305,74,1811); match min 100.0% (42 blocks, 2 jobs); floating built 0; biome old_growth_birch_forest | - | - | original project adventure |
| adv_sailmakers_loft | Jura | OK |  | (-873,66,-677); match min 99.7% (402 blocks, 2 jobs); floating built 0; biome forest | - | - | original project adventure |
| adv_sandglass_foundry | Damargania | OK |  | (-3549,70,-561); match min 100.0% (82 blocks, 2 jobs); floating built 0; biome desert | - | - | original project adventure |
| adv_seam_market_court | Jistav | OK |  | (3129,69,-925); match min 100.0% (16 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_shutters_watch | Fulbrosia | OK |  | (483,64,2395); match min 100.0% (355 blocks, 2 jobs); floating built 0; biome windswept_hills | - | - | original project adventure |
| adv_silt_gate_chamber | Englassia | OK |  | (-3185,76,-707); match min 100.0% (170 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_six_waymark_walk | Jura | OK |  | (-757,70,823); match min 100.0% (44 blocks, 2 jobs); floating built 0; biome forest | - | - | original project adventure |
| adv_split_oak_nursery | Jura | OK |  | (-727,66,-445); match min 100.0% (36 blocks, 2 jobs); floating built 0; biome forest | - | - | original project adventure |
| adv_three_weights_yard | Milim | OK |  | (2987,70,-33); match min 100.0% (21 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_tide_mark_cellar | Jura | OK |  | (-103,63,1477); match min 100.0% (71 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_trembling_bridge_house | Sarion | OK |  | (-1085,68,1577); match min 100.0% (196 blocks, 2 jobs); floating built 0; biome old_growth_birch_forest | - | - | original project adventure |
| adv_under_ice_cache | Ice | OK |  | (-2003,63,-3309); match min 100.0% (445 blocks, 2 jobs); floating built 0; biome snowy_plains | - | - | original project adventure |
| adv_warm_stone_bath | Eurazania | OK |  | (637,70,893); match min 100.0% (353 blocks, 1 jobs); floating built 0; biome plains | - | - | original project adventure |
| adv_white_chalk_toll | Eurazania | OK |  | (747,78,741); match min 100.0% (14 blocks, 2 jobs); floating built 0; biome plains | - | - | original project adventure |
| ameld_mouth | sea/coast | OK |  | (2160,62,1202); match min 100.0% (33 blocks, 1 jobs); floating built 0; biome forest | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| ameld_source | Dwargon | OK |  | (200,76,-1241); match min 100.0% (39 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| amrita | Jistav | OK |  | (3128,41,-598); match min 100.0% (9679 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no86 https://gcnovels.jp/ |
| ballachia | Englassia | OK |  | (-2455,72,-460); match min 100.0% (4263 blocks, 2 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no69 https://www.ten-sura.com/map |
| blumund | Blumund | OK |  | (-1451,41,-576); match min 99.8% (11012 blocks, 5 jobs); floating built 0; doors 23, blocked 0; biome plains | - | - | https://www.ten-sura.com/map https://www.ten-sura.com/anime/tensura/story/no7 |
| blumund_road | Blumund | OK |  | (-1340,63,-520); match min 100.0% (34 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| clayman_castle | Jistav | ISSUE | Cosmetic: plains around the castle; the Jistav palette is dark_forest/taiga/miasmic_plains and canon has fog around the castle | (3128,70,-596); match min 99.9% (31190 blocks, 3 jobs); floating built 0; biome plains | Rebiome r~150 to dark_forest + tensura:miasmic_plains | S | https://www.ten-sura.com/anime/tensura/story/no48 https://www.ten-sura.com/anime/tensura/story/no28 |
| cleanup_region_east_south | Eurazania | OK | Bookkeeping receipt (tree cleanup) | n/a | - | - |  |
| coleus | Damargania | OK |  | (-3520,69,-860); match min 99.4% (6195 blocks, 3 jobs); floating built 0; biome desert | - | - | https://www.ten-sura.com/news/anime/tensura/news/post/8574 |
| dragon_wayside_shrine | Milim | OK |  | (2211,69,809); match min 100.0% (343 blocks, 1 jobs); floating built 0; biome plains | - | - |  |
| dragons_nest | Dwargon | OK |  | (593,270,-1916); match min 98.8% (2205 blocks, 2 jobs); floating built 0; biome stony_peaks | - | - | https://www.ten-sura.com/map |
| dwarf_village | Dwargon | OK |  | (989,70,-1053); match min 100.0% (8147 blocks, 4 jobs); floating built 0; doors 23, blocked 0; biome meadow | - | - | https://www.ten-sura.com/anime/tensura/story/no4 |
| dwargo | Dwargon | OK | Tile match 81-87% only because of the documented anime-look material swaps (stone_bricks -> quartz_bricks/calcite) | (795,120,-1425); match min 81.1% (264017 blocks, 6 jobs); floating built 0; biome snowy_slopes | - | - | https://www.ten-sura.com/anime/tensura/story/no4 https://www.ten-sura.com/anime/tensura/story/no5 |
| dwargon | Dwargon | OK |  | (795,120,-1425); match min 100.0% (12884 blocks, 5 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no4 https://www.ten-sura.com/anime/tensura/story/no5 |
| dwargon_throne | Dwargon | OK | Same as dwargo (shared Dwargon tiles); floating flag was a box-clip false positive | (795,120,-1425); match min 81.1% (264017 blocks, 6 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no4 https://www.ten-sura.com/anime/tensura/story/no5 |
| dwarven_arena | Dwargon | OK | Inside Dwargon under the city floor (y120-146); old anchor (1100,-980) is empty (stone/dirt/meadow only) | (795,120,-1425); match min 81.1% (264017 blocks, 6 jobs); floating built 0; biome snowy_slopes | - | - | https://www.ten-sura.com/anime/tensura/story/no4 https://www.ten-sura.com/anime/tensura/story/no5 |
| dwarven_arena_old_anchor | - | OK | Empty, as intended | n/a; floating built 0; biome meadow | - | - |  |
| eastern_border_fort | Jistav | OK |  | (3105,70,-1025); match min 99.8% (2710 blocks, 2 jobs); floating built 0; doors 1, blocked 0; biome plains | - | - |  |
| el_dorado | El Dorado | ISSUE | Cosmetic: plains; the El Dorado palette is jungle/savanna/wooded_badlands | (-4940,71,3164); match min 100.0% (255 blocks, 1 jobs); floating built 0; biome plains | Rebiome the court surroundings to savanna/sparse_jungle | S | https://www.ten-sura.com/anime/tensura/intro/3rd https://www.ten-sura.com/anime/tensura/story/no8 |
| elmine | Sarion | SUPERSEDED 25/11/2026 (elmine_world_tree) | The r24 precinct lies under / was cleared for the Divine Tree terraces; its 4 pavilions are re-placed as kit | (-1470,76,1600); was match min 100.0% (10261 blocks, 2 jobs) | - | - | https://www.ten-sura.com/map |
| elmine_world_tree | Sarion | OK | Divine Tree capital after the owner's anime screenshot: trunk (-1478,1618) 42 wide at the flare / 35 at y 118, canopy y 172..242 (138 x 134), 4 rock terraces y 85/95/104/112, 13 draping roots, 16 buildings (10 Towns and Towers birch/Japanese houses with teal roofs + 3 old Elmine pavilions + 3 more T&T on T2), shrine in the trunk foot, lake + bridge in front, 3 paths (hub, ulgracia_south_road, Sainte trail); our interpretation of scale and layout | (-1478,113,1618); match min 100.0% (642657 cells, 29 jobs; 16 buildings 100.0%); floating built 0 (wide before/after flood fill); doors 16, blocked 0; walk BFS from the hub reaches shrine + every door; block light >= 1 on every spawnable floor under the canopy; biome plains | - | - | https://tensura.fandom.com/wiki/Sorcerous_Dynasty_of_Sarion (via search; 402), owner reference image |
| englassia | Englassia | OK |  | (-2900,76,-550); match min 100.0% (45872 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no20 https://www.ten-sura.com/anime/tensura/story/no21 |
| englassia_road | Englassia | OK |  | (-2650,73,-520); match min 99.7% (1924 blocks, 3 jobs); floating built 0; biome forest | - | - | https://www.ten-sura.com/map |
| eurazania_hamlet_north | Eurazania | OK | Depends on the Laura move (it becomes the outskirts on the road) | (1478,64,1412); match min 97.7% (1788 blocks, 2 jobs); floating built 0; doors 4, blocked 0; biome sparse_jungle | - | - | EXTRA, no canon claim |
| eurazania_hamlet_west | Eurazania | OK | Lane ends at Laura's ring path; keep it if the old town stays | (1290,66,1610); match min 100.0% (1714 blocks, 1 jobs); floating built 0; doors 6, blocked 0; biome plains | - | - | EXTRA, no canon claim |
| extra_blumund_border_post | Jura | OK |  | (-1226,65,-479); presence: built blocks found; floating built 0; doors 1, blocked 0; biome plains | - | - | EXTRA, no canon claim |
| extra_blumund_farmstead | Blumund | OK |  | (-1551,64,-698); presence: built blocks found; floating built 0; doors 1, blocked 0; biome plains | - | - | EXTRA, no canon claim |
| extra_forest_shrine | Jura | OK |  | (540,69,475); presence: built blocks found; floating built 0; biome old_growth_spruce_taiga | - | - | EXTRA, no canon claim |
| extra_goblin_hamlet | Jura | OK |  | (-320,72,-140); presence: built blocks found; floating built 0; biome dark_forest | - | - | EXTRA, no canon claim |
| extra_hunters_camp | Jura | OK |  | (346,74,150); presence: built blocks found; floating built 0; biome dark_forest | - | - | EXTRA, no canon claim |
| extra_waystation_dwargon_foothills | Dwargon | OK |  | (609,99,-1264); presence: built blocks found; floating built 0; biome plains | - | - | EXTRA, no canon claim |
| extra_waystation_jura_north | Jura | OK |  | (24,67,-629); presence: built blocks found; floating built 0; biome forest | - | - | EXTRA, no canon claim |
| extra_waystation_midway | Dwargon | OK |  | (365,18,-1129); presence: built blocks found; floating built 0; biome plains | - | - | EXTRA, no canon claim |
| extra_west_belt_hamlet | Raja/S coast | OK |  | (-3128,74,146); match min 100.0% (3129 blocks, 2 jobs); floating built 0; doors 2, blocked 0; biome plains | - | - | EXTRA, no canon claim |
| extra_west_falmuth_watchtower | Falmuth | OK |  | (-2060,65,-1150); match min 100.0% (449 blocks, 2 jobs); floating built 0; biome plains | - | - | EXTRA, no canon claim |
| extra_west_road_inn | Englassia | OK |  | (-3422,68,-656); match min 100.0% (2194 blocks, 2 jobs); floating built 0; biome desert | - | - | EXTRA, no canon claim |
| extra_west_ruined_wizard_tower | Englassia | OK |  | (-2587,72,-611); match min 100.0% (1711 blocks, 2 jobs); floating built 0; doors 1, blocked 0; biome forest | - | - | EXTRA, no canon claim |
| extra_west_wayside_chapel | Englassia | OK |  | (-3098,76,-642); match min 99.1% (613 blocks, 2 jobs); floating built 0; biome forest | - | - | EXTRA, no canon claim |
| filtwood | Ulgracia | OK |  | (-1112,68,2152); match min 98.3% (3778 blocks, 2 jobs); floating built 0; doors 8, blocked 0; biome old_growth_birch_forest | - | - |  |
| forgotten_dragon_city | Milim | OK |  | (2650,69,800); match min 100.0% (10330 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/map https://www.ten-sura.com/anime/tensura/story/no47 |
| frost_palace | Ice | OK |  | (-2736,102,-3955); match min 100.0% (102925 blocks, 2 jobs); floating built 0; biome frozen_peaks | - | - | https://www.ten-sura.com/map https://www.ten-sura.com/anime/tensura/story/no51 |
| ghastone | Englassia | OK |  | (-3200,73,-300); match min 100.0% (5052 blocks, 2 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/map |
| goblin_village | Jura | OK |  | (-531,70,-221); match min 100.0% (2477 blocks, 3 jobs); floating built 0; biome dark_forest | - | - | https://www.ten-sura.com/anime/tensura/story/no2 |
| great_holy_mountain | East Empire | ISSUE | Cosmetic: summit shrine at y243 reports the plains biome | (3368,243,-1366); match min 99.4% (483 blocks, 2 jobs); floating built 0; biome plains | Rebiome the summit to stony_peaks | S | https://www.ten-sura.com/map |
| harpy_perch | Fulbrosia | OK |  | (251,235,2421); match min 100.0% (346 blocks, 1 jobs); floating built 0; biome windswept_hills | - | - |  |
| heaven_tower | Lubelius | OK (owner rule: stays) | Dagruel's Heaven Tower now stands in green plains/forest, ~900 blocks east of the Damargania lobe that lore_west pass 3 made; its "platform on desert" no longer reads; this contradicts the canon_regions label "Heaven Tower (Dagruel, Damargania)" | (-4200,73,-200); match min 100.0% (15866 blocks, 2 jobs); floating built 0; biome plains | None: the owner rejected the move, Heaven Tower stays where it is (owner rule, 24/11). F1 changed only its label (no "Damargania") | - | https://gcnovels.jp/book/1164 https://gcnovels.jp/book/1245 |
| jia | Fulbrosia | OK |  | (202,235,2450); match min 97.3% (8105 blocks, 3 jobs); floating built 0; biome windswept_hills | - | - | https://www.ten-sura.com/map https://gcnovels.jp/reading/slime3.htm |
| jistav_watchpost | Jistav | OK |  | (3424,93,-657); match min 100.0% (831 blocks, 2 jobs); floating built 0; doors 1, blocked 0; biome dark_forest | - | - |  |
| jura_paths | - | OK | Job ids predate the bridge job log; road presence checked per road (see Roads) | 27 roads sampled every 40 blocks (see Roads) | - | - |  |
| jura_tree_rooting_fix | - | OK | Bookkeeping receipt | n/a | - | - |  |
| kaijin_smithy | Dwargon | OK | Same as dwargo | (795,120,-1425); match min 81.1% (264017 blocks, 6 jobs); floating built 0; doors 1, blocked 0; biome snowy_slopes | - | - | https://www.ten-sura.com/anime/tensura/story/no4 https://www.ten-sura.com/anime/tensura/story/no5 |
| khusha | Sarion | OK |  | (-1000,197,948); match min 98.9% (3433 blocks, 3 jobs); floating built 0; biome stony_peaks | - | - | https://www.ten-sura.com/anime/tensura/story/no68 https://www.ten-sura.com/map |
| lake_siss | lake/river | OK | 96.1%: 3 slab cells differ (cobblestone_slab instead of oak_slab where trails_siss_ameld joined) | (1105,60,-218); match min 96.1% (76 blocks, 1 jobs); floating built 0; biome swamp | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| lake_siss_cleanup | lake/river | OK |  | (1293,53,88); match min 100.0% (791 blocks, 1 jobs); floating built 0; biome swamp | - | - |  |
| laura | Eurazania | ~~ISSUE~~ FIXED 25/11/2026 (laura_v2 + laura_farm_village; laura_v3: palace at the cliff foot (1340,108,1180) under needle spires with the waterfall cleft, as in the anime; receipts/laura_v3.json) | Sacred peak ~600 blocks north (view distance 8 = 128 blocks, so invisible); palace on a flat 4-6 block podium, not on a mountainside; set in sparse_jungle near the coast; 15 houses is small for the capital of a great power | (1500,65,1600); match min 99.4% (118124 blocks, 4 jobs); floating built 0; doors 15, blocked 0; biome sparse_jungle | See the Eurazania section: rebuild the palace at the foot of the massif (~1335,140,1110), keep the old town as a farm village | L | https://gcnovels.jp/reading/slime5.htm https://www.ten-sura.com/anime/tensura/story/no28 |
| lizardmen_caverns | Siss marsh | OK |  | (1304,69,494); match min 99.2% (4982 blocks, 3 jobs); floating built 0; doors 5, blocked 0; biome swamp | - | - | https://www.ten-sura.com/anime/tensura/story/no11 |
| lizardmen_village | lake/river | OK |  | (1087,62,267); match min 100.0% (3738 blocks, 4 jobs); floating built 0; doors 10, blocked 0; biome swamp | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| lore_west | Lubelius/Damargania | ISSUE | Leftover barren_land/desert_of_death patch x -3655..-3519, z -465..+70 (42,000 columns, 70% sand) between Lubelius and the Coleus belt. In addition, 2,743 bridge job records (lore_west tiles, rimuru_lamp chains, undos) are stuck at phase "place", 0 changed, but the world shows them applied | survey every 64 blocks: Lubelius plains/forest/meadow, barren lobe ends near x -5240; leftover patch read column by column | See "Lubelius leftover patch" fix spec; fix the job bookkeeping in the bridge (records not finalised after a restart) | M |  |
| lubelius | Lubelius | OK (25/11/2026: kept unchanged inside lubelius_capital_v2) | The precinct is the east front of the walled Holy Capital (receipts/lubelius_capital_v2.json: 1:1 100 % of 183,249 cells, 0 floating, 137/137 doors) | (-3736,68,-790); match min 100.0% (60212 blocks, 3 jobs); floating built 0; biome plains | - | - | https://gcnovels.jp/reading/slime6.htm https://www.ten-sura.com/map |
| lubelius_capital_v2 | Lubelius | OK (BUILT 25/11/2026) | Walled Holy Capital round the precinct after the owner's anime screenshot; deviations: the Sacred Mountain stays a mesa, density below the anime | (-3857,68,-744); 1:1 100.00 % of 183,249 cells (52 jobs); floating built 0; doors 137, reached 137; biome plains/forest | - | - | https://gcnovels.jp/reading/slime6.htm |
| damargania_east | Damargania | OK (DONE 25/11/2026) | Wasteland edge ~250-350 east (x -5229..-4837), forest belt >= 164 east of it; no build box or protected site touched, every built column kept | (-4950,70,-200); surface 1:1 99.90 % of 501,314 columns (584 + 219 jobs); built columns kept 100 % | - | - | owner request |
| marris | Falmuth | OK |  | (-2116,67,-1498); match min 100.0% (92428 blocks, 4 jobs); floating built 0; doors 36, blocked 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no30 https://www.ten-sura.com/4GfGdAp7/wp-content/themes/tensura_portal/anime/tensura-portal-anime-tensura/assets/images/story/no30/img3.jpg |
| morgdahl | Raja/S coast | OK |  | (-3200,72,330); match min 100.0% (3845 blocks, 2 jobs); floating built 0; doors 2, blocked 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no81 |
| nasca | East Empire | OK |  | (3200,70,-1795); match min 100.0% (7970 blocks, 2 jobs); floating built 0; doors 3, blocked 0; biome plains | - | - | https://www.ten-sura.com/map |
| nostraille | Nostraille | OK |  | (-2550,76,330); match min 99.9% (3757 blocks, 2 jobs); floating built 0; doors 3, blocked 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no81 |
| ogre_village_ruin | Jura | OK |  | (500,103,300); presence: built blocks found; floating built 0; biome dark_forest | - | - | https://www.ten-sura.com/anime/tensura/story/no10 https://www.ten-sura.com/anime/tensura/story/no9 |
| old_well | Jura | OK |  | (-1000,67,-340); match min 100.0% (58 blocks, 1 jobs); floating built 0; biome forest | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| orc_camp | Siss marsh | OK |  | (1749,66,550); match min 100.0% (794 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| raja | ? | OK |  | (-2850,74,360); match min 100.0% (106 blocks, 1 jobs); floating built 0; doors 7, blocked 0; biome plains | - | - | https://www.ten-sura.com/news/anime/tensura/news/post/7828 |
| review_fixes | - | OK | Bookkeeping receipt | n/a | - | - |  |
| rimuru_forest_ring | Jura | OK | Canopy 55-65% at r120-360 from Tempest; the WSW sector is 28% (lake and southern road) | canopy survey 61x61 samples around (0,0) | - | - | https://www.ten-sura.com/anime/tensura/story/no6 https://www.ten-sura.com/anime/tensura/story/no10 |
| rimuru_lamps | Jura | OK | Chains 100%; the 9 job records still show phase "place" (bookkeeping only) | (-33,75,-23); match min 100.0% (30 blocks, 6 jobs); floating built 0 | - | - |  |
| rookie_camp | Jura | OK |  | (-120,62,-561); match min 100.0% (48 blocks, 1 jobs); floating built 0; biome dark_forest | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| rostia | ? | OK |  | (-2780,72,200); match min 99.5% (9077 blocks, 2 jobs); floating built 0; doors 6, blocked 0; biome plains | - | - | https://www.ten-sura.com/map |
| sacred_mountain | Lubelius | OK |  | (-4370,175,-902); match min 99.9% (20073 blocks, 3 jobs); floating built 0; biome plains | - | - | https://gcnovels.jp/reading/slime6.htm |
| sainte_malukshure | Fulbrosia | ISSUE | Receipt title still says "Sainte Malukshure - roadside trading post", which contradicts the rule that Sainte-Malukshure is the harbour; no name signs in the world (6 block entities, none a sign) | (112,64,1980); match min 100.0% (3109 blocks, 2 jobs); floating built 0; doors 6, blocked 0; biome plains | Retitle the receipt to "Fulbrosia-stair waystation (EXTRA, unnamed)" | S |  |
| sainte_malukshure_harbour | Raja/S coast | OK | Beach biome, on the shore; harbour rule satisfied | (-2427,64,1651); match min 99.4% (6347 blocks, 6 jobs); floating built 0; doors 10, blocked 0; biome beach | - | - |  |
| sealed_cave | Jura | OK |  | (-119,69,-442); presence: built blocks found; floating built 0; biome dark_forest | - | - | https://www.ten-sura.com/anime/tensura/story/no1 https://www.ten-sura.com/anime/tensura/story/no2 |
| shizu_spawn | - | OK | SKIPPED by design | n/a | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| siltrosso | Falmuth | OK |  | (-2434,65,-1508); match min 100.0% (12334 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/intro/3rd https://www.ten-sura.com/map |
| southern_tunnel | Sarion | OK | Bore walked at 19 points: floor y73-74, roof closed from t48 to t384, open cuts at both portals, no water | (-822,73,870); match min 100.0% (9569 blocks, 6 jobs); floating built 0; biome plains | - | - |  |
| tempest_roads_early | Jura | OK |  | (0,70,-110); match min 100.0% (1951 blocks, 6 jobs); floating built 0 | - | - |  |
| tengu_lookout | Sarion | OK |  | (-1025,204,937); match min 100.0% (665 blocks, 1 jobs); floating built 0; biome stony_peaks | - | - |  |
| trails_siss_ameld | - | OK | Checked as roads siss_landing_trail and ameld_mouth_trail | checked as roads siss_landing_trail and ameld_mouth_trail | - | - |  |
| treyni_shrine | Jura | ISSUE | eurazania_road starts here at (500,600) but has no path link to the network: BFS over path blocks leaves a ~130-block gap to treyni_marsh_trail (540,470) | (500,70,607); match min 98.1% (105 blocks, 1 jobs); floating built 0; biome meadow | 3-wide trail (540,470)->(500,600), terrain-following, as for trails_siss_ameld | S | https://www.ten-sura.com/anime/tensura/story/no10 |
| ulgr_nature_park | Ulgracia | OK |  | (-743,111,2250); match min 100.0% (1138 blocks, 2 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no22 https://www.ten-sura.com/map |
| wayfarers_camp | Jura | OK |  | (12,67,-985); match min 100.0% (79 blocks, 1 jobs); floating built 0; biome plains | - | - | https://www.ten-sura.com/anime/tensura/story/no10 |
| yggdonia | Yggdonia | OK |  | (-2150,76,-80); match min 100.0% (2770 blocks, 2 jobs); floating built 0; doors 3, blocked 0; biome birch_forest | - | - | https://www.ten-sura.com/map |
| yuzalgh | Yuzalgh | OK |  | (-2350,76,300); match min 99.9% (2171 blocks, 2 jobs); floating built 0; doors 3, blocked 0; biome plains | - | - | https://www.ten-sura.com/map |

## 6. Could not check

- Interiors room by room, mob spawns and entities: the bridge reads blocks only.
- A cold restart: not allowed.
- Anime exterior of Laura: the fandom wiki returns 402, and the official stills are close-ups. The style verdict rests on the LN text only.
- 20 receipts have no program-based 1:1 score; only block presence was checked for them. These are the mod-NBT pastes (ogre ruin, sealed cave), the 8 Jura extras whose tile programs I could not match, and the bookkeeping receipts.
