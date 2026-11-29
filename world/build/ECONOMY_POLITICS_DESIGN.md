# Economy, politics, shops, roads and Laplace

Design only, 24/11/2026, for Yasuke. Nothing in `pack/` was changed, nothing installed, nothing committed. Branch read:
`r2-world` (a944e35). Timeframe stays "just after the Kijin naming" (anime S1 ep. 10). Life 2 only, on the canon continent
(rule R11), all numbers TOML knobs, nothing runs parallel to an existing system.

**Companion doc:** `world/build/SOCIETY_RESEARCH.md` (society feel, nation-game research, treaties, offices, intel, war,
council, missions). It is not repeated here: its mechanics are cited by its ids (P1-P4 politics, E1-E3 economy hooks, I1-I5
intrigue, W1-W4 war, S1-S3 subordinates, M1-M4 missions). **§8 of this file is the one merged build plan for both docs, and
§9 is the one merged list of owner decisions** (it supersedes SOCIETY_RESEARCH §6).

Owner decisions already taken (24/11, relayed by the coordinator), and built into this design:

- **Laplace = option (a):** the TenSura Guild jar is added **only for its Laplace entity**. Everything else is switched off (§3).
- **Store NPCs per city:** approved as described (spellbooks, adventurer gear, potions, Tensura items, city specialities,
  prices tied to rank and reputation) (§4).
- **"Go ahead with all these stuff":** the economy and politics systems are approved in principle. §8 is the build plan.
  §9 lists only what still needs the owner.

Source markers: **[code]** = read in this repo · **[jar]** = verified by unzipping a jar (read as data, never run) ·
**[page]** = web page or API · **(verify)** = needs a local boot (`tools/local.sh`) · **(ours)** = our interpretation, no
canon claim · **(memory)** = series knowledge that was not checked against a fetched page.

---

## 0. Verdicts in one screen

| Topic | Verdict |
| --- | --- |
| Laplace | Add `tensura_guild-1.0.1.2.jar` (CF 1595198, file 8594606) for the entity only. 6 datapack files plus 47 generated dwarf-task overrides switch off the rest, KubeJS removes Yuuki, and our `TtlLaplace` places Laplace as a tame NoAI invulnerable "statue" (the existing `story/cast.js` pattern) at a random road stop every 1.5-2.5 days. He is the **dark-lane intelligence broker** (SOCIETY I1; Fuze is the light-lane broker) and a wandering merchant: intel reports, world rumours, rare goods and one shady errand per visit, all through our economy. No natural spawns, no boss fight, no Yuuki, no guild board or shop of the mod (§3) |
| Society layer | Treaties, offices for named subordinates, war completion, intel, envoys, council and news feeds come from SOCIETY_RESEARCH. This doc gives them their economic side: trade-pact income from road-linked nation markets, festival economy, market bands in the rumour mill and the gazette, Builder/Steward/Envoy office effects on roads, coffers and tariffs, expeditions paid from city coffers (§5.10) |
| Shops | One shop engine (`TtlShop`) for every store NPC and for Laplace. The screen is the chest-menu screen `ttl-portals` already has (`/ttlmenu`): real item icons, the price and gate in the lore, one click buys. Payment goes through `TtlEcon.charge`, so the sink counters stay honest. Store NPCs are Easy NPC kinds with a "Browse wares" button. 14 markets with specialities, tiers 1-4 gated by guild rank, faction band and renown (§4) |
| Living economy | `TtlMarket` keeps a **prosperity** of 0-200 per market, recomputed on a daily Market Day. Prosperity drives price, stock and the tiers that open. It rises with trade, cleared bounties, Public Works, caravans and **road links**, and falls with raids, war, famine and monster waves. Each city keeps a **coffer** (a share of what is spent there) that pays its wants, city bounties and caravans, so the city faucet can never exceed what players spent there. Tariffs follow diplomacy and reputation. Ruling nations take a tithe. The Sunday gazette on Discord gets a market section (§5; Discord is a news feed only) |
| Roads | **Our own Road Charter:** a nation places Survey Stakes, pays per block, and the existing works runner (`life/works.js` + `TtlTradeRoads`) lays the road piece by piece in front of the players. A finished road joins the market graph (better prices, caravans, merit). No road mod: RoadWeaver, RoadArchitect and Countered's are worldgen road generators for a random world (§6) |
| Civ / colony mods | **Skip all of them.** MineColonies (already rejected in the master plan: heavy, colony borders = a second claims system, raids), Villager Recruits (claims and sieges, already rejected), Millénaire 1.21.1 port (worldgen villages, its own economy), Kingdom: Civilization Expansion (ARR, about 900 downloads, a second nations system = never-add). Instead: **Colony-lite** (§6.4): settlements with Politics-and-War infrastructure and improvement slots, buildings as registered boxes (built by construction sites that rise in stages, or player-built and registered), workers (named subordinates or Easy NPCs) producing abstract output on a daily tick, food, happiness, raids without block damage. Every MineColonies feature was audited in `COLONY_LITE.md`; about 30 are borrowed or adapted. Structurize alone is skipped (survival building needs MineColonies); Create's Schematicannon, already in the pack, is the hand-building printer |
| Building helpers | **Add Effortless Building** (LGPL-3.0, NeoForge 1.21.1, survival, uses real blocks), after a check that its placements fire NeoForge place events (claims, domains, merit). Block Runner (MPL-2.0, speed on path blocks) is optional; a KubeJS "road haste" is the fallback. Skip Building Gadgets 2 (needs FE power), Prefab and the worldgen road mods (§6.5) |

---

## 1. What exists today (read before building)

