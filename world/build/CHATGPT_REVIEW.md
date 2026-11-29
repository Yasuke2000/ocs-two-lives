# Review of ChatGPT's work (`origin/chatgpt/*`) against the live R2 world

Date: 24/11/2026. Read-only review: `git log/show/diff/ls-tree` only. No working tree was touched.
Reference points: live world = `C:\ttl\own-world`, rasters from the R2 handover (`recovered-world-map-r2.svg`, SHA 31cc0481...). `r2-world` HEAD = a944e35. Tip of ChatGPT = `chatgpt/world-map` = `chatgpt/approved-islands-and-coast` (7599d01).

## 0. The short version

- **No ChatGPT branch changes runtime files.** None touches `pack/`, `kubejs`, `mod/`, `tests/`, `canon_regions.json`, `roads.json`, `sites.json` or any raster. All 75 branches only change `docs/`, `design/`, `world/` (the design workspace: `map.svg`, PNG/SVG studies, JSON audits) plus two small data files: `tools/world/canon_relations.toml` (checker rules) and `design/data/anchors.toml` (old Lerfing-frame anchor table: 3 small edits).
- **The branches are cumulative, not parallel.** Everything from 23/11 is one linear chain ending in `world-map`/`approved-islands-and-coast`. Adopting the tip includes all of them. The 20/11 to 22/11 art/research branches are earlier steps of the same history (merge bases differ only because `main` moved).
- **R2 already contains an earlier ChatGPT snapshot, not this one.** `r2-world` commit e088d6e (23/11 00:28) took `world/map.svg` (SHA b48666e9...) from ChatGPT's state at `ln14-public-sample` / `galut-terraced-precinct` / `map-source-art-bundle`. The live rasters, however, were built from the handover SVG 31cc0481..., which matches **no** ChatGPT branch. Against ChatGPT's final map, R2 differs in **15 of 58 site positions** (table in section 3) and in most coast, lake and river polygons.
- So the final ChatGPT map can **not** be adopted as a whole into the live world. Only a few small items can be taken over, as hand edits or live builds.
- The one real answer to an open decision: **Sainte-Malukshure at (-2320, 64, 1645)**. In our R2 raster that coordinate is already dry land on the west coast. See section 3.

## 1. What each branch does (one line each)

Legend: DOC = docs/research/art only. MAP = changes `world/map.svg` (design source, not runtime). DATA = also edits `canon_relations.toml` / `anchors.toml`. "Runtime" is always **none**; nothing is applied to a world or to `pack/`.

### Chain 1: 19/11 first drafts (older, not in the tip's ancestry)
| Branch | What it changes | Type |
|---|---|---|
| map-round-one | First original continent, 58 sites (`map.svg`, preview) | MAP, superseded |
| world-region-book | Terrain/biome text for 22 regions | DOC |
| priority-place-art | Concept art for 8 priority places | DOC (art) |
| anime-map-refinement | Redraw of `map.svg` toward anime/wiki; `canon-relations-anime.toml`, `regions.md`, atlas | MAP+DOC, superseded |

### Chain 2: 20/11 to 22/11 (place art, painted atlas, small terrain rounds), all in the tip's history
| Branch(es) | What it changes | Type |
|---|---|---|
| post-kijin-place-art-r18, western-place-art-r21, southern-imperial-place-art-r23, jura-marsh-place-art-r26, dwargon-interior-place-art-r27, demon-seats-place-art-r28, natural-landmark-art-r29, western-sanctuary-art-r30, jura-approach-art-r33, western-small-state-art-r34, jura-route-place-art-r36, final-place-art-r37, era-art-review-r122, place-registration-r127, orc-camp-anime-silhouette | AI concept PNGs, prompts and registration notes under `docs/art/places` (58 places) | DOC (art) |
| continent-painting-r19/r22/r25, current-painted-map-r38, guide85-painted-atlas, amrita-painted-atlas-r124, el-dorado-painting-r126, ice-west-arm-painting-r129, coleus-dune-painting, eastern-plains-painted-atlas, western-islets-painting, southern-coast-painting-r118, ulgr-brook-painting-r120 | Re-painted atlas PNG/SVG (`world/painting-round*`) | DOC (picture only) |
| southern-coast-r117, ulgr-brook-r119, ulgr-spring-level-r130, laura-headwater-level, laura-waterfall-review, coleus-dune-relief, el-dorado-coast-r125, ice-west-arm-r128, western-offshore-islets, island-proportion-review, full-island-proportion-study | Small `map.svg` terrain edits and studies (southern taper, Ulgr brook/spring height, Laura headwater step, Coleus dune relief, El Dorado/Ice-arm coast, offshore islets) | MAP (design source) |
| amrita-atlas-r123, eastern-plains-atlas, frost-palace-brief-sync, frost-palace-anchor-note | Labels, atlas notes, brief sync | DOC |
| initial-era-briefs-r121, reference-era-attribution, guide85-map-evidence, western-country-evidence, ln1-free-cave-sources, ln14-public-sample, galut-site-review | Source/era screening, evidence ledgers | DOC |
| malukshure-coastal-access | Inactive coastal Malukshure proposal (cape, 749-block trail, H->O) | MAP alt (inert SVG) |
| filtwood-jura-edge-candidate, filtwood-approved | Filtwood moved to the Jura forest edge (-1050, 600), region U->J, 1102-block trail | MAP + DATA |
| galut-terraced-precinct | Study of a terraced Galut site (no map change) | DOC |
| map-source-art-bundle, current-source-painted-delivery | Bundles of the above (map, ledger, painting, art) | DOC/MAP bundle |

