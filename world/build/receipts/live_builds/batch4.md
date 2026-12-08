# Live builds review, batch 4 (29/11/2026): the eight weak adventure sites rebuilt, Laura farm village filled

Same safety as batches 1-3: capture with `/ttlcapture` first, pieces of at most 32,768 cells placed with
`place template` (fresh names `b4<site>N_*`), nobody online for every placement, read back on a fresh capture,
dropped items swept afterwards. Road cells (`dirt_path`, and the trail / ring / street cells at each site) were locked
and never edited. The server restarted for a deploy halfway (after lantern coast station): every site placed before
it was captured again afterwards and read back unchanged (`*/rs1*.index`). Captures: `b4_<site>/before`,
`new_before` (the new spot of a moved site), `after` / `new_after` / `old_after` (all `.nbt` out of git).

Each site keeps its lectern with the clue book (the book of the old lectern, the broken curly quotes stripped), and its
junction sign. The old in-site signs ("Spoor / Doel / Uitweg") are gone with the old models; the lectern carries the
clue. Moved sites: the old model was removed with `advremove.py` (footprint back to terrain, extras out, lectern
out), the new build placed by the water. Hook centres in `batch3.md` now point at the new builds (radius 16 still
holds the lectern).

## The eight sites

| Site | New design | Moved? old -> new centre | Cells (read back) |
| --- | --- | --- | --- |
| Sandglass Foundry | walled desert glassworks: brick beehive furnace (lit fire inside) with a 3x3 chimney to y 82, the cooling chute running from the furnace mouth into a sunken display bin of bright dyed grit (yellow / orange glass, concrete powder, red sand) behind an iron grate, broken coloured shards beside it, a flat-roofed sandstone workshop with sieves and pane racks, sand heaps, quench trough, crates; gate pillars with lanterns where the trail arrives | no; centre -3549 70 -561 -> -3538 70 -547 (build centre) | 1,705 (1,705) |
| Cairn of Crosswinds | round dry-stone terrace on the slope: a 13-high tapering cairn whose capstone has a double notch facing north, the two paired sighting stones 20 blocks north on the rise, a compass ring of eight standing stones (north tallest), the round sundial disc with its gnomon (the "round stone"), the flat stone seat, a windbreak arc with a lean-to and cold fire | no; 343 69 2151 -> 356 69 2161 | 1,529 (1,529) |
| Root Culvert | an earth bank crowned by a big old oak; a low stone-arched culvert runs north (trail / road side) to south through it; iron grate with trapped leaves at the inlet basin, stone flow grooves and the water running south into a reed pond; roots hanging over the inlet headwall; the raised stone service ledge with a rail climbs over the bank (the public route) | no; -1305 74 1811 -> -1292 74 1822 | 5,241 (5,236; 5 decor cells popped: two sugar cane, hanging roots, grass) |
| Silt Gate Chamber | on the river bank: a masonry leat cut from the river into the bank, entering a stone gate chamber with a deepslate roof; inside the railed well over the leat, the timber sluice gate with chains to its winch, the "bricked-up" upstream gate arch that is silt (mud, clay, gravel) up to a clean smooth-stone overflow line, the switching bench with levers and a glazed-tile diagram; the silted upstream pond behind; stone steps and a quay on the river | yes, ~75 east; -3185 76 -707 -> -3112 77 -725 | 3,184 (3,180; 4 cells at the bank took river water); old model 820 (820) |
| Trembling Bridge House | at the head of the lake's north inlet: the bridge-minder's house on the rock fin of the east bank, a sagging spruce suspension bridge (deck dips 3) on dark-oak pylons with chain cables and suspenders over the flooded inlet, the loose inspection plank (trapdoor over a gap) at the bridge entry, and the pinned plank walk with stakes and lanterns round the dry head of the inlet to the west bridgehead | yes, ~130 north-west; -1085 68 1577 -> -1220 72 1506 | 1,398 (1,396; the west door popped and was placed again, 2/2); old 601 (601) |
| Night Ferry Signal | on the shore of the bay: the watch hut, a 3x3 timber signal mast with ladder and a yardarm carrying the two fixed hanging lanterns, the painted signal board of old watch pairings at the waterline, the empty 3-wide ferry jetty into deep water with two lantern posts at its head, beached skiff hull, cold beacon basket | yes, ~35 north; -665 63 -681 -> -663 63 -702 | 1,513 (1,513); old 752 (752) |
| Under-Ice Cache | on the frozen shore: the bait chest lies visible under clear ice, ringed by white crack lines (packed ice); a dark lead (deepened water over a mud bed, under the ice so it cannot freeze over) meanders between it and the shore towards the open sea; red-flag stakes along the ice edge; on dry land the courier's cache hut with the real cache, a tile diagram of the ice, the lectern; sled, drying rack, lantern post | yes, ~40 south; -2003 63 -3309 -> -1994 63 -3268 | 891 (891); old 1,004 (1,004) |
| Lantern Coast Station | on the headland by the bay: a banded stone light tower (calcite / diorite bands) with a glazed lantern room (sea lantern, lanterns) under a copper cap and a railed gallery, the keeper's hut, the low front and tall rear range posts with red-white-red daymarks and lanterns that line up over the tide, and across the shallow bay the pale calcite / quartz outcrop that throws the false blink | yes, ~55 south-east; -441 63 1285 -> -410 63 1332 | 1,365 (1,362; one gravel cell from the roof eave fell, fixed by the spur below); old 652 (652) |

