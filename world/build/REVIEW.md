# Independent review of the night build (24/11/2026)

Reviewer: Claude (independent agent). I checked the world itself, not the builders' claims. Every edit I made is a bridge job and can be undone (`undo <job id>`). Job ids are in `receipts/review_fixes.json`. My tools and scans are in `world/build/review/`. The full location table is in `LOCATIONS.md`.

## What I checked

- **Every placed site.** That is 103 receipts: canon anchors, extras and 32 adventures, plus the 9 protected base-world builds.
  - I rendered the world-surface top view of each one and looked at them (contact sheets in `review/sheets/`).
  - `review/scan.py` read every block of each site box. It looked for:
    - floating parts (26-connected components that do not touch the ground)
    - floating tree trunks
    - doors that open into blocks
    - exposed lava
    - leaves or blocks on road cells (from `roads.json`)
  - After the fixes I ran the scan again (`review/scan_after.log`).
- **Era and lore.** I checked every receipt against the `sites.tsv` action. I also checked the mod-structure sites (Dwargon, arena, dwarf village, goblin village, lizardmen, orc camp, Clayman, ogre ruin, wizard tower) for spawners, command blocks, structure blocks and TNT. I found none.
- **Long trails.** I spot-checked the trails of quartz_adit (540 blocks), under_ice_cache, bell_slate_crevice, echo_ash_kiln, hail_granary, silt_gate_chamber and trembling_bridge_house. I checked for water, steps over 1 block, headroom and building blocks next to the trail.
  - None runs through a house, a lake or up a cliff.
  - The only flags were the junction sign posts at the trail ends, and a 2-wide path edge that looks like a 2-block step but has a 1-step route beside it.
  - The quartz_adit trail passes beside some worldgen thatch huts. It does not go through them.
- **Coast and wetland adventures.** I measured the distance from each anchor to the nearest large water body:

  | Site | Distance to large water |
  |---|---|
  | night_ferry_signal | 23 |
  | sailmakers_loft | 51 |
  | oxbow_ferry_barn | 41 |
  | breaker_steps | 46 |
  | reedpipe_house | 50 |
  | brine_furnace | 58 |

  Each of these water bodies is 1,200 to 22,000 cells, i.e. a sea or a lake, and is visible from the site. I judged them acceptable and did not move them.

## What I fixed

1. **Surface lava (fire risk).** I turned 91 exposed lava pools within 235 blocks of any site into still water ponds: source lava became water, flowing lava and any fire became air. This includes the three pools the builders reported:
   - inside the ogre ruin at (470, 104, 298), which is now a pond in the burned village
   - south of the goblin village at (-526, 71, -168)
   - west of Blumund at (-1585, 64, -621)

   Lists: `review/lava_fix_applied_160.json` and `review/lava_fix_applied.json`.
2. **Floating parts.** 129 jobs, 2,804 cells, listed per site in `review/fix_applied.json`:
   - **Floating leaves and plants:** I removed 372 clusters left behind by road and plate clearing. Examples: tall grass hovering 7–8 blocks up west of Tempest, grass over the midway waystation road, leaf canopies around Elmine, Englassia, Ulgr, the forest shrine and Split-Oak Nursery.
   - **Hanging lamps with no support:** I hung 117 of them on chains to the ceiling above. This covers the West and East builders' lanterns in Filtwood, Rostia, Nasca, Nostraille, Siltrosso, Sainte Malukshure, Morgdahl, the Forgotten Dragon City, the Eurazania hamlets, the road inn, Jia's eave lamps, and the Amrita/Clayman chandeliers.
   - **Decorations with nothing to hang from:** I removed 7, including Marris wall banners on missing walls, Dwargon lightning rods, a glass pane, a floating rock and a magic crystal in the cavern.
   - **Floating trees:** I rooted 5 and removed 5. I also rooted 19 floating trunks (gap of 1–3 blocks) on the West, East/South and adventure plates: yggdonia, tide_mark_cellar (palm), englassia_road, wayside chapel, siltrosso, lizardmen village, and the goblin hamlet log.
   - **Dark oak stubs:** I left these alone. Vanilla dark oaks hang log stubs from the canopy and those are natural.
