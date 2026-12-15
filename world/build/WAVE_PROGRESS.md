# Wave progress (GRAND_DESIGN §5.3)

Kept by the implementing agent so a follow-up can continue. Paths under `pack/kubejs/server_scripts/ttl/` unless noted.

## Environment notes (Wave 1, 24/11/2026)

- Local server `C:\ttl\own-world\server` (RCON 25576): `export TTL_LOCAL_DIR=/c/ttl/own-world TTL_LOCAL_RCON_PORT=25576`.
- **Do not run `tools/local.sh sync` while the map-fix agent works:** it would copy their in-progress world rasters
  (`pack/config/ttl/world/*`, `canon_regions.json`) to the server and restart it. Wave 1 files were copied one by one
  into the server and local.sh's baseline (`$TTL_LOCAL_DIR/pack`), then `/reload`.
- **`python tools/gen_data.py` fails right now** on the map-fix agent's `canon_regions.json` (no `lerfing` block, renamed
  landmarks). Wave 1's tables (`away`, `story`, `rumours`, `discord`, `shops`, `market`, `npcs`) were written into
  `generated/data.js` by a targeted patch (only those top-level tables, rendered by gen_data itself with this wave's checks
  running). Once the map fix lands, a plain `python tools/gen_data.py` reproduces the same file.

## Wave 1: the world talks, shops open, the clock ticks

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| GD-A1 tick spine + ledger | **done** | `world/day.js`, `world/away.js`, `world/commands.js` (second registry block), +line `nations/nations.js`; `design/data/away.toml`, `story.toml [[away.line]]`, director event `world_day` | `away.rcon` ok |
| GD-A2 return report | **done** | `world/report.js`; `story.toml [report]` | `report.rcon` ok |
| SO-E2 + SO-I2 news, gazette, rumours | **done** | `discord/news.js`, `discord/gazette.js`, `world/rumours.js`, +line `discord/hall.js`; `discord.toml [channels] world_news rumours`, `[news]`, `[gazette]`; `design/data/rumours.toml` | `discord_news.rcon` ok |
| EP1 shops | **done** (Dwargo keeper has no spot: Dwargon is not standing on the own world yet) | `market/shop.js`, `market/commands.js`, +line `story/cast.js`, `tools/gen_npcs.py` (shop kinds), `tools/gen_data.py` (`check_away`, `check_rumours`, `check_shops`); `design/data/shops.toml`, `market.toml`, `npcs.toml` (3 kinds, 2 spots), `story.toml [shop.greeting]`, 3 presets | `shops.rcon` ok |
| EP0 TenSura Guild jar | **done** (CF check passed: packwiz-installer downloads the jar; restart done 24/11 23:57; residual: 2 hard-coded fallback dwarf tasks, see decisions.md) | `pack/mods/tensura-guild.pw.toml`, `pack/kubejs/data/tensura_guild/**` (biome modifier, structure set, 4 advancements, 38 dwarf_tasks), `pack/kubejs/data/forge/tags/worldgen/biome/has_structure/adventurer_guild.json`, `compat/tensura_guild.js`, `pack/kubejs/client_scripts/ttl/hide_guild_items.js`, L2 blacklist, `tools/gen_guild_overrides.py`, `tools/validate.py`, `CREDITS.md`, `ops/probe.js` (reruns), `pack/config/tensura_guild-common.toml`; receipt `receipts/probe_tensura.json` | `laplace_jar.rcon` ok; probes guild_jar, dwarf_click, statue = pass |

Baseline before Wave 1 (`tools/local.sh test all`, own world, 24/11 22:07, 5959 s): 67 passed, 2 skipped, 18 failing
(bosses, build_repair, builds, cast, companions, domains, enemies, guild_npcs, mortal_waypoints, npc_defend, quests,
sidequests, spirit_domain, tempest_pass2, walpurgis, works, world, world_landmarks). Outputs saved in the agent's scratchpad.

Rhino gotcha found here: `var x` redeclared inside a `try` block shadows the outer `var x` (block scope), so the outer
one keeps its first value (`TtlShop.sread` always returned an empty record until fixed).

