# Inspiration for GRAND_DESIGN: canon, loops, follower combat, Minecraft precedent, 15 new systems

Research only, 24/11/2026. Writes nothing else. Input for the designer of `GRAND_DESIGN.md`.
Era anchor: just after the Kijin naming (anime S1 ep. 10, LN vol. 2). Later canon only through era/Chronicle gating.

**Already covered (not repeated here):** nation offices for named subordinates (SOCIETY S1), expeditions (S2), naming/evolution
as news (S3), typed treaties, intel broker, casus belli, Walpurgis council votes, weekly objectives, covert ops (SOCIETY §5 Top 10);
shops, prices, caravans, tariffs, roads, Colony-lite, Laplace (ECONOMY_POLITICS_DESIGN); MineColonies feature audit (COLONY_LITE);
TenSura Guild and add-on mods (MODS_RESEARCH). Everything below is added on top of those ids.

**Source markers:** **[src]** = read on a fetched page or search extract this session · **(memory)** = series/game knowledge not
checked, verify before it goes into a rule · **(ours)** = our interpretation, canon silent. tensura.fandom.com refused automated
fetches (HTTP 402), so canon leans on Wikipedia, the LN chapter lists and memory. Numbers marked (ours) are first guesses and
must be TOML knobs.

---

## 1. Tensura canon: subordinates and nation-building (ep. 10 to roughly ep. 24 / LN vol. 1-6)

### 1.1 Timeline anchors (LN chapter titles are [src], Wikipedia volume list)

| Beat | LN | Anime | What it gives the design |
| --- | --- | --- | --- |
| Goblin village and direwolves named | Vol. 1 ch. 2 "Battle of the Goblin Village" | ep. 3-4 | First naming; goblins become Hobgoblins, wolves become Ranga's pack; Rimuru sleeps afterwards [memory] |
| Dwarven kingdom, Kaijin recruited | Vol. 1 ch. 3 "Through the Dwarven Kingdom" | ep. 5-6 | Craft specialist joins, trade link opens |
| Ogres named, become Kijin | Vol. 2 ch. 2 "Evolutions and Clashes" | ep. 10 | The baseline of our era: six officers with jobs |
| Envoy to the lizardmen | Vol. 2 ch. 3 "The Envoy and the Meeting" | ep. 12 | Diplomacy by a subordinate (Souei) |
| Orc Lord / Great Forest of Jura Alliance | Vol. 2 ch. 6-7 "The Devourer of All", "The Great Forest of Jura Alliance" | ep. 13-15 | Famine cascade, then alliance of races |
| Naming the nation | Vol. 3 ch. 1 "The Name of a Nation" | ep. 16-17 | Federation is a name given, not only a claim |
| Trade with the Beast Kingdom, Gazel's invitation, Blumund | Vol. 4 ch. 1-4 | ep. 25-27 | Trade and technology deals; envoys; guild |
| Great Sage becomes Raphael, Rimuru Demon Lord | Vol. 5 ch. 4 "The Birth of a Demon Lord" | ep. 35-37 | Far future: skill evolution by tier [memory] |
| Walpurgis | Vol. 6 ch. 5 | ep. 46-47 | Existing monthly council event |

Wikipedia volume list: https://en.wikipedia.org/wiki/List_of_That_Time_I_Got_Reincarnated_as_a_Slime_volumes **[src]**.

### 1.2 Canon facts that are NEW relative to SOCIETY_RESEARCH C1-C15

