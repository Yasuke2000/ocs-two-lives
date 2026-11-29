# Live builds review, batch 1 (29/11/2026)

Live server (R2 own world, seed 2026). Every change was captured first with `/ttlcapture` (z strips of at most
~100,000 cells); the captures sit next to this file under `<site>/` with an `.index` file (piece name and its box).

**How to undo a change.** Copy the `before_*.nbt` pieces into the live world's
`/data/world-ttl/generated/ttlb1/structures/` (give them a new name: the server caches a template id it has looked up,
also a miss), forceload the box, and run `execute in minecraft:overworld run place template ttlb1:<piece> <x1> <y1> <z1>`
with the piece's corner from the `.index` file. A capture holds air too, so it restores the box exactly (block entities
without their contents).

**How changes were applied.** No bridge on the live server (`/ttlbridge` is not loaded), so every edit is a structure
file: the new blocks only (air included where something is removed), sliced into pieces of at most 32,768 cells,
uploaded to `generated/ttlb1/structures/` and placed one by one with `place template`, 2 s apart (no neighbour updates,
no drops, TPS stayed 20). Note for the next person: `place template` checks that the UNROTATED box (pos .. pos + size)
is loaded, also when you pass a rotation; forceload that strip too.

## Comparison of candidates per site

Candidates looked at for every site: (1) the current R2 hand build (live, rendered from the region files or a capture),
(2) the Lerfing-era canon structure (`pack/kubejs/data/ttl/structure/<site>_*.nbt`, `blueprints/<site>.py`, preview
`docs/previews/<site>-iso.png`), (3) the build branches (`builds-lords`, `builds-jura`, `builds-west1/2`,
`builds-placer`: their blueprints were merged to main, so they are candidate 2), (4) ChatGPT/Codex concept art
(`docs/chatgpt/places/img/`).

---

## 1. City of the Forgotten Dragon (Milim), anchor 2650 800 — REPLACED by the old canon structure

| Candidate | What it is | Verdict |
| --- | --- | --- |
| R2 hand build (24/11, `programs/forgotten_dragon_city/city.json`) | a 31 x 31 stone plinth with a 13 x 17 white quartz colonnade and a dark red pyramid roof, 10 identical small spruce/mud-brick houses scattered on flat grass, gravel lanes | poor: generic Greek temple, no dragon theme, houses without purpose, empty |
| Lerfing canon structure (`blueprints/forgotten_dragon_city.py`, builds-lords c8dcd08a + 0e8dfa11, 121 x 44 x 125) | a city grown inside a dead dragon's bones: six bone rib arches over a sandstone processional avenue, a colossal dragon skull whose open mouth is the temple gate, a five-tier sandstone/terracotta stepped pyramid with a summit pavilion, a distribution hall with Milim's throne inside, two thatched granaries, ~30 round mud-brick huts with Tensura thatch cones (bed, barrel, light), fields, a pond, lit for mob-proofing | **winner**: themed, canon-fitting (Dragon Faithful round the Central Temple that hands out goods), complete interiors |
| ChatGPT concept (`docs/chatgpt/places/img/forgotten_dragon_city-3d.jpg`) | a BlueMap shot of the same Lerfing structure | confirms the target look |

**Change.** Captured `forgotten_dragon_city/before_00..15.nbt` (box 2550 60 700 .. 2724 110 874: the whole hand build
and its lanes). The old structure placed at corner 2710 64 740 with rotation `clockwise_90` (21 pieces `b1fdc_00..20`):
box x 2586..2710, z 740..860, y 64..107, ground layer y 68 = the site's flat plate (y 68 everywhere, so no terrain
fit was needed). Rotated so the avenue opens WEST onto the end of `milim_river_road` (2550, 800): you arrive under
the rib arches and walk to the skull gate; the NE lane to `jistav_border_road` (2710, 720) meets the town's open
north edge. Every hand-build block lay inside the new box (only the two road lanes were outside, kept).
`design/data/own/spots.toml`: site road -> [2600, 68, 800] (the avenue), place spot `temple` -> 2650 / ground 68 / 800
facing east (the bone-fire plaza before the skull gate); `python tools/gen_data.py` run (data.js changes with the next
deploy). After: render `forgotten_dragon_city` from the saved region file matches the blueprint preview.

## 2. Sacred Mountain, east edge (-4254 154 -834) — FIXED (owner report)

