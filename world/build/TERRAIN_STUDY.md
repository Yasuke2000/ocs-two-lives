# Terrain study: why R2's mountains look worse than the old map, and how to fix it (29/11/2026)

Read-only design study. Nothing in the world, the pack or the rasters was changed; nothing was committed. Owner
request (Yasuke, 29/11/2026): "mountains and stuff looked better in the past, so make sure to fix everything or learn
from the previous maps". Three more owner reports came in during the study and are covered in sections 6 and 7 and in
the plan: the wall and floating slab at (-4254, 154, -834), the region title at (-3563, 81, -349), and the biome at
(-3792, 87, -237).

## 0. Summary

**Diagnosis.** R2's land is two things glued together: a nearly flat plain and a few mountains that stand on it like
objects.

- 88 % of R2's land lies below y 80 and has a median local relief of 3.4 blocks per 144 blocks. On the old map that was
  55 % and 12 blocks. The foothill band (y 80 to 120) is 6.7 % of R2's land against 35.7 % on the old map.
- A mountain in R2 is one polygon with one peak value and a distance-to-outline profile. There are four ridge lines on
  the whole map, no valleys and no foothills outside the outline. From a y 150 cell the plain (y < 85) is 160 blocks
  away at the median; on the old map it was 304.
- Sheer walls are real terrain, not a Distant Horizons artefact. In the mountain zone (y >= 120) 5.2 % of R2's columns
  have a step of 9 blocks or more to a neighbour, against 0.7 % on the old map. For steps over 32 it is 0.96 % against
  0.01 %.
- The walls have three different causes, and the fix differs for each:
  1. **Raster cuts.** The mesa profile (Jia), site plates, lake basins (Great Holy Mountain: a 263-block rim up to
     138 high), road and ravine cuts.
  2. **3-D noise at factor 1.5** on rugged ground. In the Canaat about 60 % of the wall columns (55 % and 71 % in the
     two sampled regions) stand where the design raster has no step at all. This is also the "lumpy top".
  3. **Hand builds.** Laura's needle massif alone has more wall columns (about 18,700) than all raster-made walls in
     the sample together (about 5,200). The Sacred Mountain v2 box left a 4-block-thick, 92-block-long curtain of the old mesa
     standing at its east edge, with a floating slab on top.
- The striping comes from the surface. Every column gets a grass and dirt cap whatever its slope: 51 % of R2's steep
  columns (step >= 5) are grass-topped. On the old map 1.3 % were; its steep columns are 50 % gray terracotta and 18 %
  deepslate, painted by slope. Distant Horizons then shows each column's cap as a vertical bar.

**The screenshot.** I did not have the image, only its description. The best match in the data is the south face of
Laura's needle massif (x 1206..1478, z 932..1130): a 257-block wall, drops up to 180, flat ground at y 68 at its foot,
123 needle tops, and a face of stone with andesite streaks and tuff beds. That is a hand build made on purpose, not a
raster step. The other candidates are the Jia mesa ring and the Great Holy Mountain lake rim. Check the screenshot's
coordinates against section 2.3 before work starts.

**Three facts that shape the plan.**

1. The whole design box is already generated on live: 550 of 550 region files. A generator fix alone changes nothing a
   player sees.
2. `world/map.svg` is no longer the source of the rasters. The west was reworked by `source_sync` patches on 24/11 to
   26/11. Rebuilding the rasters from the SVG would move Lubelius and the Sacred Mountain back and undo those edits.
3. Regenerating terrain is not safe today (137 receipts, builds fitted to the terrain they stood on, players live
   since today).

**Recommended plan.**

| Phase | What | Where it acts | Time |
|---|---|---|---|
| 0 | Scan and render tools, protection mask, baseline numbers | repo only | 1 to 2 days |
| 1 | The owner's three spots; slope-based rock re-skin of steep columns (no shape change) | live, through the build bridge | 2 to 3 days |
| 2 | Sculpt the raster-made and noise-made walls into slopes with scree skirts, area by area | live, through the build bridge | about 1 week |
| 3 | Generator and raster fixes, then regeneration of untouched chunk tiles with pinned edges | repo, then offline | 1 to 2 weeks, owner decision first |
| 4 | Optional: Lerfing's Canaat as a height and material stamp | offline | owner decision (credit) |

Phases 1 and 2 fix what the owner sees on mountains. They do not fix the flat lowland: that needs phase 3, and it is
the largest part of "the old map looked better". Details in sections 5 and 8.

## 1. Method and limits

**Data.**

- R2 design rasters: `pack/config/ttl/world/height.png`, `rugged.png`, `biome.png`, `water.png`, `road.png`,
  `sites.png`, `index.json`, `canon_map.txt` (whole box, 4 blocks per pixel).
- Old map, whole: `design/data/lerfing/heights16.png` and `landmask16.png` (one sample per chunk, 271,899 land chunks).
- R2 live: 23 region files tar-streamed from `/data/world-ttl/region` on 29/11/2026 between about 17:00 and 19:00,
  while the server ran. One file (`r.-8.-2`) arrived truncated: 828 of 1,024 chunks were read.
- Old map: 7 region files from `/data/world-ttl.lerfing-20261129/region` (the Canaat, Dwargon, Tempest and its hills).
  One (`r.1.2`) arrived truncated: 969 chunks.
- Total download 402 MB, in `C:\ttl\scratch\terrain-study\live` and `C:\ttl\scratch\terrain-study\old`.

**Ground.** Per column the top block that is not air, fluid, snow layer, leaves, log or plant. Columns under water and
columns topped by an obviously built block (planks, bricks, stairs, glass and so on) are left out of the statistics.

**Limits. Read these before quoting a number.**

- The R2 sample was picked for the worst mountains plus spawn; the old sample for its highest mountains plus Tempest.
  Block-scale numbers describe those regions, not the whole maps. The whole-map comparison (section 2.1) uses the
  design raster for R2, not the live world, and in rugged zones the live world differs from the raster by a standard
  deviation of 15 to 22 blocks.
- The old map's custom trees and its builds are not always recognised as such. Its measured "walls" are mostly
  buildings (section 2.3), so its real cliff share is lower than the tables say.
- R2's lowland "walls" are a mix of cave mouths, ravines and buildings that I did not separate.
- I did not see the owner's screenshots.
- BlueMap was being re-rendered and was not used.

Scripts (numpy and Pillow, read-only) are in `C:\ttl\scratch\terrain-study\scripts`; renders and intermediate arrays in
`C:\ttl\scratch\terrain-study\out`. Section 9 says which ones to turn into repo tools.

## 2. Diagnosis: shape

