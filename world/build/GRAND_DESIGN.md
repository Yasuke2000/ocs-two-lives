# Grand design: downtime, subordinate combat, eleven Tensura systems, one wave plan

Design only, 24/11/2026, for Yasuke. Nothing in `pack/` was changed. Era: just after the Kijin naming (anime S1 ep. 10).
Life 2 only, on the canon continent, every number a TOML knob.

**Builds on, does not repeat:** `ECONOMY_POLITICS_DESIGN.md` (EP0-EP8, rules ER1-ER8, its §9 decisions 1-20 stand as
"the recommended answer"), `SOCIETY_RESEARCH.md` (SO-P/E/I/W/S/M ids), `COLONY_LITE.md` (CL1-CL5), `GUILD_DESIGN.md`,
`MODS_RESEARCH.md` (M1-M5 taken as their recommended answers), `INSPIRATION.md` (N1-N13 canon, D1-D10 downtime patterns,
X1-X15 ideas). **§5 of this file replaces ECONOMY_POLITICS_DESIGN §8.1a as the one build order.**

Markers: **[jar]** read from `tensura-neoforge-2.0.1.5.jar` or its config as data (class signatures, constants, JSON; never
run) · **[code]** read in this repo · **[src]** canon checked on a fetched page · **(memory)** canon not checked on a page,
confirm before it becomes in-game text · **(ours)** our interpretation, canon is silent · **(verify)** needs the local
server (Wave 0 probe, §5.2).

---

## 0. One screen

