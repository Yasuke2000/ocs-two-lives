# Colony-lite: MineColonies feature audit

Design only, 24/11/2026, for Yasuke ("check all the minecolonies features and check what we can use"). This file is the
audit behind `ECONOMY_POLITICS_DESIGN.md` §6.4 (the Colony-lite design itself) and feeds the packages CL1-CL5 in §8.1a of
that file. Nothing in `pack/` was changed.

Markers: **[wiki]** = minecolonies.com/wiki page fetched 24/11/2026 (listed under Sources) · **[page]** = CurseForge/GitHub
page · **[code]** = this repo · **(memory, verify)** = not confirmed on a fetched page.

MineColonies version checked: `minecolonies-1.1.1424-1.21.1-snapshot.jar` (CurseForge, NeoForge, 23/11/2026, a snapshot
build) [page]. The wiki lists Structurize, BlockUI, Domum Ornamentum and Multi-Piston as its dependencies [wiki].

**Rules for borrowing.** No pathfinding citizens. No second claims system (FTB Chunks stays the only one). No random
worldgen. No raids that break blocks (wars and raids are for people, treasuries and infrastructure, SOCIETY §2.4).
Everything is a TOML knob. Life 2 only.

---

## 1. Feature audit

Borrow: **yes** = take the idea almost as is · **adapted** = take the idea in our own shape · **no** = leave it.
Effort: S ≈ one agent pass (about 70 min), M ≈ two, L ≈ three or more.

### 1.1 Colony core

| Feature | What it does in MineColonies | Borrow? | How in Colony-lite (hook) | Effort |
| --- | --- | --- | --- | --- |
| Town Hall | founds the colony; tabs for permissions, information/event log, statistics, alliances, styles, flag [wiki] | **adapted** | the Town Hall building founds a settlement and holds the Build Desk; its desk menu has the report, log and statistics (`settle.js`, `/ttlmenu`) | S |
| Colony border / claims | claims a radius of chunks around the Town Hall (default 4, max 20), growing with huts (guard towers +2 to 5) [wiki] | **no** | FTB Chunks claims stay the only claims; a settlement is the nation's claimed chunks within 64 blocks of its Town Hall (`TtlNationClaims.teamAt`) | — |
| Colony protection | blocks other players' changes in the border, with a permission event log [wiki] | **no** | FTB Chunks + our domains already do this | — |
| Permissions, ranks | add players, give ranks, toggle permissions per rank [wiki] | **adapted** | FTB party roles (owner, members) + the nation offices of SOCIETY S1; the desk shows who holds which office | S (exists) |
| Event log and statistics | new citizens, buildings built, work orders; stats per day/week/100 days [wiki] | **yes** | settlement log ring (`ttl.settle.<id>.log`) + a weekly line in the Sunday gazette (SOCIETY E2) | S |
| Colony flag | banner designer, shown on knights' shields and in schematics [wiki] | **adapted** | a nation banner in the format of `design/data/heraldry.toml` [code] (today it holds the canon factions' banners only): chosen at founding, shown on guard shields (npc_gear) and on the Town Hall template | S |
| Style packs | default, medieval, nordic... per colony; patron-only citizen styles [wiki] | **adapted** | each template in 2-4 culture variants: Tempest (goblin/kijin wood), dwarven stone, Blumund half-timber, elven (Sarion); chosen per settlement at founding | M (blueprints) |
| Colony quests | citizens bring quests (deliver, build, kill, research), chains and repeatables, a quest log [wiki] | **adapted** | **petitions**: a resident Easy NPC at the Town Hall posts settlement jobs through `TtlSide` (deliver, cull, build); rewards happiness, merit and guild points, never power (rule R12: a system, not a chapter) | S-M |
| Colony Connections | a Gatehouse per colony, a sign path (signs at most 50 blocks apart, fully walkable) to the other colony's Gatehouse; direct and indirect links; alliances and feuds (both sides set the status); teleport between allied Gatehouses from Town Hall level 3 [wiki] | **yes** (it validates our Road Charter: stakes at most 48 apart) | the **Waystation** is our gatehouse: a Road Charter (`ECONOMY_POLITICS_DESIGN.md` §6.2) between two settlements' waystations creates the link; alliances and feuds are our nation alliances and treaties (SOCIETY P1). Teleport: **adapted** as a paid **coach ride** between road-linked allied waystations (a sink, only along a real road, 20 s delay) | S (with EP3) |
| No currency | MineColonies has no money; research and recruiting cost items [wiki] | — | our addition: wages, infra, templates and coach rides cost Tensura coins (sinks); traders sell into market wants (coffer-paid) | — |