### 2.1 Whole map at chunk scale: flat land with objects on it

Old map from `heights16.png`; R2 from `height.png` reduced to the same 16-block median.

| Measure (land only) | Old map | R2 design |
|---|---|---|
| Land area | 69.6 km² | 38.2 km² |
| Height, median / 90th / 99th percentile | 77 / 116 / 236 | 71 / 88 / 200 |
| Land below y 80 | 54.7 % | 87.9 % |
| Land at y 80 to 120 (foothills) | 35.7 % | 6.7 % |
| Land at y 120 and up | 9.6 % | 5.4 % |
| Slope at 16 blocks, median / 90th percentile | 0.113 / 0.504 | 0.025 / 0.294 |
| Columns with slope under 0.05 | 25.8 % | 80.1 % |
| Columns with slope 0.05 to 0.35 | 57.0 % | 11.5 % |
| Local relief in a 144-block window, median | 20.0 | 3.7 |
| Roughness (distance from the 80-block mean), mean | 1.82 | 0.60 |
| Lowland (y < 80): slope median, local relief median | 0.070, 12.0 | 0.023, 3.4 |
| Mountain zone (y >= 120): slope over 1 / over 2 | 10.9 % / 1.2 % | 15.6 % / 4.3 % |
| From a y >= 150 cell to the nearest y < 85 land, median | 304 blocks | 160 blocks |

The old map has a continuous slope distribution. R2 has two populations: flat (80 %) and steep, with almost nothing in
between. That gap is the "mountain placed on a table" look.

### 2.2 Where the generator makes it so

All references are to `tools/world/svg2rasters.py` and `mod/src/main/java/com/yasuke/ttl/world/`.

| # | Cause | Where | Effect |
|---|---|---|---|
| G1 | The base land is a ramp from the coast: 63 at the shore to 73.5 at 600 blocks inland, plus value noise of about 5.5 blocks at 256 and 64-block wavelengths | `base_height`, `coarse_base` | No regional elevation, no rolling country. `world/regions.md` asks for "lowlands 68 to 88, rocky shoulders 95 to 105" in Jura; the raster gives 63 to 74 |
| G2 | A mountain is a polygon; height depends only on the distance to its outline (`t = e / mx`, or `e / (e + dr)` with a ridge line), profile `t^1.5`, `sin` or the mesa step; the noise term is 5 % | `feature` | Contours run parallel to the outline. No ridges, spurs, valleys or drainage. Only 4 ridge polylines exist (Canaat, Sacred ridge, Khusha west, Laura) |
| G3 | The lift is zero outside the outline; hills fade over 64 blocks | `feature` | No foothills |
| G4 | Mesa profile `smoothstep(t / 0.3)` | `mesa` | Jia: 165 blocks of rise inside the first 30 % of the inradius, a ring wall |
| G5 | Site plates cut into higher ground over 8 blocks (`plateau`), or over `fade` (`clearing`) | `plate` | A sheer ring round any plate set into a slope. 39 % of the raster pixels steeper than 4 lie within 56 blocks of a plate |
| G6 | A lake takes its level from the lowest rim pixel and digs the whole polygon to that level | `lakes` | A lake drawn across a slope gets a vertical wall on the uphill side |
| G7 | Roads force the corridor to their profile and allow a 1:1 batter for 32 blocks; beyond that nothing | `roads`, `VALLEY` | Straight trenches and causeways with residual walls |
| G8 | Everything is computed on 16-block cells and upsampled, then stored at 4 blocks; the density is interpolated in 4 x 8 x 4 cells | `K`, `PX`, noise settings | Steep slopes come out as regular staircases aligned to the grid |
| G9 | Factor from ruggedness: 8 flat, 5 rolling, 3 hills, 1.5 alpine | `DesignTerrain`, `index.json` | At factor 1.5 the 3-D noise moves the surface by tens of blocks: blobs, overhangs and walls on top of a smooth pillow |

Attribution of the steep pixels of the design raster (land, slope in blocks of rise per block):

| Raster slope | Pixels | Live-terrain patch (Sacred Mountain v2) | Near a site plate | Road corridor | Lake or river rim | Plain mountain shape |
|---|---|---|---|---|---|---|
| over 1 | 38,327 | 10.4 % | 9.4 % | 15.9 % | 14.4 % | 49.9 % |
| over 2 | 9,853 | 21.5 % | 16.4 % | 6.5 % | 6.2 % | 49.4 % |
| over 4 | 2,303 | 8.5 % | 38.6 % | 9.5 % | 18.2 % | 25.1 % |

The steepest raster pixel is a 126-block step between two neighbouring pixels (slope 31.7).

### 2.3 Block scale: the walls are real

Step = the largest height difference to one of the four neighbours. 18 R2 regions (3.77 M land columns), 7 old regions
(1.66 M).

| Zone | Map | Share of land in zone | Step 0 | 1 | 2 | 3 to 4 | 5 to 8 | 9 to 16 | 17 to 32 | over 32 |
|---|---|---|---|---|---|---|---|---|---|---|
| y 62 to 80 | R2 | 63.9 % | 65.8 % | 29.7 % | 2.5 % | 1.3 % | 0.55 % | 0.16 % | 0.02 % | 0.03 % |
| y 62 to 80 | old | 23.1 % | 62.6 % | 35.4 % | 1.2 % | 0.6 % | 0.17 % | 0.06 % | 0.03 % | 0.00 % |
| y 80 to 120 | R2 | 12.3 % | 20.6 % | 53.2 % | 14.0 % | 7.8 % | 2.50 % | 1.16 % | 0.60 % | 0.17 % |
| y 80 to 120 | old | 21.0 % | 23.9 % | 59.6 % | 6.9 % | 6.6 % | 2.73 % | 0.32 % | 0.03 % | 0.00 % |
| y 120 and up | R2 | 23.7 % | 24.3 % | 42.0 % | 14.9 % | 9.5 % | 4.07 % | 2.43 % | 1.83 % | 0.96 % |
| y 120 and up | old | 55.9 % | 29.4 % | 61.5 % | 5.4 % | 2.1 % | 1.00 % | 0.44 % | 0.23 % | 0.01 % |

Old mountains are walkable: 91 % of their columns step 0 or 1. In R2's mountains that is 66 %, and 5.2 % are walls of
9 blocks or more.

**Which process made the walls.** Wall column = at least 12 blocks above its lowest neighbour.