| Topic | Verdict |
| --- | --- |
| Downtime | One server clock (`world_day`, 06:00 UTC) and server-side timers. Nothing is computed at login, so relogging changes nothing. Offline output is full for 3 days, half until day 7, then dormant. Nothing a player built or named can be destroyed while their nation is offline. Results wait in an **away ledger** and a coin **purse**; the **return report** is read by the Great Sage voice on login (§2) |
| Subordinates | A **roster record** per soul is the truth; the Minecraft entity is a view of it that exists only near a player (the legion's stow/rouse pattern, generalised). One slot per subordinate: retinue, office, worker, guard, patrol, expedition, training or rest (§3.1) |
| One stat model | **CP** is computed from the entity's own attributes and Tensura EP: `CP = 10 × sqrt(EHP × DPS) × (EP/1000)^0.25`. Level, loyalty and stance are real attribute modifiers on the entity, so the live fight and the auto-resolve read the same sheet (§3.2) |
| Two resolvers | **Live:** real Tensura entities with orders (Tensura's own follow/stay/wander and behaviour API), stances, a downed-not-dead rule. **Auto:** `p = S_A² / (S_A² + S_B²)`, seeded, with a preview. **Hybrid:** a fight is live when a member is within 64 blocks, a horn gives 3 minutes to get there, and a logout converts the fight to auto from the current HP (§3.4-3.6) |
| New systems | Eleven (T1-T11, §4): Name Ledger, Tribes of the Jura, Goblin Riders, Hakurou's Dojo, Thought Link, Forest Mandate, Threat Ratings and the World's Notice, Craftsmen of Dwargon, Signature Industries and export contracts, Magicule Geography, Feasts and Promotion rites |
| Build order | 8 waves (0-7) plus an "alongside" lane, 48 packages: the 27 existing ones and 21 new ones. Every package has a `.rcon` test; every wave ends with the soak and audit run (§5) |
| Still open | 13 decisions, each with a recommendation (§6) |
| Additions 25/11 | Two more systems (§4b): **T12 the Notice ladder** (six tiers, five watchers, rules that switch per tier and stance, with ways down) and **T13 Standing Requests** (daily and weekly requests from guild, city and nation, standing orders for subordinates, the request book). 6 packages in Waves 3-6 and alongside, 54 in all; 9 new open decisions G14-G22 (§6) |

---

## 1. Ground truth

### 1.1 What the Tensura jar gives (read as data)

| Item | Finding | Used in |
| --- | --- | --- |
| Entities that can be named | Tag `#tensura:can_be_named`: 70 types, incl. `tensura:goblin`, `orc`, `lizardman`, `direwolf`, `hover_lizard`, `black_spider`, `knight_spider`, `blade_tiger`, `skeleton`, `zombie`, daemons and spirits [jar] | §3.1 kinds |
| **No ogre or kijin mob** | `data/tensura/entity_existence/` has no ogre; ogre/kijin exist only as a **player race** (`race/ogre/*`) [jar]. Named officers in this pack are goblins, orcs, lizardmen, wolves and beasts; "Kijin" are players | §3, §4 |
| Ownership and name | `TensuraStorages.getExistenceFrom(e)` → `IExistence.getName/setName`, `getPermanentOwner/setPermanentOwner`, `getTemporaryOwner`, `getEP`, `getMagicule`, `getAura`, `getSleepModeTime`; stored under `existence_storage` with keys `name`, `permanentOwner`, `temporaryOwner`, `nameable`, `sleepMode` [jar]. Already read from KubeJS in `necro/legion.js`, `choices/engine.js` [code] | §3.1 |
| Commands | `/tensura edit owner <e> name set\|remove · permanent set\|remove · temporary set\|remove · neutral add\|remove\|clear`, `/tensura get owner` [jar]; `permanent set` is used by the legion today [code] | §3.1, tests |
| Naming | Screen with three options: **Subdue / Evolve / Endow** = `NamingType LOW / MEDIUM / HIGH`. Config `[Naming]`: target must be under 25% health and under the namer's EP; EP gain ×0.5 / ×1.5 / ×9.0; chance that the namer loses max magicule 0 / 20 / 50%. Event `TensuraEntityEvents.NAMING_EVENT(sub, owner, epGain, cost, type, name)` (Architectury, vetoable), `POST_TAME_EVENT`, `ENTER_SLEEP_MODE_EVENT` [jar] | T1 |
| Orders | `ISubordinate`: `setBehaviour(int)` 0 neutral, 1 passive, 2 aggressive, 3 protect; `setOwnerCommand(int)` follow / wander / stay; `setWanderPos`. Static helpers `SubordinateHelper.setFollow/setStay/setWander/setNeutral/setPassive/setAggressive/setProtect/removeTarget(mob)`, `isSubordinate`, `getSubordinateOwner` [jar]. NBT keys `OwnerCommand`, `Behaviour`, `WanderPosX/Y/Z`, `Owner`, `Sleeping`, `EvoState`, `Home` [jar] | §3.4 |
| Config | `tamedWanderRadius = 20`, `tamedSleepRadius = 12` (`entity_config.toml`) [jar] | §3.4 |
| Base attributes | goblin 12 HP / 1 attack · orc 28 / 1.5 · lizardman 24 / 2 · direwolf 35 / 6 · knight spider 90 / 22 / armour 8 · Falmuth knight 50 / 10 / armour 20 · Orc Lord 200 / 30 [jar bytecode constants] | §3.3 |
| EP ranges | `entity_existence/*.json` (aura + magicule): goblin 500-1,000 · orc 1,000-3,000 · lizardman 5,000-8,000 · direwolf 3,600-4,300 · knight spider 9,000-11,000 · Falmuth knight 2,100-3,100 · Orc Lord 80,000-90,000 [jar] | §3.3 |
| Evolution | `INameEvolution.evolve/getCurrentEvolutionState/getMaxEvolutionState`, `gainMaxHealth`, `gainAttackDamage` on goblin, orc, lizardman, direwolf [jar]: Tensura itself raises attributes on evolution, so we read attributes, never set them from a race table | §3.2 |
| Mount | `DirewolfEntity extends TensuraMountEntity` (saddle slot, mount menu) [jar] | T3 |
| Dwarves | `tensura:dwarf` with `JobSite`, `Home` NBT and 18 trade professions (`entity_config.toml [Dwarf]`) [jar] | T8 |
| Chunk magicule | `TensuraStorages.getChunkFrom(LevelChunk)` → `IChunk.getMagicule/getMaxMagicule/getRegenerationRate`; datapack `biome_magicule/*.json`; `area_magicule` command keys [jar] | T10 |
| Gamerules | `npcWorking` (humanoid NPCs farm, chop, fish), `npcGrief`, `playerNaming`, `tensuraDisplayName`, `epGainMultiplier` [jar] | §6 G9 |

### 1.2 Repo systems this design stands on

| Piece | File | Reused for |
| --- | --- | --- |
| Stow / rouse as NBT, server-side records, caps, queue, PvP owner rule | `necro/legion.js` (`sleepNbt`, `stow`, `rouse`, `mayHurt`, `ttl.necro.legions`) | The roster (§3.1) copies this pattern for living subordinates; legionnaires get CP through an adapter and keep their own roster |
| Companion protection, logout "away" | `sidequests/companions.js` | Owner-bound protection rules, auto-stow on logout |
| Event director | `events/director.js` (`TtlEvents.register/fire/isActive`) | `world_day`, horn, feast, tribe envoy events |
| Coins | `economy/sinks.js` (`TtlEcon.charge/pay`) | Every cost is a sink, every payout a coffer- or treasury-paid faucet (ER2) |
| Nations | `nations/nations.js` (record, `membersOf`, `atWar`, weekly upkeep) | Offline state, offices, Might |
| Chest menu | `/ttlmenu <player> <json>` (`ttl-portals`) | Roster, War Table, report, tribe and feast menus |
| Great Sage clips | `TtlCorridor.say(server, name, clip)` | The report voice |
| Enemy camps | `world/enemies.js`, `enemies.toml` (`stock`, archetypes with health, damage, armour) | Auto-resolve targets share the camp state with live kills |
| Regions | `TtlWorld.ownerAt(x, z)` (canon letter), `guild.js regionOf` | Mandate regions, tribe regions |
| Tests | `tests/ingame/*.rcon` with `@sleep`, `@until`, `@expect`; offline pairs `tests/<name>.js` + `tests/test_<name>.py` | §5.4 |
| Build bridge | `ttl-forge` (`tools/forge`, `docs/dev/build-bridge.md`) | Tribe sites, dojo ring, shrine NPC spots: preview, apply, receipt |

### 1.3 Rules this design adds (GR, next to ER1-ER8)

| # | Rule | Consequence |
| --- | --- | --- |
| GR1 | **Records are truth, entities are views** | A subordinate that is not within 96 blocks of a soul is a record. No system reads a loaded entity to decide an offline result |
| GR2 | **One clock** | Server epoch only. Timers store `start` and `dur`. Daily work runs on `world_day`. Nothing is computed "since you were last here" at login (INSPIRATION D6) |
| GR3 | **One slot per subordinate** | A subordinate has exactly one post (D5). On a job it cannot guard, hold an office bonus elsewhere or be mustered |
| GR4 | **Same numbers** | CP is computed from the effective attributes of the entity. Our bonuses are attribute modifiers on that entity. The auto resolver never uses a number the live fight does not have |
| GR5 | **Offline is safe** | No raid, banner loss beyond the cap of §6 G5, death or theft can hit a nation with no member online, except on jobs the owner marked dangerous |
| GR6 | **No power for players** (ER1) | Subordinates level; players get coins, standing, titles and information only. No skill, race or unique is granted by any system here |
| GR7 | **Entity budget** | Retinue 4 awake per soul (6 with a General), 6 garrison units per live fight, 40 living subordinates awake server-wide (the legion keeps its 60), 12 per 32-block area |
| GR8 | **Previewed, committed, seeded** | Every auto fight shows its odds first, costs supplies at commit, and rolls from a stored seed. No cancel, no reroll |

---

## 2. Downtime: what runs while you are offline

### 2.1 The clock

| Element | Rule | Knob (`away.toml`) |
| --- | --- | --- |
| `world_day` | A director event at 06:00 UTC. It runs registered steps in order: `subs` (heal, loyalty, training) → `settle` (CL3 production, happiness) → `mandate` (T6 threat) → `contracts` (T9) → `market_day` (EP2, unchanged, still fireable alone) → `nations` (offices, objectives; Monday: upkeep, pact income) → `away` (ledger roll-up) → `rumours` | `[day] utc_hour = 6` |
| Steps API | `TtlDay.step(order, id, fn(server, dayIndex))`. A step that throws is logged `[ttl] day <id> failed` and the next step still runs | — |
| Timers | `TtlDay.timer(id, startMs, durMs, payload)` in server data `ttl.day.timers`; a 60 s poll finishes due timers whoever is online (expeditions, injuries, sites, feasts, specialist arrival) | `[day] poll_seconds = 60` |
| Catch-up | After downtime, at most 2 missed `world_day` runs are replayed at boot, 5 s apart; due timers finish at boot | `[day] max_catchup_days = 2` |
| Week | Monday 00:00 UTC, the existing economy week [code] | — |

### 2.2 What each system does offline

"Offline" means no member of the nation is online (nation things) or the owner is offline (personal things).

| System | While offline | Bound | Report kind |
| --- | --- | --- | --- |
| Upkeep (built) | Billed weekly from the treasury; the debuff ladder as today | treasury | `upkeep` |
| Settlement production (CL3) | Runs on `world_day` × the away factor (§2.3) × 0.8 without a Steward | Output buffer holds 3 days per building; workers must be fed | `output` |
| Construction sites (CL2) | 12 stages per `world_day` if the Site Chest holds the materials | materials in the chest | `site` |
| Offices (SO-S1) | Keep their effect while the holder is not fallen and loyalty ≥ 25 | one per office | `office` |
| Expeditions (SO-S2) | Finish on their own timer; the result waits; the subordinate goes to `rest` | one job per subordinate; 3 open jobs per nation (+1 Envoy, +1 General) (D10) | `exped` |
| Standing patrol (T6) | Repeats up to 3 times, 50% reward from the second run (D9) | 3 runs, then stops | `battle` |
| Training (T4) | 6 xp per day per trainee | yard slots; level cap | `sub` |
| Garrison | A record. No settlement raid happens offline (ECONOMY §9 #18). War banners: §6 G5 | — | `raid`, `war` |
| Retinue | Stowed 5 minutes after logout, roused at login | — | — |
| Loyalty | Drifts by ±1 a day toward 50 when nothing happens; never below 30 from absence alone | floor 30 | `sub` |
| Markets, caravans, coffers | Server-wide, unchanged (EP2, EP4) | coffers | `market` |
| Player shops, tax collector | Lightman's trades and taxes go on [code] | stock | `market` |
| Trade pact, export contracts (T9) | Weekly income; contracts ship from the Warehouse by the Trader worker | coffer-capped | `pact` |
| Tribes (T2) | A sworn tribe waits; unfed for 14 days it leaves | attitude −30 | `tribe` |
| Wardenship (T6) | Lapses after a week without patrols; no other penalty | — | `threat` |
| War | Cannot be declared on a nation with no member seen for 7 days (`accept_or_active_days`, decided) | — | `war` |
| Namer's sleep (T1) | Counts as away; waking shows the report | Tensura's own timer | `name` |

### 2.3 Bounds and anti-exploit rules

| # | Risk | Rule |
| --- | --- | --- |
| A1 | AFK alt nations farming output | Away factor by days since any member was seen: ≤ 3 days ×1.0, ≤ 7 days ×0.5, later ×0 ("dormant": nothing produces, nothing decays, upkeep still billed). `[decay] full_days = 3, half_days = 7` |
| A2 | Hoarding uncollected value | Building buffers 3 days; the purse holds 20 gold, overflow goes to the nation treasury (to nothing for a solo soul); the ledger keeps 60 lines and 14 days (D3, D7) |
| A3 | Relog to reroll or re-trigger | No login-time computation (GR2); the report only reads the ledger |
| A4 | Clock tricks | Server epoch only; test hooks shift stored stamps, never the clock |
| A5 | Killing an offline player's subordinates | Auto-stow at logout + 5 min; a registered subordinate takes no damage from players unless `TtlPvp` allows it between the owners (war hours, arena); mobs can hurt it, the downed rule applies (§3.4) |
| A6 | Offline wipe-out | GR5. Dangerous jobs are chosen per dispatch and show "may die" in the preview |
| A7 | Coins from nowhere | Expedition and patrol pay comes from the destination coffer or the Mandate stipend at 50% of the player rate (ECONOMY §5.10); supplies are a sink; purse payouts are booked as faucets when claimed |
| A8 | Steward as free money | The Steward only removes the ×0.8 regency factor and auto-sells Warehouse surplus into **wants** (coffer-capped) |
| A9 | Report spam | Same kind + same key merge into one line with a count and a sum |

### 2.4 Away ledger (`TtlAway`, `world/away.js`)

Server data `ttl.away` (JSON): `{ "<uuid>": { seen: ms, n: unread, purse: bronze, lines: [ { t: ms, k: kind, key: "", a: {..}, c: bronze, u: 0|1, x: count } ] } }`.

| API | Use |
| --- | --- |
| `TtlAway.note(server, uuid, kind, args, opts)` | One line for one soul. `opts = {coins, urgent, key}`. An online soul gets it as chat at once and it is stored as read |
| `TtlAway.noteNation(server, nationKey, kind, args, opts)` | The same for every member |
| `TtlAway.purse(server, uuid, bronze, why)` | Personal coin results wait here; `TtlEcon.pay(..., why)` runs at claim |
| `TtlAway.factor(server, uuidOrNationKey)` | 1.0 / 0.5 / 0 from A1 |
| `TtlAway.report(server, player)` | Builds the chat block and the menu |

Kinds: `upkeep, output, site, office, exped, battle, sub, raid, war, treaty, market, pact, tribe, threat, name, news`.
Text lives in `story.toml [[away.line]] kind = ..., text = "..."` with `{name}`, `{n}`, `{coins}`, `{place}` slots.

### 2.5 The return report

Shown 5 s after a Life 2 login when the soul was away ≥ 30 minutes and has unread lines; `/ttl report` any time.

```
« Report. You were away 2 d 4 h. »                       (Great Sage clip `report` through TtlCorridor.say; canon N9)
 Nation   Ironhold paid its upkeep (12 silver) · a pact of non-aggression was signed with Tempest Watch
 Legion   Gobta returned from the Blumund road: +46 bronze, wounded 6 h · Rigur reached level 4
 Realm    Farm: 3 days of harvest wait in the Granary · Smithy idle: no iron
 World    Bread is dear in Blumund · a masked jester was seen near the Englassia road
 [Open the report]   [Claim 1 silver 46 bronze]
```

| Part | Detail |
| --- | --- |
| Chat block | One line per group (Nation, Legion, Realm, World), at most 2 items each, urgent lines first in red with a sound |
| Menu (`/ttlmenu`, 54 slots) | Row 1: time away, the Sage. Rows 2-5: one icon per line (banner, sword, hay bale, `tensura:gold_coin`, map), lore = the full text and time. Row 6: Claim purse · Roster · Build Desk report · Mark read |
| Urgent | `war` declared, office holder fallen, treaty broken, tribe left, contract void. Also a title on login |
| Claim | `/ttl report claim`: pays the purse, counts as a faucet with the stored `why` |
| Items | Never mailed. Output waits in building chests; a returning subordinate carries its loot in its own inventory (stowed NBT) and stands at the Town Hall |

### 2.6 Standing orders and regency

| Post | Where it is set | Offline behaviour |
| --- | --- | --- |
| `retinue` | default | stowed with the owner |
| `office:<id>` | `/ttl nation appoint` (SO-S1), now from the roster | effect holds (§2.2) |
| `worker:<building>` | Build Desk (CL3) | abstract output |
| `guard:<settlement>` | Build Desk (CL4) | garrison record (§3.6) |
| `patrol:<region>` | Roster menu (T6) | up to 3 runs |
| `expedition:<job>` | Expedition board (SO-S2) | timer |
| `training` | Training yard (T4) | xp per day |
| `rest` | automatic after a job or an injury | heals, +1 loyalty a day if fed |

Changing a post has a 10-minute cooldown and is refused while injured or away. **Regency:** with a Steward in office the
nation runs at ×1.0 while offline; without one at ×0.8 (canon: Rigurd runs the village while Rimuru sleeps or travels, ep. 3
[src] for the three-day sleep; the Steward reading is ours).

### 2.7 Tests (`tests/ingame/away.rcon`, `report.rcon`)

```
ttlbot spawn TtlBotAway
ttl roads test TtlBotAway life2
ttl away test TtlBotAway reset
ttl away note TtlBotAway exped gobta_road 46          # op hook: one line with 46 bronze in the purse
ttl away expect TtlBotAway lines exped 1
ttl away expect TtlBotAway purse 46
ttl away test TtlBotAway offline 100                   # shifts `seen` back 100 h
ttl away expect TtlBotAway factor 0.5
ttl away test TtlBotAway offline 200
ttl away expect TtlBotAway factor 0
execute as TtlBotAway run ttl report claim
ttl econ expect TtlBotAway faucet 46
ttl away expect TtlBotAway purse 0
ttl events fire world_day
@expect 20 day done steps=8 failed=0 :: ttl day status
ttlbot remove TtlBotAway
```

---

## 3. Subordinates: one stat model, two resolvers

### 3.1 The roster (`TtlSub`, `subs/subs.js`)

| Topic | Rule |
| --- | --- |
| Who | An entity with a Tensura name and a permanent owner who is a Life 2 soul [jar][code], of a kind in `subs.toml [[kind]]`. Launch kinds: `tensura:goblin` (infantry), `tensura:orc` (infantry), `tensura:lizardman` (infantry), `tensura:direwolf` (beast, mount); every other `#tensura:can_be_named` type enlists as `beast`. Denied at launch: daemons (`lesser_daemon`, `greater_daemon`, `arch_daemon`), spirits (`ifrit`, `sylphide`, `undine`, `war_gnome`, `akash`), `megalodon` (later-era and power; §6 G13). Undead stay in the legion |
| Enlisting | On `NAMING_EVENT` (listener through `Java.loadClass`, **(verify)**); fallback: a poll every 200 ticks over entities within 32 blocks of each online soul; manual `/ttl sub enlist`. Enlisting adds tags `ttl.sub`, `ttl.sub.o.<owner>`, `ttl.sid.<id>` and `PersistenceRequired` |
| Name slots (INSPIRATION X2; canon N1: names are scarce) | `slots = 3 + rank bonus (hamlet 1, village 2, town 3, city 5, kingdom 7) + 1 per 50 renown (max 3)`: 3 for a solo soul, 13 at most. Over the cap the naming is vetoed with "Your soul cannot carry another name (5/5)"; if the veto is not reachable, the new one is enlisted **unsustained** (no post, CP counted 0) until a slot frees |
| States | `awake` (entity) · `stowed` (NBT in the record) · `away` (on a job, NBT kept) · `injured` (until a time) · `fallen` |
| Stow / rouse | The legion's routine: NBT is saved before the entity is discarded, `UUID`, `Pos`, `Brain`, anger and wander keys stripped [code]. Rouse summons from NBT at the owner, the post or the Town Hall. Refused: within 10 s of taking or dealing damage, 60 s after the last stow or rouse, inside a foreign claim or domain, within 48 blocks of a non-allied player outside war hours, over a cap |
| Auto-stow | Owner offline 5 min; no soul within 96 blocks for 5 min; server cap reached (oldest idle first). Found by UUID, never by a world scan |
| Release | `/ttl sub release <id>`: the record goes, the entity stays an ordinary Tensura subordinate, the slot frees after 24 h |
| Legion adapter | `TtlSub.cpOf(x)` accepts a legion entry; `TtlSub.forceOf(server, uuid, filter)` returns living subordinates and legionnaires together for musters and battles |

Record `ttl.subs` (server JSON, keyed by owner uuid, so offline owners are readable):

```
{ seq, list: [ { id, e, type, kind, role, tname, naming: "low|medium|high|", named: ms, evo, lvl, xp, loy,
                 post, st, until, sheet: {hp, atk, arm, ep, spd, at}, hpNow, stance, squad, pair, honours: [],
                 home, dim, x, y, z, nbt, stats: {wins, losses, jobs, downs} } ] }
```

`sheet` is the **base** sheet: attributes read from the entity with every `ttl:*` modifier removed, plus `ep = getEP()`.
It is refreshed at enlist, at every stow, after a fight and when gear changes.

### 3.2 The unit sheet and CP

Effective values (the same modifiers sit on the live entity as `add_multiplied_total` attribute modifiers). **Formula v2
(26/11/2026)**, calibrated against 740 live spars (§3.8); v1 (the square-law sum below) predicted them with a mean error of
39 points.

```
hp_eff  = sheet.hp  × (1 + 0.04 × (lvl − 1))                              modifier ttl:sub_level on max_health
atk_eff = sheet.atk × (1 + 0.04 × (lvl − 1)) × (0.80 + 0.004 × loy) × stance.atk     ttl:sub_level, ttl:sub_morale, ttl:sub_stance
arm_eff = sheet.arm + stance.arm                                           ttl:sub_stance on armor
cut(arm, dmg) = clamp(arm − dmg / 2, arm / 5, 20) × 0.04                  vanilla armour (toughness 0): weak blows lose more
EHP  = hp_now_eff / (1 − cut(arm_eff, 4))                                 armour against a reference blow of 4
DPS  = atk_eff × rate(role)                                                infantry 1.0 · cavalry 1.0 · ranged 0.8 · beast 0.6 · npc 0.3
AURA = clamp((ep / 1000) ^ 0.05, 0.8, 4.0)                                 Tensura EP beyond what it already put into the attributes
CP   = round(10 × sqrt(EHP × DPS) × AURA)
```

Why this shape: `sqrt(EHP × DPS)` is a unit's duel strength, so two units that trade evenly in a duel have equal CP.
INSPIRATION §3.2 proposed rating → attributes; this design goes attributes → rating, because Tensura already changes
attributes on naming, evolution and gear, and one direction cannot drift. Its guessed numbers are not used; every constant
above is a knob in `battle.toml [cp]`. What the spars changed (v2): armour is the real vanilla rule, so it depends on the
blow (probed live: a lizardman's 6 armour takes 22% of a 1-damage blow, 12% of a 6, 5% of a 10); beasts (direwolf, knight
spider) land fewer of their blows than their attack attribute says (rate 0.6: they swing every 10-30 ticks, goblins, orcs and
lizardmen every 5); and EP counts little on top of the attributes (0.05, was 0.25), because Tensura itself turns EP into hp,
attack and armour (`attribute_config`: per 10,000 EP). AURA stays a root with a cap, so Endow (×9 EP [jar]) cannot run away.

**Formula v2.1 (27/11/2026, Wave 7b: the GD-B5 rerun, 1,240 live spars).** v2 rated Easy NPC enemies as infantry and said
98% for fights they lost 0-20. A melee Easy NPC (bandit, deserter, rogue adventurer, temple knight: `battle.js npcSheet`) is
now role `npc`: rate 0.3 (it swings every 2-4 s), `focus.npc = 1.5` (its blow × (enemies per unit of its side)^-1.5: it turns
on whoever hit it last and loses its swing, so one bandit beats one goblin 19-1 and loses to three 0-20), and a softer curve
(§3.5: `p_exp_role.npc = 3`, × (units / 2)^2, never above 32: their duels are erratic, their group fights are not). Tensura
types and every v2 knob are unchanged: the refit found no change worth its keep on them (§3.8). Ranged Easy NPCs (highwayman)
keep `ranged` 0.8: not measured.

**Rating letters** (the Free Guild's danger ranks; letters as in GUILD_DESIGN [code], the class names **(memory)**). The
upper bounds were rescaled with v2 (26/11/2026) so every canonical type keeps its rank; v2.1 keeps them (Tensura CP did not
move; the Easy NPC archetypes drop from C to D: bandit 86, deserter 87, rogue adventurer 85, temple knight 104):

| CP | < 40 | < 75 | < 110 | < 200 | < 400 | < 800 | < 1,600 | ≥ 1,600 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rank | F | E | D | C | B | A | Special A | S (boss only in this era) |

### 3.3 Worked sheets

Base attributes and EP ranges are [jar]; EP is the midpoint. Rows marked *illustrative* use assumed gear and evolved
values: the runtime reads the real entity. These rows are the golden vectors of `tests/battle_formula.js` (formula v2,
26/11/2026, v2.1 27/11/2026 for the bandit; the lizardman's armour 6 is its scales, read live).

| Unit | hp | atk | arm | EP | lvl / loy | EHP | DPS | AURA | **CP** | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Goblin, wild | 12 | 1 | 0 | 700 | 1 / 50 | 12.0 | 1.0 | 0.982 | **34** | F |
| Orc, wild | 28 | 1.5 | 0 | 2,000 | 1 / 50 | 28.0 | 1.5 | 1.035 | **67** | E |
| Lizardman, wild | 24 | 2 | 6 | 6,500 | 1 / 50 | 28.6 | 2.0 | 1.098 | **83** | D |
| Direwolf, wild | 35 | 6 | 0 | 3,950 | 1 / 50 | 35.0 | 3.6 | 1.071 | **120** | C |
| Bandit (`enemies.toml`: 24 hp, 2 + iron axe 8, armour 2; `default_ep` 1,000; role npc, v2.1) | 24 | 10 | 2 | 1,000 | — | 24.4 | 3.0 | 1.000 | **86** | D |
| "Gobta": named hobgoblin, iron sword, iron chest and legs, Evolve naming (EP 700 × 2.5) *illustrative* | 20 | 7 | 11 | 1,750 | 3 / 60 | 33.8 | 7.86 | 1.028 | **168** | C |
| "Ranga": named direwolf, Evolve naming *illustrative* | 45 | 8 | 0 | 9,875 | 2 / 80 | 46.8 | 5.59 | 1.121 | **181** | C |
| Falmuth knight | 50 | 10 | 20 | 2,650 | — | 178.6 | 10.0 | 1.050 | **444** | A |
| Knight spider | 90 | 22 | 8 | 10,000 | — | 118.4 | 13.2 | 1.122 | **444** | A |
| Orc Lord (boss: reference only, never auto-resolved) | 200 | 30 | 0 | 85,000 | — | 200.0 | 30.0 | 1.249 | **967** | Special A |

Gobta's row in full: level 3 → hp 20 × 1.08 = 21.6, atk 7 × 1.08 × (0.80 + 0.24) = 7.862; cut(11, 4) = (11 − 2) × 0.04 =
0.36, EHP = 21.6 / 0.64 = 33.75; `sqrt(33.75 × 7.862) = 16.29`; × 1.028 × 10 = **168**. (v1 had 200: the flat 4% a point
of armour counted his 11 armour as 44% against every blow.)

### 3.4 Live mode (real entities)

**Orders.** Tensura's own right-click cycling keeps working. Ours adds group orders through the same API:

| Order | Call [jar] (in try/catch) | Fallback | Input |
| --- | --- | --- | --- |
| Follow | `SubordinateHelper.setFollow(mob)` | `data merge` of `OwnerCommand` **(verify the three ints)** | `/ttl sub order follow [squad]`, War Table |
| Hold | `setStay(mob)` | `OwnerCommand` | same |
| Guard here | `setWander(mob)` + `setWanderPos(pos)` (radius 20 from Tensura's config) | `WanderPosX/Y/Z` | baton on a block |
| Attack that | `setAggressive(mob)` + `mob.setTarget(target)` | `Behaviour:2` | baton on an entity |
| Protect me | `setProtect(mob)` | `Behaviour:3` | War Table |
| Stand down | `removeTarget(mob)` + `setPassive(mob)` | `Behaviour:1` | War Table |
| Neutral | `setNeutral(mob)` | `Behaviour:0` | War Table |

- **Command baton** `ttl:command_baton` (KubeJS item, crafted from a stick and a magic crystal): right-click an entity =
  attack that; right-click a block = guard here; sneak + right-click = the **War Table** (`/ttlmenu`: squads A/B/all, the
  seven orders, the four stances, rouse and stow).
- "Attack that" is refused on players unless `TtlPvp` allows it between the two souls, on entities tagged `ttl.npc`, and
  inside a domain or safe square, where Aggressive is forced down to Protect.
- A subordinate's blow on a player is its owner's blow (the legion's `mayHurt` rule [code]).

**Stances** (one per squad; identical in auto because they change the sheet):

| Stance | atk | armour | Other |
| --- | --- | --- | --- |
| Line (default) | ×1.00 | +2 | — |
| Wedge | ×1.15 | −2 | — |
| Guard | ×0.90 | +4 | units keep within 6 blocks of the owner or banner (Protect behaviour) |
| Skirmish | ×0.85 | 0 | a unit leaves the fight at 35% health instead of going down: live = Follow + Passive, auto = damage per unit capped at 65% |

No rock-paper-scissors counters: they cannot be made true in a live fight (GR4). Formation **positions** (line, wedge,
circle slots walked with `getNavigation().moveTo`) are a cosmetic extra in GD-B2, kept only if the probe shows the
SmartBrain AI does not fight it.

**Loyalty** (0-100). Canon: a name is a soul bond and named monsters do not betray (N4 (memory)); so loyalty here is
**morale**, never desertion or theft (ours).

| Event | Δ | Effect of the value |
| --- | --- | --- |
| Naming: Subdue / Evolve / Endow | start 40 / 60 / 80 | attack × (0.80 + 0.004 × loyalty): 0.80 to 1.20 |
| Fed and housed, per day | +1 | < 25: refuses offices and dangerous jobs |
| Won a fight together | +2 | < 10: goes to `rest` until fed or given a gift |
| Gift of its taming food | +3 (once a day) | ≥ 90: "Devoted": never refuses, +5% xp |
| Feast (T11) | +8 (once a week) | |
| Injured | −5 | |
| A squadmate fell | −10 | |
| Unfed, per day | −2 | |
| Owner away more than 7 days | −1 a day, floor 30 | |

**Levels** 1-10. `xp_next = 50 × lvl^1.5`. Sources: a fight `10 × clamp(S_enemy / S_own, 0.2, 2.0)` per survivor (0 when
the preview was above 90%), a finished job 8, a day in an office or at work 3, a day of training 6 (×1.5 with an
instructor). Cap 5 until a Promotion rite (T4 + T11).

**Downed, not dead.** `EntityEvents.beforeHurt` on `ttl.sub` entities: when the blow would kill, it is cancelled, the
entity is stowed with smoke particles and the fate table decides. The same table serves the auto resolver:

| Context | Examples | Fallen chance | Otherwise |
| --- | --- | --- | --- |
| safe | sparring, arena, dojo | 0% | injured 1 h |
| normal | wild mobs, camps, raids, patrols, escorts, ordinary jobs | 0% | injured 24 h |
| dangerous | war hours against the enemy nation, bosses (`ttl.boss`), an active calamity in the region, jobs marked dangerous | 20% | injured 72 h |

This extends ECONOMY §9 #12 (decided for expeditions) to live combat, which is new: §6 G1.

### 3.5 Auto-resolve (`TtlBattle`, `battle/battle.js`)

**Forces** are data, used both to spawn a live fight and to rate an auto one:

```toml
# design/data/battle.toml
[[force]]
id = "bandit_camp_5"
units = [ { npc = "bandit", n = 5 } ]              # an enemies.toml archetype
ground = 1.10                                       # defending its own camp
[[force]]
id = "orc_band"
units = [ { type = "tensura:orc", n = 6 } ]
[[force]]
id = "mandate_t2"
units = [ { type = "tensura:direwolf", n = 3 }, { type = "tensura:goblin", n = 4 } ]
```

Enemy sheets come from a **sample cache** `ttl.battle.samples` `{ "<type or npc>": {hp, atk, arm, ep, n, ver} }`: the
first time a kind is needed, 5 are summoned in the forceloaded test cell, read and discarded; `ver` is the Tensura
version, so an update resamples. Easy NPC enemies have no EP and use `[cp] default_ep = 1000`.

```
blow(i→j) = atk_eff_i × rate_i × AURA_i × (1 − cut(arm_j, atk_eff_i)) × m^−focus_i   one unit's damage per swing window on
            one target; m = max(1, units of the enemy side / units of i's side); focus: npc 1.5, else 0 (v2.1)
HP_A  = Σ hp_now_eff × AURA                                     the side's bodies
D_A   = A's damage per window on B: e = min(nA, nB) of B's units are engaged; A's units (strongest blow first) are dealt
        over them round-robin; per target the best blow counts in full, every further attacker adds 0 × its blow
        (crowd_extra); each blow is taken against B's units weighted by their share of B's hp
S_A   = 10 × sqrt(HP_A × D_A) × LEAD × GROUND × SUPPLY          against THIS enemy; a lone unarmoured unit has S = CP
LEAD  = 1.10 with a General in the force or a player leading, else 1.00
GROUND= the force's `ground`; a garrison gets 1.10, +0.10 with a Guard post, +0.20 with Walls and gate
SUPPLY= 1.00 when supplies were paid (2 bronze × units × hours, a sink), 0.80 when not, 0.90 after a combat logout
p_A   = clamp(S_A^e / (S_A^e + S_B^e), 0.02, 0.98)       e = 32; with an Easy NPC unit in the fight (v2.1)
        e = min(32, 3 × (units in the fight / 2)^2): 3 for a duel, 12 for four units, 32 from six on
win   = u1 < p_A                                      u1, u2, u3.. from seed = hash(battle id, ttl.battle.salt)
q     = S_loser / S_winner
L_win = clamp(0.30 × q², 0.03, 0.60) × (0.85 + 0.30 × u2)       share of the winner's total hp lost
L_los = clamp(0.80 − 0.30 × q, 0.45, 0.80)                       share of the loser's total hp lost
```

Why this shape (formula v2, 26/11/2026; v1 was `S = ΣCP × COH` with `COH = 1 + 0.05 × min(n − 1, 6)` and `p = S²` share):
Tensura's melee mobs swing every 5-10 ticks and a target is immune for 10 ticks after a hit (vanilla i-frames), so one
attacker already lands nearly every blow a target can take. Three goblins on one orc deal what one goblin deals; a crowd adds
bodies (HP), and engages more targets only if the enemy has them. Live, one orc beat three goblins 30 of 30 (v1 said 62%),
one direwolf beat eight goblins 30 of 30 (v1: 60%), three goblins against three went 15-15. Fights are close to
deterministic, hence the steep curve: 5% more S is 83%, 10% more is 95%. The clamp keeps 2% for the underdog.

Lost hp is handed out in stance order (Line and Guard: highest armour first; Wedge: highest attack first). A unit at 0
is **downed** and rolls the fate table. Enemy losses change the same world state a live fight would: a camp's `stock`
drops by `round(L_los × n)`, a routed camp sleeps 12 h, a raid force is gone. Survivors get xp (§3.4). Every fight is
logged in `ttl.battle.log` (ring of 200: forces, S, p, the draws, losses) and readable with `/ttl battle log <id>`.

**Preview** (before any commit): the win chance in %, the expected downed count as a range from `u2` = 0 and 1, the
supply cost and the fate context ("may die" in red for dangerous). Closed form, no sampling.

**Example 1: a patrol against a bandit camp** (formula v2.1, 27/11/2026). Two "Gobtas" with clubs (attack 3, armour 6:
CP 96, the garrison of example 2) and "Ranga" (181) against a camp of 5 bandits (CP 86 each, ground 1.10). The patrol's three
blows land on three of the five bandits (armour 2 takes 1.6% of a club's 3.4 and of Ranga's 9.3): D_A = 12.99, HP_A = 2 ×
21.6 × 1.028 + 46.8 × 1.121 = 96.9 → S_A = 355. The bandits swing seldom (npc rate 0.3); three of them reach the patrol and
their 10-damage axes lose 4.8% to armour 6 and nothing to Ranga: D_B = 8.79 over HP_B = 120 → S_B = 325 × 1.10 = 357. Eight units with Easy NPCs:
e = min(32, 3 × 4²) = 32. `p = 355^32 / (355^32 + 357^32)` = **44%**. With a General leading: S_A = 390 → **94%**. Without
supplies: S_A = 284 → **2%**. (v2 rated these bandits CP 156 and needed three veteran Gobtas and Ranga, S 693, for 34%.)
A win at 44%: q = 1.007, L_win = 0.304 (u2 = 0.5) of 90 hp = 27.4: the first Gobta (21.6) is downed → injured 24 h, the
second keeps 15.8. L_los = 0.498 → the camp loses 2 of 5 (`stock −2`) and is routed for 12 h. Preview shown: "44% · 1 to 1
down · 12 bronze supplies · normal".

**Example 2: a garrison against an orc band, nobody home.** Garrison of two Gobtas with clubs (attack 3, armour 6: CP 96)
with a Guard post: S 175.5 × 1.20 = 211. Orc band: 6 orcs, whose 1.5-damage blows lose 21% to armour 6: S 207. p = **65%**.
The same two in Gobta's iron armour (11) are untouchable for orcs (41% of every blow lost): **98%**. Decided rule:
settlement raids only happen while a member is online (ECONOMY §9 #18), so this only resolves in auto when the online
member stays more than 64 blocks away after the horn.

**Example 3: expeditions that are not fights** use a check on the same record:
`p = clamp(0.50 + 0.06 × (lvl − job.lvl) + 0.10 × office_match + 0.05 × (loy − 50) / 50, 0.05, 0.95)`.
A level 4 Envoy-office holder with loyalty 70 on a level 3 envoy job: 0.50 + 0.06 + 0.10 + 0.02 = **68%**.

### 3.6 Hybrid: when a fight is live and when it is auto

| Situation | Mode | Detail |
| --- | --- | --- |
| A member of the side is within 64 blocks when the fight starts | **live** | The enemy force spawns from its `[[force]]`; up to 6 garrison units are roused at their posts; the rest are the **reserve** and step in one by one as live units go down |
| A member is online but farther away | **horn** | "The horn sounds at Ironhold: an orc band (207) against your garrison (211), 65%. Arrive within 3 minutes to fight in person." Arrive → live; else → auto |
| No member online | **auto**, or nothing | Raids do not start (decided). Patrols, expeditions and escorts resolve in auto on their timer |
| The owner is online in the region of their own patrol or escort | **live encounter** | The job's force spawns near the owner once ("your patrol has found the camp"), the outcome replaces the roll (INSPIRATION O2) |
| All members leave or log out during a live fight | **convert** | Current hp of every loaded unit on both sides is written back (`hpNow`), enemies despawn, the rest resolves in auto with SUPPLY 0.90 |
| War banner (SO-W2) in war hours | **live** if both sides have a member within 64 blocks; a side without one is represented by its banner garrison, roused when an enemy enters 48 blocks | §6 G5 for the fully-offline defender |

**Conversion example** (formula v2, the `battle_hybrid` test). Seven Gobtas with great swords (attack 12: CP 219) hold a
post (ground 1.10, S 699) against two knight spiders (CP 444 each, S 739): **14%**. Live, one Gobta is cut to 9 hp (CP 142)
and one spider to 30 hp (CP 256); the owner logs out: S 608 × 1.10 × 0.90 = 602 against 603 → p = **49%**. Logging out
never improves the odds by itself: the hp carries over and SUPPLY drops; what changed here is the spider the garrison had
already cut down.

### 3.7 Anti-exploit rules

| # | Exploit | Rule | Proved by |
| --- | --- | --- | --- |
| X1 | Duplicating a subordinate through stow, rouse or chunk unload | The record holds the UUID; rouse is refused while an entity tagged `ttl.sid.<id>` exists; a boot reconcile discards extra entities with the same id and logs `[ttl] subs: duplicate` | `subs.rcon` (50 stow/rouse cycles → `entities 1`), `ttl audit subs` |
| X2 | Stow to dodge death | No stow within 10 s of damage or in an arena, war fight or boss fight | `subs_downed.rcon` |
| X3 | Rerolling a fight | Seeded from the battle id; supplies are charged at commit; no cancel | `battle.rcon` (same id → same result) |
| X4 | Farming weak targets | No xp above 90% odds; the same job by the same subordinate within 24 h pays 50% (D9); pay only from coffers | `expeditions.rcon` |
| X5 | Swapping gear after the preview | The sheet is frozen at dispatch; gear is inside the stowed NBT | `battle.rcon` |
| X6 | A pocket army dropped on a player | Rouse refused within 48 blocks of a non-allied player outside war hours, in foreign claims and in domains; retinue cap 4 | `subs.rcon` |
| X7 | Trading or selling subordinates | The permanent owner never changes; `/tensura edit owner` is op-only; release frees the slot after 24 h | — |
| X8 | Endow stacking | AURA is a 20th root (v2: Tensura already turns EP into attributes) with a cap of 4.0; name slots; Tensura's own magicule loss on Endow (50% chance) [jar] | formula vectors |
| X9 | AFK training | Training xp per day, yard slots, level cap 5 without the rite; no xp from spawner mobs (the legion's `fromSpawner` check [code]) | `dojo.rcon` |
| X10 | Griefing a town with Aggressive pets | Aggressive becomes Protect in domains and safe squares; `ttl.npc` cannot be targeted | `subs_orders.rcon` |
| X11 | Killing another player's subordinates | Player damage is cancelled unless PvP is allowed between the owners | `subs_downed.rcon` |
| X12 | Entity floods | GR7 caps; a queue above the server cap (the legion's queue pattern) | `ttl audit entities` |
| X13 | Alt accounts as armies | A soul's subordinates count for musters and Might only if the soul was seen in the last 7 days | `war.rcon` |
| X14 | Auto-resolving content meant to be played | Bosses, story fights, arena matches and anything that pays boss credit are never auto-resolved | `battle.rcon` (`force orc_lord` → refused) |

### 3.8 Calibration: making "same numbers" true

`/ttl battle spar <forceA> <forceB> <n>` (ops) runs n real fights with AI on in a closed, forceloaded test cell off the
continent and logs the winner. The ends, the spawn order and the targeting order alternate every fight (the side summoned
first ticks first, and in an even fight that alone decided it: three goblins against three went 30-0 before the fix).
`tools/calibrate_cp.py` holds the time at noon (Tensura's orcs do not fight at night), drives 34 FIT matchups (1-20 × 30
fights, 28-41 Easy NPC × 20) and 18 VALIDATION matchups × 20 (21-27, 42-52) over rcon on the local server, compares the win
rates with `p`, writes `world/build/receipts/cp_calibration.json` and refits the knobs on the fit set only (the Tensura block
`crowd_extra`, `p_exp`, `aura_exp`, the beast rate, `p_min`/`p_max` on the Tensura rows; the Easy NPC block `rates.npc`,
`focus.npc`, `p_exp_role.npc`, `p_exp_role_size` on the Easy NPC rows; in each block the smallest change from v2 within 0.5
points of the block's best), with the leave-one-out error and the validation error beside it. Target: mean
absolute error ≤ 8 points; no matchup off by more than 15. Re-run after any Tensura update (the sample cache `ver` changes)
and at Wave 7. Player sparring in the Dojo (T4) keeps feeding `ttl.battle.calib` from real play.

**Result, formula v2.1 (27-28/11/2026, 1,240 fights, every v2 matchup fought again).** Mean / worst absolute error in
points; v2 on the same fights beside it:

| Set | Matchups | v2.1 | v2 |
| --- | --- | --- | --- |
| Fit, Tensura | 20 | 3.9 / 17.6 | 3.9 / 17.6 |
| Fit, Easy NPC | 14 | 24.9 / 70.4 | 58.9 / 98 |
| Leave-one-out, Tensura | 20 | 5.6 / 17.6 | 5.6 / 17.6 |
| Leave-one-out, Easy NPC | 14 | 40.3 / 98 | 58.9 / 98 |
| Validation, Tensura | 8 | 13.2 / 30.5 | 13.2 / 30.5 |
| Validation, Easy NPC | 10 | 27.6 / 84.8 | 55.3 / 98 |

The Tensura numbers did not move: the refit's best Tensura grid point (crowd_extra 0.05-0.1, p_exp 24, beast 0.7, or a fight-size
term on the exponent) bought 0.2 points of fit error and made the held-out worst cases worse (validation worst 62), so v2's
knobs stay. The "overconfident in big beast fights" reading of v2 is not systematic: a knight spider against eight direwolves
won 68% at 98% again, but direwolf packs against infantry crowds won more than v2 says (three against six lizardmen and four
against twelve orcs 20-0 at 82% and 77%; six orcs against two direwolves 0-20 at 25%): a pack effect (Tensura's direwolves
form packs, `DirewolfEntity$DirewolfPackData` [jar]) that a pack knob fitted (worst 17 → 6) but that broke the held-out
mixed row (a knight spider with three orcs against six direwolves: 4% predicted, 88% live), so it was left out. The Easy NPC
rows went from absurd to rough: the knobs capture "weak alone against several, strong in groups, erratic in duels", but not
the archetype split: sword and shield users (deserter, temple knight, rogue adventurer) hardly fight Tensura's goblins and orcs
(a deserter lost to one goblin 2-18 and to one orc 0-20 with the orc unhurt in 11 of 20 fights) while the axe bandit beats one
orc 15-5 and two deserters beat a direwolf 13-7. That split is live AI behaviour, not a number on the sheet, and a
per-archetype knob would be a per-matchup fit; the misses stay in the receipt (worst: deserter against one goblin, 95% at 10%
live). Target (MAE ≤ 8, worst ≤ 15): met on the Tensura fit set's mean only; not met on any Easy NPC set.

v2's result (26-27/11/2026, 740 fights, superseded): fit 3.1 / 17.3, leave-one-out 3.1 / 17.3, validation 22.1 / 98 (one Easy
NPC bandit lost 20 of 20 to two orcs at 98%); v1 on the same fights 39.4 / 47.9.

### 3.9 Data file

```toml
# design/data/subs.toml
[caps]
base_slots = 3
rank_slots = { hamlet = 1, village = 2, town = 3, city = 5, kingdom = 7 }
renown_per_slot = 50
renown_slots_max = 3
retinue = 4
retinue_general = 6
garrison_live = 6
server_awake = 40
area_awake = 12            # per 32 blocks
[stow]
offline_minutes = 5
idle_minutes = 5
idle_radius = 96
combat_lock_seconds = 10
cooldown_seconds = 60
foreign_player_radius = 48
[loyalty]
start = { low = 40, medium = 60, high = 80 }
absent_floor = 30
[level]
max = 10
cap_without_rite = 5
step = 0.04
[[kind]]
type = "tensura:goblin"
role = "infantry"
[[kind]]
type = "tensura:direwolf"
role = "beast"
mount = true
[deny]
types = ["tensura:lesser_daemon", "tensura:greater_daemon", "tensura:arch_daemon", "tensura:ifrit",
         "tensura:sylphide", "tensura:undine", "tensura:war_gnome", "tensura:akash", "tensura:megalodon"]
```

`battle.toml` holds `[cp]` (every constant of §3.2), `[resolve]` (§3.5), `[fate]` (§3.4), `[hybrid] live_radius = 64,
horn_seconds = 180, banner_radius = 48` and the `[[force]]` rows. `gen_data.py check_subs/check_battle` verify every type
against `design/dumps/registry.json` (rule 4) and every `npc` against `enemies.toml`.

---

## 4. Eleven Tensura-true systems

Each system: canon basis, mod content reused, the player loop, hooks into the economy and politics designs, data and gate.

### T1. The Name Ledger (naming as an act of state)

| | |
| --- | --- |
| Canon | Naming evolves monsters and exhausts the namer: Rimuru "passes out for three days" after naming the goblins and direwolves (ep. 3 [src] Wikipedia S1); the ogres become kijin (ep. 10 [src]). The cost follows the named one's potential and names are scarce (N1-N3 [src] Looper). Each named officer gets a job (N6 [src]) |
| Reused | Tensura's naming screen, costs and gains, `NAMING_EVENT`, sleep mode [jar] (§1.1). We add no second naming command and no extra cost: the mod already charges it |
| Loop | Weaken a monster or accept a petitioner (T2) → name it on Tensura's screen → the ledger checks slots (§3.1) and the name → roster entry, loyalty seed 40/60/80, nation renown +1/+2/+3 (at most 6 a week), a `#world-news` line ("X names the goblin Y", SO-S3 folded in here) → choose a post. **Honours** (INSPIRATION X12): at a feast (T11) the owner grants one title from `subs.toml [[honour]]` ("the Swift", "Shield of <nation>"): a name prefix and +5 loyalty, no stats |
| Rules (ours) | Names are unique per server, 3-16 letters. Names of the canon cast are refused (rule R1): `names.reserved` = the cast ids of `story.toml` + the canon names in Tensura's `randomNames`; that list is replaced in `pack/config/tensura/entity/player_config.toml` (§6 G6). When the mod puts the namer into sleep mode, the nation gets a regency line and waking opens the return report |
| Hooks | Roster (§3), offices (SO-S1), nation value `+2 per named, max +20`, intel reports (SO-I1) list slot use, the gazette lists the week's names |
| Data | `subs.toml [naming]`, `[names]`, `[[honour]]`; server `ttl.names` `{lowercase name: {owner, sid, at}}` |
| Gate | launch |

### T2. Tribes of the Jura (petitioners and monster diplomacy)

| | |
| --- | --- |
| Canon | Goblins ask Rimuru for protection (ep. 2-3 [src]); the ogres are invited in (ep. 9-10 [src]); Gabiru tours the villages to recruit and loses a duel to Gobta (ep. 11 [src]); the orcs are named and join (ep. 15 [src]); the lizardmen are named (ep. 16 [src]). Orcs are won with food and a name in return for work (N8 [src] ANN) |
| Reused | `tensura:goblin`, `direwolf`, `lizardman`, `orc` entities [jar]; statues in the `story/cast.js` pattern for chiefs; anchors `goblin_village`, `lizardmen_village`, `lizardmen_caverns` [code]; further sites are placed through `ttl-forge` |
| State | `ttl.tribes` `{id: {kind, region, anchor, size, att: {nationKey: −100..100}, sworn, fedAt, contract}}`; 8 tribes in `tribes.toml` (4 goblin, 2 direwolf packs, 1 lizardman, 1 orc) |
| Loop | Visit the tribe → right-click the chief → menu. **Gift food** (attitude + by food value, halves per gift per day; ×2 during `famine`). **Duel the champion** (live, non-lethal ring, you or one subordinate; win +15). **Offer protection** at attitude ≥ 50 with free housing: the tribe **swears** to your nation. A sworn tribe sends 1-2 **petitioners** a week to your Town Hall (real entities, 48 h): name one (uses a slot) or settle it as a **resident** (abstract; 5 residents = one worker-equivalent in CL3, each eats). It also takes one standing contract: food (Rigur's hunting party, N6 [src]), guards (+1 garrison unit of its kind, CP from the sample cache) or scouts (−10% on intel) |
| Event | **The Boastful Envoy** (the Gabiru beat, generic names): a tribe's warband visits a settlement while a member is online and demands fealty. Accept the duel (live): win = attitude +25 and a petitioner; lose = −3 loyalty on all subordinates; refuse = attitude −10 |
| Hooks | Attitude moves reputation with the Lizardmen and Orc Horde factions; a sworn tribe lowers its region's Mandate threat (T6) by 1 a day; rival nations court the same tribe (the highest attitude above 50 wins; it re-decides weekly); dark road: extort tribute (coins from nothing are not allowed, so it takes food and costs chaos and every tribe's attitude) |
| Data | `tribes.toml [[tribe]]`, `[gift]`, `[petition]`, `[envoy]`; test `tribes.rcon` |
| Gate | goblins and wolves at launch · lizardmen from the `lizard_pact` milestone · orcs after act 3 |

### T3. Goblin Riders (mounted pairs)

| | |
| --- | --- |
| Canon | Gobta leads the goblin riders (N6 [src] Wikipedia characters); goblins riding the wolves after ep. 3 **(memory)**: the fetched season page does not state it |
| Reused | `DirewolfEntity` is a `TensuraMountEntity` with a saddle slot [jar]; any `mount = true` kind works |
| Loop | Own a named goblin, orc or lizardman and a named, saddled mount → `/ttl sub pair <rider> <mount>` → one **pair**: role cavalry; `hp = mount.hp + 0.5 × rider.hp`, `atk = rider.atk + 0.5 × mount.atk`, armour = rider's, EP = the higher. It uses two name slots and one awake slot. Live: the rider is set as passenger of the mount **(verify that a mounted Tensura humanoid still attacks)**; fallback: the rider is stowed "in the saddle" and the mount carries the pair's modifiers and the name "Ranga & Gobta" |
| Effects | Expedition and patrol time ×0.75; a patrol covers two neighbouring regions; +10% on caravan escorts; may be committed to a war banner from twice the distance |
| Data | `subs.toml [pair]`; record field `pair`; test `riders.rcon` |
| Gate | launch |

### T4. Hakurou's Dojo (training, sparring, promotion)

| | |
| --- | --- |
| Canon | Hakurou is the instructor (N6 [src]); he is swordmaster to both Rimuru and Gazel (ep. 16 [src]) |
| Reused | Colony-lite's Training yard (a registered building: a clear 9×9 floor, 2 armour stands, a fence ring); arena match states of `arena/arenas.js` |
| Loop | Post subordinates to `training` (6 xp a day, 2 trainees per yard level). Assign one of level ≥ 5 as **instructor** (×1.5). **Spar** in the ring: squad against squad, yours or an ally's by invitation, live, context safe; every bout logs predicted `p` against the result into `ttl.battle.calib` (§3.8). **Promotion bout**: a level 5 subordinate that wins a bout against an equal or higher CP is "ready"; the rite at a feast (T11) lifts its cap to 10 (evolution is an event with witnesses, N5 [src]) |
| Players | May spar their own subordinates; no reward but the title "Disciple of the Dojo" after 10 bouts (ER1) |
| Hooks | Guard level in CL4; champion duels (SO-W3) may name a subordinate champion (§6 G8); the gazette's "bout of the week" |
| Data | `settle.toml [[building]] training_yard`, `subs.toml [training]`; test `dojo.rcon` |
| Gate | needs CL1 |

### T5. Thought Link (remote command and alerts)

| | |
| --- | --- |
| Canon | Souei is the spy and messenger (N6 [src]) and is sent as envoy (ep. 12 [src]); coordination by Thought Communication in the orc war **(memory)**. The mod has `tensura:thought_communication` in the direwolf's ability list and a `TelepathySkill` [jar] |
| Rule (ours) | A nation **has the Link** when its Envoy/Spymaster office is filled, or when a roster member's abilities include thought communication (`getAbilityFrom`, **(verify)**; the office alone is enough if not readable) |
| With the Link | Alerts (horn, treaty, expedition back, contract at risk) reach online members anywhere; posts can be changed and expeditions recalled from the roster menu anywhere (a recall returns in 25% of the time left, no reward); raid warning +120 s; expedition progress lines; opt-in Discord pings (§6 G7) |
| Without | Alerts only inside the nation's claims or at next login; posts only at a Build Desk |
| Limits | The Link never rouses, stows or moves an entity |
| Data | `away.toml [link]`; test inside `report.rcon` |
| Gate | needs SO-S1 |

### T6. The Forest Mandate (Treyni's wardens)

| | |
| --- | --- |
| Canon | The dryad Treyni asks Rimuru to defeat the Orc Lord (ep. 11 [src]) and explains the threat (ep. 12 [src]); the Jura Forest Alliance forms (ep. 15 [src]); dryads guard the forest (N6 [src]). Wardenships are ours |
| Reused | Anchors `treyni_grove`, `treyni_shrine` [code]; an Easy NPC kind `dryad_warden` at the shrine (the mod has no dryad entity [jar]); enemy camps, `monster_wave`, `calamity_rising`, guild region kills [code] |
| State | `ttl.mandate` `{region: {threat 0-100, warden, since, patrols}}` for the Jura regions (canon letters from `TtlWorld.ownerAt`) |
| Threat per `world_day` | +1 (+2 in a dark tide) · +1 per camp at full stock · +10 during calamity or blood moon · +3 in famine · −6 per won patrol · −1 per 10 guild kills there · −3 per camp cleared · −1 for a sworn tribe. Bands: Calm < 25, Restless < 50, Dangerous < 75, Overrun |
| Effects | Feeds the market safety driver (EP2). Overrun: `monster_wave` fires there, caravan raid chance ×2, tribe attitude −1 a day. Calm for 7 days: the warden's reward |
| Wardenship | A nation of rank village+ asks at the shrine for one region (two at city). Duty: 2 won patrols a week. Reward a week: +2 Tempest reputation for members, a stipend from the nearest market's coffer (`stipend`, coffer-capped), +5 nation value, the title "Warden of <region>". A lapse ends it and nothing else |
| Patrol | Expedition job `patrol:<region>` against `mandate_t<band>` forces: auto, or a live encounter when the owner is in the region (§3.6) |
| Hooks | SO-W4: all wardens share "Alliance of the Jura" when a calamity ends; SO-M3 objective "keep your ward Calm"; the gazette's threat map; BlueMap region tint |
| Data | `mandate.toml`; test `mandate.rcon` |
| Gate | launch (needs SO-S2) |

### T7. Threat Ratings and the World's Notice

| | |
| --- | --- |
| Canon | Gazel has Rimuru followed (ep. 5 [src]); Milim comes once the Orc Disaster has fallen (ep. 16 [src]); Fuze works for Blumund's intelligence (SOCIETY C14). The Free Guild's danger classes **(memory)** |
| Rule (ours) | **Might** of a nation = the sum of its 8 highest CP (members seen in 7 days, X13; formula v2 26/11/2026: no numbers bonus). Classes: Minor < 800 · **Hazard** < 3,300 · **Calamity** ≥ 3,300 (knobs per era). The exact number is intel (SO-I1); the class is posted when it changes (§6 G11) |
| The world reacts | Hazard: Fuze opens a file: intel reports on that nation cost half, the guild posts "observe" jobs near it. Calamity: the Church's mood toward its members is one band worse, tariffs at Blumund and Marris one step worse, an observer from Dwargon visits (an envoy opportunity, SO-M1), and once a week while a member is online a rogue adventurer party (`rogue_adventurer` archetype [code]) challenges the nation's garrison (live, normal context) |
| Why | A soft brake on snowballing and a reason for the world to talk about a strong nation. No stat is taken away |
| Hooks | The war declaration line shows both Mights; the weekly gazette lists classes; council motions (SO-P3) may cite the class |
| Data | `battle.toml [might]`; test `might.rcon` |
| Gate | ratings at launch of GD-B3; the Notice in Wave 6 |

### T8. Craftsmen of Dwargon (specialist residents)

| | |
| --- | --- |
| Canon | Rimuru goes to Dwargon for artisans (ep. 3 [src]); Kaijin and his men are exiled and join him (ep. 5 [src]); Vesta joins as a researcher (ep. 16 [src]); the dwarves bring building, textiles and forging (N7 [src] ANN) |
| Reused | `tensura:dwarf` with its own trade screen, professions and reputation [jar] |
| Loop | Dwargon reputation Friendly+ and a registered Smithy or Workshop with free housing → "Hire a master" at the Dwargo market: 15 gold from the treasury (sink) and 2 gold a week (sink). After 24 h a real dwarf of that profession stands in the building (persistent, bound by `Home` and `JobSite` **(verify)**, else a statue with a `/ttlmenu` trade list). It gives: Tensura's own trades inside your town, ×1.5 output for the matching converter (CL3), tier-2 templates. Specialists per settlement by tier: 1 / 2 / 3 / 4. Two unpaid weeks, Hostile standing or an embargo: it goes home |
| Excluded | Battlewill Trainer and Magic Trainer (they teach skills for coins: ER1; §6 G10) |
| Hooks | Smith office (+1 commission); the nation market gains the `smithing` speciality; the envoy mission "request craftsmen" (SO-M1) halves the fee |
| Data | `settle.toml [[specialist]]`; test `specialists.rcon` |
| Gate | needs CL3 |

### T9. Signature Industries and export contracts

| | |
| --- | --- |
| Canon | Rimuru's potions open doors in Dwargon (ep. 4 [src]); Vesta develops a full potion (ep. 17 [src]); trade with the Beast Kingdom (S2 ep. 25-26, SOCIETY C6 [src]); Dwargon's coin standard (N13 [src]). Shuna's weaving from hell-moth silk **(memory)** |
| Reused | Tensura's `hipokute_seeds`, `low/high/full_potion`, the `hell_moth` and `hell_caterpillar` entities, kiln and smithing bench (ids as in ECONOMY §4.4 [jar]; checked against the item dump) |
| Signature | A settlement of tier village+ declares one: `potions` (Apothecary), `silk` (a Ranch of hell caterpillars, **(verify the drop)**), `arms` (Smithy), `timber`, `stone`, `provisions`. That building's output ×1.25 and its goods are the nation market's speciality (×0.8, EP6). Changing it costs 10 gold and 7 days without the bonus. High potions need an Alchemist specialist (T8); full potions wait for the `vesta_research` milestone |
| Export contract (INSPIRATION X10) | At a canon market's trade factor: "N units a week for 4 weeks at want price × 1.1", paid from that market's coffer. The Trader worker ships from the Warehouse on `world_day` (works offline); a haul contract can cover a shortfall. **Reliability** 0-100: +5 per week delivered, −15 per miss; it gives up to +15% price and +1 reputation a week. Two misses void the contract with a fee (sink). Contracts per nation: 1 / 2 / 3 / 4 by rank, +1 with a Steward |
| Hooks | `famine` doubles provisions contracts; an embargo or war with the market's ruler voids them; volume counts for trade pacts (SO-E1); objective type "keep a contract 4 weeks" (SO-M3) |
| Data | `settle.toml [signature]`, `market.toml [contract]`; server `ttl.contracts`; test `contracts.rcon` |
| Gate | needs CL3 and EP2 |

### T10. Magicule Geography

| | |
| --- | --- |
| Canon | Veldora's long sealing saturated the Jura with magicules, which is why its monsters are strong (N11 **(memory)**); the cave's herbs and ore **(memory)** |
| Reused | Tensura's per-chunk magicule and `biome_magicule` data [jar] (§1.1). We read it; we do not keep a second grid |
| Rule (ours) | A settlement's **density** = the mean `getMaxMagicule()` of the 5×5 chunks around its Town Hall, sampled when loaded and cached. Bands Thin / Normal / Rich / Saturated come from a survey of every anchor in Wave 0 (`/ttl probe magicule` → `receipts/magicule_survey.json`; thresholds = its quartiles) |
| Effects | Rich / Saturated: hipokute and Apothecary output ×1.25 / ×1.5, the Mine's magic-ore share up, training xp +10 / +20%, raid weight ×1.25 / ×1.5, Mandate drift +1 in that region. Thin: farms ×1.1, raid weight ×0.8. `magicule_storm` (built) lifts a region one band while it lasts |
| Loop | `/ttl settle survey` before founding (5 silver, a sink) shows the band: where you found matters. The Build Desk report shows it afterwards |
| Hooks | The `potions` signature (T9) needs Rich+ for its bonus; a datapack override may pin canon sites (the Sealed Cave) if the survey shows them too low **(verify that existing chunks pick it up)** |
| Data | `settle.toml [density]`; test `density.rcon` |
| Gate | needs CL1 |

### T11. Feasts and Promotion rites

| | |
| --- | --- |
| Canon | Evolution is a threshold event with a catalyst (N5 [src]); food and a name win the orcs (N8 [src]); Shion is a poor cook (N6 [src]). Banquet scenes **(memory)** |
| Reused | The Granary and meal quality of CL3; the director; `/ttlmenu` |
| Loop | At the Town Hall or Inn: "Hold a feast". Cost: `2 meals × (subordinates + residents + guests)` from the Granary and 2 gold from the treasury (sink). For 20 minutes (`feast:<settlement>`): every subordinate of the nation +8 loyalty (once a week), happiness +10 for 3 days, visitors from other nations count as market volume and get +1 reputation with the host's home faction. During the feast only: **Promotion rites** (T4) and **Honours** (T1); a petitioner named at a feast starts +10 loyal |
| Flavour | "Shion's pot": 5% of feasts get a gag line and 5 s of Nausea for those at the table (knob, off-able) |
| Hooks | The festival (SO-E3) is a feast plus a tournament on the same engine; objective "hold a feast" (SO-M3); a gazette line |
| Data | `settle.toml [feast]`; test `feast.rcon` |
| Gate | needs CL3 |

### Considered and left out

| Idea | Why not now |
| --- | --- |
| Soul corridor (X4), shared damage between master and named | Hidden coupling to player power (ER1) and hard to balance; revisit after an era |
| Great Sage analysis percentages (X6) | The Great Sage mod in the pack already has assess [code]; a second analysis system would run beside it |
| Full food-chain simulation (X7) | The Mandate's threat value and the built `famine` event give the same pressure for a tenth of the cost |
| Dryad maze (X11), stomach granary (X15) | Visual-heavy or a second storage; no dependency needs them |
| Kurobe's timed orders (X9) | Covered by artificer commissions [code], the Smith office and T8 |
| Nation naming scene (X14) | The charter already founds a nation; the "named federation" beat belongs to the later-era milestone |
| Rock-paper-scissors unit counters (INSPIRATION §3.2) | Cannot be reproduced in a live fight (GR4) |
| Soul seed revival (X13) | Offered as decision G2 |

---

## 4b. Additions 25/11

Two systems approved by Yasuke on 25/11/2026. Both are borrowed **as ideas only** from `AKASHIC_RECORDS_REVIEW.md` §4
(A1 "rules that change with progression", A2 "repeatables on a rhythm"): no config, script, quest file, text or product
name of that pack is used, and both are built from packages this file already has. They are **T12** and **T13**, next to
T1-T11; their packages (GD-T12a/b, GD-T13a-d) are merged into §5 and their open questions are G14-G22 in §6.

| | T12 The Notice ladder | T13 Standing Requests |
| --- | --- | --- |
| One line | A nation's **Notice** (0-100) puts it on one of six tiers; each tier switches concrete rules on for five canon **watchers**, and each watcher's **stance** (cold / wary / warm) decides whether the rule helps or hurts | Daily and weekly **requests** from three sources (guild boards, city shops, the nation's own needs); a soul does them by hand or gives a subordinate a **standing order**; results land in the away ledger |
| Extends | T7 (its two reactions become rows of the rule table), SO-I1, SO-M1, SO-P2, SO-P3, EP5, CL4 | `economy/guild.js` bounties [code], EP2 wants and city bounties, SO-M3, SO-S2, CL3's Needs board, GUILD_DESIGN §5 boards |
| New faucet | none (tribute and gifts are sinks or coffer transfers) | none (city pay is coffer-capped, nation pay is a treasury transfer, delegated runs are coffer-paid) |
| Power for players (GR6) | none: prices, access, envoys, fights for the garrison | none: coins, reputation, guild points, service titles |

### 4b.1 T12. The Notice ladder (rules per threat level)

**Canon basis.**

| Beat | Source | Used for |
| --- | --- | --- |
| Gazel "dispatches a ninja to follow" Rimuru | ep. 5 [src] | Tier 1: spies come before envoys |
| Gazel comes in person, duels and "offers a treaty"; Carrion makes a non-aggression pact after Charybdis; 100 Pegasus Knights help | ep. 16, 19 [src] (season page fetched again 25/11/2026) | Tier 3 court pacts; a warm stance pays |
| Four Demon Lords learn of Rimuru once the Orc Lord has fallen; Clayman is informed by Laplace; Milim visits; Phobio comes "intending to take it over" | ep. 16-17 [src] | Heat from a calamity kill; the tier 4 `fealty` envoy |
| Youm is asked to take the credit for the Orc Lord's defeat | ep. 17 [src] | De-escalation: a champion takes the credit |
| Fuze is guild master and assistant in Blumund's intelligence department; guild classes Hazard (A), Calamity (Special A), Disaster (S), Catastrophe (Special S) | GUILD_DESIGN §1.1 [extract], SOCIETY C14; Fuze's own visit to the town (memory: the season page does not name him) | The guild file, survey jobs, the tier names |
| Falmuth allies with the Western Holy Church and provokes Tempest with false accusations; its trade motive | SOCIETY C7 [src] (ep. 28-29); C8 (memory) | Cold `west`: tribute, sanctions |
| A letter from the Council of the West; Hinata and Rimuru reconcile and two Saints build a church in Tempest | SOCIETY C12, C13 [src] (season 3) | Warm rules of tiers 4-5, era-gated |
| The Church holds monsters to be humanity's enemy; Temple Knights and Crusaders | (memory) | The `church` stance cap, the examiner, the sortie |
| The score, the stances, every number, tribute asked by an NPC power, raids weighted by fame | **(ours)** | Everything not listed above |

**Player loop.** The nation grows or acts → on `world_day` the step `notice` (order 65, after `nations`) recomputes the
score → a tier change is a `#world-news` line and a `notice` ledger line that lists the rules now in force → watchers send
envoys with a choice → the owner answers (menu, 7 days) → the answer moves heat, stance or coins → quiet days, pacts and
feasts bring the tier down again. `/ttl notice` (any member) prints the tier, the four score parts, each watcher's stance,
the rules in force and the cheapest way down. Solo souls have no Notice (§6 G22).

**Score** = `clamp(class + rank + standing + heat, 0, 100)`. Every number is a knob in `notice.toml`.

| Part | Points | Read from |
| --- | --- | --- |
| Might class (T7, unchanged) | Minor 0 · Hazard 25 · Calamity 65 | `battle/might.js` |
| Nation rank | hamlet 0 · village 3 · town 6 · city 10 · kingdom 14 | `nations.js rankOf` [code] |
| Standing (max 14) | recognised (SO-P2) +4 · each ruled canon market or throne +4 (max 8) · a wardenship (T6) +2 | recognition, `TtlChronicle.rule`, `ttl.mandate` |
| Heat (0-30) | the table below; −2 per `world_day` (−3 with the Envoy office filled) | `TtlNotice.heat(server, nationKey, kind)` |

| Heat event (`kind`) | Heat | Dark (counts for embargo and sanction) |
| --- | --- | --- |
| `war_declared` with a casus belli (SO-P4) | +6 | no |
| `war_unprovoked` (no casus belli) | +12 | yes |
| `war_won` | +6 | no |
| `oathbreaker` (SO-P1) | +10 | yes |
| `calamity_kill`: a `ttl.boss` of class Special A or a calamity ended with the nation's contribution (SO-W4) | +5 | no |
| `caravan_raided` by a member (EP4) | +5 | yes |
| `covert_exposed` (SO-I4, only if built) | +8 | yes |
| `rank_up` of the nation | +3 | no |
| `endow`: an Endow naming (T1) | +1 (max 3 a week) | no |
| `festival` with guests from another nation (SO-E3) | +2 | no |

**Tiers.** The class points alone put Hazard on tier 2 and Calamity on tier 4, so T7's reactions always hold. A Minor nation
tops out at 58 (tier 3) through rank, standing and heat.

| Tier | Name | Score | Canon beat | In one line |
| --- | --- | --- | --- | --- |
| 0 | Unremarked | < 10 | a goblin village nobody has heard of | Nothing. No watcher may act |
| 1 | Rumoured | 10-24 | the ninja of ep. 5 | Spies and rumours; still no demands, challenges or sorties |
| 2 | Watched | 25-44 | Fuze's file (Hazard) | Envoys start; tariffs and Church mood move with stance |
| 3 | Reckoned with | 45-64 | Gazel's treaty, Youm's credit | Court pacts, tribute demands, the examiner, challengers for a cold nation |
| 4 | Calamity-rated | 65-84 | the Demon Lords learn of Rimuru | T7's Calamity set, embargo for the cold, the `fealty` envoy |
| 5 | Disaster-rated | ≥ 85 | Walpurgis | Council summons, the Hero's eye. Locked behind `first_demon_lord` (§6 G17) |

Movement: a tier **rises** on the next `world_day`; it **falls** only after `fall_days = 3` consecutive `world_day` runs
under its band; a nation founded less than `grace_days = 14` ago is held at tier 1. Example: Ironhold is Hazard (25), a
town (6), recognised (4), with heat 12 (a won war 6, a rank-up 3, a festival 2, one Endow 1) = 47, tier 3. With no new
deeds the heat is 8 two days later (43); after three runs under 45 it drops to tier 2 on day 4.

**Stance.** Each watcher judges the nation by its **owner's** reputation band with the watcher's factions (`TtlRep.band`,
factions.toml: Friendly ≥ 20, Unfriendly ≤ −20 [code]): **warm** = Friendly or better with all of them, **cold** =
Unfriendly or worse with any, else **wary** (the default; T7's reactions are the wary column). Stance is one step colder
for 14 days after a dark heat event and one step warmer while a temporary shift from an envoy answer runs.

| Watcher | Who (canon) | Factions read | Special rule |
| --- | --- | --- | --- |
| `guild` | The Free Guild, Blumund branch (Fuze) | `blumund` | Warm also when any member holds guild rank C or better |
| `west` | Blumund and Falmuth; the Council of the West once `council_formed` exists (ECONOMY §5.6) | `blumund`, `falmuth` | — |
| `church` | The Western Holy Church (Lubelius) | `holy_church` | At best wary while half or more of the members are monster races or any member has Church's Sense > 0 (`TtlNecro`), until the C13 milestone |
| `dwargon` | The Armed Nation (Gazel) | `dwargon` | Never changes a tariff and never embargoes (neutrality, ECONOMY §5.6) |
| `lords` | The Demon Lords, through majin envoys; Eurazania is the reachable court | `eurazania` | Acts from tier 3 only |

**The rule table.** A rule is a `[[rule]]` row; code reads `TtlNotice.rule(server, nationKey, key)` and gets the value for
the nation's tier and that watcher's stance, or null. "=" means the same as wary. Lists "a / b / c" run from the rule's first
tier upward.

| Key | Watcher | From tier | Cold | Wary (default) | Warm | Hook |
| --- | --- | --- | --- | --- | --- | --- |
| `intel_price` | guild | 1 | = | Reports **about** this nation cost ×0.75 at tier 1 and ×0.5 from tier 2 (T7); the cheapest level also lists class, rank and member count | = | `intel/intel.js` |
| `rumour_weight` | all | 1 | = | The rumour mill picks this nation's facts with weight ×1.5 / ×2 / ×3 / ×4 / ×4; never a player name (SO-I2) | = | `world/rumours.js` |
| `survey_jobs` | guild | 1 | 2 / 3 / 3 / 4 / 4 a week | 1 / 2 / 2 / 3 / 3 a week | 1 a week | T13 source `guild`: a "survey" visit request for souls of other nations, at a point 48-96 blocks outside the claims; the nation gets "adventurers were seen at your border" (§6 G18) |
| `envoys` | all | 2 | = | One envoy per 14 days at tier 2, per 7 days at tier 3, two per 7 days at tiers 4-5; which one: the envoy table | = | `notice/events.js` |
| `tariff_step` | west | 2 | Tiers 2-3: one step worse at Blumund and Marris. Tier 4+: the same, and an **embargo** there for 7 days after each dark heat event (§6 G16) | Tiers 2-3: no change. Tier 4+: one step worse (T7) | Tiers 2-3: one step better. Tier 4+: favoured trade (tariff 0) at Blumund | `market/politics.js`; steps on ECONOMY §5.6's ladder 0 / 0.5 / 1 / 2 |
| `church_mood` | church | 2 | Tier 2: one band worse in Lubelius. Tier 3: one band worse at every Church market and chapel. Tier 4+: two bands in Lubelius | Tier 4+: one band worse (T7) | No shift | `rep/rep.js shopOpen`, `guardsHostile` add `TtlNotice.mood(nationKey, f)` |
| `raid_weight` | all | 2 | Wary +0.1 | Settlement raid weight ×1.0 / ×1.1 / ×1.25 / ×1.5 | Wary −0.1 (guild stance: its patrols keep the roads) | `settle/defence.js`; CL4's rules unchanged (member online, 7-day grace, no block damage) |
| `guild_desk` | guild | 2 | — | — | One `guild` board may be registered in the settlement (the Blumund roll, GUILD_DESIGN §5); 1 / 2 / 3 / 3 nation duties a day may be posted there for other souls, escrowed from the treasury plus a 10% desk fee (sink) | T13 |
| `export_slots` | west, dwargon | 3 | No new export contract (T9) with that watcher's markets; running ones stay | — | +1 contract slot; reliability +1 more a week | `market/contracts.js` |
| `court_pact` | each | 3 | — | — | A pact may be asked from that watcher's envoy (pact table) | `notice/pacts.js` |
| `tribute` | west | 3 | The `tribute` envoy, at most once per 28 days (§6 G15) | — | — | `notice/events.js` |
| `examiner` | church | 3 | The `examiner` envoy | From tier 4 | — | `notice/events.js` |
| `challenge` | guild | 3 | Tier 3: one a week. Tier 4+: two a week, one force row larger | Tier 4+: one a week (T7) | None: the guild vouches | GD-B4: `rogue_adventurer` party [code] against the garrison, live, context normal, a member online. Win: the archetype's loot and +1 renown (max 2 a week). Lose: injuries only |
| `fealty` | lords | 4 | The `fealty` envoy, at most once per 14 days | The same, once per 28 days | A pact offer instead | `notice/events.js` |
| `sanction` | west | 4 | Once `council_formed`: the monthly council (SO-P3) tables an automatic `trade_sanction` against the cold tier 4+ nation with the most dark heat that month (ECONOMY §5.6, now with a named trigger) | — | The owner may ask one hearing a month: a motion of their own on the agenda | `arena/council.js` |
| `summons` | all | 5 | = | The owner is summoned to the next council: no vote cast = heat +5 | = | `arena/council.js` |
| `hero_eye` | church | 5 | A Church champion demands a champion duel (SO-W3 rules, context safe). Win: heat −10, stance +1 step for 30 days. Lose: Church tariff ×2 for 14 days. Needs `first_true_hero` | — | — | `pvp/pvp.js` |

**Envoys.** A real Easy NPC (`ttl.npc`, protected, kind `notice_envoy_<watcher>`, generic names: rule R1) stands at the
Town Hall for 3 days while a member is online; the choice itself waits 7 days in the ledger and the menu. A nation with
nobody seen in that time lets it lapse at no cost (GR5); a nation that was seen and did not answer counts as "Ignore".
Checks use §3.5 example 3 with the Envoy office holder.

| Envoy | Sent by | Asks or offers | Choices and results |
| --- | --- | --- | --- |
| `observer` | dwargon, tier 2+, any stance (T7) | Stays 3 days and watches | **Receive** (4 meals from the Granary): dwargon stance +1 step for 14 days, counts as one SO-M1 success · **Ignore**: nothing |
| `clerk` | guild, tier 2+, wary or cold | Asks to complete the guild's file | **Cooperate**: the Might number joins the cheapest intel level, guild stance +1 step for 14 days · **Decline**: +1 survey job a week for 14 days |
| `pact` | any warm watcher, tier 3+ | A court pact for 30 days | **Accept** (a gift bought at that court's market, a sink: SO-M1) · **Decline**: nothing |
| `tribute` | west, cold, tier 3+ | `min(5% of the treasury, 5 gold × tier)` a week for 4 weeks, paid into the Marris coffer | **Pay**: heat −4, west stance +1 step while paid · **Counter** (needs an Envoy): check; success halves it, failure adds a week · **Refuse**: heat +4, one tariff step worse for 14 days, one `falmuth_patrol` raid within 7 days under CL4's rules |
| `examiner` | church, cold tier 3+ or wary tier 4+ | A Temple Knight examiner stays 3 days; each dark heat event counts double while he does | **Host** (a feast, T11, or 8 meals and 1 gold): heat −5, church stance +1 step for 14 days · **Ignore**: Church tariff ×2 for members for 7 days · **Expel** (cold only): heat +6, one `temple_sortie` challenge within 7 days |
| `fealty` | lords, tier 4+, not warm | A majin envoy demands fealty (the Phobio beat) | **Duel** (live, context normal, the owner or one squad): win = title "Stood before a Demon Lord's envoy", lords stance +1 step for 30 days, +2 renown; lose = −3 loyalty on every subordinate · **Bow**: heat −6, nation renown −2 · **Refuse**: owner −3 `eurazania` |

| Court pact with | Gives for 30 days (renew with a new gift) | Canon |
| --- | --- | --- |
| dwargon | Specialist hire fee −50% and +1 specialist slot (T8); the observer stays as a trade contact | Gazel's treaty, ep. 16 [src] |
| guild | No `challenge`; survey jobs fall to 1 a week; the `guild_desk` rule at any stance | Fuze vouching (memory) |
| west | Favoured trade at Blumund from tier 3; no `tribute` | Blumund's pact (memory) |
| lords | No `fealty` envoy; tariff 0 at Laura's market | Carrion's non-aggression pact, ep. 19 [src]; C6 [src] |
| church | No examiner; monster races pay the plain Church tariff. Needs the C13 milestone | C13 [src] (season 3) |

Pacts held at once: tier − 1 (two at tier 3). A pact ends when the stance is no longer warm; that costs nothing but the
gift, and "oathbreaker" does not apply (it is for player treaties).

**Ways down** (besides the daily decay and a falling Might):

| Lever | Effect | Limit |
| --- | --- | --- |
| Let a champion take the credit (Youm, ep. 17 [src]): `/ttl notice credit` within 48 h of a `calamity_kill`, 2 gold (sink) | That event's heat is halved, and so is the nation renown it gave | once per event |
| Host a watcher's envoy at a feast (T11) | Heat −5, that watcher +1 step for 14 days | once per 14 days per watcher |
| Pay tribute, bow to a `fealty` envoy | Heat −4 / −6 | per envoy |
| Keep a ward Calm for 7 days (T6) | Heat −3: the forest's wardens vouch | once a week |
| Fill the Envoy office | Decay 3 a day instead of 2 | — |
| Members finish 10 guild requests in a week (T13) | Guild stance +1 step for 7 days | once a week |

**Never griefy** (guard rails; each is a test line of `notice.rcon` or `notice_events.rcon`):

| # | Rule |
| --- | --- |
| NG1 | Every reaction that spawns a force needs a member online and follows CL4 and GR5: context normal (nobody can die), no block damage, 7-day founding grace, horn and odds preview (§3.6) |
| NG2 | Tiers 0-1 and nations under 14 days: no envoy, demand, challenge or sortie |
| NG3 | At most one reaction event per nation per 3 days and two a week (`cooldown_days`, `week_max`); the rest queue and expire after 14 days |
| NG4 | Watchers take coins only: never items, blocks, claims, subordinates or skills. Tribute stops at a treasury floor of 2 gold and while an upkeep debuff is active |
| NG5 | Only the nation's own Might, rank and deeds move its score. A rival cannot raise it; a smear (SO-I4, if ever built) moves reputation, so stance by one step at most |
| NG6 | There is always a market: Dwargon never embargoes, and Notice alone never moves a tariff step to "refused" outside the named embargo |
| NG7 | Everything is announced before it bites: the tier line lists the rules in force, an envoy shows its results on the buttons, a raid from a refusal is named in the refusal |
| NG8 | Survey jobs send other souls **near** a nation, never into its claims, and never allow PvP |

**In the return report.** New ledger kind `notice` (group `nation`; urgent when the tier rises to 3 or more, when an envoy
waits and when an embargo starts). The report menu's row 1 gains one icon: the tier, with the rules in force as lore.

```
 Nation   The world now reckons with Ironhold (tier 3): court pacts open, the guild sends challengers to cold nations
          An envoy of Falmuth waits at your Town Hall: tribute of 2 gold a week is asked (5 days left)   [Answer]
```

**Data.**

```toml
# design/data/notice.toml
[score]
class = { minor = 0, hazard = 25, calamity = 65 }
rank = { hamlet = 0, village = 3, town = 6, city = 10, kingdom = 14 }
standing = { recognised = 4, ruled = 4, ruled_max = 8, warden = 2 }
heat_max = 30
heat_decay = 2
heat_decay_envoy = 3
[tiers]
bands = { rumoured = 10, watched = 25, reckoned = 45, calamity = 65, disaster = 85 }
fall_days = 3
grace_days = 14
max_tier = 4                       # 5 opens with the milestone below
tier5_milestone = "first_demon_lord"
[limits]
cooldown_days = 3
week_max = 2
queue_days = 14
answer_days = 7
dark_stance_days = 14
[[watcher]]
id = "west"
factions = ["blumund", "falmuth"]
from_tier = 2
[[heat]]
kind = "war_unprovoked"
n = 12
dark = true
[[rule]]
key = "tariff_step"
watcher = "west"
tier = 2
cold = [1, 1, 1, 1]                # steps worse, tiers 2-5
wary = [0, 0, 1, 1]
warm = [-1, -1, -9, -9]            # -9 = favoured trade
markets = ["blumund", "marris"]
[tribute]
enabled = true
treasury_pct = 0.05
gold_per_tier = 5
weeks = 4
floor = { gold = 2 }
every_days = 28
pay_into = "marris"
```

Server `ttl.notice` (JSON, one record per nation key, so offline nations are readable):

```
{ "<nationKey>": { score, tier, since: ms, below: days, parts: {cls, rank, standing, heat},
                   heat: [ {t, k, n, dark} ], st: {guild, west, church, dwargon, lords},      // -1 cold, 0 wary, 1 warm
                   shift: { "<watcher>": {d, until} }, pacts: { "<watcher>": {until} },
                   ev: [ {id, w, kind, at, due, state} ], tribute: {per, weeks, paid}, last: ms, wk: {week, n},
                   hist: [ {t, from, to} ] } }
```

API: `TtlNotice.tier(server, key)` · `.rule(server, key, ruleKey)` · `.stance(server, key, watcher)` ·
`.mood(key, faction)` · `.heat(server, key, kind)` · `.lines(server, key)` · `.answer(server, player, eventId, choice)`.
Forces `guild_challengers_t3..t5`, `falmuth_patrol`, `temple_sortie` and `majin_envoy` are `battle.toml [[force]]` rows;
their types come from `design/dumps/registry.json` and `enemies.toml` (one new archetype `temple_knight`; rule 4).

**Hooks into existing packages** (each is one guarded +line that reads `TtlNotice`):

| Package | Hook |
| --- | --- |
| GD-T7a/b | `might.js` calls `TtlNotice.touch` on a class change; T7b's reactions are the wary column |
| SO-P1, SO-P4, SO-W1 | `oathbreaker`, `war_declared`, `war_unprovoked`, `war_won` heat |
| SO-I1, SO-I2 | `intel_price`, `rumour_weight` |
| EP5, T9 | `tariff_step`, embargo check, `export_slots` |
| SO-M1, SO-P2, SO-P3 | Envoy answers count as missions; recognition is a standing term; `sanction`, `summons`, the hearing |
| CL4, GD-B4 | `raid_weight`; challengers, patrols and sorties are `[[force]]` fights run by the hybrid layer |
| T8, T11, T6 | Pact fee and slot; the envoy as a feast guest; the Calm ward lever |
| GD-A1/A2, SO-E2 | `notice` ledger lines, the report icon, the tier line and the gazette's tier list (§6 G14) |
| T13 | `survey_jobs` and `guild_desk` are request rows; ten guild requests warm the guild |

**Gate.** Score, tiers and passive rules in Wave 5; envoys, pacts and forces in Wave 6. Tier 5 and `hero_eye` wait for
their milestones.

### 4b.2 T13. Standing Requests (daily and weekly)

**Canon basis.**

| Beat | Source | Used for |
| --- | --- | --- |
| The Free Guild posts subjugation, gathering, escort, delivery and investigation requests; adventurers take work of their own rank | GUILD_DESIGN §1.1 [extract] | Source `guild`; a subordinate's rating letter (§3.2) gates what it may take |
| Rigur leads the hunting party that supplies the village with meat; every named officer has a job | N6 [src] | Source `nation`: duties come from real shortages; standing orders |
| The merchant Mjolmire is invited "to help them sell their wares" | ep. 22 [src] | Source `city`: shopkeepers post orders |
| Rimuru sleeps for three days and the village keeps running | ep. 3 [src] | Requests done by standing order while the owner is away |
| A daily and a weekly rhythm, quotas, caps | **(ours)** | The numbers |

**What already repeats, and what T13 adds.** T13 is one cadence, cap and delegation layer (`TtlReq`) over rows that exist
or are planned. It adds two things: city orders and nation duties. Nothing below is replaced.

| Exists or planned | Cadence today | Under T13 |
| --- | --- | --- |
| Guild desk bounties and Fuze's contracts (`economy.toml [[bounty]]`, built) | 3 daily + 2 weekly, 2 weekly from Fuze; 3 held; once per period | Source `guild`, numbers and rules unchanged; listed through `TtlReq` |
| Daily Deeds, Daily Deeds: Jura, 16 repeatable side jobs (FTB, built) | 24 h cooldowns, `repeat_hours` | Unchanged; not requests |
| Wants and city bounties (EP2, Wave 2) | 3 wants a day per market | A city order is a want or city bounty with a quota and a completion bonus |
| Nation weekly objectives (SO-M3, Wave 5) | 3 a week | They **are** the weekly cadence of source `nation`; duties count toward them |
| Radiant quests (world-state §6.8, decided, not built) | rolls every 6 h, weekly cap 15 | Plug in later as a fourth source through the same caps API; their own numbers stay |

**Player loop.**

| Step | What happens |
| --- | --- |
| 1. Roll | `world_day` step `requests` (order 55, after `market_day`): each board gets its daily rows; on Monday's run also the weekly rows. Nothing rolls at login (GR2) |
| 2. Read | At a guild board or receptionist, a shopkeeper ("Work for the city"), the Build Desk or Town Hall, or `/ttl req board [guild\|city\|nation]`. Lines show pay, payer and what is left of the quota; locked lines say why |
| 3. Take | `/ttl req take <n>` (the board's click line). Held: 3 guild, 2 city, 2 nation |
| 4. Do | Kills are sampled like the guild's [code]; goods are handed in at the giver; duties complete when the shortage is gone |
| 5. Or delegate | Roster → "Standing order": a subordinate works the board by itself, also while the owner is offline |
| 6. Paid | Coins from the payer, reputation, guild points; a ledger line; the book's repeatable quest ticks |

**Sources and cadence.**

| Source | Read at | Daily | Weekly | Payer | Reward |
| --- | --- | --- | --- | --- | --- |
| `guild` | Guild and field boards (GUILD_DESIGN §5), receptionists, Fuze | 3 desk bounties (built) | 2 desk + 2 Fuze (rank B+, built) + the survey jobs of T12 (1-4) | As today: the economy faucet `bounty:<id>`; city bounties and survey jobs from the board's market coffer | Coins, guild points, faction reputation |
| `city` | Shopkeepers of a market, its village board | 2 **orders** per market | 1 **market drive** per market | That market's coffer, never more than it holds (ECONOMY §5.4) | Coins, +1 faction reputation, P +1 (order) or +3 (drive) |
| `nation` | Build Desk, Town Hall, `/ttl nation duties`; a warm guild also shows them on a guild board (T12 `guild_desk`) | up to 3 **duties**, only when a shortage exists | SO-M3's 3 objectives | The treasury **stipend** the owner sets (a transfer; default 0) | Stipend, service points, SO-M3 progress |

| City request | Rolled from | Done when | Pay (from the coffer) |
| --- | --- | --- | --- |
| `supply` (daily) | One of the market's wants of the day (EP2) | N units handed to the shopkeeper (N = the want's daily cap ÷ 4, 8-32) | The want price per unit + 10% on completing the quota |
| `parcel` (daily) | A shop of this market and a shop of a road-linked market | A sealed parcel (`TtlSide` deliver [code]) arrives within the time limit | 15 bronze + 1 bronze per 100 blocks of road |
| `cull` (daily) | Only while the market is below Steady (EP2's city bounty, `funded_by`) | Kills in the market's region | The city bounty's rate |
| `drive` (weekly) | One import good; quota 64-256 units for all souls together | The quota is reached before Monday | A pool of `min(10% of the coffer, 5 gold)` split by share; one soul's share counts up to 25%. Missed: units are paid at the want price, no pool |

| Nation duty | Appears when | Done when | Service |
| --- | --- | --- | --- |
| `feed` | The Granary holds under 2 days of meals (CL3) | It holds 3 days | 2 |
| `supply_site` | A Site Chest lacks materials for the next stage (CL2) | The stage's materials are in | 2 |
| `fill_need` | A Needs board line is open (CL3: a tool, iron for the Smith) | The item is in the building's chest | 1 |
| `ward` | The week's two won patrols are not done by Thursday (T6) | A patrol is won | 3 |
| `garrison` | A settlement has fewer guards than its tier asks (CL4) | A guard post is filled | 2 |
| `bill` | The treasury is below next Monday's upkeep [code] | It covers the bill | 1 per 50 bronze deposited, max 3 |
| `tribe` | A sworn tribe was not fed for 7 days (T2) | It is fed | 2 |
| `shipment` | An export contract is short for this week (T9) | The Warehouse holds the units | 2 |
| `envoy` | A T12 envoy has waited 3 days | The owner answers | 1 (owner only) |

At most 3 duties a day per nation, picked by urgency in the order above. Service points live in the nation record per
member; 50 give the title "Pillar of <nation>", 200 "Steward's Hand" (titles only, GR6). The stipend is
`/ttl nation stipend <bronze per service point>`, capped at 20% of the treasury a week.

**Limits and anti-farm rules** (`requests.toml [limits]`).

| # | Risk | Rule |
| --- | --- | --- |
| Q1 | Doing everything every day | Held at once: guild 3 (built), city 2, nation 2. Paid completions a day: guild's 3 dailies (built), city 2 across all markets, nation 3. A week: guild 2 + 2 (built), one share of each drive, SO-M3's 3 |
| Q2 | Coin inflation | T13 adds **no faucet**: city pay is coffer-capped, the stipend is a transfer, delegated runs are coffer-paid. On top a weekly coin cap from requests of 15 gold per soul; above it a request pays reputation and points only (§6 G20) |
| Q3 | Rerolling a board | Boards roll once per `world_day`, server-wide; a dropped request cannot be taken again that period; no reroll command for players |
| Q4 | The same easy request every day | A template is not rolled on the same board two days running; a soul's seventh and later paid city order in one market in a week pays ×0.5 |
| Q5 | Spawner and AFK kills | No kills from spawner mobs (the legion's `fromSpawner` check [code]); region-locked kills as the guild does [code] |
| Q6 | Reputation farming | At most +3 reputation per faction per day from requests |
| Q7 | Alt accounts | Duties and drive shares count only for souls seen in the last 7 days (X13); a drive share is capped at 25%; the stipend cap is per nation, not per member |
| Q8 | An army of errand runners | 2 subordinates on standing orders per soul; each is an expedition job, so the nation's 3 open jobs (§2.2) and GR3 apply; 1 delegated request per subordinate per day |
| Q9 | Offline income without end | Standing orders stop after 3 runs per away period, with pay halved from the second run (the patrol rule, D9), times the away factor (A1) |
| Q10 | Chore pressure | No streaks and no login rewards (GUILD_DESIGN §1.2). A daily may be handed in until 24 h after its day, a weekly until 48 h after its week |
| Q11 | Party carrying | Each soul holds its own request; a kill counts for holders within 32 blocks; goods requests are personal |
| Q12 | Content meant to be played | Never delegable: Fuze's contracts, the rank exams, `lore = true` rows, site quests, hunts and anything that pays boss credit (X14) |

**Standing orders** (feeds §2.6; no new post: the subordinate's post is `expedition:request`, an SO-S2 job of kind
`request`).

| Topic | Rule |
| --- | --- |
| Set | Roster menu → "Standing order" → a source and a filter ("city orders at Blumund", "guild culls up to rank E", "nation duties"); `/ttl sub standing <id> <source> [filter]`, `clear`. The 10-minute post cooldown of §2.6 applies |
| May take | Rows with `delegable = true` whose `min_rank` is at most the subordinate's rating letter (§3.2) **and** its owner's guild rank; city `supply` and `parcel`; duties `feed`, `supply_site`, `fill_need`, `ward`, `shipment` |
| Runs | In the `requests` step the subordinate takes the first matching row and gets a `TtlDay` timer of 2-6 h. Fights resolve against `[[force]] req_cull_<rank>` (§3.5), the rest by the check of §3.5 example 3. Context normal: it can be injured, never fall |
| Goods | Supply rows and duties ship from the nation Warehouse (CL3), like the Trader. Without a Warehouse only parcels and culls can be delegated |
| Pay | 50% of the player rate (ECONOMY §5.10), always from a coffer: the market's for city rows, the board's market for guild rows (refused when it is empty). It waits in the owner's purse (§2.4). Duties pay service at 50%, no stipend |
| Not earned | Guild points (rank is the soul's own proficiency) and book progress. Reputation at 50%, rounded down. The subordinate gets the job xp of §3.4 (8) |
| Stops | After 3 runs in one away period (Q9), when the board has no matching row, when loyalty is under 25, when it is injured. A failed run is a ledger line, not a penalty |

**Data.**

```toml
# design/data/requests.toml
[cadence]
step_order = 55                    # world_day step `requests`
weekly_on = "monday"
grace_hours = { daily = 24, weekly = 48 }
[limits]
held = { guild = 3, city = 2, nation = 2 }
paid_per_day = { city = 2, nation = 3 }
weekly_coin_cap = { gold = 15 }
rep_per_faction_per_day = 3
no_repeat_days = 1
market_orders_full_pay = 6         # per soul, per market, per week; later ones pay x0.5
[city]
orders_per_day = 2
supply_bonus = 0.10
parcel = { base = { bronze = 15 }, per_100_blocks = { bronze = 1 } }
drive = { quota = [64, 256], pool_pct = 0.10, pool_max = { gold = 5 }, share_cap = 0.25, p = 3 }
[nation]
duties_per_day = 3
stipend_cap_pct = 0.20
titles = { 50 = "Pillar of {nation}", 200 = "Steward's Hand" }
[delegate]
per_soul = 2
per_sub_per_day = 1
runs_per_away = 3
pay = 0.5
hours = [2, 6]
[[template]]
id = "city_supply"
source = "city"
kind = "supply"
cadence = "daily"
delegable = true
weight = 3
weight_if = { event = { famine = 2 } }
reward = { rep = 1, p = 1 }
text = "{market} is short of {good}. Bring {n}."
[[duty]]
id = "feed"
service = 2
delegable = true
```

| Key | Kind | Shape |
| --- | --- | --- |
| `ttl.req.board` | server JSON | `{ day, week, city: { "<market>": { daily: [ {rid, tpl, good, n, pay, left} ], drive: {rid, good, quota, got, by: {uuid: n}} } }, nation: { "<key>": [ {rid, duty, ref, n, got, by} ] }, survey: [ {rid, nation, x, z, left} ] }`. Guild rows stay in `ttl.guild.board` [code] |
| `ttl.req` | player JSON | `{ day, week, taken: { "<rid>": {src, got, last, at} }, paid: { day: {city, nation}, week: {coins, market: {"<m>": n}} }, rep: { "<f>": n } }` |
| `ttl.req.orders` | server JSON | `{ "<owner uuid>": [ {sid, src, filter, runs, since, last} ] }` (standing orders; the roster record is not changed) |
| nation record | +fields | `svc: { "<uuid>": n }`, `stipend: bronze` |
| ledger kinds | `away.toml [groups]` | `request = "realm"` (board news, duties done, a drive's result); delegated runs reuse `exped` with key `req:<source>` so they merge (A9) |

```
 Legion   Gobta filled 3 city orders at Blumund: +27 bronze · Rigur brought meat for the Granary (duty "feed")
 Realm    The Blumund grain drive was met: your share is 1 silver 20 bronze · 2 duties wait at the Build Desk
```

API: `TtlReq.board(server, source, where)` · `.take` · `.progress` · `.complete(server, player, rid)` ·
`.caps(player)` · `.source(id, {roll, lines, complete})` (how radiant and T12's survey jobs register). Commands:
`/ttl req board|take|turnin|drop|status`, ops `/ttl req roll|expect`.

**FTB Quests.** The book shows the rhythm; it never decides a payout.

| Piece | How |
| --- | --- |
| Truth | `ttl.req`, `ttl.guild` and the boards. Coins, reputation and points are paid by `TtlReq` and `TtlGuild` only |
| Chapter 27 "Standing Requests" (`side_requests`, group life2, order 27) | Seven quests and three cards from `gen_quests.py`: `guild_day`, `guild_week`, `city_day`, `city_week`, `nation_day`, `nation_week` (`repeatable = true`) and `first_order` (one-off: give a standing order). Each has one stage task `ttl.quest.req.<id>` |
| Stage | `TtlReq.complete` sets `…_day` at the first paid completion of that source that day (one, not all: Q10) and `…_week` at five dailies of that source in the week or its weekly done |
| Repeat | The built pattern of chapters 20-23 [code]: an invisible `stage` reward with `remove = true` clears the stage, `cooldown` 64,800 s (daily) or 518,400 s (weekly), shorter than the period so the roll is the gate, not the book |
| Book rewards | Tokens only: XP, food, at most 5 bronze. FTB progress is per team and stages are per player (GUILD_DESIGN §3), so a teammate's stage can tick the team's quest **(verify that claims stay per player)** |
| Visibility | Three invisible card quests (the rank-card pattern of GUILD_DESIGN §4.2) with stage tasks `ttl.quest.guild.registered`, `ttl.quest.req.city_open` (set at the first city order taken) and `ttl.nation.member` [code]; each repeatable depends on its card with `hide_until_deps_complete` |
| From a board | "Open the request book" runs `ftbquests open_book <chapter 27 id>` as the player (GUILD_DESIGN §5.1, **(verify)**) |
| Quests Additions | Optional, and only if the other agent finds a NeoForge 1.21.1 build. First read its task and reward list from the jar **(verify)**. Worth using for a calendar reset on repeatables (it would replace the cooldown and stage-removal pair) or a reward table FTB lacks. Its tasks may read `ttl.*` stages only; nothing in T13 needs it (§6 G21) |
| Never | Hand-edit `pack/config/ftbquests/quests/**` (golden rule 3); a quest reward that pays coins beyond the token |

**Hooks into existing packages.**

| Package | Hook |
| --- | --- |
| `economy/guild.js` [code] | `TtlReq.source('guild', …)` wraps `entries`, `take`, `turnin`; the board's day key moves to `TtlDay.index` (§6 G19) |
| EP2, EP1 | Orders are rolled from wants and city bounties and paid by `TtlMarket`'s coffer; a shopkeeper button |
| EP4 | `parcel` uses the road graph for distance and time once it exists; straight-line distance until then |
| SO-S2, GD-B3 | The job kind `request`; forces `req_cull_f..c` |
| SO-M3 | Duties feed "finish N requests"; objectives are the weekly rows |
| CL2, CL3, CL4, T2, T6, T9 | Each owns one duty trigger and reports it through `TtlReq.duty(server, nationKey, id, ref, n)` |
| GD-A1/A2 | Ledger kinds, the purse, the report lines |
| GUILD_DESIGN step 6 (`economy/boards.js`) | Boards print `TtlReq.board` lines when they exist; until then the NPC buttons and `/ttl req` |
| T12 | Survey jobs and public duties; ten guild requests a week warm the guild |

**Gate.** Core, guild and city in Wave 3 (needs EP2); standing orders in Wave 4 (needs SO-S2); duties in Wave 5 (needs CL3
and SO-M3); the chapter alongside.

---

## 5. One merged wave plan

Sizes: S ≈ one agent pass (about 70 min), M ≈ two, L ≈ three or more. One Opus agent per package, local server first.
Every package ends with: `python tools/validate.py` green, its `.rcon` green under `tools/local.sh test <name>`, no new
`[ttl]` errors (`tools/logscan.py`), schema rows added (§5.5), a `decisions.md` row. Paths under
`pack/kubejs/server_scripts/ttl/` unless they start with another folder. "+line" = one reserved, guarded line in an
existing file.

### 5.1 Changes to packages already planned

| Package | Change |
| --- | --- |
| SO-S3 (naming as news) | Folded into GD-T1 |
| SO-S1 (offices) | Appointing picks a roster entry (GD-B1), no look-at check; an office is a post (GR3); it counts while the holder is not fallen and loyalty ≥ 25 |
| SO-S2 (expeditions) | Built on GD-B3: fight jobs resolve against a `[[force]]`, other jobs use the check of §3.5; adds `hunt` (INSPIRATION O1) and `patrol` (T6) |
| SO-W1 (war) | The muster counts roster and legion through `TtlSub.forceOf`; declarations show Might (T7) |
| SO-W2 (banners) | Banner garrisons and presence through GD-B4 |
| CL3 (workers) | A subordinate worker is the post `worker:<building>`; no second stow code |
| CL4 (defence) | Guards are the post `guard:<settlement>`; raids are `[[force]]` rows run by GD-B4 |
| EP2 (markets) | `market_day` becomes a step of `world_day` and stays fireable alone |
| GD-T7b (World's Notice), added 25/11 | Becomes the bridge from Might to T12 (§4b.1): it keeps its wave, its `might.rcon` lines and the class-change news line, and calls `TtlNotice.touch`. Its Church band shift, tariff step, observer and challenger are the **wary** column of the rule table, applied by GD-T12a/b; no `world/notice.js` of its own (the code lives in `notice/notice.js`) |
| EP2 wants and city bounties, added 25/11 | Also offered as city orders with a quota through `TtlReq` (T13); the want and its coffer rule are unchanged |
| SO-M3 (objectives), added 25/11 | Its three objectives are the weekly rows of T13's source `nation`; adds the objective type "finish N duties" |
| SO-S2 (expeditions), added 25/11 | Adds the job kind `request` for standing orders (GD-T13b) |
| `economy/guild.js` (built), added 25/11 | Listed through `TtlReq.source('guild')`; counts and rules unchanged; the board's day key moves to `TtlDay.index` if G19 is accepted |
| GD-Q1 (soak), added 25/11 | The week also rolls requests daily, runs one standing order and one tier rise and fall; `ttl audit` gains `notice` and `req` |

### 5.2 Wave 0: prove the ground (before any feature)

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| **GD-V0** API probe | `ops/probe.js` (`/ttl probe <name>`, ops) | — | `probe_tensura.rcon`: one `@expect 10 probe <name> ok` per row below; results copied to `world/build/receipts/probe_tensura.json` | S | — |

| Probe | Question | If it fails |
| --- | --- | --- |
| `naming` | Does a KubeJS listener on `NAMING_EVENT` fire, and does `interruptFalse` veto? | Poll enlisting; over-cap names become "unsustained" |
| `owner` | `getPermanentOwner`, `getName`, `getEP` on a named goblin, orc, lizardman, direwolf; a temporary owner is not counted | Blocker for GD-B1 |
| `stow` | Stow and rouse keep name, owner, EP, `EvoState`, gear and inventory for the four kinds (ECONOMY §8.4 #10) | Kinds that fail are denied |
| `order` | `SubordinateHelper.set*` from KubeJS; the three `OwnerCommand` ints | NBT fallback |
| `sheet` | `getAttributeValue` includes main-hand weapon damage for Tensura humanoids and Easy NPCs | Add the weapon's modifier by hand |
| `downed` | `beforeHurt` can cancel a killing blow; raw or final damage | Use the death event and re-summon from NBT |
| `ride` | A goblin as passenger of a direwolf keeps fighting | Stat-only pairs (T3) |
| `sleep` | `ENTER_SLEEP_MODE_EVENT` and `getSleepModeTime` | Skip the regency line |
| `chunk` | `getChunkFrom(...).getMaxMagicule()` at 5 anchors | T10 uses biome ids instead |
| `dwarf` | A summoned `tensura:dwarf` with a set profession keeps `Home`/`JobSite` and its trades | Statue with a menu (T8) |
| `ability` | `getAbilityFrom(e)` lists thought communication | Office-only Link (T5) |
| `bettersubs` | If Better Subordinates (M2) is added: its skill grants touch entities only, never the player registry | M2 stays out |
| ECONOMY §8.4 #1-#9, #11 | as listed there | as listed there |

### 5.3 Waves 1-7

**Wave 1: the world talks, shops open, the clock ticks.** Exit: news posts, three shops sell, `world_day` runs, a bot reads a report.

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| SO-E2 + SO-I2 | `discord/news.js` (`TtlNews.post`), `discord/gazette.js`, `world/rumours.js`; +line `discord/hall.js` | `discord.toml [channels] world_news, rumours` | `discord_news.rcon`: `ttl news test treaty` → logged post; `ttl rumour roll` → 1 line, no player name | S | — |
| EP0 | as ECONOMY §8.1 | — | `laplace_jar.rcon` | S | CF check |
| EP1 | `market/shop.js`, `market/commands.js`, +line `story/cast.js`, `tools/gen_npcs.py`, `tools/gen_data.py` | `shops.toml`, `market.toml` skeleton, `npcs.toml`, `story.toml` | `shops.rcon` | M | — |
| **GD-A1** tick spine + ledger | `world/day.js` (`TtlDay`), `world/away.js` (`TtlAway`), `world/commands.js` (`/ttl day`, `/ttl away`); +line `nations.js` (weekly bill → note) | `away.toml`, `events.toml` `world_day`, `story.toml [[away.line]]` | `away.rcon` (§2.7) | M | director |
| **GD-A2** return report | `world/report.js` (login hook, chat block, menu, claim) | `story.toml` sage lines, clip key `report` | `report.rcon`: 3 notes → `ttl report expect <bot> groups 3`; claim pays once; second claim "nothing to claim" | S | GD-A1 |

**Wave 2: the jester walks, markets live, names matter.** Exit: a named goblin is on a roster with a CP.

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| EP1b | `market/laplace.js` | as ECONOMY | `laplace.rcon` | M | EP0, EP1 |
| SO-I1 + SO-M4 | `intel/intel.js` (`TtlIntel.report`), `intel/commands.js`; +line `sidequests/places.js` | `shops.toml` service goods, `sidequests.toml` tokens | `intel.rcon`: buy → sink counted, report lists treasury band; second buy the same day refused | M | EP1 |
| EP2 | `market/market.js`, +lines `guild.js`, `merit.js`, `enemies.js`, `sinks.js` | `market.toml` | `market.rcon` | M | EP1, GD-A1 |
| SO-P1 + SO-I3 | `nations/treaties.js`, +lines `nations.js` (`ally_to` → `treaties[]`, migrated at load) | `nations.toml [treaty]` | `treaties.rcon`: offer, sign, break → renown cost and `oathbreaker`; a secret treaty is absent from `nation info` | M | — |
| **GD-B1** roster core | `subs/subs.js` (`TtlSub`: enlist, record, sheet, CP, stow/rouse, auto-stow, caps, queue, reconcile), `subs/menu.js` (roster screen), `subs/commands.js` (`/ttl sub ...`, ops `test`, `expect`) | `subs.toml`; `gen_data.py check_subs` | `subs.rcon`: summon `tensura:goblin`, `tensura edit owner … permanent set` + `name set` → `ttl sub expect <bot> count 1`, `cp 32 ±3`, 50 stow/rouse cycles → `entities 1`, cap → `slots`, rouse near a second bot → `foreign` | L | GD-V0 |
| **GD-B3a** formula | `battle/formula.js` (pure functions, no KubeJS globals), `tests/battle_formula.js`, `tests/test_battle_formula.py` (the §3.3 rows and the three examples as vectors) | `battle.toml [cp]` | offline: `tools/check.sh` | S | — |
| **GD-T1** Name Ledger | `subs/naming.js` (event or poll, slots veto, name rules, news, renown, sleep line) | `subs.toml [naming]`, `[names]`; `pack/config/tensura/entity/player_config.toml` `randomNames` | `naming.rcon`: reserved name refused, duplicate refused, renown +2 for `medium`, news logged, ledger `ttl.names` has the row | M | GD-B1, SO-E2 |

**Wave 3: roads build themselves, officers hold offices, fights have one set of numbers.** Exit: a squad obeys the baton; `ttl battle preview` matches the vectors.

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| EP3 | as ECONOMY | as ECONOMY | `road_charter.rcon` | L | EP2 |
| SO-S1 | `nations/offices.js`; +lines `nations.js`, `market/market.js`, `life/road_charter.js` | `nations.toml [[office]]` | `offices.rcon`: appoint roster #1 Steward → upkeep −10%; set it fallen → office empty + urgent note | M | GD-B1 |
| SO-W1 + SO-P4 + SO-W3 | `nations/war.js`, `pvp/pvp.js`, `pvp/commands.js` | `nations.toml [war]`, `pvp.toml` | `war.rcon`, `pvp.rcon` (as SOCIETY; the muster reads `TtlSub.forceOf`) | L | GD-B1, SO-P1 |
| CL1 | `settle/settle.js`, `settle/commands.js`, `startup_scripts/ttl/items.js` (`ttl:build_desk`), +line `nations.js` | `settle.toml` | `settle.rcon` | M | — |
| **GD-B2** live command layer | `subs/orders.js` (orders, squads, baton), `subs/stance.js` (modifiers for level, morale, stance), `subs/guard.js` (downed rule, owner PvP rule, domain rule), `startup_scripts/ttl/items.js` (`ttl:command_baton`) | `subs.toml [stance]`, `battle.toml [fate]` | `subs_orders.rcon`: each order → `ttl sub expect <bot> 1 behaviour 2` etc.; Wedge → attack attribute ×1.15; in Tempest's domain Aggressive → Protect. `subs_downed.rcon`: `damage` 999 → not dead, `st injured`, `until` 24 h; second bot's hit → no damage | M | GD-B1 |
| **GD-B3** battle engine | `battle/battle.js` (`TtlBattle`: forces, sample cache, preview, resolve, fate, log), `battle/commands.js` | `battle.toml [resolve]`, `[[force]]` | `battle.rcon`: `ttl battle test seed 0.31 0.5` → preview `53`, resolve → win, 1 injured, camp `stock −3`; same id again → same result; `force orc_lord` refused; unpaid supplies → `42` | M | GD-B1, GD-B3a |
| **GD-T7a** ratings | `battle/might.js` (letters, Might) | `battle.toml [might]` | `might.rcon`: roster of known CP → Might and class | S | GD-B3 |
| **GD-T13a** requests core, guild and city sources (§4b.2) | `quests/requests.js` (`TtlReq`: sources, the `requests` step, take, progress, complete, caps, coin cap, survey rows), `quests/commands.js` (`/ttl req …`, ops `roll`, `expect`); +lines `economy/guild.js` (source adapter), `market/market.js` (orders from wants, coffer pay, drive), `market/shop.js` ("Work for the city") | `requests.toml` (`[cadence]`, `[limits]`, `[city]`, `[[template]]`); `away.toml [groups] request`; `story.toml [[away.line]]`; `gen_data.py check_requests` | `requests.rcon`: `ttl req roll` → `expect board city blumund daily 2`; bot takes a `supply`, hands in → coffer −, `ttl econ expect <bot> faucet 0`, P +1; third city order the same day unpaid; `ttl market set blumund coffer 0` → take refused; dropped row not takeable again; guild rows listed and `ttl guild expect` unchanged; drive: two bots deliver → pool split, share capped at 25%. Restart pair `requests_a/_b.rcon` | M | EP2, GD-A1 |

**Wave 4: things move along the roads, the horn sounds.** Exit: a horn fight goes live when the bot arrives and auto when it does not, with the predicted odds.

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| EP4 | `market/caravan.js` | as ECONOMY | `caravans.rcon` | M | EP3 |
| SO-S2 | `subs/expedition.js` (board, dispatch, timers, results into the ledger) | `expedition.toml [[job]]` (scout, hunt, trade_run, envoy, escort, gather, patrol) | `expeditions.rcon`: preview %, dispatch charges supplies, `ttl day timer finish` → note + purse; the same job again within 24 h pays 50%; dangerous job at loyalty 20 refused | M | GD-B3, GD-A1 |
| SO-M1 + SO-P2 | `nations/envoy.js`, `nations/recognition.js` | `nations.toml [recognition]` | `envoys.rcon` | M | SO-S1 |
| CL2 | `settle/site.js`, `tools/civic_bom.py`, `blueprints/civic/*.py` | `settle.toml [[template]]` | `construction.rcon` | L | CL1 |
| **GD-B4** hybrid | `battle/hybrid.js` (mode choice, horn, garrison rouse, reserve, conversion on logout) | `battle.toml [hybrid]` | `battle_hybrid.rcon`: horn with the bot 200 blocks away → after 180 s auto, logged `mode auto`; bot teleported in → `mode live`, 6 garrison entities; `ttlbot remove` mid-fight → `mode convert`, `p` computed from `hpNow` | M | GD-B2, GD-B3 |
| **GD-B5** calibration | `tools/calibrate_cp.py`, `/ttl battle spar` | `battle.toml` knobs updated from the receipt | `spar.rcon` (one 3-fight matchup completes and logs); receipt `cp_calibration.json` with error ≤ 8 points | M | GD-B3 |
| **GD-T2** Tribes | `tribes/tribes.js`, `tribes/commands.js`, +line `story/cast.js` (chief click); sites by `ttl-forge` (receipts `tribe_*.json`) | `tribes.toml`, `npcs.toml` chiefs, `story.toml` lines | `tribes.rcon`: gift → attitude +; at 50 with housing → sworn; `ttl events fire world_day` ×7 → 1 petitioner entity; name it → roster; unfed 14 days → left | M | GD-T1, CL1 |
| **GD-T3** Riders | `subs/pair.js` | `subs.toml [pair]` | `riders.rcon`: pair → one unit, CP = the formula, awake slots 1; expedition time ×0.75 | S | GD-B1 |
| **GD-T4** Dojo | `subs/dojo.js` (training post, instructor, spar, promotion flag) | `settle.toml` `training_yard`, `subs.toml [training]` | `dojo.rcon`: 2 trainees, `world_day` → +6 xp each; with an instructor +9; spar → context safe, loser injured 1 h, calib row | M | GD-B2, CL1 |
| **GD-T13b** standing orders (§4b.2) | `subs/standing.js` (set, clear, the daily pick, timers, results); +lines `subs/expedition.js` (job kind `request`), `subs/menu.js` | `requests.toml [delegate]`, `expedition.toml [[job]] request`, `battle.toml [[force]] req_cull_f..c` | `standing.rcon`: `ttl sub standing 1 city blumund` → `ttl events fire world_day` → `ttl day timer finish` → ledger `exped` key `req:city`, purse at 50%, no guild points; fourth run in one away period refused; empty coffer → no run; a Fuze contract → "not delegable"; loyalty 20 → stops | S | SO-S2, GD-T13a |

**Wave 5: politics with teeth, towns that work.** Exit: a settlement feeds its workers, ships a contract while its owner is "away" and reports it.

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| EP6 | `market/market.js` (nation market) | `market.toml [nation_market]` | `nation_market.rcon` | S | EP2, CL2 |
| EP5 | `market/politics.js`, `market/lightman.js` | `market.toml [politics.*]` | `politics_market.rcon` | M | EP2 |
| SO-P3 | `arena/council.js` | `world.toml [council]` | `council.rcon`: motion, 2 votes, `ttl day timer finish` → result applied | M | SO-P1, SO-M1 |
| SO-M3 | `nations/objectives.js` | `nations.toml [[objective]]` | `objectives.rcon` | M | EP2 |
| CL3 | `settle/workers.js` | `settle.toml [[job]]`, `[[recipe]]`, `[upkeep]` | `workers.rcon` (+ a roster worker: post set, `world_day` → output, away factor 0.5 → half) | L | CL1, GD-B1 |
| SO-E3 + **GD-T11** Feasts | `events/feast.js` (feast, rites, honours; festival mode with a tournament) | `settle.toml [feast]`, `subs.toml [[honour]]` | `feast.rcon`: Granary −meals, treasury −2 gold, loyalty +8 once, rite lifts the cap. `festival.rcon` as SOCIETY | M | CL3, GD-T4 |
| **GD-T5** Thought Link | `subs/link.js`; +lines `world/away.js`, `subs/menu.js` | `away.toml [link]` | in `report.rcon`: without an Envoy an alert outside the claims is stored unread; with one it arrives live; recall returns at 25% | S | SO-S1, SO-S2 |
| **GD-T6** Forest Mandate | `world/mandate.js`, `world/commands.js`; shrine NPC | `mandate.toml`, `npcs.toml` `dryad_warden` | `mandate.rcon`: `world_day` → threat +1; a won patrol −6; set 80 → `monster_wave` active; ward granted, 0 patrols in a week → lapsed | M | SO-S2 |
| **GD-T8** Craftsmen | `settle/specialists.js` | `settle.toml [[specialist]]` | `specialists.rcon`: hire → treasury −15 gold, timer → dwarf entity in the box, smithy output ×1.5; 2 unpaid weeks → gone | M | CL3 |
| **GD-T9** Signature + contracts | `settle/signature.js`, `market/contracts.js` | `settle.toml [signature]`, `market.toml [contract]` | `contracts.rcon`: sign, `world_day` ×7 with stock → coffer pays, reliability +5; empty Warehouse twice → void + fee | M | CL3, EP2 |
| **GD-T12a** Notice ledger and passive rules (§4b.1) | `notice/notice.js` (`TtlNotice`: score, heat, tiers with `fall_days`, stances, `rule`, `mood`, the `notice` step), `notice/commands.js` (`/ttl notice`, ops `test`, `expect`); +lines `battle/might.js`, `nations/treaties.js`, `nations/war.js`, `intel/intel.js`, `world/rumours.js`, `market/politics.js`, `market/contracts.js`, `rep/rep.js`, `discord/gazette.js`, `world/report.js` | `notice.toml` (`[score]`, `[tiers]`, `[limits]`, `[[watcher]]`, `[[heat]]`, `[[rule]]`); `away.toml [groups] notice`; `story.toml` lines; `gen_data.py check_notice` | `notice.rcon`: `ttl notice test <nation> class hazard` → `expect tier 2`; `heat oathbreaker` → score +10 and west one step colder; `world_day` ×3 under the band → the tier falls on the third run only; blumund Friendly → `expect stance west warm` → `rule tariff_step -1`; tier 4 cold + dark heat → embargo at Blumund, Dwargon still open; intel price ×0.5; a nation 5 days old held at tier 1; ledger `notice` 1. Restart pair `notice_a/_b.rcon` | M | GD-T7a, SO-P1, SO-P2, SO-I1, EP5 |
| **GD-T13c** nation duties (§4b.2) | `nations/duties.js` (triggers, pick by urgency, service, stipend, titles); +lines `settle/workers.js`, `settle/site.js`, `nations/objectives.js`, `nations/commands.js` | `requests.toml [nation]`, `[[duty]]` | `duties.rcon`: empty Granary → duty `feed` listed; bot delivers → done, service +2, stipend moved from the treasury with the faucet counter unchanged; fourth duty the same day not listed; a member unseen for 8 days does not count; stipend above 20% of the treasury refused | S | GD-T13a, CL3, SO-M3 |

**Wave 6: cities defend themselves; the world takes notice.**

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| CL4 | `settle/defence.js` (raids as `[[force]]` through GD-B4, infra damage, sites) | `settle.toml [raid]`, `[[site]]` | `settle_war.rcon` | M | CL1, GD-B4 |
| SO-W2 + SO-W4 | `nations/banners.js`; +line `events/calamity.js` | `nations.toml [banner]` | `banners.rcon`: banner held by a garrison record, enemy bot enters 48 blocks → garrison roused; points per tick | M | SO-W1, GD-B4 |
| SO-I4 | `intel/covert.js` (only after the owner's go, ECONOMY §9 #9) | `nations.toml [covert]` | `covert.rcon` | M | SO-S1, SO-P1 |
| **GD-T7b** World's Notice | `world/notice.js` | `battle.toml [might.notice]` | in `might.rcon`: class change → news line; Calamity → Church band shift, challenger event registered | S | GD-T7a, CL4 |
| **GD-T10** Magicule Geography | `settle/density.js`; survey receipt | `settle.toml [density]` | `density.rcon`: `ttl settle test density rich` → Apothecary ×1.25, raid weight ×1.25; survey charges 5 silver | S | CL3 |
| **GD-T12b** watchers act (§4b.1) | `notice/events.js` (director events `notice_envoy`, `notice_challenge`; envoy NPC, the answer menu, queue and cooldown; tribute; the credit and feast levers), `notice/pacts.js`; +lines `settle/defence.js` (`raid_weight`), `events/feast.js` (envoy as guest), `nations/envoy.js`, `settle/specialists.js`, `arena/council.js`, `quests/requests.js` (survey rows, public duties) | `notice.toml [[envoy]]`, `[tribute]`, `[[pact]]`; `battle.toml [[force]]` `guild_challengers_t3..t5`, `falmuth_patrol`, `temple_sortie`, `majin_envoy`; `enemies.toml` archetype `temple_knight`; `npcs.toml` kinds `notice_envoy_<watcher>`; `events.toml`; `story.toml` | `notice_events.rcon`: tier 3, west cold → `ttl events fire notice_envoy` → event `tribute` open; `ttl notice answer pay` → treasury −, Marris coffer +, heat −4; `refuse` → `falmuth_patrol` queued and, with the bot removed, not started; tier 1 → fire refused "beneath notice"; a second event inside 3 days queued; `ttl notice credit` halves a `calamity_kill`; a pact with dwargon → specialist fee halved; treasury at 2 gold → no tribute | M | GD-T12a, GD-T7b, CL4, GD-B4, SO-M1, GD-T11, GD-T13a |

**Wave 7: depth and proof.**

| Pkg | Files | Data | Test | Eff | Deps |
| --- | --- | --- | --- | --- | --- |
| CL5 | `settle/studies.js` | `settle.toml [[study]]` | `studies.rcon` | M | CL3, EP3 |
| **GD-Q1** soak and audit | `ops/audit.js` (`/ttl audit subs\|entities\|econ\|keys\|errors`), `tests/ingame/soak_week.rcon` | — | 10 bots, 2 nations, 12 subordinates; `world_day` ×7 with expeditions, a horn fight, a feast, a contract → `ttl audit` all "ok", sinks ≥ 80% of faucets, awake entities ≤ caps, every stored `ttl.*` NBT string at most the TtlStore chunk limit (60,000 bytes of modified UTF-8: Minecraft saves a string over 65,535 bytes as empty, so long JSON is chunked by `store.js`; a logical value over 1 MB is a growth warning), zero `[ttl]` errors and zero "Failed to write NBT String" in the log | M | all |
| GD-B5 rerun | — | knobs | receipt refreshed | S | — |

**Alongside (any time after its engine):**

| Pkg | Files | Test | Eff |
| --- | --- | --- | --- |
| EP7 | data rows per market | `shops.rcon` per market | S each |
| EP8 + **GD-DOC** | `guide.toml` sets `trade` and `rule` (Roster, Orders, Odds, Posts, the Report, Tribes, the Mandate); side chapter 25 "Trade and Roads"; side chapter 26 "Command and Stewardship" (name a subordinate, set a post, win a spar, read a report, hold a feast, swear a tribe; rewards coins and food only); `docs/dev/data-schema.md`; `tools/gen_ttl_commands.py` | `python tools/quest_graph.py --check` | S |
| **GD-T13d** request book (§4b.2; after GD-T13a) | `design/quests/chapter_27_side_requests.toml` (7 quests and 3 cards, generated by `tools/gen_quests.py`); `guide.toml` set `rule` pages "Requests", "Standing orders", "The World's Notice"; `tests/test_gen_quests.py` id-stability case for chapter 27 | `python tools/quest_graph.py --check`; in `requests.rcon`: a paid city order sets `ttl.quest.req.city_day`, the quest's claim removes it, the next `world_day` sets it again | S |

Count: 27 existing packages (EP0-EP8 with EP1b, CL1-CL5, 12 SOCIETY bundles) + 21 new rows (GD-V0, A1, A2, B1, B2, B3a,
B3, B4, B5, T1-T10 with T7 in two halves, Q1) = **48 packages in 8 waves and one alongside lane**. GD-T11 and GD-DOC
ride on the existing rows SO-E3 and EP8.

Additions 25/11 (§4b): + 6 rows (GD-T12a in Wave 5, GD-T12b in Wave 6, GD-T13a in Wave 3, GD-T13b in Wave 4, GD-T13c in
Wave 5, GD-T13d alongside) = **54 packages**. No wave is added and no existing row moves.

### 5.4 Test strategy ("no bugs")

| Tier | What | When |
| --- | --- | --- |
| 1. Data | `gen_data.py` checks for every new TOML (`check_subs`, `check_battle`, `check_tribes`, `check_mandate`, `check_away`): ids exist in `design/dumps/registry.json`, anchors exist, numbers in range | every commit (`tools/check.sh`) |
| 2. Formula | `tests/battle_formula.js` + `tests/test_battle_formula.py`: the §3.3 table and the examples of §3.5-3.6 as golden vectors; properties: `p(A,B) + p(B,A) = 1`, CP rises with hp, atk, armour, EP, level and loyalty, losses never exceed the hp pool | every commit |
| 3. Package | One `.rcon` per package (§5.3), bots only, test hooks instead of waiting (`ttl day timer finish`, `ttl away test offline`, `ttl battle test seed`) | per package |
| 4. Restart | Each stateful package has a `<name>_a.rcon` / `<name>_b.rcon` pair run around `tools/local.sh` restart: stowed NBT, timers, ledger and battle log survive | per wave |
| 5. Wave gate | `tools/local.sh verify` + `ttl audit` + `soak_week.rcon` (from Wave 4 on, grown each wave) | end of each wave |
| 6. Calibration | GD-B5 receipt within tolerance | Waves 4 and 7, and after a Tensura update |
| 7. Review pass | A second agent reads the wave's diff against this file and the anti-exploit tables (§2.3, §3.7): each row must point at a passing test line | end of each wave |

### 5.5 Data-schema rows to add

| Key | Kind | Owner |
| --- | --- | --- |
| `ttl.day`, `ttl.day.timers` | server JSON (last day index, step results; timers) | world/day.js |
| `ttl.away` | server JSON per soul (§2.4) | world/away.js |
| `ttl.subs` | server JSON per owner (§3.1) | subs/subs.js |
| `ttl.subs.queue`, `ttl.subs.seq` | server JSON, int | subs/subs.js |
| `ttl.names` | server JSON | subs/naming.js |
| `ttl.battle.samples`, `ttl.battle.log`, `ttl.battle.calib`, `ttl.battle.salt` | server JSON / ring / string | battle/battle.js |
| `ttl.tribes`, `ttl.mandate`, `ttl.contracts` | server JSON | tribes, mandate, contracts |
| `ttl.exped` | server JSON per nation (open jobs) | subs/expedition.js |
| tags `ttl.sub`, `ttl.sub.o.<uuid>`, `ttl.sid.<id>`, `ttl.sq.a\|b`, `ttl.tribe.<id>`, `ttl.petitioner`, `ttl.specialist` | entity tags | subs, tribes, settle |
| attribute modifiers `ttl:sub_level`, `ttl:sub_morale`, `ttl:sub_stance`, `ttl:rider` | entity | subs/stance.js |
| scoreboard `ttl.might` | mirror on members | battle/might.js |
| stages `ttl.quest.side.rule.*` | chapter 26 | gen_quests |
| items `ttl:command_baton` | KubeJS item | startup_scripts |
| `ttl.notice` (added 25/11) | server JSON per nation (§4b.1) | notice/notice.js |
| `ttl.req.board`, `ttl.req.orders` (added 25/11) | server JSON (§4b.2) | quests/requests.js, subs/standing.js |
| `ttl.req` (added 25/11) | player persistentData JSON (§4b.2) | quests/requests.js |
| nation record fields `svc`, `stipend` (added 25/11) | in `ttl.nations` | nations/duties.js |
| stages `ttl.quest.req.*` (added 25/11) | chapter 27; set by `TtlReq`, removed by the quest's reward | quests/requests.js, gen_quests |
| ledger kinds `notice`, `request` (added 25/11) | `away.toml [groups]` | world/away.js |
| tags `ttl.notice.envoy`, `ttl.notice.<nationKey>` (added 25/11) | entity tags on envoys and challenger forces | notice/events.js |

---

## 6. Open decisions (only what is not decided yet)

> **Decided 24/11/2026 by Yasuke:** all of G1–G13 as recommended below ("go ahead and build them"). Implementation starts with Wave 0.

| # | Question | Recommendation |
| --- | --- | --- |
| G1 | In **live** Minecraft combat, do named subordinates die? ECONOMY §9 #12 covers expeditions only | Use the same fate table everywhere: downed → injured; a 20% death chance only in dangerous contexts (war hours, bosses, calamities, jobs marked dangerous) |
| G2 | Can a fallen subordinate be brought back (INSPIRATION X13; canon revival is later-era **(memory)**)? | Yes, behind a knob: a rite at a Shrine within 72 h, 10 gold and −2 levels; after that it is gone |
| G3 | Name slots: 3 for a solo soul up to 13 (rank and renown), over-cap naming vetoed | As designed; tune from the first weeks |
| G4 | Offline window: full output for 3 days, half until day 7, then dormant; ×0.8 without a Steward | As designed |
| G5 | War hours with no defender online: may banner garrisons fight in auto, or is the banner frozen? | Garrisons defend in auto with home ground +15%; a nation with nobody online in a war-hour window can lose at most one banner tick per day |
| G6 | Block canon cast names for subordinates and replace Tensura's random-name list (it contains Benimaru, Shion, Rimuru…) | Yes (rule R1) |
| G7 | Opt-in Discord pings to linked members for urgent alerts (horn, war declared, expedition back). ER8 allows notifications | Yes, opt-in with `/ttl notify`, notifications only |
| G8 | May a named subordinate be the champion in a champion duel (SO-W3), and may nations spar each other's squads? | Yes, in the arena and the dojo only |
| G9 | Tensura gamerule `npcWorking` (named humanoids visibly farm, chop and fish). Output stays abstract either way | On only if the Wave 0 probe shows no block changes outside registered buildings with `npcGrief false`; else off |
| G10 | Dwarven specialists: exclude Battlewill Trainer and Magic Trainer (skills for coins) | Exclude (ER1) |
| G11 | Publish a nation's Might **class** when it changes; exact numbers stay intel | Yes, class only |
| G12 | A stowed retinue travels with its owner and can be roused anywhere allowed by §3.1, or only at home and waystations? | Anywhere, with the listed limits (4 awake, not near non-allied players, not in foreign claims) |
| G13 | Daemons and spirits as roster kinds | Denied until a later-era milestone |

### Additions 25/11, §4b (decided)

> **Decided 25/11/2026 by Yasuke:** all of G14–G22 as recommended below ("accept them").

Not decided yet. G1-G13 above are untouched.

| # | Question | Recommendation |
| --- | --- | --- |
| G14 | Is a nation's Notice **tier** public (a `#world-news` line on change, a list in the gazette), like the Might class of G11? | Yes, the tier name only; the score parts, heat and stances stay intel (SO-I1) |
| G15 | May an NPC power ask a player nation for **tribute** (Falmuth; tier 3+ and a cold `west` only; at most 5% of the treasury a week for 4 weeks, into the Marris coffer; refusing brings one live border raid under CL4's rules)? | Yes, with the knob `[tribute] enabled`; never under a treasury of 2 gold, never offline, never for a nation younger than 14 days |
| G16 | A **western embargo** for a cold tier 4+ nation: refused at Blumund and Marris for 7 days after each dark deed | Yes; Dwargon and the nation's own markets always stay open (NG6) |
| G17 | Tier 5 (Disaster-rated: council summons, a Church champion's duel) in this era? | Off: `max_tier = 4` until the milestones `first_demon_lord` and `first_true_hero` are reached |
| G18 | **Survey jobs**: the guild pays other souls to visit a point just outside a watched nation's claims, and the nation is told | Yes: visit only, 48-96 blocks outside the claims, no PvP permission, coffer-paid |
| G19 | One daily boundary: move the built guild board roll from 00:00 UTC to `world_day` (06:00 UTC) so every board rolls together | Yes; a one-line change of the day key in `guild.js`, the weekly roll stays Monday |
| G20 | The weekly coin cap from requests (15 gold per soul): hard stop or soft? And delegated guild requests: paid from the board's market coffer at 50%, no guild points for the owner? | Soft cap (above it reputation and points only); coffer-paid at 50% without points, as designed |
| G21 | Use **Quests Additions** for the request book if a NeoForge 1.21.1 build is added? | Only for a calendar reset on repeatables or a missing reward type, after reading the jar; T13 ships without it |
| G22 | Do solo souls (no nation) have a Notice, and may the owner pay members a treasury **stipend** for duties? | No Notice for solo souls at launch (their reputation and guild rank already speak for them); stipend yes, default 0, at most 20% of the treasury a week |

---

## Sources

- **Jar [jar]** (read as data in `C:\ttl\own-world\server\mods\tensura-neoforge-2.0.1.5.jar` and
  `C:\ttl\own-world\server\config\tensura\entity\{entity_config,player_config}.toml`): `entity/template/subclass/ISubordinate`,
  `IFollower`, `INameEvolution`, `util/SubordinateHelper`, `entity/template/TensuraTamableEntity`, `TensuraMountEntity`,
  `storage/TensuraStorages`, `storage/ep/IExistence`, `ExistenceStorage`, `storage/chunk/IChunk`,
  `event/TensuraEntityEvents`, `network/c2s/RequestNamingMenuPacket$NamingType`, `command/edit/OwnerCommand`,
  `entity/monster/{Goblin,Orc,Lizardman,Direwolf,OrcLord,KnightSpider}Entity`, `entity/human/{FalmuthKnight,Dwarf}Entity`,
  `data/tensura/tags/entity_type/can_be_named.json`, `data/tensura/entity_existence/*.json`,
  `data/*/biome_magicule/*.json`, `assets/tensura/lang/en_us.json`.
- **Repo [code]**: `CLAUDE.md`, `world/build/{HANDOFF_2026-11-24,ECONOMY_POLITICS_DESIGN,SOCIETY_RESEARCH,COLONY_LITE,
  GUILD_DESIGN,MODS_RESEARCH,REVIEW,INSPIRATION}.md`, `design/architecture/world-state.md` §6.5,
  `design/manas-integration.md`, `design/data/{necro,nations,enemies,events,anchors,sidequests}.toml`,
  `pack/kubejs/server_scripts/ttl/{necro/legion,sidequests/companions,nations/nations,events/director,economy/sinks,
  world/enemies,arena/arenas,life/join}.js`, `tools/{test_lib,test_fast}.sh`, `tests/ingame/necro_legion.rcon`.
- **Canon [src]**: [Wikipedia, season 1 episode list](https://en.wikipedia.org/wiki/That_Time_I_Got_Reincarnated_as_a_Slime_season_1)
  (fetched 24/11/2026: ep. 2-5, 9-12, 15-17 as cited); the pages cited in `INSPIRATION.md` §1 for N1-N13 (Looper, ANN,
  Wikipedia character and volume lists) and in `SOCIETY_RESEARCH.md` for C1-C15.
- **Additions 25/11 (§4b)**: `AKASHIC_RECORDS_REVIEW.md` §4 (ideas A1 and A2 only); the same Wikipedia season 1 page, fetched
  again 25/11/2026 for ep. 5, 16, 17, 19 and 22; `design/architecture/world-state.md` §6.8 (radiant quests);
  `design/quests.md` (repeatables, the stage-removal pattern); `design/data/{economy,factions,away,nations,world}.toml`;
  `pack/kubejs/server_scripts/ttl/{economy/guild,world/day,world/away,world/report,rep/rep,discord/news}.js`. Not checked
  (memory): Fuze's visit to the town, Blumund's pact, the Church's doctrine on monsters, Temple Knights and Crusaders.
- **Not checked (memory)**: goblins riding wolves, Thought Communication in the orc war, the Free Guild's danger class
  names, Shuna's silk, banquets, the Sealed Cave's herbs and ore, N4, N11, canon revival. tensura.fandom.com refused
  fetches in every research pass.
