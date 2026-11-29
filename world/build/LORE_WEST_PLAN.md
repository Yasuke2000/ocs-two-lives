# LORE_WEST_PLAN: Lubelius, Dagruel and the western desert

Status: research plan only. Nothing in the world, server or repo was changed. Date 24/11/2026.
Timeframe: just after the Kijin naming (anime S1 ep. 10). Geography may use later volumes; events may not.

## 1. Source access (what could and could not be read)

| Source | Result |
|---|---|
| tensura.fandom.com (Holy Empire of Lubelius) | HTTP 402, as expected. Not retried. |
| breezewiki.discard.no mirror (Dagruel, Lubelius, Barren Land) | Blocked by Anubis (access denied). Only a search snippet was readable. |
| anibase.net Dagruel | HTTP 403 for fetch; the search snippet was readable (EN/FR/DE). |
| ten-sura.com/map | Too large for the fetcher (> 10 MB). No usable text. |
| ten-sura.com/character/dagruel | 404 (wrong URL guess). |
| gcnovels.jp/reading/slime6.htm (LN vol. 6 sample) | Readable. Says nothing about terrain or climate. |
| ChatGPT branches (`current-contradictions`, `demon-seat-source-limits`, `current-proportion-audit`) | Only our own design docs; no new canon. |

Conclusion: there is no first-hand canon text in hand about the terrain of Lubelius. The findings below are thin on purpose.

## 2. Findings