Small fixes after placing: lantern coast: the hut door faced a small water inlet; a 3-wide gravel / coarse dirt spur
from the road edge to the door (x -417..-415, z 1322..1326, road cells untouched; 14/14). Trembling bridge: the west
door placed again (`b4tbh2`). Lectern books read back at all eight new lecterns (title + 3 pages); no lectern is left
at the old spots.

## Trails for the roads agent

| Site | Trail to lay | Old trail |
| --- | --- | --- |
| silt_gate_chamber | from the junction (-3166 73 -633) / old trail end (-3173 77 -684) east-north-east ~70 blocks to the chamber's door path (-3113 77 -716; gravel path z -719..-716) | ends on grass at the old spot; let it fade or take it out |
| trembling_bridge_house | from the road at its south edge (~-1211 72 1483) south ~14 blocks to the coarse-dirt marks north of the house (-1213..-1210, 1497), then round the house's west side to the west door / plank walk (-1216 73 1503) | the 99-block trail from the junction sign (-1070 72 1484) to the old spot now leads nowhere; take it out. The junction sign is kept where it is (140 blocks east on the same road); suggest moving it to the new trail head |
| night_ferry_signal | extend the existing trail from its end (-654 63 -659) ~30 blocks north to the hut path (-661 63 -684) | the extension replaces it; the old end lies on grass |
| under_ice_cache | extend the existing trail from its end (-1981 63 -3297) ~15 blocks south-west to the hut path (-1996 63 -3287) | as above |
| lantern_coast_station | none needed: the spur (x -416, z 1323..1326) joins the coast road right at the junction sign (-419 64 1317); turn it into a trail cell if wanted | the 20-block trail north of the road (-419 1317 -> -430 1307) ends on grass; take it out |
| sandglass_foundry, cairn_of_crosswinds, root_culvert | none: rebuilt where the trail already ends (gate / approach / inlet) | - |

## Laura farm village (1500 65 1600): filled as a beast-folk farm hamlet

**Choice: build, not clean up.** The live village is not empty: south of the cobbled street (z 1620..1700) stand the 15
houses, the plaza with the well and the fields. What read as "empty grass with two pale plates" is the old palace
green inside the gravel ring (x 1452..1567, z 1500..1624), ~110 x 115 blocks with only the kit well, two Tensura plots,
a haystack and the pond (the old lava pool). That space fits the place exactly ("rich farmland of Eurazania"), so it
became the farm half of the village. Laura's concept (palace under the needle peaks, terrace palace, straight road)
is 400+ blocks north (1340 108 1180) and was not touched.

