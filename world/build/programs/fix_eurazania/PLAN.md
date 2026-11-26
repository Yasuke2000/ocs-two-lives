# fix_eurazania: live apply plan (written 24/11/2026, NOT executed)

Scope: BUILD_AUDIT.md E-A (Eurazania rebiome: E3 barren ellipse, E5 jungle rectangle, E6 snow cap), E-C (the road gap),
and section 2 (the Lubelius leftover patch → forest). Laura's palace and town are a separate package
(`../laura_v2/PLAN.md`); its biome quarts are listed there, not here. Heaven Tower is not touched: it stays where it is
(owner rule, 24/11).

**Source of truth.** Package F1 has already written the target state into the generator sources
(`programs/source_sync/f1.py`, run by `apply.py`; checked by `tools/world/check_sync.py`, the F1 lines). The live jobs
must reproduce those rasters, not re-invent them:

- **Biome per quart (4 x 4 columns) = `pack/config/ttl/world/biome.png` at that pixel**, for every pixel where it differs
  from the pre-F1 copy `world/build/sync_backup/f1/pack/config/ttl/world/biome.png`. The pre-F1 raster equals the live
  biomes in these areas (audit: "live = biome.png raster exactly" for the ellipse; the Lubelius part is the lore_west
  snapshot, 99.96 % agreement). Both files use their own `index.json` palette (the new one adds `minecraft:savanna`,
  `savanna_plateau`, `windswept_savanna` at indices 28–30).
- **The new trail = `roads.json` id `treyni_eurazania_link`** (38 points, centre line and walk y).
- **Read before write.** For every quart the job changes, read the live biome first and store it as
  `[x, z, old_biome]` in `<job>_old_quarts.json` (as `programs/lore_west/biomes3_old_quarts.json`): `set_biome` has no
  undo. If a live quart does not match the pre-F1 raster, do NOT paint it; list it and ask (it means the world changed).
- Every set_biome rectangle spans y 45..300 (as lore_west); the compile step merges equal targets along each 4-block row
  into one rectangle.

Pixel ↔ block: pixel (i, j) covers x = -7680 + 4i .. +3, z = -6144 + 4j .. +3.

## Job list (in this order)

