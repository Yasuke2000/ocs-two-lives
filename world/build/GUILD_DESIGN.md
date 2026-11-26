# Free Guild design: ranks, registration, boards and the field requests

Design only (no code changed), 24/11/2026, for Yasuke. Scope: the owner's four asks of 24/11 ("add the sidequests and
stuff", physical quest boards, a register-as-adventurer quest that opens the side quests, "only see what you need to see",
"look up how guild systems work, with the rankings") on top of what the pack already has. Nothing here is a parallel system:
it extends `economy/guild.js` (ranks, bounty board, interim desks), `sidequests/*` (escort/deliver/travel/fetch/cull,
places, discovery stages), the four side chapters 20-23 and the 40 adventure sites now standing in the R2 world.

Timeframe stays "just after the Kijin naming" (anime S1 ep. 10). Everything marked **(verify)** could not be checked
offline; everything marked **(our interpretation)** is ours, not canon.

---

## 0. What exists today (read before the design)

| Piece | Where | What it already does |
| --- | --- | --- |
| Guild ranks | `design/data/economy.toml [[rank]]`, `economy/guild.js rankIndexForPoints/sync` | F Rookie 0 · E Novice 10 · D Adventurer 30 · C Veteran 70 · B Elite 140 · A Champion 250 · S Free Guild Legend 400 lifetime bounty points. Exactly one stage `ttl.guild.<rank letter>` at a time (`sync()` removes the others), scoreboard `ttl.bounty`. Rank-ups from B are posted to Discord |
| Bounty board | `economy.toml [guild] [[bounty]]`, `guild.js board/draw/ensure` | 3 daily + 2 weekly desk bounties and 2 weekly Fuze contracts (rank B+), kinds kill/deliver/visit, `min_rank` per bounty, 3 accepted at once, once per period. `/ttl guild board|take|turnin|abandon|status` |
| Interim desks | `guild.js BlockEvents.rightClicked`, `ttl.guild.desks`, `/ttl guild desk add x y z` | A registered block prints the board and the player's status in chat when right-clicked (Life 2 only). This is the seed of the physical boards |
| Guild NPCs | `design/data/npcs.toml`, `economy/guild_npcs.js`, presets `ttl_guild_fuze/receptionist` | Fuze on the Blumund mezzanine (build offset 107,11,61), two receptionists at the counter (103,5,68 and 103,5,76), Kabal/Elen/Gido in the hall, Yuuki in the Englassia HQ hall (118,5,82). Dialog buttons run the player's own `/ttl guild ...` |
| Side-quest mechanics | `sidequests/side.js` (`TtlSide`), `places.js`, `design/data/sidequests.toml` | Jobs by id with `giver` place, `requires` (stages), `repeat_hours`; success sets `ttl.quest.side.<id>`; a `discover = true` place sets `ttl.quest.side.seen.<place>` within 32 blocks; `/ttl sidequest offers|take|status|turnin|abandon`; public API `TtlSide.start/listen/active` |
| Side chapters | `design/quests/chapter_20..23_side_*.toml` | 64 FTB quests: 20 The Notice Board (Blumund/Englassia guild), 21 Odd Jobs of Jura (Tempest's village jobs), 22 The Dwarven Road, 23 Roads of the West. "Job:" checkmark → command reward `ttl sidequest start {p} <id>` → stage task. Registration today = walking into the Blumund hall (`seen.blumund_guild`); the F/E/D labels are names only, nothing reads `ttl.guild.*` |
| Generator | `tools/gen_quests.py`, `design/quests.md` | Supports `deps` (cross-chapter), `min_deps`, `optional`, `repeatable`/`cooldown`, `hide_until_deps_complete` (quest or chapter), `invisible` + `invisible_until_tasks` only through `path`, stage rewards only on `ttl.story.*`/`ttl.quest.*`, command rewards |
| Adventure sites | `world/build/LOCATIONS.md`, `world/build/receipts/adv_*.json`, `C:\ttl\r2-handover\04-avonturen\avonturen-briefs.tsv` | 40 built sites: 32 placed overnight (each receipt has `entrance_xyz`, `lectern_book_xyz`, 0-4 `junction_signs` on the road, `rumor`, `rumor_speaker`, `clue`) and 8 that were already in the base world (no receipt; XYZ in LOCATIONS.md). All 40 briefs are non-combat "quiet investigation" sites with a public reward crate and a safe exit |
| Radiant quests | `design/architecture/world-state.md` §6.8 | Decided design for generated repeatable quests on boards (`quests/radiant.js`, `radiant.toml`); **not built** (no `radiant.js` exists). The boards below are built so that radiant can plug into them later (same `[[board]]` rows) |

Gaps found while reading: `docs/dev/data-schema.md` has no rows for `ttl.guild`, `ttl.guild.board`, `ttl.guild.desks`,
the stages `ttl.guild.<r>`, `ttl.side` or `ttl.quest.side.*`; add them in step 1 of the plan. `design/data/anchors.toml`
on `r2-world` still has Lerfing-era positions for some places (Marris -1800,-1650 vs the live -2116,-1498; Lubelius
-3600,-1300 vs -3736,-790): the generator's `${anchor:...}` tokens and `location` tasks must be regenerated from the anchors
of the branch that matches the live world (`own-world-switch` moved them, HANDOFF 23/11). Do not mix the two.

---

## 1. Research

### 1.1 The Free Guild in Tensura (canon)

Source quality: tensura.fandom.com answered HTTP 402 to every direct fetch (as warned), so the fandom facts below come
from search extracts of its pages, the project's own earlier research (`design/lore/englassia.md`, `blumund.md`,
`design/quests.md` "Tensura references"), Wikipedia, the official ten-sura.com episode pages and one fan blog. Light-novel
page references could not be fetched this session.