### Lubelius
- LN vol. 6 sample (https://gcnovels.jp/reading/slime6.htm, "Holy Theocratic Kingdom" in the sample's text): the Church HQ grounds, the Holy Temple with the papal office, a great cathedral, and a sacred peak with an inner sanctum at the top, reached by a stone-stair mountain road. CERTAIN. It gives no climate or terrain.
- Fandom page (only a search snippet, https://tensura.fandom.com/wiki/Holy_Empire_of_Lubelius): theocratic seat of the Western Holy Church, capital Lune, Sacred Mountain with an Inner Sanctum. CERTAIN, but no terrain statement was seen.
- I found NO source that calls any part of Lubelius desert. The owner's objection is not contradicted by anything I could read. A Western Holy Church nation of cities, farmland and a mountain reads as temperate. Treat "temperate" as a well-founded inference, not a quoted fact.
- Neighbours: Lubelius belongs to the western continent beside the Western Nations (Englassia, Falmuth). Exact adjacency is NOT confirmed from a primary source here. The existing map (Falmuth NE on the north coast, Englassia to the SE) is a design choice and is consistent with this.
- It borders Dagruel's land (see below): UNCERTAIN, only one anibase snippet says so, and the French anibase text names a "large arid desert" separating the Holy Empire from the barren land. These two readings differ in an important way (see section 3).

### Dagruel
- Domain: the "sacred ruins of Damargania" (spelled Damalgania/Damargania across sources) on the westernmost continent, next to the "Barren Wastes" / Barren Land. Source: https://anibase.net/en/character/lV2NB/Dagruel (EN snippet); the DE page says the ruins lie at the centre of the "Unfruchtbares Land" at the far western tip; the FR page says "Terre Stérile" at the far west, separated from Lubelius by a large arid desert (https://anibase.net/fr/character/lV2NB/Dagruel, https://anibase.net/de/character/lV2NB/Dagruel).
- Terrain: a barren wasteland (not specifically a sand desert). Later, Veldora's technique restores greenery to the Barren Wastes (via the Dagruel wiki snippet, https://breezewiki.discard.no/tensura/wiki/Dagruel). That implies the land was plain barren ground, not an erg. LATER VOLUME fact, used only as geography.
- Heaven Tower: Veldanava gave Dagruel land and the duty of guarding the Heaven Tower so that Fenn is not released (same Dagruel wiki snippet). So the tower belongs to Dagruel's domain. CERTAIN (secondary source). Our own audit (`C:\ttl\r2-handover\06-lore-en-bronnen\sites.tsv`) already says the exact desert location of the tower is original, not canon.
- "Holy Void of Damargania" is OUR name (nothing in the sources I could read uses "Holy Void"). The canon name is Damargania (sacred ruins) in the Barren Land. Keep "Damargania" as the label and drop "Holy Void" from player-facing text if the owner agrees.
- Dagruel's own appearance is later (LN vol. 6 debut per anibase; the Giant war is much later). Nothing about him is in play at ep. 10; keep him out of the build.

### Coleus
- The official OVA notice (https://www.ten-sura.com/news/anime/tensura/news/post/8574, as cited in LOCATIONS.md and sites.tsv; not re-fetched this run) places a separate desert kingdom Coleus between Englassia and Lubelius. Our own audit marks it "official side story", later than E10, and says its association with region V is not Damargania sovereignty. So the desert between Englassia and Lubelius is COLEUS's, not Dagruel's. CERTAIN per our audit, UNVERIFIED by me this run.

## 3. Verdict on the owner's two remarks
1. "Lubelius is not in the desert": agreed. Nothing supports desert terrain; the generated map is wrong at the Holy City and Sacred Mountain.
2. "Dagruel is more west, in the wastelands": agreed. Barren Land at the far western edge, wasteland rather than sand. One caveat: the Heaven Tower is Dagruel's, so it should lie in his (western) land, not behind Lubelius's doorstep. Our tower at (-4200, -200) is only about 500 blocks from the Holy City, which reads as too close.
Uncertain: whether Lubelius and the Barren Land are directly adjacent or separated by an arid stretch (the FR snippet). The Coleus belt fits the "separated by arid land" reading, so the plan below uses it.

## 4. Map-change proposal (world coordinates, x/z in blocks, chunk = 16)

Current `canon_map.txt` (origin 480,384; world = (col-480)*16): L bbox x -4416..-3073, z -1792..-609, ragged; V wraps around it and spans x -6256..-3361 (z -3376..2911, i.e. the entire west).

A. Temperate Lubelius (L), redrawn as a compact block, about 1050 x 800 blocks, plus the existing north-coast strip:
- Box x -4700..-3650, z -1100..-330, with the southern edge dipping to z -150 only for x -3950..-3650 (so Pitch Orchard stays inside).
- Keep the existing L chunks north of z -1100 on the coast (x -4416..-3073, z -1792..-1100) as they are.
- Biomes (already in `canon_regions.json` for L): meadow 3, forest 2, plains, taiga. Suggest taiga/forest on the Sacred Mountain slopes (x < -4250), plains/meadow with fields around Holy City, a few cherry-free meadow patches only. Rivers/lakes: none added.
- Holy City (-3736, -790) sits at the eastern edge; make the eastern gate face the desert belt (fits the existing east-gate axis). Sacred Mountain (-4370, -902) is inside.

B. Coleus desert belt stays (it IS the desert the owner remembers from the OVA):
- Box x -3650..-3330, z -1000..-450, biomes minecraft:desert (and desert_of_death only as a minor accent). Do not extend it north of z -1000 or west of x -3700.
- Keeps Coleus border post (-3520, -860), Caravan Parley Yard (-3347, -609), Road inn (-3422, -656) and Sandglass Foundry (-3549, -561) in sand, which suits all four. Add a 60-block grass/scrub ecotone at x -3700..-3640.
- Englassia (G) western border at about x -3520: leave G untouched; the belt just meets it.

C. Dagruel / Damargania wasteland, further west and south:
- Keep as V: everything west of x -4750 (z -1100..+1500) and the south block x -4750..-3600, z -330..+1500.
- Make it barren, not sandy: tensura:barren_land 4, minecraft:badlands 2, tensura:desert_of_death only 1 (patches). Surface: coarse dirt, gravel, red/grey terracotta, dead bushes; the sand stays in the Coleus belt only.
- Core of Dagruel's land: x -6200..-5000, z -600..+800 (the "sacred ruins"). No build exists; leave empty or add a tiny sealed ruin later.

D. Existing sites afterwards

| Site | Position | Lands in | Action |
|---|---|---|---|
| Holy City Lubelius | -3736, -790 | L (edge) | Keep. Needs grass/dirt around it (live edit). |
| Sacred Mountain | -4370, -902 | L | Keep; top y 175 already green. Recolour surround. |
| Coleus border post | -3520, -860 | desert belt | Keep. |
| Caravan Parley Yard / Road inn | -3347,-609 / -3422,-656 | belt | Keep. |
| Sandglass Foundry | -3549, -561 | belt (tagged Lubelius) | Keep. Retag as belt/Coleus border in docs (it is a desert-themed build). |
| Pitch Orchard Terraces | -3791, -252 | L (via the southern dip) | Keep; an orchard suits temperate land. Protected base-world build: edit around it only. |
| Heaven Tower | -4200, -200 | V barren land | Keep in V (belongs to Dagruel) but retheme the surround from sand to barren_land. Optional: later move it west to about x -5400, z -300 only if the owner wants it deep in Dagruel's land; it is a built, sealed landmark so a move costs a rebuild. Recommendation: do not move now. |

## 5. Live edit versus raster changes

Live edit on the already generated world (no raster change, fastest, reversible by backup):
- Region A: surface swap sand to grass_block, the 3 blocks below to dirt (sandstone to dirt), `set_biome` to meadow/plains/forest/taiga per section 4, then vegetation (grass, flowers, trees, some farmland patches). Skip build footprints and protected adventure sites (Holy City, Pitch Orchard); work in chunk batches and exclude the Sacred Mountain stone.
- Region C: sand to coarse dirt/gravel/terracotta, set_biome to barren_land/badlands. Smaller surface change, no vegetation.
- Region B: no change.
- Risks: fluids and water table under old desert, chunk lighting (relight), sand-over-water edges, cacti/dead bushes to remove, mobs that already spawned as desert variants.

Needs the design rasters changed (do it if the world is ever regenerated, otherwise worldgen will reintroduce sand):
- Redraw regions L, V and a new Coleus belt in `world/map.svg`, then re-run `tools/world/svg2rasters.py` to regenerate `canon_map.txt` and the biome rasters; update `canon_regions.json` (V profile: barren_land first, desert_of_death patches; add a belt profile with minecraft:desert). This is the proper source fix, and the live edit should match it exactly so a later regen does not move borders.
- Rename "Holy Void of Damargania" to "Damargania" in `canon_regions.json` / docs (the subtitle uses the Japanese for "Holy Void Damargania"). Optional.
- Update the LOCATIONS.md and sites.tsv region tags (Sandglass Foundry from Lubelius to the belt; Heaven Tower note "Dagruel's, barren land").

## 6. Certain versus uncertain
Certain: no source I read calls Lubelius a desert; Dagruel's land is the Damargania ruins in the Barren Land far west; Heaven Tower belongs to Dagruel; our "Holy Void" is our own name.
Uncertain: exact terrain of Lubelius (no text seen); whether Lubelius touches the Barren Land directly; Coleus placement (taken from our audit of the OVA notice, not re-read); all wiki claims come from search snippets of blocked pages. A human with browser access should check the Fandom pages Holy Empire of Lubelius, Dagruel, Barren Land and the ten-sura.com/map before the large live edit.