| R2 region | Area | Wall columns in the design raster | Wall columns live | Live walls where the raster is smooth (step under 4) | Live minus design, standard deviation |
|---|---|---|---|---|---|
| r.0.-4 | Canaat west, Dragon's Nest | 1,456 | 4,386 | 3,135 | 15.8 |
| r.1.-4 | Canaat east | 145 | 5,656 | 3,101 | 18.3 |
| r.1.-3 | Dwargon gate | 109 | 2,645 | 2,251 | 7.9 |
| r.6.-3 | Great Holy Mountain | 2,570 | 3,662 | 2,232 | 9.7 |
| r.0.4 | Jia mesa | 349 | 2,022 | 1,136 | 5.0 |
| r.2.1 | Laura massif, north | 0 | 9,248 | 9,248 (hand build) | 13.4 |
| r.2.2 | Laura massif, south face | 129 | 9,508 | 9,320 (hand build) | 20.8 |
| r.-9.-2 | Sacred Mountain | 222 | 1,833 | 1,052 | 3.6 |
| Lowland regions (7) | Jura, Tempest, arrival, Lubelius | 0 | 690 to 1,953 each | all | 2.4 to 5.0 |

In the Canaat the live surface is on average 7 blocks above the design and 38 blocks above it at the 95th percentile;
46.6 % of the columns of r.0.-4 differ from the design by more than 8 blocks. That is cause G9, not a raster step.

**The worst walls, with coordinates** (live, 29/11/2026).

| Area | Box (x, z) | Size | Cause |
|---|---|---|---|
| Laura needle massif, south face | 1212..1468, 932..1126 | 13,650 wall columns, 257 long, drops to 180, top y 291 | Hand build `laura_v3` (123 needle spires). Intended, as the anime shows it |
| Great Holy Mountain, lake rim | 3320..3582, -1236..-1104 | 2,311 columns, 263 long, median drop 39, max 138 | G6: a lake cut into the volcano's flank |
| Canaat, Dragon's Nest shoulder | 314..721, -2019..-1773 | 4,472 columns in two walls, 197 and 247 long, drops to 94 | G9 mostly, G5 round the y 272 plate |
| Canaat interior | 155..316, -1798..-1538 | several walls 35 to 79 long, drops to 133 | G9 |
| Dwargon gate ravine | 718..749, -1535..-1420 | 255 columns, a straight 116-block wall, drop to 92 | Carve ravine (G7) |
| Dwargon forecourt | 744..846, -1510..-1375 | walls 69 to 86 long, drops to 54 | G5 and the carve |
| Jia mesa ring | ring round (220, 2430), e.g. 65..116, 2456..2554 | a 60 to 80-block band of 3 to 8-block risers all round, walls to 50 | G4 and G8 |
| Jia approach road | about x 145..220, z 2048..2360 | two straight parallel walls, steps 9 to 32 | G7: a straight road trench up the mesa |
| Sacred Mountain, east edge | -4217..-4210, -951..-860 | 247 columns, 92 long, 4 thick, drop to 79 | Leftover of the v1 mesa (section 6) |
| Sacred Mountain, summit crag | -4361..-4292, -909..-830 | 454 columns, drops to 66 | Hand build, intended ("drops almost vertically for about 30 blocks") |
| El Dorado volcano | about -4864..-4352, 3072..3584 | raster only (not sampled live): 255 pixels steeper than 2 | G2 dome, G5 |
| Ulgr Nature Park plateau | about -1024..-512, 2048..2560 | raster only: 161 pixels steeper than 2 | G5: a plate at y 111 |
| Khusha spires | about -1536..-1024, 768..1280 | raster only: 56 pixels steeper than 2 | G2 |
| Laura quarter terraces | 1440..1534, 1480..1520 | 229 columns, 95 long, drop 86 | Hand build |

The old map's walls are not terrain. Of the cells exposed on its "wall" faces round Dwargon (x 1736..2040,
z -1023..-830), 96.5 % below the top four blocks are air: these are roofs and overhangs of buildings. R2's faces are
solid rock: 63 to 83 % stone.

### 2.4 Lumpy tops and staircases

- Ruggedness 0.6 and up gives factor 1.5 to 3. Measured standard deviation of live minus design: 15 to 22 blocks where
  rugged is 0.3 and up in the Canaat, against 2.4 to 5 in the lowland. The designed surface is a smooth pillow, so all
  visible detail on a peak is this noise: rounded blobs, not ridges.
- On the Jia wall the step map shows parallel north-south stripes four blocks wide with 3 to 8-block risers
  (`C:\ttl\scratch\terrain-study\out\r2_r.0.4_step.png`). That is the 4-block raster and noise cell (G8).

### 2.5 The lowland

R2's lowland is flat and holed. Flat: see 2.1. Holed: vanilla caves and carvers are active, so each lowland region has
690 to 1,953 wall columns where the design has none, and ground as low as y -29 is open to the sky (for example
(208, 312) with an 85-block drop, (98, -542) with 76, (498, -27) with 89). Some of these are next to the roads from
the arrival point to Tempest.

## 3. Diagnosis: surface, vegetation, water

### 3.1 Materials: where the stripes come from

Top block of land columns, sampled regions.

| | All land | Steep columns (step >= 5) |
|---|---|---|
| R2 | grass 78.3 %, stone 10.0 %, snow block 4.1 %, dirt 2.0 %, moss 0.9 %, coarse dirt 0.8 %, sand 0.8 %, gravel 0.7 % | **grass 51.1 %**, stone 34.2 %, andesite 3.7 %, snow block 2.4 %, tuff 1.9 % |
| Old | grass 34.2 %, gravel 17.3 %, clay 13.6 %, mycelium 7.9 %, stone 5.4 %, tuff 5.0 %, lava 4.5 %, light gray terracotta 4.1 %, gray terracotta 2.1 % | **gray terracotta 50.5 %**, deepslate 17.8 %, gravel 6.2 %, mycelium 3.6 %, andesite 3.1 %, basalt 2.3 %, grass 1.3 % |

R2 uses vanilla surface rules, which depend on the biome and not on the slope. The exposed face of a wall column is
therefore a grass block, about three dirt, then stone:

| Wall | Top four blocks of each face | Below |
|---|---|---|
| Canaat (513..721, -2019..-1773) | stone 43 %, dirt 33 %, grass 14 % | stone 83 %, air 10 % |
| Jia west wall | stone 51 %, dirt 27 %, grass 12 % | stone 48 %, deepslate 21 %, air 15 % |
| Great Holy lake rim | stone 56 %, dirt 18 %, snow 11 %, grass 7 % | stone 83 %, air 8 % |
| Laura needles (hand build) | stone 61 %, andesite 19 %, tuff 10 %, moss 7 % | stone 63 %, andesite 20 %, tuff 10 % |

