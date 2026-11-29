# Live builds review, batch 2 (29/11/2026)

Same method as batch 1 (`batch1.md`: capture first with `/ttlcapture`, edits as structure pieces of at most 32,768 cells
placed with `place template` from `generated/ttlb1/structures/`, read back afterwards). Captures (`*.nbt`) and cell
records (`*.json.gz`) are kept out of git (`.gitignore` here); the `.index` files name each piece's box.

## Follow-ups from batch 1

### Dragon's Nest: snow plate edges softened
The old structure's ground layer made a hard 73 x 73 square of snow / packed ice on the bare y 271 summit. Outside a
radius of ~33 from the nest centre (596, -1908) the snow now thins out along a noisy edge (snow and packed ice at
y 270-271 back to stone), and a dusting of snow layers (1-2) runs over the bare rock round it, so the cap is round and
irregular. 1,542 cells, 12 pieces `b2dnsoft_*`; record: `dragons_nest/after.index` (state before), read back
`dragons_nest/after2.index` (top view: irregular snow cap, no square edge).

### Blumund: clipped R2 stall huts removed
Two R2 stall huts at x -1453..-1438 (z -628..-613 and -600..-594) had been cut through by the new box edge. Their
blocks above ground became air and their mud / plank floors grass (178 cells, `b2bluhut_*`); the road cells
(dirt_path, cobblestone) beside them were not touched. Record: `blumund/after.index` (batch 1). Read back: air at
(-1450, 65, -620).

## Dwarven waystations (owner decision 29/11: give them a use)

The three `extra_waystation_*` (24/11, `programs/extras/extras.py` `waystation()`) were sound shelters (9 x 7
stone-brick platform, tuff posts, deepslate-tile gable roof, north wall, bench, barrel, smithing table, cauldron,
lantern post) without a use; the Midway one stood 6 blocks above the ground on its south side with no way up.
Captured `waystations/before_<name>.nbt` first. Each now has:

| Waystation | Platform (x0 z0, floor y) | Waystone (deepslate) | Added |
| --- | --- | --- | --- |
| Foothills | 606 -1267, y 101 | 610 102 -1262 | bed, 2 hanging lanterns on chains, notice signs |
| Midway | 361 -1131, y 79 | 365 80 -1126 | same + a 3-wide cobblestone stair of 5 steps from the open south side down to the ground (z -1124..-1120); the old ground sign there was replaced by the notice signs |
| Jura North | 20 -634, y 69 | 24 70 -629 | same |