| # | Fact | Marker | Source |
| --- | --- | --- | --- |
| N1 | Naming costs the namer magicules in proportion to the named's potential. Too many names at once can cost the namer power permanently or life; the namer collapses into a recovery sleep afterwards ("low-activity mode", three days in canon) | summary [src] (Looper); sleep detail (memory) | https://looper.com/1122872/untangling-the-naming-of-monsters-in-that-time-i-got-reincarnated-as-a-slime |
| N2 | The gain depends on how many magicules the namer has at that moment, and a named monster gains power from the namer's power | [src] (Looper, ScreenRant via search) | same |
| N3 | Most monsters have no name and identify each other by traits; demons rarely give true names for fear of manipulation | [src] | same |
| N4 | A name creates a soul link: the named draws magicule from the master and shares a protection bond ("Soul Corridor", "name blessing") | (memory) | LN vol. 2-3 |
| N5 | Evolution is a threshold event: enough magicule plus a catalyst (name, ritual, feast). Ogre → Kijin → Oni → Wicked Oni; Goblin → Hobgoblin; Dire wolf → Tempest Wolf → Tempest Star Wolf; Orc → High Orc; Lizardman → Dragonewt; Dryad → Dryas Doll Dryad | [src] (Wikipedia character list) | https://en.wikipedia.org/wiki/List_of_That_Time_I_Got_Reincarnated_as_a_Slime_characters |
| N6 | Roles after naming: Benimaru samurai general, Shuna healer/priestess ("Holy Princess"), Shion secretary-bodyguard (and a poor cook), Souei spy/messenger, Hakurou instructor, Kurobe smith, Gobta goblin-rider leader, Rigur leads the hunting party that supplies meat, Ranga wolf pack, Geld army commander, Vesta ex-minister given as a gift, Gard finance and advertising, Kaijin exiled dwarf smith, Treyni forest dryad guardian | [src] | same Wikipedia page |
| N7 | Dwarves bring building, textiles and forging; ogres teach their own tradition; the stated goal is a self-sufficient monster nation with decent living standards | [src] (ANN essay) | https://animenewsnetwork.com/feature/2019-01-30/rimuru-tempest-and-robinson-crusoe-how-to-build-a-civilization/.142729 |
| N8 | Orcs are brought in with food and a name in return for labour (famine is the diplomatic hook, not a fight) | [src] (ANN) + (memory) | same |
| N9 | Great Sage is a Unique Skill that acts as an advisor in the head: analysis, knowledge base, telepathic answers; it evolves into Raphael after Demon Lord awakening. Predator absorbs matter and copies abilities | [src] (Wikipedia) | Wikipedia characters page |
| N10 | Skill tiers by evolution: Common → Extra → Unique → Ultimate; the Extra tier overlaps weakly with Unique; a Unique that gains an ego and a name becomes a Manas | [src] (search extract; mostly fan wikis) | Tensura wiki Extra skill page (fandom, unfetched) |
| N11 | Veldora's long sealing saturated the Jura Forest with magicules, which is why its monsters are strong and why "ownerless" strength sits there | (memory) | LN vol. 1 |
| N12 | The Orc Disaster is a food-chain cascade: famine, a hunger Unique Skill, orcs eat everything; the cure is feeding and naming | (memory) | LN vol. 2 |
| N13 | Dwargon trades at its own coin standard; Tempest coins are useless abroad until later | [src] (SOCIETY C12) | Founding Festival arc |

### 1.3 Canon-derived design principles

- **Names are scarce, costly and visible** (N1-N3): the strongest lever in the pack. Do not make naming a free command.
- **Roles follow people** (N6): a subordinate is a *person with a job*, not a stat block; the title is part of the reward.
- **Evolution is an event, not a level-up** (N5): it needs preparation, a catalyst and a witness (feast, ritual, a lit Hall).
- **Diplomacy through food and work** (N8): tame the neighbour with a granary, not a sword.
- **A nation is named** (vol. 3 ch. 1): founding a nation should have a naming scene with a threshold of subordinates, roads, treasury.

---

## 2. Offline and downtime loops

### 2.1 Survey: what makes each fun, what stops abuse