Each column's cap sits at a different height, so a staircase wall reads as vertical bars of grass, dirt and stone.
Distant Horizons (in the pack, both sides, with a server view distance of 8 chunks) is how players see mountains, and
its columns exaggerate exactly this. There is no terracotta in R2's generated terrain; what looks like terracotta in a
LOD is dirt, or tuff on Laura's face.

The "air" share below the caps is cave openings in the walls.

### 3.2 Biomes on the relief

- The biome raster follows polygons and region defaults. `minecraft:plains` covers 36 % of the raster's land at design
  y 80 to 120 and 35 % at y 120 to 160. Live, the Canaat sample regions are 32 %, 65 % and 91 % plains. Hence grass on
  steep flanks and trees on mountains: canopy cover is 2 to 18 % in R2's mountain regions against 0 to 2.5 % on the
  old map's bare rock.
- Peaks are chosen by height and ruggedness thresholds (`PEAKS`), so the snow line and the rock line follow the
  polygon, not the relief.
- Site plates carry their own biome as a hard disc. Thirteen plated sites differ from their surroundings. The visible
  ones: Great Holy Mountain (a plains disc of r 80 at y 244 inside snowy slopes: a green circle in the snow,
  `C:\ttl\scratch\terrain-study\out\r2_r.6.-3.png`) and Dragon's Nest (stony peaks at y 272, plains round it).

Section 7 covers the biome reports in the west.

### 3.3 Vegetation

R2's lowland forest is vanilla dark forest and forest with 56 to 82 % canopy cover, uniform across whole regions. The old
map's Tempest region had 47 to 64 % with clearings, mixed ground (podzol, coarse dirt, mud) and its own tree models.
`tools/lerfing/forests.py` already plants giants and understory in rings; it was written for the old map and is not
used on R2.

### 3.4 Water and coasts

- Rivers are flat reaches with steps of 1 to 2 blocks every 40 to 120 blocks and 1:1 valley walls of at most 32
  blocks. They have no floodplain and no meanders at block scale.
- Lakes: see G6. Only one lake (Great Holy Mountain) shows a high wall in the sample; check the others against the
  relief they span.
- Coasts rise 1.5 blocks in 16 and then join the ramp. The coastline wiggle is 24 blocks. There are no cliffs, dunes
  or headlands unless drawn. I did not compare coasts with the old map in detail.

## 4. What the old map did better

Lerfing's map is a WorldPainter sculpt. What can be measured and copied:

1. **Continuous slopes.** 57 % of its land has a slope between 0.05 and 0.35. Mountains start far out: 304 blocks from
   y 150 down to the plain.
2. **Ridges and valleys at every scale.** Roughness at 80 blocks is three times R2's. In the renders
   (`old_r.3.-3.png`, `old_r.4.1.png`) the massif is a branching ridge system with valleys between; R2's is a pillow
   with contour rings (`r2_r.2.1.png`, `r2_r.0.4.png`).
3. **Slopes you can walk.** 91 % of mountain columns step 0 or 1. Real cliffs are short and rare.
4. **Material by slope and height.** Rock where it is steep, scree mixes on mountain flanks (gravel, clay, tuff,
   mycelium, light gray terracotta), grass on only a third of the land. `design/decisions.md` (19/11, "Dwargon v7")
   already holds a measured palette of his Canaat: gravel 42.9 %, clay 17.6 %, mycelium 12.5 %, tuff 10.2 %,
   cobblestone 7.3 %, stone 7.2 %.
5. **Bare mountains, varied forest.** No trees on rock; clearings and mixed ground in the forest.
6. **Rolling lowland.** Local relief 12 blocks per 144, against 3.4.

What R2 does better and must keep: the layout is ours and matches the canon map, sites and roads are graded and
walkable, the sea, rivers and lakes are level, and there are caves and ores.

## 5. Fix options

### (a) Sculpt passes on the live world

A height-field tool: read the surface, compute a new one, write the difference as bridge jobs.

- **Operations.**
  - *Re-skin* (no shape change): steep columns lose their grass and dirt cap and get rock beds; scree at the foot;
    grass only where the slope allows it. `world/build/programs/sacred_mountain_v2/terrain.py` already does layered
    rock, scree, re-skinned faces and filling caves near the new surface.
  - *Talus relaxation*: limit the slope (for example to 1.2) outside masks marked "keep cliff".
  - *Skirt*: grow a foot outward from a wall (new height = the largest of the old height and neighbour height minus
    slope times distance), with ridged noise so it forms spurs and gullies instead of a cone.
  - *Bench and batter* for road and plate cuts.
  - *Plug* cave mouths in walls and near roads.
- **Channel.** The build bridge on the running server (48 x 48 tile jobs, undo per job, time budget per tick), or
  offline region edits with the server stopped. The bridge is the right default: it has undo, zones and a `protect`
  list.
- **Effort.** Tool 3 to 5 days (reuse `sacred_mountain_v2` and `tools/forge/program.py`). Each area: an hour or two of
  run and review. Volumes are small for the bridge: the Great Holy rim needs on the order of 200,000 blocks; the bridge
  placed a 1.44 M-cell job in 17 s.
- **Risk: medium.** Trees left floating or buried, fluids released, caves opened, light updates, a wrong mask
  touching a build. All are checkable before placing (the Sacred Mountain job ran such checks).
- **Limit.** It does not scale to the lowland (34 km² of flat land).

### (b) Generator and raster fixes

- **What to change.**
  - Relief: regional base elevation and rolling noise per region; mountains from a ridge network (medial axis of the
    polygon plus spurs) with domain-warped distance; an apron outside the outline that decays over 150 to 300 blocks;
    a final slope limiter on the height raster except where a `data-cliff` attribute allows a wall.
  - Cuts: plates, lakes and roads blend with a slope-limited batter. `map_check.py` should fail a lake whose rim
    spans more than a set relief.
  - Density: raise the alpine factor from 1.5 to 3 or 4 and put the roughness into the raster, where it is
    deterministic and can be previewed. Keep jaggedness for crests only.
  - Surface: a feature-stage re-skin (`ttl:design_surface`, like `DesignRoadFeature`) driven by the raster slope and
    height, so no neighbour chunks are read.
  - Biomes: mountain biomes by slope and height, feathered borders, no hard site discs.
  - Optional: a droplet erosion pass over the raster (numpy; `check_sync.py` already uses numpy in `tools/world`).
- **Effort.** 1 to 2 weeks including calibration. `DesignSelfCheck` and `compare_design.py` (ground within 0 to 2
  blocks at 36 of 38 sites) must stay green.
