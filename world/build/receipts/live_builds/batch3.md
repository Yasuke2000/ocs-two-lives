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

One `[[place]]` per site: id, centre (the receipt anchor), radius 16 (each site's trail ends inside it), the clue
(the old rumour + the receipt's clue, the lectern book at the site says the same), and a suggested reward. Suggested
reward for all: 40 bronze coins on reaching the clue spot, +20 when the player reports the clue back to the town the
reporter comes from (a guild board errand); none of these sites has an NPC. The structures were not judged one by one
in this pass (see "left" below).

| place id | title | centre (x y z) | radius | rumour | clue | junction sign now |
| --- | --- | --- | --- | --- | --- | --- |
| `adv_bell_slate_crevice` | Bell-Slate Crevice | 3259 62 -29 | 16 | Three knocks mean a buried bell. Follow the loudest. | The loud opening reflects a distant loose slab; a wet stripe points to the actual resonant fin. | Bell-Slate / Crevice / Reported by / Slate splitter |
| `adv_breaker_steps` | Breaker Steps | -193 64 1331 | 16 | Run when the waves stop, before the low gap closes. | An old splash line and an inland stair show a continuous safe way; no actual timing mandatory. | Breaker Steps / Reported by / Fisher |
| `adv_brine_furnace` | Brine Furnace | -1949 66 -1021 | 16 | The tall furnace still burns under its cap. We shouldn't go inside. | Cold ash groove, raked smoke marks and capped empty pit show retired workings. | Brine Furnace / Reported by / Old pan tender |
| `adv_broken_cable_platform` | Broken Cable Platform | -2061 65 -1134 | 16 | The axle will take you to the far tower if you crank hard. | Frayed rope ends and missing coupling make cable unusable; service steps remain supported. | no junction sign (none built) |
| `adv_cairn_of_crosswinds` | Cairn of Crosswinds | 343 69 2151 | 16 | The round stone tells north. The flat one is just a seat. | A double notch and distant paired silhouettes give bearing; the circular disc is a time marker. | Cairn of / Crosswinds / Reported by / Traveller |
| `adv_caravan_parley_yard` | Caravan Parley Yard | -3347 68 -609 | 16 | The west yard was closed because the east caravan cheated. | Two chalk curves show their carts simply couldn't turn past each other at the same time. | Caravan Parley / Yard / Reported by / Cart marshal |
| `adv_echo_ash_kiln` | Echo Ash Kiln | 1075 71 1179 | 16 | Someone answers through the former chimney after dusk. | Grooved draw vent sends an ordinary echo through cooled kiln. | Echo Ash Kiln / Reported by / Mason |
| `adv_empty_posting_house` | Empty Posting House | -2011 70 -695 | 16 | The east road bag is upstairs behind the decorated door. | Sorting arrows and stamped drawer tabs indicate the public dispatch copy is on the ground floor. | Empty Posting / House / Reported by / Letter runner |
| `adv_hail_granary` | Hail Granary | -2461 79 -3755 | 16 | The big roof is open and every stored grain went bad. | One sloped vent shows harmless drift; lower dry sacks and roof damage mark the unaffected bay. | Hail Granary / Reported by / Farmer |
| `adv_lantern_coast_station` | Lantern Coast Station | -441 63 1285 | 16 | Take the light that blinks behind the bay. | Reflective stone makes that blink; two fixed inland posts align above the tide. | Lantern Coast / Station / Reported by / Shore walker |
| `adv_mirror_catchment` | Mirror Catchment | -3563 70 -357 | 16 | Go where the hills are upside down. The crack will be beneath them. | Pebble target shifts in a lens and aligns toward a cracked model, not near the living catchment. | Mirror / Catchment / Reported by / Gauge keeper |
| `adv_missing_bread_cellar` | Missing Bread Cellar | -4459 68 3037 | 16 | Someone lives in the cellar and steals our loaves. | Sloping ramp scuffs and failed stop block point to rolling stock, not an culprit. | Missing Bread / Cellar / Reported by / Baker |
| `adv_night_ferry_signal` | Night Ferry Signal | -665 63 -681 | 16 | Light two posts and the night ferry will arrive. | Signal board repeats an older watch pairing, but fixed lanterns now display old routes; no active ferry. | Night Ferry / Signal / Reported by / Shore watch |
| `adv_oxbow_ferry_barn` | Oxbow Ferry Barn | -4023 72 3249 | 16 | The last ferry went down with a rope spool. It was never replaced. | A spool is on a sloping dry skid, not in the oxbow; paired rail wear indicates its actual route. | Oxbow Ferry / Barn / Reported by / Old freighter |
| `adv_pressed_leaf_shelter` | Pressed Leaf Shelter | -669 63 1493 | 16 | The shelf marked with purple thread has the plant we need. | Leaf edge and vein chart distinguish pressed examples despite a reused ribbon. | Pressed Leaf / Shelter / Reported by / Apothecary |
| `adv_quartz_adit` | The Blind Quartz Adit | 3659 64 241 | 16 | The glitter goes all the way through. Follow its fork at the white tooth. | A survey scratch and painted datum mark identify a plain seam; the glitter fork dead-ends safely. | The Blind / Quartz Adit / Reported by / Mark-maker |
| `adv_reedpipe_house` | Reedpipe House | -3235 76 -3 | 16 | It's a ghost warning that the wet deck is unsafe. | A bamboo slot and cattail height show wind pressure; the lower deck carries a genuine high-water mark. | Reedpipe House / Reported by / Reed-cutter |
| `adv_rooffall_quarry` | Overhang Quarry | 351 64 2741 | 16 | Go under the big lip for the good blocks. That's where the crane used to sit. | Crane socket is on the upper terrace; worn cart grooves stop before the overhang. | Overhang Quarry / Reported by / Cart hauler |
| `adv_root_culvert` | Root Culvert | -1305 74 1811 | 16 | The drain points straight to the road; crawl through if you're late. | Flow grooves and trapped leaves point away from road; a raised root-side service ledge is public. | Root Culvert / Reported by / Forester |
| `adv_sailmakers_loft` | Sailmaker’s Loft | -873 66 -677 | 16 | Canvas with red thread is the strongest, so use the loft hatch. | Seam lap and thread direction show windward side; ladder hatch is not needed for the rail. | Sailmaker’s / Loft / Reported by / Ground runner |
| `adv_sandglass_foundry` | Sandglass Foundry | -3549 70 -561 | 16 | There's treasure in the cooling chute; the bright grit means gold. | Matching broken glass and sieve marks show dyed sand and glass; chute is a display behind grate. | Sandglass / Foundry / Reported by / Glazier |
| `adv_seam_market_court` | Seam Market Court | 3129 69 -925 | 16 | They measure cloth by how many colored bolts you can carry. | Seam tally and marked ruler show lengths, not color or count. | Seam Market / Court / Reported by / Patcher |
| `adv_shutters_watch` | Shutters Watch | 483 64 2395 | 16 | Close the top shutter to wake the lookout beacon. | Wind scores on a dry hinge show shutter angle only; beacon is a fixed viewing feature. | Shutters Watch / Reported by / Hill tender |
| `adv_silt_gate_chamber` | Silt Gate Chamber | -3185 76 -707 | 16 | Someone bricked up the upstream gate. There's a switch to drain it all. | A clean overflow line shows normal silting; the switching bench is a diagram, not a real dam control. | Silt Gate / Chamber / Reported by / Canal worker |
| `adv_six_waymark_walk` | Six Waymarks | -757 70 823 | 16 | Six stones mark a straight road. The painted one points to shelter. | The paint faces east on both sides; cut notches agree with downhill drainage. | Six Waymarks / Reported by / Herbalist |
| `adv_split_oak_nursery` | Split-Oak Nursery | -727 66 -445 | 16 | Knock on the split oak for hidden seed; they buried it under the roots. | Watering marks lead to a side rack; roots are living and should not be dug. | Split-Oak / Nursery / Reported by / Woodcutter |
| `adv_three_weights_yard` | Three Weights Yard | 2987 70 -33 | 16 | The heavy one is always marked on the left, even if it looks small. | The notch pattern matches three proportioned stone samples; old labels are deliberately out of order. | Three Weights / Yard / Reported by / Farmhand |
| `adv_tide_mark_cellar` | Tide-Mark Cellar | -103 63 1477 | 16 | Goods below the black line stay dry. | Shell residue sits above the dark line in the unused lower bay; current stores are above both lines. | Tide-Mark / Cellar / Reported by / Salt carrier |
| `adv_trembling_bridge_house` | Trembling Bridge House | -1085 68 1577 | 16 | Half the bridge shakes. Don't cross any suspended route. | Movement is the short inspection-house plank; pinned dry substitute walk never spans water. | Trembling / Bridge House / Reported by / Bridge-minder |
| `adv_under_ice_cache` | Under-Ice Cache | -2003 63 -3309 | 16 | There's a chest directly under the ice. The trail will take your weight. | Visible checks and dark thaw line rule out ice walking; the dry side cache mirrors the diagram. | Under-Ice Cache / Reported by / Cold courier |
| `adv_warm_stone_bath` | Warm Stone Bath | 637 70 893 | 16 | The warm steps only accept travelers carrying silver. | Sunlight stripe aligns on dark rock; the reserved route is based on depth and sunlight, not payment. | Warm Stone Bath / Reported by / Travel healer |
| `adv_white_chalk_toll` | White Chalk Toll | 747 78 741 | 16 | There's a fee shown at the old stone seat. Pay before the gate. | The tally is axle width, not money; door stones are an entry demo, not controls. | White Chalk / Toll / Reported by / Cart guide |

## Left for the next pass

- **Structure verdicts for the 32 adventure sites** (improve / remove purposeless): not done in this pass; each needs a
  look at its build (programs `world/build/programs/adventures/<id>_*.json`).
- **Amrita** (inside look underground) and the **receipt sites** (dwarf village, Lake Siss / lizardmen, orc camp, ogre
  ruin, sealed court, Wayfarer's and Rookie camps, old well, extras): not started in this batch.