What was built (12,589 cells, 14 pieces `b4lfv1_*`; captured `b4_laura_farm_village/before`, read back `after`):
- **Lanes:** the straight village lane continues the north path from the well south to the cobbled street
  (x 1505..1507), an east-west lane at z 1585..1586, a farm lane to the barnyard; lantern posts along them.
- **Fields:** a big fenced field (wheat / carrots / potatoes, water channels, scarecrow), a pumpkin and melon patch,
  two fields west of the lane (wheat / beetroot, potatoes / carrots), a carrot / beetroot field by the pond.
- **Barnyard:** the big timber barn (16 x 12, open double doors, hay along the back wall, hay loft, stalls, trough),
  a cattle paddock with shelter and troughs, a sheep pen, a pig pen (mud), a chicken run with its coop.
  Animals summoned and persistent: 4 cows, 5 sheep, 3 pigs, 6 chickens (8 counted with two that were there).
- **Farmhouses:** four mud-brick farmhouses with cobble bases, spruce roofs with a hay thatch ridge, brick chimneys,
  furnished (bed, table, furnace, barrel, lantern), each with a fenced kitchen garden; a granary on cobble piers.
- **Pond:** reeds, lily pads, a small landing with a lantern.
- Kept as they were: the kit well, the two Tensura plots, the haystack, the gravel ring, the gate plaza, the street.

Read-back: 11,962 / 12,589 of the main pieces; the rest is explained below (617 cells) and the bed / lantern fixes (8).

**Defect found: a stone sheet floating at y 150 over the north of the green.** One layer of stone, x 1440..1560,
z 1479..1520 (4,961 blocks), with a small spruce-plank platform and fence under its north edge (1490..1499,
1479..1485, y 146..151). Captured `b4_laura_farm_village/sky_before` (left in place). It is not a road, not part of
any receipt or concept I could find, and it shades the ground: crops cannot survive under it (they popped twice,
also after a sky-light refresh), and it makes the north strip dark enough for mobs. I did **not** remove it because
its owner is unknown; the north strip of the big field (x 1458..1498, z 1506..1513) became a hay meadow with drying
ricks instead, and the north fence got four lanterns (432 cells, read back 432/432). **Recommendation:** remove the
sheet (stone to air, one command per 32k cells) once whoever placed it confirms; the strip can then go back to crops.

## Left

- Roads agent: the five trails above (and taking out the three old trail stubs); optionally move the trembling bridge
  junction sign to the new trail head.
- Owner / coordinator: the stone sheet at y 150 over the Laura green (above).
- Receipts `adv_<id>.json` still hold the old anchors (the hook centres in `batch3.md` are the current ones).
- Code side: wire the hook rows with the new centres.

Scripts (scratch, not in git): `b4/b4lib.py` (capture world view, terrain level, tree removal, gable house, piece
writer with block entities, preview render) and one script per site (`sandglass.py`, `cairn.py`, `culvert.py`,
`siltgate.py`, `bridge.py`, `ferry.py`, `icecache.py`, `lantern.py`, `laura.py` + fixes).

## Follow-up (29/11): stone sheet and scripts

- **Stone sheet at y 150: still in place.** The coordinator relayed that no owner exists and that it may go; the
  removal (every non-air cell of `b4_laura_farm_village/sky_before` to air, ~5,020 cells, then read-back) was blocked
  by the session's permission check, so nothing was changed. It needs a go-ahead from Yasuke in person, or a session
  with that permission. Because the crops cannot survive in its shadow, the north strip of the big field
  (x 1458..1498, z 1506..1513) stays a hay meadow for now; the four north-fence lanterns stay (they also keep mobs off
  the green). Once the sheet is gone: farmland + wheat / carrots back in the strip, water channel at z 1509, keep two
  hay ricks.
- **Scripts saved** to `C:\ttl\scratch\build-tools\b4\` (`b4lib.py`, one script per site, the Laura scripts and
  fixes, `run.sh`, survey / heightmap helpers). They expect to run from the session scratchpad (`b4lib.S` and the
  `sys.path` entries point there); adjust `S` when running them elsewhere.