- **Risk to live: none. Visible gain on live: none.** All 550 region files of the design box exist. The work pays
  only through (c), or on a later reset.
- **Precondition.** The raster build must become `svg2rasters` + `source_sync/apply.py` + the new relief pass, with a
  gate that proves bytes are unchanged wherever nothing was meant to change. Today `index.json` itself says: "a
  svg2rasters/build.py --apply run would undo them".

### (c) Regenerating terrain offline and replaying the builds

- **Whole regions: not safe, and I do not recommend it.** Builds were fitted to the terrain they stood on (podiums,
  stairs, surveys read from the live world); several rasters were patched from live captures; players have been
  building since today.
- **A safe variant: tile regeneration with pinned edges.**
  1. Build a keep-mask: receipts, roads, water, claims, any chunk with a non-natural block or `InhabitedTime` over 0,
     each with a margin.
  2. Make the new height raster equal to the old one inside the mask and over a blend band of about 64 blocks round
     it; free elsewhere.
  3. On a copy of the world, delete only chunks that lie fully outside the mask and the band (and their `entities` and
     `poi` data), let the improved generator fill them, verify, and swap the files while the server is stopped.
- **Gain.** Native terrain quality (caves, ores, trees, structures) over large areas, including the lowland.
- **Effort.** (b) first, then about a week for mask, tooling and one pilot region.
- **Risk: high if the mask is wrong** (anything not recorded in a deleted chunk is gone), so it needs backups, a
  dry run and an owner decision. Tensura villages and other structures in regenerated chunks may come out differently.

### (d) Importing or adapting terrain from the old map

- **Not as chunks.** The layouts differ and there is no single offset: Tempest moved by (-1720, -900), the Dwargon
  gate by about (-1100, -790).
- **As a stamp.** Read the old ground height and top material for a massif, translate, scale and warp it onto the R2
  polygon, pin the R2 sites and roads, blend the edge, and use it as the target of (a) or of the raster in (b). The
  best candidate is the Canaat: the old massif is about 1,500 x 1,500 blocks to y 316, R2's is 1,760 x 1,250 to y 280.
  Constraints: Dwargon's cavity roof, the Dragon's Nest plate at y 272, the gate at y 146, the Ameld source.
- **As a model.** Without copying a block: his slope distribution, foot length, roughness spectrum and slope-to-
  material table (sections 2.1, 3.1, 4) as targets and palettes for (a) and (b). This part needs no decision.
- **Effort.** About a week for the fit tool and one massif. **Risk: medium.**
- **Owner decision.** `CREDITS.md` credits Lerfing for the old map and the web map carried "Map: Tensura by Lerfing".
  Reusing his sculpted relief inside R2 keeps that obligation; R2 was meant to be our own world.

### Comparison

| Option | Fixes mountains players see now | Fixes the flat lowland | Risk to builds | Effort | Depends on |
|---|---|---|---|---|---|
| (a) re-skin only | Yes: stripes gone, walls remain | No | Low | 1 to 2 days | mask |
| (a) sculpt | Yes | No | Medium | about 1 week | mask, tool |
| (b) generator | No | No (not on live) | None | 1 to 2 weeks | owner time only |
| (c) pinned-tile regeneration | Yes, away from builds | Yes | High if the mask is wrong | about 1 week after (b) | (b), mask, owner |
| (d) Canaat stamp | Yes, best result for one massif | No | Medium | about 1 week | owner (credit) |

## 6. The owner's spot at (-4254, 154, -834): Sacred Mountain east side

What is there (live, r.-9.-2; cross-sections `sec_x-4254.png`, `sec_x-4214.png`, `sec_z-900.png` in the `out` folder):

1. **A ridge with vertical sides.** Along x = -4254 the ground climbs gently to y 91 at z -885, jumps to y 117 at
   z -880, runs over a crest of y 138 at z -855 and drops from y 113 to y 83 between z -830 and z -825. That is a
   56-block-wide block with two sheer faces of 27 to 30 blocks and a straight crest: the east ridge that carries leg A
   of the pilgrims' stair (x -4290..-4213). It is part of the `sacred_mountain_v2` sculpt.
2. **A curtain wall with a floating slab.** At x -4217..-4210, z -951..-860 a strip 2 to 4 blocks thick stands 40 to
   79 blocks above the ground on both sides (ground about y 90 to 123 west of it, y 65 to 110 east of it). Near
   z -925..-890 its top is a grass slab at about y 130 to 142 with air under it. The `sacred_mountain_v2` job changed
   only columns west of x -4213 and carved the old y 174 mesa away there; this strip is what is left of the mesa
   between that limit and the mesa's own edge.
3. **Water.** In my snapshot there was no water above y 90 anywhere in the region. Either the lake on the slab was
   already removed, or it is flowing water that my scan does not count as a water body. The builds agent should
   confirm on site.

**The generator and raster side** (the builds agent fixes the blocks):

- The mesa was the first version of this site: a `plateau` plate at y 174 or 175 (`world/sites.toml` still says
  `y = 175`) on ground of about y 70, plus the v1 build on it. I did not reconstruct how much of the mesa the
  generator made and how much the v1 job. The old receipt speaks of "the 26-in-4 cliff seam", a 26-block step inside
  one raster pixel, which is what cause G5 produces at a plate edge.
- `source_sync/sacred_mountain_v2.py` then copied the live terrain of the box x -4574..-4216, z -1084..-688 into
  `height.png` and `rugged.png` as 4 x 4 means. The raster therefore now contains the vertical ridge sides (at
  x = -4254 the design steps from 91 to 119 at z -885 exactly as the world does) and part of the curtain. A future
  regeneration would rebuild these walls. After the blocks are fixed the patch must be captured again.
- The patch has a hard rectangular edge in the raster. It is continuous with the surroundings at most places (y 71
  against 72 at z -1040, 70 at z -760) but not between z -951 and z -860.

**Proposed fix order here.** Remove the curtain and slab (builds agent). Give both ridge sides a scree skirt at about
1:1.2 down to the existing ground, re-skin them, keep the stair, lodge and trail untouched. Re-run the capture into
`height.png` and `rugged.png` with a 20-block feather at the box edge. Add a `check_sync.py` assertion that no raster
step over 12 blocks exists on the box border.

## 7. Region borders and biomes in the west

### 7.1 Region-border coherence

Method: every site of `index.json` (59) and every landmark of `canon_regions.json` (43) was looked up in
`pack/config/ttl/world/canon_map.txt` (one letter per chunk), with the letters inside the site's radius, and compared
with the nation named in `world/regions.md` and in the build's title (`design/builds/*.toml`).