After Wave 1 (`tools/local.sh test all`, 25/11 00:00, 5949 s): **73 passed, 2 skipped, 17 failing**: the same failures as
the baseline minus `builds` (passed this time), plus the 5 new tests green (away, report, discord_news, shops, laplace_jar).
No new failures. Final `validate.py` (25/11 ~01:50): `gen_data --check` now passes (the map fix restored it, and it confirms the
patched `generated/data.js`); 2 problems left, neither from Wave 1: docs/configs.md stale (already before) and
`world/map.svg [canon] laura` (the map-fix agent's Laura work).
`world_day` also has an `events.toml` entry now (manual only, silent); away/events/events_pack/report rerun green after it.

Open for a follow-up: a Dwargo keeper spot once Dwargon stands on the own world (`npcs.toml`, the `shop_dwargo_smith` kind
exists); `discord.toml` channel ids for #world-news and #rumours once the channels exist; run a plain
`python tools/gen_data.py` after the map fix (it must reproduce `generated/data.js`).

## Wave 2: the jester walks, markets live, names matter (25/11/2026)

Environment: as Wave 1 (own world, RCON 25576). The map agents finished during this wave; `gen_data.py` runs clean again
(a plain run regenerates `generated/data.js`, `anchors.js`, `tests/anchors.env`). Test cell for every Wave 2 test: the
Wave 0 probe platform (x 0, y 150, z -3000, open sea; `ttl probe setup` / `ttl probe cleanup`, bot TtlBotProbe).

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| EP1b Laplace | **done** | `market/laplace.js` (new); `market/shop.js` (extension points: extra goods, hooks, service goods, keepers, P/event functions), `market/commands.js` (buy arg), `compat/tensura_guild.js` (count, stale visit refused, expect moved to laplace.js); `shops.toml` [laplace] + stops + rumour/rare goods + [[shop]] laplace; `market.toml` roving market laplace; `roads.toml` laplace.errand; `sidequests.toml` quest laplace_errand; `events.toml` laplace_visit | `laplace.rcon` ok |
| SO-I1 + SO-M4 intel | **done** | `intel/intel.js`, `intel/commands.js` (new); +line `sidequests/side.js` (discover -> token; the design's places.js has no discovery); `shops.toml` [intel] + intel goods + [[shop]] fuze_intel (keeper tag ttl.npc.fuze); `sidequests.toml` [intel] token_places; `away.toml` kind intel; `story.toml` away line | `intel.rcon` ok |
| EP2 markets | **done** | `market/market.js` (new); +lines `economy/guild.js` (region kills, city-bounty coffer), `economy/merit.js`, `world/enemies.js`, `economy/sinks.js` (markets line), `discord/gazette.js` (market section), `world/rumours.js` (market facts); `market.toml` [prosperity] [wants] [coffer] [city_bounty] [[event]]; `economy.toml` 2 city bounties (funded_by); `rumours.toml` 3 market rumours; `events.toml` market_day | `market.rcon` ok |
| SO-P1 + SO-I3 treaties | **done** | `nations/treaties.js` (new); +lines `nations/nations.js` (allied, ally, unally, declareWar, info lines), `market/shop.js` (oathbreaker band); `nations.toml` [treaty] | `treaties.rcon` ok |
| GD-B3a formula | **done** (offline green) | `battle/formula.js`, `tests/battle_formula.js`, `tests/test_battle_formula.py`; `battle.toml` [cp] | `python -m unittest tests.test_battle_formula` OK |
| GD-B1 roster | **done** | `subs/subs.js`, `subs/menu.js`, `subs/commands.js`; `subs.toml` | `subs.rcon` ok |
| GD-T1 Name Ledger | **done** (exit met: Gruzzle, a goblin named through Tensura's own naming call, is on the roster with CP 57) | `subs/naming.js`; `subs.toml` [naming] [names]; `pack/config/tensura/entity/player_config.toml` randomNames (canon names out: needs a restart) | `naming.rcon` ok |
| Dwargo shopkeeper | **done** (spawned 773.5 151 -1469.5; `shop expect open dwargo_smith yes` by it) | `npcs.toml` spot shop_dwargo_smith at 773 151 -1470 (Dwargon cavern, before Kaijin's former smithy) | checked in game |

gen_data checks added: check_shops (laplace, intel, roving markets, market knobs, city bounties, token places),
check_treaty, check_battle, check_subs; RUMOUR_WHEN/SLOTS extended.

Baseline before Wave 2 (`tools/local.sh test all`, own world, 25/11 01:53-03:07, run stopped by the coordinator during
`works` to free the lock for a mods boot test): 89 of 92 tests run, 14 failing (bosses, build_repair, cast, companions,
domains, enemies, guild_npcs, mortal_waypoints, npc_defend, quests, sidequests, spirit_domain, tempest_pass2, walpurgis); not
run: works, world, world_landmarks (all three failing at the end of Wave 1). Matches Wave 1's end state (17 failing).
Outputs saved in the agent's scratchpad (baseline_out/).

Wave 2 environment findings (Rhino / KubeJS 2101 on this server):
- `/reload` does NOT fire `ServerEvents.loaded`: Wave 2 starts its loops and listeners on the first `ServerEvents.tick` after a
  load (subs poll, naming listeners, market P cache), with a stamp so the older loop stops.
- `java.lang.System` is blocked by the class filter (naming's listener generation lives in server persistentData instead).
- Use `entity.uuid` / `TtlLife.uuid(player)`, never `getUuid()`; `ServerLevel.getEntity(UUID)` did not find entities from
  Rhino: subordinates are found by their `ttl.sid.<id>` tag.
- The probe platform's bot stands at z -3008.5 (`Z - R + 1.5`): keep test entities within 16 blocks of it.
- `tools/local.sh sync` was refused by the permission classifier for this agent: files were copied one by one into
  `server/` and local.sh's baseline `pack/` (as in Wave 1), then `/reload`. The coordinator's sync + restart at 03:07 put
  every Wave 2 file (and the player_config.toml randomNames change) on the server, so nothing is pending a restart.

After Wave 2 (`tools/local.sh test all`, 25/11 03:27-05:06, 5907 s, 98 tests): **77 passed, 2 skipped, 19 failing**. That is
Wave 1's 17 failures, plus build_bridge and laplace:
- `build_bridge`: environment, not Wave 2. The coordinator's 03:07 refresh put ttl-portals-0.9.3.jar (no `/ttlbridge`)
  back next to ttl-portals-local.jar. The coordinator patched local.sh (mods_changed); a `tools/local.sh sync` (gradle
  build + restart) is still to run, because this agent's permission classifier refused it. After it, rerun build_bridge.rcon.
- `laplace`: a second run in the same week found the weekly Church mark and today's demand left over from the first run.
  Fixed (`/ttl laplace reset <p>`, `ttl shop restock` at the start); green twice in a row since.
The new tests intel, market, treaties, subs and naming passed inside the full run. validate.py: one problem, world/map.svg
[canon] laura, which was there before and is not Wave 2's. docs/dev/ttl-commands.toml has rows for every Wave 2 command.
ttl-commands.md was not regenerated: gen_ttl_commands.py refuses while older commands (works probe, choice testonly,
landmark remove, ...) have no row.

## Regression fix (25/11)

Starting point: the full run of 25/11 03:27-05:06 (98 tests: 77 ok, 2 skipped, 19 failing). Environment as Waves 1-2 (own
world, RCON 25576); every script change was copied into `server/` and local.sh's baseline `pack/`, then `/reload`
(`tools/local.sh sync` not used). Most failures were tests (or code) that assumed the old generated world: on the R2 own
world the Lerfing-era placers are off on purpose (`ttl.world.own`, life/own_world.js), Tempest is the hand-built handover
village and the towns are hand-built, so nothing has the scripts' placement records (`ttl.tempest.arrival`, residents,
`ttl.build.<name>.corner`).

New test directive `@placers` (tools/test_lib.sh, counted by tools/ingame.sh): first line of a test that checks what the
Lerfing-era placers made; on an own world (`/ttl world own` on) it prints "skipped: own world ..." and test-all counts it
as skipped, not failing (TTL_OWN_WORLD=1/0 overrides). Where only part of a test needed placed towns, that part was moved
into a new `_placed`-style test with `@placers`, with every assertion kept; the rest still runs on the own world.

| Test | Cause | Fix |
| --- | --- | --- |
| world | The coast probes (`coast_in/out`) were Lerfing's Sarion coast, open sea on the own world | New `design/data/own/probes.toml` (`own_coast_in/out`, Sarion's own-world south coast at x -1408), read by `tools/anchors_env.py`; world.rcon uses them. Green |
| laplace | The errand picks a random destination; `ballachia` is a build, not placed on the own world, so 1 run in 6 refused it ("expected errand yes, got no") | `market/laplace.js`: only destinations that resolve in this world. Green (the 03:27 holy_church failure was the old same-week bug, already fixed in Wave 2) |
| build_repair | `ttl build place` waited in `othersBusy` for Tempest/Dwargon versions that never come on the own world (15 x 10 s), so the test read the old record | `life/builds.js`: no wait for Tempest/Dwargon on an own world. Green (builds too) |
| bosses | Reload bug: the boss poll loop is started in `ServerEvents.loaded`, which `/reload` does not fire, so after any reload the old scripts' loop finishes bosses with the old `TtlDiscordStory` (it never saw the bot log in: 0 lines). Every test-all followed a reload | `bosses/boss.js`: the loop starts on the first tick after a (re)load with a stamp (the Wave 2 pattern). **Needs a restart**: the pre-fix loop still runs on the server (no stamp) and races the new one; green when run alone |
| mortal_waypoints, walpurgis, quests, spirit_domain | `TtlOwnWorld.skip` in builds.js switched off ALL canon builds, also those in our own dimensions (Mortal Realm waypoints, `walpurgis_hall`, `spirit_dwelling`): the walpurgis and spirit_domain dimensions have no regions at all | `life/builds.js`: on an own world only the overworld builds are left out (`ownSkip`: boot queue, `place all`; `list` says "hand-built (own world)"); landmarks.js `list` likewise. **Needs a restart** (the boot queue places the 8 builds in their dimensions; `/reload` cannot). quests failed only on the Walpurgis Hall |
| spirit_domain (gate part) | The gate `spirit_gate` is an overworld build; on the own world it is the inert F4 arch, not placed by the script | Split: spirit_domain.rcon = the Dwelling (tp in, arch back); spirit_gate.rcon = the full old test, `@placers` |
| cast | (1) `verify` expected our own PNG skin on every kind, but the EP1 shopkeepers wear a built-in variant (gen_npcs writes SkinData only when the PNG exists): "shop_dwargo_smith wears no skin of ours"; (2) Tempest spots need `ttl.tempest.arrival` | (1) `tools/gen_data.py` derives each kind's `texture` (as gen_npcs does; KubeJS cannot read files), `story/cast.js` checks that. (2) Tempest spot checks moved to cast_tempest.rcon (`@placers`). Green |
| guild_npcs | Placement part needs Tempest's longhouse and Blumund placed by the scripts | Board/turn-in rules stay in guild_npcs.rcon (green); placement moved to guild_npcs_placed.rcon (`@placers`) |
| companions | `ttl sidequest goto tempest_green` (needs placed Tempest) only to stand somewhere; nothing depends on it | gotos removed (bots stay at spawn), comment says why. Green |
| domains | Residents (Rigurd, goblin_3) are placed by life/tempest.js | Domain/edit/conflict part green on the own world; residents moved to domains_residents.rcon (`@placers`) |
| npc_defend | Same: resident gear needs placed Tempest | Adventurer part stays (green); residents moved to npc_defend_residents.rcon (`@placers`) |
| enemies | Camp coordinates were Lerfing's (1818 420); the camp is at 79 -705 on the own world (enemies.toml). Tempest half needs residents | enemies.rcon follows the camp's own-world spot (green); Tempest half moved to enemies_tempest.rcon (`@placers`) |
| sidequests | Travel/deliver/fetch/adventurers use places that are offsets in the scripts' town builds (tempest_green, dwargon_plaza, englassia_guild) | World/landmark-anchored parts (cull, escort) stay, the region cull stands in Blumund by its anchor (green); the rest moved to sidequests_towns.rcon (`@placers`) |
| works, tempest_pass2, world_landmarks | Check what the Lerfing-era placers make (works retired on the own world, decisions.md 23/11; Tempest and the landmarks are hand-built) | `@placers` (skipped on the own world) |

Not done on purpose (owner decision needed): no fallback positions for places, guild NPC spots and Tempest residents in
the hand-built towns. A centre-of-anchor guess would put the receptionist, Rigurd or the ambient adventurers on roofs of
the protected handover village. Until each own-world site gets registered positions (an own-world site registry: arrival
point, plazas, NPC spots, residents), those features are off on the own world, and the `@placers` tests say so.

Also: `life/own_world.js` had `.requires(op)` on the shared `world` node (the generator read `/ttl world where` as
op-only; in game it depends on load order): moved to `own`. `docs/dev/ttl-commands.toml` got the missing rows (bedspawn,
drops, spawns, stash `<target>` paths, registry testclear, world own, landmark remove, works probe, choice testonly) and
the own-world notes on `build list/place`; `ttl-commands.md` regenerated, `gen_ttl_commands.py --check` ok.
`python tools/validate.py`: validation passed (packwiz not on PATH here, index freshness skipped).

After (`tools/local.sh test all`, 25/11 21:59-22:27, 1678 s, 105 tests): **88 passed, 12 skipped, 5 failing**: bosses,
mortal_waypoints, quests, spirit_domain, walpurgis, all waiting for a restart (above). Skipped: the 2 old ones and the 10
`@placers` tests. Other reload-started loops (`ServerEvents.loaded` + scheduleInTicks, e.g. guild_npcs' check) likely have
the same stale-after-reload problem as the boss loop; not touched, no test showed it.

## Own-world spots (26/11)

Owner approval (Yasuke, 25/11): register NPC and quest positions in the hand-built towns of the own world, so the features
switched off there by the regression fix come back. Decision: design/decisions.md 26/11/2026.

**Format.** `design/data/own/spots.toml`: `[[site]]` (id = anchors.toml id, `anchor`, `radius`, `road` = [x, ground_y, z] of a
road cell, `source`) with `[[site.spot]]` (`id`, `role`, `ref`, `x`, `ground_y` = the block stood on, `z`, `facing`, `note`;
residents also `name`; `pending = "<reason>"` instead of coordinates). Roles: `arrival`, `npc` (npcs.toml spot id), `place` and
`inn` (sidequests.toml place id), `resident` (Tempest resident id), `innkeeper` (reserved). `tools/gen_data.py`
(`check_own_spots`) checks it into `TtlData.own_spots` (feet y, yaw). `life/own_spots.js` (`TtlOwnSpots`) answers only when
`ttl.world.own` is on; read first by economy/guild_npcs.js (resolve, and `unless_build` stand-ins off while the site has
spots), sidequests/places.js (place + inn), world/domains.js (residents: respawn loop and guard posts), life/locate.js,
life/state.js, life/arrival.js (Tempest's arrival). Lerfing/staging: nothing read, placer records as before.
Ops/tests: `/ttl spots list|verify|load|unload|mark <kind> <ref>|unmark` (docs/dev/ttl-commands.toml). Live checker:
`TTL_LOCAL_DIR=/c/ttl/own-world python tools/world/check_own_spots.py [--site <id>]` (solid ground, 2 passable blocks, not on
a roof, within radius, reachable on foot from `road`): 57 ok, 0 failing, 1 pending.

| Site | Spots | On again |
| --- | --- | --- |
| tempest (handover village) | 25: arrival; green + inn (pavilion); receptionist, Benimaru, Shion, Hakurou, Shuna, Souei, Kaijin, Garm, Dold, Mildo; stand-ins Fuze/Kabal/Elen/Gido (inactive while Blumund has spots); 8 residents (Rigurd, Rigur, Gobta, Haruna, goblin_3/5/6/7) | Tempest cast and receptionist, residents + respawn + guards, ambient adventurers, quest place tempest_green, arrival fallback / `/locate place tempest` |
| blumund | 9: guild place + inn (upper floor); Fuze (upper floor), 2 receptionists behind the counter, Kabal/Elen/Gido, general shop on the square | guild NPCs, Fuze, general shop, blumund_guild quests and adventurers |
| englassia | 3: HQ hall place, Yuuki, bookseller (Academy library) | Yuuki, book shop, englassia_guild quests and adventurers |
| dwargon | 1: fountain plaza | dwargon_plaza quests and adventurers |
| marris | 7: plaza; Edmaris, Razen, Folgen statue on the throne dais; Kyoya, Shogo, Kirara statues | Marris court and statues, marris_plaza |
| laura | 1 + 1 pending: Carrion statue on the palace throne dais; `innkeeper` pending ("inn not built yet", for the Row B house conversion) | Carrion statue |
| ballachia, treyni_shrine, forgotten_dragon_city | 1 each (quest places, no NPC) | travel/deliver/escort targets |
| wayfarers_camp, rookie_camp, dwarf_village, blumund_road, englassia_road, old_well, goblin_village | 1 each (fixed places instead of the surface lookup) | escort/deliver ends and road adventurers without roof spawns |
| outcast_road | 1: the Outcast inside the rest shelter | was standing ON the shelter's roof (surface spot) |

Live roof finds on the own world before this change (all fixed by a spot): the Outcast NPC on its shelter roof (4 77 52),
the englassia_road place centre on the post's roof (-2650 85 -520), old_well on the well roof (-1000 77 -340); the radius
spread of dwarf_road/rim_camp could also land on roofs and tents.

**Left out on purpose** (owner decision, not a spot): Treyni at the shrine (receipt treyni_shrine.json "not a Treyni audience
or pact"), Milim in the dragon city (receipt "no Milim visit, no NPCs"), Hinata's and Luminous' statues in Lubelius (receipt
"No Hinata, Seven, Luminous ... staged"). They stay pending on the own world. Jia, Elmine and the other hand-built sites
have no feature that reads a position there, so nothing was registered. No block was changed; no spot needs a block.

**Tests.** `@placers` removed from cast_tempest, guild_npcs_placed, domains_residents, npc_defend_residents, enemies_tempest,
sidequests_towns (every assertion kept; resident posts and Tempest's green found with `ttl spots mark`, force-loaded boxes
widened to cover both villages, `ttl cast load` in guild_npcs_placed); all six green alone on the own world. New
own_spots.rcon (verify every spot, mark the lookups). `@placers` stays on works, tempest_pass2, world_landmarks (they check
the placers' own output) and spirit_gate (the own-world arch is inert by design, receipt f4_spirit_gate.json: a doorway
there is a build decision).

**Loops.** guild NPC check, ambient adventurers, guard loop and resident loop now start on the first tick after a (re)load
with a stamp (`ttl.npc.loop`, `ttl.adventurers.loop`, `ttl.npcgear.loop`, `ttl.domains.loop`), as bosses/boss.js. The loops
started at the last boot by the old scripts (guild NPCs, adventurers, guards: no stamp) keep running until a **restart**; until
then the old guild loop and the new one disagree about outcast_road (roof vs shelter) and replace each other's NPC every
check. Restart the local server once to clear it.

Deploy: changed files copied into `server/` and local.sh's baseline `pack/`, then `/reload` (sync not used).

After (`tools/local.sh test all`, own world, 26/11 01:13-01:43, 1778 s, 106 tests): **99 passed, 6 skipped, 1 failing**.
Skipped: the 2 old ones plus the 4 tests that keep `@placers` (works, tempest_pass2, world_landmarks, spirit_gate); the six
tests split off on 25/11 and own_spots ran and passed. The restart-waiting five of 25/11 (bosses, mortal_waypoints, quests,
spirit_domain, walpurgis) passed. Failing: `intel`, a test flake, not the spots: a fresh bot waits a few seconds at the Life 2
arrival, 18 blocks from rim_camp (a token place since Wave 2, discovered by the poll in earlier logs too), and sometimes got a
token before its teleport; reruns on one day also raised Blumund's intel demand (80 -> 85). intel.rcon now resets B's intel
and restocks three times at the start; green twice in a row since. `python tools/validate.py`: validation passed
(gen_data --check, gen_ttl_commands --check ok; packwiz not on PATH, index freshness skipped).

## Wave 3a: a squad obeys, fights have one set of numbers (26/11/2026)

Environment: as Waves 1-2 and the own-world spots work (own world, RCON 25576; files copied one by one into `server/` and
local.sh's baseline `pack/`, then `/reload`; `tools/local.sh sync` not used). Test cell: the Wave 0 probe platform (x 0, y 150,
z -3000; the bot at z -3008.5), plus Tempest's domain (`tempest` anchor +200/+200, force-loaded for the test) for the domain
rule. Wave 3b (EP3 road charter, SO-W1 + SO-P4 + SO-W3 war/pvp, CL1 settle, GD-T13a requests) is not part of this.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| GD-B2 live command layer | **done** (baton item waits for a restart, below) | `subs/orders.js`, `subs/stance.js`, `subs/guard.js` (new); +lines `subs/subs.js` (modifiers at enlist/rouse, base sheet at stow, `fall`, `afterDown`, `retinueOf`, the death fallback), `subs/commands.js` (order, squad, stance, table; test fake/fall/fate/baton/raw/sweep; new expects); `startup_scripts/ttl/items.js` (`ttl:command_baton`), `tools/gen_item_textures.py` (baton art) -> `assets/ttl/textures/item/command_baton.png`; `subs.toml` [stance] [orders] [loyalty] office_min, `battle.toml` [fate] | `subs_orders.rcon`, `subs_downed.rcon` ok |
| GD-B3 battle engine | **done** (`ttl battle preview` matches the vectors: 53 / 58 lead / 42 unpaid) | `battle/battle.js`, `battle/commands.js` (new); +2 lines `world/enemies.js` (`routed`); `battle.toml` [resolve] [samples] [[force]] | `battle.rcon` ok |
| GD-T7a ratings | **done** | `battle/might.js` (new; `/ttl might` in battle/commands.js); `battle.toml` [might] | `might.rcon` ok |
| SO-S1 offices | **done** (EP3 hook only: `life/road_charter.js` does not exist) | `nations/offices.js` (new); +lines `nations/nations.js` (upkeep x Steward, info line), `market/shop.js` (Envoy band), `economy/merit.js` (Builder), `market/market.js` (`nationCofferShare`, EP6 hook); `nations.toml` [[office]]; `story.toml` away line `office` | `offices.rcon` ok |

Decisions (rows in design/decisions.md 26/11/2026): Line is the baseline stance (`[cp] stances.line` armour 2 -> 0, formula
DEFAULTS too) so that CP read from the modified live sheet (GR4) keeps every §3.3/§3.5 golden vector; Aggressive -> Protect in
any domain (`TtlDomains.of`), from the baton and from Tensura's own cycling (5 s sweep); Easy NPC enemies rated from
enemies.toml + a `[resolve] weapons` table, Tensura types from a live sample cache (`/ttl battle sample`) with `[samples]` jar
fallbacks; offices appointed by id from any member's roster, office = post, effects wired where their target exists (Steward
upkeep, General retinue + LEAD, Envoy band, Builder merit, Priestess blessing), hooks for EP3/EP6/SO-W1/intel/commissions.

gen_data checks added: check_battle now takes the data (stances, [fate], [resolve], [samples], [[force]] vs enemies.toml
archetypes/camps, [might]), check_subs ([stance], [orders], office_min), check_offices (known effect knobs only).
docs/dev/ttl-commands.toml: rows for sub order/squad/stance/table, battle, might, nation office; ttl-commands.md regenerated.
docs/dev/data-schema.md: rows for the squad tags and modifiers, `ttl.battle.*`, `ttl.might`, the office fields, `routed`.

Environment findings (Wave 3a):
- A cancelled `beforeHurt` blow (KubeJS's event comes after armour, i.e. after the hurt cooldown is set) still starts the
  10-tick hurt cooldown: a second blow in the same tick does nothing. Tests put a second between blows.
- `execute ... positioned over motion_blocking_no_leaves` fails with "That position is not loaded" far from a soul: force-load
  first.
- `Item.exists('ttl:command_baton')` is false until the startup script runs at boot: the baton recipe logs a warning
  ("recipe not added") until the restart.

**Restart needed:** the startup item `ttl:command_baton` (items.js and its texture are copied into `server/` and `pack/`).
Until then `/ttl sub order|stance|table` and the test hooks work; the baton item and its recipe do not exist.

After (`tools/local.sh test all`, own world, 26/11 ~03:00-03:31, 1863 s, 111 tests): **104 passed, 6 skipped, 1 failing**.
The five new tests (subs_orders, subs_downed, battle, might, offices) and every Wave 2 test they touch (subs, naming,
treaties, shops, market, enemies, nations) passed. Skipped: the same 6 as before (lerfing, lerfing_sea, works, tempest_pass2,
world_landmarks, spirit_gate). Failing: `intel`, a test flake, not Wave 3a: Fuze's normal report cost 78 instead of 80
because Blumund's prosperity had drifted with the Market Days that earlier tests fire through world_day (no Envoy involved:
an Envoy band would give 76). Green alone; intel.rcon now pins `ttl market set blumund prosperity 100` before its price
checks, green again since. `python tools/validate.py`, `gen_data --check`, `gen_ttl_commands --check` and
`python -m unittest tests.test_battle_formula` pass.

## Wave 3b: roads build themselves, towns rise, wars are fair, requests repeat (26/11/2026)

Environment: as Wave 3a (own world, RCON 25576; files copied one by one into `server/` and local.sh's baseline `pack/`, then
`/reload`; `tools/local.sh sync` not used). GD-T13a was built by a forked agent in parallel (same server, reloads only while
the lock was free). Test cell: the Wave 0 probe platform (x 0, y 150, z -3000; the bot at z -3008.5) for every new test; the
Road Charter test lays a real 16-block road on the platform floor and takes it back (floor, the 4 blocks above, y 148 under it).

**Restart needed:** the startup blocks `ttl:build_desk` and `ttl:survey_stake` (startup_scripts/ttl/blocks.js) and the item
`ttl:trade_crate` (items.js), with their textures (assets/ttl/textures/block/build_desk.png, survey_stake.png,
item/trade_crate.png) are copied into `server/` and `pack/`. Until the restart the recipes log "not added" (road_charter.js,
settle.js) and placing the blocks is impossible; every test uses the hooks (`road charter test <p> stake ...`,
`settle test <p> desk`), which run the same code. After the restart: run `requests_a`, restart, `requests_b` once (the fork's
restart pair; it passes back-to-back with a reload in between too).

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| EP3 Road Charter | **done** (blocks wait for the restart) | `tools/market_graph.py` -> `generated/market_graph.js` (gen_data renders it; `--check` keeps it fresh); `life/road_charter.js` (new: stakes, quote, confirm, works kind `charter`, graph/links/connectivity, finish), `market/road_haste.js` (new); +lines `life/works.js` (kind), `market/market.js` (`expect links`); `startup_scripts/ttl/blocks.js` (`ttl:survey_stake`), `items.js` (`ttl:trade_crate`), `tools/gen_item_textures.py`; `market.toml` [graph] [road_charter] [road_charter.surface] [road_charter.bridge] [road_haste]; gen_data `check_road_charter`; story `[[away.line]] site` | `road_charter.rcon` ok |
| CL1 settlements | **done** (desk block waits for the restart) | `settle/settle.js`, `settle/commands.js` (new); +line `nations/nations.js` (value term; also the settlement and war lines in `nation info`); `startup_scripts/ttl/blocks.js` (`ttl:build_desk`); `design/data/settle.toml`; gen_data `check_settle` | `settle.rcon` ok |
| SO-W1 + SO-P4 + SO-W3 war, WP-W4 PvP | **done** | `nations/war.js`, `pvp/pvp.js`, `pvp/commands.js` (new); +lines `nations/nations.js` (declareWar -> TtlWar.declare, endWar -> mutual peace, upkeep x Rebuilding), `market/shop.js` (aggressor band); `nations.toml [war]`, `design/data/pvp.toml`; gen_data `check_war`, `check_pvp`; `tests/ingame/nations.rcon` (waive hook + mutual peace) | `war.rcon`, `pvp.rcon` ok; nations, treaties, offices, absorb, subs_downed rerun ok |
| GD-T13a requests (fork) | **done** | `quests/requests.js` (TtlReq, step `requests` order 55), `quests/commands.js` (new); +lines `economy/guild.js` (`guildDone`), `market/market.js` (`cofferPay`), `market/shop.js` ("Work for the city", slot 51); `design/data/requests.toml`, `away.toml [groups] request`, `story.toml [[away.line]] request`; gen_data `check_requests` | `requests.rcon` (41 expects, twice), `requests_a/_b.rcon` (with a reload between) ok; guild, shops rerun ok |
| Laura quest place (owner 26/11) | **done** | `sidequests.toml` place `laura_plaza` (anchor `own`) + quests `road_to_laura`, `mail_tempest_laura`, `laura_hides`; `own/spots.toml` site laura spots `plaza` (1321 70 1303) and `inn` (1326 75 1380); `tools/sidequests_check.py` (anchor own), gen_data `check_own_spots` (own places need their spots), `sidequests/places.js` (own places resolve only on an own world) | `check_own_spots.py --site laura`: 4 ok; `own_spots.rcon` ok (marks the place and inn) |

Wave 3 exit: a squad obeys the baton (3a, `subs_orders.rcon`); `ttl battle preview` matches the vectors (3a, `battle.rcon`);
the 3b tests above are green.

Decisions (rows in design/decisions.md 26/11/2026, one per package):
- EP3: `[graph] link_radius` 160 (Dwargo's anchor is 154 blocks from its road), Tempest as a graph **hub** (it joins every road
  that reaches it: Blumund then reaches Englassia and Dwargo, `links 2`), `anchor_clear` 40 around build/settlement/landmark
  anchors (the own world's hand-built towns are not placed boxes), `link_bonus` 0 until tuned (market tests pin P 100), the stake
  is crafted (paper + 2 sticks -> 4) instead of sold, every canon domain refuses a charter (no thrones yet). Test ids:
  `last.<player>` / `@<player>` resolve to that nation's newest charter (Brigadier words cannot start with @).
- CL1: the desk and the stake are blocks, so they live in `blocks.js` (the §5.3 row says items.js); the Town Hall takes no slot;
  the log ring sits inside the settlement record.
- War: `duel_pact = "anywhere"` (decision 18/11 "duels anywhere", what absorb.js does; world-state §6.2 said arenas: a knob); the
  muster reads records (GR1); peace is mutual now; tribute weeks paid with the reparations; SO-W2 banners and subordinate
  champions later (`TtlWar.score` is the hook). The declaration checks run self/ally/war first, then rank (treaties.rcon
  expects "allied" from a hamlet).
- PvP: Life 2 PvP was open before this wave (server pvp=true, only the legion and subordinates were scoped); now a player's
  blow on a player outside arenas, wars in war hours (19-23 Brussels), quest windows and duel pacts is cancelled.
- Requests (fork): no new money (coffer pay booked off faucet and sink), caps only on TtlReq coins, guild rows unchanged, Q4
  per request not per template, parcels are its own sealed paper (no TtlSide deliver reuse, straight-line distance).
- Laura: own world only (anchor `own`); city requests cannot use Laura until it has a market (EP7).

Environment findings (Wave 3b):
- A test bot keeps no player persistentData across `ttlbot remove` + spawn (the fork's restart pair checks server-side state).
- market.rcon run straight after shops.rcon sees Englassia drift to P 106 (shops' Englassia coins count at market's Market
  Day): an ordering issue between the two tests; in test-all market runs first.
- `tests.test_lerfing_quests` has 6 failures at HEAD too (Lerfing coordinates vs the own world's anchors), not this wave's.

docs/dev/ttl-commands.toml: rows for `road`, `settle`, `pvp`, `req`, nation `muster|surrender|reparations|duel` and the
war/peace changes; ttl-commands.md regenerated (101 commands, `--check` ok). docs/dev/data-schema.md: `ttl.wars`, nation
`muster`, `ttl.pvp.*`, `ttl.quest.pvp.<id>`, `ttl.settle`, `ttl.settle.desks`, `ttl.roadcharter*`, `ttl.troad.charter_<id>.*`,
`generated/market_graph.js`, `ttl.req*`.

After (`tools/local.sh test all`, own world, 26/11 ~09:45-10:18, 1975 s, 118 tests): **112 passed, 6 skipped, 0 failing**.
Was 104 passed, 6 skipped, 1 failing of 111 (the intel flake, fixed since). The 7 new tests (road_charter, settle, war, pvp,
requests, requests_a, requests_b) pass inside the full run; skipped are the same 6 (lerfing, lerfing_sea, works, tempest_pass2,
world_landmarks, spirit_gate). `python tools/validate.py` passes (packwiz not on PATH, index freshness skipped),
`gen_data --check` and `gen_ttl_commands --check` pass.

## Wave 4a: things move along the roads, subordinates act for you (26/11/2026)

Environment: as Wave 3b (own world, RCON 25576; files copied one by one into `server/` and local.sh's baseline `pack/`, then
`/reload`; `tools/local.sh sync` not used). Test cell: the Wave 0 probe platform (x 0, y 150, z -3000; the bot at z -3008.5).
Caravans run on a test route across the platform (x -8..8 at z -3002, `ttl caravan test start <a> <b> probe`), so no caravan
entity enters the real world in a test. Wave 4b (GD-B4 hybrid, GD-B5 calibration, CL2 construction, GD-T2 tribes, GD-T4
dojo) is not part of this.

**No restart needed and no new startup registration.** Every Wave 4a file is a server script or data. The haul crate uses
`ttl:trade_crate` once that Wave 3b startup item exists (it waits for the restart Wave 3b already asked for), sealed paper
until then. **Restart pairs for the coordinator:** `expeditions_a` -> restart -> `expeditions_b`, and `caravans_a` -> restart ->
`caravans_b` (both pass back-to-back with a `/reload` in between). Also fixed here: `world/day.js` started its poll loop in `ServerEvents.loaded`, which `/reload` does not fire, so after a
reload the loop of the last boot kept the boot-time timer handlers and would have dropped a due `exped` timer as "no
handler". The loop now starts on the first tick after a (re)load with a stamp (the boss.js pattern); away, report and the
restart pairs were rerun after it.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| EP4 caravans + haul contracts | **done** | `market/caravan.js` (new); `market.toml [caravan] [caravan.haul]`, `roads.toml` choices `caravan.escort` / `caravan.raid`, `events.toml` event `caravan`; gen_data `check_caravan` | `caravans.rcon`, `caravans_a/_b.rcon` ok |
| SO-S2 expeditions | **done** | `subs/expedition.js` (new); +lines `battle/battle.js` (`planFor`, `fight`, `away`), `subs/subs.js` (state `away`), `subs/menu.js`; `design/data/expedition.toml`; `story.toml` exped line; gen_data `check_expedition` | `expeditions.rcon`, `expeditions_a/_b.rcon` ok |
| SO-M1 + SO-P2 envoys, recognition | **done** | `nations/envoy.js`, `nations/recognition.js` (new); +lines `nations/treaties.js` (gate), `market/shop.js` (favoured band), `nations/nations.js` (info); `nations.toml [recognition] [envoy] [[envoy.court]]`; gen_data `check_recognition` | `envoys.rcon` ok |
| GD-T3 Goblin Riders | **done** | `subs/pair.js` (new); +lines `subs/subs.js`, `battle/battle.js`, `subs/commands.js`, `subs/menu.js`; `subs.toml [pair]`; gen_data `check_pair_delegate` | `riders.rcon` ok (fixtures and live riding) |
| GD-T13b standing orders | **done** | `subs/standing.js` (new); +lines `subs/expedition.js` (kind `request`), `subs/menu.js`, `subs/commands.js`; `requests.toml [delegate]`, `expedition.toml [[job]] request`, `battle.toml [[force]] req_cull_f..c`; gen_data `check_pair_delegate` | `standing.rcon` ok |

Player-facing changes worth knowing (rows in design/decisions.md 26/11/2026, one per package):
- Expeditions refuse a dispatch whose supplies cannot be paid (a `ttl battle` fight may still go unpaid at x0.80). An office
  holder may take a job of its own office and keeps the office (§3.5 example 3). A subordinate on a standing order takes no
  board job. Jobs pay coins from a market coffer only (no loot items). The away ledger's `exped` line now reads "{name}
  returned from {place}: {what} (+{coins})".
- Caravans set out every 8 h only while a real Life 2 soul is online (test bots do not count, as Laplace), at most 2 on the
  road; their arrival moves both markets' prosperity (+4), a raid or a loss -6. They announce to Life 2 souls ("A caravan
  sets out from X for Y."). Escorts are paid from the destination coffer and earn +2 reputation; raiders pay the dark route.
- Haul contracts: 60 bronze crate, up to 84 back (road and want margins), from the destination coffer.
- Envoys: favoured trade (one band better at the court's market) for 7 days after a received envoy; an Unfriendly envoy is
  refused and the rumour mill hears of it. Recognition needs village rank + 3 canon factions; trade and vassal treaties now
  need both nations recognised (trade stays disabled until EP6 anyway).
- Riders: a pair takes one awake slot; stowing either stows both; the rider cannot be roused alone.
- Standing orders: the city source delegates parcels only until a nation Warehouse exists (CL3); guild culls up to rank C;
  the 15-gold request coin cap does not apply to delegated runs (Q9's 3 runs and halving cap them).

Hooks left for Wave 4b and later: `TtlExped.kind(id, {fight, available, finish})` (tribes, dojo, mandate patrols add job kinds)
and `TtlExped.listen(fn)`; `TtlPair.bannerRange` (SO-W2); `TtlRecognition.recognised` (SO-P3 council seat);
`TtlCaravan.onRoad`, `haulQuote`, `route` (EP6 nation-market stops and dues); `TtlEnvoy.repTo` (reputation for offline souls).

gen_data checks added: `check_expedition`, `check_caravan` (presets exist, routes in roads.toml, the director event),
`check_recognition` (factions, ranks, treaty types, courts), `check_pair_delegate` (roles, a mount kind, the four cull forces
normal). docs/dev/ttl-commands.toml: rows for `exped`, `caravan`, `standing`, `sub pair|unpair|standing`, `nation
envoy|recognition`; ttl-commands.md regenerated (104 commands). docs/dev/data-schema.md: `ttl.exped`, roster `pair` / post
`expedition:<job>` / st `away`, `ttl.pair.testnosaddle`, `ttl.req.orders`, `ttl.caravans`, `ttl.haul`, caravan tags, the crate,
`ttl.envoy`, nation fields `favoured`, `envoys`, `repSnap`, `recognised`, `recogFactions`.

Environment findings (Wave 4a):
- The bash tool here refuses some heredocs (an unmatched-quote error on text with apostrophes inside `<<'EOF'`); files were
  written with the Write tool instead.
- A second Life 2 bot on the platform counts as an escort (TtlBotProbe) and as a stranger that blocks a rouse (X6): the live
  rider test moves TtlBotProbe away first; the caravan test expects 2 escorts.
- `damage <entity> <n> minecraft:player_attack by <player>` fires EntityEvents.death with `source.getPlayer()` = that player:
  a real raid path in a test, no hook needed.

After (`tools/local.sh test all`, own world, 26/11 ~11:10-11:44, 2046 s, 127 tests): **121 passed, 6 skipped, 0 failing**. Was
112 passed, 6 skipped, 0 failing of 118 (Wave 3b). The 9 new tests (expeditions, expeditions_a, expeditions_b, caravans,
caravans_a, caravans_b, envoys, riders, standing) pass inside the full run (the restart pairs back-to-back, without a restart
between: the coordinator still runs each pair around a real restart); skipped are the same 6 (lerfing, lerfing_sea, works,
tempest_pass2, world_landmarks, spirit_gate). The day.js loop change came after that run: away, report, expeditions_a ->
reload -> expeditions_b and standing were rerun green on it. `python tools/validate.py` passes (packwiz not on PATH, index
freshness skipped), `gen_data --check` and `gen_ttl_commands --check` pass.


## Wave 4b: the horn sounds, towns rise, tribes swear, the dojo trains (26/11/2026)

Environment: as Wave 4a (own world, RCON 25576; files copied one by one into `server/` and local.sh's baseline `pack/`, then
`/reload`; `tools/local.sh sync` not used). CL2 and GD-T2 were built by two forked agents in parallel with GD-B4, GD-B5 and
GD-T4 (same worktree and server, reloads only while the lock was free). Test cell: the Wave 0 probe platform for every new test.

**No restart needed and no new startup registration**: every Wave 4b file is a server script, data or a tool. **Restart pairs
for the coordinator:** `hybrid_a` -> restart -> `hybrid_b` and `tribes_a` -> restart -> `tribes_b` (both pass with a `/reload`
in between). **No world build awaits approval:** tribes run on registered spots alone; no camp program was prepared.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| GD-B4 hybrid | **done** (Wave 4 exit met) | `battle/hybrid.js` (new: TtlHybrid start/horn/live/auto/convert, garrison rouse at the post, reserve, `/ttl battle horn`, ops `/ttl battle hybrid start|list|test|expect`); +line `battle/battle.js` (`planFor` takes the garrison's ground); `battle.toml [hybrid]`, force `spider_pair`; `subs.toml [caps] garrison_live`; gen_data `check_battle` [hybrid] | `battle_hybrid.rcon` ok; `hybrid_a` -> reload -> `hybrid_b` ok |
| GD-B5 calibration | **tool + spar done, receipt partial** (below) | `battle/spar.js` (new: `/ttl battle spar`, the ttl.battle.calib ring), `tools/calibrate_cp.py` (new); `battle.toml [spar]`; gen_data `check_battle` [spar]; receipt `world/build/receipts/cp_calibration.json` | `spar.rcon` ok |
| CL2 construction sites (fork) | **done** | `settle/site.js` (new: TtlSite, works kind `site`, `/ttl settle templates`, `/ttl settle site ...`), `tools/civic_bom.py` -> `generated/civic.js` (TtlCivic, also rendered by gen_data) + `data/ttl/structure/civic/*.nbt`, `blueprints/civic/*.py` (house_tempest, house_dwarven, house_tempest_2, granary_tempest, inn_tempest); +lines `settle/settle.js` (slots, overlap, report, desk menu), `life/works.js` (kind), `tools/validate.py`; `settle.toml [site] [[template]]`; gen_data `check_site` | `construction.rcon` ok (2 runs green) |
| GD-T2 Tribes (fork) | **done** (3 goblin tribes pending a village) | `tribes/tribes.js`, `tribes/commands.js` (new); +lines `story/cast.js` (chief click), `market/shop.js` (scouts on intel), `life/own_spots.js` (`TtlOwnSpots.tribe`, mark kind `tribe`); `design/data/tribes.toml` (new), `npcs.toml` 4 chief statue kinds, `story.toml` 4 chief greetings + `[[away.line]] tribe`, `events.toml` `tribe_envoy`, `world.toml` milestone `lizard_pact`, `own/spots.toml` 5 tribe sites (role `tribe`); gen_data `check_tribes`, OWN_ROLES `tribe` | `tribes.rcon` ok; `tribes_a` -> reload -> `tribes_b` ok |
| GD-T4 Dojo | **done** | `subs/dojo.js` (new: training post, instructor, the `dojo` world_day step order 15, live safe bouts, promotion flag, the disciple title, `/ttl dojo ...`); +line `subs/guard.js` (a bout fighter's blow is context safe), +lines `settle/settle.js` (a type's `min_size` and `entities` needs); `subs.toml [training]`, `settle.toml` building `training_yard`; gen_data `check_subs` [training], `check_settle` (min_size, entities) | `dojo.rcon` ok |

Wave 4 exit: a horn fight goes live when the bot arrives and auto when it does not, with the predicted odds
(`battle_hybrid.rcon`: horn 43% -> auto battle at 43%; horn 47% -> bot teleported in -> live, 6 garrison entities, 1 in
reserve -> `ttlbot remove` -> converted at 51% from hpNow, supplies x0.90).

**GD-B5 calibration result (honest): partial and NOT within target.** `tools/calibrate_cp.py --fights 10 --limit-minutes 55`
ran 190 live fights in 19 of the 20 matchups (10 each instead of 30: a live fight takes 10-60 s here, ~25 s on average, so the
full 600 fights would take about 4 h; the time limit stopped before matchup 20). Receipt `world/build/receipts/cp_calibration.json`
(`"partial": true`, `"knobs_changed": false`): **MAE 35.6 points, max 69.6** (target 8 / 15). The best grid refit (aura_exp 0.40,
coh_step 0, p_exp 4, beast 1.4, infantry 0.9) still has MAE 22.6, max 68.2, so **battle.toml was not changed** (the knobs also pin
the §3.3 golden vectors and every battle test). What the spars show: live outcomes are near-deterministic (16 of 19 matchups 10-0,
0-10 or 9-1) and one stronger unit beats a crowd of weaker ones far more often than the square law says (1 orc vs 3 goblins 10/10 at
p 35%; 1 direwolf vs 8 goblins 10/10 at p 30%; 1 knight spider vs 10 orcs 10/10 at p 52%); numbers do not help in a Minecraft
melee. Correcting it is a formula change (a crowd term in place of COH, attack against armour), an owner decision before the
Wave 7 rerun. The live sample of the lizardman has armour 6 (the `[samples]` fallback row says 0).

Player-facing changes worth knowing:
- Hybrid: a garrison fight is live, a horn (3 minutes to arrive) or refused when nobody of the side is online; logging out or
  leaving the post converts it from the current hp with supplies x0.90. Only ops start fights until CL4 raids / SO-W2 banners
  call `TtlHybrid.start`; `/ttl battle horn` lists a soul's open fights.
- Dojo: a nation needs a registered training yard (9 x 9 box, 28 fences, 2 armour stands; hamlet tier, one improvement slot);
  trainees take no job; same-owner bouts are fought with the dojo's own blows (Tensura: one owner's subordinates cannot hurt
  each other).
- Tribes (fork): chief statues stand at the goblin hamlet and the two wolf dens on the own world; the new milestone
  `lizard_pact` (after `horde_seen`) posts one story line, at once on a server already past `horde_seen`.
- Construction (fork): sites stage every 5 minutes while a member is online; the Site Chest is a vanilla chest that stays.

Environment findings (Wave 4b):
- Tensura makes subordinates of one owner invulnerable to each other's `mob_attack` (`damage ... by` refuses: "Target is
  invulnerable to the given damage type"); AI targeting between them does not land blows either.
- Wild Tensura mobs set on each other with `setTarget` every 10 ticks do fight (orcs, goblins, lizardmen, direwolves, knight
  spiders); a 1 v 1 goblin fight takes ~12 s, crowds 20-60 s.
- `TtlProbe.setup` throws unless TtlBotProbe is online: the spar refuses without the cell; calibrate_cp.py spawns the bot.
- Some worktree files had CRLF line endings after Python edits (guard.js, works.js, validate.py, settle.js, battle.toml);
  normalised to LF (the repo's `eol=lf`).
- Python's `round` is banker's rounding; calibrate_cp.py uses floor(x + 0.5) to match JS `Math.round`.

gen_data checks added: `check_battle` [hybrid] and [spar], `check_subs` [training], `check_settle` (`min_size`, `entities`),
`check_site` (CL2), `check_tribes` (GD-T2), OWN_ROLES `tribe`. docs/dev/ttl-commands.toml: `battle horn|hybrid ...|spar`,
`dojo`, `settle templates|site ...`, `tribe`; ttl-commands.md regenerated (106 commands). docs/dev/data-schema.md: `ttl.hybrid`,
`ttl.battle.spar` / `ttl.battle.calib`, `ttl.dojo` (posts, promo, the disciple title), the settle building fields, CL2's sites and
`generated/civic.js`, `ttl.tribes` and the tribe/petitioner tags.

After (`tools/local.sh test all`, own world, 26/11 ~14:00-14:40, 2243 s, 136 tests): **130 passed, 6 skipped, 0 failing**. Was
121 passed, 6 skipped, 0 failing of 127 (Wave 4a). The 9 new tests (battle_hybrid, hybrid_a, hybrid_b, spar, construction, dojo,
tribes, tribes_a, tribes_b) pass inside the full run (the restart pairs back-to-back, without a restart between: the coordinator
still runs each pair around a real restart); skipped are the same 6. `gen_data --check`, `gen_ttl_commands --check`,
`civic_bom --check`, `gen_npcs --check` and `python -m unittest tests.test_battle_formula` pass; `python tools/validate.py` passes
(packwiz not on PATH, index freshness skipped).

## Wave 5a: politics with teeth, towns that work (26/11/2026)

Environment: as Wave 4b (own world, RCON 25576; files copied one by one into `server/` and local.sh's baseline `pack/`, then
`/reload`; `tools/local.sh sync` not used). CL3 and SO-P3 were built by two forked agents in parallel with EP6, EP5 and SO-M3
(same worktree and server, reloads only while the lock was free). Test cell: the Wave 0 probe platform for every new test.
Wave 5b (SO-E3 + GD-T11 feasts, GD-T5, GD-T6, GD-T8, GD-T9) and 5c (GD-T12a, GD-T13c) are not part of this.

**No restart needed and no new startup registration**: every Wave 5a file is a server script, data or a config seed. One
server config changed: Lightman's `[taxes] maxTaxRate` 25 -> 10 (pack seed `pack/config/lightmanscurrency-server.txt` and the
local server's `config/lightmanscurrency-server.txt`; NeoForge reloads server configs on change, a restart applies it for
sure). **Restart pairs for the coordinator:** `council_a` -> restart -> `council_b` and `workers_a` -> restart -> `workers_b`
(both pass with a `/reload` in between). **No world build awaits approval** (the Market Hall is a register-your-own building
type; no civic template was added).

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| EP6 nation markets | **done** (the trade factor NPC is not built) | `market/market.js` (`TtlNationMarket`: found/close/fund, the node, Market Day P and caravan-visit dues, value and upkeep terms, `/ttl nation market ...`; +lines `shopVolume`, war wants, the tithe, `lvol`); +lines `life/road_charter.js` (node `n:<nation>`, reachable), `nations/nations.js` (value part `market`, upkeep x, info line); `market.toml [nation_market]`, `settle.toml` building `market_hall`; gen_data `check_nation_market` | `nation_market.rcon` ok (2 runs) |
| EP5 market politics | **done** | `market/politics.js`, `market/lightman.js` (new); +lines `market/shop.js` (tariff x war demand, shop refusal), `market/market.js`, `nations/treaties.js` (trade gate), `nations/war.js` (declaration fee); `market.toml [politics.*]`, `economy.toml [sinks] war_declare`, `nations.toml [treaty.types.trade]` enabled, Lightman config `maxTaxRate` 10; gen_data `check_politics`; `tests/ingame/war.rcon`, `treaties.rcon`, `intel.rcon` (prices +5% tariff, the fee) | `politics_market.rcon` ok; war, treaties, nations, offices, envoys, intel rerun ok |
| SO-P3 Walpurgis council (fork) | **done** | `arena/council.js` (new: TtlCouncil sessions, seats, motions, votes on `TtlDay` timers kind `council`, effects/laws, `/ttl council ...`); +lines `nations/nations.js` (sanction upkeep), `nations/war.js` (truce law); `world.toml [council] [council.motion.*] [[council.law]]`, `away.toml [groups] council`, `story.toml [[away.line]] council`; gen_data `check_council`; `tests/ingame/war.rcon` (council reset) | `council.rcon` ok; `council_a` -> reload -> `council_b` ok; nations, war, treaties rerun ok |
| SO-M3 nation objectives | **done** | `nations/objectives.js` (new: TtlObjectives, step `objectives` order 66, the request source `nation`, `/ttl nation objectives ...`); +lines `nations/nations.js` (deposit), `quests/requests.js` (markBook), `market/market.js` (wants), `market/caravan.js` (haul), `nations/envoy.js` (envoy), `quests/commands.js` (`/ttl req board nation`); `nations.toml [objectives] [[objective]]`; gen_data `check_objectives` | `objectives.rcon` ok |
| CL3 workers and production (fork) | **done** (Inn visitors and the Trader job deferred; hired hands are abstract records) | `settle/workers.js` (new: TtlWorkers, world_day step `workers` order 22, assign/hire/clear, Granary meals, tools, converters, Warehouse, buffers, Needs board, wages, `/ttl settle workers|needs|worker ...`); +lines `settle/settle.js` (happiness `food`, desk menu), `subs/standing.js` (supply ships from the Warehouse); `settle.toml` 10 building types, `[workers]` `[upkeep]` `[[job]]` `[[recipe]]`; gen_data `check_workers` | `workers.rcon` ok; `workers_a` -> reload -> `workers_b` ok; standing, settle, construction rerun ok |

Decisions (rows in design/decisions.md 26/11/2026, one per package):
- EP6: a nation market needs rank town and a registered Market Hall (new building type `market_hall`, town tier: 4 chests or
  barrels + 8 wool or carpet); 20 gold. Caravan stops are a **Market Day visit** once the market reaches 2 canon markets by road
  (dues 20 bronze per canon market reached, capped 5 gold a week, 40% / Steward 50% to the market coffer, the rest to the
  treasury); no caravan entity reroutes. The coffer is funded by dues and by the owner (`fund`, a transfer) and pays trade-pact
  income. Upkeep x(1 - 0.2 (P - 100) / 100), clamped 0.8-1.1, applied to the whole weekly bill (the design said "for the
  market's chunks"). A market whose hall is unregistered closes on the next Market Day.
- EP5: **tariffs only for members of player nations** (solo souls pay none), read from the owner's standing: player-facing,
  a nation member pays 5% more than a solo soul at a neutral market (war.rcon and treaties.rcon: 20 -> 21, 24 -> 25; intel.rcon:
  Fuze's report 80 -> 84). **A
  declaration of war costs 10 gold from the treasury** (refused "funds" otherwise; war.rcon treasuries updated). War demand
  (smithing, potions x1.25 and in every market's wants) while any war between player nations is active. Church markets are an
  empty list until Lubelius exists (EP7). Embargo only at nation stalls (canon markets have no ruler until thrones). Trade pact
  income is paid from the OTHER nation's market coffer (the market where the trade happened). Lightman's tax cap 10%.
- SO-P3 (fork): seats fixed when a session opens (recognised owners + Legendary holders; none for solo souls; a month needs 2
  seats); a motion passes with votes cast >= ceil(seats / 2), abstain included, and yes / (yes + no) > 0.5; the target nation
  may vote; `walpurgis_monthly` is not a director event (the monthly world_day step opens the session); two laws: the Walpurgis
  Truce (no war declarations, 14 d) and Open Roads (tariff x0.5, 28 d); `recognise_claim` off until thrones; a sanctioned
  nation's members get an urgent `council` line.
- SO-M3: rewards are a capped faucet (3 gold a week per nation) plus +1 renown per active member (seen in 7 days; offline
  members get it at their next login, an award stored at completion); a guild cull that also closes a city row counts as two
  requests; rows for Wave 5b/5c types wait with `enabled = false`.
- CL3 (fork): regency x0.8 only while no member is present (x1.0 with a Steward), so "away 0.5 -> half" is pinned with a
  Steward; output Granary (cooks, fishers) -> Warehouse -> the building's chests, 3-day buffer; hired hands are abstract (no
  Easy NPC entity, no restart), 20 silver to hire, 5 silver a week; unloaded chest chunks are loaded synchronously, at most 64
  a run; supply standing orders take the goods from the Warehouse when dispatched.

Hooks left for Wave 5b/5c:
- `TtlWorkers.mult(fn(server, nationKey, s, b, job) -> number)` (GD-T8 smithy x1.5, GD-T9 signature x1.25);
  `TtlWorkers.count/take/put(server, key, item, n)`, `hasWarehouse(server, key)` (GD-T9 contracts, duties `shipment`);
  `TtlWorkers.granaryDays(server, key)`, `needs(server, key) -> [{s, n, b, type, what}]` (GD-T13c `feed`, `fill_need`).
- `TtlObjectives.count(server, key, type, n)`, `countPlayer`, `countUuid`; `TtlObjectives.type(id, {check(server, key)})` for
  state types; rows `feast`, `contract`, `duties`, `ward` wait with `enabled = false`; the request source `nation`
  (`TtlReq.sources.nation`, objectives.js) is where GD-T13c adds its duties.
- `TtlPolitics.stepFns.push(fn(server, player, market, nationKey) -> steps)` (GD-T12a `tariff_step`),
  `TtlPolitics.refusalFns.push(fn(server, player, market) -> reason)` (the western embargo), `TtlPolitics.tradeRefusal` (nation
  stalls); `TtlCouncil.effect(server, key, 'tariff'|'upkeep', dflt)`, `lawEffect`, `laws`, `listen(fn)`, `table(server, {...})`
  (GD-T12a `sanction` / `summons`); `TtlNationMarket.of/links/linked/cofferTake/volume` (GD-T9 nation-market speciality,
  SO-E3 festival volume).

Environment findings (Wave 5a):
- A Tombstone grave cannot be removed with `setblock` or `fill` (Tombstone puts it back); a bot's grave in the probe volume
  blocks every `ttl probe setup` (the CL3 fork removed one with a temporary server-side script, not in the repo).
- Bots drift during a test: tests that claim a chunk should teleport the bot back before `ftbchunks unclaim` (settle.rcon does
  not and leaves chunk 0,-188 claimed; construction.rcon runs first in test-all, so it does not show there).
- `ttl nation war test <p> reset` clears the war ledger but not the nation records' `wars`: end a test war with mutual peace.
- Founding a test nation needs 2 party members (`nations.toml` `min_members`).
- Farmland placed with `fill` dries and turns to dirt: use `farmland[moisture=7]` with crops on top.
- The bash tool refuses some `cat <<'EOF'` heredocs with apostrophes (as in Wave 4a); files were written with the Write tool.

gen_data checks added: `check_nation_market`, `check_politics` (knob names, factions, categories, the tax cap matches
Lightman's seed config, the war fee exists), `check_objectives` (known types, targets, rewards, needs, enough enabled types),
`check_council` (fork), `check_workers` (fork). docs/dev/ttl-commands.toml: `politics`, `nation market`, `nation objectives`,
`req board nation`, `council`, `settle workers|needs|worker`; ttl-commands.md regenerated (108 commands). docs/dev/data-schema.md:
`ttl.market` EP5/EP6 fields, `ttl.politics`, `ttl.objectives`, the value part `market`, `ttl.council`, the CL3 worker rows.

After (`tools/local.sh test all`, own world, 26/11 ~16:25-17:05, 2357 s, 145 tests): **138 passed, 6 skipped, 1 failing**. Was
130 passed, 6 skipped, 0 failing of 136 (Wave 4b). The 9 new tests (nation_market, politics_market, objectives, council,
council_a, council_b, workers, workers_a, workers_b) pass inside the full run (the restart pairs back-to-back: the coordinator
still runs each pair around a real restart); skipped are the same 6. Failing: `intel`, an expected price of the EP5 tariff (its
buyer owns a nation: Fuze's normal report 80 -> 84, balance 920 -> 916); intel.rcon updated, green alone since.
`python tools/validate.py` passes (packwiz not on PATH, index freshness skipped), `gen_data --check` and
`gen_ttl_commands --check` pass.

## Wave 5b: feasts, the Link, the forest, craftsmen, contracts (26/11/2026)

Environment: as Wave 5a (own world, RCON 25576; files copied one by one into `server/` and local.sh's baseline `pack/`, then
`/reload`; `tools/local.sh sync` not used). Test cell: the Wave 0 probe platform for every new test (report.rcon's Link part
runs where the bots spawn, with no claims). Wave 5c (GD-T12a Notice ledger, GD-T13c nation duties) is not part of this.

**No restart needed and no new startup registration**: every Wave 5b file is a server script, data, a generated Easy NPC preset
(`pack/config/easy_npc/preset/ttl_cast_dryad_warden.npc.snbt`, read when the NPC is imported) or a test. **Restart pairs for the
coordinator:** `contracts_a` -> restart -> `contracts_b` and `specialists_a` -> restart -> `specialists_b` (both pass with a
`/reload` in between). **No world build awaits approval:** the dryad warden stands on a registered spot of the existing shrine.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| SO-E3 + GD-T11 feasts | **done** (the festival's x0.85 stall prices not built: TradeCostEvent unprobed) | `events/feast.js` (new: TtlFeast hold/festival, rite, honour, enter, the tournament, guests loop, timer kind `feast`, `/ttl feast ...`); +lines `settle/settle.js` (happiness part `feast`), `subs/subs.js` (petitioner +10 at a feast), `subs/expedition.js` + `battle/battle.js` (xp cap = [level] max after the rite), `subs/menu.js` (honour and rite on the card); `settle.toml [feast] [feast.festival]`, `subs.toml [[honour]]`, `away.toml [groups] feast`, `story.toml [[away.line]] feast`; gen_data `check_feast` | `feast.rcon`, `festival.rcon` ok |
| GD-T5 Thought Link | **done** (Discord pings G7 not built) | `subs/link.js` (new: TtlLink, `/ttl link`, `/ttl link recall`); +lines `world/away.js` (alerts outside the claims wait without the Link; `unread [kind]`), `subs/menu.js` (Recall), `subs/expedition.js` (a recalled job: no result, no pay); `away.toml [link]`; gen_data `check_link` | `report.rcon` (extended) ok |
| GD-T6 Forest Mandate | **done** (raid chance x2, standing patrol post, BlueMap tint: not built) | `world/mandate.js` (new: TtlMandate, step `mandate` order 30, expedition kind `mandate`, objective state `ward`), `world/commands.js` (`/ttl mandate ...`); +lines `subs/expedition.js` (a kind sets `extra.force`), `economy/guild.js` (guild kills), `nations/nations.js` (value part `ward`), `nations/objectives.js` (need `ward`), `story/cast.js` (the warden's click); `design/data/mandate.toml` (new), `battle.toml` forces `mandate_t0`/`t1`/`t3`, `expedition.toml` 4 patrol jobs, `npcs.toml` kind + spot `dryad_warden`, `own/spots.toml` `treyni_shrine/warden`, `story.toml` npc `dryad_warden`, preset `ttl_cast_dryad_warden`; gen_data `check_mandate`, EXPED kind `mandate` | `mandate.rcon` ok; `check_own_spots.py --site treyni_shrine`: 2 ok |
| GD-T8 Craftsmen | **done** | `settle/specialists.js` (new: TtlSpecialists hire, arrival timer kind `specialist`, the dwarf, keeper, wages, step `specialists` order 19, "Hire a master" on Dwargo's shops, `/ttl settle specialist ...`); +line `tribes/tribes.js` (masters take beds); `settle.toml [specialists] [[specialist]]`; gen_data `check_specialists` | `specialists.rcon` ok; `specialists_a` -> reload -> `specialists_b` ok |
| GD-T9 Signature + contracts | **done** (no Trader worker: the Warehouse ships) | `settle/signature.js`, `market/contracts.js` (new: TtlSignature, TtlContracts, step `contracts` order 40, "Export contracts" on canon shops, `/ttl settle signature ...`, `/ttl contract ...`); `settle.toml [signature]`, `market.toml [contract] [[contract.good]]`, `story.toml [[away.line]] pact`; gen_data `check_signature`, `check_contract` | `contracts.rcon` ok (the Wave 5 exit); `contracts_a` -> reload -> `contracts_b` ok |

Objectives (SO-M3): rows `feast`, `contract` (needs settlement) and `ward` (new need `ward`: a nation that keeps a ward) are on;
`duties` waits for 5c.

**Wave 5 exit** (`contracts.rcon`): a settlement with a Granary, a farm worked by a hired hand and a Warehouse signs 8 grain a
week at Dwargo; both souls are "away" 100 h (away factor 0.5, regency 0.8, the provisions signature x1.25: 4 wheat a day); seven
world_days: the worker ate 7 bread, the farm filled the Warehouse, the 7th day shipped 8 wheat, Dwargo's coffer paid 18 bronze into
the treasury, reliability 50 -> 55; the `pact` line waited unread in the owner's ledger and the login report showed it.

Decisions (rows in design/decisions.md 26/11/2026, one per package; the player-facing ones):
- Feasts: the owner holds them (treasury), at a Build Desk or inside an Inn; any non-member Life 2 soul near the hall is a guest
  (solo souls too); one feast per settlement a day; the festival's tournament is resolved by the formula when it ends (no arena
  match, no injuries); its prize part of the fee goes to the winner's purse, back to the host when nobody entered.
- Thought Link: **a nation member without an Envoy in office no longer gets battle/war/treaty/exped/pact/raid/threat lines as
  live chat outside the nation's claims**: they wait for the report. Solo souls unchanged. Recall needs the Link or a Build Desk;
  post changes from commands stay possible anywhere (only the roster card's Recall follows the desk rule).
- Forest Mandate: 4 Jura regions by anchor (not canon letters: the whole Jura is one letter J); the warden is a separate dryad,
  Treyni stays out; Overrun starts `monster_wave` at the region's market and ends it when the region drops below Overrun.
  **Test side effect:** jura_west holds two enemy camps at full stock (+3 a day), so the world_days earlier tests fire can make it
  Overrun (monster_wave at Blumund: potions x1.2). The price tests (`shops`, `market`, `war`, `treaties`, `politics_market`) now
  start with `ttl mandate test <bot> reset`; `mandate`, `contracts`, `contracts_b` reset at their end.
- Craftsmen: the master is a NoAI, invulnerable `tensura:dwarf` with a vanilla profession (probe: `Profession`/`MerchantLevel`
  persist); hiring needs a keeper of a Dwargo shop nearby (test hook `atmarket`), Friendly with Dwargon and a free bed.
- Contracts: per-nation reliability; the Warehouse ships all or nothing; signing needs a Warehouse and a keeper of one of the
  market's shops (test hook `atmarket`); a cancel counts as a void.

Hooks left for Wave 5c and later: `TtlContracts.reliability(server, key)`, `of`, `listen(fn(server, c, ev))` (ship, miss, void,
done) for the Notice; `TtlFeast.active(server, key)`, `ttl.feasts` hist (feasts and guests), `TtlFeast.guest` (GD-T12b envoy as a
guest); `TtlMandate.wardsOf`, `read` (the mandate: wardens, threat) and `raidMult`; `TtlSpecialists.feeFns` (GD-T12b pact halves
the fee); `TtlLink.has`, `raidWarning` (CL4); `TtlSignature.specialities` (EP6).

Environment findings (Wave 5b):
- `ttlbot` test bots on the probe platform are Life 2 souls of no nation: TtlBotProbe counts as a feast guest.
- A bot spends its coins on the nation charter and deposits: give it coins again before a test charges supplies.
- The bash tool still refuses some heredocs with apostrophes: patches were written as Python files with the Write tool.

gen_data checks added: `check_feast`, `check_link`, `check_mandate`, `check_specialists`, `check_signature`, `check_contract`;
EXPED_KINDS/EXPED_FIGHT `mandate`; objectives need `ward`. docs/dev/ttl-commands.toml: `feast`, `link`, `mandate`, `contract`,
`settle specialist|signature ...`, `away expect unread [kind]`; ttl-commands.md regenerated (112 commands). docs/dev/data-schema.md:
`ttl.feasts`, `ttl.mandate`, `ttl.contracts`, the settle fields (`specialists`, `sig`, `feast`), `ttl.spec.test`, tags
`ttl.specialist`, `ttl.spec.<nation>.<n>`, `ttl.npc.dryad_warden`, the away alert rule.

After (`tools/local.sh test all`, own world, 26/11 ~18:05-18:47, 2462 s, 154 tests): **146 passed, 6 skipped, 2 failing**. Was
138 passed, 6 skipped, 1 failing of 145 (Wave 5a; the intel price fixed since). The 9 new tests (feast, festival, mandate,
specialists, specialists_a, specialists_b, contracts, contracts_a, contracts_b) and the extended report pass inside the full run
(the restart pairs back-to-back: the coordinator still runs each pair around a real restart); skipped are the same 6. Failing:
`necro_legion` (the Bone Altar was not found: "noaltar") and `subs_orders` (Tensura's raw Aggressive read back as 3, the
domain sweep's timing); neither touches a Wave 5b file and both pass alone right after (rerun green). Before the full run the
neighbours away, expeditions, standing, objectives, workers, dojo, cast, own_spots, tribes, market, shops, nations, riders,
guild_npcs, intel, politics_market, treaties and war were rerun green alone. `python tools/validate.py`: packwiz found
pack/index.toml stale and refreshed it (commit it), and docs/configs.md was stale from the new Easy NPC preset
(`python tools/config_index.py` regenerated it); `gen_data --check`, `gen_ttl_commands --check` and `gen_npcs --check` pass.

## Wave 5c: the world takes notice, the nation asks for help (26/11/2026)

Environment: as Wave 5b (own world, RCON 25576; changed files copied one by one into `server/` and local.sh's baseline `pack/`,
then `/reload`; `tools/local.sh sync` not used). Test cell: the Wave 0 probe platform for every new test (nothing is placed for
the Notice tests; duties.rcon builds a Granary and a Farm as contracts.rcon does and removes them).

**No restart needed and no new startup registration**: every Wave 5c file is a server script, data or a test. **Restart pair
for the coordinator:** `notice_a` -> restart -> `notice_b` (passes with a `/reload` in between). **No world build awaits
approval.**

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| GD-T12a Notice ledger and passive rules | **done** (Wave 6 rows are data only) | `notice/notice.js`, `notice/commands.js` (new); +lines `battle/might.js` (touch on a class change, after the save), `nations/treaties.js` (oathbreaker), `nations/war.js` (war_declared / war_unprovoked, war_won), `intel/intel.js` (service `priceMult`, the cheap report's guild file), `market/shop.js` (`price(..., arg)` applies a service's `priceMult`; buy passes the arg), `market/commands.js` (`shop expect price <shop>:<good> [arg] <n>`), `world/rumours.js` (weighted facts, `nation_watched` / `nation_feared`), `market/politics.js` (embargo line in `/ttl politics`; the step and refusal hooks are registered from notice.js), `market/contracts.js` (export_slots: sign refusal, +1 slot; the +1 reliability is a `TtlContracts.listen` in notice.js), `rep/rep.js` (church_mood in shopOpen / guardsHostile), `discord/gazette.js` (the tier list), `world/report.js` (the menu icon); `design/data/notice.toml` (new), `away.toml [groups] notice`, `story.toml [[away.line]] notice`, `rumours.toml` 2 rumours; gen_data `check_notice`, RUMOUR_WHEN | `notice.rcon` ok; `notice_a` -> reload -> `notice_b` ok |
| GD-T13c nation duties | **done** (standing orders on duties not built) | `nations/duties.js` (new); +lines `settle/workers.js` (triggers feed, fill_need; `needMet`), `settle/site.js` (trigger supply_site; `supplied`), `nations/objectives.js` (the nation source lists, takes and turns in duties), `nations/commands.js` (expect `svc`, `stipend`); `requests.toml [nation] [[duty]]`, `[limits] held.nation`, `nations.toml` objective `duties` enabled (`needs = "settlement"`); gen_data `check_duties` | `duties.rcon` ok |

Wave 5 exit (whole wave): a settlement feeds its workers, ships a contract while its owner is away and reports it:
`contracts.rcon` (5b) stays green with the 5c hooks in place (also inside the full run below).

Player-facing changes worth knowing (rows in design/decisions.md 26/11/2026, one per package):
- The Notice: a nation's tier is public (#world-news on a change, the gazette's list); score parts, heat and stances only through
  `/ttl notice` for members. Tiers 1+ change real prices: reports ABOUT a watched nation cost x0.75 / x0.5; from tier 2 the western
  stance moves the Blumund tariff one step (cold +1, warm -1; tier 4+ wary +1, warm favoured) and the Church's mood (cold -1/-2
  bands, wary -1 from tier 4: shops and guards of holy_church); tier 4 cold + a dark deed (an unprovoked war, a broken treaty) = 7
  days of embargo at Blumund (Dwargo and nation stalls never); tier 3+ export_slots (cold: no new contracts with Blumund/Dwargo,
  warm: +1 slot and +1 reliability a week). Young nations (under 14 days) never pass tier 1. `market/shop.js price` now takes the
  service argument (the intel nation) so a report's price depends on its target.
- Heat comes from war declarations (6, unprovoked 12), won wars (6), broken treaties (10), rank-ups (3) and festivals with guests
  (2); -2 a day (-3 with an Envoy), -3 once a week for a ward kept Calm 7 days.
- Duties: members see at most 3 shortages a day on `/ttl nation duties` (and `/ttl req board nation`), take up to 2, report with
  `done`; service points per member and the owner's optional stipend (a treasury transfer, capped at 20% of the treasury a week).
  The weekly objective "Serve the nation" (finish N duties) can now be drawn (nations with a settlement).

Hooks left for Wave 6 (GD-T12b, CL4): `TtlNotice.onTier(fn(server, key, from, to))`, `stance(server, key, watcher)`,
`queue(server, key, ev)` / `waiting(server, key, days)` (the event queue `ev`; the duty `envoy` reads `waiting`), `shiftStance`
(an envoy answer's shift), `rule(server, key, key[, watcher])` for the `wave = 6` rows (envoys, raid_weight, guild_desk,
court_pact, tribute, examiner, challenge, fealty, sanction, summons, hero_eye, survey_jobs), `TtlNotice.heat` kinds
`calamity_kill`, `caravan_raided`, `endow`, `covert_exposed` (not hooked: bosses, caravans, naming and covert are not on this wave's
+line list); `TtlDuties.trigger('garrison', ...)` for CL4's guard posts.

Also fixed here (a test race, not a 5c feature): `subs_orders` read Tensura's raw Aggressive back as 3 in the 5b full run because the
5 s domain sweep could hold it to Protect between the set and the read. New test hook `ttl sub test <p> sweephold on|off` (server
persistentData `ttl.subs.sweephold`; subs/guard.js's loop skips while set, the explicit `sweep` hook still runs); subs_orders.rcon
holds the loop around that read. `necro_legion` ("noaltar") passed in the full run below without a change: no cause was found in
the code; it did not recur.

Environment findings (Wave 5c):
- An Ifrit (Tensura's summon, `IfritCloneEntity`, near x -30..6, y 70-78, z -1000 around the Life 2 arrival) killed fresh bots
  four times during the full run (TtlBotNatE, TtlBotAbK, TtlBotDwB, TtlBotExped). Only `expeditions` failed from it (TtlBotExped
  died mid-test, its coins went to a grave: "The supplies cost 8 bronze", balance 157 instead of 213); green alone right after.
  Probably left over from bosses.rcon; worth a look by the coordinator (not touched here: it stands outside the test cell).
- Notice records of test nations are pruned by the `notice` step once the nation is gone; the duty board likewise.

gen_data checks added: `check_notice` (watchers, heat kinds, rule rows and array lengths, milestones, markets, away kind),
`check_duties` (the [nation] knobs, the nine [[duty]] rows in urgency order, held.nation, the `duties` objective enabled);
RUMOUR_WHEN `nation_watched`, `nation_feared`. docs/dev/ttl-commands.toml: `notice`, `nation duties`, `nation stipend`, the
`sub test sweephold` hook; ttl-commands.md regenerated (113 commands). docs/dev/data-schema.md: `ttl.notice`, the duty board in
`ttl.req.board`, nation fields `svc`, `stipend`, `stipWk`, the duty titles.

After (`tools/local.sh test all`, own world, 26/11 ~19:35-20:20, 2513 s, 158 tests): **151 passed, 6 skipped, 1 failing**. Was
146 passed, 6 skipped, 2 failing of 154 (Wave 5b). The 4 new tests (notice, notice_a, notice_b, duties) pass inside the full run
(the restart pair back-to-back: the coordinator still runs it around a real restart), and so do necro_legion and subs_orders.
Failing: `expeditions`, the Ifrit above (green alone). Skipped: the same 6. Before the full run intel, war, treaties, contracts,
objectives, workers, construction, politics_market, discord_news, might, report, shops, market, nations and requests were rerun
green alone. `python tools/validate.py`: packwiz found pack/index.toml stale (the new scripts) and refreshed it (commit it); the
rerun passes. `gen_data --check` and `gen_ttl_commands --check` pass.

## Formula v2: the battle numbers, measured (26-27/11/2026)

Owner decision (26/11/2026): fix the battle formula before Wave 6. v1 (`S = ΣCP × COH`, `p = S²` share) predicted GD-B5's
spars with a mean error of 35.6 points; the best refit of its knobs still missed by 22.6, so the form was wrong.

- **Why fights go the way they do** (read from the Tensura jar and probed live): goblins, orcs and lizardmen swing every 5
  ticks, direwolves every 10, the knight spider's leap every 30; a target is immune for 10 ticks after a hit (vanilla
  i-frames). One attacker already lands every blow a target can take: three goblins on one orc deal what one goblin deals.
  Armour is vanilla and depends on the blow (`damage` on a lizardman, armour 6: 22% of a 1, 12% of a 6, 4.8% of a 10).
  Tensura already turns EP into hp, attack and armour, so EP on top counts little.
- **Formula v2** (`battle/formula.js`, `battle.toml [cp]`): `S_A = 10 × sqrt(HP_A × D_A) × LEAD × GROUND × SUPPLY` against
  the enemy actually fought; D_A = the best blow per engaged target (e = min(nA, nB)), each blow less vanilla armour of the
  target; `p = S^32` share in [2%, 98%]; COH gone; beast rate 0.6, AURA ^0.05, CP's EHP against a reference blow of 4.
  New API `TtlBattleFormula.battle/force/throughput/cut/fighter`; `strength` stays as a rating (Might, musters). Callers moved:
  battle.js plan, hybrid.js convert, spar.js predict, dojo.js and tribes.js duels (sheet against sheet). The festival
  tournament keeps CP against CP (entrants only store CP).
- **Two harness bugs found and fixed** (`battle/spar.js`, `tools/calibrate_cp.py`): Tensura's orcs do not fight at night (a
  lone orc let two goblins kill it untouched at daytime 16,672; won 3 of 3 at noon), so the calibration holds noon and
  restores the daylight cycle; and the side summoned first ticks first, which decided every even fight (three goblins
  against three: 30-0, then 8-0 from either end even with the ends swapped), so ends, spawn order and targeting order now
  alternate every fight (15-15 after). GD-B5's 190-fight partial run had both biases (its matchups ran across day and night,
  side A always first) and is superseded.
- **Calibration** (740 fights, `world/build/receipts/cp_calibration.json`, ~4 h on the own-world server under the test lock):
  20 fit matchups × 30, 7 validation matchups × 20. Knobs chosen on the fit set only. Fit MAE 3.1, worst 17.3 (two direwolves
  beat four lizardmen 30-0 at 83%), leave-one-out 3.1 / 17.3; validation MAE 22.1, worst 98: one Easy NPC bandit lost 20 of 20
  to two orcs, mostly without landing a blow, while two bandits beat a direwolf 18-2 (the Easy NPC AI does not take orcs on);
  without that row 9.5, worst 22.3. v1 on the same fights: 39.4 / 47.9. The worst-case target (15) is not met.
- **Rescaled to keep meanings**: ranks (F < 40, E < 75, D < 110, C < 200, B < 400, A < 800, Special A < 1,600) so goblin F,
  orc E, lizardman D, direwolf C, knight spider A, Orc Lord Special A still hold; Might classes Minor < 800, Hazard < 3,300
  (the might.rcon nation 1,236 Hazard, the soul 685 Minor, as before). The `[samples]` lizardman row now has its armour 6.
- **Player-facing**: CP of beasts roughly halves (direwolf 214 → 120, Ranga 388 → 181, knight spider 1,006 → 444, Orc Lord
  2,352 → 967); armoured units gain against weak blows (two Gobtas behind a Guard post beat an orc band 98%, v1 43%); odds
  are steep (5% more S = 83%, 10% = 95%), so previews read 2-15% or 85-98% far more often; xp is 0 above 90% (X4) more often.
- **Tests**: `tests/battle_formula.js` (v2 golden vectors, the armour probe, the crowd rule, properties incl. p rising with
  armour), `tests/test_battle_formula.py` (+ the Python port of tools/calibrate_cp.py equals the JS). In-game fixtures moved
  where v2's steep odds would have pinned everything at 2/98% and lost the test's point: battle and expeditions use three
  veteran Gobtas (attack 10, CP 200: 34 / 92 lead / 2 unpaid), battle_hybrid and hybrid_a/b club Gobtas against the orc band
  (65%) and great-sword Gobtas against the spider pair (14% fresh, 49% after the hp cut), offices a stronger Shadowfang
  (14% -> 77% with the General); dojo 98, riders 366, might 1,236/685, spar 98, subs 34±2, tribes comments. Run green alone:
  battle, expeditions, offices, might, riders, spar, battle_hybrid, dojo, subs, tribes, festival, mandate, hybrid_a + reload +
  hybrid_b.
- **Runs**: `test all` on the own-world server (2,536 s): 150 ok, 6 skipped, 2 failing (companions: a fixture companion found
  dead; market: Englassia prosperity 98 after earlier tests' world_days), both green rerun alone and untouched by v2.
  `tools/check.sh`: unit tests green except `test_dwargon_carve` (dwargon_ground.png sample does not cover the box; no file
  of this change involved). `validate.py` passes (it refreshed pack/index.toml and pack.toml: commit them);
  `gen_data --check` and `gen_ttl_commands --check` pass. No restart needed: the scripts are live after `/reload`.

## Wave 6a: cities defend themselves, the world takes notice (27/11/2026)

Environment: as Wave 5c (own world, RCON 25576; changed files copied one by one into `server/` and local.sh's baseline `pack/`,
then `/reload`; `tools/local.sh sync` and `restart` not used). Test cell: the Wave 0 probe platform for every new test ("far" =
barriers over the sea at z -2800, as battle_hybrid). Out of scope (owner): SO-I4 covert (not approved), GD-T12b (Wave 6b), Wave 7.

**No restart needed and no new startup registration**: every Wave 6a file is a server script, data, a doc or a test. **Restart
pairs for the coordinator:** `settle_war_a` -> restart -> `settle_war_b` and `banners_a` -> restart -> `banners_b` (both pass with a
`/reload` in between). **No world build awaits approval:** banners are records with an armour-stand marker; the neutral sites are
existing anchors.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| CL4 defence | **done** (peace-term hooks, site block guards, raid P effects, the "watch" office not built) | `settle/defence.js` (new: TtlDefence guards, candidates, weight hook, start through TtlHybrid, the result poll, infra damage, idle buildings, sites, step `defence` order 23, director event `settle_raid`, the T13c duty `garrison`, `/ttl settle defence`, `/ttl settle guard assign|clear`); +lines `settle/settle.js` (happiness part `safety`, a Defence button on the desk), `battle/hybrid.js` (start option `nolive`); `settle.toml [raid] [[war_site]]` + building `walls`, `battle.toml` forces `raid_hamlet..raid_kingdom`, `events.toml settle_raid`, `story.toml [[away.line]] raid`; gen_data `check_defence` | `settle_war.rcon` ok; `settle_war_a` -> reload -> `settle_war_b` ok |
| GD-T10 Magicule Geography | **done** (training xp, the Mine's ore share, Mandate drift, canon-site pins not built) | `settle/density.js` (new: TtlDensity read of Tensura's ChunkStorage, bands, storm lift, `TtlWorkers.mult`, step `density` order 18, `/ttl settle survey`, `/ttl settle density`); `settle.toml [density]`; gen_data `check_density`; survey receipt = `world/build/receipts/magicule_survey.json` (Wave 0, read for the bands) | `density.rcon` ok |
| SO-W2 + SO-W4 banners, a shared enemy | **done** (G5 auto defence for a fully offline defender not built: see decisions) | `nations/banners.js` (new: TtlBanners plant/guard/unguard/lower, the tick and the fast poll, fall, sites; TtlAlliance tally/poll/close; `/ttl nation banner ...`); +line `events/calamity.js` (a `poll` for TtlAlliance); `nations.toml [banner] [alliance]`; gen_data `check_banner` | `banners.rcon` ok; `banners_a` -> reload -> `banners_b` ok |
| GD-T7b World's Notice | **done** | `world/notice.js` (new: TtlWorldNotice class line, challenge register/run/lapse, step `notice_t7` order 63, ops `/ttl might notice test|expect`); +line `battle/might.js` (onClass after the refresh); `battle.toml [might.notice]`, force `rogue_party`; gen_data `check_might_notice` | `might.rcon` (extended) ok; the challenger fight in `settle_war.rcon` |

**The bandit-engagement check (the Formula v2 caveat), 48 live spars** (`ttl battle spar`, tools/calibrate_cp.py's harness: noon
held, daylight cycle restored, ends / spawn order / targeting order alternating; 6 fights each; the Tensura types sampled live):

| Matchup | Formula v2 | Live | Easy NPC side landed blows? |
| --- | --- | --- | --- |
| 1 bandit vs 1 goblin | 98% | 6-0 | yes (the goblin always died; the bandit kept 69-89% hp) |
| 1 bandit vs 3 goblins | 98% | 0-6 | barely (the goblins kept 72-100% hp) |
| 1 bandit vs 1 orc | 98% | 5-1 | yes |
| 1 bandit vs 1 direwolf | 98% | 0-6 | some (the wolf kept 17-74%) |
| 1 deserter vs 1 orc | 98% | 0-6 | some (the orc kept 57-100%) |
| 1 rogue adventurer vs 1 orc | 98% | 3-3 | yes |
| 1 rogue adventurer vs 3 goblins | 98% | 0-6 | some (33-89% left) |
| 1 deserter vs 3 goblins | 98% | 0-6 | some (33-100% left) |

Finding: Easy NPC enemies **do engage** goblins, orcs and direwolves (the calibration's "hardly attacks orcs" was the 1-vs-2 case:
a bandit wins 1-vs-1 against an orc 5-1), but they fall apart against more than one attacker or a beast, and the formula
overrates them badly (98% predicted where they lost 0-6). **Choice:** CL4's raid forces are Tensura raiders (goblins, orcs,
direwolves: the calibrated fit set); every force with an Easy NPC unit (GD-T7b's `rogue_party`, GD-T12b's challengers later) is
resolved by the formula at once (`TtlHybrid.start(... nolive)`, still refused with nobody of the side online). A GD-B5 rerun
(Wave 7) should add Easy NPC matchups to the fit set or a crowd penalty for `npc` sheets.

Player-facing changes worth knowing (rows in design/decisions.md 27/11/2026):
- Raids: about every 12 h the director may send raiders at one settlement of a nation with a (human) member online: only a
  settlement that keeps guards, is older than 7 days and was not raided in 48 h. Held: happiness +5 for 7 days. Lost: happiness
  -10 and 10% of the infrastructure (a village at 200 drops to a hamlet; buildings above the slot count stand idle). A garrison
  gives happiness +5; Walls and gate (new building type, town) give the garrison ground +0.20, a Guard post +0.10.
- Nation duties: a settlement with fewer guards than its tier asks (1/2/3/4/5) now lists the duty "Man the garrison".
- Magicule survey: `/ttl settle survey`, 5 silver. Jura's dark forest is rich (Apothecary x1.25, raids x1.25), the core saturated.
- War banners in war hours: points per minute, a roused garrison, +5 and 10% infra for a taken banner, neutral sites with daily
  goods for the capital's Warehouse.
- A Might class change is announced on #world-news (class only). A Calamity nation meets a rogue adventurer party every week.

Hooks left for Wave 6b (GD-T12b): `TtlDefence.weight(fn(server, key, s) -> factor)` (raid_weight), `TtlDefence.start(server, key, n,
{force, kind, horn, auto, ev, check})` and `TtlDefence.listen(fn(server, raid, held, fought))` for challengers, patrols and sorties
(an Easy NPC force goes `nolive` by itself); `TtlWorldNotice` queues kind `challenge` (watcher guild) in TtlNotice's reaction queue
and keeps its state in step, so notice_challenge can take the queue over; `TtlAlliance.close` already books calamity_kill heat
(GD-T12b's `ttl notice credit` can halve it there).

Environment findings (Wave 6a):
- `tools/local.sh test` exits 0 even when a line fails: read the output for `ttl: ` lines (the scratch wrapper did).
- A lost raid can change the settlement's tier (infra 200 -> 180: village -> hamlet), so the next raid force is the smaller one.
- The bash tool still refuses some heredocs: patches were written as Python files.

gen_data checks added: `check_defence`, `check_density`, `check_banner`, `check_might_notice`. docs/dev/ttl-commands.toml: `settle
defence|guard|survey|density ...`, `nation banner ...`, `might notice ...`; ttl-commands.md regenerated (113 commands, sub rows
only). docs/dev/data-schema.md: `ttl.defence`, the settlement fields `raidAt`, `rbuf`, `density`, `ttl.banners`, `ttl.alliance`,
`ttl.worldnotice`, posts `guard:<n>`, `banner:<id>`, tags `ttl.banner.*`, hybrid `nolive`.

After (`tools/local.sh test all`, own world, 27/11 2,652 s, 165 tests): **159 passed, 6 skipped, 0 failing**. Was 151 passed,
6 skipped, 1 failing of 158 (Wave 5c; the Formula v2 run: 150 ok, 2 failing). The 7 new tests (settle_war, settle_war_a, settle_war_b,
density, banners, banners_a, banners_b) and the extended might pass inside the full run (the restart pairs back-to-back: the
coordinator still runs each pair around a real restart); skipped are the same 6. Before the full run, run alone: density,
settle_war, banners, might, both pairs with a /reload between their parts, then settle, duties (adapted: two posted guards keep
the new `garrison` duty off its board), war, battle, battle_hybrid, hybrid_a, hybrid_b, expeditions, riders, subs, notice, notice_a,
notice_b, standing, feast, festival, tribes, market, workers, contracts, specialists, construction (all green) and offices (it
failed once in that ad-hoc sequence on a claim count, right after construction: green alone and in the full run; not a Wave 6a
file). `gen_data --check`, `gen_ttl_commands --check`, `node tests/battle_formula.js` and `python tests/test_battle_formula.py` pass;
`python tools/validate.py` refreshed pack/index.toml and pack.toml (commit them) and passes on the rerun.

## Wave 6b: the watchers act (27/11/2026)

Environment: as Wave 6a (own world, RCON 25576; changed files copied one by one into `server/` and local.sh's baseline `pack/`,
then `/reload`; `tools/local.sh sync`, `restart`, `up`/`down` not used). Test cell: the Wave 0 probe platform (chunk 0,-188 claimed
by the test nation, the Town Hall at the test desk 2 150 -3006). Out of scope (owner): SO-I4 covert (`covert_exposed` stays
unhooked), Wave 7.

**No restart needed and no new startup registration**: every Wave 6b file is a server script, data, a doc, a test, a generated Easy
NPC preset (`pack/config/easy_npc/preset/ttl_cast_notice_envoy_*.npc.snbt`, `ttl_enemy_temple_knight_1/2.npc.snbt`) or a loot table
(`pack/kubejs/data/ttl/loot_table/entities/enemy_temple_knight.json`). Easy NPC reads a preset file when `preset import_new` runs:
the envoys were imported on the running server right after the copy (no respawn bump: no spot changed, npcs.toml `rev` untouched).
local.sh's sync would classify the new `config/easy_npc/preset` files as "restart" (other config); they do not need one.
**Restart pair for the coordinator:** `notice_events_a` -> restart -> `notice_events_b` (passes with a `/reload` in between). **No
world build and no new placed NPC spot awaits approval:** the envoys have no spot; they stand 3 blocks east of a nation's own Town
Hall point while an envoy is open.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| GD-T12b watchers act | **done** (hero_eye not built: `soon`; see the deviations row in design/decisions.md) | `notice/events.js`, `notice/pacts.js` (new); `notice/commands.js` (player `envoy`, `answer`, `credit`, `hearing`, `desk open|post`; ops test/expect hooks); +lines `notice/notice.js` (heatFns, `waiting` = envoys only, rule flag `soon`, the event lines), `settle/defence.js` (raid_weight through `TtlDefence.weight`; a force's `nolive`), `events/feast.js` (the envoy as guest, `TtlNoticeEvents.feast`), `nations/envoy.js` (`TtlEnvoy.mission`), `settle/specialists.js` (+`TtlPacts.slots`; expect `fee`), `quests/requests.js` (sources `survey`, `desk`; the guild-request count), `quests/commands.js` (board/take/turnin survey|desk), `intel/intel.js` (the clerk's file: the Might number), `bosses/boss.js`, `market/caravan.js`, `subs/naming.js` (heat calamity_kill, caravan_raided, endow); data `notice.toml [events] [[envoy]] [[pact]] [challenge] [survey] [desk] [council]` + `[levers]` keys + hero_eye `soon`, `battle.toml` forces `guild_challengers_t3..t5`, `falmuth_patrol` (`nolive`), `temple_sortie`, `majin_envoy`, `enemies.toml` archetype `temple_knight`, `npcs.toml` kinds `notice_envoy_<watcher>`, `story.toml` their [[npc]], `events.toml` `notice_envoy`, `notice_challenge`; gen_data `check_notice_events` (+ `nolive` in check_battle) | `notice_events.rcon` ok; `notice_events_a` -> reload -> `notice_events_b` ok |

How it works (details in the file headers and design/decisions.md 27/11/2026):
- Envoys come from the director (`notice_envoy`, every 6 h, uncapped) to a nation with a non-bot member online, tier 2+, past its
  grace, when the `envoys` rule says one is due; the first row by priority that may come (tribute, fealty, examiner, pact, clerk,
  observer). NG3 queues a second reaction inside 3 days (or a third in a week) for 14 days. The envoy is an Easy NPC at the capital's
  Town Hall for 3 days while any member is online; the owner answers within 7 days (`/ttl notice envoy` menu, right-click, or
  `/ttl notice answer <choice>`). Every answer's result is on its button (NG7).
- Tribute: min(5% of the treasury, 5 gold x tier) a week for 4 weeks into the `marris` coffer key (no Marris market yet), the first
  week at once; a week at the 2-gold floor or in an upkeep debuff is skipped (NG4). Refuse: heat +4, Blumund/Marris +1 tariff step
  for 14 days, a Falmuth patrol raid within 7 days under CL4's rules.
- Forces named in answers (falmuth_patrol, temple_sortie, majin_envoy) and guild challengers wait in the queue and start through
  `TtlDefence.start` once CL4 allows; Easy NPC and `nolive` forces go by the numbers at once.
- Court pacts (dwargon: half fee, +1 master; guild: no challengers, 1 survey a week, a desk at any stance; west: favoured Blumund,
  no tribute; lords: no fealty; church: waits for a milestone that does not exist yet).
- Levers: `/ttl notice credit`, a feast while an envoy waits, 10 guild requests a week.

Hooks for later: `TtlNoticeEvents.offer(server, key, kind, opts)`, `queueForce(server, key, {force, fk, w, win, lose})`,
`cool(server, key, n, why)`; `TtlPacts.has / flag / effect`; `TtlNotice.heatFns`; a battle.toml force's `nolive = true`.

gen_data checks added: `check_notice_events` ([levers] credit/feast/guild knobs and calamity_bosses, [events], every [[envoy]] row:
watcher, tier 2+ (NG2), stances, rule keys, choices with labels and results (NG7), known effect keys, forces normal context (NG1);
[[pact]] keys, courts, markets; [challenge] forces; [survey]; [desk]; [council]); check_battle `nolive` is a bool.
docs/dev/ttl-commands.toml: `notice envoy|answer|credit|hearing|desk open|desk post`, the new test/expect hooks, `req board|take|turnin
survey|desk`, `settle specialist expect fee`; ttl-commands.md regenerated (113 commands). docs/dev/data-schema.md: the new `ttl.notice`
fields, `ttl.notice.loop`, `ttl.notice.hold`, player `ttl.notice.survey`, tags `ttl.notice.envoy`, `ttl.notice.e.<id>`, the force
flag `nolive` on the hybrid row.

Tests: `notice_events.rcon` (the §5.3 spec: tribute opens at tier 3 with the west cold, pay -> treasury -500 / Marris coffer +500 /
heat -4, refuse -> falmuth_patrol queued and not started for test bots (then started by the numbers with the `bots` hook), tier 1
refused "beneath notice", a second envoy inside 3 days queued and opened 4 days later, `ttl notice credit` halves a calamity_kill
(5 -> 2), a Dwargon pact through the pact envoy halves the master's fee (1,500 -> 750), the 2-gold floor stops the tribute; plus
survey jobs, the examiner's double dark heat and expel -> temple_sortie, a guild challenge through notice_challenge, the fealty
envoy). Restart pair `notice_events_a/_b` (an open tribute envoy with its NPC, a queued clerk, the cooldown, a Dwargon pact, a queued
patrol; part B pays the tribute).

Results (own world, 27/11): run alone, in order: notice_events, notice, notice_a, notice_b, settle_war, banners, might, density,
duties, feast, envoys, nations, specialists, council, requests, standing, war, battle_hybrid, expeditions, intel, caravans, naming,
politics_market all **ok**; `notice_events_a` -> /reload -> `notice_events_b` **ok**. `market` failed once in that sequence (the
first bread4 price 5 instead of 3, before the test's own famine: a market event left by an earlier test) and passed alone right
after; `bosses` fails alone with QUIET (summon timing: "expected active orc_lord = yes, got no", shizu and ttl_gazel not found in
time) **also with the original HEAD boss.js** (checked by swapping the file), and is counted passed in the full run.
`tools/local.sh test all` (2,772 s, 168 tests): **162 passed, 6 skipped, 0 failing** (Wave 6a: 159 passed, 6 skipped of 165; the 3
new tests pass inside it, the restart pair back-to-back). Skipped: lerfing, lerfing_sea, spirit_gate, tempest_pass2, works,
world_landmarks (as before). `python tools/validate.py`: the first run refreshed pack/index.toml and pack.toml and found
docs/configs.md stale (the new presets): `python tools/config_index.py` rewrote it; the rerun passes. `gen_data --check`,
`gen_ttl_commands --check`, `node tests/battle_formula.js` and `python tests/test_battle_formula.py` pass.

Environment findings (Wave 6b):
- Python text-mode writes on Windows turn LF files into CRLF; the touched files were normalised back to LF before the hand-off.
- A manual `ttl events fire notice_envoy` that is refused (beneath notice) logs an ERROR line from the director ("failed to
  start"): the director only reports a refusal's reason through a thrown start; scheduled tries are filtered by canStart first.

## Wave 7a: depth and proof (27/11/2026)

Environment: as Wave 6b (own world, RCON 25576; changed files copied one by one into `server/` and local.sh's baseline `pack/`,
then `/reload`; `tools/local.sh sync`, `restart`, `up`/`down` not used). Test cell: the Wave 0 probe platform. Out of scope (owner /
coordinator): the GD-B5 calibration rerun (Wave 7b), SO-I4 covert (deferred).

**No restart needed and no new startup registration**: every Wave 7a file is a server script, data, a doc, a test, two civic
blueprints and their generated structures (`pack/kubejs/data/ttl/structure/civic/library_tempest.nbt`, `house_tempest_3.nbt`, loaded
by `/reload`). **Restart pair for the coordinator:** `studies_a` -> restart -> `studies_b` (passes with a `/reload` in between).
**No world build awaits approval:** nothing was placed in the world; the Library is a register-your-own building type and a template
a nation builds itself through a construction site.

| Pkg | Status | Files | Test |
| --- | --- | --- | --- |
| CL5 studies, petitions, regional food, coach rides | **done** (no resident Easy NPC, no build petitions, no Waystation: see the deviations row in design/decisions.md) | `settle/studies.js` (new: `TtlStudies`, TtlDay timer kind `study`, step `petitions` order 25, TtlSide listener `petition` + a 10 s reconcile poll, regional output, food kinds, coach rides; `/ttl settle study|petition|coach`, ops `study finish|test|expect`, `petition|food|coach test|expect`); +lines `settle/settle.js` (happiness parts `variety`, `petition`; desk buttons Studies, Petitions, Coaches), `settle/workers.js` (regional job output in `work()`, `s.food.kinds`), `settle/defence.js` (study raid warning), `settle/site.js` (template gate, reason `study`; templates list shows the study); data `settle.toml [studies] [studies.families] [[study]] (15) [petitions] [[petition]] (6) [food] [food.region.J/W/D/R/F] [coach]`, building `library`, templates `library_tempest`, `house_tempest_3`, `house_dwarven` gated by `masonry`, 3 tier-1 foods; `blueprints/civic/library_tempest.py`, `house_tempest_3.py` -> `generated/civic.js` + 2 `.nbt`; gen_data `check_studies` | `studies.rcon` ok; `studies_a` -> reload -> `studies_b` ok |
| GD-Q1 soak and audit | **done** (the §5.1 `notice` and `req` audit parts not built) | `ops/audit.js` (new: `TtlAudit`; `/ttl audit [subs|entities|econ|keys|errors]`, `/ttl audit mark [clear]`); fix `subs/commands.js` (`ttl sub test <player> wipe` discards bodies) | `soak_week.rcon` ok |

How it works: the file headers and design/decisions.md 27/11/2026 (four Wave 7a rows).

**The soak week's audit** (soak_week.rcon, own world 27/11, the mark set after the setup):

| Part | Result |
| --- | --- |
| subs | ok: 12 records of 5 souls, 2 awake (cap 40), 2 loaded entities, orphans 0, duplicates 0 |
| entities | ok: 15 ttl-tagged loaded entities: subordinates 2/40, legion 0/60, enemies 0/24, hybrid units 0/0 (no open fight), envoys 0/2, specialists 0/0; other: ttl.faction 4, ttl.life1 3, ttl.adv 2, ttl.boss 2, ttl.life2 1, ttl.voice_npc 1 |
| econ | ok: faucets 90 bronze (expedition purses claimed), sinks 436 bronze (study 200, feast 200, expedition supplies 36): 484% (target >= 80%); staff tools left out (none after the mark) |
| keys | ok: 361 ttl.* keys, 360.9 kB in all; largest ttl.away 61.9 kB, ttl.ops.cmdlog 33.7 kB, ttl.reg.history 30.6 kB, ttl.might 18.7 kB, ttl.rep.log 18.6 kB (limit 256 kB each) |
| errors | ok: 173 log lines since the mark, 0 [ttl] errors, 0 other KubeJS errors |

Honest limits of that number: a soak week moves little money (the faucets are four expedition purses; the contract pays Dwargo's coffer
into the treasury, which economy/sinks.js does not count as a faucet; requests are booked as transfers; there is no weekly upkeep or
wage bill unless the economy week rolls during the run). The live weekly counter on this test server (`ttl audit econ` without a mark)
says faucets 24,229 vs sinks 3,444,843 this week, but that is test-hook noise (nation charters: 3.16 million). The design's real check
is a month of play data (ECONOMY §8.1a puts CL5 "after a month of play data").

**What the audit found:** the first soak failed `audit subs` with 5 orphan subordinate bodies (7 loaded ttl.sub entities, 2 awake
records): bodies left on the probe platform by naming.rcon, riders.rcon, dojo.rcon and the soak's own cleanup. Cause and fix: the
decisions row "`ttl sub test <player> wipe` leaked bodies". The leftovers were removed by hand.

Environment findings (Wave 7a):
- A bot that dies on the probe platform leaves a Tombstone grave that blocks `ttl probe setup` ("test volume is not empty") for every
  later test; `/setblock air` does not remove it, the owner bot's right-click (`ttl useon`) does. A phantom killed a soak bot at night:
  soak_week.rcon sets the time to day.
- After a `/reload`, TtlSide's poll loop (started on ServerEvents.loaded) keeps the listeners of the older script load: a new
  `TtlSide.listen` only hears jobs the new code completes (petitions reconcile on their own).
- The KubeJS class filter blocks java.io and java.nio but allows commons-io `FileUtils` (the audit reads logs/latest.log with it);
  `MinecraftServer.getServerDirectory().resolve('logs/latest.log').toFile()` gives the File.
- `level.dimension` is already the id string in KubeJS (no `.location()`).

gen_data checks added: `check_studies` (studies: 1-20 rows, families of real jobs, one family per job, tiers, coin costs, items,
days (0, 14], requires without cycles, level3 building types, mult (1, 1.5], warning 1-300 s, open 1-2, coach [0.25, 1), every study has
an effect, every template `study` names a study, every level 3 template has a level3 study; petitions: fetch/cull, rewards happiness,
merit, guild only (0-20); food: variety rising, canon letters, producer jobs, a farmer row yields food; coach knobs).
docs/dev/ttl-commands.toml: `settle study|petition|food|coach ...`, `[audit]`; ttl-commands.md regenerated (114 commands).
docs/dev/data-schema.md: `ttl.studies`, the CL5 settlement fields, petition TtlSide keys, the coach test road, `ttl.audit.mark`.

Results (own world, 27/11): run alone, in order: studies, soak_week, studies_a -> /reload -> studies_b, then settle, settle_war,
density, banners, construction, workers, specialists, contracts (it covers GD-T9 signature: there is no signature.rcon), road_charter,
notice_events, feast, expeditions, market, subs, naming, riders, dojo, battle_hybrid, tribes, duties: all **ok**. `tools/local.sh test
all` (2,810 s, 172 tests): **164 passed, 6 skipped, 2 failing** (Wave 6b: 162 passed, 6 skipped of 168; the 4 new tests pass inside it,
the restart pair back-to-back). The 2 failures, both green when rerun alone right after: `market` (the first bread4 price 5 instead of 3:
a market event left by an earlier test, the flake Wave 6b saw) and `duties` (treasury 2,310 instead of 2,250: the weekly objective
"Serve the nation" rolled on and paid 6 silver into the treasury in that run's order). Skipped: the same 6 as before.
`python tools/validate.py`: the first run refreshed pack/index.toml and pack.toml (commit them); the rerun passes. `gen_data --check`,
`gen_ttl_commands --check`, `civic_bom --check`, `node tests/battle_formula.js` and `python tests/test_battle_formula.py` pass.

## Wave 7b: the GD-B5 calibration rerun, formula v2.1 (27-28/11/2026)

Environment: as Wave 7a (own world, RCON 25576; changed files copied one by one into `server/` and local.sh's baseline `pack/`,
then `/reload`; `tools/local.sh sync`, `restart`, `up`/`down` not used). The calibration held the own-world test lock for its
whole run (a wrapper took `state/lock` the way local.sh does, restored the daylight cycle and released the lock on exit);
nothing else ran on the server meanwhile. **No restart needed, no world build, no new command or storage key.**

**The run** (`tools/calibrate_cp.py`, ~6.5 h, 1,240 live spars at noon, ends / spawn order / targeting order alternating):
every v2 matchup again (1-20 fit x 30, 21-27 validation x 20), 14 new Easy NPC fit matchups (28-41 x 20: bandit, deserter,
rogue adventurer, temple knight against goblins, orcs and direwolves, 1v1, 1vN, NvN) and 11 new validation matchups (42-49
Easy NPC, 50-52 large mixed beast fights, x 20). The temple knight's Wave 6b preset spawns. The v2 rows replicated closely
(e.g. 2 direwolves vs 4 lizardmen 30-0 again, knight spider vs 8 direwolves 13-6-1).

| Set (mean / worst error, points) | Matchups | v2.1 | v2 on the same fights |
| --- | --- | --- | --- |
| Fit, all | 34 | 12.5 / 70.4 | 26.6 / 98 |
| Fit, Tensura | 20 | 3.9 / 17.6 | 3.9 / 17.6 |
| Fit, Easy NPC | 14 | 24.9 / 70.4 | 58.9 / 98 |
| Leave-one-out, all | 34 | 19.9 / 98 | 27.6 / 98 |
| Leave-one-out, Tensura | 20 | 5.6 / 17.6 | 5.6 / 17.6 |
| Leave-one-out, Easy NPC | 14 | 40.3 / 98 | 58.9 / 98 |
| Validation, all | 18 | 21.2 / 84.8 | 36.6 / 98 |
| Validation, Tensura | 8 | 13.2 / 30.5 | 13.2 / 30.5 |
| Validation, Easy NPC | 10 | 27.6 / 84.8 | 55.3 / 98 |

**Formula v2.1** (design/decisions.md 28/11/2026, GRAND_DESIGN §3.2/§3.5/§3.8): a melee Easy NPC is role `npc` (battle.js
npcSheet); `[cp] rates.npc = 0.3`, `focus = { npc = 1.5 }` (blow x (enemies per unit of its side)^-focus), `p_exp_role = { npc
= 3 }`, `p_exp_role_size = 2` (exponent min(32, 3 x (units / 2)^2) when an Easy NPC fights). Every v2 knob unchanged: the
refit (per block, smallest change from v2 within 0.5 points of the block's best) kept them, because the best Tensura change
(crowd_extra 0.05-0.1, p_exp 24, beast 0.7, or a fight-size exponent) bought 0.2 points and worsened the held-out worst cases.
The §3.8 target (MAE <= 8, worst <= 15) is met on the Tensura fit mean only; not on any Easy NPC set.

Worst misses and why:
- Deserter vs one goblin (validation): 95% predicted, 10% live; deserter vs one orc 70% vs 0%, temple knight vs one orc 80% vs
  15%, rogue adventurer vs one orc 69% vs 25%. Sword users hardly fight Tensura goblins and orcs (the orc was unhurt in 11 of 20
  deserter fights) while the axe bandit beats an orc 15-5 and the same deserters and knights fight direwolves well (2 deserters
  beat one 13-7, a temple knight beats one 13-7). Live AI behaviour, not a sheet number; a per-archetype knob would be a
  per-matchup fit. hp deltas also hint that an Easy NPC hits for about its weapon's bonus only (deserter ~5, rogue ~4, bandit ~8).
- Two temple knights vs four orcs: 2% predicted, 55% live; two rogues vs three orcs 2% vs 45%: focus is too harsh for small
  outnumbered groups (it was fitted on the 1vN rows, where one NPC against three collapses: 0-20).
- Knight spider vs eight direwolves: 98% vs 68% (as in v2), while direwolf packs beat infantry crowds more often than v2 says
  (3 vs 6 lizardmen and 4 vs 12 orcs 20-0 at 82% / 77%). A pack knob fitted the fit set (worst 17.6 -> 6) and broke validation
  row 52 (knight spider + 3 orcs vs 6 direwolves: 4% vs 88%): not adopted. Not a systematic overconfidence, so no temperature.

What players will notice: Easy NPC enemies stop being walls. Bandits, deserters, rogue adventurers and temple knights rate D
(CP 85-104) instead of C (156-189). Against `nolive` forces the odds flip from "always 2%" to the live picture: two direwolves
against the four bandits of caravan_raiders 2% -> 46%, against two rogues (rogue_party) 2% -> 98%; three orcs against two rogues
2% -> 98% (live 11-9 for the orcs: v2.1 overshoots there); a crowd of goblins still loses to them (4 goblins vs 3 rogue
challengers 2%). Easy NPC fights one-on-one read
mid-range (a softer curve), group fights stay decisive. Two club Gobtas and Ranga take a 5-bandit camp at 44% (94% with a
General). Odds of fights without Easy NPCs, CP of subordinates, ranks, Might classes and the festival are unchanged.

Tests changed (recomputed, not loosened): `tests/battle_formula.js` (bandit CP 86 D; §3.5 example 1 = two club Gobtas + Ranga,
44 / 94 / 2, losses; Easy NPC vectors: focus, exponent, one bandit vs 1 / 3 goblins 94 / 2, vs 2 orcs 2, 3 vs 3 orcs 98;
monotonicity for npc units; chance symmetric at any exponent and no overflow); `tests/test_battle_formula.py` (four Easy NPC
rows in the port check, p and exponent); `battle.rcon` and `expeditions.rcon` (the new example 1 squad: preview 44, lead 94,
unpaid 2, second Gobta keeps 15.8, supplies 12, balances 88/80/72/221); `offices.rcon` (Shadowfang hp 55, attack 8: 21% -> 78%
with the General).

Results (own world, 28/11), run alone in order: battle, expeditions, offices, battle_hybrid, hybrid_a -> /reload -> hybrid_b,
riders, subs, might, spar, war, dojo, feast, festival, standing, notice, notice_events, settle_war, banners, tribes, soak_week:
all **ok**. `tools/local.sh test all` (2,803 s, 172 tests): **164 passed, 6 skipped,
2 failing** (Wave 7a: 164 passed, 6 skipped, 2 failing). The 2 failures, both green when rerun alone right after and in no
file of this wave: `caravans_b` ("expected last entities 4, got 5": one caravan entity more on the road; green after
caravans_a -> /reload -> caravans_b) and `subs` ("expected tryrouse first foreign, got ok": the 48-block foreign-player rouse
refusal depends on which other bots are online in that run's order; green alone, as earlier in this wave). Skipped: the same 6.

Checks: `gen_data --check`, `gen_ttl_commands --check` (114 commands), `node tests/battle_formula.js`, `python
tests/test_battle_formula.py` pass; `python tools/validate.py` refreshed pack/index.toml and pack.toml on the first run (commit them) and passes on the rerun. gen_data `check_battle` now checks `focus` and `p_exp_role` (roles with a rate,
p_exp_role <= p_exp).

Open: probe an Easy NPC's real attack damage (`attribute ... attack_damage get` on a spawned bandit / deserter) and the
sword-vs-Tensura-humanoid behaviour (shield, reach, hurt-by-target) before Easy NPC forces meet equipped subordinates; no spar
had Easy NPCs against named, armoured subordinates (Gobtas), so v2.1 odds there are extrapolation; ranged Easy NPCs (highwayman,
in four camps) keep `ranged` 0.8, not measured; a frozen plan from before v2.1 has no unit roles and fights as v2 until it
resolves.

## Backlog 12/2026: the remaining Grand Design rows (09-15/12/2026)

Yasuke, 09/12/2026: "do all of it besides the balance". Branch `backlog-dec` (worktree `C:\ttl\scratch\wt-backlog`, from main
617b4bf1). Environment: the local R2 own-world server (RCON 25576), changed files copied into `server/` and local.sh's baseline
`pack/` under the local.sh lock (taken the way local.sh does, tests run with `TTL_LOCAL_LOCK_HELD`), then `/reload`; no restart
by this branch. design/decisions.md has one row per item (15/12/2026).

| Item | What | Test |
| --- | --- | --- |
| EP7 | market.toml + shops.toml + npcs.toml keepers + own spots for Marris (Armory clerk), Siltrosso (fishmonger), Holy City Lubelius (Church almoner), Laura (beast-hide trader), Sainte-Malukshure (harbour factor), Ballachia (exchanger), the dwarf village (road chandler); market `title`, `refuse_monsters` (Marris always, Lubelius at Unfriendly); Lubelius a Church market; Marris + Lubelius pay the holy tithe; tribute lands in the real `marris` coffer; the lords' pact tariff 0 at Laura. Left: Elmine, Coleus, Seam Market, Tempest phases, Sainte-Malukshure's rotating imports | `shops.rcon`: each keeper is the real Easy NPC (`ttl guild npc ensure` count 1), the shop opens beside it, one price per market at its speciality, Marris refuses a monster, Lubelius at Unfriendly, a pickaxe bought at the dwarf village; spots `check_own_spots.py --site` ok (7) |
| EP8 + GD-DOC | guide sets `trade` (4 pages) and `rule` (10 pages); side chapters 25 "Trade and Roads" (5 quests) and 26 "Command and Stewardship" (6 quests, coins and food) on stages set by `quests/book.js` | `guide.rcon` (both sets sent); `quest_graph --check`; `test_gen_quests` |
| GD-T13d | chapter 27 "Standing Requests": 7 quests + 3 invisible cards (gen_quests key `invisible`), repeatables that clear their stage; `guild_open` and `first_order` stages; `/ttl req test <p> nextday` | `test_gen_quests` id-stability case; `requests.rcon`: city_day set by a paid order, the book's claim removes it, the next world day sets it again (**needs the quest files loaded: restart**) |
| C13 | world.toml `church_in_tempest` (Walpurgis held + Hinata + Luminous); the Church pact can be offered | `world.rcon` (fired under the test mark, stage, mood, `notice expect pactmilestone church`) |
| SO-E3 | festival market fair: Lightman `TradeCostEvent.giveDiscount(15)` at stalls in the host's claims (`stall_discount`) | `festival.rcon` (`feast expect fair 15` during, 0 after; `politics expect hooks ok`) |
| hero_eye | envoy `champion` (tier 5, cold Church, first true hero): duel through CL4 (`church_champion`), refusal or loss doubles the Church tariff 14 days | `notice_events.rcon` §12 (tier 5 pinned, milestone fired under the test mark) |
| SO-I4 | `intel/covert.js`, `nations.toml [covert]`: smear, bribe, disrupt, counter; coins a sink, the dark road via `TtlRoads.pay`; exposure: news, -10 renown, `covert_exposed` heat, casus belli | `covert.rcon`; `politics_market.rcon` (a disrupted pact pays nothing) |
| GD-Q1 | `/ttl audit notice` and `req`, `/ttl audit expect <part> ok|fail` | `audit.rcon` |
| Spirit Gate | the own world's hand-placed arch: own spot `spirit_gate` (arrival) stands in for the placer's record; the doorway sends a Life 2 soul to the Dwelling | `spirit_gate.rcon` (no `@placers`): tp in, back through the arch ok; **the walk-in needs a restart** (the doorway poll keeps its start-up closure over /reload) |
| FancyMenu | title screen layout, background and wordmark (`tools/gen_title_art.py`) | `validate.py`; not seen in a client |

Results (own world, 15/12, each under the lock): shops, guide, world, notice, notice_events, festival, politics_market, market,
intel, nations, war, guild, covert, audit: all **ok**. spirit_gate: tp in and back through the arch ok, the walk into the
doorway fails until a restart (the poll's closure, see the table). requests (chapter 27 lines) and quests not run: the FTB quest
files of chapters 25-27 load only at a server start, so the branch's `generated/quests.js` was put back to main's on the local
server after the runs (`ttl quests check` would otherwise miss three chapters for every other agent).

Checks: `gen_data --check`, `gen_ttl_commands --check` (116 commands), `quest_graph --check`, `node tests/battle_formula.js`,
`python tests/test_battle_formula.py`, `python -m unittest tests/test_gen_quests.py` (75 tests, with the chapter 27 id case)
pass; `validate.py` refreshed pack/index.toml and docs/configs.md (the seven keeper presets and the FancyMenu files; committed).

Open: a restart of the local server, then `requests`, `quests`, `spirit_gate` (and `tools/local.sh verify` after the merge); a
client look at the FancyMenu title screen; Elmine, Coleus, the Seam Market Court, Tempest's phase shops and Sainte-Malukshure's
rotating imports (EP7 engine work); covert numbers are first guesses (balance is the owner's, not this backlog's).
