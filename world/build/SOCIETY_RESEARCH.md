# Society research: making the server feel like Tensura's world

Research only (no pack change), 24/11/2026, for Yasuke. Owner's ask: make the server feel like a society and like the
anime, "with all its intrigue, its econ, its politics, its combat, its subordinates and missions", look at Discord bots
"where countries fight other countries and you build stuff like infra", and (coordinator's scope addition) check which
existing mods already simulate this. Input for `world/build/ECONOMY_POLITICS_DESIGN.md` (parallel agent: shops, economy
sim, politics, roads, Laplace). Where a topic belongs to that doc (prices, shops, trade sim, road network, Laplace's shop)
this file only names the hook and hands it over.

Timeframe: just after the Kijin naming (anime S1 ep. 10); later canon (Walpurgis, Founding Festival, the Council of the
West) arrives through the era system and the World Chronicle, never before.

Markers: **[src]** checked on a fetched page (listed under Sources) · **[extract]** from a search-result extract only ·
**[jar]** read from the mod's `neoforge.mods.toml`/jar · **(memory, verify)** from knowledge, not checked this session ·
**(ours)** our interpretation, not canon. tensura.fandom.com, politicsandwar.fandom.com, nationstates.net and top.gg
refused automated fetches (402/403), so canon facts lean on Wikipedia's season pages.

---

## 0. What the pack already has (read first: almost everything below extends it)

| System | File(s) | State |
| --- | --- | --- |
| Nations = FTB party with a paid charter; value = renown + land + Public Works + treasury; ranks Hamlet→Kingdom; treasury, weekly upkeep, unpaid-upkeep debuffs (Neglect, Unrest); mutual alliances; war declaration with 24 h notice | `nations/nations.js`, `claims.js`, `upkeep_debuff.js`, `design/data/nations.toml` | **Built** |
| War limits: named-subordinate army muster (`army_min` 5), war hours 19-23, accept-or-active rule, points, surrender cost, reparations for a winning defender | `design/architecture/world-state.md` §6.5 | **Decided, not built** (no `muster`/`reparations` in `nations/`; the chronicle already accepts `muster` notes) |
| PvP rules pass (`pvp/pvp.js`) | world-state §6.2 | **Decided, not built** |
| Canon factions, reputation bands, guards/shops by band, domains (block guard), the road to a throne (vassal/usurper), tithes | `rep/rep.js`, `world/domains.js`, `factions.toml`; thrones world-state §6.6 | rep + domains **built**; thrones **not built** |
| World Chronicle: tide light/dark, milestones, conflicts, moods, rule per faction | `world/chronicle.js`, `world.toml` | **Built** |
| Radiant quest boards (kill/collect/visit/escort/clear/defend/hunt/build/deliver) | world-state §6.8 | **Decided, not built** |
| Absorption of uniques (duel, war, bequest, awakening), the Ten Legendaries | `absorb/*.js`, `registry.js` | **Built** |
| Walpurgis Hall (council room + Banquet Floor arena), `walpurgis_monthly` event | `arena/walpurgis.js`, `arenas.js`, `world.toml` | hall **built**, monthly council scene **designed** |
| Event director, World's Favor, Calamity, storms, moons | `events/*.js`, `events.toml` | **Built** |
| Story (Oath light/dark), party layer, cast NPCs | `story/*.js`, `party/party.js` | **Built** |
| Moral-choice scenes, two roads (good/grey/dark costs) | `choices/*.js`, `roads/roads.js` | **Built** |
| Companions (hired Easy NPCs), necromancer legion (Tensura-owned undead, stow/rouse as NBT) | `sidequests/companions.js`, `necro/legion.js` | **Built** |
| Free Guild board, artificer commissions, side jobs, 40 adventure sites | `economy/guild.js`, `artifice/commissions.js`, `sidequests/*`, `GUILD_DESIGN.md` | **Built** (boards redesign in GUILD_DESIGN) |
| Discord: `TtlDiscord.post` (sdlink CUSTOM → #story), `TtlSdlink.channel(key)` (JDA, any `[channels]` key), Hall of Souls weekly recap, edited #leaderboard, roles incl. `Nation · ` roles | `discord.js`, `discord/*.js`, `discord.toml` | **Built**. The master plan's #voice-of-the-world, #wars-and-treaties and per-nation channels do not exist yet |

Conclusion: the skeleton of a society (nations, factions, treasury, war, council hall, chronicle, Discord) is there. What
is missing is the **connective tissue**: things nations do *to and with each other* between wars (treaties, envoys,
intelligence, rumours), **roles for subordinates**, and a **news feed** that makes the world talk.

---

## 1. What makes Tensura's world feel like a society

### 1.1 Canon facts used below

| # | Fact | Where | Marker |
| --- | --- | --- | --- |
| C1 | Naming makes monsters evolve: goblins/direwolves (ep. 3), the ogres become Kijin as Benimaru, Shuna, Shion, Hakurou, Souei, Kurobe (ep. 10), orcs become High Orcs and Geld the Orc King (ep. 15), lizardmen become dragonewts (ep. 16) | S1 Wikipedia | [src] |
| C2 | Each Kijin gets a job right after the naming: Benimaru samurai general, Shuna priestess/weaver, Shion secretary/bodyguard, Souei covert ops, Hakurou instructor, Kurobe smith | LN vol. 2 / anime | (memory, verify) |
| C3 | Gelmud (a majin) gets Geld to make an orc calamity; Laplace is his messenger to Gabiru; Clayman is the mind behind the orc army; Clayman's harlequins (Teare, Footman) revive Charybdis through Phobio; the gang is the **Moderate Harlequin Alliance** | S1 eps. 9-19 | [src] |
| C4 | Rimuru sends Souei to negotiate an alliance with the lizardmen (ep. 12); the **Jura Forest Alliance** of lizardmen, goblins and orcs forms (ep. 15) and becomes the Jura Tempest Federation, recognised as a nation | S1 eps. 12, 15 | [src] |
| C5 | Gazel Dwargo exiles Kaijin and sends a ninja after Rimuru (ep. 5); duels Rimuru, then proposes a treaty (ep. 15); sends Vesta (ep. 16) and 100 Pegasus Knights against Charybdis (ep. 19) | S1 | [src] |
| C6 | The Three Beastketeers come from Eurazania; trade and technology deals follow ("Trade with the Animal Kingdom") | S2 eps. 25-26 | [src] |
| C7 | Falmuth ("The Scheming Kingdom of Falmuth", ep. 28) allies with the Western Holy Church and sends three Otherworlders to provoke Tempest with false accusations, to make the monster nation look bad to everyone; invasion, Shion's death, Rimuru's Harvest Festival (eps. 29-35) | S2 | [src] (ep. 29 recap) |
| C8 | Falmuth's deeper motive: Tempest's road between Dwargon and the West takes the trade (and tolls) that ran through Falmuth | LN vol. 4-5 | (memory, verify: no fetched source confirms it) |
| C9 | After the war, Blumund, Dwargon and Sarion agree on one cover story at a summit; Youm is endorsed as Falmuth's new king (eps. 38-39) | S2 | [src] |
| C10 | Laplace proposes Walpurgis; the banquet opens (ep. 46); Clayman's lies are exposed; Milim was only faking his control (ep. 47) | S2 | [src] |
| C11 | The Rosso family and the Five Elders (Granville, Maribel) rule the West from the shadows; Duke Muese tries to put Rimuru in debt (ep. 24) | S3 eps. 6-24 | [src] |
| C12 | Founding Festival: invitations to all rulers; Tempest's coins are useless abroad, merchants accept only dwarven coins; Gard Mjöllmile is put in charge of Tempest's finances; a martial arts tournament; a letter from the **Council of the West** | S3 eps. 12-24 | [src] |
| C13 | Hinata and Rimuru reconcile; two Saints stay in Tempest to build a church | S3 ep. 11 | [src] |
| C14 | Fuze is Blumund's guild master **and** assistant in its intelligence department | GUILD_DESIGN §1.1 | [extract] |
| C15 | Geld's orc corps build Tempest's roads; public works make the Federation | anime S1-S2 | (memory, verify) |

### 1.2 The six pillars, translated

| Pillar | What produces the feeling in canon | Gameplay mechanic that produces it on a 5-20 player server | Extends |
| --- | --- | --- | --- |
| **Intrigue** | Nobody fights openly first: Gelmud names an Orc Lord, Clayman works through messengers (C3), Falmuth fabricates a pretext (C7), the Rosso family works through debt (C11). Information is a weapon, and a scheme exposed is a defeat | An **intelligence broker** (Fuze, C14; Laplace for the dark lane) sells facts about other nations; **covert operations** (smear, bribe, counter-intel) cost coins and a subordinate, with a chance of public exposure; **secret treaties**; **rumours** generated from real state | `nations.js` (read API), `rep.js`, `economy/sinks.js`, chronicle tide; Laplace → ECONOMY_POLITICS_DESIGN |
| **Economy** | Tempest becomes the trade hub (C6, C8); coins and finance matter (C12: useless coins, Gard as minister of finance); small Blumund depends on its neighbours | Treaty-based **trade pacts** between nations linked by a road; a **weekly public gazette** of treasuries, upkeep and trade; a **finance minister** subordinate | `nations.js` treasury, `life/trade_roads.js`, merit; prices/shops → ECONOMY_POLITICS_DESIGN |
| **Politics** | Treaties and recognition (C4, C5), summits that agree a story (C9), a council where words start wars (C10), a council of nations (C12) | **Typed treaty ledger** (NAP, trade pact, tribute/vassal, alliance), **Recognition by the World** through canon-faction relations, a **monthly Walpurgis council with votes** | `nations.js [diplomacy]`, `arena/walpurgis.js`, `walpurgis_monthly`, chronicle |
| **Combat** | Power is named and visible (C1); war is a political tool with a pretext (C7) and a settlement after (C9); duels settle disputes (Gobta vs Gabiru ep. 11, Gazel vs Rimuru ep. 15) | Finish the §6.5 war rules; add **casus belli**, a **value band** for targets, **Rebuilding** protection for the loser, **champion duels** in the Banquet Floor arena, objectives that are not blocks | §6.5, `absorb/*`, `arena/arenas.js` |
| **Subordinates** | Naming creates loyal officers with jobs (C1, C2); Souei is the envoy and spy (C4), Geld the builder (C15) | **Named subordinates hold nation offices** (general, steward, envoy, builder, smith, priestess) with small effects; **expeditions**: send a subordinate on a timed mission while you are offline | Tensura naming + permanent owner (as `necro/legion.js`, muster in §6.5), Easy NPC; Better Subordinates (MODS_RESEARCH M2) |
| **Missions** | Envoys (C4, C6), escort and investigation, construction (C15), defence against a calamity (Orc Lord, Charybdis) | **Envoy missions** to canon courts, **construction contracts**, **nation weekly objectives** shared by members, investigation sites that yield intelligence | radiant `deliver`/`build`/`escort` (§6.8), `sidequests/*`, the 40 adventure sites |

---

## 2. Discord nation games and Minecraft nation servers

### 2.1 Which bot the owner probably means

**Most likely: Politics and War (P&W)**, a browser nation game whose community lives on Discord through bots
(Locutus, "300+ commands"; Nozomi with a war monitor, raid finder and alerts when nations leave beige [src: GitHub]).
"Infra" is P&W's own word: every city buys **infrastructure**, which sets population and gives **one improvement slot per 50
infrastructure** [src: PWPedia], and wars destroy it. Countries declare war on countries, alliances blitz each other at the
UTC day change [src].

If the owner means a **Discord-native** bot (commands typed in Discord), the candidates are:

| Bot | Loop | Marker |
| --- | --- | --- |
| **War Bot** (Kushagra Pant) | Territories on a world map, ideologies, capitals, auto-tax 24/7 even offline, buildings (radar, railway, statues, financial centres), market, alliances / NAPs / truces / partial treaties, peace treaties with borders and reparations, annexing a capitulated treasury, a "midnight truce" | [src: its update pages] |
| **League of Nations** (top.gg 449719890312691715) | Buy and sell infrastructure, train troops, structures, research, alliances, war | [extract] |
| **World Nations** (top.gg 1404954489114591332) | Build a country from scratch; population needed for factories and infrastructure; companies | [extract] |
| **Frontline** | Provinces on a map of Europe, armies, alliances, sanctions, wars | [extract] |

Ask the owner (decision O1). Either way, the loops are the same and are analysed below.

### 2.2 Core loops compared

| Element | Politics and War | NationStates | Rival Regions | War Bot | Lesson for us |
| --- | --- | --- | --- | --- | --- |
| Building | Infra per city → improvement slots (1/50 infra) [src] | none; policies via issues | 11 regional departments; a region must hold one 30 days for its bonus; 10 department points per account per day; Education ≥ 100 to work in them [extract, fan guide] | Buildings boost a territory's tax; capitals [src] | We have it: Public Works, ranks, merit. Add **offices** (departments) held by subordinates |
| Daily rhythm | Turns (a turn clock is shown on every page; 2 h each, memory) | Issues arrive on a timer (memory, verify) | Daily points | Auto-tax 24/7 [src] | One **daily tick** and one **weekly tick**; nothing needs you online at a time |
| Economy | Resources, trade market, alliance taxes (memory) | Census stats move with choices (memory) | Oil, gold, ore, uranium, diamonds; work and income [extract] | Coal/iron, steel factories, market; own tax rate [src] | Treasury + trade pacts; prices → ECONOMY_POLITICS_DESIGN |
| War | 100 resistance per side [extract]; MAPs: start 6, +1 per turn, max 12; ground 3, air 4, naval 4, missile 8, nuke 12 [src]; type (ordinary/raid/attrition) fixed at declaration [src]; raid war = 100 % loot [src] | Regional raiding: invaders vs defenders over a region's delegate (memory) | Damage from Strength [extract] | Declare/peace, capitulation, reparations, annex treasury [src] | **Budget per war** (points per day), a **declared war type** (glory / tribute / throne), reparations (we have) |
| Loser protection | **Beige**: a defeated nation cannot be attacked for a while [extract]; beige nations without wars recruit 15 % more per day (2025 update) [src] | — | — | Midnight truce [src] | **Rebuilding** status after a lost war |
| Range | War range by nation score (memory: about 75 %-250 %, verify); spy range −60 % to +150 % of score [src] | — | — | — | **Value band**: declare only on nations within a band of your value |
| Espionage | No war needed, no MAPs; **1 op/day** (2 with a project); intel, assassinate spies, terrorize civilians, sabotage units/missiles/nukes; three safety levels trade cost for odds [src] | Telegrams, regional politics (memory) | — | Spy planes, radar [src] | Information-first espionage, one op a day, safety levels, exposure |
| Diplomacy | Alliances with treaties (MDP/ODP/protectorate, memory), Discord embassies | Embassies, World Assembly, delegates (memory) | Parliaments, parties, elections, government types [extract] | Alliances, NAP, truce, partial treaties, ally-only market [src] | Typed treaties, a council with votes |
| News | Bots post wars, beige exits, raids [src] | "Happenings" feed (memory) | — | `-top power` [src] | **#world-news + #rumours + weekly gazette** |

### 2.3 Minecraft nation servers: what worked, what killed them

| Server / system | What worked | What hurt or killed it | Marker |
| --- | --- | --- | --- |
| **Towny / EarthMC** | Towns pay daily upkeep from a town bank; a bankrupt town becomes a ruin and is reclaimable, then deleted; nations add bonus claims | Dead towns squatting land → EarthMC added **overclaim** (claim over claimed chunks) with a protected homeblock and protected claims for single-resident towns; later raised upkeep | [extract: EarthMC docs/blog, Towny server wikis] |
| **SiegeWar** (Towny add-on) | A siege = **7 hours of fighting spread over a weekend**; towns cannot be damaged or looted during a siege; capitals cannot be captured and get double immunity after; non-capitals may go **Peaceful** (immune to sieges, but can be subverted) | — (still used) | [src: SiegeWar wiki] |
| **Civcraft** (Citadel, prison pearl) | Deep player-made politics; famous wars | Only members of power factions had agency; pearling judged unsound by its own ex-developer; botting crashed the economy; hosting money and backups ended a revival | [extract: Medium posts, 2015 blog, r/Civcraft] |
| **Factions** (classic plugin) | Fast PvP drama | Offline raids, TNT cannon meta, the biggest faction farms the rest → empty servers | (memory, widely known) |

### 2.4 Rules we take from this

1. **Wars are for people, thrones and treasuries, never blocks.** Already decided (§6.5: claims untouched); SiegeWar and the
   Factions graveyard confirm it.
2. **Fixed windows and an active defender.** War hours (19-23 Brussels) and `accept_or_active_days` (§6.5) are SiegeWar's
   battle sessions and War Bot's midnight truce.
3. **Protect the loser** (P&W beige): after a lost war, *Rebuilding* for N days: no war can be declared on the nation, upkeep
   halved, Voice line.
4. **Range**: declare only on a nation within a value band of yours (P&W war range), unless it declared on you first or
   breaks a treaty with you.
5. **Daily budgets, not grind**: one covert op per nation per day, one intel purchase per soul per day, war points per day
   (P&W MAPs/spy ops, Rival Regions' 10 points/day). Nobody wins by staying online longest.
6. **Progress while offline**: daily and weekly ticks, subordinate expeditions, 48 h async votes (War Bot auto-tax).
7. **Dead nations fade, they are not looted**: the upkeep debuff ladder already does this; the era rule "claims of players
   inactive 90 days expire" (master plan §14) is our overclaim.
8. **The news feed is the glue**: P&W lives through its bots; NationStates through its happenings feed.
9. **No power-faction monopoly**: member cap 5 (built), value band, Rebuilding, World's Favor, solo paths (Free Guild,
   faction membership).

---

## 3. Mechanics for our pack

Effort: S ≤ 1 work package (~70 min), M 2-3, L 4+. "Hook" = the existing file it extends. Every Discord line goes through
`TtlDiscord.post` (#story) or `TtlSdlink.channel(key)` with a new key in `discord.toml [channels]` (decision O8).

### 3.1 Politics

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | **Typed treaty ledger**: `alliance` (exists), `nap` (no war for N days), `trade` (see E1), `tribute` (weekly coins from A to B), `vassal` (B follows A's wars, A protects B), `ceasefire` (ends a war, N days). Both owners sign (`/ttl nation treaty offer|sign|break`); durations; breaking one costs renown and a mood band with every canon faction ("oathbreaker") and gives the victim a casus belli | Words bind; betrayal has a price | Gazel's treaty (C5), the summit (C9), Clayman's broken alliances (C10) | `nations.js` `ally_to` → `treaties[]`, chronicle, `rep.js` moods | "Tempest Watch and Ironhold sign a pact of non-aggression (30 days)." | M | Low |
| P2 | **Recognition by the World**: a nation is *recognised* when N canon factions (default 3) are Friendly+ with its owner or envoy and it is rank Village+; recognition unlocks `trade`/`vassal` treaties, a title and the council seat. Lost when it drops below | Being a "real" country is earned | The Federation recognised (C4); the Council's letter (C12) | `rep.js`, `nations.js` rank poll, master plan event "Nation Recognised" | "The World recognises the nation X." | S | Low |
| P3 | **Walpurgis council, monthly, with votes**: seats = recognised nation owners + Legendary holders (the Ten); 1-3 motions drawn or proposed (sanction a nation: +25 % upkeep for 2 weeks; recognise a throne claim; pardon an oathbreaker; a "world law" for the month, e.g. war hours or a guild tax); 48 h async vote (`/ttl council vote`), quorum, results posted. Attending the scene in the hall is flavour, not required | A table where words start wars | C10; world-state `walpurgis_monthly` | `arena/walpurgis.js`, `events/director.js`, chronicle | Agenda when it opens, result with the tally | M | Medium (balance of laws) |
| P4 | **Casus belli**: a war needs a reason (broken treaty, exposed covert op against you, a throne road conflict, a refused envoy). Without one: double renown cost and every canon faction one mood band worse for 14 days | Wars need a story; aggressors pay | Falmuth's fabricated pretext (C7) | §6.5 declare check | The reason is in the declaration line | S | Low |

### 3.2 Economy (hooks only; design in ECONOMY_POLITICS_DESIGN)

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 | **Trade pact** (a P1 treaty type) between two nations whose capitals a road joins (trade road or Public Works road): weekly income to both treasuries from road length and the road's visitors (merit usage counts); the pact ends during a war between them; a third nation's covert op can "disrupt" it for a week | Roads are wealth; Tempest as the hub | C6, C8, C15 | `life/trade_roads.js`, merit usage, `nations.js` weekly bill | Weekly gazette line | M | Inflation → keep under the 80 % sink target |
| E2 | **Weekly gazette** (Sunday, with the Hall of Souls recap): per nation treasury change, upkeep paid/owed, debuff stage, treaties signed/broken, wars, top Public Work; one line of mint/burn | The world has a public economy | Gard as finance minister (C12) | `discord/hall.js`, `TtlEcon.report`, `nations.js` | #world-news, Sunday 20:00 | S | None |
| E3 | **Festival**: a nation spends treasury to host a 1-hour festival (invites go to every nation, a tournament on the Banquet Floor or Labyrinth, visitors give renown and Public Works usage) | Soft power | Founding Festival (C12) | `events/director.js`, `arenas.js` | Invitation, winner | M | Low |

### 3.3 Intrigue (information first, no griefing)

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| I1 | **Intelligence broker**: Fuze (Blumund guild, light/any) and an Outcast contact or Laplace (dark lane) sell one report per soul per day about another nation: treasury band, debt stage, last muster size, treaties (secret ones only on a good roll), members' days since last seen, active covert ops against the buyer. Safety level (cheap/normal/covert, P&W) sets cost and the chance the target is told "someone bought intelligence on you" (never who, unless "cheap" fails) | Knowledge is power | Fuze's intelligence dept (C14), Laplace (C3), Souei (C2) | `nations.js` read API, `TtlEcon.charge`, Easy NPC dialog | none (private) | S-M | Low (read-only) |
| I2 | **Rumour mill**: once a day the chronicle turns real state into an unnamed rumour ("Merchants in Blumund say a nation of the east has not paid its soldiers in two weeks" = a nation at Unrest). True by construction, vague by design; 1-3 a day; never about Life 1 or personal data | The world talks | The Voice of the World / Laplace's gossip | `world/chronicle.js` view, nations state | #rumours (new) | S | Low |
| I3 | **Secret treaties**: any P1 treaty can be signed secret: not posted, hidden from `/ttl nation info`; revealed when invoked (a secret ally joins a war), by I1 on a good roll, or by exposure of an op | Hidden alliances | Moderate Harlequin Alliance (C3), the Rosso family (C11) | P1 | "A secret pact comes to light: …" on reveal | S (on top of P1) | Low |
| I4 | **Covert operations** (one per nation per day, cost coins, needs a named subordinate in the Envoy/Spymaster office, S1): **smear** (target nation's owner −5 rep with one canon faction), **bribe** (your +5 with a faction, diminishing), **disrupt trade** (E1 pact pays nothing this week), **counter-intel** (blocks ops against you for 3 days, reveals the next attempt). Success and exposure odds from safety level and the target's counter-intel. **Exposed** = public post naming the actor, the victim gets a casus belli (P4), the actor −10 renown | Schemes with real risk | Falmuth's smear (C7), Duke Muese's debt trap (C11), Souei (C2) | `rep.js`, `TtlRoads.pay` (the dark road's costs for smear/bribe), `nations.js` | Only when exposed | M | Medium: tune so it never decides a war; never touches blocks, items, skills or a soul's own story |
| I5 | **Dark-lane schemes**: the Outcast board (radiant, designed) posts "scheme" jobs that open a canon conflict, the Clayman model the chronicle already has (Walpurgis → Eurazania in play) | Someone pulls strings | C3, C10 | radiant `outcast_contact`, chronicle conflicts | through #story as today | S (once radiant exists) | Low |

### 3.4 Combat and war

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| W1 | **Build §6.5** (muster of named subordinates, war hours, accept-or-active, points, surrender, reparations) plus the **value band** (target value 50 %-200 % of yours, unless it declared on you or broke a treaty) and **Rebuilding** (loser: 7 days without new declarations against it, upkeep halved) | Countries fight countries, fairly | Orc War, Falmuth's invasion | `nations.js`, new `pvp/pvp.js` | Declaration with a countdown, daily score, peace terms | L | Medium (PvP balance; test with bots) |
| W2 | **Objectives that are not blocks**: during war hours, a war banner at a neutral landmark between the two nations (or a throne) scores points per minute held, like SiegeWar banner control / Elite Tensura's Ley Nexus | Battles have a place | Holding the marsh against the horde | §6.5 `raid_objective`, `life/landmarks.js` | "X holds the Sealed Cave shrine" | M | Low |
| W3 | **Champion duel**: two owners may settle a dispute (or end a war) by a 1v1 champion duel on the Banquet Floor; the result counts as surrender terms or a fixed war score | Duels decide things | Gobta vs Gabiru (ep. 11), Gazel vs Rimuru (ep. 15) | `arena/arenas.js`, `absorb` duel pact (lethal = false) | Result | S | Low |
| W4 | **A shared enemy**: Calamity and horde events tally each nation's contribution and give a joint "Alliance of the Jura" title to all nations that took part | Cooperation, not only war | The Jura Forest Alliance against the Orc Lord (C4) | `events/calamity.js`, world-state §6.1 `horde_raid` | Contribution table | S | Low |

### 3.5 Subordinates

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | **Nation offices held by named subordinates**: `/ttl nation appoint <office>` while looking at a subordinate that is Tensura-named and permanently owned by a member (the same check as the §6.5 muster: `getExistenceFrom(e).getPermanentOwner()`, `getName()` non-empty, **verify** from KubeJS). One per office per nation; the record keeps its UUID, name and owner; it counts while alive (checked at the daily tick from the record, not from a loaded entity, so offline nations keep their offices). Offices (small, numbers ours): **General** (Benimaru: muster counts the General's subordinates ×1.5), **Steward** (Rigurd/Gard: upkeep −10 %, weekly ledger in `/ttl nation`), **Envoy/Spymaster** (Souei: enables I4, −25 % on I1, envoy missions +rep), **Builder** (Geld: merit ×1.2 in the nation's Public Works), **Smith** (Kurobe: +1 artificer commission per day for members), **Priestess** (Shuna: a weekly blessing roll, e.g. regeneration at home). Death empties the office with a Voice line | Your named monsters run your country | C1, C2, C15 | Tensura naming, `necro/legion.js` ownership pattern, `nations.js` | "Souei has been appointed Spymaster of X." | M-L | Medium: verify the existence reads; entity counts stay as today (offices need no extra entities) |
| S2 | **Expeditions**: send a named subordinate on a timed job (2-12 h) from a board: scout (reveals a wild boss spot or a nation's last muster), trade run (coins to the treasury), envoy (rep with a faction), escort a caravan, gather. The entity is **stowed** as NBT while away (as the legion's dormant state) and returns at the next login of its owner; failure = injured (unavailable 24 h), death only on jobs marked dangerous. Works while you sleep | Subordinates act for you; time zones stop mattering | Souei's scouting, the Beastketeers as envoys (C6) | `necro/legion.js` stow/rouse, radiant templates, `TtlEcon` | Returns with results ("Gabiru's expedition returns from the marsh with 3 gold") | M | Medium: stow/rouse must keep Tensura's existence data (the legion already proves the NBT route for Tensura undead; **verify** for named goblins/ogres) |
| S3 | **Naming and evolution as news**: "A Name Is Given" (planned) + nation prestige (+renown) + Discord line; a subordinate's evolution (Kijin, High Orc) is a server line | Naming is the anime's core act | C1 | Tensura NAMING_EVENT (manas-integration), `discord.js` | "X names the ogre Y. Y becomes a Kijin." | S | Low |

### 3.6 Missions

| # | Mechanic | Feel | Anime | Hook | Discord | Effort | Risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 | **Envoy missions**: carry a sealed letter and a gift to a canon court (Gazel's throne, Blumund's king or Fuze, the Lizardmen chief); outcome by rep, gift value and the Envoy office; success = rep for every member, counts toward P2; failure (rep too low) = an insult rumour (I2) | Diplomacy is a journey | C4, C5, C6 | radiant `deliver`, `sidequests/side.js` deliver kind | "The envoy of X is received at Dwargon." | S-M | Low |
| M2 | **Construction contracts** from canon factions: a bridge, an inn, a road stretch (radiant `build` in a Public Works chunk), paid in coins + rep + merit | Builders matter | Geld's corps (C15) | radiant `build`, merit | Completion | S | Low |
| M3 | **Nation weekly objectives**: three shared goals per nation per week (pay X into the treasury, finish N radiant quests, host a festival, hold a treaty, complete an envoy mission); progress from all members, offline-friendly; reward to the treasury + renown | Members pull together | The Federation's growth | `nations.js` weekly tick | Gazette | M | Low |
| M4 | **Investigation sites yield intelligence**: some of the 40 quiet adventure sites drop an "intelligence token" (a free I1 report or an I3 reveal) | Investigation has a payoff | Souei, Fuze | `sidequests/places.js`, GUILD_DESIGN §6.1 | none | S | Low |

### 3.7 Small server, time zones, solo players

- 5-20 players and a cap of 5 per nation means 2-5 nations. Every mechanic above works with 2 nations, and canon factions
  are the "other countries" when players are few (envoys, recognition, thrones).
- Nothing requires being online at a set time except war hours (already decided, Brussels evening). Votes are 48 h, ops and
  intel are daily budgets, expeditions run offline, ticks are daily/weekly.
- Solo souls: the Free Guild ranks, faction membership (world-state §6.6), selling intelligence to nations (M4 tokens are
  tradeable), and being hired as a champion (W3). (Elite Tensura's "Lone Wolf" line is the same idea, §4.)

---

## 4. Existing mods vs building it ourselves

Scope: NeoForge 1.21.1 mods that simulate nations, factions, diplomacy, armies, workers, missions or intrigue, with a
focus on Tensura integration. MODS_RESEARCH §2 already covers the Tensura content add-ons (Better Subordinates, Beyond
Adventures, All The Adventure, …); not repeated. Searched: Modrinth API (`nation`, `faction`, `kingdom`, `diplomacy`,
`recruits`, `tensura`), CurseForge (cfwidget API + web search), GitHub. Jars were downloaded into
`scratchpad/mods-inspect/<mod>/` and read as zip data only (never run). The rule that decides most rows: CLAUDE.md rule 6
"never add … a second claims/nations/minimap mod" (FTB Chunks/Teams + `nations.js` are the one system), master plan D13
(Elite Tensura not as a core), §9 "No MineColonies: too heavy", and the pregenerated hand-built world (no random worldgen).

| Mod | Version, loader | Deps | Licence | Updated · downloads | Simulates | Tensura integration | Conflicts with ours | Worldgen | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [Elite Tensura Addon](https://www.curseforge.com/minecraft/mc-mods/elite-tensura-mod) | 1.0.2.1-V2 (02/08/2026) 1.21.1 NeoForge; 1.0.2.2 (20/09/2026) has no version tags | Tensura, ManasCore, FTB Chunks/Teams required; UBS, Create, FTB Quests, Curios optional [page] | not stated | 20/09/2026 · 197k CF | Nations on FTB teams: doctrines, upgradable Nation Core (siege target), six Wonders, missions and a contract board, reputation-gated diplomacy, war as a territory-weighted point campaign with neutral **Ley Nexus** sites, peace terms NAP / tribute / **vassalage**, a history ledger, a Walpurgis council voting on war, treaties, claims and pardons, seasons; plus 11-22 new skills, 180+ titles. Nation/Walpurgis/season systems are gamerules, **off by default** [page] | Native (a Tensura add-on) | A second nations and council system on the same FTB teams; its skills and titles bypass the skill registry; D13 | not stated | **Skip.** Jar (10.9 MB) exceeded the fetch limit, not inspected. Borrow: Ley Nexus (W2), peace terms (P1), history ledger (chronicle), wonders (merit big works) |
| [Manas Ascendance](https://www.curseforge.com/minecraft/mc-mods/manas-ascendance) | 1.1.0-beta (22/10/2026) NeoForge + Fabric 1.21.1 | neoforge ≥ 21.1, architectury ≥ 13.0.8, **tensura**, **manascore_config**, **ftbchunks** required [jar] | ARR [jar] | 22/10/2026 · 110k CF (per-file counts ~500, inconsistent) | Three alignment factions (Holy/Majin/Chaos) assigned automatically, world influence, Demon Lord / Hero titles with challenges, council meetings with votes, an arena, a Walpurgis gate and Hero Council gate block [page][jar] | Mixins into Tensura's `ReincarnationMenu`, `DeathHandler`, `ResetScroll`, `ReverserSkill`, `MarionetteHeart`, the dwarf and villager entities [jar] | **Hard conflict**: our Life 1 → Life 2 death and the Great Sage reincarnation ceremony (ttl-portals) run through the same menu and death handling; its factions duplicate the Oath path and the chronicle tide; a second Walpurgis | blocks only | **Skip.** Idea already ours: alignment influence = chronicle tide |
| [Tensura x MineColonies](https://www.curseforge.com/minecraft/mc-mods/tensura-x-minecolonies) | 0.2.4 (05/10/2026) 1.21.1 NeoForge | minecolonies ≥ 1.1.1319, structurize, blockui, domum_ornamentum, nightmareutils, tensura ≥ 2.0.1.0, manascore ≥ 4.0.0.2; trnightmare optional [jar] | GPL-3.0-only [jar] (page: none) | 05/10/2026 · 104k CF | Named goblins/orcs/lizardmen/dwarves as colony citizens ("two bodies, one identity": worker or subordinate), colony reputation, raids, assassins, magicule barriers, **a subordinate sent as envoy** with tiers Diplomacy → Alliance → Covenant, rival faction settlements, conquest, masterwork weapons; alpha, diplomacy/warfare off by default [page][jar] | Native | Needs MineColonies (rejected: too heavy); its own faction reputation next to `rep.js`; weapons that grow (gear balance) | **yes**: `worldgen/structure` + `structure_set` for rival settlements [jar] | **Skip.** Borrow: envoy tiers and the subordinate-as-worker idea (S1, S2, M1) |
| [MineColonies](https://www.curseforge.com/minecraft/mc-mods/minecolonies) | 1.1.1420 (15/11/2026) 1.21.1 NeoForge | Structurize, BlockUI, Domum Ornamentum, Multi-Piston [page] | GPL-3.0 (Modrinth); CF empty | 15/11/2026 · 90.8M CF | Colony with NPC workers, town hall, barracks, university | none (only through the add-on above) | Rejected in the master plan (§9: too heavy); entity load on node3 | building schematics, no world structures | **Skip** (decision stands) |
| [Villager Recruits](https://modrinth.com/mod/villager-recruits) (talhanation) | 1.15.2 (04/11/2026) 1.21.1 NeoForge | none listed [MR API] | ARR | 04/11/2026 · 470k MR | Hire villager soldiers, command groups and formations, factions with diplomacy, claims and sieges [page] | none | Its own factions + claims (second claims/nations); villager armies beside Tensura's subordinates and the named-army muster; many extra entities | none listed | **Skip.** The Workers add-on has no 1.21.1 NeoForge build [MR API] |
| [Frontier Cohorts](https://www.curseforge.com/minecraft/mc-mods/frontiercohorts) | 2.0.19 beta (28/09/2026) 1.21.1 NeoForge | none listed | not stated | 153 CF | Unofficial Recruits recreation: recruits, formations, factions, diplomacy, upkeep/morale, claims "where enabled"; sieges unfinished [page] | none | Same as Recruits; tiny user base | none stated | **Skip; drop it from the master plan's Phase 3 options** (O11) |
| [Kingdoms & Sieges](https://modrinth.com/mod/kingdoms-sieges) | 1.21.1 NeoForge/Forge/Fabric | none | ARR | 21/11/2026 · 3.8k MR | Bell-and-banner claims, siege engines breach them [MR] | none | Second claims; block-breaking sieges | loot only | Skip |
| [Kingdom: Civilization Expansion](https://modrinth.com/mod/kingdom-civilization-expansion) | 1.21.1 NeoForge | none | ARR | 29/07/2026 · 0.9k MR | Villages grow into kingdoms with rulers, armies, diplomacy, wars, automatic borders and claims [MR] | none | Claims; villages on the canon map would grow on their own | village growth | Skip |
| [Nations & Villagers – AI Reborn](https://modrinth.com/mod/nations-villagers-ai-reborn) | 1.21.1 NeoForge | MCEF 2.1.6 on the client; optional Ollama/voice tools [MR] | Apache-2.0 | 23/11/2026 · 4.4k MR | AI citizens, cities, banks, a stock exchange, diplomacy, war, sieges, vehicles; land bought from a "Country Seller" [MR] | none | Second nations + economy; a browser engine on clients | crude oil in worldgen | Skip |
| [Village Diplomacy](https://modrinth.com/mod/village-diplomacy) | 1.21.1 multi-loader | MCA / Guard Villagers optional | ARR | 12/11/2026 · 2.3k MR | Villages with relationship states, **grievances, ultimatums, mobilisation**, truces, per-player reputation, prices by reputation [MR] | none | A second reputation next to `rep.js` (vanilla villages) | none | Skip. Borrow: grievance → ultimatum → war ladder (P4) |
| Claims/faction mods: [Open Parties and Claims: Warfare](https://modrinth.com/mod/open-parties-and-claims-warfare) (MIT, 5.7k; raid windows, war lives, Discord webhooks; needs OPaC), [Nation](https://modrinth.com/mod/nation) (ARR, 369; needs OPaC + Xaero), [Easy Factions and Claims](https://modrinth.com/mod/easy-factions-claims) (MPL-2.0, 1.5k), [NeoFactions](https://modrinth.com/mod/neofactions) (CC0, 4.1k), Shard's Factions, Terrabounds Faction Claims | 1.21.1 NeoForge | — | as listed | 2026 | factions, ranks, claims, chunk wars | none | Second claims/nations, or OPaC (a second claims mod) | none | Skip all |
| [Diplomacy: Player Interactions](https://modrinth.com/mod/diplomacy) | 1.21.1 NeoForge/Fabric | none | ARR | 04/08/2026 · 149 MR | Alliances, enemies, profiles, a PvP rule [MR] | none | Duplicates `nations` ally + the PvP pass | none | Skip |
| [Bonecraft: Dominion](https://modrinth.com/mod/bonecraft-dominion) | 1.21.1 NeoForge/Fabric | — | ARR | 24/11/2026 · 1.4k MR | Undead minions as farm/wood/guard workers, a necromancer colony [MR] | none | Overlaps `necro/legion.js` | not stated | Skip |
| Millénaire on 1.21.1: [Millenaire rewrite](https://github.com/gblfxt/Millenaire-rewrite-1.21.1) (0.3.0-alpha) and the original author's port inside a beta modpack | alpha / beta | — | — | 2026 | NPC villages with trade and quests [extract] | none | Random villages on a pregenerated canon map | **yes** | Skip |

Note on MODS_RESEARCH §2.3 row "Kingdoms & Factions, Tensura Nations, Chunks/Teams Integration": no CurseForge or Modrinth
project under the first two names turned up in this pass; the Tensura nation systems that do exist are Elite Tensura's
nation module and Tensura x MineColonies above. The never-add verdict stands.

**Verdict.** No mod gives a Tensura society on FTB Teams without breaking a pack rule: the two Tensura-native politics mods
are a second nation/council system (Elite Tensura) or patch Tensura's reincarnation and death handling that our two-lives
design owns (Manas Ascendance); the rest bring a second claims system, MineColonies or worldgen. **Build it ourselves on
`nations.js` / `rep.js` / the chronicle**, and borrow the good ideas named in the table. The one mod that *complements*
this plan is **Tensura: Better Subordinates** (MODS_RESEARCH M2): subordinates that learn skills make S1/S2 worth more.

---

## 5. Top 10 to build (ranked: feel per effort, then dependencies)

| Rank | Mechanic | Why first | Effort |
| --- | --- | --- | --- |
| 1 | **#world-news + #rumours + weekly gazette** (E2, I2, plus treaty/war/recognition lines) | Cheapest way to make the world talk; every later mechanic posts through it | S |
| 2 | **Typed treaty ledger incl. secret treaties** (P1, I3) | Turns two nations from "allied or at war" into politics; gives casus belli and tribute/vassal | M |
| 3 | **Nation offices for named subordinates** (S1) | The anime's core fantasy (C1, C2); small effects, no extra entities | M-L |
| 4 | **War completion** (W1 = §6.5 + value band + Rebuilding, W3 champion duels, P4 casus belli) | "Countries fight countries"; the rules that keep it fair on a small server | L |
| 5 | **Intelligence broker** (I1) + investigation tokens (M4) | Intrigue with zero griefing; uses Fuze, already in the world | S-M |
| 6 | **Subordinate expeditions** (S2) | Offline and time-zone friendly; reduces loaded entities | M |
| 7 | **Envoy missions + Recognition by the World** (M1, P2) | Diplomacy with the canon nations when players are few | M |
| 8 | **Walpurgis council with 48 h votes** (P3) | Monthly political event; needs 1-2 first | M |
| 9 | **Nation weekly objectives** (M3) | Members pull together; feeds the gazette | M |
| 10 | **Covert operations with exposure** (I4) | Real schemes; last because it needs offices (S1), treaties (P1) and balance data | M |

Hand-overs to ECONOMY_POLITICS_DESIGN: E1 trade pacts (prices, road income), E3 festivals' economy, Laplace's role as the
dark-lane broker (I1), shop effects of moods. Dependencies: radiant boards (§6.8) carry M1, M2, I5; `pvp/pvp.js` carries W1.

## 6. Owner decisions

| # | Question | Recommendation |
| --- | --- | --- |
| O1 | Which game did you mean: Politics and War (browser, "infra", Discord bots) or a Discord-native bot (War Bot, League of Nations, World Nations)? | Probably P&W; the loops above cover both |
| O2 | War target band | 50 %-200 % of your nation's value, unless the target declared first or broke a treaty |
| O3 | Rebuilding after a lost war | 7 days without new declarations, upkeep halved |
| O4 | Covert operations: all four (smear, bribe, disrupt trade, counter-intel) or information only (I1/I2)? | Start information-only (I1, I2, I3); add I4 after a month of play |
| O5 | Secret treaties | Yes, revealed when invoked |
| O6 | Offices and their bonus size | Six offices as S1, effects 10-50 % and capped; one per office per nation |
| O7 | Can expeditions kill a subordinate? | Only on jobs marked dangerous; otherwise "injured" for 24 h |
| O8 | New Discord channels | #world-news (treaties, wars, recognition, council, gazette) and #rumours; keep #story for personal and story events |
| O9 | Council seats and power | Recognised nation owners + the Ten; votes binding only on the listed motion types |
| O10 | Solo souls in politics | Yes: intelligence tokens, champion hire, faction membership; no council seat |
| O11 | Frontier Cohorts in the master plan's Phase 3 options | Remove (unofficial Recruits clone, 153 downloads, its own claims/factions) |
| O12 | Elite Tensura's ideas (Ley Nexus, wonders, doctrines) | Borrow Ley Nexus (W2) and peace terms (P1); doctrines only if nations feel samey after an era |

## Sources

Canon
- https://en.wikipedia.org/wiki/That_Time_I_Got_Reincarnated_as_a_Slime_season_1 (C1, C3-C5)
- https://en.wikipedia.org/wiki/That_Time_I_Got_Reincarnated_as_a_Slime_season_2 (C6, C7, C9, C10)
- https://en.wikipedia.org/wiki/That_Time_I_Got_Reincarnated_as_a_Slime_season_3 (C11-C13)
- https://animecorner.me/that-time-i-got-reincarnated-as-a-slime-episode-29-falmuth-makes-its-move/ (C7 pretext)
- `world/build/GUILD_DESIGN.md` §1.1 (C14, Fuze)

Nation games
- PWPedia: https://politicsandwar.com/pwpedia/article/Infrastructure · …/Military-Action-Points · …/Espionage · …/War-Types ·
  …/Beige-Buff · …/Basics-of-War-Strategy · category https://politicsandwar.com/pwpedia/category/war
- P&W Discord bots: https://github.com/Adorable-SkullMaster/Nozomi · https://github.com/SimonePY/Picard (Locutus fork) ·
  https://github.com/mrvillage/rift
- War Bot: https://kushagra-pant.github.io/war-bot/pages/updates-overview
- League of Nations https://top.gg/bot/449719890312691715 · World Nations https://top.gg/bot/1404954489114591332 ·
  Frontline https://discordbotlist.com/bots/frontline/upvote (search extracts; pages refused fetches)
- Rival Regions fan guide: https://sites.google.com/view/gpreussen/game-guide-en (extract)
- SiegeWar: https://github.com/TownyAdvanced/SiegeWar/wiki
- EarthMC: https://earthmc.net/docs/posts · https://earthmc.net/blog ; Towny upkeep/ruins:
  https://wiki.craftyourtown.com/cyt-towny/towny/upkeep-debt-and-bankruptcy (extracts)
- Civcraft: https://medium.com/@ProgrammerDan/the-experiment-has-failed-dbe435a6053c ·
  https://wuphonsreach.github.io/blog/2015/10/09/civcraft-noob-thoughts.html ·
  https://gameranx.com/features/id/14761/article/minecraft-my-journey-through-the-great-war-of-civcraft (extracts)

Mods
- CF widget API `https://api.cfwidget.com/minecraft/mc-mods/<slug>` for elite-tensura-mod, manas-ascendance,
  tensura-x-minecolonies, minecolonies, frontiercohorts
- Modrinth API `https://api.modrinth.com/v2/search?query=<q>` (nation, faction, kingdom, diplomacy, recruits, tensura) and
  `https://api.modrinth.com/v2/projects?ids=[…]`, `…/project/villager-recruits/version`, `…/project/workers/version`
- Jars read as data: `manas_ascendance-neoforge-1.1.0-beta.jar` (CF file 9290707), `tensura_minecolonies-0.2.4.jar`
  (CF file 9064534), in `C:\Users\david\AppData\Local\Temp\claude\c--Users-david-Documents-Claims-poc\2b914578-df0e-4e86-8110-384d8abe76bb\scratchpad\mods-inspect\`
- Millénaire: https://github.com/gblfxt/Millenaire-rewrite-1.21.1