**Result.**

| Finding | Site | Cell | Detail |
|---|---|---|---|
| Wrong | `heaven_tower` (-4200, -200), title "Heaven Tower — Holy Void of Damargania" | L | 81 of 81 cells inside its radius are L (Lubelius). The nearest V is about 250 blocks west |
| Split | `coleus` (-3520, -860) | V | 28 cells V, 21 cells L inside its radius |
| On a border | `treyni_shrine` (500, 600), `ogre_village_ruin` (500, 300) | J | 18 J and 11 W cells; fine if intended |
| On a border | `blumund_road` (-1340, -520) | R | 23 R, 6 J |
| No nation of its own | `ghastone` (G), `rostia` (A), `sainte_malukshure` (O, on the coast), `filtwood` (U) | | Not named in a `regions.md` section; confirm the intended title |
| Water or sea cell | `lake_siss`, `lizardmen_village` (~), `ameld_mouth` (.) | | Expected: banners do not confirm on water |

All other sites and landmarks sit in the nation their title and `regions.md` name.

**The Damargania and Lubelius layout as deployed** (letters per 48 blocks, from the grid):

- V (Damargania) has three parts: the western body (west of about x -4900 for z -1400..-300), a southern band (all of
  z >= 88 from x -5700 to -3400, and x < -4400 for z -300..88), and a thin eastern strip one to three chunks wide
  (x -3632..-3456, z -872..88) that runs past Coleus.
- L (Lubelius) fills x -4900..-3650, z -1090..40 between them, plus its northern part.
- So V is connected, but only round the south of Lubelius, and along z = -349 it reads V, L, V, G as reported.
- The title does not match the land: V's cells are 42 % plains, 8 % forest and 7 % taiga, and only 33 % barren land.
  The actual barren land lies west of about x -4930. The Coleus desert (`minecraft:desert`, about x -3632..-3250,
  z -900..-400) is titled G (Englassia) for two thirds of its width.

**Why.** Three things the coordinator's note assumes are not so:

1. `canon_map.txt` is not what `world/map.svg` generates. Its header says "GENERATED", but `source_sync` rewrote it
   (`lore_west` region retags, `damargania_east` V and L). In `map.svg` the path `nation-V` (x -5253..-3332) still
   contains Heaven Tower, Coleus, Lubelius and the Sacred Mountain, `nation-L` lies at z -2140..-924, and the
   `sacred_mountain` circle is at (-3900, -1600), 841 blocks from where it stands.