### 1.2 Citizens and needs

| Feature | What it does | Borrow? | How in Colony-lite (hook) | Effort |
| --- | --- | --- | --- | --- |
| Citizens with pathfinding AI | colonists walk, work, sleep, eat [wiki] | **no** | workers are a named subordinate (stowed or standing) or an Easy NPC strolling in its box; work is abstract output on a daily tick | — |
| Food / saturation, food tiers | saturation drains; food tiers, vanilla food penalised; the residence level sets the minimum tier; at 0 they stop working [wiki] | **adapted** | each worker eats from the Granary on the daily tick; **meal quality** = the best tier the Granary can serve (raw < bread/cooked < Kitchen meals < Tensura dishes) → happiness; unfed = no output | S |
| Regional crops (biomes) | some crops grow only in some climates, so colonies trade [wiki] | **adapted** | each settlement's region sets which foods its Farmer yields (Jura: wheat/berries, marsh: fish, Dwargon foothills: potatoes...); food diversity raises happiness, so settlements trade by road | S |
| Housing, sleep | residences level 1-5; homeless and sleepless citizens are unhappy [wiki] | **adapted** | housing = beds in registered Houses/Inns ≥ workers; no sleep simulation | S |
| Happiness modifiers | saturation, guards per citizens, housing level, sickness/homeless/unemployed (growing), deaths (3 days), injury, raid survival (+), guard towers nearby, social factor [wiki] | **yes** | our happiness = food + meal quality + housing + safety (guards per worker, walls) + amenities (shrine, inn) + roads + tax − war − recent raid losses (`settle.js`) | S |
| Skills and levels | 11 skills, primary/secondary per job; max level by home level; leveling by work [wiki] | **adapted** | one **worker level** 1-5 from days worked (`level_days`) and the building level → output ×; a named subordinate's Tensura evolution (e.g. Kijin) adds +1 level (a nice anime tie) | M |
| Children, growth | (not on the traits page; MineColonies has children from residences (memory)) | **no** | no population simulation | — |
| Gear need | citizens need tools and armour for their jobs [wiki nav] | **adapted** | a production building has a **tool slot**; the tool loses durability per day worked (an item sink); no tool = half output | S |
| Sickness, hospital, graveyard, resurrection | sick citizens, a hospital, an undertaker who may resurrect [wiki] | **no** | Tensura and the necromancer path cover death themes; nothing here |  — |
| School, library | pupils and intelligence [wiki] | **no** | folded into worker levels | — |

### 1.3 Building and logistics

| Feature | What it does | Borrow? | How in Colony-lite (hook) | Effort |
| --- | --- | --- | --- | --- |
| Builder's Hut + work orders | the builder builds/upgrades/repairs huts up to its own hut level; work orders can be reprioritised [wiki] | **adapted** | **construction sites** (§6.4.2 of the main doc): a work-order queue at the Build Desk; a builder worker or the Builder office (SO-S1) doubles the layers per stage; at most `sites_by_tier` sites at once | L |
| Required resources / resource scroll | the hut lists missing materials in red [wiki] | **yes** | the bill of materials from `tools/civic_bom.py`, shown in the desk menu with progress | (in CL2) |
| Building levels 1-5, upgrades | every hut has levels with new schematics [wiki] | **adapted** | 3 levels per building (template per level); an upgrade is a construction site for the next template; levels raise output and worker level cap | M |
| Build tool (Structurize) | preview and place a blueprint [wiki] | **adapted** | particle-outline preview + confirm at the Build Desk; Create's Schematicannon for hand-builders (already in the pack) | (in CL2) |
| Decorations / custom schematics | builders can build decorations [wiki] | **adapted** | "register your own build" (way b) and the Schematicannon | (in CL1) |
| Warehouse + couriers | warehouse stores everything; couriers carry items between huts [wiki] | **adapted** | a **Warehouse** building = registered chests that every worker's input and output use directly on the tick (no couriers walking) | M |
| Requests, clipboard | workers request what they need; the clipboard lists requests [wiki] | **adapted** | a **Needs board** in the desk menu: what each worker lacks (iron for the Smith, food for the Granary, a tool); a public version shows on the nation's waystation so allies can help | S |
| Postbox, stash | ask the colony for items / hand items back [wiki] | **no** | players open the Warehouse chests themselves | — |
| Racks | storage counted by huts [wiki] | **yes** | any chest inside a registered box counts as that building's storage | S |

### 1.4 Jobs and huts (grouped)