| Game | Loop | Why it is fun | Anti-exploit / limiter | Source |
| --- | --- | --- | --- | --- |
| **EVE Online skill queue** | Queue skills; training continues while offline | Planning ahead, a decision with a visible horizon | 2009: a queue limit so players cannot set a year-long queue and drift away; the first limit was a 24 h window (a skill that *starts* inside 24 h may run for weeks); later relaxed to a 50-entry cap | **[src]** https://www.eveonline.com/article/longer-queues-expected-skill-training-above-and-beyond-24-hours |
| **WoW Warlords garrison missions** | Assign followers with counters/traits to timed missions, collect at login | Matching counters is a puzzle; theoretical success % shown before commit; over 100 % gives bonus XP | Level/item-level gap cuts a follower's contribution (-1..-2 levels = 50 %, -3+ = 10 % and no counters); duplicate traits stack; follower busy while out | **[src]** https://warcraft.wiki.gg/wiki/Garrison_Mission |
| **Dragon Age: Inquisition war table** | Advisors take real-time operations, 5 min up to ~3 days | Map of consequences; choice of advisor changes reward/time | Criticism: too many operations at mid-game overwhelm; clock-change bugs after save reload show timers must use a trusted clock | **[src]** (Kotaku, EA forum via search) https://segmentnext.com/dragon-age-inquisition/war-table |
| **AC Brotherhood / III / Revelations assassins** | Send recruits on contracts; % chance per recruit, more recruits raise odds but split reward | Visible odds; "my own guild" fantasy; rank and levels grow | Rewards split; recruits unavailable while out; Revelations ties odds to rank alone | **[src]** (Kotaku preview extract) https://kotaku.com/recruiting-rogues-and-restoring-rome-in-assassins-creed-5618406 |
| **OGame** | Fleets travel in real time; expeditions roll random events | Risk and a story on return; fleet-saving is a skill | Known exploit: "fleet saving" (sending fleets away to dodge attacks) is the core counter-exploit; game added expedition caps per slot | (memory) https://ogame.fandom.com |
| **Travian** | Build queues, raids, oasis; beginner protection | Raid-and-farm rhythm, day/night schedule | Beginner protection and "farm lists" of inactives are the exploit; fixed with loot caps and stash/cranny hiding a share of resources | (memory) |
| **Clash of Clans** | Builders and troops train offline; base is attackable offline | Return = loot report and "who hit me" replay; revenge button | Shield after being attacked; loot capped by town hall difference; storages protect a fraction | (memory) |
| **Melvor Idle** | Skills continue offline; return screen lists gains | Return summary is the reward; pure accumulation with no failure | Offline progress capped (hours); fewer rewards than active play in some skills | (memory, verify the cap) |
| **Fallout Shelter** | Dwellers explore the wasteland while you are away, return with loot or die | Tension of sending someone out; named dweller attachment; rush gamble | Death is possible; cap on stored resources; incidents are suppressed offline | (memory) |
| **Kingdom Rush** | Not an idle game (tower defence); nothing to borrow for offline | Hero/level abilities are the progression | Listed by the owner; no offline loop exists | (memory) |

### 2.2 Patterns that work (extracted)

| # | Pattern | Why it is fun | Rule that prevents abuse |
| --- | --- | --- | --- |
| D1 | **Return report** (one book/message on login: "Hobgoblin Gobta returned from the western road: +46 coins, +2 iron, wounded 6 h") | The return IS the reward; it creates a moment | Report is generated from server time at claim; one report per absence |
| D2 | **Visible odds before commit** (WoW, AC) | Skill expressed through preparation | Odds come from data players can inspect; clamp 5-95 % so nothing is certain |
| D3 | **Bounded horizon** (EVE 24 h window) | Planning without infinite stockpiling | Cap uncollected value at N hours (ours: 24 h default, 48 h for caravans) |
| D4 | **Risk with named stakes** (Fallout Shelter, DAI) | The subordinate has a name so a loss hurts | Injury (unavailable 24 h) common, death rare and opt-in on "dangerous" jobs |
| D5 | **One slot per subordinate** (all) | Choice instead of mass queueing | A subordinate on a job cannot also stand guard or be mustered |
| D6 | **Trusted clock** (DAI bug) | Avoids clock-skew exploits | Use server epoch only; never client time; store `start` and `duration`, derive `end` |
| D7 | **Soft cap on income** (Clash storages, Travian cranny) | Hoarding not punished but not infinite | Share of treasury protected, rest raidable; overflow converts to renown not coins |
| D8 | **Opt-in offline vulnerability** (Clash shield) | Players in other time zones are not farmed | War windows (19-23 already decided) plus a shield after being hit |
| D9 | **Diminishing returns on repeat** (OGame expedition caps) | Variety of missions | Same job type by same subordinate within 24 h gives 50 % |
| D10 | **Too many options kills it** (DAI mid-game map) | Keep it a decision | Max 3 open slots per nation until offices are upgraded |

