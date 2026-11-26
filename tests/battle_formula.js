// Offline golden vectors for the one stat model (GD-B3a, pack/kubejs/server_scripts/ttl/battle/formula.js): the worked
// sheets of world/build/GRAND_DESIGN.md §3.3, the three examples of §3.5 and the conversion example of §3.6, plus the
// properties of §5.4 tier 2 (p(A,B) + p(B,A) = 1; CP rises with hp, atk, armour, EP, level and loyalty; losses stay within
// the pool). Run: node tests/battle_formula.js (tests/test_battle_formula.py runs it with the other unit tests).
// `--defaults` prints DEFAULTS as JSON (the Python test compares it with design/data/battle.toml [cp]).
const assert = require('node:assert/strict')
const path = require('node:path')
const F = require(path.join(__dirname, '..', 'pack', 'kubejs', 'server_scripts', 'ttl', 'battle', 'formula.js'))

if (process.argv.includes('--defaults')) {
  console.log(JSON.stringify(F.DEFAULTS))
  process.exit(0)
}

const near = (got, want, tol, what) => assert.ok(Math.abs(got - want) <= tol, `${what}: got ${got}, want ${want} ±${tol}`)

// §3.3: [name, unit, CP, rank]
const sheets = [
  ['goblin, wild', { hp: 12, atk: 1, arm: 0, ep: 700 }, 32, 'F'],
  ['orc, wild', { hp: 28, atk: 1.5, arm: 0, ep: 2000 }, 77, 'E'],
  ['lizardman, wild', { hp: 24, atk: 2, arm: 0, ep: 6500 }, 111, 'D'],
  ['direwolf, wild', { hp: 35, atk: 6, arm: 0, ep: 3950, role: 'beast' }, 214, 'C'],
  ['bandit', { hp: 24, atk: 10, arm: 2, ep: 1000 }, 162, 'C'],
  ['Gobta', { hp: 20, atk: 7, arm: 11, ep: 1750, lvl: 3, loy: 60 }, 200, 'C'],
  ['Ranga', { hp: 45, atk: 8, arm: 0, ep: 9875, lvl: 2, loy: 80, role: 'beast' }, 388, 'B'],
  ['Falmuth knight', { hp: 50, atk: 10, arm: 20, ep: 2650 }, 638, 'A'],
  ['knight spider', { hp: 90, atk: 22, arm: 8, ep: 10000, role: 'beast' }, 1006, 'A'],
  ['Orc Lord', { hp: 200, atk: 30, arm: 0, ep: 85000 }, 2352, 'Special A']
]
for (const [name, unit, cp, rank] of sheets) {
  assert.equal(F.cp(unit), cp, `${name} CP`)
  assert.equal(F.rank(cp), rank, `${name} rank`)
}
// Gobta in full: hp 21.6, atk 7.862, EHP 38.57, AURA 1.150.
const g = F.sheet({ hp: 20, atk: 7, arm: 11, ep: 1750, lvl: 3, loy: 60 })
near(g.hp, 21.6, 1e-9, 'Gobta hp')
near(g.atk, 7.8624, 1e-4, 'Gobta atk')
near(g.ehp, 38.571, 1e-3, 'Gobta EHP')
near(g.aura, 1.150, 1e-3, 'Gobta AURA')

// §3.5 example 1: three Gobtas and Ranga against a bandit camp of 5 (ground 1.10).
const sA = F.strength([200, 200, 200, 388], {})
const sB = F.strength([162, 162, 162, 162, 162], { ground: 1.1 })
near(sA, 1136.2, 0.05, 'patrol S')
near(sB, 1069.2, 0.05, 'camp S')
assert.equal(Math.round(100 * F.chance(sA, sB)), 53, 'patrol p')
assert.equal(Math.round(100 * F.chance(F.strength([200, 200, 200, 388], { lead: true }), sB)), 58, 'patrol p with a General')
assert.equal(Math.round(100 * F.chance(F.strength([200, 200, 200, 388], { supply: 'unpaid' }), sB)), 42, 'patrol p without supplies')
const l = F.losses(sA, sB, 0.5)
near(l.q, 0.941, 1e-3, 'q')
near(l.win, 0.266, 1e-3, 'L_win')
near(l.win * 111.6, 29.6, 0.05, 'winner hp lost')
near(l.lose, 0.518, 1e-3, 'L_los')
assert.equal(Math.round(l.lose * 5), 3, 'camp stock lost')

