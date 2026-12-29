# Receipt: terrain phases 2 and 3 (live sculpt 09/12 and 15/12/2026)

Plan: world/build/TERRAIN_STUDY.md. Owner approval: Yasuke, 08/12/2026. Tools: tools/terrain/ (sculpt.py, laura.py,
capture.py, regen.py, pieces_tsv.py); branch terrain-phase23.

## Correction, 16/12/2026: judged by eye, phase 2 made four areas worse

The numbers below count walls and grass; they do not say whether it looks like a mountain. The first real block renders
(tools/terrain/render3d.py, pairs `0_phase2_live_*.png` in C:/ttl/captures/terrain-review) show:

| Area | By eye, against before phase 2 |
|---|---|
| Canaat | **worse**: speckled scree over the snow, straight seams where the mask or a material ends |
| Great Holy Mountain | **worse**: rows of speckled cones in front of the lake, fins left on the rim |
| El Dorado | **worse**: the rock cone turned into green and brown speckle, new long water runs |
| Khusha | **worse**: the summit cliffs became one smooth speckled cone |
| Jia | slightly worse: dark banded skirts |
| Ulgr, roads round arrival and Tempest | about the same, holes filled; keep |
| Laura (first version) | thin needles, slabs and straight rock edges remain; see the redesign |

(Undone on 22/12/2026 for the first four: see the end.) An area goes back with
`python tools/terrain/sculpt.py undo <plan dirs of the area> ` (newest piece first, waits while somebody is online,
resumable; `--dry` counts). `r229/plan` (below) has to be undone before a4, a6e, a6k or a6u.

## Redesigns, 16/12/2026: plans and pictures (all three placed 22/12/2026, see the end)

Made as one designed surface instead of rules per column (tools/terrain/massif.py). Pictures in
C:/ttl/captures/terrain-review; plans in C:/ttl/scratch/terrain2.

| Plan | Tool | Cells | What |
|---|---|---|---|
| Laura | laura2.py | 1,830,667 | eleven broad spires with shoulders on one mass, built on the ground as it was before the needles; spring, fall, pool, palace, garden, village, lake and roads untouched |
| Great Holy Mountain lake | holylake.py | 2,880,790 | the pit taken out of the flank, a cirque with a tarn (surface y 107) and a 40-block fall into what stays of the old lake (y 67); cone, stair and plate untouched; takes back phase 2 in its box |
| Dwargon gate | dwargate.py | 419,237 | a sandstone peak (y 256) with side ridges on top of the old dome; nothing lowered, nothing under 5 blocks deep, no building block, nothing visible from inside except that an old hole in the cavern roof at about (783, 184, -1457) is closed with stone |

Checked on the plan files: no building block replaced except natural smooth sandstone at the gate, no road touched, no
still water opened. The lake plan also needs water.png and height.png changed before a reset. Re-plan each one from
fresh region files right before placing.

## The 229 skipped columns

136 repaired on live on 16/12 (pieces `p2r229_*`, 1,681 cells, all read back). 93 left, all cuts through or beside lava or
water: 90 in the Canaat, 3 at El Dorado, with coordinates in `terrain_phase23_open_columns.tsv`.

## Status

| Part | On live | State |
|---|---|---|
| 2.1 Roads round arrival and Tempest (cave mouths, ravines) | yes | done, below the target; large caves are only partly plugged, (98, -542) among them |
| 2.2 Dwargon gate ravine and forecourt | **no** | not touched: only 879 of about 32,000 columns lie outside the dwargon receipt box and the carve mask |
| 2.3 Canaat and Dragon's Nest shoulder | yes | done, just below the wall target |
| 2.4 Great Holy Mountain | yes | flanks done; **the lake bank is still mostly walls** |
| 2.5 Jia ring | yes | skirts only, below the wall target; no broken terraces, road trench not benched |
| 2.6 El Dorado, Ulgr, Khusha | yes | Khusha meets the wall target, El Dorado just misses it, Ulgr does not |
| 2.7 Laura (backed and thickened) | yes | done; 277 of 406 needle tops are still thinner than 5 x 5 |
| Rasters (captures, relief, factor curve) | no | on the branch only |
| 3 Pilot | no, local only | run on the local server on 16/12/2026, waits for the owner |
| 3 Live rollout | **no** | nothing regenerated |