### 2.3 Our additions (Tensura-flavoured)

| ID | Idea | Why fun | Maps to Minecraft | Source |
| --- | --- | --- | --- | --- |
| O1 | **Hunting-party yield (Rigur)**: a hunting subordinate stowed on a "hunt" returns food/leather scaled by Jura-forest biome and tide | Canon: Rigur leads the party that supplies meat | Stow as NBT (like the legion), loot table by biome, returns on login | N6 + (ours) |
| O2 | **Caravan with named escort** (Gobta rides, Ranga guards) | Escort quality sets odds; rare "ambush" scene when the owner is online | Expedition S2 with an optional active ambush trigger | (ours) |
| O3 | **Offline "Great Sage" digest**: one summary on login in the voice of the sage ("Result: 3 jobs done, 1 failed, 1 threat noted") | Voice and clarity; ties into analysis (idea X6) | Chat book written from a log array | N9 + (ours) |

---

## 3. Follower combat that works for real fights AND auto-resolve

### 3.1 Survey of stat models

| Game | Real-time model | Auto/abstract model | Public numbers | Lesson for us | Source |
| --- | --- | --- | --- | --- | --- |
| **Mount & Blade Bannerlord** | Troops fight in real time with tier, skill, gear | "Simulated battle": each tick a random troop of each side attacks one of the other side; damage largely RNG; incremental with a battle-report overlay | Survival mod formula `1 - 1/(1 + level*0.03)` is a community mod, not vanilla; vanilla formula unpublished; players complain high tiers die to looters | Auto-resolve that ignores gear/tier frustrates; use the *same* rating for both | **[src]** https://taleworlds.com/en/Games/Bannerlord/Blog/69 and https://www.nexusmods.com/mountandblade2bannerlord/mods/752 |
| **Total War** | Real battle | Auto-resolve = black-box total "autoresolve power" of both armies with unit weights; whole units die rather than spread casualties; manual results often differ | Not published | Players distrust opaque auto-resolve; show a preview and an **expected result range** | **[src]** (Steam threads via search) |
| **Crusader Kings 3** | Battles resolve by phases (maneuver, early, late, aftermath) with daily damage ticks | Same system | Community numbers: each Prowess point gives a knight 100 damage and 10 toughness; men-at-arms counters ratio 2; per-tick 3 % of total damage (user-claimed); terrain is largest factor | Few strong individuals count as many troops; counters are the layer for depth | **[src]** https://www.pcgamer.com/crusader-kings-3-developer-diary-reveals-how-war-is-waged and https://www.naguide.com/crusader-kings-iii-combat-guide/ |
| **Kenshi** | Squads fight; skills level by use; injuries are limb-specific; KO instead of death | Offline sim limited to a loaded radius | (memory) | Injuries (not death) keep followers; skill by use fits our "named subordinate levels" | (memory) |
| **XCOM** | Hit chance = aim - defence +/- cover, flat modifiers, clamped 0-100; crits | Strategy layer "squad strength" vs mission difficulty with a shown % | (memory) | Show hit/success % always, composed of named modifiers | (memory) |
| **Darkest Dungeon** | Turn-based, per-hero accuracy/dodge/crit/protection %, stress | "Resolve check" under stress; heroes can refuse or turn | Base accuracy ~72-95 %, dodge 0-30 %, protection as % reduction (verify per hero) | Stress/loyalty as a second axis stops brute-force numbers | (memory) |
| **Pikmin** | Throw tiny followers at targets; type counts matter; day timer | No auto; numbers are the stat | Capped at 100 field Pikmin (verify) | Cap on field-count keeps performance and tension | (memory) |
| **Overlord** | Minions by colour (brown fighters, red fire, green stealth, blue heal) with a mana pool for summoning | No auto | (memory) | Role by colour = readable roles on screen; recall = stow | (memory) |
| **Lanchester's laws** | n/a | `dA/dt = -b*B`, `dB/dt = -a*A` (aimed fire: square law); effective strength ~ N^2 * quality | Public maths | Exactly the abstraction behind many auto-resolve systems; gives "numbers matter, but a few elites matter more" | https://en.wikipedia.org/wiki/Lanchester%27s_laws (memory, standard maths) |

