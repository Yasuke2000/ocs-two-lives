# sacred_mountain_v2: the Sacred Mountain as the anime's rock peak (25/11/2026)

Owner request (Yasuke, 25/11/2026): reshape the Sacred Mountain beside Holy City Lubelius into the anime look, a huge
solitary rocky peak with a white temple complex on the summit, rising over the oval walled city. It replaces the flat
y 174 mesa. Receipt: `world/build/receipts/sacred_mountain_v2.json`. The old receipt `sacred_mountain.json` is SUPERSEDED.

## Limits (kept)

- Only columns x -4574..-4213, z -1084..-686 change. East of x -4213 (the trail, the gate road, the city wall) nothing
  changes. The forest belt (x < -4574) and the Damargania border are left alone, as is the coast north of z -1084.
  Heaven Tower (-4200,-200) is 600 blocks south and outside the box.
- No Tensura mod structure NBT. The three handover models (`C:/ttl/r2-handover/...`: inner-sanctum, pilgrim_lodge,
  sealed_ceremonial_court) are stamped from their original paths, as the old job did, and never copied into the repo.
- Build height: the top block is the gold spire at y 306. The world's top is 319.

## Pipeline (run from the repo root)

| Step | Script | Output (local, gitignored) |
|---|---|---|
| 1 | `survey.py` | survey.pkl: terrain and world heightmaps x -4900..-3900, z -1300..-500 |
| 2 | `readall.py -4580 -1090 -4190 -680 before_blocks.npz 230` | every block of the box before the job (undo reference) |
| 3 | `analyse.py` | site.pkl: old ground, water surface, built cells per old receipt box |
| 4 | `terrain.py` | terrain.pkl + terrain_top.png / terrain_side.png: the designed peak (Hn = first air) |
| 5 | `gen.py` | plan.pkl (edits, structures, stair), vol_after.npy: terrain + stair + lodge + temple |
| 6 | `render_plan.py`, `view.py plan_view.pkl` | plan_top.png, plan_side.png, view_plaza.png, view_gate.png |
| 7 | `checks_sim.py` | the planned volume: stair step check, 3D walk, new floating blocks |
| 8 | `apply.py plan.pkl main dry/place/wait` | one bridge job per 48 x 48 tile (state.json). It refuses to place while `/c/ttl/own-world/state/lock` exists |
| 9 | `readall.py ... after_blocks.npz 312`, `verify.py`, `checks_sim.py after_blocks.npz` | 1:1 compare (tools/verify_build.py), walk, floating on the live capture |
| 10 | `make_sources.py`, then `python world/build/programs/source_sync/apply.py` | sources.json, then the rasters (see below) |
| 11 | `make_receipt.py` | the receipt |

## Design

- **Peak** (`terrain.py`). The base land R is the old ground outside the mesa, filled smoothly (Laplace) under it. On top
  of R sit:
  - a broad massif (span about 120 blocks, a little longer to the north and west);
  - the summit crag, which drops almost vertically for about 30 blocks below the plateau rim;
  - 9 ridges and ribs with warped crest lines;
  - 8 sub-summits (horns on the north and south ridges with cols between them);
  - eroded ridged noise on the flanks, and cliff ledges every 7 to 11 blocks.

  The summit plateau is a rounded rectangle x -4401..-4347, z -902..-862 with its first air at y 264. Two rock buttresses
  frame the switchbacks. The relief fades into R over 20 blocks at the box edge, so the foot meets the old ground. Water
  columns are only filled where the rock rises clear of the sea.
- **Materials.** Rock is layered with dipping, warped beds: stone, andesite bands, tuff beds, and calcite streaks (diorite
  below y 170), with more calcite near the top. Scree (gravel, cobble, andesite, tuff) covers the mid slopes. Grass over
  dirt covers the low gentle foot (below about y 128). Snow layers and snow blocks sit on ledges above about y 238.
  Exposed faces are re-skinned with the rock beds, and caves near the new surface are filled. No fluid touches new air.