2. Heaven Tower in L is asserted, not an accident: `tools/world/check_sync.py` line 313 ("Heaven Tower and Lubelius
   core are Lubelius") and line 654 ("Heaven Tower (-4200,-200) not barren and still Lubelius (L)"). The same file
   asserts "Mirror Catchment stays V" (line 434). Mirror Catchment is the adventure at (-3563, 70, -357), the spot
   the owner stood on.
3. Region letters do not choose biomes inside the design box. `CanonBiomes.select` takes the biome from `biome.png`
   wherever the raster has an index. Letters drive the banners (`RegionTitles`), `/ttlregion`, the web map labels and
   any script that asks for the region. And there are no chunks left to generate in the box.

**Proposed border.** Stated as rules on the grid; the SVG paths should be traced from the corrected grid, not drawn
by hand (see "How").

| Rule | Change | Effect |
|---|---|---|
| B1 | Every L cell with z >= -330 and x between -4900 and -3650 becomes V | Lubelius's south border is the line z = -330, the limit the `damargania_east` belt already used. Heaven Tower is 130 blocks inside Damargania. The southern band of V reaches up to it |
| B2 | Every V cell of the eastern strip (x -3632..-3456) with z >= -400 becomes G | The banner at Mirror Catchment (-3563, -357) reads Englassia. V no longer runs up the east side of Lubelius |
| B3 | Every cell with z -900..-400 and x -3632..-3250 whose majority biome is `minecraft:desert` gets one letter | The Coleus desert has one title, and Coleus is no longer split |

B3 needs an owner decision (D1): the letter is either **V**, which keeps `regions.md` ("Coleus has a bounded oasis"
inside Damargania) but leaves a Damargania exclave east of Lubelius, or a **new letter C, "Kingdom of Coleus"**
(C, K, T and Z are free), which needs an entry in `canon_regions.json` and a change in `regions.md`. I recommend C:
the owner moved the wasteland west on purpose on 25/11 and has now flagged a Damargania banner in the east as wrong.

A second decision (D2): the southern band of V (z >= 88, x -4700..-3400) is green plains and forest titled "Holy
Void". B1 to B3 leave it alone.

B2 fits an open item: `BUILD_AUDIT.md` (line 112) records the owner's request to turn "the leftover barren patch near
Lubelius" (x -3800..-3440, z -520..80) into forest. The sand at (-3563, -349) is that patch (section 7.2, area 3).

**How, without touching generated terrain.**

1. A new package `world/build/programs/source_sync/region_borders.py`, called last by `apply.py`. It rewrites letters
   in `canon_map.txt` only (never `.` or `~`), deterministic and idempotent, and adds a `_doc` note to
   `canon_regions.json` (plus region C if chosen).
2. Update `check_sync.py`: lines 313 and 654 (Heaven Tower is V), line 434 (Mirror Catchment's letter), and add the
   coherence test of this section for every site.
3. Gate: the sha256 of `height.png`, `rugged.png`, `water.png`, `road.png`, `biome.png`, `sites.png`, `exclude.png`,
   `roads.json` and `sites.json` is the same before and after. Only `canon_map.txt`, `canon_regions.json` and the
   `source_sync` note in `index.json` differ.
4. Check the consumers of region lookups for expectations at fixed points: `design/data/own/probes.toml`,
   `anchors.toml`, `enemies.toml`, `sidequests.toml`, `tools/gen_map.py`, and the scripts under
   `pack/kubejs/server_scripts/ttl/` that ask for a region (`nations`, `rep`, `bosses/wild`, `events/director`,
   `settle/density`, `sidequests/places`, `world/chronicle`, `roads`, `market/laplace`).
5. It ships as a pack config change and takes effect at the next server start. No block or chunk changes.
6. Do **not** regenerate `canon_map.txt` from `map.svg` now. That needs the west of the SVG brought up to date first:
   trace `nation-V`, `nation-L`, `nation-G` (and C) from the corrected grid with a small tool, move the site circles to
   their deployed positions, and prove that `svg2rasters` + `source_sync` reproduces the deployed rasters byte for
   byte. That reconciliation is also the precondition of option (b).

### 7.2 Biome against surface

Method: for 23 live regions, the stored biome at the surface per 4 x 4 column, against the top block, tree cover and
snow layers, and against `biome.png`.

**Findings.**

- **The live biomes are the raster's.** Agreement is 98.8 to 100 % in every sampled region. So a mismatch between
  biome and ground is, almost everywhere, a mismatch already present in `biome.png` or caused by blocks changed after
  generation.
- **The west is where they disagree.** `lore_west` and `damargania_east` repainted biomes with `fillbiome`
  rectangles and repainted ground in separate passes, and the two did not always cover the same columns.

| # | Area (x, z) | Live biome | Ground | Raster | Proposal |
|---|---|---|---|---|---|
| 1 | -3804..-3773, -253..-218 (the owner's spot (-3792, -237) is inside) | `tensura:desert_of_death`, an exact rectangle | about half grass, half sand, with a small build (spruce planks, polished andesite, tuff bricks); plains, forest and meadow all round | same rectangle | `fillbiome` -3808..-3769, -256..-213, full height, to `minecraft:plains`; same pixels in `biome.png`. If the build is meant as a desert pocket, keep it and say so in its receipt |
| 2 | scattered single cells in the tiles at (-3904, -384), (-3968, -192), (-4096, -448), (-4096, -384), (-3776, -192), (-4032, -64) | `desert_of_death` or `barren_land` | green | partly plains or forest | set each to the majority biome of its neighbours |
| 3 | -3568..-3213, -484..-197 (Mirror Catchment at (-3563, -357)) | `minecraft:plains` and `forest` | **sand** (69 cells of 16 columns) | plains, forest | Either finish the owner's request and turn the sand into grass and trees (blocks; then B2 fits), or set these cells to `minecraft:desert`. I recommend the first |
| 4 | -3676..-3613, -868..-529 (west edge of the Coleus desert, by Lubelius's east wall) | `minecraft:desert` | green (99 cells) | **forest or plains: live differs from the raster here** | `fillbiome` to the raster's biome (forest, plains) |
| 5 | Great Holy Mountain plate, r 80 round (3350, -1350), y 244 | `minecraft:plains` | grass disc in snow | plains | `minecraft:snowy_slopes` or `stony_peaks`, and re-skin the plate edge |
| 6 | Mountain flanks titled plains: Canaat (-620..2010, -2250..-1000) above about y 110, Laura massif, Khusha | `minecraft:plains` | grass on steep rock, trees | plains | by slope and height: `stony_peaks` where steep or above y 150, `meadow` on gentle high ground; together with the re-skin of phase 1 |
| 7 | Jia mesa (r.0.4, r.0.5) | `minecraft:windswept_hills`, 97 % of the region | snow layers on green ground from about y 112 up, so the whole mesa top at y 235 is snowed | same | Owner decision (D3): harpies' sky kingdom with or without snow. Without: `minecraft:meadow` on the top, `stony_peaks` on the walls |

From the raster alone, the whole map has 349 isolated arid pixels (arid, with under 15 % arid ground within 132
blocks). Tiles with the most: (-3840, -256) 54, (-3968, 0) 27, (-3968, -896) 23, (-4352, 0) 23, (-4992, 896) 21,
(-4992, 768) 16, (-4864, -640) 10, (-4608, 384) 9. The reverse (green pixels inside the wasteland) is 960 pixels,
mostly at (-5376, 128), (-5760, -1152) and (-5120, 0). Not all are errors: some are oases and build pockets.

**The snow at (-3792, 87, -237): not explained by the stored data.** `tensura:desert_of_death` has
`has_precipitation: false` and temperature 2.0. The other biomes within the region are forest, plains, meadow, desert,
barren land and badlands; none can snow at y 87 (meadow would need about y 360). There is no season or weather mod in
`pack/mods`, and no snow layer exists anywhere in region r.-8.-1 in my snapshot. So I cannot confirm the cause.
What to check in game at that spot: `/ttlmap` for the biome and the rule that chose it, `/weather query`, and whether
a running event (`pack/kubejs/server_scripts/ttl/events/`) or a client-side effect draws the snow.

**Cause, in one line each.**

- Biome raster: polygons, region defaults and site discs, not slope or height (section 3.2).
- Surface rule: vanilla, keyed to that biome, so the ground follows the biome at generation time and nothing else.
- Later edits: ground and biome were repainted separately in the west; four leftovers are listed above.
- Region letters: not involved in biomes inside the box (section 7.1).

**Fix.**

- In place: the bridge's `set_biome` (vanilla `fillbiome`, chunk by chunk) changes biomes without touching blocks.
  It has **no undo**, so capture the old biomes of each box first and keep the capture with the receipt.
- For the future: write the same pixels into `biome.png` through a `source_sync` package, and add a coherence test
  (arid biome on green ground, sand under a green biome, live against raster) to `check_sync.py` or
  `compare_design.py`.
- Grass colour, sky colour, mob spawns and precipitation change with the biome. Blocks do not: sand stays sand.

## 8. Recommended plan

### Protection, for every phase

One mask raster at block resolution, built by one tool and used by every job:

- every box of every receipt in `world/build/receipts/*.json` (`boxes_placed` or `boxes`), plus 8 to 16 blocks;
- `exclude.png` bits 1 (site), 2 (road corridor) and 4 (carve cavity), and the road centre lines of `roads.json`;
- designed water (`water.png`) and live water;
- FTB Chunks claims (`/data/world-ttl/ftbchunks`), plus one chunk;
- any chunk with a block that is not natural and not inside a receipt box (a player build): the whole chunk;
- carve sites (Dwargon, Sealed Cave, Amrita, Lizardmen caverns): never lower ground over a cavity.

Also: load the receipt boxes into the bridge's `protect` list, so the bridge itself refuses a job that touches one.
Every sculpt job has an undo. Take a copy of the affected region files before each batch. Big jobs run when nobody is
online near the area; offline edits and file swaps only with the server stopped and no human online (project rule).

### Verification, for every area

1. Before and after: the hillshade and step renders and the wall counts of section 2.3 for the area's regions.
2. `tools/verify_build.py` on every receipt that touches the area: the 1:1 match must not drop.
3. Walk tests on the roads through the area (`world/build/programs/_tools/walk.py`), no new floating blocks, no fluid
   touching new air.
4. `tools/world/check_sync.py` and `/ttlsite check all`.
5. BlueMap re-render of the tiles, and a Distant Horizons LOD refresh of the changed regions, then a look in game from
   the distance the owner's screenshot was taken.

Gates per mountain area after phase 2: wall columns (drop >= 12) outside "keep cliff" masks down by at least 80 %;
grass-topped share of steep columns under 5 %.

### Phases

**Phase 0: tools and baseline (1 to 2 days).** Section 9, steps 1 to 4.

**Phase 1: the reported spots and the re-skin (2 to 3 days).**

1. Sacred Mountain east side (section 6), with the builds agent.
2. Biome areas 1, 2 and 4 of section 7.2 (`set_biome`, old biomes captured first). Areas 3, 5, 6, 7 after the
   owner's answers.
3. Region borders B1 and B2; B3 after decision D1.
4. Re-skin steep columns (step >= 3) outside the mask in the mountain regions: rock beds on faces, scree at the foot,
   no grass on steep ground. No shape changes. Order: Canaat and Dwargon approach, Great Holy Mountain, Jia, then the
   rest. This removes the stripes in LODs and is the cheapest visible gain.

**Phase 2: sculpt, area by area (about 1 week).** Order: what players reach first.

1. Arrival to Tempest and the roads out of Tempest (r.0.-2, r.0.-1, r.0.0, r.-1.*): plug cave mouths and ravines
   within 24 blocks of a road, for example (98, -542), (213, -892), (208, 312), (498, -27). No relief change.
2. Dwargon road and gate: the ravine wall (718..749, -1535..-1420) and the forecourt walls.
3. Canaat and Dragon's Nest shoulder (314..721, -2019..-1773): talus and skirts; keep a few real cliffs on purpose.
4. Great Holy Mountain: grade the lake's uphill bank (3320..3582, -1236..-1104) and the plate edge.
5. Jia: skirt the mesa ring with broken terraces, widen and bench the road trench. A mesa should keep cliffs; the aim
   is a wall with a foot, not a slope.
6. El Dorado volcano, Ulgr plateau, Khusha.
7. Laura: do not sculpt the needles. If the screenshot is Laura, the question is to the owner (D4): the needles follow
   the anime, and what reads badly from afar is 123 thin spires merging into one striped wall in the LOD. Options:
   fewer and thicker needles, a continuous cliff behind them, or coarser strata.

**Phase 3: generator, then pinned-tile regeneration (1 to 2 weeks; owner decision D5 first).** Reconcile the SVG with
the deployed rasters (7.1 step 6), implement (b), preview on the local own-world server, then pilot (c) on one lowland
region without builds. Only this phase addresses the flat lowland.

**Phase 4: optional Canaat stamp (d).** After decision D6 on the credit.

### Decisions for the owner

| # | Question | My recommendation |
|---|---|---|
| D1 | Coleus desert: Damargania exclave (V) or its own title (C)? | C |
| D2 | The green southern band titled "Holy Void" (z >= 88): keep? | Keep for now |
| D3 | Snow on the Jia mesa top? | No: meadow on top |
| D4 | Laura's needles: keep as built? | Keep the idea, thicken and back them |
| D5 | Regenerate untouched lowland tiles with an improved generator? | Yes, after a pilot region |
| D6 | Reuse Lerfing's Canaat relief (with credit)? | Use his numbers and palette first; decide on the stamp after phase 2 renders |

## 9. First steps for the implementation agent

1. **Confirm the screenshot.** Get its coordinates from the owner or the coordinator and match them against the table
   in section 2.3. If it is Laura, raise D4 before any sculpting there.
2. **Turn the scan into a repo tool.** `tools/world/terrain_scan.py` from the scratch scripts `extract.py`,
   `fine_stats.py`, `walls.py`, `faces.py`, `design_vs_actual.py`, `biomes.py` and `biome_check.py`: region files in,
   one JSON report and PNG renders out (hillshade, step map). Fix the snapshot problem: copy the region files inside
   the pod first, then stream them one at a time (two streams lost their last file). Add `tests/` with a small fixture
   region.
3. **Build the protection mask.** `tools/world/protect_mask.py` as specified in section 8. Print its coverage per
   region, and list every chunk it marks as a player build so the owner can see them. Without this mask nothing gets
   written.
4. **Record the baseline.** Run the scan over the 23 regions already downloaded and store the report under
   `world/build/review/terrain_baseline/` (the numbers of sections 2 and 3 should reproduce).
5. **Sacred Mountain east side.** Agree the split with the builds agent, then write
   `world/build/programs/terrain_fix/sacred_east/` (plan, dry run, renders): scree skirts for the ridge sides at
   z -884 and z -829, re-skin, and the re-capture into `height.png` and `rugged.png` with a feathered edge.
6. **Biome boxes 1, 2 and 4.** Capture the old biomes, run `set_biome`, write the same pixels into `biome.png` through
   a `source_sync` package, add the coherence test.
7. **Region borders.** Write `source_sync/region_borders.py` for B1 and B2, update the three `check_sync.py`
   assertions, run the sha256 gate, and check the consumers listed in 7.1.
8. **Re-skin prototype.** Generalise `sacred_mountain_v2/terrain.py` into `tools/world/sculpt.py` with one operation
   first (`reskin`), driven by live height and the mask. Dry-run it on the Canaat box 513..721, -2019..-1773 on the
   local own-world server (`C:\ttl\own-world`, not while a verify run holds the lock), render before and after, and
   show the owner before anything goes to live.

Do not start with the generator. It is the right long-term work, but nothing it produces reaches the live world until
decision D5.

## Appendix: files

- Scripts: `C:\ttl\scratch\terrain-study\scripts\` (`raster_slope.py`, `coarse_compare.py`, `extract.py`,
  `fine_stats.py`, `walls.py`, `faces.py`, `design_vs_actual.py`, `attrib.py`, `transect.py`, `section.py`,
  `render.py`, `crop.py`, `design_crop.py`, `biomes.py`, `biome_check.py`).
- Renders worth opening, in `C:\ttl\scratch\terrain-study\out\`: `old_r.4.1.png` and `old_r.3.-3.png` (old
  mountains), `r2_r.2.1.png` (Laura massif), `r2_r.0.4.png` and `r2_r.0.4_step.png` (Jia), `r2_r.0.-4.png` (Canaat),
  `r2_r.6.-3.png` (Great Holy Mountain), `sacred_crop.png`, `sacred_crop_step.png`, `design_sacred.png`,
  `sec_x-4254.png`, `sec_x-4214.png`, `sec_z-900.png` (Sacred Mountain), `r2_r.0.-1.png` against `old_r.3.1.png`
  (lowland by Tempest).
- Region files: `C:\ttl\scratch\terrain-study\live\` (23 files, 263 MB) and `C:\ttl\scratch\terrain-study\old\`
  (7 files, 139 MB). They can be deleted once the baseline is stored.