### 3.2 Proposed single-model design: one power rating, two resolvers

**Principle:** every combatant has one number R that drives auto-resolve and *also* sets entity stats in real fights (health,
damage via attributes), so the two modes agree (the Bannerlord and Total War complaint is that they do not).

| Element | Proposal | Marker |
| --- | --- | --- |
| Rating `R` | `R = base_by_race * (1 + 0.15 * rank_step) * (1 + gear_score/100) * role_mod * (1 + 0.04 * level)` | (ours) |
| Rank step | Hobgoblin 1, Kijin 3, Oni 5, Wicked Oni 7 (canon ladder, N5); direwolf pack -> Tempest wolf 2 -> Star wolf 5 | (ours) on canon ladder |
| Role mod | Frontline 1.0, ranged 0.8 with 1.2 vs unarmoured, support 0.5 with a heal aura of `0.1*R` to allies, scout 0.6 with +odds on intel jobs | (ours) |
| Army strength | `S = (sum R_i)^1.0` for mixed armies of equal role; Lanchester-style `S = sqrt(sum R_i^2)` as the **elite emphasis** option (one Wicked Oni counts for more than five hobgoblins) | (ours), Lanchester |
| Auto-resolve | Rounds of 6: each round side X loses `0.3 * (S_Y / S_X) * S_Y_share` of its strength; casualties are spread (not whole units); named subordinates are **knocked out** (injury 24 h) at 30 % chance times the loss fraction, **killed** only if the job was flagged "dangerous" and a 5 % roll hits | (ours) |
| Preview | Show win chance and expected loss range before commit (XCOM / WoW pattern), computed from a deterministic 100-sample run | (ours) |
| Real mode | If a member of either side is online and present at the chosen site, spawn the entities with attributes scaled from `R`; outcome then replaces the roll | (ours) |
| Counters | Rock-paper-scissors layer (CK3): wolves beat ranged scouts, Kijin beat wolves, mages beat Kijin at range, barrier (Treyni) beats mages; counter ratio 2 for numbers | (ours), CK3 [src] |
| Caps | Max N field-spawned followers per player and per nation (Pikmin pattern) | (ours) |
| Anti-abuse | A subordinate is committed to one thing (job, patrol or army) at a time; registered at war declaration for a muster list that cannot change during the war window | (ours), D5 |

---

## 4. Minecraft precedent: followers, armies, nations, economy