### Chain 3: 23/11 (linear; each includes the one above)
| # | Branch | What it changes | Type |
|---|---|---|---|
| 1 | ln20-capital-source | Qualifies the "later capital" location across briefs; re-adds `filtwood_jura_trail` | DOC (+Filtwood MAP) |
| 2 | ln21-trial-screening | LN20/LN21 licensed-sample limits, no wall claims upgraded | DOC |
| 3 | current-contradictions | Condensed list of map/source conflicts | DOC |
| 4 | demon-seat-source-limits | Demon-seat briefs reconciled with current geography | DOC |
| 5 | **early-tempest-trails** | `tempest_dwargon` and `tempest_blumund` from `main` to `trail`; arrival road rule `main`->`trail` in `canon_relations.toml` | MAP + DATA |
| 6 | ln12-eastbound-source | LN12 eastbound intention, scoped | DOC |
| 7 | current-island-proposal | Full-layer island proposal on current map (inert) | MAP alt |
| 8 | cutover-source-review | Canonical-source provenance and runtime-handoff note | DOC |
| 9 | current-coastal-proposal | Refreshed conditional Malukshure coast | MAP alt |
| 10 | ameld-brief-source-review | Ameld source/mouth brief clarified | DOC |
| 11 | ln13-east-city-source | LN13 trial passage: Dwargon East access gate | DOC |
| 12 | current-dwargon-city-fit | Re-check of West/East cavern-city plan against terrain | DOC (inert geometry) |
| 13 | amrita-current-nesting-review | Four dependencies for nesting Amrita under Clayman's castle | DOC |
| 14 | current-proportion-audit | Island proportion benchmark, mainland evidence | DOC |
| 15 | amrita-owner-decision | Records: Amrita beneath the castle, east reservation retired (in text only) | DOC + DATA |
| 16 | **approved-islands-and-coast** (= world-map) | **Activates** larger Ice Continent and El Dorado, coastal Sainte-Malukshure with 749-block approach, moves Frost Palace/El Dorado pins; `anchors.toml` regions Filtwood U->J, Sainte H->O | MAP + DATA |

## 2. Superseded, duplicated, contradicted

- **Superseded by the tip:** map-round-one, anime-map-refinement (first drafts); all conditional proposals (malukshure-coastal-access, current-island-proposal, current-coastal-proposal, island-proportion-review, full-island-proportion-study, filtwood-jura-edge-candidate), which were activated or replaced by `approved-islands-and-coast`; every painting/atlas branch (the tip regenerates the atlas); `ice-west-arm-r128` and `el-dorado-coast-r125` shapes (replaced by the larger islands).
- **Duplicated:** `map-source-art-bundle` and `current-source-painted-delivery` bundle content that the tip already holds. `eastern-plains-atlas` and `eastern-plains-painted-atlas` are the same change twice.
- **Contradicted by ChatGPT itself:**
  - Frost Palace: R109 inland target (-1530, -3680) (21/11) is replaced by (-2130, -3799) in the tip, because the Ice Continent grew. Earlier palace briefs and place art keep the old position.
  - Amrita: the owner decision says "beneath the castle", but the tip's `map.svg` still contains the old east circle (3800, -500) and the 3740/-500 road end. Text and geometry disagree. The tip says so itself.
  - The Dwargon city plan still shows obsolete R58 floors in its picture. The tip notes it.
  - The tip admits `tools/check.sh` fails: 494 tests, 3 failures (Filtwood U/J, Sainte H/O). "Not main-ready".