| Fact | Source |
| --- | --- |
| The Free Guild (自由組合) is an adventurers' organisation outside any one country's system; its headquarters are in Englassia's capital, and branches sit in the kingdoms (Blumund's branch under Guild Master **Fuze**, who is also assistant supervisor of Blumund's intelligence department). Guild members of one country cannot apply to another country's guild | search extract of https://tensura.fandom.com/wiki/Free_Guild ; https://en.wikipedia.org/wiki/List_of_That_Time_I_Got_Reincarnated_as_a_Slime_characters ("Guild Master of the Free Guild in ... Blumund Kingdom"); `design/lore/blumund.md` |
| **Yuuki Kagurazaka** is the Grandmaster, met in Ingrassia/Englassia in S1 ep. 20 "Yuuki Kagurazaka"; the Freedom Academy and Shizu's class are there | https://en.wikipedia.org/wiki/That_Time_I_Got_Reincarnated_as_a_Slime_season_1 (ep. 20); Wikipedia characters list ("grandmaster of the Freedom Academy") |
| Registration gives a guild ID / adventurer card recording name, age, country, profession and guild rank, backed by a magical database; **F is the default rank of every new member** ("less an indicator of strength ... until their true rank can be assigned"); D is the minimum for field missions; B is "the highest rank most adventurers will ever achieve"; A "the height of human strength" | search extract of https://tensura.fandom.com/wiki/Free_Guild |
| Branches test up to rank B; B+ and above are examined at headquarters only | `design/lore/englassia.md` citing https://tensura.fandom.com/wiki/Free_Guild (18/11/2026) |
| Rank letters F to A with plus/minus steps (B+ is attested: Kabal's party is "B+", nicknamed the "Three Fools of Blumund" by Fuze; Wikipedia: "a trio of B rank adventurers") | search extract of https://tensura.fandom.com/wiki/Kaval%27s_Party ; Wikipedia characters list |
| Monster threat classes above the letters: **Rank A = Hazard** (can destroy a city or region; covers A- and A+), **Special A = Calamity** (can topple a country; Ifrit, Orc Disaster), **S = Disaster** (Demon Lords), **Special S = Catastrophe** (True Dragons; Veldora is "Catastrophe-level"). Adventurer ranks are decided by proficiency, monster ranks by magicules; adventurers usually take monsters of their own rank, parties for harder ones | https://otakuen.com/blogs/article/the-tensei-shitara-slime-datta-ken-rank-system (fan blog) ; https://tensura.fandom.com/wiki/Rank (search extract) ; Wikipedia characters list (Veldora) |
| Kabal, Elen and Gido are Free Guild adventurers who met Rimuru in S1 ep. 6 "Shizu" while escorting Shizu; by ep. 10 they are back in Blumund, so they can stand in the hall at our timeframe | https://www.ten-sura.com/anime/tensura/story/no6 ; Wikipedia season 1 list |
| Rimuru himself is registered by Fuze only later (the trip to Englassia, S1 ep. 19-20). Not verified by a fetched page this session; the Wikipedia episode list only confirms Yuuki/Ingrassia at ep. 20 | anime, from memory — **(verify)** |
| Request types in the genre and in the pack's existing notes: subjugation (cull), gathering, escort, delivery/mail, investigation | `design/quests.md` "Isekai tropes used" (TV Tropes Adventure Guild page etc.), the existing `[[quest]]` kinds |

What canon does **not** give: a published promotion test, a failure penalty table, or a rank-per-request rule beyond
"take monsters of your own rank". Those parts below are ours.

A mod exists for this: **TenSura Guild** (CurseForge, NeoForge 1.21.1, ranks F-S, commission board, a Yuuki boss, its own
guild structure; https://www.curseforge.com/minecraft/mc-mods/tensura-guild). **Not recommended**: it duplicates
`guild.js`, adds a Yuuki boss fight (breaks the ep. 10 timeframe), spawns a structure, and would be exactly the parallel
system the owner does not want. Flagged, not added. No notice-board block mod is in the pack; none is needed (see §5).

### 1.2 What makes guild and board systems work in games

- **Rank gates what you can take, not what you can see — up to one step ahead.** Monster Hunter World ties Hunter Rank to
  the assigned (key) quests, shows optional quests with their star rating on the board, and relocks the rank at milestones
  with an "urgent"/rank-up hunt; once unlocked, any quest feeds the rank. The widely noted failure: the game never explains the
  gate, so players stall. https://rpgsite.net/feature/6697-monster-hunter-world-hunter-rank-guide-how-hunter-rank-works-and-what-it-means-to-you ,
  https://gamerant.com/monster-hunter-world-hunter-rank-increase/ . Rule for us: the board always says *why* a line is locked ("needs rank D").
- **Few, good one-offs; small, capped repeatables.** "Questioning the Quest Hub" (Game Developer, 2009): hubs give direction but
  crowd one spot and breed filler; quality over quantity, keep travel meaningful, turn the rest into events/achievements.
  https://www.gamedeveloper.com/design/questioning-the-quest-hub . Knighthood's bounty board shows 3-7 weekly picks, not the
  whole pool. https://knighthood.wiki.gg/wiki/Bounty_Board . Daily chores are the most criticised part of the genre
  ("Daily quests aren't fun, they're tedious", https://www.pcgamer.com/uk/daily-quests-arent-fun-theyre-tedious ). The pack
  already follows this (weekly caps, a rolled board of 5); the 40 adventure sites are the one-offs.
- **Visibility = relevance.** A board per place shows that place's requests; a book shows what you can start now plus the next
  locked step. Everything else is hidden. (Monster Hunter's hub, every MMO quest tracker; Game Developer article above.)
- **Rewards: coin + reputation + rank progress, never power.** Matches `design/manas-integration.md` §5(d): quests never grant
  skills, races or uniques.

---

## 2. Ranks and progression

### 2.1 The ladder (keep `economy.toml`, add two exams)

Keep the seven ranks and point thresholds as they are (F 0, E 10, D 30, C 70, B 140, A 250, S 400). Rename nothing: the
titles already read like canon's (Rookie, Novice, Adventurer, Veteran, Elite, Champion, Legend). Add the canon context in
the quest text, not in data: "rank A is what the guild calls Hazard-class work; above it the guild stops counting adventurers
and starts counting calamities." No plus/minus sub-ranks: the points already give a finer ladder, and FTB/stages would
double the stage count for nothing. (Optional display only: `/ttl guild status` may print "C+" when the player is past 60 % of
the way to the next rank. Cosmetic, no stage.)

Two ranks get a **gate besides points** (canon: branches test up to B, HQ examines above):

| Rank | Points | Extra requirement (new `requires` field on the `[[rank]]` row) | Where |
| --- | --- | --- | --- |
| B Elite | 140 | stage `ttl.quest.guild.exam_b` — Fuze's interview: one Fuze `lore = true` contract handed in to Fuze himself (`/ttl guild turnin fuze`, already exists) | Blumund mezzanine |
| A Champion | 250 | stage `ttl.quest.guild.exam_a` — the headquarters exam in Englassia (an FTB quest with three tasks: stand in the HQ hall, hand in a sealed dossier delivered from Blumund (deliver kind, 90 min), one C-rank-or-higher side job done) | Englassia HQ, Yuuki's hall |

`TtlGuild.rankIndexForPoints(points)` becomes `rankIndexFor(player, points)`: walk the ladder and stop at the first rank whose
`requires` stage the player lacks. `statusLines` then says "140 points reached: report to Fuze for the Elite interview".
`tools/gen_data.py` checks that `requires` is a `ttl.quest.*` stage (the only prefix a quest reward may set).

### 2.2 Where points come from (one ledger, three faucets)

`g.points` in `ttl.guild` stays the single truth. Three faucets, all through one new function
`TtlGuild.credit(server, player, points, reason)` (logs `[ttl] guild: <p> +n points (<reason>)`, re-runs the rank check and
`rankUp`):

1. **Bounties** (unchanged): `b.points` on completion.
2. **Side jobs**: a new optional `points` field on `[[quest]]` rows in `sidequests.toml` (default by kind: travel 1, fetch 1,
   cull 2, deliver 2, escort 3). `guild.js` registers `TtlSide.listen('guild', fn)` inside `ServerEvents.loaded` (both
   consts exist by then; at top level the load order of `economy/` before `sidequests/` would make `TtlSide` undefined) and
   credits on outcome `done`.
3. **FTB quests**: a command reward `ttl guild credit {p} <n> <reason>` (new op subcommand; "guild"/"credit" are not in
   `COMMAND_FORBIDDEN`). Used by the adventure-site quests (§6) and the capstones (A Regular of the Guild +10, Handyman of
   Jura +6, Friend of the Forges +6, The Long Roads +6).

Caps: the existing per-period rules for bounties, `repeat_hours` for jobs, one-off for sites. No new weekly cap is needed;
at these numbers rank C (70) is a few evenings, B needs the interview, A needs Englassia.

### 2.3 What each rank unlocks

| Rank | Board slots (existing `min_rank`) | Book (new) | Other |
| --- | --- | --- | --- |
| F | F bounties (herbs, slimes, iron/leather/ration orders, goblin village visit) | ch. 20 F jobs, ch. 24 F sites (the two nearest the rim), all travel quests | may hire the rookie swordsman |
| E | E bounties (direwolves, ants, bats, creepers, magic ore, dwarf road scout, dwarven-road bandits) | E jobs of ch. 20 and 22, E sites | may hire scout / dwarf axe-hand (`hire.min_rank` on `[[adventurer]]`, read by `companions.js` **(verify the field exists; it is documented as `[adventurer.hire]`)**) |
| D | D bounties (spiders, Treyni visit, lizardmen caverns, diamonds) | the escorts (grain cart, merchant, dwarf caravan), D sites | may hire the C-rank knight / hunter |
| C | C bounties (weekly spiders/caterpillars/blazes, magisteel, orc battlefield) | C sites (Damargania, Lubelius, Sarion, the Fulbrosia coast, Eurazania) | Fuze's board becomes visible (locked: "Elite only") |
| B | Fuze's contracts (existing `fuze_min_rank`) | B sites (Jistav, the Jia plateau) | Discord announce (existing) |
| A | — | A sites (Ice Continent, El Dorado, the Blind Quartz Adit) | title "Champion" in `ttl.titles` |
| S | — | — | title "Free Guild Legend"; nothing more (canon stops at A; S is the pack's own, flagged in text) |

Reputation and karma ties (existing systems, no new ones): bounties keep paying `rep` per faction; side jobs and site quests
get a `rep` line in their data (the faction of the board's region, 1-3 points) so guild work in Dwargon moves Dwargon rep.
Merit (`merit.js`) stays a builder's track; the one tie: the Builder title (`ttl.title.builder`) counts as 10 guild points once
("the guild values a soul that raises roads") — credit it from `checkBuilder`. Life 2 karma (`ttl.karma2.*`, `roads/roads.js`)
is **not** touched by guild work: it is the Oath ledger and the roads package owns it; if Yasuke wants "an honest adventurer
leans Order", that is one `TtlRoads` route per capstone, to be checked against the roads API first **(verify)**.

### 2.4 Failure

Canon gives no table; ours (small, no rank loss, like the pack already does): an abandoned or failed job frees the slot and
can be taken again at its giver (existing); a failed **escort** or a mail run out of time also costs the job's points once
(negative `credit`, never below the current rank's threshold, so nobody is demoted); three failures of the same job in a week
put it on the player's board as "the desk wants a word" (text only). No coin fines: coins are scarce by design.

---

## 3. Registration

**Where:** the Free Guild's Blumund branch only (the receptionists' counter, world about x -1459, z -624/-616; the hall's
`[[place]] blumund_guild` at build offset 97,5,68 = world about -1465, -624; y from `ttl.build.blumund.corner` at runtime).
Englassia HQ does not register newcomers (it examines rank A); Tempest, Dwargon and the camps have no registrar. The
canon fit **(our interpretation)**: Fuze's branch is the one that will later register a monster called Rimuru on its master's
authority; it is the branch that "asks no questions about where you came from" (chapter 20's text already says so). The
timeframe is untouched: the player is not Rimuru, and Rimuru's own registration is still in the future.

**Life 1:** none. The guild is Life 2 only (`TtlGuild.requireLife2`, and Life 1 chapters may not use Tensura content). Life 1
keeps its village deeds (chapter 0j). The Notice Board chapter group stays in "Second Life".

**The quest (`side_guild/register`, rewritten):**

1. Task 1 (`key = "hall"`): stage `ttl.quest.side.seen.blumund_guild` (walk into the hall; unchanged, so existing progress is
   kept).
2. Task 2 (`key = "card"`): stage `ttl.quest.guild.registered`. The player gets it by pressing **"Register"** on a receptionist
   (new dialog button → the player's own `/ttl guild register`) or the "Register" line of the hall's board (§5). The command:
   Life 2 only, within `take_radius` (24) of `blumund_guild`, once per soul; sets the stage, gives one **Free Guild Card**
   (`minecraft:paper` with `custom_data {ttl_guild_card: 1}`, name "Free Guild Card — <name>", lore "Rank F · Blumund branch";
   a souvenir, the truth is `ttl.guild`; re-issued on rank-up with the new rank line by `clear` + `give`), tells the player
   "Rank F. The board is yours", logs `[ttl] guild: <p> registered`.
3. Rewards: 5 bronze, 4 bread, 30 XP (as now) and the stage reward `ttl.quest.guild.registered` is **not** needed (the command
   set it); keep the quest's rewards item-only so the stage has one owner (the command).

Both tasks are stage tasks: they auto-submit through `TeamData.canStartTasks` even while the quest is the only visible one.

**What it opens:** every guild request in the book and on the boards. Concretely: `TtlGuild.take`, `TtlSide` jobs whose
`giver` is a guild place, and the board menus check `ttl.quest.guild.registered` (job rows get `requires =
["ttl.quest.guild.registered"]`, a field `side.js refusal()` already honours). Chapters 22 (Dwarven Road), 23 (Roads of the
West) and the new 24 (Field Requests) hang on `side_guild/register`. **Chapter 21 (Odd Jobs of Jura) stays open from
`reborn/tempest`**: those are Tempest's own village jobs (Rigurd's firewood, Gobta's spear), not guild work, and a reborn soul
lands on Jura's rim 1,600 blocks from Blumund; gating the first jobs behind that walk would strand new souls. If Yasuke wants
the strict reading ("registration opens *all* side quests"), it is one dependency (`side_jura/rim_camp` → `side_guild/register`)
and the rim camp's board becomes a guild outpost; recommended against.

**Team vs player:** FTB progress is per team, stages per player. A party member who never registered sees the chapter once
a teammate's registration completes the team quest, but every guild command and board still checks the member's own stage,
so they cannot take anything until they register too. The quest text says so ("every member signs their own card").

---

## 4. Visibility: "only see what you need to see"

### 4.1 What FTB Quests 2101.1.39 offers (verified against the jar in the local server's `mods/`)

`Quest` fields: `invisible` (+ `invisible_until_tasks`), `hide` (never shown), `hide_until_deps_complete`,
`hide_until_deps_visible`, `hide_details_until_startable`, `hide_text_until_complete`, `hide_lock_icon`,
`hide_dependency_lines`, `hide_dependent_lines`, `optional`, `min_required_dependencies`, `require_sequential_tasks`.
`Chapter` fields: `always_invisible`, `hide_quest_until_deps_complete`, `hide_quest_until_deps_visible`,
`hide_text_until_complete`, `require_sequential_tasks`, `progression_mode`. `Chapter.isVisible` /
`hasAnyVisibleChildren` exist: a chapter whose quests are all invisible should drop out of the chapter list
**(verify in game: open the book as a fresh Life 2 bot)**. Command: `/ftbquests open_book [<quest_object>]` sends
`OpenQuestBookMessage` to the executing player (so a board can open the book at a chapter or quest; run it as the player with
`TtlCmd.runAs`, not `execute as`, since the command is player-only **(verify)**).

`gen_quests.py` today exposes only `hide_until_deps_complete` (quest/chapter) and the `path` lane trick (`invisible` +
`invisible_until_tasks = 1`). Three fields are added to `QUEST_KEYS` and written through: `hide_until_deps_visible`,
`hide_details_until_startable`, and an explicit `invisible` (with optional `invisible_until_tasks`, default 1 when tasks
exist, so a stage-task "card" quest shows the moment its stage lands). `tests/test_gen_quests.py` `cls_has("Quest", ...)`
gets the three names so the jar check keeps them honest.

### 4.2 The three tiers

| Tier | Rule | FTB mechanics | Example |
| --- | --- | --- | --- |
| **Visible, startable** | you meet the rank and the prerequisite | normal | the F jobs after registration |
| **Shown locked** (one step ahead) | the next rank's jobs, and jobs whose place you have not discovered yet | `hide_details_until_startable = true` on the quest: icon and title show, text and tasks do not; the generator's "Needs: Rank E card" line stays visible since FTB keeps the title | an E job while you are F; "The Missing Rookie" before you reach the rim camp |
| **Hidden** | two or more ranks up, exams, Fuze's contracts below C, everything before registration, the other lane of a choice | `hide_until_deps_complete = true` on a dependency to the rank card two steps down (i.e. a D job depends on `rank_e`, so it is hidden at F, locked at E, open at D) | an A site while you are C |

The **rank cards** are five invisible quests in chapter 20: `rank_e` ... `rank_a`, each a stage task on `ttl.guild.<r>`,
`invisible = true` (shows once completed, as a small badge with the rank's canon line), 1 bronze reward, auto-claimed.
Every job and site depends on its rank card; that is the whole gating graph. Two consequences for `guild.js`:

- **Rank stages become cumulative.** `sync()` today keeps exactly one `ttl.guild.<r>`; a soul that jumps two ranks in one
  hand-in would never hold the intermediate stage and the card chain would break. New rule: hold every stage up to the current
  rank (`ttl.guild.f` ... `ttl.guild.d`), remove the ones above. Nothing outside `guild.js`/`commands.js` reads these stages
  (checked: no Easy NPC condition, no other script), so the only casualty is `guild.rcon`'s `expect stage` lines (`stage none`
  → `stage f`; add an `expect stage d` after the rank-up).
- Registration itself is a stage (`ttl.quest.guild.registered`), so `register` is the chapter's only visible quest before
  registration; every other chapter-20 quest depends on it with `hide_until_deps_complete`.

Repeatables (`can_repeat`) keep their visibility rule after the first completion: FTB shows a completed repeatable as
claimable again after `repeat_cooldown`; nothing to change.

### 4.3 Chapters

- 20 The Notice Board: visible from Life 2 as today (its `register` quest is the way in). All other quests hidden until
  registration, then tiered by rank card.
- 21 Odd Jobs of Jura: unchanged entry (`reborn/eyes_open`, `reborn/tempest`); add `hide_details_until_startable` to the
  job quests so a soul who has not reached the green sees titles only.
- 22 The Dwarven Road, 23 Roads of the West: their entry quests get an extra dependency on `side_guild/register` with
  `hide_until_deps_complete`; with every quest hidden the chapter tab should vanish until registration **(verify, §4.1)**.
  Fallback if FTB keeps an empty tab: set chapter `hide_quest_until_deps_complete` and live with a blank page (the Nether/End
  chapters of Life 1 already do this).
- 24 Field Requests (new, order 24, group life2): hidden the same way; inside it the region groups are tiered by rank card.
- Chapter text of 20 gets the "how the board reads" paragraph: locked icons are the next rank, nothing else is shown, the
  physical boards show the same list for the place you stand in.

### 4.4 In chat and on boards

The board menu (§5) prints only: lines you can act on now, plus locked lines of the next rank with the reason. `/ttl sidequest
offers` already lists the discover places near the player; extend it to filter by `requires`/rank so a rank-F soul in Dwargon
is not offered the D caravan (today it is offered and refused on take).

---

## 5. Physical quest boards

### 5.1 Interaction: a registered box, a chat menu, the book

No new block, no new mod. A **board** is a box of blocks (the framed panel in the Blumund hall is 7 x 3) registered in
`design/data/sidequests.toml [[board]]` with the same anchor vocabulary as `[[place]]` (`build` + offsets, `tempest`,
`dwargon`, `landmark`, `world` + anchors.toml name), resolved at runtime by `TtlSidePlaces.resolve`. Right-clicking any block
of the box (main hand, Life 2, overworld) opens the board; this generalises the interim desks of `guild.js`
(`ttl.guild.desks`, single blocks by XYZ, kept as a staff override). Board kinds:

| Kind | Who posts | Shows | Where |
| --- | --- | --- | --- |
| `guild` | the Free Guild desk (+ Fuze's slice where he is) | A. the rolled bounty board (existing `boardLines`, filtered by `min_rank` ≤ rank+1), B. the side jobs whose `giver` is this board's place, C. "Open the request book" (→ `ftbquests open_book <chapter 20 id>`), D. "Register" (Blumund only, until registered), E. your card (`statusLines`) | Blumund hall (two panels), Englassia HQ |
| `village` | the settlement | B. jobs of this place (Tempest's chapter 21, Dwargon's 22), C. open the book at that chapter, E. status; no bounties | Tempest green, Dwargon plaza, dwarf village, Ballachia, Marris |
| `field` | travellers | **Rumours**: the adventure sites of this region the player may take (title, the brief's `rumor` line, the distance and compass word to the junction sign), B. road jobs of this place (ch. 23), C. open the book at chapter 24, E. status | road camps, the road inn, waystations, the Jura hunters' camp, far posts |

The menu is chat text with click actions (KubeJS `Text.of(...).clickRunCommand('/ttl guild take 1 desk')`,
`.hover(...)`; **(verify the method names on KubeJS 2101.7.2's text wrapper; `clickEvent` with `run_command` is the fallback)**).
Every line runs the player's own existing command (`/ttl guild take`, `/ttl sidequest take <id>`, `/ttl guild register`), so
every rule stays in `guild.js`/`side.js`; a board never has its own logic. Locked lines are grey with the reason; hidden tiers
are not printed. A `field` board's rumour line also runs `ttl sidequest take <adv id>` which starts a `travel` job to the
site (optional, for the "show me where" arrow in `/ttl sidequest status`; the book's stage task completes on arrival either way).

Staff: `/ttl board list | open <id> [player] | where <id> | expect <player> <id> lines <n>`. `open` is the test path (bots
cannot right-click).

### 5.2 Sites (XYZ from `world/build/LOCATIONS.md`; build-anchored boards resolve at runtime)

| # | Board id | Kind | Where (world XYZ) | Anchor row | Build needed? |
| --- | --- | --- | --- | --- | --- |
| 1 | `blumund_requests` | guild | Blumund hall, west wall "quest board" panel: build offset x 94, y 6-8, z 58-64 → world x ≈ -1468, z -634..-628, y ≈ 71-75 (`t.points["quest_board"]`, `blueprints/blumund.py` l. 301) | `build = "blumund"` | no (panel exists) |
| 2 | `blumund_bounties` | guild (bounties only + Fuze) | the "bounty board" panel, z 72-78 → world z -620..-614 | `build = "blumund"` | no |
| 3 | `englassia_hq` | guild (no registration; A exam, academy jobs, far expeditions) | HQ hall by `[[place]] englassia_guild` (108,5,82 → world ≈ -2856, 76, -560); exact panel offset to pick in `blueprints/englassia.py` (the hall has a quest wall of bookshelves; the "notice board outside the facade" in the comment at l. 344 was never placed) | `build = "englassia"` | small: a 7x3 panel on the hall wall or the facade board (blueprint edit + `build_structures.py`, or bridge if the zone allows) |
| 4 | `tempest_green` | village | the green, place offset (-4,0,-6) → (-4, 70, -6) | `tempest` | yes, but the Rimuru Village box (x -47..47, z -59..35) is **protected** in `bridge.json`: place it from `life/builds.js` as a 3x3x1 structure, or by hand with Yasuke |
| 5 | `dwargon_plaza` | village | east of the fountain, place offset (84,4,54); `/ttl sidequest where dwargon_plaza` prints it | `dwargon` | yes (bridge; Dwargon 780,151,-1390) |
| 6 | `dwarf_village` | village/field | the village on the road, 1000, 72, -1030 | `landmark = "dwarf_village"` | yes (bridge) |
| 7 | `rim_camp` | field (Jura north: rookie camp, Night Ferry, Sailmaker's Loft) | wayfarers' camp 15, 72, -985 | `world`, `at = "wayfarers_camp"` | yes (bridge) |
| 8 | `blumund_road` | field (west Jura coast sites) | road camp -1340, 65, -520 | `at = "blumund_road"` | yes |
| 9 | `englassia_road` | field (Empty Posting House, Yggdonia) | road post -2650, 73, -520 | `at = "englassia_road"` | yes |
| 10 | `ballachia` | village/field | square, build offset 38,4,41 (Ballachia -2455, 72, -460) | `build = "ballachia"` | yes (bridge) |
| 11 | `marris` | village/field (Falmuth sites) | Royal Plaza, build offset 64,5,70 (Marris -2116, 67, -1498) | `build = "marris"` | yes |
| 12 | `hunters_camp` | field (south Jura: Vampire Cave, Warm Stone Bath, White Chalk Toll, Six Waymarks, the marsh) | hunters' camp 346, 77, 150 (EXTRA site) | new anchors.toml row `hunters_camp` | yes |
| 13 | `west_inn` | field (Damargania, Lubelius) | road inn Englassia-Lubelius -3422, 68, -656 | new row `west_inn` | yes |
| 14 | `elmine` | field (Sarion) | Elmine -1470, 76, 1600 | `at = "elmine"` | yes |
| 15 | `coast_post` | field (Fulbrosia coast, Ulgracia) | Sainte Malukshure 112, 64, 1980 | `at = "sainte_malukshure"` | yes |
| 16 | `jia` | field (Jia plateau, rank B) | Jia 202, 235, 2450 | `at = "jia"` | yes |
| 17 | `laura_hamlet` | field (Eurazania) | beastfolk hamlet north of Laura 1478, 64, 1412 | new row | yes |
| 18 | `jistav_fort` | field (Jistav, rank B/A) | border fort 3105, 70, -1025 | new row | yes |
| 19-21 | `waystation_*` | field (small: the road's own jobs only) | dwarven waystations 609,102,-1264 · 365,21,-1129 · 24,70,-629 | new rows | optional |

Ice Continent and El Dorado get no board: their sites are rank-A "expedition" lines on the Englassia HQ board (canon: far
work goes through headquarters). Boards 1-3 carry the whole guild; 4-6 the two allied towns; 7-21 are rumour posts.

### 5.3 The build (small footprint, same language as the Blumund panel)

Guild panel (indoors, exists in Blumund): stripped dark oak log frame, birch plank face, three rows of white/light-grey/yellow
wall banners (`blueprints/blumund.py` l. 290-300). Reuse it in Englassia.

Road post (outdoors, 3 x 3 x 1, 9 blocks + trim): two `stripped_spruce_log[axis=y]` posts 3 high, a `birch_planks` panel
of 1 x 3 x 2 between them at y+1..y+2, one `oak_wall_sign` per face row (text: board name / "Free Guild notices" / the
region), a `lantern` hanging under a `spruce_slab` cap, a `barrel` or `composter` at the foot, `dirt_path` 3 x 2 in front.
Village board: the same with `dark_oak` and a `white_banner`. As a `tools/forge` program it is ~12 ops (`fill`, `put` with
the sign/banner states); the registry dump must confirm `oak_wall_sign` state names before the first apply. Sign text goes in
the program (`front_text`), the board id goes nowhere in the world: the `[[board]]` row is the truth.

---

## 6. Side quests: the 40 sites and the existing jobs on the boards

### 6.1 The 40 adventure sites → chapter 24 "Field Requests" (`side_field`)

All 40 briefs are investigations: read the lectern book, find the marked route, take the small reward from the public crate,
leave by the safe exit. No fights. So every site quest is a **travel + read** quest: task 1 stage `ttl.quest.side.seen.adv_<id>`
(a `[[place]]` row per site with `anchor = "world"`, `at = "adv_<id>"`, `discover = true`, no adventurers), task 2 a
`location` task at the lectern (`{ anchor = "adv_<id>", dx, dz }`, radius 4: you must stand where the book is). The receipts
give both (`entrance_xyz`, `lectern_book_xyz`); the 8 base-world sites only have their LOCATIONS.md point, so their task 2 is
the entrance with radius 8 until someone reads their lectern XYZ in game **(verify)**. 40 rows go into `anchors.toml`
(`[adv_<id>]`, x/z from the receipts) so quest texts can say `${dir:rim_camp>adv_night_ferry_signal}` / `${dist:...}` and no
coordinate is typed twice. Each quest's text = the brief's `rumor` (quoted, with `rumor_speaker`) + one line of `clue`; `lore`
= the `respectful_option` line. Reward = the brief's `reward_and_exit` object as an item (paper, bread, sapling, string,
glass pane, chalk → `minecraft:bone_meal`; map scrap → `minecraft:map`) + coins and points by rank + `ttl guild credit`.

Rank by distance from the rim/Tempest and by the trail length in the receipt (F ≤ 1 h round trip from the arrival rim, A =
another continent or a 500-block trail). Rewards: F 6 bronze/1 pt · E 1 silver/2 · D 2 silver/3 · C 3 silver + low potion/4 ·
B 5 silver/6 · A 1 gold/8; XP 20/40/60/80/120/150. Prerequisite = the rank card + `seen.<board place>` (you heard the rumour
there) + registration.

| Quest id (`side_field/…`) | Title | Rank | Board / region | Site XYZ (entrance → lectern) | Task | Reward (besides coins/pts) | Prereq |
| --- | --- | --- | --- | --- | --- | --- | --- |
| night_ferry | Night Ferry Signal | E | `blumund_road` / Jura west | -654,63,-659 → -655,64,-661 | travel+read | paper (schedule note) | rank_e, seen.blumund_road |
| sailmakers_loft | Sailmaker's Loft | E | `blumund_road` / Jura west | -860,66,-655 → -861,67,-658 | travel+read | white wool | rank_e, seen.blumund_road |
| split_oak | Split-Oak Nursery | F | `blumund_road` / Jura west | -716,66,-445 → -710,67,-441 | travel+read | oak sapling | registered, seen.blumund_road |
| vampire_cave | Fledgling Vampire Cave | E | `hunters_camp` / Jura east | 499,80,97 (base-world site, no receipt) | travel (radius 8) | lantern | rank_e, seen.hunters_camp |
| warm_stone_bath | Warm Stone Bath | D | `hunters_camp` / Jura south | 648,70,893 → 649,71,895 | travel+read | paper (journal page) | rank_d, seen.hunters_camp |
| white_chalk_toll | White Chalk Toll | D | `hunters_camp` / Jura south | 757,78,761 → 756,79,759 | travel+read | bone meal (chalk) | rank_d, seen.hunters_camp |
| six_waymarks | Six Waymarks | D | `hunters_camp` / Jura south-west | -757,70,834 → -755,71,833 | travel+read | paper + ink sac | rank_d, seen.hunters_camp |
| shaded_cistern | Shaded Cistern | D | `hunters_camp` / Lake Siss marsh | 964,70,974 (base-world) | travel | bucket | rank_d, seen.hunters_camp |
| fallen_bell | Fallen Bell Shelter | C | `hunters_camp` / Lake Siss marsh | 1538,70,685 (base-world) | travel | white wool | rank_c, seen.hunters_camp |
| empty_posting_house | Empty Posting House | E | `englassia_road` / Englassia east | -1999,70,-675 → -2000,71,-677 | travel+read | paper | rank_e, seen.englassia_road |
| knotwheel | Knotwheel Platforms | D | `englassia_road` / Yggdonia | -2026,78,-190 (base-world) | travel | string | rank_d, seen.englassia_road |
| reedpipe_house | Reedpipe House | E | `englassia_hq` / Englassia south | -3213,76,7 → -3216,77,8 | travel+read | string | rank_e, seen.englassia_guild |
| mud_lantern_posts | Mud Lantern Posts | D | `englassia_hq` / Englassia | -3502,70,-251 (base-world) | travel | lantern | rank_d, seen.englassia_guild |
| mirror_catchment | Mirror Catchment | D | `englassia_hq` / Englassia west | -3551,70,-335 → -3552,71,-337 | travel+read | paper (gauge card) | rank_d, seen.englassia_guild |
| silt_gate_chamber | Silt Gate Chamber | D | `englassia_hq` / Englassia north | -3173,76,-685 → -3174,77,-687 | travel+read | paper (tally cards) | rank_d, seen.englassia_guild |
| brine_furnace | Brine Furnace | D | `marris` / Falmuth | -1927,66,-1010 → -1929,67,-1009 | travel+read | bowl (scoop) | rank_d, seen.marris_plaza |
| broken_cable | Broken Cable Platform | D | `marris` / Falmuth | -2037,65,-1122 → -2039,66,-1121 | travel+read | lever | rank_d, seen.marris_plaza |
| caravan_parley_yard | Caravan Parley Yard | C | `west_inn` / Damargania | -3335,68,-609 → -3334,69,-607 | travel+read | paper (route card) | rank_c, seen.west_inn |
| pitch_orchard | Pitch Orchard Terraces | C | `west_inn` / Damargania | -3791,77,-252 (base-world) | travel | bowl | rank_c, seen.west_inn |
| sandglass_foundry | Sandglass Foundry | C | `west_inn` / Lubelius | -3538,70,-561 → -3533,71,-558 | travel+read | glass pane | rank_c, seen.west_inn |
| blade_bear_cave | Blade Bear Cave | C | `elmine` / Sarion | -1623,85,1730 (base-world) | travel (+ optional kill `tensura:blade_bear`? no: the brief is tracks only) | iron ingot (cart hinge) | rank_c, seen.elmine |
| root_culvert | Root Culvert | C | `elmine` / Sarion | -1294,74,1811 → -1293,75,1813 | travel+read | cobblestone (marker stone) | rank_c, seen.elmine |
| trembling_bridge | Trembling Bridge House | C | `elmine` / Sarion | -1073,68,1577 → -1072,69,1579 | travel+read | stick + paper | rank_c, seen.elmine |
| pressed_leaf | Pressed Leaf Shelter | C | `coast_post` / Ulgracia | -658,63,1493 → -657,64,1495 | travel+read | wheat seeds + paper | rank_c, seen.coast_post |
| lantern_coast | Lantern Coast Station | C | `coast_post` / Fulbrosia coast | -430,63,1307 → -431,64,1305 | travel+read | glass pane | rank_c, seen.coast_post |
| breaker_steps | Breaker Steps | C | `coast_post` / Fulbrosia coast | -193,64,1343 → -191,65,1342 | travel+read | driftwood (oak log) | rank_c, seen.coast_post |
| tide_mark_cellar | Tide-Mark Cellar | C | `coast_post` / Fulbrosia coast | -103,63,1488 → -102,64,1487 | travel+read | brick (shard) | rank_c, seen.coast_post |
| cairn_of_crosswinds | Cairn of Crosswinds | B | `jia` / Fulbrosia south | 343,69,2162 → 345,70,2161 | travel+read | map | rank_b, seen.jia |
| shutters_watch | Shutters Watch | B | `jia` / Fulbrosia south | 483,64,2406 → 486,65,2412 | travel+read | white wool | rank_b, seen.jia |
| overhang_quarry | Overhang Quarry | B | `jia` / Fulbrosia south | 375,64,2753 → 373,65,2754 | travel+read | stone slab | rank_b, seen.jia |
| echo_ash_kiln | Echo Ash Kiln | C | `laura_hamlet` / Eurazania | 1097,71,1190 → 1095,72,1191 | travel+read | brick | rank_c, seen.laura_hamlet |
| seam_market_court | Seam Market Court | B | `jistav_fort` / Jistav | 3129,69,-913 → 3132,70,-915 | travel+read | white wool | rank_b, seen.jistav_fort |
| stilt_message_path | Stilt Message Path | B | `jistav_fort` / Jistav | 3157,70,-886 (base-world) | travel | paper | rank_b, seen.jistav_fort |
| three_weights_yard | Three Weights Yard | B | `jistav_fort` / Jistav | 2998,70,-11 → 3005,71,-15 | travel+read | iron ingot | rank_b, seen.jistav_fort |
| bell_slate_crevice | Bell-Slate Crevice | A | `jistav_fort` / Jistav | 3259,62,-18 → 3260,63,-19 | travel+read | paper (echo diagram) | rank_a, seen.jistav_fort |
| quartz_adit | The Blind Quartz Adit | A | `jistav_fort` / Jistav (540-block trail) | 3679,64,252 → 3678,65,251 | travel+read | torches | rank_a, seen.jistav_fort |
| hail_granary | Hail Granary | A | `englassia_hq` expedition / Ice Continent | -2450,79,-3755 → -2449,80,-3753 | travel+read | bread | rank_a, exam_a |
| under_ice_cache | Under-Ice Cache | A | `englassia_hq` expedition / Ice Continent | -1983,63,-3298 → -1985,64,-3297 | travel+read | paper | rank_a, exam_a |
| missing_bread_cellar | Missing Bread Cellar | A | `englassia_hq` expedition / El Dorado | -4448,68,3059 → -4447,69,3058 | travel+read | bread | rank_a, exam_a |
| oxbow_ferry_barn | Oxbow Ferry Barn | A | `englassia_hq` expedition / El Dorado | -4012,72,3249 → -4006,73,3253 | travel+read | lead (repair rope) | rank_a, exam_a |

Plus per board one **rumour** quest (`rumours_<board>`, stage `seen.<board place>`, F, no reward but 10 XP) that the site
quests depend on, so the book shows a region's sites only once the player has stood at its board (shown locked one step
earlier through the board's own visibility). Capstones: "Field Agent" (any 10 sites, min_deps) and "Surveyor of the
Continent" (any 25) → gold coin, +15 / +30 points, title "Surveyor".

### 6.2 Existing side jobs on the boards (what changes)

| Job (existing quest) | Chapter | Rank now → after | Board (giver place) | Change |
| --- | --- | --- | --- | --- |
| register | 20 | — | `blumund_requests` | rewritten (§3) |
| f_herbs, f_slimes, leather_order | 20 | F (name only) → F card = registered | Blumund | `hide_until_deps_complete` on `register` |
| e_bats, wolves_road | 20 | E name → `rank_e` | Blumund | dep swap |
| d_spiders | 20 | D name → `rank_d` | Blumund | dep swap |
| goblin_raiders, lost_ring | 20 | → E / F | Blumund | `requires = ["ttl.quest.guild.registered"]` in sidequests.toml; points 2 / 1 |
| road_west, visit_ballachia | 20 | F | — (travel) | unchanged, hidden before registration |
| mail_run, mail_reply | 20 | → D (a 60-minute run across two kingdoms) | Blumund ↔ Englassia HQ | dep `rank_d`; points 2 each |
| grain_cart, scholar_road | 20 | → D (escorts; canon: D is the minimum for field missions) | Blumund / Englassia HQ | dep `rank_d`; points 3 |
| academy_supplies | 20 | → E | Englassia HQ | points 1 |
| hire_companion | 20 | F | Blumund (the ambient adventurers) | `hire.min_rank` on the knight/hunter kinds (§2.3) |
| guild_regular (capstone) | 20 | — | — | + `ttl guild credit {p} 10 regular` |
| rim_camp jobs: rim_patrol, merchant_escort, rescue_rookie, horned_bear, goblin_village_visit | 21 | village, no rank | `rim_camp` board (field) | listed on the board; `hide_details_until_startable`; points 2/3/3/2/1 |
| tempest_green jobs: firewood, caterpillars, gobta_spear, kaijin_ore, treyni_visit, lizard_visit, dragon_pilgrimage | 21 | village | `tempest_green` board | listed; points 1/2/1/2/1/1/4 |
| dwarf_village, dwargon_plaza (travel) | 22 | F | `dwarf_village`, `dwargon_plaza` | entry quests get the `side_guild/register` dep (hidden before) |
| dwarf_caravan | 22 | → D | `dwargon_plaza` | dep `rank_d`; points 3 |
| smith_letter, forge_coal, carapace, knight_spiders | 22 | → E | Dwargon | dep `rank_e`; points 2/1/1/2 |
| blumund_road, englassia_road, marris (travel) | 23 | F | the three field boards | entry dep on `register` (already for two) |
| knights_errand | 23 | → C (Marris → Blumund, a knight's sealed letter) | `marris` | dep `rank_c`; points 3 |
| bandits | 23 | → D | `marris`/`blumund_road` | dep `rank_d` |
| Bounties (22 rows, economy.toml) | board | unchanged `min_rank` | `blumund_bounties`, Englassia HQ (desk slice), Fuze (Blumund only) | `take` refuses an unregistered soul |

New guild content beyond the sites: the two exams (§2.1: `exam_b` "Fuze's Interview" and `exam_a` "The Headquarters Exam",
the latter a new `deliver` row `hq_dossier` Blumund → Englassia, 90 min, once) and the Englassia HQ's "expedition" lines.

---

## 7. Implementation plan

Order matters: data and generator first (offline-testable), then scripts (local server), then world builds (bridge), then
docs. Sizes are rough agent-hours. **World** = needs the build bridge / a world edit; **Pack** = data, scripts, quests only.

| # | Step | Files | Size | Tests | Kind |
| --- | --- | --- | --- | --- | --- |
| 1 | Schema rows for what exists (`ttl.guild`, `ttl.guild.board`, `ttl.guild.desks`, stages `ttl.guild.<r>`, `ttl.side`, `ttl.quest.side.*`) + the new keys (`ttl.quest.guild.registered`, `ttl.quest.guild.exam_b/a`, `ttl.side.boards` state, item data `ttl_guild_card`) | `docs/dev/data-schema.md` | 0.5 | — | Pack |
| 2 | Generator: `hide_until_deps_visible`, `hide_details_until_startable`, explicit `invisible` (+`invisible_until_tasks`); document in `design/quests.md` | `tools/gen_quests.py`, `tests/test_gen_quests.py` (`cls_has` list, one round-trip test per field), `design/quests.md` | 1 | `python -I -m unittest tests.test_gen_quests`, `tools/check.sh` | Pack |
| 3 | Anchors + places for the 40 sites and the new board sites (`hunters_camp`, `west_inn`, `laura_hamlet`, `jistav_fort`, waystations); `[[board]]` rows | `design/data/anchors.toml`, `design/data/sidequests.toml`, `tools/sidequests_check.py` (board fields: id, kind, anchor like a place, `from`/`to` box offsets, `place` for jobs, `chapter` key for open_book, `region`), `tools/gen_data.py` | 1.5 | `python tools/validate.py`, `tests/test_sidequests.py` (new: every board's `place` and `chapter` exist; every site place has an anchors row) | Pack |
| 4 | `economy.toml`: `[guild] registration_stage`, `rank.requires` on B and A, `[[bounty]]` `boards` (optional filter); `sidequests.toml` `[[quest]]` `points`, `requires`, `rep` on the guild jobs; new `hq_dossier` deliver row | `design/data/economy.toml`, `design/data/sidequests.toml`, `tools/gen_data.py` checks | 1 | validate, unit | Pack |
| 5 | `guild.js`: cumulative rank stages in `sync`/`reset`, `rankIndexFor(player, points)` with `requires`, `credit()`, `register()` + card item, registration gate in `take`, `TtlSide.listen('guild')` in `ServerEvents.loaded`, negative credit on escort/mail failure (§2.4); `commands.js`: `/ttl guild register`, `credit <p> <n> <reason>` (ops), `expect` fields `registered`, `stage_<r>` | `economy/guild.js`, `economy/commands.js` | 2 | `tests/ingame/guild.rcon` (update `expect stage none` → `f`; add: refuse take before register, register, rank jump F→D holds e+d, `credit`, `requires` blocks B at 140 pts until `exam_b`) | Pack |
| 6 | Boards: `economy/boards.js` (`TtlBoards`: resolve boxes, `BlockEvents.rightClicked` replacing the desk handler — keep `desks` as override —, menu builder with click lines, filters by rank/registration/discovery, `open_book` via `TtlCmd.runAs`), `/ttl board ...` commands | `economy/boards.js` (new), `economy/commands.js` | 2.5 | new `tests/ingame/boards.rcon` (`ttl board open <bot> blumund_requests`, `expect <bot> blumund_requests lines ≥ 3`, locked line present at rank F for an E job, hidden for a D job; `ttl sidequest goto` to stand the bot there) | Pack |
| 7 | `gen_npcs.py`: receptionist dialog gets a "Register" button (`/ttl guild register`); bump `settings.rev` in `npcs.toml` so the live receptionists are respawned with the new dialog | `tools/gen_npcs.py`, `design/data/npcs.toml`, generated presets | 0.5 | `tests/ingame/guild_npcs.rcon` (expect the button label in the preset: offline test in `tests/test_sidequests.py`'s preset checks) | Pack |
| 8 | Chapter 20 rewrite (register tasks, 5 rank cards, 2 exams, deps/visibility per §4, credit rewards on the capstone); chapters 22/23 entry deps; chapter 21 `hide_details_until_startable`; new chapter 24 from a small generator script `tools/gen_field_requests.py` that reads the receipts + briefs TSV and writes `chapter_24_side_field.toml` once (committed; keys stable: `side_field/<id>`) | `design/quests/chapter_20_side_guild.toml`, `_21`, `_22`, `_23`, `chapter_24_side_field.toml`, `tools/gen_field_requests.py` | 3 | `python tools/gen_quests.py`, `quest_graph.py --check`, `tests/test_sidequests.py`, in game `tools/local.sh test quests` + `sidequests` (add: `seen.adv_night_ferry_signal` via `goto`) | Pack |
| 9 | `side.js`: `offers` filtered by `requires`/rank; `tickEscort`/deliver failure emits outcome (exists) — guild listener handles the point loss | `sidequests/side.js` | 0.5 | `sidequests.rcon` | Pack |
| 10 | Road-post program + `preview_build` pictures for Yasuke; then `apply_build` at boards 5-18 (zones in `bridge.json` must cover each spot; read terrain with `read_region` first, as the overnight adventure placements did); receipts under `world/build/receipts/board_*.json`; Tempest green board as a structure placed by `life/builds.js` (protected box) | `tools/forge/examples/road_post.json`, `world/build/receipts/`, `pack/kubejs/data/ttl/structure/notice_board.nbt` + `life/builds.js` row | 2 + review | `tools/forge/check.py` lints, `tools/local.sh test builds` for the Tempest structure | **World** |
| 11 | Englassia panel: blueprint edit (`blueprints/englassia.py`, a `quest_board` point like Blumund's) + `build_structures.py englassia`; the live world then needs a re-place of that slab or a bridge patch of the 7x3 panel only | `blueprints/englassia.py`, `design/builds/englassia.toml` | 1 | `verify_build.py` | **World** (bridge patch preferred: 21 blocks) |
| 12 | Docs and decisions: `design/decisions.md` rows (registration at Blumund only; cumulative rank stages; exams at B/A; boards as registered boxes; TenSura Guild mod rejected), `docs/roadmap-public.md` (EN/NL "Live: register at Blumund's guild"), `docs/HANDOFF.md`, `design/quests.md` chapter 24 section + the board paragraph, wiki page for players | docs | 1 | — | Pack |

Deploy order: 1-9 as one or two PRs tested with `tools/local.sh test guild|boards|sidequests|quests|guild_npcs`, then 10-11
on the own-world server with Yasuke looking at the previews, then 12. Per the deploy gate, nothing merges on offline tests
alone.

### 7.1 Risks and what to verify first

| Risk | Why it matters | Check |
| --- | --- | --- |
| FTB does not hide a chapter whose quests are all invisible | chapters 22-24 would show as empty tabs before registration | fresh Life 2 bot, open the book (5 min, step 2) |
| `ftbquests open_book` refuses a server-run source | the "open the request book" line would do nothing | `TtlCmd.runAs(player, 'ftbquests open_book <id>')` on the local server |
| KubeJS 2101 text click methods | board menus fall back to typed commands (still works, less nice) | one line in `boards.js`, `node --check` + in game |
| Changing a quest's task list changes task ids | `register` keeps its first task (`seen.blumund_guild`) with an explicit `key = "hall"`; new tasks get keys; **never** rename quest keys of chapters 20-23 (progress reset for everyone) | `tests/test_gen_quests.py` id stability test on the four chapters |
| Cumulative rank stages | only `guild.js`/`commands.js` read `ttl.guild.<r>` today; the rcon test asserts the old exclusivity | grep done; update `guild.rcon` |
| Team-shared book vs per-player stages | a registered teammate makes the chapter visible for an unregistered one; commands still refuse | text in `register` + one `boards.rcon` case with two bots in a party |
| Anchors drift between `r2-world` and `own-world-switch` | 40 new anchor rows must be added on the branch the live world uses, or site tokens point into the sea | diff `design/data/anchors.toml` across the two branches before step 3 |
| Protected Tempest box | the green's board cannot be placed by the bridge | structure via `life/builds.js` (step 10) |
| The 8 base-world sites have no lectern XYZ | their quest completes at the entrance, not at the book | read them in game once; update anchors |
| Easy NPC dialog `rev` bump | every guild NPC is respawned once (expected churn, 18/11 pattern) | watch `[ttl] guild npc` lines after deploy |
| Radiant quests (§6.8) later | boards must not need a rewrite | `[[board]]` rows carry `faction` and `kind`; radiant adds a section F to the same menu |