## Numbers

Target: walls (12+ above the lowest neighbour) -80 %, grass on steep columns (step 5+) under 5 %. "Free" = the columns a
job was allowed to change; "box" = the whole box outside the mask's hard pixels. Source: live region files, before
(09/12 for 2.1, 15/12 for the rest) and after (15/12, about 22:50).

| Area | Box (x1 z1 x2 z2) | Walls, free | Change | Steep grass, free | Walls, box | Steep grass, box |
|---|---|---|---|---|---|---|
| 2.1 roads | -512 -1100 640 520 | 1,329 -> 369 | -72.2 % | 28.0 -> 2.9 % | 3,970 -> 2,853 | 33.2 -> 5.5 % |
| 2.3 Canaat | 150 -2030 730 -1530 | 1,945 -> 434 | -77.7 % | 6.4 -> 0.5 % | 3,265 -> 1,747 | 5.5 -> 0.7 % |
| 2.4 Great Holy Mountain | 3250 -1450 3650 -1050 | 756 -> 497 | -34.3 % | 8.2 -> 1.1 % | 837 -> 578 | 6.2 -> 0.7 % |
| 2.5 Jia | -100 2000 560 2900 | 1,255 -> 572 | -54.4 % | 14.5 -> 1.4 % | 1,486 -> 797 | 15.8 -> 3.9 % |
| 2.6 El Dorado | -4864 3072 -4352 3584 | 596 -> 126 | -78.9 % | 4.8 -> 0.0 % | 606 -> 136 | 5.0 -> 0.1 % |
| 2.6 Ulgr | -1024 2048 -512 2560 | 250 -> 129 | -48.4 % | 11.4 -> 0.4 % | 276 -> 155 | 11.4 -> 0.9 % |
| 2.6 Khusha | -1536 768 -1024 1280 | 582 -> 37 | -93.6 % | 15.0 -> 5.6 % | 583 -> 38 | 15.0 -> 4.8 % |

"Free" leaves out site plates and, for 2.1, everything far from a road, so it flatters the result; the box columns show
what is still there.

**Laura.** Field 1206..1478, 932..1130. A rock mass behind the needles at 70 % of their height, 5 x 5 cores round needle
tops, 693,293 cells added, nothing removed. Planned walls 12,653 -> 8,439 (needles stay cliffs on purpose). Straight
edges show at the lake side (x 1478) and along the palace side. Renders from live: `world/build/terrain/phase23/
laura_top_before_after.png`, `laura_south_before_after.png`.

## Defects made and repaired on 15/12

- The first cuts opened cave roofs (a lowered column fell to the cave floor). Filled by the pieces `p2*f_*`.
- The first cuts skipped columns under a tree canopy and left pillars. Cut by the pieces `p2*g_*`.
- Both bugs are fixed in sculpt.py. Not repaired: 229 columns the tool skipped again (90 Canaat, 82 El Dorado,
  29 Great Holy Mountain, 24 Khusha, 4 Ulgr).
- Nobody has looked at any of this in game. Everything here comes from region files and renders.

## Pieces and undo

885 pieces, 8,016,111 cells, all in `terrain_phase23_pieces.tsv` (name, corner, size, time, in placing order). The
sculpt, repair, finish and foot passes were read back from the region files; cells that differed: 216 of 1,735,100 in
the Canaat, 827 of 770,861 on the Great Holy Mountain, 101 in Khusha and El Dorado, cause not looked into. The six
re-skin passes placed straight after the sculpts (`p2a3r`, `p2a4br`, `p2a5r`, `p2a6kr`, `p2a6ur`, `p2a6er`) have only
the server's "Loaded template" answer. Undo pieces `<name>_before` are on the server in
`generated/ttlterrain/structures/` (885 of them), not in git. Passes overlap: **undo newest first**.

    execute in minecraft:overworld run forceload add <x> <z> <x+sx-1> <z+sz-1>
    execute in minecraft:overworld run place template ttlterrain:<name>_before <x> <y> <z>
    execute in minecraft:overworld run forceload remove <x> <z> <x+sx-1> <z+sz-1>

