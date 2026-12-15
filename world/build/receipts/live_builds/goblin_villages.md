# Goblin villages (15/12/2026): river bend, stone ford, thornwood

The three goblin tribes of `design/data/tribes.toml` that had no village. Yasuke approved the builds on 09/12/2026.
Live server (R2 own world, seed 2026), region J. Own designs (our interpretation of the poor goblin village of the first
volume: crude wood, hides, thatch); the straw roofs and beds are Tensura's own blocks (`tensura:thatch_*`).

| | River bend | Stone ford | Thornwood |
| --- | --- | --- | --- |
| Village centre (fire) | -340 70 483 | -408 64 -519 | 148 74 -429 |
| Cells changed, box | -361 63 405 .. -309 86 504 | -444 56 -557 .. -378 76 -421 | 6 71 -453 .. 175 85 -406 |
| Why here | inside of the bend where the river turns from south to south-east; water on two sides | the river was already 1-3 deep here, with gravel and rock on the bank | dense dark oak forest on level ground |
| Huts (beds) | 5 (16) + chief (2) = 18 | 6 (18) + chief (2) = 20 | 5 (14) + chief (1) = 15 |
| Chief's hall | a river barge washed up and turned over | a barrow behind a front of standing stones | a hollow giant stump with a hide roof |
| Huts | straw roofs, mud walls; two on stilts over the bank | round, fieldstone, sunk one block, sod roofs | bark and hide tents, sunk one block, roof to the ground |
| Food and store | jetty, punt, eel nets, fish rack, smokehouse, potato and beetroot garden, food store on legs | two walled barley plots, fish weir with trap, quern, harvest store | mushroom beds, berry patch, hide frames |
| Edge | driftwood stakes, the river | dry-stone wall, the river levee | thorn hedge (stakes with spikes, brambles), lookout in an old oak |
| Path | 62 cells north to the road at -352 69 405 | 129 cells: down the west bank from the bridge road at -438 66 -421, then over the stepping stones | 142 cells west to the Dwarven Road at 7 73 -441 |
| Chief's spot (block under him) | -340 70 479, facing south | -404 64 -519, facing west | 153 74 -431, facing west |

Beds = the tribe's `size`. Each trail has a torch post about every 12 blocks and a sign at the road and at the village.
The ford: the river bed was raised to one block deep (gravel) over x -436..-429, z -521..-518; the stepping stones are full
stones and half-awash slabs, so it can be walked without jumping.

## How it was placed

Same safety as batches 1-4: captured first (`goblin_<site>/before`), one structure file per village with only the changed
cells (each under 32,768), `place template` from `generated/ttlgob/structures/` with its box forceloaded, nobody online,
read back on a fresh capture (`goblin_<site>/final`), forceloads removed. Road cells were locked. Trees were felled only
under the buildings and the fire; leaves that lost their trunk went with them.

| Piece | Cells | Read back | Difference |
| --- | --- | --- | --- |
| `riverbend_v1` | 6,376 | 6,374 | 2 path cells under the fish rack became dirt |
| `stoneford_v1` | 8,376 | 8,352 | 23 wheat fell for lack of light under the trees, and one torch that stood on it |
| `stoneford_v2` | 33 | 33 | four torch poles in the plots, the wheat sown again |
| `thornwood_v1` | 6,497 | 6,490 | 7 loose forest mushrooms next to torches fell; not replaced |

No cell outside the plan changed. Read back a second time after the PC crash of 15/12 (23:05): the same, nothing missing.
Checked on the read-back blocks: the chief can be reached on foot from the road, his spot has two free blocks, and no full
block inside a village is without block light.

The terrain work of 09/12 and 15/12 (its passes a1 and a1r) had already shaped parts of this ground; the villages stand on
the result. A later repair or sculpt pass must skip these boxes (24-block margin included):
river bend -392 368 .. -276 538, stone ford -474 -589 .. -354 -386, thornwood -14 -484 .. 204 -380 (x z .. x z).

**Undo:** the `before` pieces, as in `batch1.md` (copy under a new name, forceload, `place template` at the corner in
`before.index`). Programs: `world/build/programs/goblin_villages/` (`rb.py`, `sf.py`, `tw.py`, `place.py`).
