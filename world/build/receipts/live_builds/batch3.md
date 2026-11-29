# Live builds review, batch 3 (29/11/2026): adventure sites (part 1)

Same safety as batches 1-2 (capture or record first, read back afterwards). Owner reports: rumour text overflowing the
junction signs, doubled curly quotes, speaker and rumour split over two signs, and sites without a purpose.

## Signs: one clear sign per site (done, all 31 sites that have junction signs)

Each site had up to three signs at its trail junction (a speaker sign on one post, a rumour board of two signs on a
double post). Now: the speaker sign (or the only sign) reads `<title, wrapped to 15 chars> / Reported by / <reporter,
<= 15 chars>`, straight text, no quotes; the other signs and the fence posts that only carried them were removed.
Before / after texts and positions: `adventures/signs_before.json`, `adventures/signs_after.json` (every sign read
back: 31 of 31 show the new text). Broken Cable Platform never had a junction sign (left as is). The rumour and clue
text moved to the hook data below (and the lectern clue books at each site are unchanged).

## Mirror Catchment: the sand patch turned into forest (owner request)

The 1,107 leftover sand columns of the Lubelius barren patch (BUILD_AUDIT section 2) lie round the Mirror Catchment
(-3563 70 -357). Captured `mirror_catchment/before_*` (box -3596 60 -423 .. -3498 95 -298). 3,046 sand columns became
grass over two dirt (53 next to water stay sand as a natural bank), short grass on ~30 %, dead bushes cleared, and 8
trees (oak / birch 5:4, at least 7 apart) planted with `place feature`, none within 22 blocks of the site (its 40-block
`open_dry` clearing is kept). 10,026 cells; read back 9,939 / 9,947 (the 8 others: grass under the new trees turned
dirt).

## Side-quest hook data (for the code side, TtlSide / sidequests.toml)