| Mod / plugin | What it does | Lesson | Performance and griefing lessons | Source |
| --- | --- | --- | --- | --- |
| **Villager Recruits** (+ Rexcruits add-on) | Hire villagers with emeralds; price scales with level/class; config for cost; upkeep chests; add-on adds factions, taxes, land purchase with caps and upkeep, ranks needing claimed land, recruit count and an upkeep-payment streak | A rank ladder that consumes real inputs (land + upkeep streak) is a proven nation motor (we already have it) | Many entities near players lag; recruits must be commandable in groups (hold, follow, wander) | **[src]** https://www.curseforge.com/minecraft/mc-mods/recruits and https://www.curseforge.com/minecraft/mc-mods/rexcruits-recruits-addon |
| **MineColonies** | Citizens pathfind, craft, guard; raids | Heavy pathfinding and many citizens strain CPU and RAM; large buildings add cost; colonies need chunk activity so a server plugin wakes citizens periodically (batch size, interval 40 ticks, max entities per tick ~200 suggested for 5+ colonies and 300+ citizens) | Guard-patrol event stacking caused lag in a fix; **abstract the colony (no per-citizen entity) where possible** | **[src]** https://modrinth.com/mod/minecoloniesentityfix and https://www.curseforge.com/minecraft/mc-mods/pathfinding-edition-for-minecolonies |
| **Towny / Towny Advanced event war** | Towns, nations, plots, PvP toggles; event war can be a no-lasting-consequence PvP game or allow griefing; War Machine plugin's hard no-griefing stance drew requests for a toggle | Make land capture and damage configurable; protection windows are the proven anti-grief tool | Separate PvP and block-damage toggles; war shields after creation/surrender/end (PeaTowny) | **[src]** https://townyadvanced.github.io/eventwar.html and https://modrinth.com/plugin/peatowny |
| **Factions** | Claims by "power", power lost on death, raiding when power < land | Offline raiding of absent players was the classic server killer | Raid shields and "land value" balance needed | (memory) https://www.spigotmc.org/resources/factions.1900 |
| **Millénaire** | NPC villages with cultures, reputation, trades, quests, a "village project" | Reputation with a *culture* gates goods and quests: matches our rep bands | Old mod; village sizes controlled | (memory) https://millenaire.org |
| **Guard Villagers** | Spawns guards in villages that defend | Minimal and cheap: a static guard NPC reads as a living village | Keep counts low, cap per village | (memory) |
| **Create-based economies** (Numismatics, Create: Trading) | Coins, vendors, depots, automatic trade | Physical logistics as economy: belts and vendors are fun to build | Item-movement lag; shop dupe bugs; use depots with transaction caps | (memory) |
| **Lycanites Mobs** | Tame pets/mounts with levels, elements, summon staffs, bosses | Taming with a growth path and elements gives roles by element | Spawn control per player; summons must despawn | (memory) https://lycanitesmobs.com |
| **Ice and Fire** | Dragon eggs, stages 1-5 growth, whistle, commands, ownership | Growth stages with visible size and a catalyst are the "evolution" template | Heavy-size entities; chunk-loading dragons killed TPS | (memory) |
| **Recruit-style logistics**: stow/rouse (our legion) | Entity becomes NBT, no tick cost | Best performance tool we already own | Exploit: dupe through chunk unload; save UUID, not entity | repo (ECONOMY_POLITICS §8 item 10) |

### Cross-cutting rules extracted

1. **Abstract off-screen**: no per-follower entities when offline or distant; entities only when a player is near (MineColonies lesson).
2. **Cap field counts** per player/nation; make heavy jobs timer-based.
3. **Protection windows** (shields) beat hard "no grief" rules (Towny lesson); damage is a toggle, capture is a toggle.
4. **Owner-bound followers**: friendly-fire off, other players cannot loot or kill them outside war windows.
5. **Ladder with inputs, not clicks**: ranks cost land, upkeep streak and coins (Rexcruits).
6. **Server clock only** (D6); no client time.
7. **Griefing**: block damage only in registered war sites; no TNT/lava in wilderness near claims unless Towny-style flags allow it.

---

## 5. Fifteen extra Tensura-true systems (idea → why fun → Minecraft mapping → source)