- **Contradicted by the R2 handover:**
  - Amrita: R2 is already nested (3128, 41, -598 under Clayman at 3128, 70, -596). ChatGPT's castle point is (3300, -600), 172 blocks east of ours.
  - Filtwood: ChatGPT (-1050, 600), R2 (-1112, 2152).
  - Ulgr: ChatGPT (-950, 2850), R2 keeps the handover design at (-743, 111, 2250).
  - Lubelius (-3600, -1300) vs R2 (-3736, -790); Sacred Mountain (-3900, -1600) vs R2 (-4370, -902).
  - The handover's own notes (sites.tsv: hold the six reserve pins) disagree with ChatGPT's choice to register Filtwood, Sainte and others as real places.

## 3. Branches that change the map: effect on the LIVE world

The R2 world is pregenerated. Raster changes would only show in new chunks, so everything below is "live build edit" or "regenerate that region".

### 3a. Site position differences, ChatGPT final map vs R2 raster source (blocks)
| Site | ChatGPT final | R2 (live) | Distance |
|---|---|---|---|
| sainte_malukshure | -2320, 1645 | 112, 1980 | 2455 |
| frost_palace | -2130, -3799 | -2736, -3914 | 617 |
| filtwood | -1050, 600 | -1112, 2152 | 1553 |
| sacred_mountain | -3900, -1600 | -4370, -902 | 841 |
| ulgr_nature_park | -950, 2850 | -784, 2260 | 613 |
| lubelius | -3600, -1300 | -3736, -790 | 528 |
| amrita | 3800, -500 (old circle) | 3476, -644 | 355 |
| marris | -1800, -1650 | -2116, -1498 | 351 |
| elmine | -1680, 1740 | -1456, 1588 | 271 |
| dragons_nest | 350, -2000 | 596, -1908 | 263 |
| clayman_castle | 3300, -600 | 3128, -596 | 172 |
| siltrosso | -2297, -1370 | -2434, -1508 | 194 |
| el_dorado | -4900, 3202 | -4940, 3164 | 55 |
| el_dorado_volcano | -4359, 3473 | -4450, 3390 | 123 |
| ameld_mouth | 2150, 1250 | 2161, 1205 | 46 |

