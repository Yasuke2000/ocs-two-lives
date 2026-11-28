// Offline golden vectors for the one stat model (GD-B3a, pack/kubejs/server_scripts/ttl/battle/formula.js; formula v2.1
// 27/11/2026): the worked sheets of world/build/GRAND_DESIGN.md §3.3, the examples of §3.5 and the conversion example of
// §3.6, the live armour probe, plus the properties of §5.4 tier 2 (p(A,B) + p(B,A) = 1; CP rises with hp, atk, armour, EP,
// level and loyalty; losses stay within the pool), the crowd rule v2 is built on and v2.1's Easy NPC rules. Run: node tests/battle_formula.js
// (tests/test_battle_formula.py runs it with the other unit tests). `--defaults` prints DEFAULTS as JSON (the Python test
// compares it with design/data/battle.toml [cp]).
const assert = require('node:assert/strict')
const path = require('node:path')
const F = require(path.join(__dirname, '..', 'pack', 'kubejs', 'server_scripts', 'ttl', 'battle', 'formula.js'))

if (process.argv.includes('--defaults')) {
  console.log(JSON.stringify(F.DEFAULTS))
  process.exit(0)
}

const near = (got, want, tol, what) => assert.ok(Math.abs(got - want) <= tol, `${what}: got ${got}, want ${want} ±${tol}`)
const pct = p => Math.round(100 * p)
const fi = (u, hpNow) => F.fighter(F.sheet(hpNow === undefined ? u : { ...u, hpNow }))
const many = (u, n) => Array.from({ length: n }, () => fi(u))

// Vanilla armour, probed live 26/11/2026 (`damage` on a lizardman, armour 6): 22% of a 1, 12% of a 6, 4.8% of a 10.
near(F.cut(6, 1), 0.22, 1e-9, 'cut(6, 1)')
near(F.cut(6, 6), 0.12, 1e-9, 'cut(6, 6)')
near(F.cut(6, 10), 0.048, 1e-9, 'cut(6, 10)')
near(F.cut(30, 1), 0.8, 1e-9, 'cut caps at 20 points')

// §3.3: [name, unit, CP, rank]
const GOBTA = { hp: 20, atk: 7, arm: 11, ep: 1750, lvl: 3, loy: 60 }
const RANGA = { hp: 45, atk: 8, arm: 0, ep: 9875, lvl: 2, loy: 80, role: 'beast' }
const BANDIT = { hp: 24, atk: 10, arm: 2, ep: 1000, role: 'npc' } // battle.js npcSheet: a melee Easy NPC is role npc (v2.1)
const ORC = { hp: 28, atk: 1.5, arm: 0, ep: 2000 }
const GOBLIN = { hp: 12, atk: 1, arm: 0, ep: 750 }
const SPIDER = { hp: 90, atk: 22, arm: 8, ep: 10000, role: 'beast' }
const sheets = [
  ['goblin, wild', { hp: 12, atk: 1, arm: 0, ep: 700 }, 34, 'F'],
  ['orc, wild', ORC, 67, 'E'],
  ['lizardman, wild', { hp: 24, atk: 2, arm: 6, ep: 6500 }, 83, 'D'],
  ['direwolf, wild', { hp: 35, atk: 6, arm: 0, ep: 3950, role: 'beast' }, 120, 'C'],
  ['bandit', BANDIT, 86, 'D'],
  ['Gobta', GOBTA, 168, 'C'],
  ['Ranga', RANGA, 181, 'C'],
  ['Falmuth knight', { hp: 50, atk: 10, arm: 20, ep: 2650 }, 444, 'A'],
  ['knight spider', SPIDER, 444, 'A'],
  ['Orc Lord', { hp: 200, atk: 30, arm: 0, ep: 85000 }, 967, 'Special A']
]
for (const [name, unit, cp, rank] of sheets) {
  assert.equal(F.cp(unit), cp, `${name} CP`)
  assert.equal(F.rank(cp), rank, `${name} rank`)
}
// Gobta in full: hp 21.6, atk 7.862, EHP = 21.6 / (1 - cut(11, 4) = 0.36) = 33.75, AURA 1750^0.05 = 1.028.
const g = F.sheet(GOBTA)
near(g.hp, 21.6, 1e-9, 'Gobta hp')
near(g.atk, 7.8624, 1e-4, 'Gobta atk')
near(g.ehp, 33.75, 1e-9, 'Gobta EHP')
near(g.aura, 1.0284, 1e-4, 'Gobta AURA')
// One scale: a lone unarmoured unit against a lone unarmoured unit has S = its CP.
const wolf = F.sheet({ hp: 35, atk: 6, arm: 0, ep: 3950, role: 'beast' })
near(F.force([F.fighter(wolf)], [fi(ORC)]), wolf.cp, 0.5, 'S of a lone unit = CP')

