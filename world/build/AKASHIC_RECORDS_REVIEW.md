# Akashic Records of Tensura: review for OCS Tensura: Two Lives

Research only, 25/11/2026, for Yasuke. Nothing in `pack/` was changed or downloaded. Pack source: CurseForge `akashic-records-gg`.

Markers: **[page]** read on the CurseForge page or its Files tab · **[modlist]** read on `modlist.akashicrecords.gg` (the pack's own list, loaded from `modlist.html`) · **[mr]** Modrinth API search, 25/11/2026 · **(verify)** not confirmed, check before use.

---

## 0. Verdict in five lines

1. **It is a 1.19.2 Forge pack, not 1.21.1.** Every file (16 of 16) is 1.19.2. The page says 1.21.1 is "incoming" [page]. Almost none of its mods can be taken over directly; what we can take is **ideas**.
2. It is a big kitchen-sink RPG pack (300+ mods, 2,000+ quests, 600+ skills, 50+ races) around a community-built capital city with series NPCs. Our design (two lives, Karma, downtime, subordinates, ledger) is narrower and more systemic; they are not competing.
3. There is **no server pack** in the Files tab; the "official server" is "launching soon" [page].
4. Most worth borrowing as ideas: a **rule-changing progression layer (Akashic Will)**, **repeatable quests with a daily/weekly rhythm (AR:LOOP / Re:Peatable)**, a **separate public mod-list site**.
5. Most 1.21.1 NeoForge candidates sit outside their list: they come from the same ecosystem (see section 3).

---

## 1. What it is

| Item | Value | Source |
| --- | --- | --- |
| Title | "[Mega update] Akashic Records of Tensura [City + Tensura NPCs]" | [page] |
| Author | miskosiska (project owner); also author of the "ARoT" patch mods in the pack (see section 2.4) | [page][modlist] |
| Minecraft / loader | 1.19.2, Forge. 1.21.1 announced as "incoming", no file yet | [page] |
| Latest release | 2.0.1 on 07/06/2025 (85,7 MB); 2.0.0 on 06/06/2025; first release 06/12/2024; 16 files | [page] |
| Downloads | about 209K project total; 2.0.1 alone 183K. A second source says about 182K or 102K (inconsistent; use the CurseForge figure) | [page] |
| Last update vs today | 07/06/2025, so about 5,5 months before today (25/11/2026): the 1.21.1 announcement has not materialised in the file list (verify on Discord) | [page] |
| Theme | Tensura (Tensura: Reincarnated 1.19.2 by ManasMods) as base, plus a Capital City of Akashic (community build), series characters as NPCs, "standalone RPG" | [page] |
| Scale claimed | 300+ mods, 2,000+ quests, 600+ skills, 50+ races, 500+ evolutions, 10+ dimensions | [page] |
| Server pack | Not in the Files tab; official server "launching soon" | [page] |
| Licence / status | Unofficial fan pack, "no affiliation with the rights holders" | [page] |
| Not found | A public GitHub repo, a Modrinth page, YouTube or Reddit threads with specifics. Web search returned only the CurseForge page and index sites. CurseForge API mirrors (modpackindex, spot.gg) returned 403 | verify |

### Named systems on the page [page]

| System | What the page says | Likely implementation (our reading, unverified) |
| --- | --- | --- |
| Akashic Will | "Rules that change with progression" | Probably KubeJS/Global GameRules or datapack-driven stage rules (Global GameRules, KubeJS and Paxi are in the list) |
| Survival | Temperature and thirst (Tough As Nails) | Tough As Nails plus a compat patch (ARoT - Tensura TAN compat) |
| Economy | "Mike's Finances" (the page); the list shows **SDM Shop**, **SDM Economy**, **Simple Shops** | Shop and economy mods with a server currency |
| Adventurers Guild | Ranks | Probably FTB Quests chapters plus the repeatable system |
| Re:Peatable / AR:LOOP | Repeatable quests, summons, items | FTB Quests + Quests Additions + KubeJS (not confirmed) |
| Path of Ascendance | Endgame content | Unknown |
| Questlines | Vanilla, Create ("magitech" backbone), MineColonies, Ice and Fire, Apotheosis | FTB Quests (2,000+ quests), FTB Quest Localizer |
| Extras | Dwarven Marketplace, Bestiary, True Dragons, Dungeon, Enigmatic addons; crossovers Ash of Sin, Arachne, Sovereign's Game | Mostly add-on mods in the list |

---

## 2. Mod list comparison

The list [modlist] has about 340 entries (347 lines of names read). Below it is grouped; entries are by display name. "1.21.1 NeoForge?" is from Modrinth search [mr] and is only a hint: CurseForge-only versions can exist (verify before use).

### 2.1 Tensura and Tensura-adjacent mods they have that we do not

| Mod (author) | What it does | 1.21.1 NeoForge? | Licence [mr] | Verdict | Why |
| --- | --- | --- | --- | --- | --- |
| Tensura: Dungeon (TRBeyond) | Dungeon structures, mobs, equipment | Modrinth: forge only, no 1.21.1 tag; 373K downloads (verify on CF) | ARR | **reject** | Random structures on our hand-built world; already dropped in MODS_RESEARCH §2 |
| Tensura: Shadowfall (FadedOrder) | Magic and mechanics add-on | no 1.21.1 tag | MIT | **reject** | No 1.21.1 build; adds non-canon content |
| Tensura: KumoDesu (HolyProvidence) | Kumo Desu ga crossover races and skills | yes (Fabric/Forge/NeoForge), 435K | ARR | **reject** | Off-canon crossover; skill registry (golden rule 1) |
| Tensura: True Dragons (Dranyas0) | Dragons add-on | not found on Modrinth (verify on CF) | unknown | **reject** | Dragons do not belong in ep. 10; Mortal End dragon fight already in `ttl-portals` |
| Tensura: Creation (Leomon77) | Creation magic content | no 1.21.1 tag | MIT | **reject** | Not on 1.21.1 |
| Tensura: Stellar Prism (RadientFox) | Magic/mechanics | no 1.21.1 tag | MIT | **reject** | Not on 1.21.1 |
| Tensura: Mysticism (Memoires) | Many new races and skills | yes, 1.26M | ARR | **reject** | Already judged in MODS_RESEARCH §2.3 (M3: no race expansions) |
| Tensura:No Game No Life (AblazeAQZL) | Crossover skills | yes, 9K | ARR | **reject** | Off-canon |
| Tensura Reincarnated Nightmares | Large add-on (needed by Tensura Immersion) | not found on Modrinth | unknown | **reject** | Same reasoning as MODS_RESEARCH §2.3 |
| Tensura: Reincarnated Addon (dominickwd04) | Equipment/magic add-on | yes, 358K | ARR | **reject** | Extra uniques and gear bypass the skill registry |
| Ani's Tensura Add-on (Stellarize) | Add-on | no (1.19.2) | unknown | **reject** | 1.19.2 only |
| Ash Of Sin: Overlord - Tensura (Windrinn) | Overlord crossover | not found | unknown | **reject** | Off-canon |
| L2TenSura (AblazeAQZL) | L2 library bridge | not found | unknown | **reject** | Not needed |
| BTRUltima - Tensura (NotBonni) | Add-on | not found | unknown | **reject** | Unknown scope |
| TensuraAIFix (NotWindx) | AI bug fix | not found | unknown | **consider only if a concrete AI bug shows** | Tensura 2.0.1.5 is newer than the 1.19.2 fix |
| Shin's Tensura Race Models | Race models | no 1.21.1 tag | ARR | **reject** | Not on 1.21.1; our races use our own skins |
| Create: New Tempest (LostFromSleep) | Tempest-themed Create content | Original: no tag. "Anna's Create : New Tempest" has 1.21.1 NeoForge (1.8K) | MIT / ARR | **consider (low)** | Only if we adopt a Create-for-Tempest industry (T9 signature industries). Check overlap with our own Create use |
| Tensura Compat: Open Parties and Claims | Claims guard | 1.21.1 | ARR | **reject** | Second claims mod is on our never-add list |
| Tensura Compat: Iron's Spells, Not Enough Bosses | | | | **already have** | In our pack |

### 2.2 Systems and economy mods

| Mod | What it does | 1.21.1 NeoForge? | Licence [mr] | Verdict | Why |
| --- | --- | --- | --- | --- | --- |
| SDM Shop (Sixik) | In-game shop GUI with a currency, configurable | yes (Fabric/Forge/NeoForge), 2.0M downloads | AFL-2.1 | **consider (low)** | We already have Lightman's Currency plus our own `economy.toml`. Only worth a look as a model for a shop menu, not as an addition |
| SDM Economy (Sixik) | Economy backend for SDM Shop | not found on Modrinth (verify on CF) | unknown | **reject** | Second economy next to ours |
| Simple Shops (wolforce) | Chest shops | not checked (verify) | unknown | **reject** | Would clash with ECONOMY_POLITICS design |
| Quests Additions (NaturaSpell) | More FTB Quests task/reward types | not checked (verify; 1.21.1 build unknown) | unknown | **consider** | Could fill gaps in FTB Quests tasks; first check whether our own `gen_quests.py` can do it with KubeJS |
| FTB Quest Localizer | Translates quest text | n/a | | **reject** | We write Dutch/English ourselves |
| FTB Essentials, FTB Backups 2 | Server commands (homes, warps), backups | 1.21.1 builds exist for FTB mods (verify) | FTB licence | **consider (low)** | FTB Backups 2 is a decent backup answer if our server image has none; ask Yasuke how backups run now |
| Gateways to Eternity (Shadows_of_Fire) | Wave-based gateway fights | yes for 1.21.1 (verify) | | **consider (low)** | Could stage the Mortal End or guild trial waves; overlaps `ttl-portals` |
| Apotheosis, Apothic Curios, Placebo | Loot affixes, gear overhaul | exists for 1.21.1 (verify) | | **reject** | Rebalances all gear; conflicts with L2 Hostility |
| MineColonies, Structurize, BlockUI, Domum Ornamentum, TownTalk, JadeColonies | Colony sim | 1.21.1 exists | | **reject** | We have COLONY_LITE.md (own design) |
| Tough As Nails (TheAdubbz) | Temperature and thirst | 1.21.1 build exists (verify) | | **reject** | Hardcore Life 1 does not need it; adds friction for ten players. Revisit only if Life 1 needs survival pressure |
| Ice and Fire family (Citadel, Spartan Weaponry: Ice and Fire, Patcher, Spellbooks) | Dragons and gear | 1.21.1 exists (verify) | | **reject** | Out of theme; MODS_RESEARCH §2.2 already skipped bridges |
| Better Combat | Combat | | | **reject, never-add (CLAUDE.md rule 6)** | |
| Open Parties and Claims, Xaero's Minimap/World Map | Claims and maps | | | **reject, never-add** | We have FTB Chunks |
| Mowzie's Mobs, Alex's Mobs, Bosses of Mass Destruction, L_Ender's Cataclysm, Deeper and Darker | Mobs, bosses, dimensions | most have 1.21.1 builds (verify) | | **reject** | Random mobs and structures on a hand-built world; overlap with Tensura NEB and L2 Hostility |
| Create addons (Liquid Fuel, Diesel Generators, Stuff 'N Additions, Crafts & Additions, Copycats+, More Copycats, Ore Excavation, Kitchen Must Grow) | Create expansion | partly | | **reject** | Create is in our pack; adding addons is scope creep. Copycats+ could be an exception for builders (verify) |
| Waystones, Carry On, Backpacked, Mighty Mail | Travel, carrying, bags, mail | Waystones and Carry On have 1.21.1 builds | | **consider (low): Waystones** | Would undermine our portal and travel design (GR rules); only if travel is a pain point. Others reject (we have Sophisticated Backpacks) |
| Lootr | Per-player loot | yes | | **consider** | Tensura: SlimeThrone Extras uses it for Charybdis cores; fits a 10-player server where chests are shared. Check against our loot design |
| Simple Voice Chat | Proximity voice | yes, 1.21.1 | LGPL-style | **consider** | Strong fit for a 10+ player RP server; client+server; very small footprint. Not in our pack |
| Polymorph, FastSuite/FastWorkbench, Crafting Tweaks | Recipe QoL | partly | | **reject** | Not needed |

### 2.3 Structures and world

| Mods | Verdict | Why |
| --- | --- | --- |
| Terralith, Regions Unexplored, Tectonic, Geophilic, Incendium, YUNG's family, MNS/MVS/MES Moog structures, Explorify, Structory, Sky Villages, Sparse Structures, When Dungeons Arise | **reject** | Our world is pregenerated and hand-built; random structures are a risk (MODS_RESEARCH §2 rule) |
| Towns and Towers | **already have** | In our pack (their ARoT patch for it shows the same mod is used) |
| Loot Integrations family (someaddon) | **reject** | Only needed with those structure mods |

### 2.4 The "ARoT" patch mods (by miskosiska) [modlist]

Eight small bridge mods, all 1.19.2 and not found elsewhere: `ARoT - Azurelib`, `Tensura TAN compat`, `ChoiceTheorem's Overhauled Village`, `Apotheosis`, `Cataclysm: Spellbooks`, `ManasPatch`, `Decopot fix`, `Ice and fire fixes`, `Dungeons and Taverns`, `Towns and Towers`, `ShieldExpansion`, `TR:Nightmares love skill fix`. **Reject**: they only exist to make a 1.19.2 kitchen-sink pack run. It shows the maintenance price of a 300-mod pack, which is a reason to keep our list short.

### 2.5 Quality of life, client and performance

| Mod | 1.21.1? | Verdict | Note |
| --- | --- | --- | --- |
| FancyMenu, Konkrete, Melody (Keksuccino) | yes (FancyMenu) | **consider** | Custom main menu, loading screens and our Tensura-style theme. Our design has `choice menus` in `ttl-portals`; FancyMenu is client-side only. Check licence (FancyMenu is free for modpacks, verify) |
| Traveler's Titles | yes | **consider (low)** | Area-name popups when entering Tempest, Dwargon, Jura Forest. Fits T10 Magicule Geography. We may do the same with KubeJS title commands first |
| Advancement Plaques, Just Enough Advancements, Better Advancements | partly | **consider (low)** | Only if advancements become a progress layer |
| What Are They Up To (Watut), Chat Heads, Shoulder Surfing, Skin Layers 3D, Not Enough Animations, Eating Animation, CameraOverhaul, Presence Footsteps, Sound Physics Remastered, AmbientSounds 6 | yes, mostly | **consider (client packs, owner's choice)** | Immersion extras; none changes gameplay |
| Jade, JEI, AppleSkin, spark, ModernFix, FerriteCore, ImmediatelyFast, Entity Culling, Clumps, Controlling, Searchables, AttributeFix, Curios, Artifacts, Patchouli, Modonomicon, GeckoLib, SmartBrainLib, playerAnimator, TerraBlender, Architectury, CorgiLib | | **already have** | |
| KubeJS, Rhino, FTB Library/Teams/Chunks/Quests/XMod Compat, L2 Complements/Library/Hostility, Create, ManasCore, Tensura: Reincarnated | | **already have** | Same base stack as ours: that is the part of the pack worth studying |
| Sodium, Embeddium, Oculus, Starlight, Saturn, BadOptimizations, ServerCore, FastEvent and 1.19.2-era optimisers | | **reject** | 1.19.2-era; our pack has its own optimisation set |
| JER, JER Integration, Equipment Compare, Legendary Tooltips, Toast Control, First Join Message, Starter Kit, Default Options, Open Loader, Paxi | partly | **consider (low): First Join Message / Starter Kit** | We handle first join through our own Life 1 flow in `life/` |

### 2.6 What we have that they do not (brief)

Great Sage (voice, console, assess, cutscenes), TenSura Guild, `ttl-portals` (our own Java mod), Easy NPC (core, config UI), Lightman's Currency, Occultism, Irons-lib, Enhanced Celestials 2, Corail Tombstone, Sophisticated Storage/Backpacks, Relics, Distant Horizons, BlueMap, SDLink, WorldEdit, Tensura Compat: FTB (they have FTB Quests but **not** this compat, so their quests cannot grant Tensura abilities the way ours can), TensuraMoreConfig, Mezz Config, Neruina, lootjs, Bookshelf. Note their pack uses CNPC (Custom NPCs, `CNPC-Gecko-Integration`) for its series NPCs, we use Easy NPC.

---

## 3. 1.21.1 NeoForge candidates from the wider ecosystem (found while researching)

None of these is in Akashic Records. Found through the Modrinth/CurseForge pages; all unverified on a live test.

| Mod | What it does | Details | Verdict | Where it would fit |
| --- | --- | --- | --- | --- |
| **Tensura: Quests** (Hecrius, SentiBuzz) | Independent branching quest journal; repeatable quests with cooldowns; shared team progress; 4-chapter starter journal | 1.21.1, NeoForge 21.1.250+, Java 21; 795 downloads, used in 2 packs (modpackindex) [secondary]; Modrinth/CF page not seen | **reject** | Rival quest system next to FTB Quests, which we use. Read it only for cooldown ideas |
| **Tensura Restricted** (JackArifs) | One UI: ~615 quests, gacha with pity, casino, shop, black market, auction house, leaderboard, login calendar, weekly lottery, community goals; currency "Restricted Coins" | 1.21.1 NeoForge, needs Tensura + ManasCore; 11.6K downloads; **ARR** | **reject as a mod; consider as a design model** | Black market, auction house and community goals map onto ECONOMY_POLITICS and T9 Signature Industries. Do not run a second currency |
| **Tensura: SlimeThrone Extras** (modrinth `PcmQvtAt`) | Prestige with quests, rarities and "Reincarnation Essence"; race prestige; **skill locking** that survives reset; Soul Grade; Lootr instead of Charybdis cores | 1.21.1 + 1.19.2; **ARR** | **reject** (already in MODS_RESEARCH §2.3 as "SlimeThrone Extras: skip") | Its skill locking and soul grade echo our Life 1 to Life 2 karma. Idea only |
| Tensura: Beyond Worlds | Bosses, custom content, economy tags | Modrinth, licence unknown, 2.5K | **reject** | Unknown scope |
| Tensura: Ascension | Add-on | 1.21.1, 11.6K, ARR | **reject** | Extra uniques |
| Great Sage | | | **already have** | |

---

## 4. Ideas worth adopting (no code, no configs)

| # | Idea (from Akashic Records) | Our version | Where in GRAND_DESIGN.md | Effort |
| --- | --- | --- | --- | --- |
| A1 | **Rule-changing progression ("Akashic Will")**: the world rules shift as the player advances (their wording [page]) | Make it an explicit layer: the **World's Notice** (T7) and **Threat Ratings** change rules per rating, e.g. patrols, prices, claim protection, what Great Sage reveals. A short, readable "rules of this tier" list per rating | §4 T7 Threat Ratings and the World's Notice; §2.3 bounds and anti-exploit | Low, design text first |
| A2 | **Repeatable quests on a rhythm (Re:Peatable, AR:LOOP)** [page] | Dailies and weeklies feed the downtime system: a repeatable "standing order" that completes during the offline window and shows in the return report | §2.6 standing orders and regency; §2.5 return report; FTB repeatable quests (our `gen_quests.py`) | Medium |
| A3 | **Rank ladder (Adventurers Guild with ranks)** [page] | Stays with our guild design (GUILD_DESIGN.md); only borrow the rank-gated board of repeatable contracts | §4 T4 Hakurou's Dojo (promotion) and guild design | Low |
| A4 | **Public mod and system page** (`modlist.akashicrecords.gg`: a searchable list of every mod with author, loaded from a file) | Publish a player-facing "what is in the pack" page from `pack/mods/*.pw.toml` (generated, never hand-edited) | New, next to `docs/`; relates to §5.4 test strategy | Low |
| A5 | **Capital city with NPCs** | We already have a hand-built Tempest with Easy NPC. Keep it as the hub; borrow the idea of "series characters as quest-givers in one place" | §4 T2 Tribes of the Jura, T8 Craftsmen of Dwargon | Already planned |
| A6 | **Bestiary and Dwarven Marketplace** [page] | A bestiary page unlocked by kills/appraisals (data only); a marketplace as the Dwargon craftsmen trade hub | §4 T8, T9 | Medium |
| A7 | **Black market and community goals** (from Tensura Restricted, section 3) | Community goals for a nation (everyone contributes to a shared target) | §4 T9 export contracts | Medium |
| A8 | **Skill locking across a reset** (SlimeThrone Extras) | Fits the Life 1 to Life 2 handover: a locked skill kept by choice; but only through `registry.js` | §1.3 GR rules, golden rule 1 | Needs owner decision |

Things **not** to copy: a 300-mod list (maintenance cost, see ARoT patches), survival temperature/thirst, random structures and dimensions, a second economy or claims system.

---

## 5. Licence and credit notes

| Topic | Note |
| --- | --- |
| Pack licence | Not stated on the page we could read. Treat the pack, its configs, KubeJS scripts, quest files, NPC dialogue and the city build as the author's work: **do not copy** without written permission from miskosiska |
| Ideas | System ideas (mechanics, names of concepts like "rules that change with progression") are free to reuse in our own words and our own implementation. Avoid their product names ("Akashic Will", "Re:Peatable", "AR:LOOP", "Path of Ascendance") in our pack |
| Mods | Most Tensura add-ons here are All Rights Reserved: no redistribution outside their CurseForge/Modrinth listing; our packwiz links to the listing, which is fine. MIT ones (Shadowfall, Creation, Stellar Prism) are 1.19.2-only anyway |
| Third-party world | The pack's city and NPC builds are community-made: ask before using skins, schematics or dialogue |
| Fan content | The pack states it is unofficial and unaffiliated; so are we. Keep that line in our README |
| Contact | We found no contact details beyond the CurseForge page. If we want a conversation, use the author's CurseForge profile or the pack's Discord (link on the project page, not fetched) |

---

## 6. Not verified (open)

1. Whether a 1.21.1 build exists or is planned in 2026 (the last file is 07/06/2025).
2. The real implementation of Akashic Will, AR:LOOP and Path of Ascendance (we have only page text).
3. 1.21.1 NeoForge status of Quests Additions, SDM Economy, Simple Shops, Tough As Nails, Gateways to Eternity (searched Modrinth only, CurseForge not reachable by search).
4. Modrinth hits for Tensura True Dragons, Nightmares, L2TenSura and Ash of Sin returned nothing; they may be CurseForge-only.
5. The page says "Mike's Finances" while the list has SDM Shop, SDM Economy and Simple Shops; no "Mike's Finances" entry was in the list (page and list disagree).
6. The numbers (300+ mods, 2,000+ quests) are the author's claims, not counted. The list read had about 340 entries.

## Sources

- https://www.curseforge.com/minecraft/modpacks/akashic-records-gg (page and `/files/all`)
- https://modlist.akashicrecords.gg/modlist.html (pack's own mod list)
- https://api.modrinth.com/v2/search (Modrinth, 25/11/2026)
- https://www.curseforge.com/minecraft/mc-mods/tensura-restricted
- https://modrinth.com/mod/PcmQvtAt (Tensura: SlimeThrone Extras)
- https://www.modpackindex.com/mod/228641/tensura-quests (via search summary, page itself returned 403)