The other 43 sites match exactly (Tempest 0,0; Dwargon 780,-1390 and the rest of Dwargon's cluster; Lake Siss 1100,-100). The frame is shared (Tempest at 0,0). So **compatible only for those 43 sites**.

Also: the island shapes differ. R2's northern unnamed island is at x -1864..-1248, z -1816..-1456; ChatGPT's final is at x -2445..-1830, z -2310..-1960. The five Ice islets and three western islets sit in different places. The tip's output box is 13824 x 11264; R2's is 12800 x 11264 (x -7680..5120). The larger islands would not fit R2's box without moving x0.

### 3b. Item by item
| Item | What changes in the live world | Compatible with R2 rasters? | Regeneration or live edit? |
|---|---|---|---|
| **Sainte-Malukshure coast pin (-2320, 64, 1645)** | New harbour/cape village on the west coast | **Yes, today.** R2 `canon_map.txt` at z=1645: sea to x=-2433, land `O` from -2432 to -2145. Our height raster there is 64 (first air 64, sea 63), and 112 blocks from the sea. The approach start (-1680, 1640) is in `S` at height 104. The offshore tower disc (-2440, 1840) is sea | Live build edit. No chunk regeneration. The proposed 36-block seaward cape extension (+1970 m2) is optional and needs terrain changes (hand-built, or regenerate a few chunks) |
| Sainte 749-block trail (-1680, 1640) -> pin | New trail along the foothills | Likely. Not walk-tested on R2 terrain. The R2 `S` strip there is 1.1k blocks wide with a lake at x -1312..-1105 on row 1645 (not on the route) | Live build edit with the bridge (like the other trails). Check slopes first |
| Early Tempest trails | `tempest_dwargon` (458 points, ~1.8 km) and `tempest_blumund` (401 points, ~1.6 km) are `main` (half-width 2, corridor 5) in R2; ChatGPT makes them `trail` (half 1, corridor 4). ChatGPT's export: 309 height cells change by at most 1 block; road/exclude/rugged cells change | Same route coordinates as R2 (0,-110 ... 780,-1336 and -65,-100 ... -1450,-570) | Live edit: narrow the surface by 1 block each side and change material. Or leave it. Changing `roads.json` kind alone changes only new chunks. R2 also has two footpaths that ChatGPT lacks (`tempest_east_north_footpath`, `tempest_nw_footpath`) |
| Filtwood at (-1050, 600), J | Forest-edge hamlet plus 1102-block trail to Old Well (-1000, 73, -340) | Position is free in R2 (no site there). R2's Filtwood EXTRA village stays at (-1112, 2152) | Live build. Would be a second, canon-named Filtwood: needs the decision on the six reserve pins first |
| Larger Ice Continent and El Dorado | New land beyond R2's coast, new Frost Palace (-2130, 75, -3799), new El Dorado (-4900, 70, 3202) | **No.** Built sites sit on R2 land: Frost Palace (-2736, -3955), Hail Granary (-2461, -3755), Under-Ice Cache (-2003, -3309), El Dorado court (-4940, 3164), Missing Bread Cellar (-4459, 3037), Oxbow Ferry Barn (-4023, 3249) | Would need regeneration of the ocean chunks (they are pregenerated as sea) and re-checks of 6 builds. The pins moved only 55 to 617 blocks and the R2 palace is already inland. Not worth it |
| Amrita beneath the castle | Nothing, in text only | R2 already does it | None |
| Dwargon West/East cavern cities | Inert plan: West room about (560, -1720) ceiling 140, East about (1060, -1690) ceiling 110 | R2 has Dwargon (780, 151, -1390), terrain apron peak 146 | Live carve possible but pure interpretation. Planned as ChatGPT's own "inert geometry"; skip |
| Dwargon rounded plateau vs pointed peak | **Not addressed.** ChatGPT deliberately made the gate apron a rounded dome ("dwargon-gate-apron", peak 146, "dome") | n/a | none |
| Long trails Lake Siss / Ameld mouth | **Not addressed.** ChatGPT's roads list has none | n/a | still your decision |
| Six reserve-pin EXTRA settlements | Not decided. ChatGPT registers Filtwood (moved), Sainte (moved) and keeps the others as pins | n/a | still your decision |

### 3c. What it does to the open decisions
1. Sainte-Malukshure as a port: **answered**, see above. (112, 1980) stays an inland trading post. The coast pin at (-2320, 1645) is a legitimate port site in our raster.
2. Dwargon pointed peak: not answered.
3. Long trails: not answered.
4. Reserve pins: only Sainte and Filtwood touched, and only by moving them.

## 4. Conflicts with the uncommitted `r2-world` changes

`git -C C:/ttl/r2-src status`: 28 modified tracked files (rasters, `roads.json`, `sites.json`, `canon_regions.json`, `canon_map.txt`, `index.json`, `tensura.conf`, worldgen density functions, `noise_settings`, 5 `life/*.js` with 1 to 5 line edits), 6 deleted `design_road/design_water` data files (staged), plus new `own_world.js`, `tools/forge/call.py`, `tools/world/own_world_flag.py`, `ttl_v5_native_fixture/`.

- **Textual conflicts with the uncommitted work: none.** No ChatGPT branch touches any of those paths.
- **Textual conflicts with committed `r2-world`** (merge, not cherry-pick): `design/data/anchors.toml`, `design/decisions.md`, `docs/HANDOFF.md`, `tools/world/canon_relations.toml`, `world/map.svg`, `world/regions.md`, `world/sites.toml`, `world/README.md`, `world/site_sizes.md`, `design/lore/world-map-corrections.md` and about 120 files under `docs/research/tensura-world-2026-11-19/` (r2-world already holds an older copy of that folder). A merge of the tip into `r2-world` would conflict on these and, worse, would replace `world/map.svg` with a map that no longer matches the raster source of the live world (31cc0481...). Do not merge.
- **Semantic conflicts:** (1) `index.json`/rasters in the working tree are built from the handover SVG; any re-run of `svg2rasters.py` on the ChatGPT `map.svg` would overwrite them. (2) `canon_relations.toml` loosens the arrival rule to `trail` and changes five Jia/Ulgr/ogre rules (some already in r2-world from e088d6e); the last one (arrival -> trail) is not in r2-world. (3) `gen_map.py` regenerates `tensura.conf` (known issue 6 in REVIEW.md); the ChatGPT labels add nothing there.

## 5. Quality of lore and source claims

Overall: careful and honest about its own limits (it labels interpretation vs source, records failing gates, and writes "not main-ready"). Points to treat with care:

- **Later-era sources used for an S1E10 map.**
  - LN13 (Dwargon East gate, Empire road, wartime blockade): a much later volume. ChatGPT scopes it to "East city exists, access gate exists" and explicitly excludes the blockade. Reasonable, but the East city for an episode-10 world is still unproven. Do not build it.
  - Malukshure comes from the author's vacation side story (ncode n7972ib). I checked chapter 2: it does name the Marukushua kingdom, Sarion as neighbour, a "sage city" capital and a demon tower reached from a cape in the capital, at a new-moon event. It supports "beside Sarion, capital on a cape". Every other detail (west bearing, coordinates, cape shape, 749-block trail, O mask) is, as ChatGPT says, its own interpretation. The story itself is later than E10 and involves a Western Holy Church branch.
  - LN14 (later southern ownership), LN20/LN21 (later capital, walls): screened only; correctly not used as terrain.
- **Source access.** The LN notes were read through the ebookjapan trial reader; ChatGPT keeps screenshots "privately on this PC" and commits paraphrases. A challenge page was hit and not bypassed. Fine for our use, but this evidence is not reproducible by us, and not a basis for copying text.
- **Anime stills.** The Dwargon notes in ChatGPT's work do not mention the tan pointed peak that our review found in the ep. 4 establishing shot. It also does not claim the opposite. Our REVIEW.md remains the better source here.
- **Authored vs canonical proportions.** The 41.5% and 32.5% island widths are "authored choices" (stated). The tip's own checks (13 lake cases, 116 atlas anchors) prove geometry only, not in-game fluids, noise or walkability (stated).
- **Frost Palace.** Inland (-1530, -3680) was an owner decision on WN evidence with "LN agreement unverified". The final move to (-2130, -3799) is driven by map geometry only. Our R2 palace at (-2736, -3955) is also inland. No source issue.
- **Counts.** "143 inventory entries, 42 physical follow-ups open" and "360 ledger records, 145 'our interpretation'" are bookkeeping from ChatGPT's own ledger. I did not verify them.

## 6. Recommendation

| Priority | Item | How | Why |
|---|---|---|---|
| 1 | **Sainte-Malukshure harbour at (-2320, 64, 1645)** with the 749-block approach from (-1680, 1640) | **Live build** with the bridge. Keep the existing inland trading post, or relabel it as an inland EXTRA. Walk-test slopes first (the route crosses a rise to about y 104 near x -1680) | Source supports "coastal, beside Sarion, capital on a cape". Our raster already has the land. No regeneration. Build modestly (fishing harbour), no tower, no vacation event, name only if you accept the later-era side story as base |
| 2 | **Early Tempest trails** | Optional live edit: narrow the two long roads by one block each side and use a path/dirt surface. Do not touch `roads.json` for existing chunks | Fits the "just after Kijin naming" feel and is the same route as R2. Low risk. About 3.4 km of road |
| 3 | **Filtwood forest edge (-1050, 600), trail 1102 blocks to Old Well** | Live build only after you decide on the six reserve pins. If you adopt it, remove or rename the EXTRA at (-1112, 2152) | It is the only ChatGPT geography with an owner decision (22/11) that R2 doesn't match and that costs nothing to add |
| 4 | Take over the research as reference | Copy by hand, not merge: `docs/research/tensura-world-2026-11-19/contradictions.md`, `ln13-east-city-source-review.md`, `amrita-approved.md`, `approved-islands-coast.md` into a reference folder | Useful for lore and for answers to "what does the source support". Nothing to run |
| Skip | Larger Ice Continent and El Dorado, Frost Palace/El Dorado pin moves | Do not adopt | Needs regeneration of pregenerated ocean chunks, moves 6 built sites and raises the box width to 13824. Gains nothing visible |
| Skip | Dwargon West/East cavern cities | Do not build | Interpretation on top of an interpretation; LN13 is later-era |
| Skip | Merging any `chatgpt/*` branch into `r2-world` | Do not | Overwrites `world/map.svg` (source of record for the rasters) and conflicts in ~130 docs; the map then no longer matches the live rasters |
| Skip | Amrita, painted atlas, place-art branches (about 50 branches) | Nothing | Amrita is done in R2. Atlas/art are pictures only. Art could inspire builds but was AI concept art without block data |
| Still open (yours) | Dwargon pointed peak, long trails to Lake Siss/Ameld mouth, six reserve pins, Lake Siss stilt house, Rimuru lamps | ChatGPT's work gives no answer | See REVIEW.md "Open decisions" |

Risks: (1) the Sainte slopes and the sea margin near x -2432 are not walk-tested; (2) adopting Filtwood or Sainte under their canon names assumes you accept the ChatGPT registry over the handover's "hold" actions; (3) ChatGPT's own tip fails its repository gate, so do not treat any of it as validated for runtime.