- **Pilgrims' stair.** It is 3 wide, with kerbs on both sides, a parapet wall on every side that drops, and lanterns on
  the parapet at landings. It has 260 centre cells and 151 steps, rising from floor 112 (the trail at x -4212) to 263:
  - leg A climbs the east ridge from (-4213,-857), 100 cells with 58 steps in flights of 8 to 9;
  - five switchbacks climb the summit crag face (x -4314..-4334), each 9 steps, a landing, then 9 steps;
  - the last flight runs through the east gate.

  Every step is a stairs block (max step 1). Turns are flat 3 x 8 platforms. The stair is cut into the terrain as a
  bench, with a 1.2 : 1 embankment where it rides above the rock.
- **Lodge.** The handover `pilgrim_lodge.nbt` is unchanged. It stands on a terrace beside the leg A landing at x -4306,
  floor 165, and opens south onto the stair. It is the "mid-slope meeting house" of the old job.
- **Temple complex** (white quartz bricks, calcite and smooth quartz, gold accents, light blue glass, as the city's
  church precinct). It sits on the plateau, with paving at y 263:
  - a perimeter wall with merlons;
  - 4 round corner towers with white cones and gold finials;
  - the east gate (two pylons with a gold band and cap, a lintel with gold, lanterns on chains);
  - two forecourt obelisks with gold tips;
  - the main temple: a podium, a 6-column portico with gold capitals and a stepped pediment, a hall with blue lancets,
    a drum with windows, a white dome on a gold ring, a gold-ringed glass lantern, and a gold spire to y 306;
  - the sealed court behind an inner wall with iron grilles and a 1-wide passage under a gold lintel (the seal). The
    court holds the handover Inner Sanctum (rotated 90 degrees, door east, as before) and the handover sealed
    ceremonial court.
- **Removal.** Every block of the old builds is overwritten. Above the new surface it becomes air, below it becomes rock.
  The old builds were the stair tower, the entry steps, the lodge and court on the mesa, the plateau path, the lava-pool
  kerb, and the summit stair, podium and Inner Sanctum.

## Done (25/11/2026)

- **Jobs.** 71 tile jobs (stage main) changed 4,824,403 cells. 10 jobs (stage ponds) filled 292 water cells of small
  ponds that were left on the flanks, where the old pond surface matched the new ground. Job ids are in state.json.
- **Live checks.**
  - 1:1 compare: 100.00 % of 4,829,766 edited cells, 0 fluids.
  - 0 unexpected changes outside the edits.
  - 0 new floating blocks.
  - Stair: 0 problems in the block-by-block check. The walk reaches every stair cell, the lodge, the gate and the temple
    hall.
  - Sightline: clear from the plaza (25.9 degrees up) and from outside the West Gate (33.9 degrees up).
- **Data.** check_sync now has 164 rows (12 new). map_check and validate are green. The BlueMap marker moved to
  (-4372,264,-882) and gen_map was re-run.

## Rasters (source_sync/sacred_mountain_v2.py, check_sync section sacred_mountain_v2)

- **height.png.** The mountain box gets the 4 x 4 mean of the live first-air height. Water pixels stay as they were.
- **rugged.png.** Every pixel the build changed is set to 0.1 (flat class), so a regeneration follows the designed
  surface.
- **Sites.** sacred_mountain moves onto the summit: r 20, ground 264, fade 8 (sites.json, sites.png and index.json).
- **Roads.** sacred_mountain_trail ends at the stair foot (-4213,-857). Its raster tail over the old mesa is dropped.
- **exclude.png.** The site bit is set over the temple, the stair and the lodge (+8).
- **canon_regions.** A _doc note is added. The landmark stays on the anchor (-4370,-902), on the plateau rim.
- **Unchanged.** biome.png stays, so the peak keeps its live plains, forest and taiga biomes and the lore_west checks
  stay valid. canon_map.txt and world/map.svg are also unchanged.