The mask was rebuilt on 15/12 after merging main: no placed cell lies in a newly protected pixel, and the three
waystation traders (613 102 -1263, 368 80 -1127, 27 70 -630) are inside it.

## Phase 3

**Rasters** (`world/build/programs/source_sync/terrain_phase23.py`, starts from the rasters of 617b4bf1): live captures
of all sculpted areas and of the two Sacred Mountain boxes of builds batch 1; rolling lowland relief; a foothill apron
within 400 blocks of ground at y 110+; alpine factor 1.5 -> 3. Whole map: median relief per 144 blocks 4.2 -> 15.5 (old
map 20.0 at 16-block medians; lowland 12.0), land at y 80..120 6.4 -> 25.1 % (old map 35.7 %). Designed water, roads and
site plates unchanged. No mod code changed. They act only on chunks generated after a deploy.

**Checks** (15/12): check_sync.py 179 ok, 1 failed, and that one (Sacred Mountain exclude bit) also fails on main. The
biome raster now follows the new heights by the rules of f1.py. tools/check.sh: the same 12 failures and errors as main.

**Pilot, run on the LOCAL own-world server on 16/12/2026** (bridge, 25 jobs): x 2304..2559, z -2560..-2305, outside the
mask, no visited chunk. 342,033 cells, all read back. Relief per 144 blocks 10.0 -> 14.5, 16-block slope 0.070 -> 0.113,
steps of 2 blocks 2.3 -> 3.2 %, walls 144 -> 143, largest lift 11 blocks. At the tile edge the shift is 0, and up to 15
blocks inside it is at most 1; it grows at an uneven distance, so no line shows. By eye: seamless, a real but gentle hill;
the foothill share hardly changes here (0 -> 0.1 %), because no mountain is near. Pictures `6_pilot_*.png` in
C:/ttl/captures/terrain-review. Not on live: the owner sees it first. The local world keeps the pilot; its old region file
is C:/ttl/scratch/terrain2/plocal_before.

**Method.** regen.py shifts the existing columns with their trees; it does not delete and regenerate chunks, because
that needs a stopped server. Caves, ores and structures stay as they are. Adjacent tiles would each fade to 0 at their
shared border, so a rollout needs an open-edge option first.

## Undo of the four areas, started 22/12/2026 (stopped early: session switch)