// The veteran Gobta of earlier examples (attack 10: a steel sword): CP 200 (battle.rcon's v2 fixture; ranks, might).
const VET = { hp: 20, atk: 10, arm: 11, ep: 1750, lvl: 3, loy: 60 }
assert.equal(F.cp(VET), 200, 'veteran Gobta CP')
// §3.5 example 1 (v2.1): two club Gobtas (attack 3, armour 6: CP 96, the garrison of example 2) and Ranga against a bandit
// camp of 5 (bandits CP 86, ground 1.10). Bandits are role npc: blow x 0.3; no focus (5 bandits against 3: m < 1).
const CLUB = { hp: 20, atk: 3, arm: 6, ep: 1750, lvl: 3, loy: 60 }
assert.equal(F.cp(CLUB), 96, 'club Gobta CP')
const patrol = [fi(CLUB), fi(CLUB), fi(RANGA)]
const camp = many(BANDIT, 5)
near(F.throughput(patrol, camp), 12.989, 1e-3, 'patrol D (3 engaged, one blow each)')
near(F.throughput(camp, patrol), 8.793, 1e-3, 'camp D (3 of 5 engaged, npc rate 0.3)')
const ex1 = F.battle(patrol, camp, {}, { ground: 1.1 })
near(ex1.sA, 354.77, 0.01, 'patrol S')
near(ex1.sB, 357.31, 0.01, 'camp S')
assert.equal(ex1.pexp, 32, 'eight units with Easy NPCs: 3 x 4^2 = 48, capped at p_exp 32')
assert.equal(pct(ex1.p), 44, 'patrol p')
assert.equal(pct(F.battle(patrol, camp, { lead: true }, { ground: 1.1 }).p), 94, 'patrol p with a General')
assert.equal(pct(F.battle(patrol, camp, { supply: 'unpaid' }, { ground: 1.1 }).p), 2, 'patrol p without supplies')
const l = F.losses(ex1.sA, ex1.sB, 0.5)
near(l.q, 1.0071, 1e-4, 'q')
near(l.win, 0.3043, 1e-4, 'L_win')
near(l.win * 90, 27.39, 0.01, 'winner hp lost (21.6 + 21.6 + 46.8)')
near(l.lose, 0.4979, 1e-4, 'L_los')
assert.equal(Math.round(l.lose * 5), 2, 'camp stock lost')

// §3.5 example 2: a garrison of two Gobtas with clubs (attack 3, armour 6) behind a Guard post (ground 1.20) against an orc
// band of 6: the orcs' 1.5-damage blows lose 27% to armour 6 (CLUB above).
const ex2 = F.battle(many(CLUB, 2), many(ORC, 6), { ground: 1.2 }, {})
near(ex2.sA, 210.56, 0.01, 'garrison S')
near(ex2.sB, 206.58, 0.01, 'orc band S')
assert.equal(pct(ex2.p), 65, 'garrison p')
// The same garrison of plain Gobtas (armour 11) is untouchable for orcs.
assert.equal(pct(F.battle(many(GOBTA, 2), many(ORC, 6), { ground: 1.2 }, {}).p), 98, 'armoured garrison p')