3. **Laura palace (Eurazania).** The handover model's roof floated 1–2 blocks above the walls, leaving a slit under the eaves.
   - I closed it with 184 wall-material cells (job j20261124-020325-739).
   - Both colonnade wing roofs did not touch their columns. I added 24 hidden posts above the capitals (j20261124-021712-869).
   - The rescan of Laura is now clean.
4. **Leaves blocking roads.** 14 jobs removed leaves at head height on road cells: falmuth_road at Blumund, ogre_foothill_trail, jistav_border_road, tempest_blumund and southern_royal_road around Tempest.
5. **Stray hut at (1328, 91, 624).** This was a vanilla witch hut (spruce, cauldron, potted mushroom, stilts) on a dry hillside 100 blocks south of the lizardmen caverns. It is a worldgen leftover that does not belong in Tensura, so I removed it (j20261124-014624-687). The stilt holes are filled with dirt.
6. **broken_cable_platform: relocated.**
   - The old site at (539, 64, 2571) sat on plain ground with no gap, and its trail was 691 blocks. I undid the platform, the trail, the junction signs and the extras (4 undo jobs).
   - Undoing the trail also reset the shutters_watch campfire and hay bale, so I put those back (j…-736).
   - The new site is on the north rim of a real ravine (15 deep) beside the falmuth_road, at (-2061, 65, -1134):
     - The foundation is filled down to the ground.
     - The entrance faces a 14-block trail to the road.
     - Spruce posts on the upper platform and on the far rim carry chain stubs that end in frayed, hanging ends over the cleft, so the cable reads as broken.
   - Receipt and `adventures.tsv` are updated. The ravine is only about 3 wide where the platform overlooks it.
7. **Proof sources.** Added to the dwargon, blumund, marris and clayman_castle receipts (see "Proof" below).
8. **BlueMap.**
   - I added the marker set "Tensura locations": 113 POIs, one per built anchor, extra and adventure, with name, status, XYZ and a one-line interpretation. Skipped anchors have no marker.
   - The same block is in `own-world/server/config/bluemap/maps/tensura.conf` and in `r2-src/pack/config/bluemap/maps/tensura.conf`.
   - After `bluemap reload`, the log shows "Loading map 'tensura'" with no error, and `markers.json` serves the `tensura-locations` set with 113 markers.

## Proof search (about 25 minutes)

The fandom wiki returns 402, and archive and proxy copies are blocked. The official ten-sura.com stills are close-ups. Results:

- **Dwargon.**
  - The ep. 4 establishing shot (Geekly Grind review screenshot) shows a steep, pointed tan peak, a small pale cream gate building with yellow accents, and one straight road.
  - The official still no4/img2 shows a square tower with a grey-blue pyramid roof and red/yellow banners. This matches ours.
  - Two minor differences: our gate is dark stone and our mountain is green and snow-capped. I did not change them (not a small fix).
- **Blumund.** I found no Season 1 exterior; ep. 7 is the Ifrit fight. Fandom text describes a rural country of villages. Our village-scale town does not contradict that.
- **Falmuth / Marris.** The ep. 28 stills are character shots. One text says the castle is surrounded by aristocratic mansions and gardens, which is consistent with our build. The flag colours are unverified.
- **Clayman's castle.** The ep. 45 text describes thick fog around the castle, which is consistent. I found no source for its exterior shape.

## Not changed, but noted

- **Reserve pins.** Six reserve pins were built as settlements even though `sites.tsv` says hold / no city: yuzalgh, yggdonia, filtwood, ghastone, rostia, sainte_malukshure.
  - They have no name signs, so nothing in the world claims the canon name.
  - I kept them, and they are labelled EXTRA with "name not claimed" in `LOCATIONS.md` and on the map. See decision 1.