Owner decision 16/12/2026: undo phase 2 in the Canaat (with the Dragon's Nest shoulder), the Great Holy Mountain,
El Dorado and Khusha; Jia, Ulgr and the arrival/Tempest roads stay. `sculpt.py undo` got `--skip <piece prefix>` (the two
Ulgr pieces of the shared r229 plan stay) and `--limit N`; `sculpt.py undo-check` reads an undo back per region (cells
holding the last placed pass, the state before the first pass, or something else).

- Set: 450 pieces, 5,078,088 cells (Canaat 139 pieces, Great Holy Mountain 82, El Dorado 111, Khusha 106, r229 in those
  areas 13; dry run 22/12 22:28). The `_before` pieces are all on the server (453 incl. the 2 Ulgr r229 ones).
- Drift check before undo (live region files after `save-all`, 22/12 22:29): of 5.03 M cells only 92 differ from both
  states, all gravel that fell into air plus one water cell; no player changes. `undo4_pre.json` in C:/ttl/scratch/terrain2.
- Test on one piece (p2r229_r_6_m3_27_m11_0, 644 cells, Great Holy Mountain): read back 643 undone, 1 stone -> water.
- Then 3 more pieces (El Dorado r229: m9_6_m35_27, m9_6_m36_27, m9_6_m36_26, 75 cells): read back 75 undone.
- Stopped by request at 22:31 after those 4 pieces; no forceload left (`forceload query`: none). The next piece
  (p2r229_r_m9_6_m35_25_0) was not placed (its 113 cells read back as still placed).
- Done: 4 of 450 pieces. Half-way: all four areas. Nothing of Laura, the lake or the gate is placed; no redesign, no
  lowland plan, no regen.py open-edges option yet.

Resume at (written 22/12, 22:31; steps 1 and 2 are done, the rest: see the next section):
1. From C:/ttl/scratch/wt-terrain2 (Git Bash), with nobody online (`bash tools/server.sh who`), resume the undo (it skips
   pieces already marked undone):
   `T=C:/ttl/scratch/terrain2; python tools/terrain/sculpt.py undo $T/r229/plan $(for d in $T/a3* $T/a4* $T/a6e* $T/a6k*; do [ -f $d/live_state.json ] && echo $d; done) --skip p2r229_r_m2_4_`
   (~446 pieces, about 30-40 min). Lower the python priority right after starting it (light mode).
2. `save-all`, fetch the 23 regions (`python C:/ttl/scratch/terrain2/fetch.py <dir> r.-10.6 ...`, list in
   `undo4_pre.log`), then `sculpt.py undo-check <same dirs> --skip p2r229_r_m2_4_ --src <dir>`: expect "undone" nearly
   everywhere; record per area here.
3. Re-plan from fresh region files and place, in this order: Laura (`laura2.py --before3
   C:/ttl/r2-src/world/build/programs/laura_v3/before3.npz`), the Great Holy Mountain lake (`holylake.py --live <fresh>
   --before <fresh after undo>`; then water.png and height.png), the Dwargon gate (`dwargate.py`; its box overlaps the
   Canaat box at x 650..730, z -1560..-1530, so only after the Canaat undo). Place with `sculpt.py live <plan> --tag ...`,
   read back with `sculpt.py verify`, re-capture height and rugged for the changed boxes, then the rasters.
4. Redesign plans and pictures (not placed) for the four undone areas (`5_redesign_<area>_*.png`), the strong-hills
   lowland pilot plan and picture (`7_pilot_strong_*.png`), and the open-edges option in regen.py.

## After the undo, 22/12/2026, 23:08 to 23/12/2026

Undo finished 23:05: 451 of 451 pieces (5,078,732 cells). All later pieces (297, 4,802,349 cells, placing order, each with
`<name>_before` on the server) are in `terrain_phase23_pieces_2212.tsv`: undo newest first.

**Leftovers.** The first table called the 9,775 "other" cells water where stone belongs. That was the wrong column: it
showed the PHASE 2 block. The original block in those cells is air. Compared with whole region files of before phase 2
(`fresh2`, 15/12), the new water came from natural springs: single source blocks in the old rock whose pending fluid
tick was already saved in the untouched chunks, so they had never run. The undo loaded the chunks and they started; no
source was made. Forceloading to let them settle made it worse (r.-10.6: 6,474 -> 12,058 cells), so:
- 69 spring blocks were closed with the rock beside them (`p2cap*`, list in `terrain_phase23_springs.tsv`): the ONLY
  blocks that differ from the original on purpose. The short blue stubs of the original are gone with them. Undoing
  the `p2cap*` pieces gives real waterfalls.
- the running water and lava was taken away (`p2dry*`), washed out plants put back (`p2pl*`).
- gravel, snow and plants that the top-down undo had dropped were put back bottom-up (`p2fix*`).
- Read back, cells of the undo that still differ: El Dorado 57 of 1,089,016 (r.-10.6, r.-9.6), Khusha 85 of 1,360,505
  (r.-3.1, r.-3.2), Canaat 140 of 1,758,807 (r.0.-4, r.1.-4, r.0.-3, r.1.-3), mostly hanging gravel that cannot stand
  again. No visible new water or lava. In r.6.-3 and r.7.-3 the lake now lies over it. Underground, springs in caves ran too
  (thousands of cells, out of sight); left alone.

**Placed**, each re-planned from fresh files; read-back on names:

| Design | Pieces | Cells | As planned | Against the approved picture |
|---|---|---|---|---|
| Laura | `p2laura2*` 65 | 1,830,667 | 1,830,658 | plan identical cell for cell |
| Great Holy Mountain lake | `p2lake*`, `p2lakew*`, `p2lakef*` | 2,489,266 | 2,485,781 | the same; rock placed first, water second |
| Dwargon gate | `p2gate*` | 419,237 | 419,232 | plan identical cell for cell |
| Gate, the shaft | `p2gates*` 1 | 1,512 | 1,512 | not in the picture, see below |

- Lake: the 3,485 others are 3,286 cells of running water in closed caves at y 44..62 under the new mountain and 199 of fallen
  gravel in caves; none is open to the sky. Surface at y 107, fall 40 blocks, still there after 60 s loaded.
- Gate: the approved plan left a shaft of 37 columns over the arena's hanging lamp (its chain counted as a building), and
  3 of them were still open into the cavern. Filled from y 186 up; no column over the arena is open any more. One moss carpet
  at (749, 63, -1534) was washed away by a natural spring.
- Known flaws: a straight snow edge at the lake design's west border (x 3250; also in the approved picture); two narrow slots
  in the gate's west ridge near (675, -1415); three small natural springs run beside the gate at (785, 124, -1539),
  (841, 134, -1490) and (849, 124, -1532).
- Laura's needle field is a receipt and keep box of the mask, and two generated structures touch the plan's edge: no
  built block was replaced.

**Rasters.** Captures of Laura, the lake and the gate; the four undone areas dropped. New: `capture.py --water` and the
step in terrain_phase23.py that takes a lake into water.png (1,881 px of old lake -> 805 px: tarn level 108, pool level 68)
and gives the filled part a mountain biome. check_sync 179 ok, 1 failed, the same one as on main.

`sculpt.py live` now asks before every piece whether somebody is online (it asked once per region).

**Redesigns, NOT placed** (`tools/terrain/redesign.py`; pictures `5_redesign_*.png`; plans in terrain2/rd):
- Canaat: the Dragon's Nest drum gets a broken rim, ribs and spurs; the boulder floating over the south summit becomes a
  horn. The plate, nest, road and trail stay. Good from the south; weak from the north (half of
  the striped wall stays bare) and the east (one large, even flank). Needs another round before it is placed.
- El Dorado: a crest with spurs and gullies, the white stripe goes, some trees at the foot.
- Great Holy Mountain outside the lake, and Khusha: the restored original looks fine. Leave them.

**Lowland, NOT placed.** `regen.py --open n e ne ...` (neighbour tiles that are rolled out too: no fade at that border; two
half tiles: largest step in the shift across the seam 1 block) and `--hills A`. Pilot x 2304..2559, z -2560..-2305,
hills 30, 863,961 cells, relief per 144 blocks 10 -> 40, walls 144 -> 147; pictures `7_pilot_strong_*.png`.

**Waits for the owner:** the Canaat and El Dorado redesigns, the hill strength, and whether the closed springs may run.
Nobody has looked at any of this in game.

## El Dorado placed, new pictures, 23/12/2026 (owner: "place El Dorado", 23/12)

**The 69 springs stay closed**: confirmed by the owner on 23/12/2026. One lava spring at (-4356, 69, 3175), at the north foot of
El Dorado, woke during this job and was closed too (`p2eldol*`; last line of `terrain_phase23_springs.tsv`).

**El Dorado, on live.** Before placing, live was equal to the plan's starting state in all 2,772,465 cells; the plan opens no
new spring and hangs no gravel.
- Placed: the approved plan, with one local change: the straight wall along the protected area at the summit road is gone. The
  lowering now fades in over some 34 blocks (`soft` in `redesign.py`); 10,274 of 112,964 columns, x -4539..-4371, z 3338..3462.
  Everywhere else the approved plan, cell for cell (approved: rd/eldorado_approved, placed: rd/eldorado_final; a fresh
  run of `redesign.py eldorado` has the same shape but other trees).
- 92 pieces `p2eldo_*`, 2,673,040 cells. Read back from region files: 2,672,561 as planned, 0 missing; the other 479 are gravel
  that fell in closed caves, none open to the sky. No built block or road cell in the plan.
- The tail of an old stream on the east flank (x -4306..-4250), whose source is under the new rock now, ran downhill once: 4,395
  cells taken away (`p2eldod*`, `p2eldod2*`, `p2eldod3*`), the last of it dried under two short forceloads (removed). Some 60
  hanging and creeping plants there lost their hold and were not put back.
- Pieces in placing order: `terrain_phase23_pieces_2312.tsv` (114, 2,679,382 cells); undo newest first with `<name>_before`.
- Raster: capture `p2_eldorado` (9,350 px). check_sync 179 ok, 1 failed, the same one as on main.
- Pictures `5_eldorado_*_planned_placed.png`. Left: three tiny white specks of the old stripe, some brown patches of old rock.

**Canaat, second design, NOT placed** (`tools/terrain/canaat2.py`, plan terrain2/rd/canaat2, pictures `8_redesign2_canaat_*`).
South and horn are the first design cell for cell; north and east are one face, carved by an erosion model. No built, road or
receipt column changes. It needs the owner's word on the sea: the foot covers about 11,600 columns of shallow sea and shore, because rim
and shore are only 25 to 45 blocks apart (WATER bit of the mask).
It is weakest in the lower middle of the north face (one large smooth slab), the green foot is thin, and the bare drum wall beside
the trail in the south-east stays, because it lies in the protected road corridor. Water and gravel were not checked for it yet.

**Lowland, second design, NOT placed** (`regen.py --rolling 25` and `regen.py trees`; pictures `8_pilot_rolling_*`, plans terrain2/p8).
Seven tiles of 256: x 2048..2815, z -2304..-1793, and x 2304..2559, z -2560..-2305. 3,493,344 cells and 1,379 trees (80,841 cells,
own plan, after the tiles). 82,399 columns rise 10 blocks or more, highest 22; largest step in the shift across a seam 1; no
column with a build or surface water moves. Weaker in the east, where ponds and the coast hold it down. Before placing: check
springs and hanging gravel, and recapture the raster.

## Rolling hills placed, Canaat third picture round, 24/12/2026 (hills approved by the owner on 24/12)

**Rolling hills, on live.** Seven tiles of 256: x 2048..2815, z -2304..-1793, and x 2304..2559, z -2560..-2305.
- Before placing, live was equal to the plan's starting state in all 3,571,956 cells. Local trial first (own-world server, loaded
  in quarters for 2.5 minutes each), then live.