| MineColonies huts | What they do | Borrow? | How in Colony-lite | Effort |
| --- | --- | --- | --- | --- |
| Farmer, Plantation, Forester (lumberjack), Fisher, Mine, Quarry | raw producers [wiki] | **yes, adapted** | abstract producers: Farm (needs farmland), Woodcutter's lodge, Fishery (needs ≥ 30 water blocks in the box), Mine entrance and Quarry (output by region: Dwargon foothills give more iron and magic ore shards) | S (data) |
| Chicken farmer, Cowhand, Shepherd, Swineherd, Rabbit hutch, Apiary (beekeeper), Stable | animal husbandry [wiki] | **adapted** | one **Ranch** building with an animal type chosen at registration (it must hold 4 of that animal); output meat, wool, eggs, honey | S |
| Chef's Kitchen, Bakery, Dining Hall | meals and serving [wiki] | **adapted** | **Kitchen**: turns Granary raw food into meals (meal quality → happiness) | S |
| Smeltery, Brick Yard (stone smeltery), Blacksmith, Stonemason, Sawmill, Crusher, Sifter, Glassblower, Dyer, Fletcher, Concrete mixer, Composter, Florist | converters (input → output) [wiki] | **adapted (some)** | one generic **converter** type with recipe tables in `settle.toml`: Smelter (ores → ingots), Smithy (ingots → tools/armour of the pack's tiers, Tensura smithing-bench flavour), Mason (stone → bricks), Sawmill (logs → planks), Composter (bone meal). Glassblower, Dyer, Concrete mixer, Florist, Crusher, Sifter: **no** (low value here) | M |
| Alchemist Laboratory, Enchanter's Tower | brewing, enchanting [wiki] | **adapted / no** | **Apothecary**: low potions from Hipokute grass (Tempest's canon potions, memory), a slow, capped output; Enchanter: **no** (power creep, ER1) | S |
| Mechanic, Nether Mine | redstone/Create items, nether resources [wiki] | **no** | Create stays a player tech path; no nether production | — |
| Guard Tower, Barracks, Barracks Tower, Archery, Combat Academy, Gatehouse | guards (knights, archers, druids), training, spies that reveal raiders (barracks 3+) [wiki] | **adapted** | **Guard post** (Easy NPC guards with npc_gear, or named subordinates as guards: Tensura subordinates already fight) + a **Training yard** that raises guard level; a "watch" office holder reveals raiders (glowing) during a raid, the barracks-spy idea | M |
| Tavern (visitors, recruit with items, houses 4) | visitors come and can be recruited [wiki] | **yes, adapted** | the **Inn** brings visitor Easy NPCs (generic looks) every few days; hire one as a worker for coins (a sink, `sidequests/companions.js` hire pattern) | S |
| Mystical Site | colony happiness, no worker; only the highest counts [wiki] | **yes** | **Shrine** (Treyni shrine or Church chapel): happiness amenity, one counts per settlement; the Church chapel also gives Church rep and costs monster races | S |
| University + research tree | 4 trees (Civilian, Combat, Technology, Unlockables), item costs, level-gated columns, unlocks buildings (Ambition → Mystical Site) and caps (citizens 50/100/150/500) [wiki] | **adapted** | **Studies** at a Library/Academy building: a short data tree (`settle.toml [[study]]`) paid with treasury coins and items over real days; unlocks templates and level 3, +output per job family, raid warning time. Kept small (about 15 studies) so it never becomes a second tech tree beside Create | M |
| Raids (Barbarians, Pirates with ships, Nordic, Mummy, Amazon) | night raids scaled by colony size; raiders break doors and path to huts; pirate ships with spawners; terrain restored after 3 days [wiki] | **adapted** | **settlement raids** from the event director with our enemies (orc bands, bandits, deserters of `enemies.toml`, direwolves): only while an owner or member is online, announced first, raiders are Easy NPC enemies that never break blocks; the result moves happiness, infra and the settlement's market P; surviving without losses gives happiness (the wiki's raid-survival bonus) | M |

### 1.5 Diplomacy and politics

| Feature | What it does | Borrow? | How in Colony-lite |
| --- | --- | --- | --- |
| Alliances and feuds | both owners set the status; feuds need PvP enabled in the config [wiki] | **already ours** | nation alliances, wars and treaties (`nations.js`, SOCIETY P1/W1) |
| Allied travel | Gatehouse teleport [wiki] | **adapted** | coach rides along road links (§1.1) |
| Trading between colonies | "foundation for future trading" (not available yet) [wiki] | **ours is further** | markets, trade pacts, caravans, wants (`ECONOMY_POLITICS_DESIGN.md` §5) |