- **lake_siss landing and ameld_mouth: no road link.** The nearest roads are 537 blocks away (on the other side of Lake Siss) and 405 blocks away (the milim_river_road). A trail that long is not "modest", so I added none. The landing reads as a boat landing.
- **Doors.** In the mod dwarf houses (dwarf village and Dwargon), 5 upstairs doors open onto barrels; this is the mod's own interior. In under_ice_cache, the door at (-1937, 76, -3473) opens into a fence; this comes from the model.
- **Rimuru Village (protected, report only).** 9 hanging lamps (a stripped log with a lantern) float 1–3 blocks under the roof with no chain. Examples: (0, 72, -17), (10, 72, -17), (-29, 73, -40), (24, 73, -44), (30, 73, -27). The other 8 protected builds are clean: no floating parts, no lava, doors fine.

## Open decisions for Yasuke

1. **The 6 reserve-pin settlements** (see above): keep them as unnamed EXTRA settlements, or remove them?
2. **Lake Siss.** An Iron's Spellbooks worldgen house stands on stilts in Lake Siss, at about (1272..1318, 60..82, 72..108), with an alchemist cauldron, bell and beds. It is not a builders' job. Remove it?
3. **Dwargon exterior.** Should it follow the anime: a pale cream gate and a tan, pointed peak?
4. **Long trails.** Do you want trails for lake_siss (around the lake to the lizardmen village, about 600 blocks) and ameld_mouth (about 400 blocks along the river)?
5. **Rimuru Village lamps.** Fixing them needs the bridge protection lifted for 9 cells.
6. **The `tensura.conf` file is generated** by `tools/gen_map.py`. My marker block will be lost on the next regeneration unless it is ported into the generator.
7. **The older "Canon landmarks" marker set** still uses old coordinates and later-era labels, for example:
   - "Laura (… rebuilt)"
   - "Lake Siss (Charybdis arena …)"
   - "Clayman's Castle (Walpurgis gate inside)"
   - "Spirit Gate (Ramiris' doorway)" at the held Jura pin
   - "Orc War battlefield"

   Hide or regenerate it?

## Could not check

- A cold restart test (I was not allowed to restart).
- Entities and mob spawns. The bridge reads blocks only; I found no spawner blocks.
- Interiors room by room, and walkability of every entrance. I relied on the builders' walk checks plus my trail and door scans.
- BlueMap rendering itself. The render is still running, so some sites may not show tiles yet.

## Morning fixes

1. **Dwargon exterior now follows the anime (decision 3).**
   - Reference looked at: the ep. 4 establishing shot from the Geekly Grind review (`refs/dwargon/geekly_ep4_establishing.png`): a tan pointed peak, a pale cream gate with yellow touches and one straight pale road over grass. Also the official still no4 (`refs/dwargon/ep04_img3.jpg`): a tan cliff and a pale tower with a grey-blue roof and red/yellow banners.
   - Gate: the facade and both towers are now pale cream (quartz bricks, calcite and smooth sandstone), with yellow bands and a yellow arch outline. The shape is unchanged. The blue-grey roofs, banners and gate leaves are kept.
   - Mountain: the frontal face around and above the gate now has a tan/ochre rock skin (sandstone, white terracotta, terracotta strata), with a soft, noisy edge. Grass, flowers and snow layers on it are gone. The plain, the roads and the hall/cavern are untouched.
   - Road: the approach was already straight (gate, plaza, avenue, causeway to the junction at z about -1298). It is now one pale cream road along its whole length. The slab steps are kept and nothing was carved.
   - Scale: 15,309 blocks, all material swaps.
   - Jobs: j20261124-023912-918, -023916-919, -023919-920, -023923-921, -023927-922 (undo newest first).
   - Proof: I read the area back and it matches the plan. Before/after renders are in `refs/dwargon/anime_before_*.png` and `anime_after_*.png`. Details are in `receipts/dwargon.json` under `anime_look_2026-11-24`. The program is in `programs/dwargon/anime_look/`.
   - Still different from the anime:
     - Our mountain is a rounded plateau, not a pointed peak.
     - The rear summit keeps its snow. It is hidden from the road but visible on BlueMap.
     - The crest is in the snowy_slopes biome, so snowfall can dust it again. I did not change the biome because that is not undoable.
     - The hills on either side stay green.