**What it was.** `sacred_mountain_v2` (25/11) rebuilt the columns x -4574..-4213 only. At its east edge the new peak
did not fade into the old ground: a rock fin 1-3 blocks thick stood along x -4216..-4211 from z -949 to -852, up to
y 147 (grass on its top = the straight cut ridge line), with overhang holes; at the stair foot (z -872..-852) the fin
rose to two free-standing pillars to y 181 (stone 13 long and a 1-wide calcite one) with andesite/deepslate-tile caps
and stray "lintel" blocks at y 180. East of the fin the old terrain hung in thin floating grass sheets with vertical
cut walls over a small water pocket at sea level (the "floating slab with a lake").

**Change.** Captured `sacred_mountain/before_eastedge_00..06.nbt` (box -4232 55 -955 .. -4194 200 -845). Terrain blend
over x -4225..-4200, z -952..-847: per column a smoothstep slope from the v2 ground at x -4226 to the old ground at
x -4199 (+-1 block of noise), grass over 3 dirt over stone, everything above it air (fin, pillars, floating sheets);
existing rock below kept. The pilgrims' stair and trail rows (z -861..-853) untouched, only the pillar columns cleared
from y 117 up and stray blocks above y 150. 28,401 cells in 13 pieces (`b1smedge_000..012`). After: capture
`after_eastedge_*`, no fin, no pillars, a continuous grass slope from the stair down to the old ground; the peak,
temple and stair concept of 26/11 untouched.

## 3. Holy City Lubelius, church precinct (-3781 82 -782) — FIXED (owner report)

**What it was.** The precinct of `lubelius.json` (cathedral, Holy Temple, HQ wings, box -3804 61 -858 .. -3668 132 -722)
is hand-built. The cathedral's side aisles have a flat calcite ceiling at y 79 and a deepslate-tile lean-to roof above
it (y 80 at the eaves to y 88 at the nave wall); at the WEST end of both aisles (x -3768, z -806..-800 and -782..-776)
and at a few other roof ends (apse junction x -3775/-3774, east gate x -3683/-3682) the triangle between ceiling and
roof was left open, so from the Holy Temple podium you looked into the roof space and through it. The aisles' blue
lancets (blue stained glass panes) ran down to the floor with no sill: the "vertical blue strips at the base".

**Change.** Captured `lubelius/before_precinct_00..13.nbt` (the whole precinct box). Analysis of the capture: under
every top-most deepslate-tile stair/slab roof block, the air run down to a ceiling (1-9 blocks, ceiling with air under
it, plus the wall columns beside such ceilings) is roof space; every roof-space cell that touches open sky air was
filled with calcite (76 cells = the open gable triangles). The lowest two panes of every floor-standing blue lancet
became calcite (62 cells: a 2-block sill, the window above unchanged). 138 cells in 7 pieces (`b1lub_000..006`).
Checked from both sides on a render of capture + edits: aisle gable ends closed, lancets now sit on a sill.
The 137 town houses (Towns and Towers / Iberian structures) were not changed: they are mod structures placed whole.

### 2b. Sacred Mountain east ridge faces (TERRAIN_STUDY.md §6 item 1) — SOFTENED

The ridge that carries leg A of the pilgrims' stair (x -4290..-4226) had two sheer faces of 27-30 blocks (north foot
near z -885, south foot near z -828). Captured `sacred_mountain/before_ridge_00..13.nbt` (box -4300 60 -910 ..
-4222 210 -800). Added a skirt at the foot of both faces, material only (nothing removed, nothing solid overwritten):
per x line, from the top of every drop of 6+ blocks within 2 blocks, the ground is raised to `crest - distance / 1.2`
until it meets the existing ground; scree mix (stone, andesite, gravel, cobble, tuff) above y 128, grass / coarse dirt /
gravel over dirt below; columns within 3 of any build block (stair, parapet, lanterns, lodge) left alone; tapered over
10 blocks at the west edge (x -4292). 29,515 cells, 17 pieces (`b1smridge_000..016`). No water above y 90 anywhere in
r.-9.-2 (checked on the region file): the "lake" of the report was the sea-level pocket under the floating strip
(filled with the strip fix above).