- 124 pieces `p8hills_*`, 3,571,980 cells, and 3 pieces `p8plug_*` of one cell. Read back from region files: 0 missing, 1 other block
  (a grass block that became dirt). Undo: `terrain_phase23_pieces_2412.tsv`, newest first, with `<name>_before`.
- Different from the approved plan, none of it visible in the pictures: 1,819 plant cells (tall grass split by a piece border became
  short grass, mushrooms that would die in daylight are left out), 90 gravel cells in cave ceilings became stone, and 17 single
  natural springs that woke up were closed (`terrain_phase23_springs.tsv`), in line with the owner's word of 23/12.
- Left: two natural ravine pools spill some 160 cells of water, below y 56. Outside the plan 98 mushrooms and some cave gravel
  went the way they go when a chunk is first visited.
- Raster: capture `p2_rolling` (25,077 px). check_sync 179 ok, 1 failed, the same one as on main.
- Pictures `8_rolling_{overview,from_the_plain}_planned_placed.png`.

**Canaat, third round, NOT placed** (`tools/terrain/canaat2.py`, plan terrain2/rd/canaat3, pictures `9_redesign3_canaat_*`).
- Round two buried or cut eleven streams, which its report did not say. Seven run again in gullies of their own (`FALLS`): the big
  northern fall, the one west of it, the east fall (it ends in a pool on the foot), a small spring at the east shore, the south fall
  and two small southern springs. Tried in the game on the local server: all seven run. The plan holds the water as the game ran it, so
  a fresh run of canaat2.py differs from the plan in the water of the north, north-west and south falls.