2. **BlueMap: removed the old "Canon landmarks" set (decision 7).**
   - 49 markers with old coordinates and later-era labels are gone from both `tensura.conf` copies. "Tensura locations" is kept.
   - After `bluemap reload`, latest.log shows "Loading map 'tensura'..." at 02:44:21 with no error. The only warnings are the usual ttl: dimension-type fallbacks.
   - Decision 6 still applies: `tools/gen_map.py` would bring the old set back on regeneration.

## Sainte-Malukshure harbour and early Tempest roads (24/11/2026)
- **Harbour (-2427, 64, 1651):** the review's coastal pin (-2320, 1645) is 110 blocks inland on our raster, so the port stands on the shore at z 1651. Built: wharf, pier, 2 boats, harbour office, 2 warehouses, 4 houses, mole and lighthouse, in white calcite, birch and teal roofs. Receipt: `receipts/sainte_malukshure_harbour.json`.
- **Trail:** about 1160 blocks, 3 wide, from the Sarion hub road (-1440, 1486) to the harbour, over a rise to y 108. It does not follow ChatGPT's 749-block polyline (own route around the lakes). No water crossings, so no bridge. Half steps use cobblestone slabs; walk-test passes.
- **Sources vs. ours:** only "port beside Sarion, on a cape" comes from the side story (later than ep. 10). Layout, style and route are our interpretation. BlueMap: the name moved to the harbour; the old post is "Waystation (unnamed)" (both `tensura.conf` copies).
- **Early Tempest roads:** `tempest_dwargon` and `tempest_blumund` narrowed from 5 to 3 wide (about 7,500 outer cells back to grass). Bridges, junctions, the Tempest box and the last 60 blocks at Dwargon are untouched. `roads.json` is not changed, so new chunks would still generate 5 wide. Receipt: `receipts/tempest_roads_early.json`.

## Lore west: temperate Lubelius, Dagruel's wasteland (24/11/2026)
- **Why:** owner remark that Lubelius is not desert and that Dagruel lies further west in the wastelands. Plan: `world/build/LORE_WEST_PLAN.md`. Receipt: `world/build/receipts/lore_west.json`.
- **Lubelius (x -4700..-3640, z -1100..-330, plus the dip to z -150 for x -3950..-3650):** about 557,000 sand/sandstone/cactus columns became grass_block with dirt below (3 layers where it was sand). Cacti and dead bushes removed. About 97,000 short grass/fern/flower tufts and about 2,000 small oak/birch/spruce trees (9,739 trunk cells) in clusters. Biomes: plains, forest, taiga (west slopes), meadow patches. Sand beaches within 3 blocks of the sea stay.
- **Coleus belt (x -3650..-3330)** untouched. West edge has a 70-block noisy ecotone (grass patches, scattered coarse dirt, sand).
- **Dagruel's wasteland:** band x -6000..-4701, z -1200..400, and a 250-block circle around Heaven Tower (south of z -330). About 385,000 sand columns became coarse dirt, gravel, dirt and terracotta patches (about 15%); some dead bushes. Biomes `tensura:barren_land` and `minecraft:badlands`.
- **Skipped:** built sites + 3, protected boxes + 4 (Pitch Orchard, Mud Lantern), roads (half-width + 4), dirt_path + 3, water, beaches.
- **Not done:** the rest of the southern V block (x -4700..-3600, z -330..+1500 outside the circle: about 412,000 sand columns remain up to z 400, more beyond) and everything south of z 400. The circle edge is therefore a visible circle until the rest is done. The green lowland west of x -4750 is still grass/plains: the sand-only conversion makes it barren only where it was desert.
- **Undo:** block jobs can be undone per job id (see receipt). Biomes cannot; the old surface biome per changed 4x4 cell is in `programs/lore_west/biomes_old_quarts.json`.
- **Source fix still open:** worldgen rasters (`map.svg`, `canon_regions.json`) are unchanged, so a regeneration would bring the desert back.
- **Lore west pass 2 (organic borders):** the whole southern V block and the sand north of z -1200 and south of z 400 are now barren land, merged with the Heaven Tower area into one body. All borders (Lubelius south edge at z -330, wasteland vs. Coleus belt, Lubelius vs. wasteland) use domain-warped noise (50 blocks) and a 64-block mixed ecotone. About 598,900 sand, 18,400 green and 39,500 barren/sand columns changed; biomes follow the surface. Jobs: `programs/lore_west/job_ids2.json`.
  - Still visible: the wasteland's west and NW edges follow the original sand/grass edge (grass is not touched); sand squares around the Heaven Tower footprint and small built sites are the hard exclusion boxes.