One `[[place]]` per site: id, centre (the receipt anchor; for the eight sites redesigned in batch 4 the centre of the new build, see `batch4.md`), radius 16 (each site's trail ends inside it), the clue
(the old rumour + the receipt's clue, the lectern book at the site says the same), and a suggested reward. Suggested
reward for all: 40 bronze coins on reaching the clue spot, +20 when the player reports the clue back to the town the
reporter comes from (a guild board errand); none of these sites has an NPC. The structures were not judged one by one
in this pass (see "left" below).

**Removed 29/11 (owner decision, part 2):** `adv_breaker_steps`, `adv_six_waymark_walk` and `adv_split_oak_nursery` are gone from the world (see "Adventure sites removed" below); their rows were dropped from this table. Code side: do not wire them.

| place id | title | centre (x y z) | radius | rumour | clue | junction sign now |
| --- | --- | --- | --- | --- | --- | --- |
| `adv_bell_slate_crevice` | Bell-Slate Crevice | 3259 62 -29 | 16 | Three knocks mean a buried bell. Follow the loudest. | The loud opening reflects a distant loose slab; a wet stripe points to the actual resonant fin. | Bell-Slate / Crevice / Reported by / Slate splitter |
| `adv_brine_furnace` | Brine Furnace | -1949 66 -1021 | 16 | The tall furnace still burns under its cap. We shouldn't go inside. | Cold ash groove, raked smoke marks and capped empty pit show retired workings. | Brine Furnace / Reported by / Old pan tender |
| `adv_broken_cable_platform` | Broken Cable Platform | -2061 65 -1134 | 16 | The axle will take you to the far tower if you crank hard. | Frayed rope ends and missing coupling make cable unusable; service steps remain supported. | no junction sign (none built) |
| `adv_cairn_of_crosswinds` | Cairn of Crosswinds | 356 69 2161 | 16 | The round stone tells north. The flat one is just a seat. | A double notch and distant paired silhouettes give bearing; the circular disc is a time marker. | Cairn of / Crosswinds / Reported by / Traveller |
| `adv_caravan_parley_yard` | Caravan Parley Yard | -3347 68 -609 | 16 | The west yard was closed because the east caravan cheated. | Two chalk curves show their carts simply couldn't turn past each other at the same time. | Caravan Parley / Yard / Reported by / Cart marshal |
| `adv_echo_ash_kiln` | Echo Ash Kiln | 1075 71 1179 | 16 | Someone answers through the former chimney after dusk. | Grooved draw vent sends an ordinary echo through cooled kiln. | Echo Ash Kiln / Reported by / Mason |
| `adv_empty_posting_house` | Empty Posting House | -2011 70 -695 | 16 | The east road bag is upstairs behind the decorated door. | Sorting arrows and stamped drawer tabs indicate the public dispatch copy is on the ground floor. | Empty Posting / House / Reported by / Letter runner |
| `adv_hail_granary` | Hail Granary | -2461 79 -3755 | 16 | The big roof is open and every stored grain went bad. | One sloped vent shows harmless drift; lower dry sacks and roof damage mark the unaffected bay. | Hail Granary / Reported by / Farmer |
| `adv_lantern_coast_station` | Lantern Coast Station | -410 63 1332 | 16 | Take the light that blinks behind the bay. | Reflective stone makes that blink; two fixed inland posts align above the tide. | Lantern Coast / Station / Reported by / Shore walker |
| `adv_mirror_catchment` | Mirror Catchment | -3563 70 -357 | 16 | Go where the hills are upside down. The crack will be beneath them. | Pebble target shifts in a lens and aligns toward a cracked model, not near the living catchment. | Mirror / Catchment / Reported by / Gauge keeper |
| `adv_missing_bread_cellar` | Missing Bread Cellar | -4459 68 3037 | 16 | Someone lives in the cellar and steals our loaves. | Sloping ramp scuffs and failed stop block point to rolling stock, not an culprit. | Missing Bread / Cellar / Reported by / Baker |
| `adv_night_ferry_signal` | Night Ferry Signal | -663 63 -702 | 16 | Light two posts and the night ferry will arrive. | Signal board repeats an older watch pairing, but fixed lanterns now display old routes; no active ferry. | Night Ferry / Signal / Reported by / Shore watch |
| `adv_oxbow_ferry_barn` | Oxbow Ferry Barn | -4023 72 3249 | 16 | The last ferry went down with a rope spool. It was never replaced. | A spool is on a sloping dry skid, not in the oxbow; paired rail wear indicates its actual route. | Oxbow Ferry / Barn / Reported by / Old freighter |
| `adv_pressed_leaf_shelter` | Pressed Leaf Shelter | -669 63 1493 | 16 | The shelf marked with purple thread has the plant we need. | Leaf edge and vein chart distinguish pressed examples despite a reused ribbon. | Pressed Leaf / Shelter / Reported by / Apothecary |
| `adv_quartz_adit` | The Blind Quartz Adit | 3659 64 241 | 16 | The glitter goes all the way through. Follow its fork at the white tooth. | A survey scratch and painted datum mark identify a plain seam; the glitter fork dead-ends safely. | The Blind / Quartz Adit / Reported by / Mark-maker |
| `adv_reedpipe_house` | Reedpipe House | -3235 76 -3 | 16 | It's a ghost warning that the wet deck is unsafe. | A bamboo slot and cattail height show wind pressure; the lower deck carries a genuine high-water mark. | Reedpipe House / Reported by / Reed-cutter |
| `adv_rooffall_quarry` | Overhang Quarry | 351 64 2741 | 16 | Go under the big lip for the good blocks. That's where the crane used to sit. | Crane socket is on the upper terrace; worn cart grooves stop before the overhang. | Overhang Quarry / Reported by / Cart hauler |
| `adv_root_culvert` | Root Culvert | -1292 74 1822 | 16 | The drain points straight to the road; crawl through if you're late. | Flow grooves and trapped leaves point away from road; a raised root-side service ledge is public. | Root Culvert / Reported by / Forester |
| `adv_sailmakers_loft` | Sailmaker’s Loft | -873 66 -677 | 16 | Canvas with red thread is the strongest, so use the loft hatch. | Seam lap and thread direction show windward side; ladder hatch is not needed for the rail. | Sailmaker’s / Loft / Reported by / Ground runner |
| `adv_sandglass_foundry` | Sandglass Foundry | -3538 70 -547 | 16 | There's treasure in the cooling chute; the bright grit means gold. | Matching broken glass and sieve marks show dyed sand and glass; chute is a display behind grate. | Sandglass / Foundry / Reported by / Glazier |
| `adv_seam_market_court` | Seam Market Court | 3129 69 -925 | 16 | They measure cloth by how many colored bolts you can carry. | Seam tally and marked ruler show lengths, not color or count. | Seam Market / Court / Reported by / Patcher |
| `adv_shutters_watch` | Shutters Watch | 483 64 2395 | 16 | Close the top shutter to wake the lookout beacon. | Wind scores on a dry hinge show shutter angle only; beacon is a fixed viewing feature. | Shutters Watch / Reported by / Hill tender |
| `adv_silt_gate_chamber` | Silt Gate Chamber | -3112 77 -725 | 16 | Someone bricked up the upstream gate. There's a switch to drain it all. | A clean overflow line shows normal silting; the switching bench is a diagram, not a real dam control. | Silt Gate / Chamber / Reported by / Canal worker |
| `adv_three_weights_yard` | Three Weights Yard | 2987 70 -33 | 16 | The heavy one is always marked on the left, even if it looks small. | The notch pattern matches three proportioned stone samples; old labels are deliberately out of order. | Three Weights / Yard / Reported by / Farmhand |
| `adv_tide_mark_cellar` | Tide-Mark Cellar | -103 63 1477 | 16 | Goods below the black line stay dry. | Shell residue sits above the dark line in the unused lower bay; current stores are above both lines. | Tide-Mark / Cellar / Reported by / Salt carrier |
| `adv_trembling_bridge_house` | Trembling Bridge House | -1220 72 1506 | 16 | Half the bridge shakes. Don't cross any suspended route. | Movement is the short inspection-house plank; pinned dry substitute walk never spans water. | Trembling / Bridge House / Reported by / Bridge-minder |
| `adv_under_ice_cache` | Under-Ice Cache | -1994 63 -3268 | 16 | There's a chest directly under the ice. The trail will take your weight. | Visible checks and dark thaw line rule out ice walking; the dry side cache mirrors the diagram. | Under-Ice Cache / Reported by / Cold courier |
| `adv_warm_stone_bath` | Warm Stone Bath | 637 70 893 | 16 | The warm steps only accept travelers carrying silver. | Sunlight stripe aligns on dark rock; the reserved route is based on depth and sunlight, not payment. | Warm Stone Bath / Reported by / Travel healer |
| `adv_white_chalk_toll` | White Chalk Toll | 747 78 741 | 16 | There's a fee shown at the old stone seat. Pay before the gate. | The tally is axle width, not money; door stones are an entry demo, not controls. | White Chalk / Toll / Reported by / Cart guide |

## Left for the next pass

- **Structure verdicts for the 32 adventure sites** (improve / remove purposeless): not done in this pass; each needs a
  look at its build (programs `world/build/programs/adventures/<id>_*.json`).
- **Amrita** (inside look underground) and the **receipt sites** (dwarf village, Lake Siss / lizardmen, orc camp, ogre
  ruin, sealed court, Wayfarer's and Rookie camps, old well, extras): not started in this batch.

---

# Batch 3, part 2 (29/11/2026): Amrita, receipt sites, adventure structure verdicts

Same method (capture with `/ttlcapture` first, pieces of at most 32,768 cells, `place template` from
`generated/ttlb1/structures/`, read back on a fresh capture; nobody online for every placement).

## Amrita (Jistav) — old Buried Gallery PLACED at the Amrita anchor; the sealed R2 vault left as it is

| Candidate | What it is | Verdict |
| --- | --- | --- |
| R2 vault (`programs/amrita/vault.json`, 3108 40 -614 .. 3148 55 -582, ~10 blocks under Clayman's keep) | a fully sealed 41 x 16 x 33 box: stone-brick / polished-andesite walls, a smooth-stone street, five roofless cobble cubes, iron-bar gate, 3 soul lanterns; no entrance on purpose | poor: nobody can ever see it, and inside it is a grey box (looked at from the region file: render `amrita_in` in the agent's scratch) |
| Lerfing canon structure (`blueprints/amrita.py`, 69 x 32 x 75, `design/lore/amrita.md`) | a grassy mound over the old capital: broken column bases, an oculus with parapet, a sunken stair between two red stone ward-golems under three lintels into a tuff/deepslate vaulted gallery with eight memorial alcoves and a copper-inlaid sealed door | **winner**: explorable, purposeful, canon-adapted (golem defences, buried ancient capital) |
| ChatGPT/Codex | no Amrita concept image | - |

**Change.** The anchor `amrita` (3476 -644, "Amrita (Jistav capital)") sits on the R2 reserve plateau where the
`jistav_border_road` ends at the Jistav watch-post (3424 -657). South-east of the post lies a flat forest floor at
y 83-85 (x 3442..3516, z -636..-566). Captured `amrita/before_00..06` (box 3427 65 -658 .. 3531 120 -548). The old
structure placed **rotated 180°** (computed per cell: facing flipped, nothing else in its palette rotates) with its
corner at 3445 69 -640 (footprint x 3445..3513, z -640..-566, ground layer y 84, gallery floor y 69..), so the sunken
stair opens **north**, towards the watch-post and the road end; stair head at 3479 85 -634. 94,932 cells, 9 pieces
`b3amra_000..008`; no road cell in the footprint. Skirt (`skirt.py` with an exclusion for x <= 3437 so the watch-post,
its path and the road stay untouched): 14,496 cells, 11 pieces `b2skamritb3_*`, from y 84 up to the plateau in the
north (93-95) and to the forest floor elsewhere. Second pass + item sweep (13 items: dark-oak drops). Read back on
`amrita/after_00..06`: 94,932 / 94,932 and 14,496 / 14,496 cells. Render of the after capture: one mound in a dark-oak
clearing, golems at the stair, oculus, the watch-post beside it.

The R2 vault under Clayman's castle was left in place: it is sealed in rock and invisible, removing it would only mean
refilling rock. **Roads agent:** a short trail from the road end / watch-post path (3416..3433, -647) east along the
plateau and down ~9 blocks to the stair head (3479 85 -634) is still needed. **Anchor:** `design/data/anchors.toml`
`amrita` (3476 93 -644) lies 10 blocks north of the stair head, on the plateau edge; left unchanged (the map label
points at the mound).

## Receipt sites

No Lerfing-era blueprint exists for any of these: Lerfing used Tensura mod structures (dwarf village, lizardmen
water / underground villages, orc village, the burnt wizard tower for the ogres) or had nothing (Wayfarer's camp, Rookie
camp, old well); the ChatGPT place pages describe the wanted look and were used as the yardstick. Each R2 build was
rendered from fresh region files (iso + top) and, where it matters, walked with a BFS on the region data.

| Site | What is there (live) | Verdict | Change |
| --- | --- | --- | --- |
| Dwarf village (1000 72 -1030) | Tensura dwarf-village pieces (houses, smithy, guard tower, library, butcher, stalls, fountain, mine building, cart, three fields, farm hut) along a cobble/tuff crossroads | keep: matches the place page (stone-and-timber houses and fields on the grass below the mountain), grounded | - |
| Lake Siss landing (1105 66 -222) | jetty on stilts, lookout post, drying frames on the north shore | keep (small, purposeful landing) | - |
| Lizardmen village (1100 66 265) | stilt village over the marsh pond: oak boardwalks, central platform with fire bowl, 10 thatch stilt houses, three towers, mangrove shore | keep: exactly the place page's "stilt huts on swamp water, walkways, reed roofs" | - |
| Lizardmen caverns (1300 71 507) | two open sinkholes (floor y 70-72, surface ~78, vines) into the packed-mud/dripstone gallery with six mod rooms; stair tunnel to the surface at 1340 103 470 | keep: "little visible from above, as intended"; the sinkholes are open to the sky (checked per column) | - |
| Orc camp (1750 69 550) | scouts' bivouac: three orc tents, cold fire rings, trampled path, warning stakes | keep (E10 timeframe: scouts, not the army; the huge war camp of the place page would contradict the receipt's timeline) | - |
| Ogre village ruin (500 105 300) | burned clearing: charred snags, ash ground (soul soil, gray carpet), 7 burned house plinths, chief's hall, broken palisade, well | keep: is the "burnt village of several ruined buildings in forest" the place page asks for (Lerfing had only one burnt wizard tower) | - |
| Sealed court (Sacred Mountain summit, -4400..-4382, 263..276, -901..-863) | inner wall with iron grilles, 1-wide passage under the gold lintel, the handover Inner Sanctum and ceremonial court | keep, **walkable**: BFS on the live region file from the court floor reaches the passage and the temple side (1,729 standable cells, x -4399..-4340) | - (Sacred Mountain concept untouched) |
| Wayfarers' camp (15 72 -985) | only a campfire ring, two log benches, a barrel and the sign: **both tents were missing** (also in the pre-cutover copy, so never placed or lost before the Ifrit damage) | improve | the two A-frame tents of the program (`small_sites.py`: white 5-long at 18 -990, brown 4-long at 10 -991) built from the capture's ground; 82 cells, `b3wayt_*`; read back 82/82 (`wayfarers_camp/before|after`) |
| Rookie camp (-120 72 -560) | one tent, collapsed canvas, cold fire, chest, cobweb, sign | keep (intact, tells its story) | - |
| Old well (-1000 74 -340) | covered cobble well with water, roof on posts, chain, cauldron trough, bench, sign | keep (intact) | - |

## Extras (`world/build/programs/extras/`)

| Extra | Verdict | Change |
| --- | --- | --- |
| Dwarven waystations (3) | done in batch 2 (waystone, bed, notice board) | - |
| Jistav watch-post | keep: now guards the Amrita mound beside it | - |
| Dragon Faithful wayside shrine (2211 69 809) | keep (small plinth shrine with four lantern posts on the river road) | - |
| Eastern border fort (3105 70 -1025) | keep (keep with crenellated ward and a stair up the slope at the pass foot) | - |
| Eurazania hamlets north / west | keep (four / five beastfolk houses in a cluster on the road) | - |
| Blumund border post (-1228 66 -482) | improve: it was a flat-roofed 6 x 6 plank box | gable roof of dark-oak stairs with eaves (ridge along x, 1-block overhang N/S), plank gable ends, the flat slab layer opened to the roof inside, corner posts to the eaves, a window box and a bench by the door; 98 cells `b3bpost_000`; read back 98/98 (`blumund_border_post/before|after`) |
| Blumund farmstead | keep (house, fenced field) | - |
| Forest shrine, goblin hamlet, hunters' camp | keep (small, under canopy, purposeful) | - |
| Western belt hamlet (-3128 74 146) | improve: a vanilla **ruined nether portal** (568 netherrack, magma, obsidian frame up to y 80) lay in the hamlet between the houses | portal removed: frame (obsidian, crying obsidian, gold block, its stone bricks above y 75) to air, netherrack/magma to grass over dirt over stone following the slope; 652 cells, `b3belt_*`; read back 652/652 (`belt_hamlet/before|after`); no chest was there |
| Falmuth watchtower, ruined wizard tower, wayside chapel, Outcast road shelter | keep | - |
| Road inn (-3422 68 -656) | keep: it stands in natural desert (sand all round, x -3500..-3340), not on a leftover patch | - |
| Harpy perch, Tengu lookout, Laura farm village | not looked at in this pass (Jia / Laura area) | - |

## Adventure sites: structure verdicts (32)

**What they are.** Every site stamps one handover concept model
(`r2-handover/04-avonturen/modellen-niet-geplaatst/<id>/<id>-<rot>.nbt`, ChatGPT/Codex-era, 21-25 x 5-12 x 21-25)
with its corner at the receipt anchor (not centred on it), plus the lectern book, signs and a small extra (unlit
campfire, hay bale, lantern post). There is no Lerfing or builds-branch version of any of them, so the candidates are
"the model as placed" against "a bespoke rebuild" or "removal".

**Completeness (objective check).** Each model was aligned cell by cell against the fresh live region files (origin
searched +-2 around the anchor): all 32 sit exactly at the anchor and are **complete** (100 % of the model's
non-terrain cells; in four sites one cell is the lectern that replaced a model block, by design). No site is damaged,
buried or floating (the receipts' floating / wet / entrance-diff checks agree).

**Look and purpose** (iso renders of every site, from fresh region files):

| Site | Reads as its title? | Verdict |
| --- | --- | --- |
| brine_furnace | yes: furnace stack and work shelter on a brick yard | keep |
| echo_ash_kiln | yes: brick kiln with vents; but it stood on a **square sand pad** (~30 x 28) cut into grass | **improved**: pad sand to a trampled kiln yard (coarse dirt, gravel, a little packed mud round the kiln, grass towards the edge, sand under the top to dirt, dead bushes gone); 2,969 cells `b3kiln_*`, read back 2,969/2,969 (`echo_ash_kiln/before|after`); paths and the model untouched |
| empty_posting_house | yes: open timber posting hall | keep |
| hail_granary | yes: timber granary in the snow | keep |
| oxbow_ferry_barn | yes: dark-oak barn by the water | keep |
| sailmakers_loft | yes: two-storey dark-oak loft | keep |
| seam_market_court | yes: striped market stalls on a patterned court | keep |
| three_weights_yard | yes: tiled yard, roofed weighing stand, three stone weights | keep |
| warm_stone_bath | yes: sandstone bath pavilion | keep |
| white_chalk_toll | yes: toll canopy over a chalk-white floor | keep |
| quartz_adit | yes: adit portal in the badlands bank | keep |
| tide_mark_cellar, missing_bread_cellar | yes: stone cellars dug into a bank | keep |
| shutters_watch | yes: slate-roofed watch hut on the rocky slope | keep |
| caravan_parley_yard | yes: awning, carts and tally floor in the desert | keep |
| bell_slate_crevice | yes: slate-roofed pavilion at the badlands step | keep |
| pressed_leaf_shelter | yes: drying pergola with racks under birches | keep |
| mirror_catchment | yes: gauge pool and shelter (sand round it already turned to forest in part 1) | keep |
| lantern_coast_station | partly: lantern hut in birch forest, no coast in sight | keep; weak habitat fit |
| reedpipe_house | yes: bamboo reed house (the pit beside it is a natural 12-deep grass sinkhole) | keep |
| rooffall_quarry | yes: crane terrace and cart grooves in a stone quarry | keep |
| sandglass_foundry | weak: a few sandstone posts and a chute in open desert | owner decision (rebuild) |
| cairn_of_crosswinds | weak: low tuff/stone ring with a 5-high stepped cairn in the middle; reads as rubble from the trail | owner decision (rebuild bigger) |
| breaker_steps | weak: low stone walls and a hut on inland grass; its rumour is about waves (habitat compromise: plains) | owner decision (move to a coast or remove) |
| root_culvert | weak: rubble round a dark culvert mouth | owner decision |
| six_waymark_walk | weak: bench and scattered stones under trees | owner decision |
| split_oak_nursery | weak: fenced dirt beds under trees | owner decision |
| silt_gate_chamber | weak: small gate ruin on grass, no water | owner decision |
| trembling_bridge_house | weak: no bridge and no water in view | owner decision |
| night_ferry_signal | weak: small hut under trees, shore not visible | owner decision |
| broken_cable_platform | weak: shelter on the ravine rim; its "far tower" reads as the Falmuth watchtower extra next to it | keep (the pairing works), could be tied in with a sign |
| under_ice_cache | weak: small stone cache on the snow | owner decision |

**Not removed.** No site was removed in this pass: each one carries the lectern clue book, its junction sign and the
`adv_<id>` side-quest hook prepared in part 1, so removing one also means dropping the sign, the trail end and the hook.
The eleven "weak" sites are listed for Yasuke: rebuild bespoke (each needs its own design: a coast for the coast
sites, water for the bridge / gate / ferry sites) or remove cleanly (model cells to terrain, sign and lectern out,
hook dropped). Recommendation: remove breaker_steps, six_waymark_walk and split_oak_nursery (nothing to see, clue
works without them only as text) and rebuild the other eight when there is time for proper designs.

## Owner decisions 29/11 (part 2)

### Adventure sites removed: breaker_steps, six_waymark_walk, split_oak_nursery
Removed cleanly (captures `adv_rm_<id>/before|after`, `adv_rm_signs/before_*|after_*`): every cell of the stamped model
footprint (anchor .. anchor + model size, the model's corner sits on the anchor) set back to terrain: ground height per
column interpolated (inverse distance) from the natural ground 2-5 blocks outside the footprint, grass over three dirt,
stone below where the model had put build blocks, air above; natural trees and plants standing in the footprint kept.
That also took out the lectern with its clue book and the site signs. The extras round each site (unlit campfire,
hay bale, lantern post with its fence) and the junction sign with its fence post went too.

| Site | Footprint | Cells | Junction sign removed | Read-back |
| --- | --- | --- | --- | --- |
| breaker_steps | -193..-171, 1331..1355 | 866 (+1 extra) | -220 63..64 1363 | 866/866, sign 2/2 |
| six_waymark_walk | -757..-735, 823..845 | 338 (+5 extras) | -769 71..72 824 | 338/338, sign 2/2 |
| split_oak_nursery | -727..-705, -445..-423 | 877 (+2 extras) | -716 69..70 -460 | 877/877, sign 2/2 |

Left: the three trails (dirt path from the road to the old entrance) were not touched (trail cells). **Roads agent:**
take out or let fade the trails to -193 1343, -757 834 and -716 -445; they now end in grass. Their rows are dropped from
the hook table above.

### Amrita anchor moved
`design/data/anchors.toml` `amrita` 3476 93 -644 -> **3479 85 -634** (the stair head of the Buried Gallery), and the
matching `pack/config/ttl/canon_regions.json` landmark `at`; `python tools/gen_data.py` run, `--check` clean
(commit a52a38ab). Both layers stay: the visible gallery at the anchor, the sealed R2 vault under Clayman's castle as a
hidden layer. No spot referred to Amrita.

### The three extras skipped earlier

| Extra | What is there | Verdict | Change |
| --- | --- | --- | --- |
| Harpy perch (251 235 2421) | a 1 x 2 polished-tuff stick with a ladder, 23 high, a copper-slab platform with hay on top, on a bare (snow-free) grass square in the Jia snowfield, 14 blocks east of Frey's landing court (placed in batch 2, which already has the great harpy-roof pavilion) | **removed**: purposeless next to the court | 192 build cells to air (foundation cells to grass / dirt), the bare square snowed over (grass `snowy=true` plus a snow layer, 94 layers); 324 cells `b3harpy_*`, read back 324/324 (`harpy_perch/before|after`); no spot or anchor refers to it |
| Tengu lookout (-1025 204 937, Khusha) | three timber pavilions with railings and lanterns stepped down a rocky peak, linked by stairs and walkways, pink trees | keep (purposeful lookout, fits the peak) | - |
| Laura farm village (1500 65 1600) | the old Laura town reduced to an unnamed farm village: from above mostly open grass with two pale plates, two small huts and a pond over ~96 x 110 blocks | **weak, not fixed**: reads as empty; needs a look on the ground and either a proper hamlet (houses, fields, lanes) or a clean-up of the leftover plates | - (Laura area: concept rule; left for a next pass) |

### Redesign of the eight weak adventure sites: done in batch 4 (`batch4.md`)
(Superseded by batch 4: all eight rebuilt, five of them moved.) sandglass_foundry, cairn_of_crosswinds, root_culvert, silt_gate_chamber, trembling_bridge_house, night_ferry_signal,
under_ice_cache and lantern_coast_station are unchanged (models complete, see the verdict table). Each needs its own
design (and for the coast / bridge / gate / ferry sites first a spot by water nearby, then a new junction-sign / trail
note and hook centre); not started in this pass for lack of time.