- The slab in the north face is broken up with ribs, chutes and tilted ledges with trees; the foot is greener. The foot fills 11,577
  columns of sea and shore (round two: 11,620).
- The trail over the plateau (32 path blocks were lost in round two) and the old oak on the rim stay.
- Checked: no built, road or receipt column; 0 loose blocks left hanging; one stray spring at (466, 185, -1613) closed in the plan.
- Two more, (647, 148, -1646) and (679, 160, -1636), keep their own springs but show less water: 38 of 160 and 52 of 106 blocks.
- Gone in the plan: the cave pool at (760, 103, -1793), 80 blocks, lies under the new foot; the green rim round the plateau except at
  the oak; the shore meadow and beaches; the banded clay. The south fall is hidden behind the crags from the south.

## Canaat third design placed, roads to the Marris and Ballachia markets, 29/12/2026 (both approved by the owner on 29/12)

**Canaat, on live** (plan terrain2/rd/canaat3, exactly as approved, rock first, water last).
- Before placing, live was equal to the plan's starting state in all 5,059,712 cells.
- Pieces `can3r_*` (rock, 5,056,988 cells), `can3w_*` (water, 2,724 cells), `can3p_*` (1 cell). Undo: `terrain_phase23_pieces_2912.tsv`,
  newest first, with `<name>_before`.