**Boxes changed on Sacred Mountain (for the terrain agent's raster re-capture):** x -4225..-4200 z -952..-847
(strip removal + blend) and x -4292..-4224 z -904..-806 (ridge skirts), all at y 63..200.

## 4. Arrival / spawn area, burnt forest east of the camp — RESTORED

**What it was.** Comparing the live region files with the pre-cutover copy of the same world (the local R2 slot's
`world-ttl`, read offline from copied region files) over x -60..280, z -1250..-770: today's damage lies in a band
x ~0..230, z -1225..-790 east and north-east of the arrival (-3 71 -1003) and the Wayfarer's camp (15 70 -985):
round explosion craters 3-5 deep (~10,000 dirt / grass / stone cells gone) and burnt trees (2,786 oak + 897 birch
leaves, 282 logs gone, trunks left bare), plus 58 fire blocks still burning at x 78..89, z -1164..-1154. No
player-placed block anywhere in the area (only fire and grass spread differ the other way), so nothing of a player's
was in the way.

**Change.** Every cell that is air or fire on live but held a natural block in the pre-damage copy got that block back,
with its exact state (leaves keep their distance/persistent flags, logs their axis): 14,995 cells in 80 pieces
(`b1arr_000..079`), placed one per second with a forceload per piece, nobody online. Fire blocks became what was
there before (air or the old block). Road cells (dirt_path, gravel; 112 cells) were NOT touched (roads are the roads
agent's): the list is in `arrival/road_cells_lost.json`, mostly the trail at x 64..95, z -1080..-1056 (holes of 1
block in the path surface, dirt under them restored). Record of every cell set: `arrival/restore_cells.json.gz`
(`[x, y, z, live state before, state set]`; undo = set the "before" state back). Read back after a save: 14,972 of
14,995 cells match; the 23 others are cave mushrooms that popped off (no light), harmless.

## 5. The Dragon's Nest, anchor 596 272 -1908 — REPLACED by the old canon structure

| Candidate | What it is | Verdict |
| --- | --- | --- |
| R2 hand build (`programs/dragons_nest/`, receipt "High roost") | a 9-block twig nest of logs with a few amethyst "eggs" in the middle of the bare y 271 summit plate, ~12 small rock-and-snow cairns scattered round it | poor: reads as a campfire on a car park; no wall, no roost, nothing to find |
| Lerfing canon structure (`blueprints/dragons_nest.py`, builds-jura, 73 x 46 x 73) | a roosting bowl of spruce and dark-oak trunks lined with hay inside a jagged blackstone / stone / calcite ring wall with a south gap, eight broken spires with lanterns, three smaller roosts, bones and scorch marks, a gold-and-amethyst hoard, a central rock perch with a sea lantern; snow on everything; lit inside | **winner** |

**Change.** Captured `dragons_nest/before_00..04.nbt` (box 552 255 -1952 .. 640 310 -1864). Placed the old structure
unrotated at corner 560 263 -1944 (ground layer y 271 = the summit plate; south entrance gap at 596 272 -1882, facing the
end of the Dragon's Nest path, which the roads agent laid to 596 271 -1876). The 242 dirt_path cells inside the box
were left as they were (filtered out of the pieces), so the path is untouched. 10 pieces (`b1dnest_000..009`), nobody
online. After: capture `dragons_nest/after_*`, rendered: wall, spires, hoard and roosts in place, path meets the
gap. Left: four of the R2 rock cairns just outside the box (x 552..559, x 632..635, z -1952..-1945) stay as summit
scenery.

## 6. Blumund (Londo), anchor -1500 -620 — REPLACED by the old canon structure

| Candidate | What it is | Verdict |
| --- | --- | --- |
| R2 hand build (receipt `blumund.json`, "early preview") | an open cobbled junction square with a well, one half-timber guild branch, ~16 small Lerfing cottages / mod stall huts scattered on grass, 2 wheat plots, the handover inn to the south-east | poor for a kingdom's capital: no wall, no castle, no market, houses read as random huts |
| Lerfing canon structure (`blueprints/blumund.py`, 124 x 52 x 116) | walled capital with gate towers, a checker-paved market square with fountain and 12 striped stalls, the Free Guild branch hall (counter, two boards, tavern tables, branch master's mezzanine), merchant street, house rows, the royal castle (ward, courtyard, keep with throne hall, four towers), orchards, wheat fields on the approach | **winner** (matches the chatgpt place page and the anime's walled town) |

**Change.** Captured `blumund/before_00..20.nbt` (box -1590 50 -680 .. -1398 115 -540: the whole R2 town). Placed the old
structure unrotated at corner -1577 60 -673 (box x -1577..-1454, z -673..-558, ground layer y 64 = the flat plate),
24 pieces `b1blu_00..23`, nobody online. Gate faces south: the approach road ends at z -558 between the two road ends
(Tempest road -1450 -570 to the east, western belt -1580 -560 to the west), both 4-5 blocks off the box edge. Kept
outside the walls on purpose: the handover inn (x -1437..-1415, z -605..-577) as the roadside inn on the Tempest road,
two R2 stall huts beside it and the R2 wheat plot south of the box. After: capture `blumund/after_*`, rendered.

**Spots moved** (`design/data/own/spots.toml`, from the blueprint's guild points, every one checked on the after
capture: solid floor, two passable blocks): guild place (-1479 64 -605), guild_inn (-1478 64 -601), receptionists
behind the counter (-1474 64 -610 / -600), Fuze at the branch master's desk on the mezzanine (-1467 70 -612), Kabal /
Elen / Gido by the quest board (-1480 64 -613, -1481 64 -615, -1479 64 -614), general shop by the north-west stall row
(-1538 64 -613); site road -> the approach road (-1515 64 -565). `python tools/gen_data.py` run. The old spots now lie
inside the castle ward wall, so the seven guild NPC entities were teleported to their new spots right away (`tp
@e[tag=ttl.npc.spot.<id>]`); the guild NPC check keeps an NPC where it is while its signature is unchanged, and the
deploy of the new data.js respawns them at the same places. **Until data.js is deployed, a server restart puts them
back at the old spots (in the wall): commit + deploy spots.toml / data.js soon.**

## 7. Sites looked at and kept (no change)

| Site | Candidates compared | Verdict |
| --- | --- | --- |
| Dwargon (780 151 -1390) | R2: 53-wide gate facade with two slate-roofed towers, red/gold banners, arch and dark-oak gate leaves in a sandstone cliff, stepped approach and plaza, cavern city (Dwargo fountain plaza, Gazel's lavender throne hall, arena below). Old `blueprints/dwargon.py`: the same idea (bannered gate in a cliff, carved cavern) at a smaller scale | **keep R2**: same concept, bigger, already wired to the arena and the palace |
| "Dark deepslate shelters" near Dwargon / on the Dwarven Road | the three `extra_waystation_*` (24/11, `programs/extras/extras.py` `waystation()`: 9 x 7 stone-brick platform, tuff posts, deepslate-tile gable roof, bench, cauldron, barrel, smithing table, lantern post, "Dwarven waystation" sign, cobble link to the road) at 603 99 -1270, 358 18 -1137, 14 67 -638; and the Tensura `dwarf_arena` under the cavern floor (y 120-146, stair from 740 151 -1476) | **designed, kept**. They are rest stops with nothing to do yet; owner decision below (waystone) |
| Goblin village (-530 72 -222) | R2: a fenced clearing in dark-oak forest with Tensura thatch huts and a fire; Lerfing used Tensura's own goblin village landmark (same mod pieces) | **keep**: canon-fitting (poor goblin settlement in the forest, Tensura blocks) |
| Englassia (-2900 76 -550) | R2: the owner's handover Free Guild model, Freedom Academy brick quadrangle with clock tower, ~20 townhouses, fountain plaza. Old `blueprints/englassia.py`: academy with clock tower, guild hall, walls, square | **keep R2** (holds the owner's handover guild model); it is spread thin on open grass: densify / pave in a later batch |
| Laura (1340 108 1180) | rebuilt 26/11 at the owner's request (laura_v3: needle spires, waterfall, terrace palace) | **keep** (owner rule: keep the concept); not re-surveyed in this batch |
| Tempest / handover village (0 69 0) | protected handover village (rimuru_r2_settlement) | not touched (protected) |

## Summary per site

| Site | Verdict | Change | Pieces / cells |
| --- | --- | --- | --- |
| City of the Forgotten Dragon | old canon structure better | replaced, rotated to face the river road; spot `temple` + road moved | 21 pieces, 665,500 cells |
| Sacred Mountain east edge | defects (fin, pillars, floating sheets) | fin/pillars removed, slope blended | 13 pieces, 28,401 cells |
| Sacred Mountain east ridge | sheer 27-30 block faces | scree / grass skirts | 17 pieces, 29,515 cells |
| Lubelius precinct | open gables, floor-length lancets | gables closed, sills added | 7 pieces, 138 cells |
| Arrival burnt forest | Ifrit craters and fire | restored from the pre-damage copy | 80 pieces, 14,995 cells |
| Dragon's Nest | old canon structure better | replaced (path kept) | 10 pieces |
| Blumund | old canon structure better | replaced, guild spots moved, NPCs moved | 24 pieces, 747,968 cells |
| Dwargon, waystations, arena | designed | kept | - |
| Goblin village, Englassia, Laura, Tempest | fine / owner's | kept | - |