// §3.5 example 2: a garrison of two Gobtas with a Guard post (COH 1.05, ground 1.10 + 0.10) against an orc band of 6.
const gar = F.strength([200, 200], { ground: 1.2 }) // COH 1.05 for two, ground 1.10 + 0.10 (Guard post)
const orcs = F.strength([77, 77, 77, 77, 77, 77], {})
near(gar, 504, 0.01, 'garrison S')
near(orcs, 577.5, 0.01, 'orc band S')
assert.equal(Math.round(100 * F.chance(gar, orcs)), 43, 'garrison p')

// §3.5 example 3: a level 4 Envoy-office holder with loyalty 70 on a level 3 job.
near(F.expedition({ lvl: 4, jobLvl: 3, office: true, loy: 70 }), 0.68, 1e-9, 'expedition p')

// §3.6 conversion: orcs at 28, 14, 9 hp against Gobta at 9 hp and two fresh Gobtas after a logout.
const orcHp = [28, 14, 9].map(h => F.cp({ hp: 28, atk: 1.5, arm: 0, ep: 2000, hpNow: h }))
assert.deepEqual(orcHp, [77, 54, 44], 'wounded orcs')
const hurt = F.cp({ hp: 20, atk: 7, arm: 11, ep: 1750, lvl: 3, loy: 60, hpNow: 9 })
assert.equal(hurt, 129, 'wounded Gobta')
const sOrcs = F.strength(orcHp, {})
const sMine = F.strength([hurt, 200, 200], { supply: 'logout' })
near(sOrcs, 192.5, 0.01, 'orcs S')
near(sMine, 523.71, 0.01, 'own S')
assert.equal(Math.round(100 * F.chance(sMine, sOrcs)), 88, 'conversion p')

// Properties.
for (const [a, b] of [[100, 300], [500, 500], [1136, 1069], [10, 2000]]) {
  const unclamped = { ...F.DEFAULTS, p_min: 0, p_max: 1 }
  near(F.chance(a, b, unclamped) + F.chance(b, a, unclamped), 1, 1e-12, `p(${a},${b}) + p(${b},${a})`)
}
const base = { hp: 20, atk: 4, arm: 4, ep: 2000, lvl: 2, loy: 50 }
for (const [k, more] of [['hp', 30], ['atk', 6], ['arm', 8], ['ep', 8000], ['lvl', 5], ['loy', 90]]) {
  const s0 = F.sheet(base)
  const s1 = F.sheet({ ...base, [k]: more })
  assert.ok(s1.ehp * s1.dps * s1.aura ** 2 > s0.ehp * s0.dps * s0.aura ** 2, `CP rises with ${k}`)
}
assert.ok(F.cp({ hp: 20, atk: 4, arm: 4, ep: 2000, stance: 'wedge' }) !== F.cp({ hp: 20, atk: 4, arm: 4, ep: 2000 }), 'a stance changes the sheet')
for (const [w, s, u] of [[1000, 999, 1], [1000, 10, 0], [1000, 1000, 0.5], [300, 299, 1]]) {
  const x = F.losses(w, s, u)
  assert.ok(x.win > 0 && x.win <= 1 && x.lose > 0 && x.lose <= 1, `losses within the pool (${w}, ${s}, ${u})`)
}
assert.equal(F.rank(2400), 'S', 'top rank')
assert.equal(F.cp({ hp: 12, atk: 1, arm: 0 }), F.cp({ hp: 12, atk: 1, arm: 0, ep: 1000 }), 'missing EP = default_ep')
console.log('battle formula: all vectors ok')