- Read back from region files after the chunks had run: 0 cells missing; 533 hold another block than planned: 324 more water,
  21 less, 188 gravel or sand that fell in closed caves (none open to the sky).
- All seven streams run, seen in the region files. Five run block for block as planned (the south fall a little shorter: 203 of 237).
  The northern fall is wider than in the picture (2,111 water blocks, planned 1,716) and the one west of it too (292, planned 206).
- **Built damage, found after placing and repaired the same hour.** The plan cut into the rock-cut stair to the Dragon's Nest
  (`live_qa_2026-11-29.md`, 02), which the protection mask does not hold: the passage was filled at x 597..605, 44 steps lost the rock
  under them and 13 rail posts were gone. The earlier line "no built column" of 24/12 was wrong. Piece `can3s_*`, 153 cells, puts
  the original blocks back: read back 153 of 153, the walk from (647, 192, -1790) to the plateau is again 141 steps, none over 1 block.
  All 11,062 built blocks in the Canaat box are in place, none lost its support or headroom. **Still different**: 52 steps have open sky
  or a higher ceiling where the gallery had a rock roof. Pictures `9_canaat_nest_stair_{up,down}_before_after.png`.
- **Different from the approved picture**: the thin top of the northern fall (21 blocks, y 152 to 159) is not there; the fall starts at its
  pool at y 151. In the local trial that water was the rest of an old stream without a source; on live it dried up.
- Closed: one natural spring outside the design, (785, 124, -1539), that woke when the chunks loaded (`terrain_phase23_springs.tsv`).
  Running before and after, left alone: (750, 140, -1672), (291, 146, -1831), (281, 138, -1818), (358, 140, -1741) and the lava at
  (261, 83, -1712), all in caves.
- Dried by itself when its chunks loaded: some 670 blocks of flowing water without a source, y 41 to 84, x 744..840, z -1564..-1526,
  south-east of the design.
- Biomes were not changed: the new foot keeps the shore and sea biomes that were there.
- Raster: capture `p2_canaat`; height.png 11,077 px and rugged.png 10,291 px, all in the Canaat. water.png and biome.png
  stay (the only new still water is spring heads of one pixel). check_sync 179 ok, 1 failed, the same one as on main.
- Pictures `9_canaat_{north_sea,north,east,south,above}_planned_placed.png`.

**Roads to Marris and Ballachia.** The roads were already on live since 24/11/2026 (receipts `marris.json`, `ballachia.json`), but
never entered in the world data, so the market graph did not see them. No second road was built.
- Entered by `source_sync/market_roads.py`, centre lines read from the region files: `marris_west_road`, `marris_south_road` (from
  falmuth_road), `ballachia_north_road`, `ballachia_shelter_trail` (from blumund_englassia_lubelius). road.png, exclude.png, roads.json,
  index.json and `generated/market_graph.js` follow.
- Built: the missing end at Ballachia. Both trails stopped behind the back wall of the town hall. 171 blocks of dirt path, 3 wide,
  join them between the lamps and the hedge and lead round the west side to the street; 33 plants taken away. Piece `balrd_*`,
  204 cells, read back 204 of 204.
- Walked in the region data from road to market: Marris west 290 steps, south 271; Ballachia north 269 to the street, shelter
  trail 385. No step over 1 block, 2 blocks of headroom everywhere. No bridge needed.
- Markets by road, counted apart from `market_graph.py`: all ten joined, each reaches 9 others (was 7, and 0 for these two).
  `tests/ingame/road_charter.rcon` follows; not run in the game.
- Old flaws, left: 11 tree trunks stand on the shelter trail in the forest and 7 blocks beside the shelter have no path;
  the south road of Marris dips 3 blocks through a hollow at (-2179, -1344).
- Pictures `10_road_{ballachia,marris}_*.png`.