Per station: a deepslate waystone in front of the lantern post facing the road (Waystones initialised them on
placement: each has its UUID; the coin cost of `waystones-common.toml` applies), a red bed against the north wall at
the east end (sheltered), the existing spruce bench as the seat, two oak wall signs on the north wall as the notice
board ("Dwarven Road / <name> waystation / Tempest - Dwargon / Rest, then on." and "Waystone: / touch to remember /
travel costs / bronze coins"), two lanterns hanging from the ridge on chains plus the lantern post. Read back: both
waystone halves at all three, bed, lanterns, stairs (`execute if block`). A trader was left out: no stable
trader entity exists for this without code (a staff Easy NPC preset would be the way; listed for the code agent).

## Batch 2 sites: comparison

Candidates per site: (1) the R2 hand build, rendered from the live region files; (2) the Lerfing-era canon structure
(`blueprints/<site>.py`, structure files, preview `docs/previews/<site>-iso.png`); the builds branches
(`builds-lords`, `builds-west1/2`, `builds-jura`, `builds-placer`) were merged into these blueprints, so they are
candidate 2; ChatGPT concept pages in `docs/chatgpt/places/` show the same Lerfing builds where they have an image.
Contact sheets (live left, old right) were made per site; the verdicts:

| Site | R2 hand build | Old canon structure | Verdict |
| --- | --- | --- | --- |
| Amrita (buried gallery) | an underground gallery under a slab (box y 40-55) | a hill with two red golem statues and a sunken entrance | not changed: R2 is underground by design and was not surveyed inside; next batch |
| Ballachia | two small houses, a stall, a long lane | the Freed Travellers' Yard: blue-domed hall, square, side halls | old wins; needs terrain fit (ground 71..84) |
| Clayman's Castle | a dark-stone castle with spires by a lake in Jistav's forest | black castle with moat | **keep R2** (same idea, fits its forest and lake) |
| Coleus | a tiny walled compound in the desert plus a gate arch | sandstone palace on a dune with turquoise domes and an oasis | **old wins, placed** (owner: Coleus is its own kingdom) |
| El Dorado | small white court with a gold dome, five huts on grass | golden domed audience court with colonnades and pools | old wins; needs terrain fit (70..78) |
| Elmine | sandstone terraces and paths round the Divine Tree stump, lake | one big tree with a platform and gazebo | **keep R2** (larger, the world tree is its own program) |
| Frost Palace | white palace with mauve spires on half-green snow | ice-blue crystal palace with ice spikes | old wins (Guy Crimson's ice palace); needs terrain fit (97..123) |
| Scorching God Mountain | a grey cube frame on a grass plate at y 243 (no purpose) | Velgrynd's volcanic cone with a stair to the summit | **old wins, placed** |
| Jia | snow plate with dark mod houses and a pink pillar | Frey's landing court: great harpy-roof pavilion on a crag | old wins; needs terrain fit (234..247) |
| Marris | walled town with a white church | walled town with a guild hall | **keep R2** (equivalent, fits its road) |
| Morgdahl | windmill, three houses, two fields | the Timber Landing: water wheel, crane, log piles, pond, sawmill hall | **old wins, placed** |
| Nasca | small walled fort with three barns | imperial audience court with jade roofs and banners | **old wins, placed** |
| Nostraille | one long house, three houses | the Wool Hall with market stalls | **old wins, placed** |
| Raja | six houses on a river bank | the Old Lakeside Workings: mine adit, water wheel, pond, works hall | **old wins, placed** |
| Sealed Cave | a forested hill over the cave (walkable) | a domed hill with an entrance | **keep R2** (owner: stays walkable) |
| Siltrosso | a small waterside village with a dock and plaza | the Rosso counting court manor | **keep R2** (more life; the court could be added later) |
| Spirit Gate | a plain stone arch in a dark-oak wood | gate in a hill with a ritual circle and five coloured pedestals | **old wins, placed** |
| Treyni's shrine | a small ring of stones round a young oak | a grove shrine ringed by tall trees, flowers, stone circle | **old wins, placed** (no Treyni NPC; the warden spot stays) |
| Ulgr Nature Park | a big grass field with one mossy hut | the Spirit Trail: a tunnel through a hill, bridge, streams, flowers | **old wins, placed** |

## Batch 2 sites: what was placed

Method per site (`runsite.sh` / `oldplace.py` in the agent's scratch): the old structure's footprint centred on the
site's `anchors.toml` x/z, its ground layer (blueprint anchor y - 1) on the median live ground of the footprint (all
these plates are flat: p10 = p90), unrotated; capture `<site>/before_*` over the footprint plus the R2 receipt box;
dirt_path cells in the footprint left as they were (roads untouched); R2 build blocks inside the R2 receipt box but
outside the new footprint set to air (road materials, terrain and plants kept); placed in pieces of <= 32,768 cells;
capture `<site>/after_*` and a cell-by-cell read-back against the pieces. Then a **second pass** of the same pieces
(as `builds.js` does: lanterns, rails and other supported blocks that popped off at a piece seam in the first pass)
and a sweep of dropped items in the box. The same second pass was run for batch 1's Forgotten Dragon City, Blumund and
Dragon's Nest.

| Site | Corner (x y z), size | Ground | Cells | Road cells kept | R2 leftovers cleared | Read-back (pass 1) |
| --- | --- | --- | --- | --- | --- | --- |
| Coleus | -3562 65 -899, 85 x 47 x 79 | 68 | 76,460 (+167 R2 cells inside the footprint cleared: this structure does not store its air) | 0 | 1,088 | 100 % |
| Nasca | 3158 65 -1839, 85 x 42 x 79 | 69 | 282,256 | 0 | 226 | 100 % |
| Morgdahl | -3234 67 300, 69 x 31 x 61 | 71 | 132,842 | 312 | 2,675 | 99.9 % (gravel fell into a cave below) |
| Nostraille | -2586 71 298, 72 x 33 x 64 | 75 | 153,288 | 338 | 1,562 | 99.99 % (5 stall lanterns popped: pass 2) |
| Raja | -2890 68 325, 80 x 37 x 70 | 73 | 210,579 | 430 | 3,809 | 99.9 % (mine-cart rails popped: pass 2; gravel in a cave) |
| Spirit Gate | -313 65 322, 57 x 40 x 57 | 69 | 129,587 | 373 | 0 | 99.99 % (2 ferns) |
| Ulgr Nature Park | -819 107 2228, 71 x 28 x 65 | 110 | 129,656 | 76 | 512 | 100 % |
| Scorching God Mountain | 3306 239 -1392, 89 x 52 x 85 | 243 | 392,835 | 545 | 0 (the cube frame lay inside the footprint) | 100 % |
| Treyni's shrine | 484 66 584, 33 x 22 x 33 | 70 | 23,810 | 149 | 1 | 99.95 % (flowers on path cells) |

Spots: Treyni's shrine `shrine` (500 70 598) and `warden` (503 70 597) are still on solid floor with two free blocks in
the new grove (checked on the after capture); notes updated. No other placed site has spots.

### Sites on uneven ground (terrain fit)

Same pipeline plus a skirt (`skirt.py`): a ring of 14 blocks round the footprint that runs smoothly (smoothstep) from the
structure's ground level to the old ground, cutting or filling, top block in the local surface material (grass, snow,
sand), and stone under the footprint wherever the old ground lay below the structure's base. These four structure
files (and Coleus) do not store their air, so a second clear set every undefined cell above the ground layer inside
the footprint to air (what `builds.js` did with `clear_above`).

| Site | Corner, size | Ground (median, p10..p90) | Cells | Skirt | Inner clear | Read-back |
| --- | --- | --- | --- | --- | --- | --- |
| Ballachia | -2488 68 -483, 76 x 38 x 66 | 71 (71..84) | 191,299 (+815 R2 cleared outside) | 4 | full structure | 99.99 % (flowers) |
| El Dorado | -4980 67 3123, 81 x 39 x 83 | 70 (70..78) | 198,322 (+5,297 R2 cleared) | 1,286 | 1,118 | 99.96 % (gravel into a cave) |
| Frost Palace | -2778 98 -3948, 85 x 51 x 69 | 101 (97..123) | 54,424 | 15,236 | 19,335 | 99.98 % |
| Jia | 164 231 2416, 73 x 40 x 69 | 234 (234..247) | 202,044 (+564 R2 cleared) | 1,057 | full structure | 100 % |

**Frost Palace, honest note.** The R2 palace stood 35 blocks north of the anchor (z -3985..-3952), so the old
structure (centred on the anchor, z -3948..-3880) cut it in half, and the first skirt then ran grass up its remaining
walls. Fixed the same evening: everything above y 102 outside the new footprint inside the R2 box went (42,214 cells:
the R2 palace's snow-block and ice remains and that skirt fill; no natural rock there), grass at the new top became
snow block, and 104 floating R2 spire tips above the new palace were cleared. Read back on a fresh capture (`after3`):
one palace, snow plain round it. My first look had misread the R2 palace's packed/blue ice as mauve stone in the
preview renderer (it has no colour for ice); the R2 one was an ice palace too, but the old one (ice bridge, crystal
towers, ice spikes) is still the richer build. The R2 palace is fully in `frost_palace/before_*` if Yasuke wants it
back.

**Jia:** an R2 stripped-spruce "pillar" with leaves just south of the footprint (198..201, 2485) removed (46 cells).
**Ballachia:** the `court` spot (-2455 71 -463) and the site road (-2455 71 -460) are on the new yard's plank floor
with two free blocks: unchanged.

All four had the second pass and an item sweep. After renders (fresh region files after `save-all`) of El Dorado,
Coleus, Jia, Ballachia, Nasca and the Scorching God Mountain: one build each, no R2 remains, no floating blocks.

## Left for the next batches

- **Amrita**: the R2 build is an underground gallery (y 40-55); compare from inside with the old hill-and-golems
  structure.
- **Receipt sites**: dwarf village, Lake Siss / lizardmen caverns and village, orc camp, ogre village ruin, sealed
  court, Wayfarer's camp, Rookie camp, old well, extras (hamlets, forts, chapels, inns, hunters' camp, forest shrine).
- **Adventure sites (32 receipts, own batch)**: bell_slate_crevice, breaker_steps, brine_furnace, broken_cable_platform,
  cairn_of_crosswinds, caravan_parley_yard, echo_ash_kiln, empty_posting_house, hail_granary, lantern_coast_station,
  mirror_catchment (on the sand patch to become forest), missing_bread_cellar, night_ferry_signal, oxbow_ferry_barn,
  pressed_leaf_shelter, quartz_adit, reedpipe_house, rooffall_quarry, root_culvert, sailmakers_loft, sandglass_foundry,
  seam_market_court, shutters_watch, silt_gate_chamber, six_waymark_walk, split_oak_nursery, three_weights_yard,
  tide_mark_cellar, trembling_bridge_house, under_ice_cache, warm_stone_bath, white_chalk_toll. Per site: one sign
  that fits, structure verdict, side-quest hook data.
- **Entrances**: every old structure was placed unrotated (its gate as the blueprint has it). Each was checked to sit
  on its plate and that the roads' path cells survive inside it; whether every road end meets the gate side was not
  walked. The roads agent should check the approach of Coleus, El Dorado, Nasca, Morgdahl, Nostraille, Raja, Ulgr,
  Jia, Ballachia, Frost Palace and the Scorching God Mountain.