// §3.5 example 3: a level 4 Envoy-office holder with loyalty 70 on a level 3 job.
near(F.expedition({ lvl: 4, jobLvl: 3, office: true, loy: 70 }), 0.68, 1e-9, 'expedition p')

// §3.6 conversion: seven Gobtas with great swords (attack 12) against the spider pair; one Gobta cut to 9 hp, one spider
// to 30 hp, the owner logs out (supplies x0.90).
const GS = { hp: 20, atk: 12, arm: 11, ep: 1750, lvl: 3, loy: 60 }
const fresh = F.battle(many(GS, 7), many(SPIDER, 2), { ground: 1.1 }, {})
assert.equal(pct(fresh.p), 14, 'fresh p')
assert.equal(F.cp({ ...GS, hpNow: 9 }), 142, 'wounded Gobta CP')
assert.equal(F.cp({ ...SPIDER, hpNow: 30 }), 256, 'wounded spider CP')
const conv = F.battle([fi(GS, 9)].concat(many(GS, 6)), [fi(SPIDER, 30), fi(SPIDER)], { ground: 1.1, supply: 'logout' }, {})
near(conv.sA, 602.06, 0.01, 'own S after the logout')
near(conv.sB, 603.10, 0.01, 'spiders S at 30 + 90 hp')
assert.equal(pct(conv.p), 49, 'conversion p')

// The crowd rule (the spars of 26/11/2026): one orc against three goblins is 98% (30 of 30 live); a mirror is 50%.
assert.equal(pct(F.battle([fi(ORC)], many(GOBLIN, 3)).p), 98, 'one orc against three goblins')
assert.equal(F.battle(many(GOBLIN, 3), many(GOBLIN, 3)).p, 0.5, 'a mirror')
// A crowd adds bodies, not blows on one target: three goblins on one orc deal what one goblin deals.
near(F.throughput(many(GOBLIN, 3), [fi(ORC)]), F.throughput([fi(GOBLIN)], [fi(ORC)]), 1e-12, 'one target takes one blow per window')
// ... but every extra body engages one more target of a crowd.
near(F.throughput(many(GOBLIN, 3), many(GOBLIN, 3)), 3 * F.throughput([fi(GOBLIN)], [fi(GOBLIN)]), 1e-12, 'three against three: three blows')

// v2.1, Easy NPC enemies (Wave 7b spars, 27/11/2026): one bandit beats one goblin (19-1 live) and loses to three (0-20)
// and to two orcs (0-20): its blow x (enemies per bandit) ^ -1.5; a duel is erratic (exponent 3), a group fight is not.
const bvg = n => F.battle([fi(BANDIT)], many(GOBLIN, n))
assert.equal(bvg(1).pexp, 3, 'an Easy NPC duel: p_exp_role 3')
assert.equal(pct(bvg(1).p), 94, 'one bandit against one goblin')
assert.equal(pct(bvg(3).p), 2, 'one bandit against three goblins')
near(bvg(3).pexp, 12, 1e-12, 'four units: 3 x (4 / 2)^2')
near(F.throughput([fi(BANDIT)], many(GOBLIN, 3)), F.throughput([fi(BANDIT)], [fi(GOBLIN)]) * Math.pow(3, -1.5), 1e-12, 'focus: three on one bandit')
assert.equal(pct(F.battle([fi(BANDIT)], many(ORC, 2)).p), 2, 'one bandit against two orcs')
assert.equal(pct(F.battle(many(BANDIT, 3), many(ORC, 3)).p), 98, 'three bandits against three orcs (20-0 live)')
assert.equal(F.battle(many(GOBLIN, 3), [fi(ORC)]).pexp, 32, 'Tensura-only fights keep p_exp')
// focus never touches Tensura roles: one orc on three goblins deals what it deals on one.
near(F.throughput([fi(ORC)], many(GOBLIN, 3)), F.throughput([fi(ORC)], [fi(GOBLIN)]), 1e-12, 'no focus for infantry')
// A plan frozen before v2.1 has no role: it fights as infantry.
assert.equal(F.fighter({ hp: 1, atk: 1, arm: 0, rate: 1, aura: 1 }).role, 'infantry', 'a fighter without a role')