| ID | Idea | Why it is fun | How it maps to Minecraft | Source / marker |
| --- | --- | --- | --- | --- |
| **X1** | **Naming ritual with a cost**: naming drains a share of the namer's magicule pool (EP/MP), leaves a "low-activity" debuff (hunger, slowness, no spell cast) for a fixed time; the stronger the target, the larger the share | Naming becomes a deliberate act, not a command; stakes make each name matter | Tensura NAMING_EVENT hook (listed in SOCIETY S3) + KubeJS effect; cost = `% of max magicule`, TOML | N1, N2; debuff (ours). Looper [src] |
| **X2** | **Name capacity (soul slots)**: how many named a player can sustain = f(max magicule, rank); beyond that a new name drains regen of the others | Forces choosing who to name; canon "too many names" risk | Count `permanentOwner == player` named entities; regen modifier; slots shown in a book | N1 + (ours) |
| **X3** | **Evolution festival (feast)**: evolution requires a feast at the nation hall: food items (a granary), music, witnesses, optional drink; success adds a mood/renown surge, failure delays | A social event with logistics; builds the hall and kitchen | Hall block with item sink + `ttl_festival` event; evolution trigger when thresholds met | N5, N8 + (ours) |
| **X4** | **Soul corridor (master-follower magicule link)**: a named follower draws regen from the master; the master shares a damage-split of 10 % up to a cap; if master is in "low-activity" followers' regen stops | Master matters even when away; roles become support lines | Attribute modifiers via KubeJS; checks each N seconds, range = same dimension | N4 (memory) + (ours) |
| **X5** | **Monster diplomacy**: wild tribes (goblin camps, lizardmen, orcs, wolves) have attitude; options: gift food, duel a champion, offer a name, trade; success yields an **alliance token** and a standing contract (food/guard/scout) | The "Jura Forest Alliance" arc as a repeatable structure; non-violent progression | Tribe state in world data; encounter NPC at tribe site; radiant `deliver`/`visit` boards | N8, LN vol. 2 ch. 7 [src title] |
| **X6** | **Great Sage analysis**: an Analysis skill that builds a % over observations/time on a target type; at 25/50/75/100 reveals weakness, drops, behaviour, hidden stats; later tiers (Raphael) analyse structures and nations | Rewards study, not grind; gives the player the "advisor in the head" voice | Per-player map `targetType -> progress`; sage voice in chat; tooltip upgrades | N9 [src] + (ours) |
| **X7** | **Predation and food chain**: wild populations tracked per biome; predators thin herds; **famine** raises the chance of a mutated "hunger" boss and an orc-style swarm (Orc Disaster) unless the region is fed (granaries, hunting) | Emergent event, ecological pressure on the player; reason to hunt | Chunk-group counters, tide-gated event director; swarm entity cap | N12 (memory) + (ours) |
| **X8** | **Magicule density**: each region has a density level (high near sealed bosses/Veldora's old cave, low in farmland); density scales spawn rank, regen of magicule, evolution speed and the cost of spells; cities build "filters" or "wells" | Geography matters; where you found a nation matters | World-data grid per 4x4 chunk; read by spawner hook and a HUD hint | N11 (memory) + (ours) |
| **X9** | **Kijin crafting (Kurobe orders)**: a named smith subordinate takes timed orders with a material list; quality from smith level + magicule infusion (feed) + a master's name; rare "named blade" chance | Craft specialist fantasy; offline compatible | Order board, stow while forging, output on login; uses Forge/artifice | N6, Kurobe [src] |
| **X10** | **Dwarven trade contracts**: standing weekly contracts with Dwargon: deliver X per week at a fixed price; reliability score gives priority, price bonus and Vesta-type minister events; failure to deliver loses reliability and a fee | Predictable economy; commitment mechanic; local coin standard (N13) | Contract record per nation; weekly tick; reputation with Dwargon; payout in treasury | N13 [src], Kaijin/Vesta [src] |
| **X11** | **Dryad forest maze (Treyni)**: a guardian zone that rotates routes/fog; passing needs the Dryad's leave (a token) or a champion duel | A non-violent border and a reason to ask permission | Fog/visibility and teleport-loop zone via KubeJS; token item | N6 [src] + (ours) |
| **X12** | **Titles on the person**: Holy Princess, Spy, Instructor, Samurai General are *titles* granted by a nation with a passive and a name tag; a nation's title ledger is public | Recognisable roles; cosmetic reward with real small buff | Title list on named entities; name-tag prefix; passive attribute | N6 [src] + (ours) |
| **X13** | **Soul seed (Harvest-festival revival)**: a fallen named subordinate leaves a "soul seed" for 3 days; a ritual at a hall with a rare catalyst revives them (at lower rank) | Death matters but stays gentle; retrieving the seed is a mini-quest | Item with NBT of the entity; revive from NBT; timer on the item | Canon revival (vol. 5, memory) + (ours) |
| **X14** | **Nation naming scene**: founding a nation needs a threshold (3 named, 1 road, treasury 10k) and a naming ceremony with witnesses; rank "Federation" requires 3 allied or recognised factions | The canon big beat is a ceremony with consequences | Charter change + event hook; announce in #world-news | LN vol. 3 ch. 1 [src title] |
| **X15** | **Stomach granary / Predator store**: a nation storage that accepts monster drops and converts them into *magicule stock* (feed for X3, X7 and X9); overflow spoils over time | Collecting monster parts feeds the nation; link between hunting and growth | Chest-like block, TOML values per item class, daily decay | N9 (Predator, [src]) + (ours) |

---

## 6. Top 15 for the designer

Ranked by feel per effort and by dependencies on what already exists (offices S1, expeditions S2, news, treaties).

| # | Pick | Why now | Depends on | Effort |
| --- | --- | --- | --- | --- |
| 1 | **X1 Naming ritual with a cost** | Core canon act; makes every name meaningful; 1 hook, 1 effect | Tensura naming event | S |
| 2 | **D1/O3 Return report in the Sage's voice** | The reward moment for every offline loop; cheap | expeditions S2 | S |
| 3 | **Single power rating, two resolvers (§3.2) + preview** | Makes war and expeditions coherent and trusted | S1 muster, W1 | M |
| 4 | **X3 Evolution festival** | Social event with logistics, canon-true | hall block, events | M |
| 5 | **X10 Dwarven trade contracts** | Predictable economy; commitment mechanic | ECONOMY §5.5 | M |
| 6 | **X2 Name capacity** | Prevents spamming names; adds choice | X1 | S |
| 7 | **X6 Great Sage analysis** | Study loop, advisor voice; scales into later tiers | skill hooks | M |
| 8 | **X5 Monster diplomacy** | Non-violent progression with tribes; canon arc | radiant boards | M |
| 9 | **X9 Kijin crafting orders** | Craft specialist, offline-friendly | S1 office | M |
| 10 | **D5/D3/D9 job rules** (one slot, bounded horizon, diminishing) | Anti-exploit baseline for all downtime loops | S2 | S |
| 11 | **X8 Magicule density** | Geography with meaning; founding site matters | world data | M |
| 12 | **X14 Nation naming scene** | Canon founding beat with threshold | nations.js | S-M |
| 13 | **X12 Titles on people** | Cheap recognition layer | S1 | S |
| 14 | **X7 Food chain / famine event** | Emergent events, reason to hunt | events, tide | L |
| 15 | **X13 Soul seed revival** | Softens death, adds a mini-quest | X1, hall | M |

Held back: **X4** (soul corridor: good but subtle balance), **X11** (maze: nice but visual-heavy), **X15** (granary: build when X3/X9 exist).

### Risks and checks before building

- Naming cost (X1) and name capacity (X2) must be tested against Tensura's real magicule attributes (verify via local boot).
- Auto-resolve numbers (§3.2) are (ours); calibrate by simulating 1000 battles against hand-played ones before locking.
- Any rule in §2.2 touching time must store `start` and `duration` server-side only.
- External sources: Tensura Fandom was unavailable; confirm canon marked (memory) against the LN text before it appears in-game.

## Sources

- Wikipedia: LN volumes list, Tensura character list, series page (fetched)
- Looper: https://looper.com/1122872/untangling-the-naming-of-monsters-in-that-time-i-got-reincarnated-as-a-slime
- ANN: https://animenewsnetwork.com/feature/2019-01-30/rimuru-tempest-and-robinson-crusoe-how-to-build-a-civilization/.142729
- EVE: https://www.eveonline.com/article/longer-queues-expected-skill-training-above-and-beyond-24-hours
- Warcraft wiki: https://warcraft.wiki.gg/wiki/Garrison_Mission
- Kotaku (AC recruits): https://kotaku.com/recruiting-rogues-and-restoring-rome-in-assassins-creed-5618406
- DAI war table: https://segmentnext.com/dragon-age-inquisition/war-table
- Bannerlord: https://taleworlds.com/en/Games/Bannerlord/Blog/69, https://www.nexusmods.com/mountandblade2bannerlord/mods/752
- CK3: https://www.pcgamer.com/crusader-kings-3-developer-diary-reveals-how-war-is-waged, https://www.naguide.com/crusader-kings-iii-combat-guide/
- Recruits/Rexcruits: https://www.curseforge.com/minecraft/mc-mods/recruits, https://www.curseforge.com/minecraft/mc-mods/rexcruits-recruits-addon
- MineColonies perf: https://modrinth.com/mod/minecoloniesentityfix
- Towny: https://townyadvanced.github.io/eventwar.html, https://modrinth.com/plugin/peatowny