| Piece | Where | What it already gives this design | Marker |
| --- | --- | --- | --- |
| Coins | `economy.toml [coins]`, Lightman's `MasterCoinList.json` | Tensura bronze < silver < gold < stellar, 10:1 steps; amounts are coin tables; 1 gold = 100 bronze | [code] |
| Payment API | `economy/sinks.js` `TtlEcon.charge/pay/canPay/balance/give/note/fee`, `/ttl econ` | Every sink and faucet is counted per ISO week (`ttl.econ.mint`) against the master-plan target (sinks ≥ 80% of faucets). Inventory coins first, then Lightman's wallet | [code] |
| Faucet | `economy/guild.js` | Bounties: about 900 bronze a week for a player who clears the full board. This is the only real faucet today | [code] |
| Sinks | `economy.toml [sinks]`, `nations.toml` | Charter 50 gold, upkeep 1 silver per chunk per week, altar, Skill Core identification, 5% auction fee | [code] |
| Player shops, banks | Lightman's Currency 2.3.0.6 | Trader blocks, ATM "Mana Ledger", auction house; its own coins and villagers are off; Life 1 is quarantined | [code] |
| Lightman's hooks | `lightmanscurrency-1.21-2.3.0.6.jar` | `TradeEvent$PreTradeEvent` (cancel), `$TradeCostEvent` (`setPricePercentage/giveDiscount/hikePrice`), `$PostTradeEvent` (`getPricePaid`, `getTaxesPaid`), posted on `NeoForge.EVENT_BUS` by `TraderData`; trade rules `DemandPricing`, `PriceFluctuation`, `DailyTrades`, `TradeLimit`, `PlayerDiscounts`; `TaxCollectorBlock` + `TaxAPI`; `CommandTraderBlockEntity` | [jar] |
| Reputation | `rep/rep.js` `TtlRep.band/atLeast/shopOpen/guardsHostile/factionAt/renown/addRenown` | Bands Hostile..Exalted per faction; `shopOpen` (with the world mood shift) **exists but no shop calls it yet** | [code] |
| Factions | `factions.toml` | Tempest, Dwargon (mirrors Tensura's own reputation scalar), Blumund, Falmuth, Holy Church, Orc Horde, Lizardmen, Eurazania, hidden Outcasts; domains, thrones | [code] |
| Nations | `nations/nations.js`, `nations.toml` | FTB party + charter; value = Σ renown + chunks + Public Works builds + treasury; ranks hamlet → kingdom; treasury, weekly upkeep, upkeep debuffs (yield/growth), alliances, war flag with 24 h notice | [code] |
| Merit | `economy/merit.js` | Public Works chunks; infrastructure blocks earn merit → reputation + Builder title | [code] |
| World chronicle | `world/chronicle.js` (`TtlChronicle`) | Tide, balance, milestones, moods per faction, conflicts, `rule` (a nation rules a canon faction), phases (Tempest growth), `note()` kinds incl. `raid`, `war_declared`, `radiant` | [code] |
| Events | `events/director.js` (`TtlEvents.register/fire/isActive`), `events.toml` | Scheduled and polled events with Discord/Voice announcements (favor, omen, magicule storm, blood moon, calamity rising) | [code] |
| Roads in the world | `pack/config/ttl/world/roads.json` | 24 designed roads (main: tempest_dwargon, tempest_blumund, dwargon_dwarf_village; trails: blumund_englassia_lubelius, falmuth_road, western_belt_road, eurazania_road, ...), paved by the worldgen feature `ttl:design_road` | [code] |
| Road layer | `life/works.js` (`TtlWorks`) + `life/trade_roads.js` (`TtlTradeRoads`) | A resumable runner that lays a road along a polyline in pieces under chunk tickets: surface mix, slabs on grades, bridges, lanterns; keeps clear of builds | [code] |
| NPCs | `npcs.toml`, `tools/gen_npcs.py`, `economy/guild_npcs.js`, `story/cast.js` | Easy NPC presets with command buttons (ExecAsUser, `ttl` allow-listed); one NPC per spot; **statues**: a mod entity summoned tame (dummy Owner), NoAI, Invulnerable, Silent, persistent, right-click hooked (`ItemEvents.entityInteracted`) | [code] |
| Chest-menu UI | `ttl-portals` `ui/ChoiceMenu.java`, `/ttlmenu <player> <json>` | A vanilla chest screen whose items are buttons (item id, name, colour, lore, count, command run as the player); used by `artifice/workshop.js`, `karma/view.js` | [code] |
| Easy NPC trading | `easy_npc-neoforge-1.21.1-7.19.0.jar` | `TradingType` NONE/BASIC/ADVANCED/CUSTOM, `MaxUses`, `ResetsEveryMin`, per-offer `OfferActions`, `/easy_npc trading open|reset`. Not used as the shop UI (fixed per-entity prices, no per-player gating), but noted | [jar] |
| Radiant, caravans, thrones | `design/architecture/world-state.md` WP-W9/W13/W15/W16 | **Designed, not built** (`quests/radiant.js`, `events/caravan.js`, `world/thrones.js` do not exist). This design reuses their shapes (`dwarven_caravan`, tithe, `caravan_master` NPC) | [code] |
| Never-add | `CLAUDE.md` rule 6, master plan | Epic Fight, Better Combat, Tensura: Predation, a second claims/nations/minimap mod, Mekanism; "No MineColonies" (master plan §9) | [code] |

Gaps found while reading: (1) no shop exists anywhere, so `TtlRep.shopOpen` has no caller; (2) the only faucet is the
guild, so there is nothing to spend on except fees; (3) the designed roads are worldgen only, so no script knows the road
network; (4) `docs/dev/data-schema.md` needs rows for every key below (listed in §8.3).

---

## 2. Rules this design keeps

| # | Rule | Consequence here |
| --- | --- | --- |
| ER1 | **Quests never grant power** (`design/manas-integration.md` §5(d)) | Shops are a **money sink**, not a reward. Power-adjacent goods (spell books, rare scrolls, magisteel) cost a lot, sit behind earned standing (guild rank, faction band, renown) and have per-soul weekly limits. Skills, races, evolutions and uniques are never sold. Tensura magic tomes and grimoires stay off unless the owner says otherwise (§9 #1) |
| ER2 | Sinks ≥ 80% of faucets | Every purchase is `TtlEcon.charge` (a sink). Every payout from a city (wants, city bounties, caravans, tithe) is `TtlEcon.pay` from that city's coffer (a faucet), so a city never pays out more than was spent there. `/ttl econ` gains a "markets" line |
| ER3 | One object per thing | A nation stays an FTB party. A shop is an Easy NPC spot. A road is a works job. A city is a market id keyed to an `anchors.toml` id. No second roster, claims or party system |
| ER4 | Data in TOML, checked by `gen_data.py` | New files: `design/data/shops.toml` (catalogue, shops, Laplace) and `design/data/market.toml` (simulation, events, roads, politics) |
| ER5 | Life 2 only, on the continent | `requireLife2` on every command; markets exist only at continent anchors (`TtlWorld.onContinent`) |
| ER6 | Canon timeframe | Later-era content (Mjöllmile's company, the Western Nations Council, Geld's road corps, Tempest as trade hub) is gated on chronicle milestones and Tempest phases, so it appears when the server's story reaches it |
| ER7 | Discoverability | Guide pages (`guide.toml` set `trade`) and a side chapter 25 "Trade and Roads" (§8.2) explain every system in game |
| ER8 | **Discord = integrations only** (owner 24/11) | Discord gets news, the gazette, war declarations, rumours and notifications. Every action (buy, sell, charter, treaty, vote, assign, intel) is done in Minecraft: NPC buttons, `/ttlmenu` screens and `/ttl` commands. No Discord command changes game state |

---

## 3. Laplace (owner decision (a): the TenSura Guild jar for the entity only)

### 3.1 Canon fit and what is safe to show

| Fact | Source |
| --- | --- |
| Laplace is vice-president of the Moderate Harlequin Alliance, "a mysterious group whose members all wear clown masks"; one of Clayman's allies; Kagali (the former Demon Lord Kazalim) is president | [page] Wikipedia character list |
| Gelmud, the majin behind the Orc Lord plot, is listed under the same alliance section as one of Clayman's minions | [page] Wikipedia character list |
| His mask name is "Wonder Pierrot"; he is a supporting character from the first anime season on | [page] MyAnimeList character 167277 |
| He shows up beside Gelmud in the Orc Lord arc | [page] fan dub review (weak source) **(verify the episode)** |
| The mod's Laplace: entity `tensura_guild:laplace`, a Tensura `OtherworlderEntity` (SmartBrain AI; tame-capable through `TensuraTamableEntity`), category MONSTER; existence data 192,000 magicules, 708,000 aura; skills `tensura:falsifier`, `seer`, `diamond_path`, `magic_bullet`, `roaring_lion_punch` and resistances; a blue boss bar when he fights; neutral (`InvalidateNeutralAttackTarget`, remembers attackers); NBT flag `SpawnerDormant` = NoAI; texture `textures/entity/otherworlder/laplace.png` | [jar] |

**Our role for him (ours):** a masked travelling "jester-merchant" who turns up at road stops and markets on the fringes,
sells what the guild will not and vanishes. He is the **dark-lane intelligence broker** of SOCIETY_RESEARCH I1: the same
report menu as Fuze (the light lane, Blumund guild), but he offers the "covert" safety level, is the only broker who can
turn up a **secret treaty** (I3) on a good roll, and sells "scheme" errands that feed I5. Fuze is always at his desk;
Laplace is rare, mobile and cheaper on covert reports. That matches "active in the shadows" without spoiling anything:

- He calls himself only "Laplace, a humble travelling jester". He never names the Harlequin Alliance, Clayman or Kagali, and
  never fights.
- His rumours may hint at canon pre-ep. 10 facts: a masked majin naming monsters in the forest (Gelmud), the orc famine in
  the east, Falmuth's merchants eyeing the forest.
- He never stops inside Tempest, Dwargon, Lubelius or the Church's chapels (canon: he later infiltrates Lubelius; keep that
  for a later era).
- After the Orc Lord act (`ttl.world.act3` or the `horde` milestone) his talk shifts to lines like "A pity about a certain
  gentleman with a mask. Business is business." Lines live in `story.toml [[npc]] id = "laplace"`.
- Dealing with him is shady. Each purchase gives Outcast +1 and, once a week, Holy Church -1 (knobs). It is a small politics
  hook and fits his later canon.

### 3.2 The jar: what it brings and how each part is switched off

All override paths below go in `pack/kubejs/data/...`, which KubeJS loads as a datapack, so no jar edits are needed. Every
file and the class behind it was read in the jar [jar].

| # | Part of the mod | Risk to us | Switch-off | File(s) |
| --- | --- | --- | --- | --- |
| L1 | Laplace natural spawn in `tensura:ancient_forest` (weight 5) | a second, killable, boss-bar Laplace in the wild | NeoForge "none" biome modifier | `pack/kubejs/data/tensura_guild/neoforge/biome_modifier/laplace_spawn.json` = `{"type": "neoforge:none"}` |
| L2 | Adventurer Guild structure (random_spread 200/50, plains/forest/savanna) holding Yuuki's spawner block | only new chunks; the own world has vanilla terrain beyond the sea ring | empty biome tag, plus a structure set that can never place | `pack/kubejs/data/forge/tags/worldgen/biome/has_structure/adventurer_guild.json` = `{"replace": true, "values": []}`; belt and braces: `pack/kubejs/data/tensura_guild/worldgen/structure_set/adventurer_guild.json` with `"placement": {"type": "minecraft:random_spread", "spacing": 4096, "separation": 2048, "salt": 62917241}` |
| L3 | Yuuki (boss bar, `creator`/`anti_skill`/`greed`, Laplace assists him, Tensura mobs aggro him) | ep. 20+ spoilers, a boss fight | no Yuuki entity may exist | `pack/kubejs/server_scripts/ttl/compat/tensura_guild.js`: `EntityEvents.spawned('tensura_guild:yuuki_kagurazaka', e => e.cancel())` plus a log line `[ttl] tensura_guild: Yuuki refused at x y z` **(verify that `spawned` is cancellable in KubeJS 2101; fallback `e.entity.discard()` one tick later)** |
| L4 | Guild board, reputation shop, squads, guild tab | reachable **only** from Yuuki's dialogue (no block, no command opens them) | unreachable once L3 holds; config also stops the board from filling | `pack/config/tensura_guild-common.toml` **(verify the file name on the first boot)**: `commissionAutoUpdateTicks = 0`, `commissionBoardMaxTasks = 0`, `commissionTimeLimitTicks = 0`, `shopRefreshDays = 3650`, `dwarfTasksForGuildMap = <max of its range>` |
| L5 | **Dwarf commissions** on Tensura's own `DwarfEntity` (47 tasks, client markers above dwarves, a "Free Guild Map" reward) | would hijack the dwarves of Dwargon | each task skipped by `"required_mod"` naming a mod that does not exist (the loader's `isRequiredModLoaded`) | 47 files `pack/kubejs/data/tensura_guild/dwarf_tasks/<same name>.json` = `{"required_mod": "ttl_never_loaded"}`, **generated** by a new `tools/gen_guild_overrides.py` from the jar's file list (no hand edits, re-run on a jar update). **(verify that a dwarf with no tasks keeps Tensura's own right-click/trade)** |
| L6 | Guild tasks (128) and shop entries (121) | unreachable (L4), so no override is needed | optional: the same generator with `--all` writes `required_mod` overrides for them too | only if L4 fails the boot test |
| L7 | Advancements `free_guild`, `guild_rookie`, `craftsmans_request`, `false_alliance` ("treats it all as a game board") | spoiler text in the advancement screen | replace each with a hidden, never-granted advancement | 4 files `pack/kubejs/data/tensura_guild/advancement/<id>.json` = `{"criteria": {"never": {"trigger": "minecraft:impossible"}}}` (no `display`, so not shown) |
| L8 | Gamerule `showTensuraGuildPrefix` (guild prefix on names) | members only, and there are none | set it off anyway | one line in `life/gamerules.js`: `gamerule showTensuraGuildPrefix false` |
| L9 | Items: `laplace_spawn_egg`, `yuuki_kagurazaka_spawn_egg`, `yuuki_kagurazaka_spawner`, `guild_task`, `adventurer_guild_map` | creative/JEI only, no recipes | hide them | client script `pack/kubejs/client_scripts/ttl/hide_guild_items.js` (RecipeViewerEvents remove-completely) + `mortal_banned.toml`-style ban list on use (`ttl:` tag `ttl:guild_mod_items`) |
| L10 | L2 Hostility traits on a MONSTER-category entity | a statue with random traits | blacklist | add `"tensura_guild:laplace"` and `"tensura_guild:yuuki_kagurazaka"` to `pack/kubejs/data/l2hostility/tags/entity_type/blacklist.json` (exists [code]) |
| L11 | FTB Quests task types `tensura_guild:*` | none unless used | never used in `design/quests` (`gen_quests.py` check: unknown task types fail) | `tools/gen_quests.py` deny list |
| L12 | `GuildCharacterResetEvents` (reset scroll wipes guild data) | no data exists | none | — |

**Packwiz and the licence.** The jar is All Rights Reserved and the CF page states no licence [jar][page]. We **link**,
never copy: `packwiz cf add --addon-id 1595198 --file-id 8594606` writes `pack/mods/tensura-guild.pw.toml` with
`mode = "metadata:curseforge"`, `side = "both"` (the client needs the entity renderer), and a `CREDITS.md` row. CurseForge's
`allowModDistribution` flag **could not be read** here: the cfwidget API does not expose it, and CurseForge's own API answered
403 without a key [page].