// Properties.
const unclamped = { ...F.DEFAULTS, p_min: 0, p_max: 1 }
for (const [a, b] of [[[fi(ORC)], many(GOBLIN, 3)], [patrol, camp], [many(GS, 7), many(SPIDER, 2)], [[fi(RANGA)], many(BANDIT, 2)], [[fi(BANDIT)], many(GOBLIN, 3)], [many(BANDIT, 4), many(GOBLIN, 6)]]) {
  const x = F.battle(a, b, {}, {}, unclamped)
  const y = F.battle(b, a, {}, {}, unclamped)
  near(x.p + y.p, 1, 1e-12, 'p(A,B) + p(B,A)')
}
for (const [a, b] of [[100, 300], [500, 500], [693, 707], [10, 2000]]) near(F.chance(a, b, unclamped) + F.chance(b, a, unclamped), 1, 1e-12, `chance(${a},${b}) symmetric`)
for (const [a, b, e] of [[100, 300, 3], [693, 707, 12], [10, 2000, 32]]) near(F.chance(a, b, unclamped, e) + F.chance(b, a, unclamped, e), 1, 1e-12, `chance(${a},${b}, e ${e}) symmetric`)
near(F.chance(3000, 2900, unclamped, 400), 1, 1e-5, 'no overflow at a big exponent (3000^400 is Infinity in a plain power)')
const base = { hp: 20, atk: 4, arm: 4, ep: 2000, lvl: 2, loy: 50 }
for (const [k, more] of [['hp', 30], ['atk', 6], ['arm', 8], ['ep', 8000], ['lvl', 5], ['loy', 90]]) {
  assert.ok(F.cp({ ...base, [k]: more }) > F.cp(base), `CP rises with ${k}`)
  // ... and so does its chance against a fixed enemy (armour by lowering the enemy's S, the rest by raising its own)
  const pOf = u => F.battle([fi(u)], many(BANDIT, 2), {}, {}, unclamped).p
  assert.ok(pOf({ ...base, [k]: more }) > pOf(base), `p rises with ${k}`)
  // ... also for an Easy NPC unit (role npc, against an orc)
  const npc = { ...base, role: 'npc' }
  assert.ok(F.cp({ ...npc, [k]: more }) > F.cp(npc), `npc CP rises with ${k}`)
  const qOf = u => F.battle([fi(u)], [fi(ORC)], {}, {}, unclamped).p
  assert.ok(qOf({ ...npc, [k]: more }) > qOf(npc), `npc p rises with ${k}`)
}
assert.ok(F.force(many(GOBLIN, 4), [fi(ORC)]) > F.force(many(GOBLIN, 3), [fi(ORC)]), 'one more body never lowers S')
assert.ok(F.cp({ hp: 20, atk: 4, arm: 4, ep: 2000, stance: 'wedge' }) !== F.cp({ hp: 20, atk: 4, arm: 4, ep: 2000 }), 'a stance changes the sheet')
for (const [w, s, u] of [[1000, 999, 1], [1000, 10, 0], [1000, 1000, 0.5], [300, 299, 1], [500, 700, 1]]) {
  const x = F.losses(w, s, u)
  assert.ok(x.win > 0 && x.win <= 1 && x.lose > 0 && x.lose <= 1, `losses within the pool (${w}, ${s}, ${u})`)
}
assert.equal(F.rank(1600), 'S', 'top rank')
assert.equal(F.strength([168, 181], { lead: true }), (168 + 181) * 1.1, 'a rating: sum CP x LEAD')
assert.equal(F.cp({ hp: 12, atk: 1, arm: 0 }), F.cp({ hp: 12, atk: 1, arm: 0, ep: 1000 }), 'missing EP = default_ep')
console.log('battle formula: all vectors ok')