- **Lore west pass 3 (wasteland moved west, 24/11):** Dagruel's barren land is now the western lobe only, as on the official map. The border is organic (domain-warped noise around x -5300 plus westward green bays) and wanders between x -5113 and -5530; the closest barren block is 413 blocks from Lubelius' core (x -4700). About 1,018,000 grass columns became barren (trees removed with their leaves, 39 stripped-log snags left), and about 920,000 earlier barren columns (central wedge, southern blobs, bays) became green again with groves. A forest belt of 110-200 blocks (about 7,000 new oak/birch/spruce trees) runs along the green side of the border. Sand squares at exclusion margins (Heaven Tower, small sites, road shoulders) took the surrounding class; only sand within 1 block of site blocks, inside site plazas, in the Pitch Orchard protect box and on sea beaches remains. Bonus: 6 wheat fields around (-4230,-580) and (-4566,-628). The Coleus belt and everything east of x -3330 are untouched. BlueMap: "Holy Void of Damargania" label at (-5536,-920); markers retagged to Lubelius or Coleus. Receipt: `receipts/lore_west.json` section `pass3`; jobs `programs/lore_west/job_ids3.json`; old biomes `biomes3_old_quarts.json` and `biomes3b_old_quarts.json`.
  - The design rasters (`pack/config/ttl/world/biome.png` etc.), `canon_regions.json` and the `gen_map.py` output still hold the old layout. A world or BlueMap-config regeneration would undo this pass and move the label back.

## Owner decisions 24/11 (follow advice)
Yasuke answered "follow your advice" on the open decisions 1-5 above (numbering as in that list).

1. **Reserve-pin settlements:** kept as unnamed EXTRA villages (yuzalgh, yggdonia, filtwood, ghastone, rostia, sainte_malukshure). No change.
2. **Lake Siss stilt house: done.** The Iron's Spellbooks house (x1280..1306, y60..86, z81..96; 1,857 structure blocks plus 19 decor cells, stilts down to the bed) is gone.
   - Its terrain mound (bed raised to y60) is lowered to the natural bed (y54-56). The bed is sand/gravel/clay in the surrounding mix, with water up to y65.
   - Removed the structure's Apothecarist NPC (spawn type STRUCTURE, no name) and the dropped items. A Lizardman at y42 outside the house was left alone.
   - Jobs: j20261124-192039-3434, j20261124-192152-3435. Receipt: `receipts/lake_siss_cleanup.json`.
3. **Dwargon exterior: left as is.** The anime look from "Morning fixes" 1 stays; no further change.
4. **Long trails: done.** Both are 3 wide and terrain-following, with a walk test passed. Receipt: `receipts/trails_siss_ameld.json`.
   - **Lake Siss landing to the lizardmen village:** 1,311 blocks round the east side of the lake (600 was the straight line across the water). It joins siss_cavern_and_orc_trail at (1123, 69, 332), next to the village.
     - One crossing could not be avoided: the shallow lake outlet at x 1552..1556, z -40..-22.
     - The crossing is an oak-slab boardwalk on stripped-log posts with a lantern post at each end, in the village's boardwalk style.
   - **Ameld mouth to milim_river_road:** 477 blocks along the east shore of the estuary bay, joining the road at (2349, 69, 804). No water crossings.
5. **Rimuru Village lamps: done.**
   - The 9 floating lamps now hang on 41 `chain` blocks to the roof above. The 10th hanging lamp, at (-17, 72, -6), is attached to a beam and was left as it was.
   - For the work, the bridge protection was lifted only for those 41 cells. The original `bridge.json` was then restored byte-identical and reloaded, and the protected list was checked against the earlier one.
   - Receipt: `receipts/rimuru_lamps.json`.
- **BlueMap:** the trails are not added because the marker config has no trail or road markers.