| # | Job | Area (bbox of changed quarts) | Quarts / m² | set_biome calls (row-merged) | Block writes (estimate) | Effort |
|---|---|---|---|---|---|---|
| 0 | Preflight: bridge up, nobody online, `list_jobs` not trusted (audit §3: stuck phases), take the old-quart snapshots for jobs 1–5 | – | – | – | 0 | S |
| 1 | **E3 biomes**: barren ellipse → savanna farmland | x 420..1203, z 868..1359 | 18,183 / 290,928 | ≈ 570 | 0 (biome only) | S |
| 2 | **E3 surface + trees + orchards** | the 14,975 barren quarts (239,600 m²) | – | – | ≈ 930,000 ground + ≈ 24,000 coarse dirt + ≈ 490 trees + 4 orchards | M–L |
| 3 | **E6 massif**: snow cap → bare sacred rock (+ the E5 ecotone on the massif's foot) | x 1180..1627, z 868..1091 | 3,498 / 55,968 | ≈ 428 | snow removal on ≈ 13,000 columns | S |
| 4 | **E5 jungle rectangle**: warped edges, ecotone, north half sparse | x 640..1675, z 1092..2291 | 20,734 / 331,744 | ≈ 1,901 | mega-jungle thinning in the savanna quarts (≈ 100,000 m²), ≈ 100 acacias | S–M |
| 5 | **Lubelius patch → forest** | x -3656..-3521, z -464..67 | 2,676 / 42,816 | ≈ 245 | ≈ 117,600 ground + ≈ 98 trees + ≈ 6,400 tufts | M |
| 6 | **E-C trail** `treyni_eurazania_link` | (555.7,472.6) → (516,612), 147 blocks | – | – | ≈ 450 path + corridor clearing + 1 sign | S |
| 7 | Verify, receipts, BlueMap | – | – | – | – | S |

Total: 49,466 biome quarts (791,456 m², ≈ 3,360 set_biome calls incl. laura_v2's 219), ≈ 1.07 M block writes.
Overall effort **M–L** (≈ 1 long session; the surface jobs are bulk tiles like lore_west).

## 1. E3 biomes (barren ellipse)

Rule (f1.py, E3): every `tensura:barren_land` quart of region B, its outline domain-warped by ±50 blocks (hashed value
noise, seed 20261124) → `minecraft:savanna` where the designed surface H < 90, `minecraft:savanna_plateau` where H ≥ 90.
Ellipse quarts the warp leaves outside take the neighbour biome (plains / jungle / sparse_jungle). Four orchard pads are
`minecraft:plains` blobs (r 18, edge warped ±6) beside `eurazania_road`, 36 blocks off its centre line, at
**(932,948), (1039,938), (1045,1030), (1157,1026)**.

Target counts in this job: savanna 15,034, plains 1,553, sparse_jungle 1,258, savanna_plateau 338 quarts.
From: barren_land 14,975, jungle 1,870, plains 753, sparse_jungle 585.

## 2. E3 surface, trees, orchards

Selector: columns in quarts whose OLD biome was `tensura:barren_land` (14,975 quarts, 239,600 columns; live surface 97 %
sand, mean y 72; audit E3).

- **Ground** (lore_west pass-1 method): surface `sand`/`sandstone` → `grass_block` with 3 `dirt` below; leave ≈ 10 %
  as `coarse_dirt` patches (value-noise threshold, patch size 6–14 blocks, ≈ 24,000 columns). Remove `dead_bush`.
  Estimate ≈ 232,000 sand columns × 4 = **≈ 930,000 writes**, run as 64 x 64 tiles in the bridge's tick budget.
- **Trees** (only in quarts whose NEW biome is savanna / savanna_plateau, 15,372 quarts ≈ 246,000 m²):
  acacia 60 % / oak 40 %, in clumps of 2–5, **≈ 2 trunks per 1,000 m² → ≈ 490 trees (≈ 295 acacia, ≈ 195 oak)**,
  every trunk on its own grass block, no two canopies merged into a wall. Oak: 5–7 high; acacia: vanilla shapes.
- **Orchards**: on the 4 pads, a fenced plot ≈ 24 x 24 (oak fence, 1 gate toward the road, a 1-wide `dirt_path` lane
  to the road) with 4 x 4 fruit trees (oak trunk + `oak_leaves` mixed with `flowering_azalea_leaves`, as Laura's
  orchards), ≈ 400 fence/path blocks and 16 trees per pad (64 in total).
- **Exclusions**: Echo Ash Kiln box (1075,71,1179) + 3 (its "warm_dry" habitat fits savanna; keep its 158-block trail);
  roads: half-width + 4 of every road in `roads.json`; any `dirt_path` cell + 3; water; protected boxes + 4.

## 3. E6 massif (snow cap)

Rule: in x 1180..1660, z 820..1090, snowy / frozen biomes → `windswept_savanna` where H < 200; every land quart with
H ≥ 200 → `stony_peaks`. The job also carries the E5 ecotone quarts that fall in this box.
Target: sparse_jungle 1,503, stony_peaks 833, savanna_plateau 801, windswept_savanna 281, savanna 77, plains 3.
From: jungle 2,460, snowy_slopes 811, plains 166, sparse_jungle 61.

Surface: in the 811 former snowy_slopes quarts (≈ 13,000 columns) remove `snow`, `snow_block` and `powder_snow` down to
the first other block: at y ≥ 200 the exposed cell becomes `stone` (20 % `gravel`/`andesite` speckle), below 200
`grass_block` over dirt (`coarse_dirt` on slopes steeper than 1:1). Never leave `powder_snow` (a trap). Keep the
source lake (Laura headwater basin, level 139) and its stream untouched.

## 4. E5 jungle rectangle

Rule (f1.py, E5): in x 600..1700, z 860..2290 the jungle / sparse_jungle / plains field is domain-warped by ±50 blocks;
a 32–96-block (64 on average) ecotone inside every jungle edge becomes `savanna` or `sparse_jungle` by noise; jungle
north of a warped z 1800 line (and west of x ≈ 1100) becomes `sparse_jungle`. Savanna above H 90 is savanna_plateau.
Target: sparse_jungle 12,073, savanna 6,365, plains 2,282, jungle 14. From: jungle 17,385, plains 1,779,
sparse_jungle 1,570. The longest straight N–S edge left is 64 blocks (was 900).

Surface/trees: biome only, except in the 6,365 quarts that become savanna (≈ 101,800 m²): fell every **mega jungle
tree (2 x 2 trunk)** whose trunk stands there (logs, leaves, cocoa and vines; refill the root holes with dirt/grass),
keep small jungle trees, then plant acacia at ≈ 1 per 1,000 m² (≈ 100). Read the trunk list first (count it in the
receipt; the audit did not measure it).

## 5. Lubelius leftover patch → forest

Area (audit §2, measured): x -3655..-3519, z -465..+70. Rule (f1.py): every barren_land / desert_of_death / badlands
quart in x -3660..-3515, z -470..75 → `minecraft:forest` west of a warped x -3570 line (±40), `minecraft:plains` east of
it (ecotone toward the Coleus belt); a 40-block clearing round Mirror Catchment (-3563,70,-357) stays plains.
Target: forest 1,724 quarts (27,584 m²), plains 952 (15,232 m²). From: desert_of_death 1,728, barren_land 813,
badlands 135. The forest chunks are region L in `canon_map.txt` now (113 chunks in the box; Mirror Catchment's chunk
stays V). Leave the stray cells at x ≈ -3800 beside `pitch_orchard_r2_terraces` (outside the box).

- **Ground**: sand → grass_block + 3 dirt (≈ 29,390 sand columns → **≈ 117,600 writes**); remove ≈ 270 dead bushes;
  short grass / fern on ≈ 15 % of the columns (≈ 6,400).
- **Trees**: oak 55 % / birch 45 %, small (5–7 high), in clusters; forest part ≈ 3 trunks per 1,000 m² →
  **≈ 83 trees (46 oak, 37 birch)**; plains strip ≈ 1 per 1,000 m² → **≈ 15**. Every trunk on its own ground. No palms.
- **Exclusions**: `western_desert_caravan` (crosses at z ≈ -296, x -3700..-3480) half-width + 4; `dirt_path` + 3;
  water; the Mirror Catchment clearing (r 40, no trees; its `open_dry` habitat and 34-block trail stay);
  `mud_lantern_r2_posts` (-3513..-3494, -252..-226) and `pitch_orchard_r2_terraces` (-3798..-3778, -252..-224) + 4.

## 6. E-C trail `treyni_eurazania_link`

Centre line = `roads.json` `treyni_eurazania_link` (Catmull-Rom through (555.7,472.6) on `treyni_marsh_trail`,
(557,492), (550,528), (534,564), (520,592), (516,612) on `eurazania_road`); 147 blocks; terrain y 70.4–71.3 (flat, no
water). It stays 8.7 blocks off the forest shrine box (533..547, 469..481) and 10.2 off the Treyni shrine box
(494..506, 594..620).

- 3-wide terrain-following surface as `trails_siss_ameld`: `dirt_path` 70 % / `coarse_dirt` 20 % / `gravel` 10 %,
  `cobblestone_slab` half steps where the ground steps 1 block (few here). ≈ 147 x 3 = **≈ 450 surface blocks**.
- Clear leaves/logs/plants in a 7-wide corridor up to 4 blocks above the path (old_growth_spruce_taiga / meadow).
- One oak sign at the north junction: "Eurazania →" / "Tempest ←" (era-safe, no names of later events).
- Mark the receipt `fix_eurazania` with the job ids; the source is already synced.

## 7. Verification

1. `read_region mode=summary` over every job box: biome per quart = `biome.png` (0 mismatches outside protected boxes);
   the old-quart files exist and count exactly the changed quarts (18,183 / 3,498 / 20,734 / 2,676).
2. Surface: in the ellipse ≤ 1 % sand left (outside exclusions), ≈ 10 % coarse dirt; in the Lubelius patch ≤ 1 % sand;
   on the massif 0 `snow`/`powder_snow` at the surface.
3. Trees: trunk count per job within ±15 % of the plan; ground flood fill (method of `review/scan.py`): 0 floating
   logs/leaves; no tree inside a road corridor or the Mirror Catchment clearing.
4. Roads: BFS over path blocks from `treyni_marsh_trail` (540,470) reaches `eurazania_road` (500,600) and on to
   (1500,1500) (the audit's E8 test); sample every 8 blocks of the new trail = path block.
5. `python tools/world/check_sync.py` stays green (sources unchanged by this package).
6. BlueMap: re-render the tiles of x 300..1700, z 800..2300 and x -3700..-3500, z -480..80; the pale oval and the snow
   blob are gone. Update `BUILD_AUDIT.md` E3–E6, E8 and §2 to FIXED with the job ids.

Rollback: blocks by bridge `undo` (newest first); biomes from the `_old_quarts.json` files (set_biome per quart).
