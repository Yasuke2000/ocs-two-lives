# Mods research: TenSura Guild and other Tensura add-ons

Research only, 24/11/2026, for Yasuke. Nothing in `pack/` was changed, nothing installed, nothing committed.
Pack baseline (from `pack/mods/*.pw.toml` on `r2-world`): MC 1.21.1, NeoForge 21.1.266, **Tensura: Reincarnated
2.0.1.5** (`tensura-neoforge-2.0.1.5.jar`, modId `tensura`), ManasCore 4.0.0.2 (nests `manascore_skill/race/storage/...`
4.0.0.2), FTB Quests 2101.1.39, KubeJS 2101.7.2, Easy NPC 7.19.0.

Source markers used below:

- **[jar]** = verified by unzipping the jar (data read as files only, never run). Jars kept in
  `C:\Users\david\AppData\Local\Temp\claude\c--Users-david-Documents-Claims-poc\2b914578-df0e-4e86-8110-384d8abe76bb\scratchpad\mods-inspect\`.
- **[page]** = taken from the CurseForge/Modrinth page, the CurseForge widget API (api.cfwidget.com) or the Modrinth API.
- **(verify)** = needs a local server boot (`tools/local.sh`) before anyone relies on it.

Download counts differ between CurseForge (CF) and Modrinth (MR); both are given where known.

---

## 1. TenSura Guild vs our guild design

### 1.1 Facts about the mod

| Item | Value | Source |
| --- | --- | --- |
| Project | TenSura Guild, CF id 1595198, https://www.curseforge.com/minecraft/mc-mods/tensura-guild (CF only, not on Modrinth) | [page] |
| Author | AblazeAQZL (one person; also makes Tensura Skill Wiki, Evolution UI, boss structure, Milim/Leon boss mods) | [page] |
| Latest file | `tensura_guild-1.0.1.2.jar`, file id 8594606, 07/08/2026; 5 releases 02/07-07/08/2026, nothing since (3.5 months) | [page] |
| Downloads | 406,980 on CF. The file list adds up to only about 3,700, so the total is probably inflated by modpack installs | [page] |
| Loader / MC | NeoForge `[21.1.219,)`, Minecraft `[1.21,1.22)` | [jar] |
| Dependencies | `tensura [2.0.0.1,)`, `manascore_skill/race/storage [3.0.2.9,)`, `architectury [13.0.8,)`, `smartbrainlib [1.16.7,)`; optional `ftbquests [2101.1.0,)` | [jar] |
| Compatible with our pack? | **Metadata: yes.** Tensura 2.0.1.5, the nested ManasCore modules 4.0.0.2, Architectury 13.0.12, SmartBrainLib 1.16.11 and FTB Quests 2101.1.39 all satisfy the ranges. All 52 Tensura/ManasCore classes the mod references exist in our jars. The jar has no mixins. Method signatures were not checked, so a boot test is still needed **(verify)** | [jar] |
| Licence | `All Rights Reserved` in `neoforge.mods.toml`. The CF page lists no licence. A packwiz pack only links to the jar (`CREDITS.md`), which is fine for ARR as long as CurseForge allows third-party downloads. Whether it does could not be checked without a CF API key; `packwiz cf add` reports it **(verify)** | [jar] [page] |
| Source / issues | GitHub `AQZL/Tensura-Guild` has only a README and a 2-page wiki (the task JSON format). No source code and no issue tracker is in use; 4 comments on CF | [page] |

What is in the jar [jar]:

- **Joining.** The player completes 3 dwarf commissions. A Tensura `DwarfEntity` then gives a "Free Guild Map" pointing to
  the mod's own **Adventurer Guild structure** (70×26×37, plains/forest/savanna, `random_spread` spacing 200). In the
  structure the player meets **Yuuki Kagurazaka**, an `OtherworlderEntity` placed by a `yuuki_kagurazaka_spawner`
  block inside the NBT. Right-clicking Yuuki runs a 22-line intro, then a signature screen that registers the player.
- **The board is not a block.** The commission board (`GuildTaskBoardScreen`) and the reputation shop open only from
  Yuuki's dialogue ("Take Commission" / "Browse Reputation Shop"). After joining, a guild tab on Tensura's own status
  screen (`MainScreen`) shows the profile (member number, rank, success rate, origin, dwarf reputation). No command opens
  the board for a player.
- **Ranks F, E, D, C, B, A, S** from "adventure EXP" (`GuildLevelData`), promoted automatically with no exam. The
  thresholds are constants in bytecode and were not extracted.
- **Content (datapack JSON):** 128 guild tasks (F 22, E 21, D 32, C 18, B 14, A 14, S 7), 47 dwarf tasks (6 professions),
  121 reputation-shop entries, 4 advancements and 1 dialogue. The task kinds are kill, collect, craft, visit structure
  (e.g. Tensura wizard towers), party-only tasks and "spawn target" tasks.
- **Spawn-target tasks** (`kill_1_orc_lord`, `kill_1_orc_disaster_party`, `kill_1_supermassive_slime`,
  `kill_unicorn_group_flower_forest_c`): the mod picks a point 500-3000 blocks away (Orc Lord: desert biomes) and spawns
  the boss there when the player comes near.
- **Later-arc content** in tasks and shop: Charybdis, Orc Disaster, arch daemons, kraken, elemental dragons, Royal Blood,
  daemon cores, Revival Elixir, magic tomes and grimoires (shop ranks A/S).
- **Yuuki as a boss.** Yuuki has a boss bar and `creator`, `anti_skill` and `greed` skills (late light-novel spoilers).
  Hitting him starts the fight. Tensura monsters near him auto-target him (`GuildYuukiAggroEvents`). The advancement
  `false_alliance` ("An ambitious man who treats it all as a game board") is granted for killing him.
- **Laplace** (`tensura_guild:laplace`, boss bar, `diamond_path`/`falsifier`/`seer`) **spawns naturally** in
  `tensura:ancient_forest` (biome modifier `laplace_spawn.json`, weight 5) and helps Yuuki in a fight.
- **Own party system** ("squads"): party chat, friendly-fire handling, party-only tasks that need 2 or more members
  online. It is separate from FTB Teams.
- **One board for the whole server.** The board lives in overworld `SavedData` (`tensura_guild_world`). Accepting a task
  takes it off the board for everyone. Defaults: one new task every 28,800 ticks (24 min), an unaccepted task is withdrawn
  after 7 commission days, 60-minute time limit per accepted task.
- **Player data** in NeoForge attachments `tensura_guild:guild_member`, `guild_level`, `guild_task_board`,
  `reputation_coins`, `dwarf_task*`, `guild_signature`, `guild_titles`. Using Tensura's `character_reset_scroll` wipes
  all guild progress (`GuildCharacterResetEvents`).
- **Gamerules:** `showTensuraGuildPrefix` (guild prefix on player names) and
  `applyTensuraGuildLowSuccessRateRewardPenalty`.
- **Commands** (`/tensuraguild`): `guild display enable|disable`, `guild title set`, `guild experience add <targets>
  <amount>`, `reputation_coin add`, `shop refresh`, `dialogue reset`, `task add <id>`, `task refresh`, `task debug
  add|clear`, `dwarf set|clear`. There is no command to remove or set experience, and none to open the board.
- **FTB Quests task types:** `tensura_guild:join_guild`, `complete_guild_task` (rank filter), `complete_dwarf_task`,
  `adventure_experience`.

What can be customised without code [jar] (and the wiki for `required_mod`):

| Want | How | Works? |
| --- | --- | --- |
| No guild structure | Datapack override of `data/forge/tags/worldgen/biome/has_structure/adventurer_guild.json` with `"replace": true, "values": []`, or of `data/tensura_guild/worldgen/structure_set/adventurer_guild.json` | yes; it only matters for newly generated chunks anyway |
| No Laplace | Override `data/tensura_guild/neoforge/biome_modifier/laplace_spawn.json` with `{"type":"neoforge:none"}` | yes (standard NeoForge) |
| Remove a task / shop entry / dwarf task | Override the same JSON path and add `"required_mod": "<a mod that does not exist>"`. The loader skips entries whose required mod is missing (`isRequiredModLoaded`; the wiki confirms it for tasks) | yes, one file per entry **(verify)** |
| Own commissions | New JSON in `data/<ns>/guild_tasks/`, titles/descriptions as lang keys in `kubejs/assets` | yes |
| Disable the Yuuki boss | **No config option.** Only workarounds: cancel damage to `tensura_guild:yuuki_kagurazaka` in KubeJS (`EntityEvents.hurt`), and Tensura mobs would still attack him | partly, workaround |
| Turn off the dwarf map | The map reward is in code. `dwarfTasksForGuildMap` can only be raised (range not read). Without the structure the map prints "No Free Guild was found nearby" | no |
| Read rank/progress in KubeJS | `Java.loadClass('com.tensura_guild.registry.GuildAttachments').GUILD_LEVEL` + `player.getData(...)`: internal API, no events | possible, fragile |
| Write progress from KubeJS | `/tensuraguild guild experience add` (add only) | yes |
| Board at Blumund / Fuze / our boards | Not possible: the board opens only from Yuuki's dialogue, and no command opens it | no |
| Config file | `commissionTimeLimitTicks`, `commissionAutoUpdateTicks`, `commissionWithdrawTicks`, `commissionBoardMaxTasks`, `dwarfTasksForGuildMap`, `shopRefreshDays` | yes |

### 1.2 Feature-by-feature comparison

| Topic | Our design (`world/build/GUILD_DESIGN.md` + `economy/guild.js`, `sidequests/side.js`, `tools/gen_quests.py`, `design/quests/chapter_20..23`) | TenSura Guild 1.0.1.2 |
| --- | --- | --- |
| Registration | At the Blumund branch receptionists (Fuze's branch, canon). Life 2 only, once per soul, card item, stage `ttl.quest.guild.registered` | Via Yuuki after 3 dwarf commissions and a map to a random structure. Yuuki recruiting newcomers is the mod's invention |
| Ranks F-S | 7 ranks on lifetime points (already live), cumulative stages, readable by FTB quests and Easy NPC | 7 ranks on adventure EXP, stored in an attachment our scripts cannot see except through internals |
| Promotion | Points from bounties, side jobs, the 40 sites and FTB rewards. B needs Fuze's interview, A the HQ exam (canon: branches test up to B) | Automatic from its own commissions only. No exams |
| Boards | Physical boxes at 3 guild boards, 3 village boards and up to 15 field posts, each showing that place's work | One GUI, only at Yuuki, shared by the whole server, first come first served |
| Content | Hand-written, place-bound: 40 investigation sites, the jobs of chapters 20-23, 22 bounties, Fuze contracts | 128 generic kill/collect/craft tasks, many with post-ep. 10 targets, 4 that spawn bosses at random coordinates |
| Visibility | Three tiers (open / shown locked one rank ahead / hidden) through FTB fields | Shows everything up to the player's rank. Hiding by story progress is not possible |
| Multiplayer | FTB Teams, per-player stages, "every member signs their own card" | A second party system next to FTB Teams; a shared board where players compete for tasks |
| Life 1 / Life 2 | Guild is Life 2 only (`requireLife2`), Life 1 keeps its village deeds | Has no idea of lives. A Tensura reset scroll wipes the guild record |
| Canon, ep. 10 | Fuze, Kabal's party, the receptionists, Yuuki as a harmless figure at Englassia HQ | A Yuuki boss fight, Laplace in the wild, Yuuki's late-novel skills, a "False Alliance" spoiler, Charybdis/Orc Disaster commissions while the story is at the Kijin naming |
| Rewards policy | Coins + reputation + rank, never power (`design/manas-integration.md` §5(d)) | The reputation shop sells magic tomes, grimoires, Royal Blood, Revival Elixir, daemon cores |
| Worldgen | None (boards are small builds via the bridge) | A random structure plus natural Laplace spawns. Both can be switched off by datapack |
| Maintenance | Our code, tests in `tests/ingame/guild.rcon` | One author, ARR, no source, no issue tracker, no update since 07/08/2026. A Tensura update can break its `MainScreen` hook or the Yuuki AI |

### 1.3 Options

| Option | What it takes | Verdict |
| --- | --- | --- |
| **(a) Our design as planned** | Steps 1-12 of GUILD_DESIGN §7 | **Recommended** |
| (b) Adopt the mod, switch off what does not fit | Datapack: structure off, Laplace off, `required_mod` overrides on about 60 of 128 tasks and the late shop entries, KubeJS damage-cancel on Yuuki, lang overrides for Yuuki's intro and `false_alliance`, Yuuki summoned in the Englassia HQ hall. **Not fixable:** the board exists only at Yuuki (Englassia, about 1,400 blocks west of Blumund). Registration and the F rank would move from Fuze's branch to the grandmaster. There would be a second rank ledger, a second party system, and no place-bound or story-gated visibility | Not recommended |
| (c) Hybrid: its board/UI, our logic | Not possible without Java: no board block, no command to open its screens, no events. Only one-way hooks: our `/ttl guild credit` could also call `/tensuraguild guild experience add`, and FTB quests could use `tensura_guild:complete_guild_task` | Not worth it |

**Recommendation: (a).** The mod is a self-contained loop (Yuuki → a global board → generic commissions → shop) built
for a generated world. Our pack has a hand-built world, a canon timeframe and an existing guild ledger. Adopting it
costs roughly as much as finishing our design (about 60 data overrides plus workarounds). It would still give two rank
systems, a guild that starts at the wrong branch, and boss/spoiler content we can only suppress with a script.

Ideas worth copying into our data (no mod needed): a time limit per accepted commission plus a success-rate penalty
on rewards; a rank-tiered reputation shop that refreshes every N days; party-only commissions (2 or more online); and
"spawn the target at generated coordinates" as a shape for radiant quests (world-state §6.8), but only at our anchors,
never at random coordinates.

If the owner still wants the mod, step 0 is a local boot test (`tools/local.sh`) with the datapack overrides above and
`/tensuraguild task refresh`, then a Life 2 bot through Yuuki's dialogue.

---

## 2. Other Tensura mods and add-ons

Survey: Modrinth API search "tensura" (98 hits), CurseForge search "tensura" with filters Mods + 1.21.1 + NeoForge
(253 hits, all 6 pages read). Only NeoForge 1.21.1 builds are listed below. 1.19.2 or Forge-only projects (Tensura:
Dungeon, Ani's addon, TensuraJS 1.19, TRSS-1.19 etc.) are dropped. Rules applied: CLAUDE.md rule 6 never-add list (Epic
Fight, Better Combat, Tensura: Predation, a second claims/nations/minimap mod, Mekanism); the pregenerated hand-built
world (random structures are a risk); the ep. 10 timeframe; the skill registry (manas-integration: quests never grant
skills, rule-5 approval on unique grants).

### 2.1 Already in the pack (no duplicates suggested)

| Mod | Jar | What it does for Tensura |
| --- | --- | --- |
| Tensura: Reincarnated | `tensura-neoforge-2.0.1.5.jar` | core |
| Great Sage | `greatsage-0.0.7.1.jar` | voice, console, assess, cutscenes |
| Tensura: Not Enough Bosses | `tensura_neb-neoforge-2.0.0.3.jar` | quest bosses (Rimuru, Carrion, Luminous), no natural spawns [page] |
| Tensura Compat: FTB | `tensura_ftb-neoforge-2.0.0.4.jar` | FTB Quests tasks/rewards `ability`, `awakening`, `existence_value`, `spirit`, `race`, `random_ability`; mixins on FTB Quests and subordinates [jar]; no skill griefing in FTB Chunks claims [page] |
| Tensura Compat: Iron's Spells 'n Spellbooks | `tensura_iron_spells-neoforge-2.0.0.0.jar` | Iron's spells ↔ Tensura resistances, existence data [jar] |
| TensuraMoreConfig | `tensuramoreconfigs-0.0.2.jar` | op commands for reincarnation races and skills |

### 2.2 Integrations with mods already in our pack (scope addition)

The reverse check comes first. Which pack mods does Tensura itself integrate with? [jar]: Tensura 2.0.1.5 declares no
optional dependencies. It ships a **JEI plugin** (`compat/JEITensuraPlugin`, categories kiln melting, kiln mixing, mining
station, refining, smithing bench, wood cutting), and JEI is in the pack. Its hard dependencies GeckoLib, SmartBrainLib,
TerraBlender and Architectury are all in the pack. A byte scan of the other 62 jars in `C:\ttl\own-world\server\mods`
found **no third-party mod that references `tensura`**, so every bridge has to come from a separate compat mod.

| Mod (link) | Bridges to (in pack) | MC/loader, deps | Updated, downloads | Licence | How the integration works | Fit / risk | Recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Relics Ring Tensura Compat](https://www.curseforge.com/minecraft/mc-mods/relics-ring-tensura-compat) | Relics 0.12.11 | 1.21.1 NeoForge `[21.1.248,)`; `relics [0.12.8,0.13)` ✓, `tensura [2.0.1.1,2.1)` ✓ [jar] | 19/11/2026, 2.2k CF | MIT [jar] | One mixin on `RingGluttony`: Relics' Ring of the Seven Deadly Sins (present in our relics jar [jar]) no longer changes the Max Aura/Magicule attributes that Tensura reads for EP. Without it, EP swings with hunger (an exploit) [page] | Bug fix, 3.6 KB, no content | **Add** (after a local boot) |
| [Tensura x Artifact Combat](https://www.curseforge.com/minecraft/mc-mods/tensura-x-artifact-combat) | Artifacts 13.2.5 | 1.21.1 NeoForge `[21.1,21.2)`; `artifacts [13.2.5,)` ✓, `tensura [2.0.1.3,)` ✓ [jar] | 12/10/2026, 8k CF | ARR [jar] (source included in the jar) | Race-specific artifact bonuses: umbrella shields ghouls/wights/vampires from the sun, vampiric glove restores magicules for vampires, flame pendant/cloud in a bottle lower fire/flight magicule cost, feral claws for beastfolk, cross necklace for undead [page]; magicule-cost mixins [jar] | Fits; small balance change | **Add with config/balance check** |
| [Tensura: Jade](https://www.curseforge.com/minecraft/mc-mods/tensura-jade) | Jade 15.10.6 | 1.21.1 NeoForge `[21.1.259,)` ✓; `jade`, `tensura`, `manascore` optional, **`mob_info_common [1.0.0-alpha.1,)` required** (new dependency) [jar] | 10/11/2026, 441 CF | LGPL-2.1 [jar] | Jade provider: Tensura race, EP, magicule/aura, abilities in the mob tooltip; block analysis; hides Tensura's own analysis overlay; respects Tensura's analysis gating by default [page] | Very new, tiny user base, pulls in an alpha library. Without gating, players can read any mob's EP | **Owner decision**; trial on local first, keep gating on |
| [Tensura Backpack Expansion](https://www.curseforge.com/minecraft/mc-mods/tensura-backpack-expansion) | Sophisticated Backpacks/Core | 1.21.1 NeoForge; deps Tensura, SB, SC (no versions) [page] | 14/10/2026, 97k CF | none stated | Magisteel/adamantite/hihi'irokane backpack tiers; fixes the backpack path of "Gear Evolution" [page] | More power tiers; written for Gear Evolution, which we do not have | Skip |
| [Tensura EP Scaling](https://modrinth.com/mod/tensuraepscaling) | Sophisticated Backpacks (named compat) | 1.21.1 Fabric/NeoForge [page] | 07/10/2026, 172k MR / 76k CF | ARR | Tools, weapons, backpacks and shields scale and evolve with EP [page] | Changes the gear balance of the whole pack | Skip (owner decision if wanted) |
| [Lightman's Tensura](https://www.curseforge.com/minecraft/mc-mods/lightmans-tensura) | Lightman's Currency 2.3.0.6 | 1.21.1 NeoForge; Lightman's, Tensura, ManasCore [page] | 02/11/2026, 238 CF | LGPL-2.1 (description) | Replaces Tensura coins and pouches with Lightman's coins and wallets and converts every inventory, chunk and villager trade [page] | **Breaks our economy**: `economy.toml` and KubeJS pay in `tensura:bronze/silver/gold/stellar_gold_coin` | Skip |
| [ManasJS](https://modrinth.com/mod/manasjs) | KubeJS | 1.21.1 NeoForge, server only [page] | 04/07/2026, 1.6k MR | Apache-2.0 | KubeJS events for skill obtain/remove, race change, cooldowns [page] | Not needed: our scripts already hook the ManasCore/Tensura Architectury events through `Java.loadClass` (`design/manas-integration.md`) | Skip |
| [TenSuraJS](https://www.curseforge.com/minecraft/mc-mods/tensurajs) | KubeJS | 1.21.1 NeoForge [page] | 10/07/2026, 7.6k CF | none stated | Script custom skills, races, evolutions, starting pools [page] | Bypasses the skill registry's approval design | Skip |
| [Tensura Compat: Open Parties and Claims](https://modrinth.com/mod/tensura-compat-open-parties-and-claims) | (OPAC, not in pack) | 1.21.1 | 01/04/2026, 1.1M MR | ARR | Claim protection against skills | Second claims mod = never-add; FTB Chunks is covered by Tensura Compat: FTB | Skip |
| Bridges to mods we do not have: Ice & Fire, Cataclysm, MineColonies, MCA, Mowzie's, Bosses'Rise, Apotheosis, Ars Nouveau, Nature's Aura, Pixel Map/Xaero/JourneyMap, FancyMenu, Boss Checklist, Epic Fight [page] | — | — | — | — | — | Would mean adding the other mod too; Epic Fight and a second minimap are never-add | Skip |

### 2.3 Tensura content add-ons (NeoForge 1.21.1)

| Mod (link) | Adds | Deps / versions | Updated, downloads | Licence | Canon / timeframe | Worldgen | Recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Tensura: Better Subordinates](https://modrinth.com/mod/tensura-better-subordinates) | Skills tab for subordinates; subordinates learn skills from kills/EP; some need Charybdis cores [page] | `tensura [1.9.3.6,)`, architectury [jar]; 1.2.4 | 11/07/2026, 541k MR / 870k CF | ARR [jar] | Naming and subordinates are the ep. 10 core (Kijin naming). Charybdis cores only exist after the Charybdis chapter, which gates itself | none | **Owner decision, leaning add**: check first that the skill registry (rule 5) only governs players, not tamed entities **(verify)** |
| [TenSura Evolution UI](https://www.curseforge.com/minecraft/mc-mods/tensura-evolution-ui) | Pannable race-evolution tree with stats and conditions on the evolution screen; gear-evolution tooltips [page][jar] | `tensura [2.0.0.1,)` [jar]; NeoForge file `tensura_trepu-1.0.0.2.jar` 14/06/2026 (client mixin) | 708k CF | ARR [jar] | QoL; shows later evolutions (spoiler level like a wiki) | none | **Add (client QoL)** if the owner accepts showing evolution paths |
| [Tensura Skill Wiki](https://www.curseforge.com/minecraft/mc-mods/tensura-skill-wiki) | Offline in-game wiki of skill modes, searchable [page] | client only, deps not listed [page] | 15/11/2026, 789k CF | none stated | spoiler-level info | none | Optional (client) |
| [Tensura Kiln Boost](https://modrinth.com/mod/tensura-kiln-boost) | Mithril/orichalcum kilns melt 4×/8× faster, configurable [page] | NeoForge 1.21.1, requires Tensura [page]; 1.0.2 | 11/05/2026, 1.5k MR | ARR | neutral | none | Optional (balance call) |
| [TensuraVisibleOres](https://modrinth.com/resourcepack/tensuravisibleores) / [TR Sakura Replace Cherry](https://modrinth.com/resourcepack/tr-cherry-replace) | Resource packs: brighter magic ore / sakura textures on vanilla cherry [page] | client RP | 04/2026 / 07/2025 | ARR | cosmetic | none | Optional, client-side choice |
| [Tensura: Unique Monsters](https://modrinth.com/mod/tensura-unique-monsters) | Larger, stronger "unique" variants that spawn in the world; Appraisal Eye skill; spawn chance and dimension blacklist [page] | 1.21.1 | 23/03/2026, 15k MR / 739k CF | ARR | not canon; overlaps L2 Hostility | natural spawns (no worldgen) | Skip (owner decision if more threat is wanted) |
| [Tensura: Mysticism](https://modrinth.com/mod/tensura-mysticism) | Many new races (spider, scorpion, wasp, wyrm, phantom, lesser angel/spirit, ...) and skills [page] | 1.21.1 | 26/09/2026, 1.26M MR / 2.1M CF | ARR | non-canon races; changes the reincarnation roll | unknown | Skip by default (owner decision; flagged earlier in `paths-necro-artificer.md` §9 as "only if we need its races") |
| SlimeThrone Extras, TR Addon, Ascension, Arcane, Virtuoso, Starlight, Oozy Codex, Origins, Mortal Cultivation, Blensura, Tensura Extra | race/skill/item expansions [page] | 1.21.1 | various 2026 | ARR mostly | non-canon; extra unique skills conflict with the skill registry | some (SlimeThrone: Lootr barrels in Charybdis caves) | Skip |
| KumoDesu, No Game No Life, Overlord/JJK/Re:Zero/DxD/Fate/Solo Leveling skill packs | crossover races and skills [page] | 1.21.1 | — | ARR | off-canon crossovers | — | Skip |
| Tensura-Plunder, Tensura Plundering, Skill Obtain, Tensura skill books, ReVoice of the World | skill theft / skills from kills, books or AI rules [page] | 1.21.1 | — | ARR | same problem as the never-add Tensura: Predation (bypasses the skill registry) | — | Skip |
| [Beyond Adventures](https://modrinth.com/mod/tensura_beyond_adventures) | Day-scaled missions, contracts, currency; missions tied to Rimuru, Hinata and Luminous unlock skills [page] | 1.21.1 Fabric/NeoForge | 12/08/2026, 819k MR | ARR | grants skills; Hinata/Luminous are far beyond ep. 10 | none stated | Skip (also a rival quest system) |
| [Tensura: All The Adventure](https://www.curseforge.com/minecraft/mc-mods/tensura-all-the-adventure) | Adventurer's Guild F-SS, about 300 contracts, wave promotion trials, a guild market, Soul Memory and Reincarnation Legacy across resets, a "Mirror Trial" colosseum; optional FTB Quests tasks [page] | 1.21.1 NeoForge; alpha 0.0.0.5 | 11/10/2026, 13.5k CF | none stated | a second guild and a second reset/legacy system next to our two-lives design | colosseum (category "Dimensions") | Skip |
| [TenSura boss structure](https://www.curseforge.com/minecraft/mc-mods/tensura-boss-structure), [Tensura: Magic Growth](https://www.curseforge.com/minecraft/mc-mods/tensura-magic-growth) | random boss structures / magic geodes and ore growth [page] | 1.21.1 | 08/2026 / 04/2026 | — | — | **random worldgen** on our pregenerated, hand-built world | Skip |
| TensuraMilimBoss, TensuraLeonBoss, Tensura All The Bosses, Reincarnated Bosses | demon-lord and extra bosses [page] | 1.21.1 | 2026 | — | Milim/Leon are after ep. 10; at most later-era content behind story gates | some spawn eggs/structures | Skip now |
| [Tensura Immersion](https://www.curseforge.com/minecraft/mc-mods/tensura-immersion) | Goblin village dialogue, direwolf invasions, beast horn [page] | needs Tensura Reincarnated Nightmares (large add-on), beta 0.4.6 | 04/09/2026, 5.5k CF | none stated | the direwolf raid is canon but before ep. 10 (Tempest already exists) | village events | Skip |
| [Tensura Race Spawn Settings](https://modrinth.com/mod/tensura-race-spawns) | spawn dimension/biome/structure per race (config) [page] | 1.21.1 NeoForge | 15/06/2026 | GPL-3.0 | — | — | Skip: duplicates our reborn arrival (`life/`) |
| Kingdoms & Factions, Tensura Nations, Chunks/Teams Integration (for Elite Tensura) | nations, claims, wars [page] | 1.21.1 | 2026 | — | — | — | **Never-add** (second claims/nations) |
| Nightmare's TR Lag Begone, Tensura: Bug Fixes, Tensura: Optimizations | performance/bug fixes [page] | 1.21.1; target Tensura version not stated; Lag Begone is from 25/04/2026, older than our 2.0.1.5 | 492k / 3.6k / 3.3k CF | none stated | — | — | Skip; revisit only for a concrete lag or bug |
| Tensura: Voice, Voice Cast, Voice Incantation | voice-of-the-world sounds, voice casting [page] | client | 2026 | ARR | overlaps Great Sage's voice | — | Skip |

Structure packs, Tempest/Jura builds and Easy NPC skins: none found as NeoForge 1.21.1 mods or packs on CF/Modrinth.
A web search for Easy NPC Tensura skins found only unrelated pages. The pack keeps its own builds (`blueprints/`, the
bridge) and skins (`tools/gen_skins.py`).

### 2.4 Shortlist

1. **Relics Ring Tensura Compat**: a bug fix for a real EP exploit with a mod we ship; MIT; versions verified.
2. **Tensura x Artifact Combat**: small, race-flavoured synergy with Artifacts; versions verified.
3. **TenSura Evolution UI**: client QoL for the evolution screen.
4. **Tensura: Better Subordinates**: fits the naming arc, but check the skill registry first.
5. **Tensura: Jade**: useful, but very new and brings an alpha library; trial only.

Everything goes through `/add-mod` and a local `tools/local.sh test all` run before staging.

---

## 3. Needs the owner's decision

| # | Question | Recommendation |
| --- | --- | --- |
| M1 | Guild: our design (a) or the TenSura Guild mod (b/c)? | **(a)**, mod stays rejected (GUILD_DESIGN §1.1 stands, now backed by the jar) |
| M2 | Add Better Subordinates (subordinates learn skills)? | Yes if the skill-registry check passes |
| M3 | Any race/skill expansion (Mysticism etc.)? | No (canon and skill registry) |
| M4 | Spoiler tolerance for Evolution UI / Skill Wiki / Tensura: Jade (they show evolution paths and EP) | Evolution UI yes; Jade with Tensura's gating on |
| M5 | Client resource packs (visible ores, sakura) as optional files | Optional, players choose |

Not available this session: CurseForge's `allowModDistribution` flag (needs an API key), TenSura Guild's rank EXP
thresholds (bytecode constants), whether Better Subordinates' skill grants pass our registry, and the Unique Monsters
spawn list. Each is marked **(verify)** above.

## 4. Tensura Boss Structure

Research only, 25/11/2026, for Yasuke (found via 9minecraft, a re-upload site; nothing was taken from there). Nothing in
`pack/` changed, nothing installed. Jar read as files only, never run (scratchpad `tbs/`, `tensura_boss_structure-1.0.3.3.jar`).
Earlier verdict in §2.3 ("random worldgen, skip") is confirmed and now backed by the jar.

**Verdict: reject (re-checked 25/11/2026 against Yasuke's rule "only the structures", see 4.6).** The fallback below does NOT meet that rule.

### 4.1 Facts

| Item | Value | Source |
| --- | --- | --- |
| Official page | https://www.curseforge.com/minecraft/mc-mods/tensura-boss-structure (CF id 1448822). **Not on Modrinth** (API search: 0 hits) | [page] |
| Author | AblazeAQZL (same one person as TenSura Guild, Evolution UI, Skill Wiki) | [page] [jar] |
| Licence | Conflict: CF page says All Rights Reserved, `neoforge.mods.toml` says `MIT`. Treat as ARR. Packwiz only links to the jar, fine as long as CF allows third-party downloads; `allowModDistribution` was **not checkable** without an API key, `packwiz cf add` reports it **(verify)** | [page] [jar] |
| Build | NeoForge file `tensura_boss_structure-1.0.3.3.jar`, file id 8614357, 10/08/2026 (3.5 months old, 11 releases since 30/01/2026). Also a Fabric file and an old 1.19.2 Forge build | [page] |
| Compatibility | NeoForge `[21.1.213,)`, MC `[1.21.1]`, `tensura [2.0.1.1,)` (we have 2.0.1.5). `tensura_neb` is **optional in the jar** although the CF page says required; we ship it anyway (2.0.0.3). 6 mixins, priority 1500: `MixinStructureTemplate`, `JigsawPlacementPlacerMixin`, `OtherworlderPoolElementMixin`, `StructureTemplatePoolAccessor`, `ElementalColossusSpawnerMixin`, `AccessorStructureProcessor`. Metadata fits; a boot test is needed **(verify)** | [jar] |
| Downloads | 913,788 on CF, but the file list adds up to about 25,000 (the total is probably inflated by modpack installs) | [page] |
| Config | No config file. Everything is datapack JSON | [jar] |

### 4.2 Content and generation

Six jigsaw structures, all `random_spread`, spacing 200 chunks, separation 50, step `surface_structures`, overworld only,
no config switch. Each has a `boss_spawner` block in the NBT (so the boss appears when a player comes near).

| Structure | Size (x, y, z) | Biomes | Boss/spawner in NBT |
| --- | --- | --- | --- |
| `rimuru_ogre_fight` | 47 × 35 × 33 | plains, forests, taiga | `tensura_neb:rimuru_ogre_fight` (NEB boss) |
| `hinata_church` | 19 × 64 × 48 | plains, forests, taiga, meadow | Hinata Sakaguchi (spawner) |
| `night_rose` | 101 × 103 × 94 | plains, forests, taiga, meadow | not identified (black spider and ant/armoursaurus gear seen) |
| `orc_disaster_temple` | 104 × 60 × 102 | desert | not identified (orc disaster; many resistances) |
| `beast_kingdom_of_eurazania` | 160 × 82 × 146 | desert, badlands | `tensura_neb:carrion` (NEB boss) |
| `shizhu_school` | 21 × 66 × 107 | plains, forests | not identified (Shizu-related; skill/EP storage) |

Side effects beyond the six structures [jar]:

- Adds an `otherworlder` house to the **vanilla village pools** (plains, taiga) through a mixin, so every random village
  can get one. Our dwarf-village switch-off is about Tensura's own structures; this is a second, separate way for an
  unwanted structure to show up. Whether our vanilla villages are off was **not checked (verify)**.
- A global loot modifier (`slime_summon_in_chests`) adds an item to many vanilla chests (dungeon, mineshaft, desert
  pyramid, ...). Item not identified.
- A Master Cartographer trade sells maps to the structures (not changeable without a mixin or KubeJS trade edit).

### 4.3 Fit

| Question | Answer |
| --- | --- |
| Lore, ep. 10 (just after the Kijin naming) | Poor. Hinata, Carrion's Beast Kingdom, the Orc Disaster and Shizu's school are later or off-timeline, and the Rimuru/ogre fight is the very scene that already happened. The structures are generic arenas, not placed to the map |
| Random worldgen on a pregenerated, hand-built map | Only new chunks would get structures, but our Life 2 world grows and `exclude.png`-masked builds need protection. Six big footprints (up to 160 × 146) in biomes we already designed |
| Overlap with Tensura's own bosses | Rimuru and Carrion duplicate Tensura: Not Enough Bosses, which we already use for quest bosses without natural spawns |
| Can worldgen be switched off? | Yes, by datapack (4.4). The structures stay registered, so `/place structure tensura_boss_structure:<name> x y z` still works through the build bridge. The village `otherworlder` mixin and the loot modifier are **not** covered by this and need separate handling |

### 4.4 Risks

- **Performance:** big structures with jigsaw mixins at priority 1500 over `StructureTemplate` and jigsaw placement. These
  hit every structure we place with `/place structure` (landmarks pipeline, decisions 18/11/2026). Risk of a changed
  placement result or a slow chunk **(verify)**.
- **Griefing/balance:** Hinata and the orc/Beast Kingdom bosses are far above ep. 10 power; loot from them bypasses our
  reward policy (coins, reputation, never power).
- **Maintenance:** one author, ARR/MIT conflict, no changelog, a Tensura update can break the spawner blocks.

### 4.5 If the owner still wants it

```
packwiz curseforge add https://www.curseforge.com/minecraft/mc-mods/tensura-boss-structure
```

Check that it picks the NeoForge file (8614357), then `python tools/validate.py`. Turn random worldgen off in
`pack/datapacks/ttl-overrides` (must load after the mod; confirm with `/datapack list`). Six files named
`data/forge/tags/worldgen/biome/has_structure/<name>.json` for `rimuru_ogre_fight`, `hinata_church`, `night_rose`,
`orc_disaster_temple`, `beast_kingdom_of_eurazania`, `shizhu_school`, each containing:

```json
{ "replace": true, "values": [] }
```

Alternative with the same effect: override `data/tensura_boss_structure/worldgen/structure_set/<name>.json` with
`"structures": []`. Then place by hand at chosen anchors: `/place structure tensura_boss_structure:<name> <x> <y> <z>`,
add the builds to the exclude mask. Still to solve before it can ship: the village `otherworlder` pool entry and the
chest loot modifier (both **verify**), and the cartographer maps (point to nothing once the tag is empty).

### 4.6 "Structures only" check (25/11/2026, official CF jar, sha1 14f67001..., same as the 9minecraft copy; not run)

`packwiz curseforge add` in a scratch copy of pack/ accepted it as `metadata:curseforge` (CF allows third-party download). Jar read as data.

| # | Check | Result |
| --- | --- | --- |
| 1 | Random worldgen removable by datapack | PASS. 6 `structure_set` files (random_spread) and 6 `forge:has_structure` tags can be overridden empty |
| 2 | Village otherworlder house removable | **FAIL.** `ServerStartingHandler.onTagsUpdated` (TagsUpdatedEvent) adds `tensura_boss_structure:otherworlder` to `minecraft:village/plains/houses` and `village/taiga/houses` in code at every server start; `JigsawPlacementPlacerMixin.forceOtherworlderPool` hard-codes the pool swap. A template-pool override is applied before the event and does not remove it |
| 3 | Chest-loot modifier disableable | PASS (override `data/neoforge/loot_modifiers/global_loot_modifiers.json` with `entries: []`) |
| 4 | 6 mixins only support structures | **FAIL.** `ElementalColossusSpawnerMixin` hooks Tensura entity target checks; `MixinStructureTemplate` changes waterlogging for every structure template (also ours and vanilla); `JigsawPlacementPlacerMixin` and `OtherworlderPoolElementMixin` act on vanilla villages. None can be switched off |
| 5 | Spawners only inside the structures | **FAIL.** Registers `SlimeKingSummonItem`, `StructureMapItem`, `BossSpawnerBlock`, and code handlers `VillagerTradeHandler` (Master Cartographer sells maps) and `SpawnerRespawnHandler`, all outside datapack control |
| 6 | Distribution | PASS |

Failing 2, 4 and 5: not added. Only way to get just the structures is to copy the NBT files out of the jar, which is not allowed (ARR on CF).

---

## 5. Akashic Records picks: Lootr, FancyMenu, Quests Additions, Traveler's Titles, Waystones (25/11/2026)

Approved by Yasuke. Checked on the Modrinth API and CurseForge widget, 25/11/2026; jars read as data. Boot test: Lootr and Waystones (the others are client-side and a dedicated server does not load them).

| Mod | Verdict | Version, side | Licence and dependencies | Config and notes |
| --- | --- | --- | --- | --- |
| **Lootr** (Modrinth `EltpO5cN`) | **added** | `1.21.1-1.11.38.127`, side both (the server needs it for the containers, the client for the textures) | All Rights Reserved; Modrinth distributes it, the pack only links. No dependencies | `pack/config/lootr-common.toml`: `[whitelist] loot_table_blacklist` = `tensura:chests/goblin_tower`, `tensura:chests/oak_goblin_village`. Our hand-placed builds (bridge programs, receipts) use plain `Items` NBT, never a `LootTable`, so Lootr ignores them: adventure sites keep their fixed contents (per-player loot there would need loot tables first; **not** the case today). Only containers with a loot table convert: vanilla/Tensura/Towns and Towers structures from worldgen, and chunk-loaded unopened loot chests in already generated chunks. The only scripted loot-table containers are the two Tempest goblin chests (`life/tempest.js extras`, `generated/tempest_extras.js`) inside the protected Tempest box; blacklisting both tables keeps them ordinary chests. Side effect: natural Tensura goblin villages using the same two tables stay shared. `data.js` "table" entries are our own reward rolls, not containers. No script in `pack/kubejs` reads or replaces chest blocks. Not verified in game: whether already generated unopened chests convert on chunk load (**verify** with a Tensura structure) |
| **FancyMenu** (`Wq5SjeWM`) + Konkrete (`J81TRJWm`, Apache-2.0) + Melody (`CVT4pFB2`, MIT) | **added, no layout yet** | `3.11.0-1.21.1-neoforge` (Konkrete 1.9.9, Melody 1.0.10), all side client | DSMSLv3.1 (Keksuccino, allows modpack use; read the licence text before any redistribution of the jar). Required libs: Konkrete, Melody | **TODO (art):** no layout shipped. A layout file is written by FancyMenu's in-game editor and the format cannot be authored or checked offline here; we also own no title art (repo has block textures and NPC skins only, no logo). Do not use anime screenshots or Tensura art. Plan: make a minimal layout in the editor (dark background in house blue `#1D71B8`, our name as text, Singleplayer/Multiplayer/Options/Quit) and commit `config/fancymenu/customization/*.txt`. Until then the vanilla title screen shows |
| **Quests Additions** (CF 580129) | **skipped** | Newest file `questsadditions-1.4.7` (19/12/2024) is **1.20.1 Forge only**; no 1.21.1 NeoForge build on CurseForge or Modrinth (search empty) | | Nothing to check against FTB Quests 2101.1.39. Re-check if a 1.21 port appears. `tools/gen_quests.py` plus KubeJS cover our tasks and rewards today |
| **Traveler's Titles** (`JtifUr64`) + YUNG's API (`Ua7DFN59`) | **added, dimension titles only** | `1.21.1-NeoForge-5.1.3` (YUNG's API 5.1.9), side client (Modrinth: server unsupported) | LGPL-3.0; requires YUNG's API (declared `required` in `neoforge.mods.toml`) | Triggers are **biome- or dimension-based** and the title text comes from lang keys `travelerstitles.<namespace>.<path>`. Our 25 regions are painted from shared vanilla biomes (`biome.png` palette: plains, forest, meadow, windswept hills in 15+ nations), so a biome title would say "Plains", not "Kingdom of Falmuth". Only `tensura:ancient_forest` (Jura core) is unique, which is too little. Biome titles are therefore **off**; dimension titles are on with our names in `pack/kubejs/assets/travelerstitles/lang/en_us.json` (KubeJS ships `assets/` as a client resource pack): The World of Tensura, The Mortal Realm / Nether / End, The Spirit Domain / Corridor, Walpurgis. Config `pack/config/travelerstitles-neoforge-1_21.toml` (file name read from the jar; key names `[biomes] enabled`, `[dimensions] enabled` read from the config class, **not seen in a client run**). Region names ("Raja", "Armed Nation of Dwargon", ...) need a position-based title (a KubeJS `/title` from `canon_regions.json` polygons); not built, **open** |
| **Waystones** (`LOpKHB2A`) + Balm (`MBAkmtvl`) | **added** (fifth pick, Yasuke) | `21.1.47+neoforge-1.21.1` (Balm 21.0.67), side both (server needs both for the blocks and the cost rules) | All Rights Reserved; Modrinth distributes it, the pack only links. Requires Balm (also ARR) | Defaults for crafting, village and wild generation, warp stones and scrolls. `pack/config/waystones-common.toml` `[teleports] warpRequirements` (config file name from Balm's `-common.toml`; list syntax read from the jar's `DEFAULT_WARP_REQUIREMENTS`, **not yet seen to load**: check the boot log): default XP rules kept (1 level per 100 blocks, 27 between dimensions, scrolls/plates/global free of XP) **plus** a coin cost, because the config supports item requirements: `scaled_add_item_cost(distance, tensura:bronze_coin, 0.01)` (1 bronze per 100 blocks, 1000 blocks = 1 silver), 30 bronze between dimensions, cap 60 bronze, scrolls/global/fleeting memorials free of coins; **warp plates and the inventory button pay coins** (otherwise a permanent free network). Coin item from `design/data/economy.toml [coins.item]` (Tensura bronze coin, 1 gold = 100 bronze); no market script reads it, so the wallet stays Tensura's. Worldgen: wild waystones are placed *features* (not structures), so the `ChunkGeneratorMixin` exclusion mask (`exclude.png`: site boxes, road corridors, Dwargon cavity) does **not** cover them; village waystones are template-pool additions inside villages and are covered. The pack is pregenerated, so only new chunks matter. A wild waystone (about 1x1x3 blocks) could land on a build only in a chunk that was not generated before the build; Lithostitched is absent, so the "guaranteed village waystone" modifiers are inert. Open: if a stray one appears, `wildWaystonesDimensionDenyList` or `chunksBetweenWildWaystones` can switch wild ones off. Region titles above: Waystones also integrates with Traveler's Titles (a title when you reach a waystone) |

## Sources

- TenSura Boss Structure: https://www.curseforge.com/minecraft/mc-mods/tensura-boss-structure · https://api.cfwidget.com/minecraft/mc-mods/tensura-boss-structure ·
  jar `https://mediafilez.forgecdn.net/files/8614/357/tensura_boss_structure-1.0.3.3.jar`
- TenSura Guild: https://www.curseforge.com/minecraft/mc-mods/tensura-guild · https://api.cfwidget.com/minecraft/mc-mods/tensura-guild ·
  https://github.com/AQZL/Tensura-Guild/wiki · jar `https://mediafilez.forgecdn.net/files/8594/606/tensura_guild-1.0.1.2.jar` (SHA-1 2ae71651b98dc428c0ce39708706b9101b464f2b)
- Modrinth search: https://api.modrinth.com/v2/search?query=tensura&limit=100 and the `/v2/projects` and `/v2/project/<slug>` pages of each mod above
- CurseForge search: https://www.curseforge.com/minecraft/search?search=tensura&version=1.21.1&gameVersionTypeId=6&class=mc-mods (pages 1-6)
- CF widget pages: tensura-all-the-adventure, tensura-jade, lightmans-tensura, relics-ring-tensura-compat, tensura-x-artifact-combat, tensurajs,
  tensura-evolution-ui, tensura-immersion, tensura-backpack-expansion, nightmares-tr-lag-begone, tensura-skill-wiki (`https://api.cfwidget.com/minecraft/mc-mods/<slug>`)
- Jars inspected: tensura_guild 1.0.1.2, tensura_jade 1.1.1, artifact-x-tensura 1.2.1, relics-tensura-ep-compat 1.1.1,
  tensura_better_subs-neoforge 1.2.4, tensura_trepu 1.0.0.2; pack jars in `C:\ttl\own-world\server\mods`