---

## 2. Structurize on its own (as our building tool)

| Question | Finding |
| --- | --- |
| What it is | ldtteam's blueprint library and tools (Build Tool, Scan Tool, Shape Tool, Tag Tool), "a dependency of MineColonies which handles the construction of schematics" [wiki]; "a mod to aid in designing and placing structures" [page GitHub] |
| 1.21.1 build | `structurize-1.0.840-1.21.1.jar`, 18/11/2026, NeoForge [page CF]; branch `version/1.21` [page GitHub] |
| Licence | GPL-3.0 [page CF, GitHub] |
| Dependencies | not listed on the fetched pages; BlockUI is its GUI library and very likely required **(memory, verify)** |
| Worldgen | none stated [page] |
| Standalone, survival | the pages do not say it works without MineColonies. From memory: standalone it places blueprints **instantly in creative mode**; in survival, blueprint construction is done by MineColonies' builder citizens **(memory, verify)** |
| Verdict | **Skip.** For survival players it would not build anything without MineColonies; for staff we already have our own blueprint pipeline (`blueprints/*.py` → `.nbt`, the build bridge) and WorldEdit 7.3.8 in the pack. Create's Schematicannon (already in the pack) is the survival printer we can offer |

---

## 3. Ranked for the build plan

What gives the most "it feels like a colony" per effort, in the order of `ECONOMY_POLITICS_DESIGN.md` §8.1a:

| Package | Borrowed features (from §1) | Effort | Test (`tests/ingame/`) |
| --- | --- | --- | --- |
| **CL1 Settlement core** | Town Hall + Build Desk, infra and improvement slots (Politics and War), register-your-own buildings (b), racks, happiness basics (food, housing, safety, shrine), event log + statistics + gazette line, heraldry on the hall | M | `settle.rcon`: found a settlement with a test nation; buy infra → slots; register a farm (setblock 48 farmland in the box) → accepted, 40 → refused; happiness expect |
| **CL2 Construction sites** | builder + work orders, required resources (bill of materials), staged placement with the works runner, building levels 1-3, style variants, Waystation as the gatehouse | L | `construction.rcon`: start an inn site; fill the Site Chest via `item replace`; `ttl events fire settle_stage` ×N → `ttl settle expect <site> progress 100`; registered automatically |
| **CL3 Workers and production** | producers (farm, woodcutter, fishery, mine/quarry, ranch), Granary + meal quality + Kitchen, converters (smelter, smithy, mason, sawmill, composter), Apothecary, Warehouse (direct chests), Needs board, worker levels, tool slot, Inn visitors and hiring, subordinate workers (stow/rouse) | L | `workers.rcon`: assign an Easy NPC worker; daily tick → output in the chest; unfed → 0 output; tool missing → half |
| **CL4 Defence, raids and war** | guard post + training yard, settlement raids (no block breaking), raid-survival happiness, infra war damage, Rebuilding, capturable neutral sites, peace terms | M | `settle_war.rcon`: fire a settlement raid with bots; defenders win → happiness +; a lost war banner → infra −10%, a building idle |
| **CL5 Studies and petitions** | research-lite (about 15 studies), resident petitions through `TtlSide`, regional food diversity, coach rides along road links | M | `studies.rcon`: start a study, `ttl settle study finish` (op) → template unlocked; coach ride refused without a road link |

## Sources

- MineColonies wiki (fetched 24/11/2026): https://minecolonies.com/wiki/ (navigation: all buildings, systems, needs) ·
  /wiki/systems/colonyconnections/ · /wiki/needs/happiness/ · /wiki/systems/raid/ · /wiki/systems/border/ ·
  /wiki/systems/request/ · /wiki/systems/research/ · /wiki/systems/traits/ · /wiki/systems/quest/ · /wiki/buildings/tavern/ ·
  /wiki/buildings/townhall/ · /wiki/buildings/builder/ · /wiki/buildings/mysticalsite/ · /wiki/needs/food/ ·
  /wiki/dependencies/structurize/
- MineColonies on CurseForge: https://www.curseforge.com/minecraft/mc-mods/minecolonies
- Structurize: https://www.curseforge.com/minecraft/mc-mods/structurize · https://github.com/ldtteam/Structurize
- Repo: `pack/config/create-server.toml [schematics]`, `design/data/heraldry.toml`, `sidequests/companions.js`,
  `necro/legion.js`, `life/works.js`