- **Check 1 (owner's PC, 1 minute):** run the `packwiz cf add` line above. When third-party distribution is off, packwiz says
  so at add time.
- **If it is allowed:** nothing more. The itzg server image and Prism's packwiz installer fetch it like every other CF mod.
- **If it is not allowed:** packwiz-installer cannot download it. Players get a manual-download prompt in Prism, and the
  server needs the jar copied into its mods volume by hand (packwiz-installer leaves files it did not install alone). Then
  (a) add a "manual download" note to `TESTERS.md` and `docs/server.md` with the CF link, or (b) ask the author (AblazeAQZL,
  CF comments) for permission. Never rehost the jar (ARR). Choosing between (a) and (b) is §9 #2.

### 3.3 Placing and running Laplace ourselves (`TtlLaplace`)

New file `pack/kubejs/server_scripts/ttl/market/laplace.js` (priority 60, after `story/cast.js`):

| Step | What | Reuses |
| --- | --- | --- |
| Visit schedule | A director event `laplace_visit` (`TtlEvents.register({id, poll})`): at most one visit at a time; the next visit starts `interval_hours` (36-60, jittered) after the last one ended, and only while a Life 2 soul is online | `events/director.js` |
| Pick a stop | Weighted pick from `[[laplace.stop]]` (anchor id + offset, weight, `min_milestone`), never the last 2 stops, never inside a domain square, a safe square or an enemy camp zone | `anchors.toml`, `TtlDomains`, `enemies_check.py` rules |
| Spawn | While the visit is active and the stop's chunk is loaded and no entity with tag `ttl.laplace` exists: `TtlCast.spawnStatue(server, spot, kind, pos)` with `kind.statue = "tensura_guild:laplace"`, name "Laplace" (#C77DFF), tags `ttl.npc`, `ttl.laplace`, `ttl.shop.laplace`. Statue NBT = `NoAI:1b, Invulnerable:1b, Silent:1b, PersistenceRequired:1b, Owner:[I;0,0,0,1]` (the dummy owner makes him tame, so Tensura's naming and taming menus do not take him **(verify)**), plus `SpawnerDormant:1b` (the mod's own NoAI flag [jar]) | `story/cast.js` STATUE_NBT, `world/npc_protect.js` (an invulnerable tagged NPC takes no damage) |
| Right-click | `story/cast.js` `ItemEvents.entityInteracted` gets one reserved, guarded line: an entity tagged `ttl.shop.<id>` opens `TtlShop.open(server, player, '<id>')` instead of talk. Sneak bypass for staff stays | cast.js |
| Duration and exit | `visit_minutes` (180 real minutes) or `max_customers` (6 souls) reached, whichever comes first; then smoke particles + `/kill @e[tag=ttl.laplace]` (works on invulnerable entities, decisions 20/11) | — |
| Rumour of his arrival | 10 min after the start, one vague line to `#rumours` (SOCIETY I2; `#story` until that channel exists) and the Voice of the World to Life 2 souls in the region: "Travellers speak of a masked jester near the Blumund road." Region name only, never coordinates. Ambient adventurers at guild halls get a speech-bubble line while he is out | `TtlDiscord.post`, `sidequests/adventurers.js` lines |
| Stock | Rolled once per visit from `[laplace.goods]` (§4.6), limited counts, one of each rare per soul per visit | `TtlShop` stock |
| Shady job | One per visit: a deliver job ("carry this sealed case to Seam Market Court without opening it") through `TtlSide.start`, with a grey route in `roads.toml` (`laplace.errand`, chaos +1); success pays from his "purse" (a faucet with a small cap) | `sidequests/side.js`, `roads/roads.js` |

Stops (first list, from `world/build/LOCATIONS.md` and `anchors.toml` ids; the stop check tool validates the surface):

| Stop | Anchor / place | Why |
| --- | --- | --- |
| `blumund_road_camp` | `blumund_road` (-1340, -520) | the trade road into Jura |
| `wayfarers_rim` | `wayfarers_camp` (15, -985) | the Life 2 arrival road |
| `old_well` | `old_well` (-1000, -340) | lonely roadside |
| `englassia_post` | `englassia_road` (-2650, -520) | west road |
| `ballachia_exchange` | `ballachia` (-2455, -460) | "a former exchange" (decisions row 137) |
| `caravan_yard` | Caravan Parley Yard (-3347, -609) | caravans |
| `dwarf_village` | `dwarf_village` (1000, -1030) | outside Dwargon's domain |
| `seam_market` | Seam Market Court, Jistav (3129, -925) | Clayman's land; weight ×2 after the Orc Lord act |
| `sainte_malukshure` | `sainte_malukshure` (-2427, 1651) | harbour |
| `hunters_camp` | hunters' camp, Jura (346, 150) | forest fringe |

### 3.4 Verify in game (`tests/ingame/laplace.rcon`)

```
ttlbot spawn TtlBotLaplace
ttl guild test TtlBotLaplace life2
ttl laplace expect natural 0                         # no tensura_guild:laplace without tag ttl.laplace in loaded chunks
summon tensura_guild:yuuki_kagurazaka ~ ~ ~          # (at a forceloaded spot)
@sleep 1
ttl laplace expect yuuki 0                           # L3: refused, log "[ttl] tensura_guild: Yuuki refused"
ttl laplace visit blumund_road_camp                  # op: start a visit now
@sleep 5
ttl laplace expect at blumund_road_camp
ttl laplace expect entity ok                         # type, NoAI, Invulnerable, tame dummy owner, tags, on solid ground
ttl shop expect TtlBotLaplace open laplace yes       # within 8 blocks after a tp
ttl econ give TtlBotLaplace 500                      # test hook (bronze)
ttl shop expect TtlBotLaplace price laplace:rumour_market 50   # 50 bronze with shops.toml defaults (§4.6)
ttl shop buy TtlBotLaplace laplace rumour_market
ttl econ expect TtlBotLaplace sink 50
ttl rep expect TtlBotLaplace outcast value 1
ttl laplace end
ttl laplace expect entity none
ttlbot remove TtlBotLaplace
```

The price line pins the test to the `shops.toml` default: change both together, the same pattern as
`ttl econ expect ... fee_<name>`. The bot needs Neutral standing (no band discount) and no active market event. Manual checks for staff (once, client side): right-click a Tensura
dwarf in Dwargon (no commission marker, Tensura's own screen), the creative tab shows no guild items, the advancement screen
shows no guild tab.

---

## 4. Shops and store NPCs (`TtlShop`)

### 4.1 How a shop works

1. **The NPC.** A new `[[kind]]` field in `npcs.toml`: `shop = "<shop id>"`. `gen_npcs.py` writes the preset with a dialog
   (shop greeting) and buttons "Browse wares" → `/ttl shop open <id>`, "Sell to the city" → `/ttl shop wants <id>` (only for
   shops with `buys = true`), "Leave". Same ExecAsUser pattern as the guild NPCs [code]. Spots as usual (`[[spot]]`, build
   anchors, `gen_npcs.py --spots`).
2. **The screen.** `TtlShop.open` builds a `/ttlmenu` chest screen [code]:

   | Row | Content |
   | --- | --- |
   | 1 | header: market sign (prosperity band "Thriving / Steady / Struggling / Desperate"), your standing (faction band, guild rank), active event (e.g. "Famine: food +50%") |
   | 2-5 | up to 36 goods: real item icon, name (e.g. "Scroll: Firebolt (Lv 3)"), lore = price, stock left today, your weekly limit, the reason if locked ("Needs guild rank B · Dwargon Friendly") in grey |
   | 6 | « page » · Rumours (where sold) · Sell to the city · Close |

   A click runs `/ttl shop buy <shop> <good>` as the player. That command **re-checks everything server-side**: Life 2, within
   `reach` (8) blocks of an entity tagged `ttl.shop.<id>`, the gates, stock, limits and `TtlEcon.canPay`. Then
   `TtlEcon.charge(server, player, price, 'shop:<market>:<good>')`, then the item is given (`player.give(Item.of(id, components))`;
   a full inventory drops at the feet), then the menu reopens with fresh numbers. Chat commands cannot buy remotely.
3. **Payment = sink.** The money leaves circulation. A share `coffer_pct` (40%, knob) is booked into the market's coffer (§5.4).
   The coffer is not circulating money, so the whole purchase still counts as a sink until the coffer pays something out.

### 4.2 Price (one formula, every factor a knob)

```
price = base(good)
      × spec(market, category)        speciality 0.8 · import 1.3 · otherwise 1.0
      × prosperity(market)            1 + 0.4 × (100 − P) / 100           (P 50 → 1.2 · P 100 → 1.0 · P 150 → 0.8)
      × demand(market, good)          1 + 0.02 × bought today (cap 1.5), halves every Market Day
      × band(player, faction)         Unfriendly 1.20 · Neutral 1.00 · Friendly 0.95 · Honored 0.90 · Exalted 0.85 (Hostile = refused, shopOpen)
      × tariff(player, market)        §5.6: diplomacy, nation relations, Church, Dwargon neutrality
      × event(market, category)       famine food 1.5 · war arms 1.25 · fair all 0.85 · ...
clamped to [0.5, 3.0] × base, rounded to whole bronze, shown in coins ("2 silver 4 bronze")
```

The world mood (`TtlChronicle.mood`) already shifts the band for `shopOpen` [code], and the price uses the same shifted
band, so a dark tide makes Tempest's shops dearer for everyone.

### 4.3 Gates (fair, earned, never quest rewards)

| Tier | Typical goods | Gate (all knobs per good, these are the defaults) | Limit |
| --- | --- | --- | --- |
| 1 | food, torches, rope (lead), low potions, leather/iron gear, common ink, maps | Life 2, shop open (not Hostile) | market stock |
| 2 | silver weapons, uncommon ink and scrolls, copper spell book, low magic crystals, schematics | guild rank D **or** faction Friendly | stock |
| 3 | full potion, iron/gold spell books, rare ink, rare scrolls, magisteel, mithril gear, medium crystals | guild rank B **and** faction Friendly **and** market P ≥ 100 | 2 per soul per week |
| 4 | diamond/ice/druidic spell books, epic scrolls, affinity rings, high crystals, holy armaments (Lubelius) | guild rank A **and** faction Honored **and** renown ≥ `t4_renown` (150) **and** P ≥ 110 | 1 per soul per week, per good |

Guild rank comes from `ttl.guild.<rank>` stages [code]. A nation rank gate (`nation_rank = "town"`) is available for bulk
"charter goods" (lanterns by the stack, road stone) sold to nations.

### 4.4 Markets, specialities and shopkeepers

Markets are keyed to `anchors.toml` ids [code]. NPCs are generic looks (`tools/npc_looks.py`); no canon character is
rebuilt (rule R1).

| Market (anchor) | Faction | Specialities (×0.8) | Imports (×1.3) | Shopkeepers (Easy NPC kinds) | Opens |
| --- | --- | --- | --- | --- | --- |
| Blumund (`blumund`) | blumund | provisions, adventurer gear, maps | magic, smithing | General store, Guild quartermaster (in the guild hall: rank-locked adventurer kits) | at launch |
| Dwargon / Dwargo (`dwargo`) | dwargon | smithing, schematics, crystals | food | Weaponsmith, Armourer, Crystal cutter (+ Tensura's own dwarf trades stay) | at launch |
| Dwarf village (`dwarf_village`) | dwargon | tools, ore | magic | Road chandler | at launch |
| Englassia (`englassia`) | (none: Free Guild HQ) | magic (Iron's ink, books, scrolls), potions | smithing | Academy bookseller, Apothecary | at launch |
| Ballachia (`ballachia`) | (Englassia) | coin exchange, pawn | — | Exchanger (buys wants at the best rate) | at launch |
| Marris (`marris`) | falmuth | arms, horse gear | magic | Armory clerk | at launch (refuses monster races: Falmuth seed) |
| Siltrosso (`siltrosso`) | falmuth | fish, salt | — | Fishmonger | EP7 |
| Holy City Lubelius (`lubelius`) | holy_church | grain (wheat, bread), holy goods (holy scrolls/runes, `silver_apple`; tier 4 `holy_armaments_*`) | dark goods (never sold) | Church almoner, Granary clerk | EP7 (refuses Church Sense > 0 and monster races at Unfriendly) |
| Elmine, Sarion (`elmine`) | (Sarion, no faction yet) | high magic: nature/ice/lightning scrolls, druidic book, affinity rings, elixirs | food, arms | Elven spellwright | EP7, tier 3+ heavy |
| Sainte-Malukshure (`sainte_malukshure`) | (Fulbrosia) | sea goods, **imports**: two rotating slots of any connected market's specialities at ×1.1 | — | Harbour factor | EP7 |
| Laura (`laura`) | eurazania | monster leather, meat, carapaces | magic | Beast-hide trader | EP7 |
| Seam Market Court, Jistav | outcast (hidden) | black market: dark-route goods, no questions | — | Fence (opens at Outcast ≥ Friendly; Church -1 per purchase) | EP7 |
| Coleus caravan post (`coleus`) | — | caravan supplies | — | Caravan master (§5.5) | EP4 |
| Tempest (`tempest`) | tempest | recovery potions (`low_potion`, `full_potion`: Tempest's Hipokute potions **(memory)**), clothes (Shuna) | — | Village: Kaijin's forge (repairs) · town: market stalls · city: trade hub with imports and the lowest tariffs | Tempest phases (§7) |

The goods are real ids read from the jars [jar]. Tensura: `bronze/silver/gold_coin`, `low/high/full_potion`,
`low/medium/high_arcane_potion`, `low/medium/high_quality_magic_crystal`, `magic_ore_shard`, `silver_*`/`mithril_*`/`low_magisteel_*`
gear, `*_gear_schematic`, `kunai`, `hipokute_seeds`, `silver_apple`, `holy_armaments_*`, `magic_bottle_of_water`.
Iron's: `common/uncommon/rare/epic/legendary_ink`, `copper/iron/gold/diamond/ice/druidic_spell_book`, `scroll` (+ spell
component), `arcane_essence`, `*_rune`, `affinity_ring_*`, `mana_ring`, `*_elixir`, `greater_healing_potion`.
Vanilla: bread, cooked meats, torches, leads, maps, compasses, leather and iron armour, shields, arrows.
`gen_data.py` checks every id against a new item list dumped by `/dump-ids` (rule 4; the current `design/dumps/registry.json`
has no `items` section, so run the dump with items first).

Scrolls: `irons_spellbooks:scroll` carries its spell in a data component. The exact component shape
(`irons_spellbooks:spell_container`?) is **(verify)**: hold a scroll and run `/data get entity @s SelectedItem` once on the
local server, then `shops.toml` stores `spell = "irons_spellbooks:firebolt"`, `level = 3` and `TtlShop` builds the component.

### 4.5 First price table (first guesses, tune from `/ttl econ`)

The anchor is about 900 bronze a week from a full guild board.

| Good | Base (bronze) | Tier | | Good | Base | Tier |
| --- | --- | --- | --- | --- | --- | --- |
| bread ×4 | 4 | 1 | | silver sword | 120 | 2 |
| cooked meat ×4 | 6 | 1 | | mithril sword | 900 | 3 |
| torches ×16 | 3 | 1 | | iron gear schematic | 100 | 2 |
| low potion | 20 | 1 | | mithril gear schematic | 800 | 3 |
| high potion | 80 | 2 | | low quality magic crystal | 30 | 2 |
| full potion | 300 | 3 | | medium quality magic crystal | 150 | 3 |
| common ink | 10 | 1 | | high quality magic crystal | 600 | 4 |
| uncommon ink | 40 | 2 | | copper spell book | 200 | 2 |
| rare ink | 150 | 3 | | iron spell book | 600 | 3 |
| scroll, common Lv 1-2 | 50 | 1 | | gold spell book | 1,500 | 3 |
| scroll, uncommon | 150 | 2 | | diamond spell book | 4,000 | 4 |
| scroll, rare | 500 | 3 | | affinity ring | 1,200 | 4 |
| scroll, epic (Sarion, Laplace) | 1,500 | 4 | | holy armaments piece (Lubelius) | 2,500 | 4 |

### 4.6 Laplace's goods (`[laplace.goods]`, rolled per visit)

| Slot | Content | Price | Notes |
| --- | --- | --- | --- |
| **Intel report** (SOCIETY I1, dark lane) | one report per soul per day about another nation: treasury band, debt stage, last muster, treaties (secret ones only on a good roll, I3), members' days since last seen; safety cheap / normal / covert sets price and the chance the target is told "someone bought intelligence on you" | 40 / 80 / 150 | the same `TtlIntel.report` as Fuze's (§5.10); covert is only sold by Laplace |
| Rumour: the wild | where a wild boss roams this week (region name, from `bosses/wild.js`) | 30 | **(ours)** info as a sink |
| Rumour: hidden places | the rumour and clue of the nearest adventure site the soul has not discovered (`ttl.quest.side.seen.*` missing; text from `world/build/receipts/adv_*.json` `rumor`/`clue`) | 20 | reuses the site data |
| Rumour: markets | the market with the highest want price at the next Market Day | 50 | trade-route tip |
| Rumour: the road ahead | the next scheduled event (director `scheduled`) in vague words | 40 | — |
| 3 rare goods | from a pool: elemental shards (`earth/fire/water/wind/space_elemental_shard`), medium/high crystals, `rare_ink`/`epic_ink`, an upgrade orb, one epic scroll | ×1.5 the market base | tier gates still apply; 1 per soul per visit |
| Shady errand | one deliver job (§3.3); once the Outcast board exists, a "scheme" job of SOCIETY I5 instead | free to take | grey route |

---

## 5. The living economy and politics (`TtlMarket`)

### 5.1 State

Server `persistentData ttl.market` (JSON, `v`, `day`) holds per market: `p` (prosperity 0-200), `coffer` (bronze), `sold`
(bronze spent today and this week), `demand {good: n}`, `stock {good: n}`, `wants [...]`, `events [...]`, `links [...]`
(road-connected markets), `ruler` (mirror of `TtlChronicle.rule`). Player `persistentData ttl.shop` holds weekly per-good
counts (limits). Everything is recomputed on **Market Day** (daily, `market_day_utc_hour = 6`, a director event, so
`ttl events fire market_day` works in tests).

### 5.2 Prosperity (P): what moves it

P drifts back toward its `base` (per market, 100 by default) by `revert_pct` (10%) a day. On each Market Day it then moves by:

| Driver | Δ P per Market Day (knob) | Read from |
| --- | --- | --- |
| Trade: bronze spent in its shops yesterday | `+ trade_k × ln(1 + spent / 100)` (trade_k 3) | `TtlShop` sales |
| Player shops inside the market's domain or a nation market's claims | `+ ln(1 + volume / 200)` | Lightman's `PostTradeEvent.getPricePaid` via NativeEvents (§5.7) |
| Safety: guild kills in the faction's region, enemy-camp kills nearby | `+ 0.5` per 10 kills (cap +5) | `guild.js` region kills, `world/enemies.js` |
| Public Works merit placed in the region | `+ 1` per 100 merit (cap +4) | `merit.js place()` |
| Road links | target `base` raised by `link_bonus × connectivity` (§6.1), up to +30 | the market graph |
| Caravans | arrived +4 each, raided −6 each | `market/caravan.js` |
| Wants filled | `+ 1` per want filled | `TtlShop` sell |
| Raid sacked / rebuilding (`TtlChronicle.active('rebuilding')`) | −10 once, P capped at 80 while active | chronicle |
| War: an active war whose claims lie in the region | −2 a day | `TtlNations.atWar`, claims |
| Canon conflict open on the faction (`TtlChronicle.conflict`) | −1 a day | chronicle |
| Events (§5.8) | per event | director |
| Ruled by a nation in upkeep debuff (Neglect / Unrest) | −2 / −4 a day | `nations.js debuffStage` |

**Bands:** Desperate < 50, Struggling < 85, Steady < 115, Thriving < 150, Golden ≥ 150. A band shows on the shop header,
`/ttl market`, BlueMap markers and the weekly report. Golden markets give `+5` to the nation value of their ruler (§5.6).

### 5.3 Stock and demand

- Daily stock per good = `base_stock × (0.5 + P / 200)`, rounded. Tier 3-4 goods appear only from their P threshold. Sold-out
  goods show "Sold out until Market Day".
- Demand: each unit bought raises that good's price by 2% for the day (cap ×1.5). This is the supply/demand feel without a full
  order book. Players' own Lightman shops are the real market and can undercut NPC prices, so NPC prices act as a ceiling.

### 5.4 City coffers, wants and city bounties (the closed loop)

| Flow | Rule | Economy counter |
| --- | --- | --- |
| Into the coffer | `coffer_pct` (40%) of every shop purchase at the market | still a sink (out of circulation) |
| **Wants** (sell to the city) | each Market Day the market posts `wants_per_day` (3) items it lacks (from its `imports` and the active events: grain in a famine, iron for Dwargon in war), each with a price (`base × want_mult`, 1.2 to 2.0 in shortages) and a daily cap. Players hand them in at a shopkeeper ("Sell to the city") | faucet, paid from the coffer, **never more than the coffer holds** |
| **City bounties** | a market below Steady posts 1-2 region-locked kill or clear bounties on the Free Guild board (`giver = "desk"`, `region = <faction>`, `funded_by = <market>`), paid from its coffer | faucet from the coffer |
| Caravan pay | §5.5 | faucet from the coffer |
| Tithe | §5.6: `tithe_pct` of the market's purchases to the ruling nation's treasury | faucet (a transfer to a treasury) |
| Overflow | a coffer above `coffer_cap` (50 gold) burns the excess | stays a sink |

The result: whatever players spend in a city can only come back through work done for that city. The 80% target becomes
structural. `/ttl econ` shows a new "markets" line (coffers in, payouts out).

### 5.5 Trade routes and caravans

| Kind | How it works | Hooks |
| --- | --- | --- |
| **Haul contract** (player) | At a market shopkeeper: "Haul goods to <market B>". The player buys a sealed **trade crate** (KubeJS item `ttl:trade_crate`, NBT = origin, destination, value) at market A for the crate price and delivers it to B within the time limit. Pays `value × (1 + margin)`, with margin 15% + 10% when A and B are road-linked + 15% when B has a matching want. Faster on roads (the time limit is set by road distance) | `TtlSide` deliver mechanics; the crate price is a sink at A, the pay a faucet from B's coffer; P +1 at both |
| **NPC caravan** (event) | `caravan` director event between two **road-linked** markets: an Easy NPC caravan master + 2 guards + a pack animal walk the road polyline (spawned in pieces only near souls, like enemy camps); 45-60 min. Generalises `dwarven_caravan` of world-state §6.1 | escort = radiant escort kind (or `TtlSide` escort until W15 exists); arrival: P +4 at both, restock specialities at the destination, escorts paid from the coffer; raid: the dark route (`roads.toml caravan.raid`: chaos +3, faction −20 with the caravan's owner, Orc Horde/Outcast +10), P −6, the raiders get loot from the cargo table, guards fight back |
| **Caravan stops at nation markets** | a nation market (§6.4) linked by road gets caravan visits; each paid **trade dues** (`dues`) into the treasury | faucet capped per week |

### 5.6 Taxes, tariffs and tithes (politics with teeth)

| Lever | Who sets it | Effect | Data / code |
| --- | --- | --- | --- |
| **Tariff** at canon markets | rules from data | `tariff = faction.base_tariff (0.05) × relation`; relation: allied home faction 0, Friendly+ 0.5, neutral 1, Unfriendly 2, nation at war with the faction's ruler: refused | `market.toml [politics.tariff]` |
| **Dwargon neutrality** (canon: Dwargon is neutral and trades with all **(memory)**) | fixed | Dwargon markets: tariff always base (no diplomacy modifiers), never embargoed, war does not lower their P; but Hostile rep is still refused (Tensura's own −50) | `[politics.neutral] factions = ["dwargon"]` |
| **Church** | fixed | Lubelius and Church chapels: monster races pay ×1.5 tariff below Friendly; souls with Church's Sense > 0 are refused; a weekly "holy tithe" of 5% on purchases in western markets (Blumund, Englassia, Marris, Lubelius) while the tide is light (sink) | `[politics.church]`, `TtlNecro` Sense |
| **Tithe** of a ruled canon market | the ruling nation (WP-W16 `rule`) | `tithe_pct` (10%) of the market's purchases to the ruler's treasury on Market Day; a vassal's shops give its members −10% | `TtlChronicle.rule`; enabled only once thrones exist (knob `tithe.requires_thrones = true`) |
| **Nation tax** on player shops | nation owner | Lightman's **Tax Collector** block may be placed only by a nation owner inside the nation's claims (KubeJS place check). Its rate is capped by `max_tax_pct` (10%); the owner empties it into the treasury (`/ttl nation deposit`) | `TaxCollectorBlock` [jar] **(verify rate config and radius)** |
| **Embargo** | automatic | members of a nation at **active** war with another nation are refused at that nation's markets and stalls; allies trade tariff-free at each other's markets | `TtlNations.atWar/allied` |
| **Favoured trade** with an NPC faction | automatic | a nation whose owner is Honored with its home faction gets tariff 0 there for all members (named so it is not confused with the nation-to-nation trade pact of SOCIETY E1, §5.10) | `nations.toml` home faction (decided 18/11) |
| **War demand** | automatic | while any war is active: arms and potions ×1.25 at all markets; arms wants appear; war declaration gets a fee (`[sinks] war_declare = {gold = 10}`, master plan §9 lists it) | `nations.js declareWar` |
| **Council trade sanctions** | the monthly Walpurgis council (SOCIETY P3) | a new P3 motion type `trade_sanction <nation>`: ×1.5 tariff at every canon market for its members for 2 weeks. Later era (milestone `council_formed`, knob): the Western Nations Council of the human kingdoms adds an automatic motion against the nation with the most dark deeds in the chronicle that month, applied at Blumund/Englassia/Marris/Lubelius only | `TtlCouncil` (P3), `TtlChronicle.count` |
| **Treaty effects on trade** | nation owners (SOCIETY P1) | `trade` treaty: §5.10; `tribute`: the weekly coins move treasury to treasury (a transfer, not a faucet); `vassal`: the vassal's members get the overlord's favoured-trade tariff; a broken treaty ("oathbreaker") is one mood band worse at every canon market for 14 days | `TtlNations` treaties |

Nation value gains a commerce term: `value += Σ nation-market P/10 + golden ruled markets × 5`, and upkeep falls with
prosperity: `upkeep × (1 − 0.2 × (P − 100) / 100)` for the nation market's chunks (both knobs in `nations.toml [value]` and
`[market]`).

### 5.7 Lightman's Currency hooks (NativeEvents, the established pattern of `compat/tombstone_bosses.js`)

| Event [jar] | Use |
| --- | --- |
| `TradeEvent$PostTradeEvent` | `getPricePaid` + the trader's position → trade volume for the market/nation whose ground it is (P, commerce); `getTaxesPaid` → counters |
| `TradeEvent$PreTradeEvent` | embargo: `addDenial` when the buyer is at war with the land's nation |
| `TradeEvent$TradeCostEvent` | not used on player shops (players set their own prices). Kept for Life-2-only **stall traders** we place in canon market squares (§6.4): `setPricePercentage` with the market's P |

All three are **(verify)**: that KubeJS 2101 `NativeEvents.onEvent` reaches these classes, and that the player context is
readable (`getPlayerReference`).

### 5.8 Events (director-registered, all in `market.toml [[event]]`)

| Event | Trigger | Effect | Canon fit |
| --- | --- | --- | --- |
| `famine` | Orc Horde march (WP-W14) active, or a Market Day roll on markets below Struggling | food ×1.5 in Jura, Blumund and the Lizardmen marsh; grain wants ×2 (Lubelius grain sells), P −2 a day; ends when 20 grain wants are filled or after 3 days | the Orc Lord's famine **(memory)** |
| `monster_wave` | `calamity_rising` or `blood_moon` active | the region's market P −3, a city bounty is posted | — |
| `market_fair` | monthly, the most-linked Thriving market | all prices ×0.85, Laplace's next visit is weighted there, `#story` post | (ours) |
| `harvest` | Enhanced Celestials harvest moon | food ×0.8, grain wants off | — |
| `embargo_church` | dark tide | Church markets refuse dark souls, Church tariff ×2 for monster races | Church vs monsters |
| `war_footing` | any active war | §5.6 war demand | — |
| `caravan` | §5.5 | — | — |
| `laplace_visit` | §3.3 | — | — |

### 5.9 Making it felt ("cool as fuck" layer)

- **Market section of the Sunday gazette** (SOCIETY E2, posted in `#world-news`): the top 3 and bottom 3 markets with
  bands and arrows, the biggest want, caravans arrived and raided, the richest nation market, trade-pact income, council
  sanctions. One generated block per week from the state; no AI. `TtlMarket.gazetteLines(server)` hands the lines to the
  gazette writer, so there is one weekly post, not two.
- **Rumour mill** (SOCIETY I2, `#rumours`): `TtlChronicle.view` gains the market bands, so a Desperate market, a raided
  caravan or a famine becomes a vague, true rumour ("Bread is dear in Blumund this week"). Laplace sightings are posted
  there too (§3.3), not in `#story`.
- **BlueMap**: a market marker per city with its band colour, road charters drawn as lines (with WP-W10 or our own marker set).
- **Shop chatter**: shopkeeper greetings vary by band ("Business is booming since the new road!" / "Nothing on the shelves.
  The orcs took the grain carts."), from `story.toml` lines keyed on P and the active events.
- **Voice of the World** on a market's first Golden day: "The markets of <city> overflow."
- **`/ttl market`**: a price index, the bands, your best route (from the rumour data), wants.

### 5.10 The economic side of the society layer (SOCIETY_RESEARCH hand-overs)

| SOCIETY id | Economic rule here | Sink/faucet safety | Code |
| --- | --- | --- | --- |
| **E1 trade pact** (a P1 treaty type) | allowed only between two nations whose **nation markets** (§6.3) are road-linked in the market graph (§6.1). Weekly income to each treasury = `pact_k × ln(1 + volume)`, where volume = bronze traded at the *other* nation's market by your members plus haul contracts run between the two. Tariff 0 between them. Ends during a war between them; a covert "disrupt trade" (I4) zeroes it for a week | paid from the two nation-market coffers (§5.4), capped by `pact_cap` per week, so it is recycled money, not new money | `market/politics.js` + the P1 ledger in `nations.js` |
| **E3 festival** | the host nation pays a treasury fee (sink, `festival_fee` 10 gold); for the hour its nation market runs `market_fair` (stalls ×0.85 via the stall traders' `TradeCostEvent`), every visitor from another nation counts as trade volume (P +), Laplace's next visit is weighted to it; the tournament winner's prize comes from the host's fee (a transfer) | fee ≥ prize by rule | `events/director.js`, `market/market.js` |
| **I1 intel broker** | Fuze (Blumund, light lane: cheap and normal) and Laplace (dark lane, adds covert, §4.6) sell `TtlIntel.report` as a shop service good (`kind = "intel"` in `shops.toml`); one per soul per day across both brokers | sink | `market/shop.js` service goods + SOCIETY's `TtlIntel` |
| **I2 rumour mill** | reads market bands, caravans, famine (§5.9) | — | `TtlChronicle.view` |
| **I4 covert ops** | costs coins (sink) through `TtlRoads.pay`; "disrupt trade" hits E1 above; exposure posts to `#world-news` | sink | SOCIETY |
| **S1 offices** | **Steward**: −10% upkeep (SOCIETY) and the nation market's coffer keeps 50% instead of 40%; **Builder**: Road Charter cost −10% and pieces laid 25% faster (§6.2), merit ×1.2; **Envoy**: tariffs at canon markets one relation step better for members; **Smith**: +1 artificer commission (SOCIETY), stall smiths −10% | rebates only, no new faucet | `nations.js` office record read by market.js/road_charter.js |
| **S2 expeditions** | "trade run" = a haul contract run by a stowed subordinate between two road-linked markets, paid from the destination coffer at half the player rate; "escort a caravan" = an NPC caravan's guard bonus | coffer-paid | SOCIETY S2 + `market/caravan.js` |
| **M1 envoys** | a gift for a canon court is bought at that court's market (sink); success also gives the nation favoured trade there for 7 days | sink | radiant deliver |
| **M3 weekly objectives** | objective types added: "fill N wants", "run N haul contracts", "link a market by road", "host a festival" | rewards from the treasury pool rules of SOCIETY M3 | `market.js` exposes counters |
| **W1-W4 war** | war demand and embargo (§5.6), P −2 a day in contested regions, reparations and surrender payments are treasury transfers | transfers | §6.5 + `market/politics.js` |
| **Moods → shops** | `TtlRep.shopOpen` and the price band already include the world mood (§4.2) | — | built |

---

## 6. Roads and cities

### 6.1 The road graph

`tools/market_graph.py` (offline, run by `gen_data.py`) reads `pack/config/ttl/world/roads.json` (24 roads, polylines)
and the market anchors, links a market to a road when an anchor lies within `link_radius` (96 blocks) of a polyline, and
writes `generated/market_graph.js` (nodes, edges, road lengths). At runtime `TtlMarket` adds the **chartered** roads
(§6.2). Connectivity of a market =
`Σ over reachable markets of 1 / (1 + road_distance / 2000)`. It raises the market's P target (`link_bonus`), opens caravans,
gives a margin bonus on haul contracts, and lets Sainte-Malukshure import goods from connected markets.

### 6.2 Road Charter (our own system; the "Geld's corps" fantasy)

| Step | Player | Script |
| --- | --- | --- |
| Survey | A nation member places **Survey Stakes** (`ttl:survey_stake`, a KubeJS block item: a fence post with a flag, bought at road chandlers for 5 bronze) at most `max_stake_gap` (48) blocks apart, from a start to an end. Each end must lie inside the nation's claims, an allied nation's claims, a market anchor or within 16 blocks of an existing road | `BlockEvents.placed` records stakes per nation (`ttl.roadcharter.stakes.<nation>`) |
| Quote | `/ttl road charter quote` | builds the polyline from the stakes in order, rejects segments through canon domains (unless the nation rules that faction), other nations' claims (unless allied), safe squares, landmarks and build boxes (the `TtlWorks` keep-clear logic), samples the surface every block (`level.getHeight`) and smooths a grade profile (`max_grade` 0.5, as the trade roads); prints length, bridges, cost and the merit it will pay |
| Pay | `/ttl road charter confirm` | `TtlEcon.charge` the cost from the **treasury** (`per_block` 2 bronze land, 6 bridge; `[road_charter]` knobs), a sink; −10% with a Builder in office (SOCIETY S1). Founding rank `village`+ |
| Build | — | a works job of a new kind `charter` in `TtlWorks.kinds()` (one reserved guarded line in `works.js`), laid by the existing column/bridge/lantern code of `TtlTradeRoads` with the computed profile, one piece of `STRETCH` (48) blocks at a time, so players **watch the road build itself**. Stakes are removed as the crew passes. Surface mix by region (`[road_charter.surface]`) |
| Finish | — | the road joins the graph; merit `merit_per_block` (0.5, capped per week by the merit caps) to the payers, split by deposits; rep +1 with the faction of each region crossed; chronicle `note('road', {nation, len})`; `#story`: "The <nation> road from X to Y is open"; BlueMap line |

Lore: until the Orc Lord act, the work is done by "hired dwarven road crews" (Dwargon engineers came to Tempest around
ep. 7-8 **(memory)**). After it the crews become "Geld's road corps" (the orcs' famous road building comes after the Orc War
**(memory)**). This is a text swap on `TtlChronicle.reached('act3_reached')`.

Limits (knobs): `max_length` 1,200 per charter, one active charter per nation, a cooldown of 3 days, no charters within
`spawn_clear` of Tempest's growth square.

**Road haste:** standing on a road surface block inside a charter or design road corridor gives Speed I for 3 s, refreshed
every 2 s (`market/road_haste.js`, a poll over online Life 2 souls only). Block Runner (mod) is the alternative (§6.5).

### 6.3 Trade posts and connectivity rewards for nations

A nation at rank `town` can found a **nation market** (`/ttl nation market found`, a sink of 20 gold) on a claimed chunk that
holds a Market Hall civic work (§6.4). It then becomes a node in the graph with its own P (driven by the player shops in its
claims, caravans, road links and safety). Its P feeds nation value and lowers upkeep (§5.6). A nation market connected by
road to two canon markets gets NPC caravan visits and **trade dues**.

### 6.4 Colony-lite: our own settlement layer (instead of MineColonies)

Owner, 24/11: "can we build minecolonies light or something?" Yes, but without MineColonies' pathfinding citizens.
`TtlSettle` (new package `settle/`) is a light colony layer on top of what exists: nations (FTB party), claims (FTB Chunks),
the works runner (staged placement), Easy NPCs and Tensura's named subordinates. Nothing walks around doing jobs; work is
**abstract output on a timer**, and buildings are **registered boxes**, like the quest boards and the canon builds.
SOCIETY_RESEARCH's Politics-and-War ideas are included: infrastructure that opens improvement slots and takes war damage,
capturable sites, peace terms, subordinates as envoys. The full MineColonies feature audit (what each feature does, whether
we borrow it, how, and the effort) is in **`world/build/COLONY_LITE.md`**; its §3 ranks the borrowed features into the
packages CL1-CL5. The design below is the summary; the audit adds the borrowed details (worker levels, meal quality,
Warehouse and Needs board, Ranch, converters, Apothecary, Training yard, Studies, petitions, coach rides).

#### 6.4.1 The pieces

| Piece | How it works | Reuses |
| --- | --- | --- |
| **Settlement** | Founded with a **Town Hall** (a building, see below) on a claimed chunk: `/ttl settle found <name>` at a Build Desk. A nation has a capital plus `settlements_by_rank` more (hamlet 0, village 1, town 2, city 3, kingdom 4). A settlement = its Town Hall chunk plus the nation's claimed chunks within `radius` (64) | `nations.js` record (`settlements[]`), `TtlNationClaims.teamAt` |
| **Infrastructure** (Politics and War) | A number per settlement, 0-2,000, bought from the treasury: the cost of the next 50 infra = `infra_k × (infra / 50 + 1)^1.5` bronze (a sink that grows, like P&W). Every 50 infra opens one **improvement slot**. Infra also sets the settlement tier: hamlet 0, village 200, town 500, city 900, capital-only kingdom 1,500 | `TtlEcon.charge`, `nations.toml [settle.infra]` |
| **Buildings** | A registered box (`ttl.settle.<nation>.<n>`: type, box, chests, worker). Each takes one slot. Two ways in: **(a) construction site** from our template catalogue (§6.4.2); **(b) register your own build** at the Build Desk: the script scans the box and checks the type's requirements (a smithy needs an anvil, a furnace and 2 chests inside; a farm needs ≥ 48 farmland; an inn needs ≥ 4 beds; a granary needs ≥ 6 barrels or chests; a guard post needs a 6-high tower). Players keep full creative freedom: MineColonies' "hut" idea without the hut block | `BlockEvents`, a box scan budgeted like `TtlWorks` |
| **Build Desk** | KubeJS block `ttl:build_desk` (lectern-like). Right-click opens a `/ttlmenu`: found a settlement, buy infra, start a construction site, register a building, assign a worker, settlement report (tier, slots, happiness, output) | `/ttlmenu`, `startup_scripts/ttl/items.js` |
| **Workers** | One per production building. A **named subordinate** (preferred, the anime fantasy): look at a Tensura-named, permanently owned subordinate and assign it; it is stowed as NBT while "at work" like the legion, or stands NoAI in its building while the chunk is loaded. **Or** a hired **Easy NPC worker** (preset per job, RANDOM_STROLL_AROUND_HOME inside the box, weekly wage from the treasury = a sink). No pathfinding jobs, no item pickup | `necro/legion.js` stow/rouse, `sidequests/companions.js` presets, the SO-S1 ownership check |
| **Output** | Computed on the daily settlement tick (offline-friendly: buffered in the record, put into the building's output chest when its chunk is next loaded). Farmer: food scaled by the registered farmland. Woodcutter: logs. Miner: stone, coal, iron, magic ore shards (abstract output, never digging the world). Smith: turns input-chest ingots into tools and armour pieces of the pack's tiers. Trader: sells the output chest into the linked market's **wants** (§5.4; coffer-paid coins go to the treasury). Guard: settlement safety. Priest(ess): happiness | output tables in `settle.toml`, `TtlMarket` wants |
| **Food and upkeep** | Each worker eats `food_per_day` (bread-equivalents) from the Granary chests; Easy NPC workers also cost wages. Unfed workers do not produce, and happiness falls | `settle.toml [upkeep]` |
| **Happiness** (0-100) | food met, housing (inn/house beds ≥ workers), safety (guards, a wall, no raid in 7 days), amenities (shrine, inn, market hall), roads (each road link to another settlement or canon market +5, §6.1), tax rate (the Lightman tax collector rate, §5.6: high tax lowers it), war (−10 while at war) | `settle.js` daily tick |
| **Effects** | Output × (0.5 + happiness / 100). The settlement is a **market node** (§6.3): its P starts from happiness and grows with trade, so happy, connected settlements get caravans, trade-pact income (SO-E1) and better prices. Residents (ambient adventurers) appear at towns and up | `TtlMarket`, `sidequests/adventurers.js` places |

#### 6.4.2 Construction sites (the "it rises" moment)

1. At the Build Desk the player picks a template (`settle.toml [[template]]`: our blueprints through the existing structure
   pipeline, `blueprints/civic/*.py` → `.nbt`). A particle outline shows the box for 30 s. `confirm` checks claims, slots,
   tier and overlap, then places a **Site Chest** and a scaffold frame.
2. The template's **bill of materials** is computed offline by `tools/civic_bom.py` from the NBT (blocks folded to items:
   slabs → half a block, logs → planks, and so on) and shown in the desk menu with progress bars.
3. Players (or a Trader worker from another building) put materials into the Site Chest. Every `stage_minutes` (5) the site
   consumes the materials for the next **layer group** and places it bottom-up with the slab and terrain helpers the canon
   builds use (`life/builds.js`), under a chunk ticket. A Builder office (SO-S1) or an assigned builder worker doubles the
   layers per stage. A boss-bar line shows "Smithy: 62%".
4. At 100% the building is registered automatically (way (a)), the chunk becomes Public Works (merit), and `#world-news`
   gets "X raises a smithy at Y".

Players who prefer to build by hand use way (b), or Create's **Schematicannon**, which is already in the pack: it prints a
schematic from materials in attached chests, block by block, in survival. Our civic `.nbt` files can be shared as Create
schematics. `pack/config/create-server.toml [schematics]` already limits uploads (`maxSchematics = 10`,
`maxTotalSchematicSize = 256`) [code][jar]. A printed building is then registered at the Build Desk.

#### 6.4.3 Catalogue (first list; each needs an improvement slot)

| Building | Tier | Template cost (treasury) | Worker / service |
| --- | --- | --- | --- |
| Town Hall | hamlet | 5 gold | founds the settlement; the Build Desk sits in it |
| House | hamlet | 1 gold | +2 housing |
| Farm | hamlet | 1 gold | Farmer |
| Granary | hamlet | 2 gold | food storage; famine protection (§5.8: the settlement's food price stays normal while stocked) |
| Woodcutter's lodge | hamlet | 2 gold | Woodcutter |
| Market stall | hamlet | 2 gold | members may place Lightman's traders; counts toward the market node |
| Waystation | hamlet | 4 gold | a road stop for caravans and Laplace |
| Inn | village | 8 gold | +6 housing; beds may be a respawn point (bed rules of 19/11); ambient adventurers stay |
| Smithy | village | 8 gold | Smith; −10% repair costs for members |
| Mine entrance | village | 10 gold | Miner |
| Guard post | village | 10 gold | Guard (Easy NPC tagged `ttl.guard.<nation>`, npc_gear) |
| Market Hall | town | 20 gold | the nation market (§6.3) + a trade factor NPC who posts its wants |
| Shrine | town | 15 gold | Priest(ess); Church chapel or Treyni shrine |
| Workshop | town | 15 gold | an Artificer Workshop Bench (paths); Smith output ×1.5 |
| Walls and gate | town | 25 gold | safety +20; raid defence |

#### 6.4.4 War, sites and peace (Politics and War / EarthMC inspiration; SOCIETY W1-W4, P1)

| Idea | Rule here | Never |
| --- | --- | --- |
| **Infra takes war damage** (P&W) | during war hours a lost war banner (SO-W2) or a won raid objective against a settlement removes `infra_damage_pct` (10%) of its infra; buildings above the new slot count go **idle** (no output) until infra is bought back | blocks are never destroyed (SOCIETY §2.4 rule 1) |
| **Rebuilding** (P&W beige) | the loser's settlements take no infra damage for 7 days and infra costs −25% (§9 #8) | — |
| **Capturable neutral sites** (EarthMC / SiegeWar) | 6-10 neutral sites on the map (a river ferry, a magic-ore vein, a mountain pass, a ruined fort; landmarks, not claims) carry a war banner (SO-W2). The holder gets a **resource node**: abstract output into its capital's Granary or Mine (crystals, fish, or toll coins from the coffer of the nearest market) and a market-graph link. A site changes hands only in declared wars or at the monthly council | no claim is created; the site stays unbreakable (domain-style block guard) |
| **Peace terms** (SOCIETY P1 `ceasefire`) | terms picked from a menu: reparations (treasury transfer), hand over a captured site, a tribute treaty for N weeks, the loser rebuilds the infra it destroyed, a vassal treaty | no item or block confiscation |
| **Subordinates as envoys** (SO-M1) | an Envoy office holder can go on an envoy mission instead of a player (expedition style, SO-S2); success counts for Recognition (SO-P2) | — |

#### 6.4.5 Existing mods checked for this job

| Mod | Verdict |
| --- | --- |
| MineColonies (CF; the latest 1.21.1 build is a snapshot, 23/11/2026) [page] | Skip: colony borders = a second claims system **(memory)**, raids, pathfinding citizens (server load), master-plan decision |
| Structurize (ldtteam; `structurize-1.0.840-1.21.1.jar`, 18/11/2026, GPL-3.0, no worldgen stated) [page] | Skip: standalone it places blueprints in creative; survival construction is MineColonies' builder **(memory, verify)**; staff already have our blueprint pipeline and WorldEdit (`COLONY_LITE.md` §2) |
| Settlements (`settlements-breezesdev`, Modrinth, GPL-3.0, 754 downloads, 31/10/2026) [page] | Skip: works on vanilla villages and villagers; too new |
| Prefab, Millénaire, Recruits/Workers, Kingdom: Civilization Expansion | Skip (§6.5) |
| **Create Schematicannon** (already in the pack, Create 6.0.10) [jar][code] | **Use as the optional hand-building tool** (way (b)); nothing to add |

Effort: Colony-lite is the largest block in this design and is split into 5 packages (CL1-CL5, `COLONY_LITE.md` §3,
placed in waves 6-7 of §8.1a).

### 6.5 Mods: research and verdict

All checked for a NeoForge 1.21.1 build. Downloads, dates and licences come from the Modrinth API (fetched 24/11/2026) unless
marked otherwise.

| Mod | Version / status | Licence | What it adds | Conflicts / risks for us | Verdict |
| --- | --- | --- | --- | --- | --- |
| **Effortless Building** (`effortless-building`) | 1.21.1 NeoForge; updated 10/10/2026; 1.67M downloads; client + server | LGPL-3.0 | build modes (line, wall, floor, cube, circle), mirror/array, randomiser, undo; survival uses inventory blocks | must fire NeoForge place events so FTB Chunks claims, domains, merit and the Builder's Economy refund see each block **(verify)**; reach config | **Add with config** (§9 #4) |
| Building Wands (`building-wands`) | 1.21.1 NeoForge; 09/08/2026; 3.86M | Apache-2.0 | tiered wands: line, circle, fill, copy/paste | the same place-event check; overlaps Effortless | Alternative to Effortless (pick one) |
| Construction Wand – KOTS fork (`construction-wand-kots`) | 1.21.1 NeoForge; 01/11/2026; 99k | MIT | the classic construction wand | fork of a fork | Skip (Effortless covers it) |
| Building Gadgets 2 | CurseForge; the cfwidget fetch timed out | MIT (memory) | copy/paste, exchange, destruction gadgets | needs FE power (none in the pack until Create: New Age) | Skip |
| Prefab (`prefab`) | 1.21.1 NeoForge; 12/11/2026; 4.8M | MIT | instant prefab houses | off-theme, ignores our build language | Skip (Civic Works instead) |
| Block Runner (`block-runner`, Fuzss) | 1.21.1 NeoForge; 23/09/2026; 2.7M; server required, client optional | MPL-2.0 | faster movement on path blocks (data map) | needs Fuzss' Puzzles Lib **(verify)** | **Optional** (§9 #5); the KubeJS road haste is the fallback |
| The Roads More Travelled (`the-roads-more-travelled`) | 1.21.1 NeoForge; 23/11/2026; 250k | CC-BY-NC-4.0 | grass erodes into paths where people walk | would erode Tempest's green and plazas; domains do not stop it | Skip |
| RoadWeaver / RoadArchitect (+ Encounters) / Countered's Settlement Roads | 1.21.1; 709k / 97k / 238k | MIT / Apache-2.0 / MIT | generate roads between villages and structures | built for random worlds; RoadArchitect scans the existing world and builds into it; our roads are designed (`roads.json`) | Skip (ideas copied: roadside encounters → our caravans and camps) |
| **MineColonies** | `minecolonies-1.1.1424-1.21.1-snapshot.jar` (CF page, 23/11/2026, a snapshot); links Structurize, BlockUI, Domum Ornamentum, Multi-Piston | custom licence (page) | full colonies of NPC workers, raids | colony border protection = a second claims system **(memory)**, raids, heavy server load; master plan: "No MineColonies" | **Skip** |
| Villager Recruits (`villager-recruits`) | 1.21.1; 04/11/2026; 470k | ARR | recruitable armies, claims, sieges, diplomacy | already rejected 18/11 (a second claims and nations system) | **Never-add** |
| Millénaire | a 1.21.1 port by its original author exists, plus a community rewrite 0.3.0-alpha [page] | — | culture villages that spawn, its own money (deniers), quests | worldgen villages and a second economy | **Skip** |
| Kingdom: Civilization Expansion (`kingdom-civilization-expansion`) | 1.21.1; 29/07/2026; about 900 downloads | ARR | villages become kingdoms with armies, economies and wars ("several listed features are proposals") | a second nations system, immature | **Never-add** |
| Bonecraft: Dominion, other "colony" hits | 1.21.1; small | — | faction and colony management | second nations system | Skip |

---

## 7. Canon colour that makes politics feel alive

| Canon element | In game | Gate |
| --- | --- | --- |
| **Free Guild** (HQ Englassia, branch Blumund under Fuze) [code: GUILD_DESIGN §1.1] | Guild quartermaster in the Blumund hall sells rank-locked adventurer kits; city bounties are posted on the guild board and funded by cities; guild rank gates shop tiers | launch |
| **Mjöllmile** (Blumund merchant who later runs Tempest's finance and advertising [page]) | appears in Blumund as "Mjöllmile's Trading House": buys any market's wants at fair rates (an aggregator), runs a weekly Blumund–Tempest caravan, sells trade crates; later moves to Tempest's market | milestone `tempest_town` (he meets Rimuru after ep. 10 **(memory)**) |
| **Tempest as a trade hub** | village: Kaijin's forge repairs only · town ring: market stalls, caravans to Dwargon/Blumund, tariff ×0.5 for all · city ring: imports from every connected market, the lowest tariffs, Market Report headline | `TtlTempest.grow` phases (world-state §4) |
| **Dwargon's neutrality** | §5.6: never embargoed, never affected by wars, flat tariff; Gazel's guards still refuse Hostile | launch |
| **The Western Holy Church** | §5.6 tithe, holy goods, refusals for monsters and Sense; the Church's market gives Church rep for grain sold in famine | launch (Lubelius market in E7) |
| **Western Nations Council** | §5.6 monthly sanctions on dark nations | milestone `council_formed` (knob) |
| **Falmuth** | arms market; in war footing prices rise; refuses monster races; Falmuth's merchants grumble about Tempest's roads stealing trade (shop lines when Tempest is a town) | launch |
| **Orc Disaster era** | `famine` event, refugee wants, bandit camps grow (enemies.toml stock +), road crews switch to Geld's corps | Horde march / act 3 |
| **Laplace / the Harlequins** | §3 | launch |

---

## 8. Phased build plan

### 8.1 Work packages (order = most "wow" first; S ≈ one agent pass of about 70 min, M ≈ two, L ≈ three or more)

| # | Package | Files to create / change | Data | Test | Effort | Deps |
| --- | --- | --- | --- | --- | --- | --- |
| **EP0** | **TenSura Guild jar, everything but Laplace off** | `/add-mod` → `pack/mods/tensura-guild.pw.toml`; `pack/kubejs/data/tensura_guild/neoforge/biome_modifier/laplace_spawn.json`; `pack/kubejs/data/forge/tags/worldgen/biome/has_structure/adventurer_guild.json`; `pack/kubejs/data/tensura_guild/worldgen/structure_set/adventurer_guild.json`; 4 × `pack/kubejs/data/tensura_guild/advancement/*.json`; 47 × `pack/kubejs/data/tensura_guild/dwarf_tasks/*.json` (generated); `tools/gen_guild_overrides.py`; `pack/config/tensura_guild-*.toml`; `compat/tensura_guild.js` (Yuuki refusal); `client_scripts/ttl/hide_guild_items.js`; L2 blacklist; `life/gamerules.js` line; `CREDITS.md`; `validate.py`: the overrides exist for every dwarf task in the pinned jar | — | `tests/ingame/laplace_jar.rcon` (natural 0, Yuuki refused, advancements hidden: `advancement grant @s only tensura_guild:free_guild` gives nothing visible) + manual dwarf check | S | packwiz CF check (§3.2) |
| **EP1** | **Shop engine + first three markets** (Blumund, Dwargon, Englassia) | `market/shop.js` (`TtlShop`: open, menu, buy, gates, price, stock, limits), `market/commands.js` (`/ttl shop open|buy|wants|sell`, ops `expect|stock|reset`), reserved line in `story/cast.js` (`ttl.shop.<id>` click), `tools/gen_npcs.py` (`shop` kind field, buttons), `tools/gen_data.py` (`check_shops`: ids, tiers, gates, markets ↔ anchors, coin tables), `/dump-ids` with items | `design/data/shops.toml` (`[settings]`, `[[category]]`, `[[good]]`, `[[shop]]`), `design/data/market.toml` (`[[market]]` skeleton, P fixed at 100), `npcs.toml` shopkeeper kinds + spots, `story.toml` greetings | `tests/ingame/shops.rcon`: open refused for Life 1 and Hostile; prices by band (Neutral vs Honored); tier-3 refused below rank B; buy → sink counted, item given, stock −1, weekly limit; buy from 30 blocks away refused | M | — |
| **EP1b** | **Laplace visits** | `market/laplace.js`, `npcs.toml [[kind]] laplace` (statue `tensura_guild:laplace`, `shop = "laplace"`), `shops.toml [laplace]` (stops, goods, rumours, interval), `story.toml [[npc]] laplace`, `roads.toml laplace.errand`, `sidequests.toml` errand job, `events.toml` `laplace_visit`, ambient lines in `sidequests.toml` | as listed | `tests/ingame/laplace.rcon` (§3.4) | M | EP0, EP1 |
| **EP2** | **Living markets** | `market/market.js` (`TtlMarket`: state, Market Day, P drivers, bands, demand, wants, coffers, city bounties, report), reserved guarded lines in `guild.js` (region kills, city bounties via `funded_by`), `merit.js place`, `enemies.js` kill, `economy/sinks.js report` (markets line); `discord/market.js` (weekly report) | `market.toml` `[prosperity]`, `[stock]`, `[wants]`, `[coffer]`, `[[event]]` famine/monster_wave/fair/harvest, `economy.toml` bounty field `funded_by` | `tests/ingame/market.rcon`: `ttl market set blumund prosperity 40` → price up 1.24×, tier 3 closed; spend 2,000 → `ttl events fire market_day` → P rose; want hand-in pays from the coffer, refused when the coffer is empty; `famine` fire → food ×1.5 | M | EP1 |
| **EP3** | **Roads: graph, charter, haste** | `tools/market_graph.py` → `generated/market_graph.js`; `life/road_charter.js` (`TtlRoadCharter`: stakes, quote, profile, confirm, works kind `charter`), reserved line in `life/works.js kinds()`; `startup_scripts/ttl/items.js` (`ttl:survey_stake`, `ttl:trade_crate`); `market/road_haste.js` | `market.toml [road_charter]`, `[graph] link_radius`, `[road_charter.surface]` | `tests/ingame/road_charter.rcon`: a test nation places 4 stakes (setblock as bot) → `quote` length/cost → `confirm` → `ttl works expect charter <id> laid` → `ttl market expect blumund links 2`; a stake inside Tempest's domain → refused | L | EP2 |
| **EP4** | **Caravans and haul contracts** | `market/caravan.js` (event, NPC caravan along a polyline, escort and raid sides, loot), haul contracts on `TtlSide` deliver, `npcs.toml` `caravan_master`, enemies stock tie-in | `market.toml [caravan]`, `roads.toml caravan.raid / caravan.escort` | `tests/ingame/caravans.rcon`: fire caravan blumund→dwargo; tp the escort bot along; arrival → P +4 both, coffer paid; raid side → rep changes | M | EP3 (W9/W15 merge into this or reuse it) |
| **EP5** | **Politics** | `market/politics.js` (tariffs, embargo, war demand, Church, neutrality, council), `market/lightman.js` (NativeEvents Pre/PostTradeEvent, tax collector placement rule), nation market (`nations.js` value term + upkeep factor: reserved lines), war fee in `declareWar` | `market.toml [politics.*]`, `nations.toml [value] market_weight`, `economy.toml [sinks] war_declare` | `tests/ingame/politics_market.rcon`: two test nations at war → refused at each other's stall; Dwargon flat tariff; Honored home faction → tariff 0; tax collector refused for a non-owner | M | EP2 (tithe waits for WP-W16) |
| **EP6** | **Nation markets** (§6.3) | `/ttl nation market found` in `market/market.js`; the Market Hall building of Colony-lite makes the node; trade factor NPC kind | `market.toml [nation_market]` | `tests/ingame/nation_market.rcon`: found a market in a test nation with a registered Market Hall → `ttl market expect <nation> node yes`; a road link → caravan dues | S | EP2, CL2 |
| **CL1** | **Settlement core** (`COLONY_LITE.md` §3) | `settle/settle.js` (`TtlSettle`: found, infra, slots, register-your-own scan, happiness, log), `settle/commands.js`, `ttl:build_desk` in `startup_scripts/ttl/items.js`, reserved line in `nations.js` (settlements in the record, value term) | `design/data/settle.toml` (`[infra]`, `[[building]]` requirements, `[happiness]`) | `settle.rcon` | M | nations (built) |
| **CL2** | **Construction sites** | `settle/site.js` (preview, Site Chest, staged placement as a `TtlWorks` kind `site`), `tools/civic_bom.py`, `blueprints/civic/*.py` (3 levels × 2-4 styles) | `settle.toml [[template]]` | `construction.rcon` | L | CL1, works runner |
| **CL3** | **Workers and production** | `settle/workers.js` (assign subordinate or hire Easy NPC, stow/rouse, daily output, Granary, Kitchen, converters, Warehouse, Needs board, tool slot, Inn visitors), `npcs.toml` worker kinds | `settle.toml [[job]]`, `[[recipe]]`, `[upkeep]` | `workers.rcon` | L | CL1, SO-S1 ownership check |
| **CL4** | **Defence, raids, war** | `settle/defence.js` (guards, training yard, settlement raids via the director, infra damage, captured sites, peace-term hooks) | `settle.toml [raid]`, `[[site]]` | `settle_war.rcon` | M | CL1, SO-W1/W2, `world/enemies.js` |
| **CL5** | **Studies, petitions, coach rides** | `settle/studies.js`, petitions via `TtlSide`, coach rides along road links | `settle.toml [[study]]` | `studies.rcon` | M | CL1-CL3, EP3 |
| **EP7** | **Remaining markets and era content** | `npcs.toml` spots + `shops.toml` rows for Lubelius, Elmine, Sainte-Malukshure, Marris, Siltrosso, Laura, Seam Market, Coleus; Tempest phase shops; Mjöllmile; council | data only (+ story lines) | extend `shops.rcon` per market (`ttl shop expect <bot> open <shop> yes`) | S each | EP1-EP5 |
| **EP8** | **Discoverability and docs** | `guide.toml` set `trade` (Shops, Prosperity, Wants and coffers, Road Charter, Caravans, Laplace's rumours), side chapter 25 "Trade and Roads" (`design/quests/chapter_25_side_trade.toml`: visit 3 markets, buy from a shopkeeper, fill a want, haul one crate, sponsor or help a road; rewards coins and food only), `docs/dev/data-schema.md` rows, `decisions.md` rows, `design/master-plan.md` §9 status note | — | `python tools/quest_graph.py --check` | S | each package adds its own rows |

In EP2, `discord/market.js` is not a separate post: it hands its lines to the SOCIETY gazette (§5.9).

The SOCIETY_RESEARCH packages keep their own ids, hooks and effort from SOCIETY §3 and §5. They are listed below as
`SO-<id>` and are not re-specified here; only their place in the order and their economic dependencies are added.

Each package ends with: `validate.py` green, `tools/local.sh test <name>` green, no new `[ttl]` errors, and a `decisions.md`
row (CLAUDE.md "Done means").

### 8.1a One merged order for both docs (waves; packages inside a wave can run in parallel, one agent each)

| Wave | Goal ("wow" first) | Packages | Why in this wave | Test files |
| --- | --- | --- | --- | --- |
| **1** | The world talks, shops open | **SO-E2 + SO-I2** (`#world-news`, `#rumours`, Sunday gazette, rumour mill: SOCIETY rank 1) · **EP0** (guild jar, everything but Laplace off) · **EP1** (shop engine, Blumund/Dwargon/Englassia) | the news feed is the glue every later package posts through; shops are the first visible money sink | `discord_news.rcon` (SOCIETY), `laplace_jar.rcon`, `shops.rcon` |
| **2** | The jester walks, markets live, intel and treaties exist | **EP1b** (Laplace visits; the I1 report is a shop service good) · **SO-I1 + SO-M4** (Fuze as the light broker, `TtlIntel`, investigation tokens) · **EP2** (prosperity, Market Day, wants, coffers, city bounties, market lines for the gazette and the rumour mill) · **SO-P1 + SO-I3** (typed treaty ledger with secret treaties) | Laplace and Fuze share `TtlIntel`; EP2 feeds the gazette and rumours built in wave 1; treaties need nothing else | `laplace.rcon`, `intel.rcon`, `market.rcon`, `treaties.rcon` |
| **3** | Roads build themselves; named subordinates run nations; wars are fair | **EP3** (graph, Road Charter, road haste) · **SO-S1** (offices; the Builder/Steward/Envoy effects of §5.10 are read by EP2/EP3) · **SO-W1 + SO-P4 + SO-W3** (§6.5 war rules, value band, Rebuilding, casus belli, champion duels; `pvp/pvp.js`) · **CL1** (settlement core: Town Hall, Build Desk, infra and slots, register your own buildings, happiness) | the charter is the second big wow; offices and war are SOCIETY ranks 3-4 | `road_charter.rcon`, `offices.rcon`, `war.rcon` (SOCIETY), `settle.rcon` |
| **4** | Things move along the roads | **EP4** (caravans, haul contracts) · **SO-S2** (expeditions; trade run and caravan escort paid from coffers) · **SO-M1 + SO-P2** (envoys, Recognition by the World) · **CL2** (construction sites that rise in stages, building levels, styles; the Waystation is the road anchor) | all need the road graph (EP3) and offices (SO-S1) | `caravans.rcon`, `expeditions.rcon`, `envoys.rcon`, `construction.rcon` |
| **5** | Politics with teeth | **EP6** (nation markets, needs the Market Hall of CL2) · **EP5** (tariffs, embargo, war demand, Church, Dwargon neutrality, Lightman hooks, nation tax, trade-pact income = SO-E1) · **SO-P3** (monthly Walpurgis council with 48 h votes, incl. the `trade_sanction` motion) · **SO-M3** (weekly nation objectives incl. the market objective types) · **SO-E3** (festival with its market fair) · **CL3** (workers and production, Granary, Kitchen, Warehouse, Needs board, Inn visitors) | needs treaties (wave 2), nation markets and the graph (EP2/EP3) | `politics_market.rcon`, `council.rcon`, `objectives.rcon`, `festival.rcon`, `nation_market.rcon`, `workers.rcon` |
| **6** | Cities defend themselves; schemes | **CL4** (defence, settlement raids, infra war damage, captured sites) · **SO-I4** (covert ops, only after the owner's go, §9 #9) · **SO-W2 + SO-W4** (war banners, the shared-enemy title) · **SO-S3** (naming as news) | the riskiest balance last; CL4 needs war banners and infra | `settle_war.rcon`, `covert.rcon` |
| **7** | Depth | **CL5** (studies, petitions, coach rides) · **EP7** era content | after a month of play data | `studies.rcon` |
| alongside | Content and docs | **EP7** (remaining markets, Tempest phases, Mjöllmile, later-era council) · **EP8** (guide set `trade`, side chapter 25, schema rows, decisions rows) · SOCIETY's guide pages and schema rows | data packages, any time after their engine | per market in `shops.rcon` |

Dependencies outside both docs: the radiant boards (world-state WP-W13/W15) carry SO-M1, SO-M2 and SO-I5; thrones (WP-W16)
carry the tithe of §5.6 (knob off until then); `pvp/pvp.js` (WP-W4) is part of wave 3.

### 8.2 Data files (shapes)

```toml
# design/data/shops.toml
[settings]
reach = 8                      # blocks from a ttl.shop.<id> entity
coffer_pct = 0.40
weekly_reset = "monday_utc"
[[category]]
id = "provisions"              # food, torches, rope
[[good]]
id = "bread4"
item = "minecraft:bread"
count = 4
category = "provisions"
base = { bronze = 4 }
tier = 1
stock = 64
[[good]]
id = "scroll_firebolt_3"
item = "irons_spellbooks:scroll"
spell = { id = "irons_spellbooks:firebolt", level = 3 }   # component built by TtlShop (verify the component shape)
category = "magic"
base = { silver = 15 }
tier = 2
gate = { guild = "D", band = { faction = "", at_least = "friendly" }, any = true }
[[shop]]
id = "englassia_books"
market = "englassia"
title = "Academy Bookseller"
goods = ["common_ink", "uncommon_ink", "copper_spell_book", "scroll_firebolt_3"]
buys = false
[laplace]
interval_hours = [36, 60]
visit_minutes = 180
max_customers = 6
per_purchase_rep = { outcast = 1 }
weekly_rep = { holy_church = -1 }
[[laplace.stop]]
id = "blumund_road_camp"
anchor = "blumund_road"
dx = 6
dz = -4
weight = 3
```

```toml
# design/data/market.toml
[[market]]
id = "blumund"
anchor = "blumund"
faction = "blumund"
base = 100
specialities = ["provisions", "adventurer", "maps"]
imports = ["magic", "smithing"]
[prosperity]
revert_pct = 0.10
trade_k = 3
link_bonus = 6
bands = { desperate = 50, struggling = 85, steady = 115, thriving = 150 }
[wants]
per_day = 3
max_mult = 2.0
[coffer]
cap = { gold = 50 }
[road_charter]
per_block = { bronze = 2 }
per_bridge_block = { bronze = 6 }
max_length = 1200
max_stake_gap = 48
min_rank = "village"
merit_per_block = 0.5
[politics.tariff]
base = 0.05
[politics.neutral]
factions = ["dwargon"]
[[event]]
id = "famine"
food = 1.5
grain_wants = 2.0
days = 3
```

### 8.3 Data-schema rows to add (`docs/dev/data-schema.md`)

| Key | Kind | Owner |
| --- | --- | --- |
| `ttl.market` | server persistentData JSON | market.js |
| `ttl.market.log` | server ring | market.js |
| `ttl.shop` | player persistentData compound (weekly counts) | shop.js |
| `ttl.laplace` | server JSON {stop, until, next, sold, stock} | laplace.js |
| `ttl.roadcharter.*` | server JSON per nation (stakes, active job) | road_charter.js |
| `ttl.troad.charter_<id>.*` | works runner progress (existing pattern) | works.js |
| tags `ttl.shop.<id>`, `ttl.laplace`, `ttl.caravan`, `ttl.caravan.<id>` | entity tags | shop/laplace/caravan |
| scoreboard `ttl.market.p.<market>` | mirror for Easy NPC conditions | market.js |
| stage `ttl.quest.side.trade.*` | chapter 25 | gen_quests |
| `ttl.settle` | server JSON per nation: settlements, infra, buildings (boxes, type, level, worker, chests), happiness, output buffer, sites | settle/*.js |
| `ttl.settle.<id>.log` | server ring per settlement | settle.js |
| tags `ttl.settle.worker`, `ttl.settle.worker.<nation>.<n>`, `ttl.settle.visitor` | entity tags | workers.js |

### 8.4 Risks and what to verify first (on `tools/local.sh` before EP1)

1. The TenSura Guild jar boots with our pack (metadata compatibility was verified, method signatures were not; MODS_RESEARCH §1.1).
2. With all dwarf tasks disabled, Tensura dwarves keep their own right-click.
3. `EntityEvents.spawned` cancel for Yuuki.
4. A statue Laplace with a dummy owner cannot be named or tamed by Tensura's own menus.
5. The `/ttlmenu` lore length and 54 slots are enough (paging is planned).
6. The Iron's scroll component shape.
7. `NativeEvents.onEvent` on Lightman's `TradeEvent` inner classes.
8. Effortless Building placements fire `BlockEvent.EntityPlaceEvent` (claims, domains, merit).
9. The online road profile is fast enough under `BUDGET_MS` 25 per tick on 1,200 blocks.
10. Stow/rouse keeps a named goblin's or ogre's Tensura existence data (name, owner, evolution) intact (Colony-lite workers, SOCIETY S2).
11. A box scan for "register your own building" (up to 32×32×24) fits the per-tick budget when split over ticks.

---

## 9. Owner decisions: one merged list for both docs (supersedes SOCIETY_RESEARCH §6)

| # | Question | Recommendation | Was |
| --- | --- | --- | --- |
| 1 | Sell Tensura **magic tomes / grimoires** (they may teach Tensura magic: power for money) in tier 4 at Englassia/Sarion, or keep them out of shops? | **Keep out** (knob `allow_tensura_tomes = false`); Iron's spell books and scrolls are the shop magic | D1 |
| 2 | If CurseForge blocks third-party downloads of TenSura Guild: accept a manual download for every player and the server, or ask the author first? | Ask the author (AblazeAQZL) first; manual download as the fallback | D2 |
| 3 | New Discord channels | `#world-news` (treaties, wars, recognition, council, the Sunday gazette **with its market section**) and `#rumours` (rumour mill, Laplace sightings); `#story` stays personal and story; no separate `#market` | D3 + O8 |
| 4 | Add **Effortless Building** (or Building Wands instead), after the place-event check? | Effortless Building | D4 |
| 5 | Road speed: add **Block Runner**, or use the KubeJS road haste only? | KubeJS road haste only (no new mod) | D5 |
| 6 | (answered 24/11: borrow from Politics and War, NationStates and EarthMC as in SOCIETY_RESEARCH; Discord only as a news feed. Kept so the numbers stay stable) | — | O1 |
| 7 | War target band | 50%-200% of your nation's value, unless the target declared first or broke a treaty | O2 |
| 8 | Rebuilding after a lost war | 7 days without new declarations, upkeep halved; its markets also skip the war P loss | O3 |
| 9 | Intrigue scope: information only (intel reports from Fuze and Laplace, rumours, secret treaties) or also covert ops (smear, bribe, disrupt trade, counter-intel)? | Start information-only. Laplace sells the **covert** safety level of reports from day one (it is still information); add covert ops after a month of play | D6 + O4 |
| 10 | Secret treaties | Yes, revealed when invoked (or by a Laplace covert report on a good roll) | O5 |
| 11 | Offices and their bonus size | Six offices as SOCIETY S1, effects 10-50% and capped, one per office per nation; the economic effects of §5.10 included | O6 |
| 12 | Can expeditions kill a subordinate? | Only on jobs marked dangerous; otherwise "injured" for 24 h | O7 |
| 13 | Council seats and power | Recognised nation owners + the Ten; votes binding only on the listed motion types, incl. `trade_sanction` | O9 |
| 14 | Solo souls in politics | Yes: intelligence tokens, champion hire, faction membership, haul contracts and wants; no council seat | O10 |
| 15 | Frontier Cohorts in the master plan's Phase 3 options | Remove (an unofficial Recruits clone with its own claims/factions) | O11 |
| 16 | Elite Tensura's ideas (Ley Nexus, wonders, doctrines) | Borrow Ley Nexus (SO-W2) and peace terms (SO-P1); doctrines only if nations feel samey after an era | O12 |
| 17 | Colony-lite workers: named subordinates only, hired Easy NPC workers only, or both? | Both: subordinates are the anime fantasy and cost food; Easy NPC workers cost weekly wages; cap `workers_per_settlement` by tier (hamlet 3 → city 12) to keep entity counts low | new |
| 18 | PvE raids on player settlements (orc bands, bandits; no block damage; only while a member is online; results move happiness and infra) | Yes, with a 7-day grace after founding and a knob to switch off per era | new |
| 19 | Coach rides (paid travel between allied, road-linked waystations: MineColonies' gatehouse teleport, adapted) | Yes, road-linked only, 20 s delay, not during war hours for nations at war | new |
| 20 | Politics and War infrastructure: infra bought with coins opens improvement slots and loses 10% in a lost war battle (never blocks) | Yes, as designed in §6.4 (numbers are knobs) | new |

Everything else (prices, P weights, tariffs, stops, limits, office numbers) is a TOML knob to tune from `/ttl econ` and
`/ttl market` after the first weeks.

---

## Sources

- Repo [code]: `design/decisions.md` (rows 55, 56, 64-67, 79-83, 99, 103, 123, 125, 146, 159, 184-188, 275, 286),
  `design/master-plan.md` (§6, §7, §9, §13, never-add), `design/architecture/world-state.md` (§2-§6, §10, §11),
  `design/data/{economy,nations,factions,npcs,anchors}.toml`, `design/data/trade_roads/roads.toml`,
  `pack/config/ttl/world/roads.json`, `pack/kubejs/server_scripts/ttl/{economy,nations,rep,world,events,life,story}/*.js`,
  `mod/src/main/java/com/yasuke/ttl/ui/ChoiceMenu.java`, `world/build/{GUILD_DESIGN,MODS_RESEARCH,LOCATIONS}.md`.
- Jars [jar] (unzipped as data): `tensura_guild-1.0.1.2.jar` (`LaplaceEntity`, `GuildEntityTypes`, `GuildItems`, `GuildConfig`,
  `GuildYuukiAggroEvents`, `GuildPlayerEvents`, `GuildTaskEvents`, data folders), `lightmanscurrency-1.21-2.3.0.6.jar`
  (`TradeEvent*`, `TraderData`, rules, `TaxCollectorBlock`, `CommandTrader`), `easy_npc-neoforge-1.21.1-7.19.0.jar`
  (`TradingType`, `TradingDataSet`, `TradingCommand`), `irons_spellbooks-1.21.1-3.16.3.jar` and
  `tensura-neoforge-2.0.1.5.jar` (item models, lang) in `C:\ttl\own-world\server\mods`.
- Web [page]: [TenSura Guild (cfwidget)](https://api.cfwidget.com/minecraft/mc-mods/tensura-guild) ·
  [Wikipedia: list of Tensura characters](https://en.wikipedia.org/wiki/List_of_That_Time_I_Got_Reincarnated_as_a_Slime_characters) ·
  [MyAnimeList: Laplace "Wonder Pierrot"](https://myanimelist.net/character/167277) ·
  [Bubble Blabber dub review](https://www.bubbleblabber.com/?p=129779) (weak) ·
  Modrinth API search and projects (`road`, `colony`, `civilization`, `building`, `recruits`, `wand`; projects
  the-roads-more-travelled, effortless-building, building-wands, villager-recruits, roadarchitect(-encounters), roadweaver,
  countereds-settlement-roads, kingdom-civilization-expansion, prefab, block-runner) via https://api.modrinth.com/v2/ ·
  [MineColonies on CurseForge](https://www.curseforge.com/minecraft/mc-mods/minecolonies) ·
  [Millenaire rewrite 1.21.1](https://github.com/gblfxt/Millenaire-rewrite-1.21.1).
- Not available this session: CurseForge `allowModDistribution` for TenSura Guild (needs an API key; the public API answered
  403), Building Gadgets 2 and Construction Wand on CurseForge (fetch failed), Tensura fandom (blocked earlier, HTTP 402).
