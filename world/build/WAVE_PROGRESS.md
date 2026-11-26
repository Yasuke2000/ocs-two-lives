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
