# Shared brief: building the R2 Tensura world live (night of 24/11/2026)

Owner: Yasuke. Goal for the morning: every assigned location built on the local server, accurate to the anime/LN, with
proof, visible on BlueMap (http://127.0.0.1:8101), plus a status line per site.

## Setup (already running, do not restart anything)
- Local server 127.0.0.1:25566, world = the handover R2 world (seed 2026). Bridge on 127.0.0.1:25599.
- Repo worktree: C:\ttl\r2-src (branch r2-world). Handover package: C:\ttl\r2-handover (read LEES-MIJ.md first).
- Build tool = ttl-forge (tools/forge, same code as the MCP). Call it from Git Bash:
    cd /c/ttl/r2-src && TTL_LOCAL_DIR=/c/ttl/own-world python -I tools/forge/call.py <tool> '<json>'   (or @file.json)
  Tools: bridge_status, get_registry, read_region (summary|heightmap|blocks, load=true generates chunks), preview_build
  (iso/top PNG, lints), apply_build (dry_run default true), paste_structure (.nbt path, rotate), set_biome, job_status,
  list_jobs, undo, cancel, export_program. Images are saved to world/build/forge/*.png: LOOK at them with Read.
  Program language: see the docstring/OPS in tools/forge/program.py and tools/forge/examples/.
- A full pregeneration is running (neoforge generate, ~5 h). If a site is not generated yet, read it with load=true.

## Hard rules
- NEVER: push, commit, touch the main checkout C:\Users\david\Documents\ocs-two-lives, run tools/server.sh (staging),
  run tools/local.sh up/down/restart/reset/sync/test, delete files outside your own new files, stop the server.
  Read-only rcon via `TTL_LOCAL_DIR=/c/ttl/own-world TTL_LOCAL_RCON_PORT=25576 bash tools/local.sh rcon "<cmd>"` is OK.
- No Lerfing or Paulzero builds or templates (CREDITS.md). Use the handover designs (C:\ttl\r2-handover\05-canonlocaties,
  04-avonturen) and your own new programs. Mod blocks only after get_registry confirms the id.
- Do not touch the 9 protected builds (bridge refuses writes there): Rimuru Village box x -47..47 z -59..35 and the 8
  adventure sites in C:\ttl\r2-import\manifest.json.
- Timeframe: just after the Kijin naming (anime S1 ep. 10). No later events, no later NPCs, no destroyed/rebuilt states
  that come later. Follow C:\ttl\r2-handover\06-lore-en-bronnen\sites.tsv `action` per site and LEES-MIJ.md §4.
- Terrain: no big flat carve-outs; fit builds to the ground (foundations down to real ground, no floating parts, no
  buried doors), keep rivers/roads/coast, walkable entrance AND exit. Always dry_run first, then place, then verify.

## Accuracy and proof (the owner checks this)
For every canon location: before designing, collect references. Official sources first: https://www.ten-sura.com/anime/
episode pages (story/noN, they carry stills), https://www.ten-sura.com/map, GC Novels samples; then the fandom wiki
(tensura.fandom.com) for descriptions. Download stills you use to world/build/refs/<site>/ (curl) and LOOK at them with
Read. Compare your preview_build render against the reference before placing; after placing, read the area back and
render it (read_region heightmap image) and compare again. Scale to Minecraft is our interpretation: say so.

## Output per site
world/build/receipts/<site>.json: {id, title, status (BUILT|PARTIAL|HELD|SKIPPED + why), anchor xyz, boxes placed,
job ids, sources [{url, what it shows}], literal (what the source shows), interpretation (what we filled in), checks
(walkable in/out, no floating, roads/water kept), ref images, after-render image}. Keep build programs in
world/build/programs/<site>/*.json. Final report: a table site | status | XYZ | one-line proof, plus problems.
Work efficiently: P0 sites first, do not loop on one site forever (max ~45 min each), keep tool output short.
