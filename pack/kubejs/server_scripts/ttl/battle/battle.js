// priority: 61
// The auto resolver (GD-B3, world/build/GRAND_DESIGN.md §3.5, §3.7 X3 X5 X14; data design/data/battle.toml [cp] [resolve]
// [fate] [samples] [[force]]). Built on battle/formula.js (GD-B3a: the same CP the live fight has, GR4) and the roster
// (subs/subs.js: a soul's subordinates, their base sheet, level, loyalty, stance).
//
//   S_A    = scale x sqrt(HP_A x D_A) x LEAD x GROUND x SUPPLY   (formula v2 26/11/2026, formula.battle: HP_A the side's current
//                                                        hp x AURA, D_A its damage per swing window on THIS enemy with
//                                                        vanilla armour and the i-frame crowd rule; LEAD 1.10 when the force
//                                                        holds the General office holder, SO-S1; GROUND the defending
//                                                        force's row; SUPPLY paid 1.00, unpaid 0.80, after a combat logout 0.90)
//   p_A    = clamp(S_A^p_exp / (S_A^p_exp + S_B^p_exp), p_min, p_max)        ([cp] knobs, calibrated by live spars)
//   win    = u1 < p_A; u1, u2, u3.. from seed = hash(battle id, ttl.battle.salt) (GR8, X3: no cancel, no reroll)
//   q      = S_loser / S_winner; L_win = clamp(0.30 q^2, 0.03, 0.60) x (0.85 + 0.30 u2); L_los = clamp(0.80 - 0.30 q, 0.45, 0.80)
// Lost hp is handed out in stance order (Line and Guard: highest armour first; Wedge: highest attack first; Skirmish: each
// unit at most [resolve] skirmish_cap of its hp, then it leaves). A unit at 0 is DOWNED and rolls the fate table ([fate],
// the next draws: fallen or injured). Enemy losses change the world state a live fight would: a camp force (`camp`) loses
// round(share x n) of its enemies.toml stock and, beaten, sleeps routed_hours (world/enemies.js +lines); an abstract force
// (`stock`) keeps its own stock in ttl.battle.stock. Survivors get xp ([resolve] xp_k x clamp(S_enemy / S_own), none above
// xp_cut odds), loyalty moves ([resolve] loyalty). Every fight is logged in ttl.battle.log (ring of log_size: the plan, the
// draws, the outcome) and can be replayed from it (`ttl battle test replay`, same id = same result).
// PREVIEW (before any commit; closed form): the win chance, the downed count for u2 = 0 and 1 (a win), the supply cost and
// the fate context ("may die" for dangerous). Supplies are charged at commit (a sink); the sheet is frozen at commit (X5).
// X14: a force with `boss = true` is never auto-resolved.
// Enemy sheets: an Easy NPC archetype (enemies.toml) = health, damage + [resolve] weapons bonus of its main hand, armour,
// EP [cp] default_ep; a Tensura type = the sample cache ttl.battle.samples (`/ttl battle sample <type>`: 5 summoned in the
// probe cell, read, discarded; `ver` the Tensura version, so an update resamples), else the [samples] fallback row.
//
// API: TtlBattle.plan(server, player, forceId, opts {squad, ids, supply, nosupply}) -> {ok, why, ...} · preview(plan) -> text ·
//      resolve(server, player, forceId, opts) -> {id, out, plan} · compute(plan, draws) (pure) · replay(server, id) ·
//      log(server) · entry(server, id|'last') · forces() · force(id) · stockOf(server, force) · sample(server, type, cb)
// Server persistentData: ttl.battle.log (JSON ring), ttl.battle.seq (int), ttl.battle.salt (string), ttl.battle.samples
// (JSON {type: {hp, atk, arm, ep, n, ver, at}}), ttl.battle.stock (JSON {forceId: {stock, until}}), ttl.battle.testdraws
// (JSON [u1, u2, ...]: the next fight's draws, test hook).
const TtlBattle = {
  LOG: 'ttl.battle.log',
  SEQ: 'ttl.battle.seq',
  SALT: 'ttl.battle.salt',
  SAMPLES: 'ttl.battle.samples',
  STOCK: 'ttl.battle.stock',
  TESTDRAWS: 'ttl.battle.testdraws',
  H: 3600000,

  conf() {
    return TtlData.battle || {}
  },

  res() {
    return this.conf().resolve || {}
  },

  cfg() {
    return TtlBattleFormula.cfgOf(this.conf().cp)
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  forces() {
    return this.conf().force || []
  },

  force(id) {
    var out = null
    this.forces().forEach(f => { if (String(f.id) === String(id)) out = f })
    return out
  },

  json(server, key, dflt) {
    try {
      var raw = String(server.persistentData.getString(key) || '')
      return raw ? JSON.parse(raw) : dflt
    } catch (e) {
      console.error(`[ttl] battle: ${key} unreadable, starting over: ${e}`)
      return dflt
    }
  },

  put(server, key, v) {
    server.persistentData.putString(key, JSON.stringify(v))
  },

  // ---- enemy sheets ---------------------------------------------------------------------------------------------------

  archetype(id) {
    var out = null
    ;(((TtlData.enemies || {}).archetype) || []).forEach(a => { if (String(a.id) === String(id)) out = a })
    return out
  },

  // An Easy NPC archetype's sheet. Formula v2.1 (Wave 7b): a melee Easy NPC fights as role npc ([cp] rates.npc, focus.npc,
  // p_exp_role.npc: it swings seldom, turns on whoever hit it last and its fights are less certain).
  npcSheet(id) {
    var a = this.archetype(id)
    if (!a) return null
    var bonus = this.num((this.res().weapons || {})[String(a.main || '')], 0)
    return { hp: this.num(a.health, 20), atk: this.num(a.damage, 1) + bonus, arm: this.num(a.armor, 0), ep: this.num(this.cfg().default_ep, 1000), role: a.ranged ? 'ranged' : 'npc' }
  },

  typeSheet(server, type) {
    var live = this.json(server, this.SAMPLES, {})[String(type)]
    var row = live && live.hp ? live : (this.conf().samples || {})[String(type)]
    if (!row) return null
    var kind = TtlSub.kindOf(type)
    return { hp: this.num(row.hp, 1), atk: this.num(row.atk, 0), arm: this.num(row.arm, 0), ep: this.num(row.ep, 1000), role: kind ? String(kind.role) : String(TtlSub.conf().beast_role || 'beast') }
  },

  unitSheet(server, u) {
    return u.npc ? this.npcSheet(u.npc) : this.typeSheet(server, u.type)
  },

  campDef(id) {
    var out = null
    ;(((TtlData.enemies || {}).camp) || []).forEach(c => { if (String(c.id) === String(id)) out = c })
    return out
  },

  // The current stock of a force: {stock, full, routed (ms or 0)}.
  stockOf(server, f) {
    var now = Date.now()
    if (f.camp && typeof TtlEnemies !== 'undefined') {
      var c = this.campDef(f.camp)
      var s = TtlEnemies.state(server)[String(f.camp)] || {}
      return { stock: this.num(s.stock, this.num(c && c.count, 0)), full: this.num(c && c.count, 0), routed: this.num(s.routed, 0) > now ? Number(s.routed) : 0 }
    }
    var full = 0
    ;(f.units || []).forEach(u => { full += Number(u.n || 1) })
    if (f.stock === undefined) return { stock: full, full: full, routed: 0 }
    var rec = this.json(server, this.STOCK, {})[String(f.id)]
    if (!rec || this.num(rec.until, 0) <= now) return { stock: this.num(f.stock, full), full: this.num(f.stock, full), routed: 0 }
    return { stock: this.num(rec.stock, 0), full: this.num(f.stock, full), routed: rec.routed ? Number(rec.until) : 0 }
  },

  // A camp's mix scaled to n: the largest remainders first (dwarven_road_south 4 of {bandit 3, highwayman 1}).
  scaleMix(mix, n) {
    var keys = Object.keys(mix || {})
    var w = keys.reduce((a, k) => a + Number(mix[k]), 0)
    if (!w || n <= 0) return []
    var rows = keys.map(k => ({ k: k, x: (Number(mix[k]) * n) / w }))
    rows.forEach(r => { r.n = Math.floor(r.x) })
    var left = n - rows.reduce((a, r) => a + r.n, 0)
    rows.slice().sort((p, q) => (q.x - q.n) - (p.x - p.n)).forEach(r => {
      if (left > 0) {
        r.n++
        left--
      }
    })
    var out = []
    rows.forEach(r => { for (var i = 0; i < r.n; i++) out.push({ npc: r.k }) })
    return out
  },

  // The enemy units of a force now: [{key, cp, hp}] (sheets frozen into the plan).
  enemy(server, f) {
    var st = this.stockOf(server, f)
    var list = []
    if (f.camp) {
      var c = this.campDef(f.camp)
      list = this.scaleMix(c ? c.mix : {}, st.stock)
    } else (f.units || []).forEach(u => { for (var i = 0; i < Number(u.n || 1); i++) list.push(u.npc ? { npc: u.npc } : { type: u.type }) })
    if (f.stock !== undefined || f.camp) list = list.slice(0, Math.max(0, st.stock))
    var cfg = this.cfg()
    var self = this
    return list.map(u => {
      var sh = self.unitSheet(server, u)
      if (!sh) throw `force ${f.id}: no sheet for ${u.npc || u.type}`
      var full = TtlBattleFormula.sheet({ hp: sh.hp, atk: sh.atk, arm: sh.arm, ep: sh.ep, role: sh.role }, cfg)
      return { key: String(u.npc || u.type), cp: full.cp, hp: full.hp, arm: full.arm, atk: full.atk, rate: full.rate, aura: full.aura, role: full.role }
    })
  },

  // ---- the roster side ------------------------------------------------------------------------------------------------

  eligible(x, now) {
    if (x.st === 'fallen' || x.unsustained || x.st === 'away') return false
    if (x.st === 'injured' && Number(x.until) > now) return false
    return true
  },

  unitOf(x) {
    var cfg = this.cfg()
    var u = TtlSub.unitSheet(x) // GD-T3: a pair's sheet on its mount
    var sh = TtlBattleFormula.sheet({ hp: u.hp, atk: u.atk, arm: u.arm, ep: u.ep, lvl: u.lvl, loy: u.loy, role: u.role, stance: x.stance, hpNow: u.hpNow }, cfg)
    return { id: Number(x.id), name: String(x.tname), cp: TtlSub.cpOf(x), hp: sh.hpNow, max: sh.hp, arm: sh.arm, atk: sh.atk, rate: sh.rate, aura: sh.aura, role: sh.role, stance: String(x.stance || 'line') }
  },

  side(server, uuid, opts) {
    var now = Date.now()
    var self = this
    return TtlSub.list(server, uuid).filter(x => {
      if (!self.eligible(x, now) && !(opts.away && x.st === 'away')) return false
      if (x.pair && x.pair.as === 'rider') return false // GD-T3: a rider fights as part of its mount's pair
      if (opts.ids && opts.ids.indexOf(Number(x.id)) < 0) return false
      if (opts.squad && opts.squad !== 'all' && String(x.squad || 'a') !== String(opts.squad)) return false
      return true
    })
  },

  // The General office (SO-S1) in the force: LEAD.
  lead(server, entries) {
    if (typeof TtlOffice === 'undefined') return false
    try {
      return entries.some(x => TtlOffice.holderEffect(server, x, 'lead', false))
    } catch (e) {
      console.warn(`[ttl] battle: office lead unread: ${e}`)
      return false
    }
  },

  // ---- plan and preview -----------------------------------------------------------------------------------------------

  plan(server, player, forceId, opts) {
    return this.planFor(server, TtlSub.uid(player), forceId, opts)
  },

  // The same plan for an owner by uuid (SO-S2 expeditions and GD-T13b standing orders plan and resolve while the owner may
  // be offline).
  planFor(server, uuid, forceId, opts) {
    opts = opts || {}
    var f = this.force(forceId)
    if (!f) return { ok: false, why: 'unknown', text: `No force ${forceId}.` }
    if (f.boss) return { ok: false, why: 'refused', text: `${f.title} is not fought by the numbers: it must be met in person.` }
    var entries = this.side(server, uuid, opts)
    if (!entries.length) return { ok: false, why: 'empty', text: 'None of your subordinates can march.' }
    var st = this.stockOf(server, f)
    var b = this.enemy(server, f)
    if (!b.length) return { ok: false, why: 'routed', text: `${f.title} is routed and empty for now.` }
    var a = entries.map(x => TtlBattle.unitOf(x))
    var cfg = this.cfg()
    var hours = this.num(f.hours, this.num(this.res().hours, 1))
    var cost = Math.round(this.num(this.res().supply_per_unit_hour, 2) * a.length * hours)
    var supply = opts.supply || (opts.nosupply ? 'unpaid' : 'paid')
    var lead = !!opts.lead || this.lead(server, entries)
    // Formula v2: each side's S is against THIS enemy (armour against the other side's blows, the i-frame crowd rule).
    var fight = TtlBattleFormula.battle(a, b, { lead: lead, ground: this.num(opts.ground, 1), supply: supply }, { ground: this.num(f.ground, 1) }, cfg) // GD-B4: a garrison's ground
    var sA = fight.sA
    var sB = fight.sB
    var p = fight.p
    return { ok: true, force: String(f.id), title: String(f.title), ctx: String(f.context || 'normal'), a: a, b: b, sA: sA, sB: sB, p: p, cost: cost,
      groundA: this.num(opts.ground, 1), supply: supply, lead: lead, hours: hours, stock: st.stock, owner: uuid, cpA: a.reduce((s, u) => s + u.cp, 0), cpB: b.reduce((s, u) => s + u.cp, 0) }
  },

  pct(p) {
    return Math.round(Number(p) * 100)
  },

  // Downed units for a win at u2 = 0 and u2 = 1: [lo, hi].
  downRange(plan) {
    var self = this
    var at = u2 => self.compute(plan, [0, u2], { win: true }).units.filter(u => u.down).length
    var x = at(0)
    var y = at(1)
    return [Math.min(x, y), Math.max(x, y)]
  },

  preview(plan) {
    if (!plan.ok) return plan.text
    var r = this.downRange(plan)
    var bronze = typeof TtlEcon !== 'undefined' ? TtlEcon.text(plan.cost) : `${plan.cost} bronze`
    return `${this.pct(plan.p)}% · ${r[0]} to ${r[1]} down · ${bronze} supplies${plan.supply === 'paid' ? '' : ' (unpaid: x0.80)'} · ${plan.ctx === 'dangerous' ? 'dangerous: may die' : plan.ctx}`
  },

  // ---- the seeded draws -----------------------------------------------------------------------------------------------

  imul(a, b) {
    var ah = (a >>> 16) & 0xffff
    var al = a & 0xffff
    var bh = (b >>> 16) & 0xffff
    var bl = b & 0xffff
    return (al * bl + (((ah * bl + al * bh) << 16) >>> 0)) | 0
  },

  hash(text) {
    var h = 2166136261
    var s = String(text)
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i)
      h = this.imul(h, 16777619)
    }
    return h >>> 0
  },

  // mulberry32 from the hash of the battle id and the server's salt.
  draws(server, id, n) {
    var salt = String(server.persistentData.getString(this.SALT) || '')
    if (!salt) {
      salt = String(Math.floor(Math.random() * 1e9)) + String(Date.now() % 100000)
      server.persistentData.putString(this.SALT, salt)
    }
    var a = this.hash(`${id}:${salt}`)
    var out = []
    for (var i = 0; i < n; i++) {
      a = (a + 0x6d2b79f5) | 0
      var t = this.imul(a ^ (a >>> 15), 1 | a)
      t = (t + this.imul(t ^ (t >>> 7), 61 | t)) ^ t
      out.push(((t ^ (t >>> 14)) >>> 0) / 4294967296)
    }
    return out
  },

  // ---- the outcome (pure) ---------------------------------------------------------------------------------------------

  // plan + draws -> {win, q, shareA, shareB, units: [{id, before, after, down, fate {fallen, hours, ctx}, xp}], killed}.
  // force.win (preview only) fixes the result.
  compute(plan, draws, force) {
    var cfg = this.cfg()
    var res = this.res()
    var u1 = this.num(draws[0], 0.5)
    var u2 = this.num(draws[1], 0.5)
    var win = force && force.win !== undefined ? !!force.win : u1 < plan.p
    var L = TtlBattleFormula.losses(win ? plan.sA : plan.sB, win ? plan.sB : plan.sA, u2, cfg)
    var shareA = win ? L.win : L.lose
    var shareB = win ? L.lose : L.win
    var units = plan.a.map(u => ({ id: u.id, name: u.name, before: u.hp, after: u.hp, arm: u.arm, atk: u.atk, stance: u.stance, down: false, left: false, fate: null, xp: 0 }))
    var total = units.reduce((s, u) => s + u.before, 0)
    var lost = shareA * total
    var stances = {}
    units.forEach(u => { stances[u.stance] = (stances[u.stance] || 0) + 1 })
    var main = Object.keys(stances).sort((p, q) => stances[q] - stances[p])[0] || 'line'
    var order = units.slice().sort((p, q) => (main === 'wedge' ? q.atk - p.atk : q.arm - p.arm) || p.id - q.id)
    var cap = this.num(res.skirmish_cap, 0.65)
    order.forEach(u => {
      if (lost <= 1e-9) return
      var room = u.stance === 'skirmish' ? Math.max(0, cap * u.before) : u.after
      var take = Math.min(room, lost)
      u.after = Math.max(0, u.after - take)
      lost -= take
      if (u.stance === 'skirmish' && take >= room - 1e-9) u.left = true
      if (u.after <= 1e-6) {
        u.after = 0
        u.down = true
      }
    })
    var fateConf = (this.conf().fate || {})[plan.ctx] || { fallen: 0, hours: 24 }
    var k = 2
    var self = this
    units.forEach(u => {
      if (!u.down) return
      var d = self.num(draws[k++], 0.5)
      u.fate = { fallen: Number(fateConf.fallen || 0) > 0 && d < Number(fateConf.fallen), hours: Number(fateConf.hours || 24), ctx: plan.ctx }
    })
    var ratio = plan.sA > 0 ? plan.sB / plan.sA : 1
    var xp = plan.p > this.num(res.xp_cut, 0.9) ? 0 : Math.round(this.num(res.xp_k, 10) * TtlBattleFormula.clamp(ratio, this.num(res.xp_min, 0.2), this.num(res.xp_max, 2)))
    units.forEach(u => { if (!u.down) u.xp = xp })
    var r4 = x => Math.round(x * 10000) / 10000
    return {
      win: win, p: r4(plan.p), q: r4(L.q), shareA: r4(shareA), shareB: r4(shareB),
      units: units.map(u => ({ id: u.id, name: u.name, before: r4(u.before), after: r4(u.after), down: u.down, left: u.left, fate: u.fate, xp: u.xp })),
      killed: Math.min(plan.b.length, Math.round(shareB * plan.b.length)), routed: win
    }
  },

  // ---- commit ---------------------------------------------------------------------------------------------------------

  testDraws(server) {
    var d = this.json(server, this.TESTDRAWS, null)
    if (d && d.length) {
      server.persistentData.putString(this.TESTDRAWS, '')
      return d.map(Number)
    }
    return null
  },

  resolve(server, player, forceId, opts) {
    opts = opts || {}
    var pre = this.plan(server, player, forceId, opts)
    if (!pre.ok) throw pre.text
    var uuid = pre.owner
    // The squad marches out: the awake ones are stowed (their sheet frozen into the record: X5).
    pre.a.forEach(u => {
      var x = TtlSub.entry(TtlSub.record(server, uuid), u.id)
      if (x && x.st === 'awake') {
        var r = TtlSub.stow(server, uuid, u.id, { force: true, why: 'marched out' })
        if (!r.ok) console.warn(`[ttl] battle: #${u.id} could not be stowed to march (${r.why})`)
      }
    })
    var supply = 'unpaid'
    if (!opts.nosupply && typeof TtlEcon !== 'undefined' && pre.cost > 0 && TtlEcon.canPay(player, pre.cost)) {
      if (TtlEcon.charge(server, player, pre.cost, 'battle:supplies')) supply = 'paid'
    } else if (!opts.nosupply && pre.cost <= 0) supply = 'paid'
    var plan = this.plan(server, player, forceId, { squad: opts.squad, ids: pre.a.map(u => u.id), supply: supply, lead: opts.lead })
    if (!plan.ok) throw plan.text
    var id = Number(server.persistentData.getInt(this.SEQ) || 0) + 1
    server.persistentData.putInt(this.SEQ, id)
    var forced = this.testDraws(server)
    var draws = forced || this.draws(server, id, 2 + plan.a.length + 2)
    var out = this.compute(plan, draws)
    this.apply(server, uuid, plan, out)
    var entry = { id: id, t: Date.now(), o: uuid, n: String(player.username), force: plan.force, plan: plan, draws: draws, forced: !!forced, out: out }
    var log = this.log(server)
    log.push(entry)
    var max = this.num(this.res().log_size, 200)
    while (log.length > max) log.shift()
    this.put(server, this.LOG, log)
    var downs = out.units.filter(u => u.down)
    var fell = downs.filter(u => u.fate && u.fate.fallen)
    var what = `${out.win ? 'won' : 'lost'} against ${plan.title} (${this.pct(plan.p)}%): ${downs.length} down${fell.length ? `, ${fell.length} fallen` : ''}, ${out.killed} of the enemy beaten`
    console.info(`[ttl] battle: #${id} ${player.username} vs ${plan.force}: S ${Math.round(plan.sA)} vs ${Math.round(plan.sB)}, p ${out.p}, draws ${draws.slice(0, 2).map(d => Math.round(d * 1000) / 1000).join('/')}${forced ? ' (test)' : ''} -> ${out.win ? 'win' : 'loss'}, ${downs.length} down, ${fell.length} fallen, killed ${out.killed}, supply ${plan.supply}`)
    player.tell((out.win ? Text.gold : Text.red)(`Battle #${id}: your force ${what}.`))
    if (typeof TtlAway !== 'undefined') try { TtlAway.note(server, uuid, 'battle', { name: `Battle #${id}`, what: what }, { key: `battle:${id}` }) } catch (e) { console.error(`[ttl] battle: away note failed: ${e}`) }
    return { id: id, out: out, plan: plan }
  },

  // A fight from a plan made earlier (SO-S2: the plan frozen at dispatch, X5), for an owner who may be offline: the seeded
  // draws of a new battle id (or the test draws), the outcome applied to the roster and the force, logged. {id, out}.
  fight(server, uuid, plan, opts) {
    opts = opts || {}
    var id = Number(server.persistentData.getInt(this.SEQ) || 0) + 1
    server.persistentData.putInt(this.SEQ, id)
    var forced = this.testDraws(server)
    var draws = forced || this.draws(server, id, 2 + plan.a.length + 2)
    var out = this.compute(plan, draws)
    this.apply(server, uuid, plan, out)
    var entry = { id: id, t: Date.now(), o: uuid, n: String(opts.name || uuid), force: plan.force, plan: plan, draws: draws, forced: !!forced, out: out, why: String(opts.why || '') }
    var log = this.log(server)
    log.push(entry)
    var max = this.num(this.res().log_size, 200)
    while (log.length > max) log.shift()
    this.put(server, this.LOG, log)
    var downs = out.units.filter(u => u.down)
    var fell = downs.filter(u => u.fate && u.fate.fallen)
    console.info(`[ttl] battle: #${id} ${entry.n} vs ${plan.force}${opts.why ? ` (${opts.why})` : ''}: S ${Math.round(plan.sA)} vs ${Math.round(plan.sB)}, p ${out.p}, draws ${draws.slice(0, 2).map(d => Math.round(d * 1000) / 1000).join('/')}${forced ? ' (test)' : ''} -> ${out.win ? 'win' : 'loss'}, ${downs.length} down, ${fell.length} fallen, killed ${out.killed}, supply ${plan.supply}`)
    return { id: id, out: out }
  },

  xpNext(lvl) {
    return Math.round(this.num(this.res().xp_base, 50) * Math.pow(Number(lvl), this.num(this.res().xp_exp, 1.5)))
  },

  // The outcome changes the roster and the enemy's stock.
  apply(server, uuid, plan, out) {
    var rec = TtlSub.record(server, uuid)
    var lc = this.res().loyalty || {}
    var cap = TtlSub.num(TtlSub.part('level').cap_without_rite, 5)
    var self = this
    var falls = []
    var downs = []
    out.units.forEach(u => {
      var x = TtlSub.entry(rec, u.id)
      if (!x) return
      x.stats = x.stats || {}
      if (out.win) x.stats.wins = Number(x.stats.wins || 0) + 1
      else x.stats.losses = Number(x.stats.losses || 0) + 1
      if (u.down) {
        if (u.fate && u.fate.fallen) falls.push(u.id)
        else downs.push(u)
        return
      }
      x.hpNow = u.after >= u.before - 1e-6 && (x.hpNow === null || x.hpNow === undefined) ? null : u.after
      if (out.win) x.loy = TtlSub.clampLoy(Number(x.loy) + self.num(lc.won, 2))
      x.xp = Number(x.xp || 0) + Number(u.xp || 0)
      while (x.lvl < (x.rite ? TtlSub.num(TtlSub.part('level').max, 10) : cap) && x.xp >= self.xpNext(x.lvl)) { // GD-T11: the rite lifts the cap
        x.xp -= self.xpNext(x.lvl)
        x.lvl++
        console.info(`[ttl] battle: #${x.id} ${x.tname} reached level ${x.lvl}`)
      }
    })
    TtlSub.save(server, uuid, rec)
    downs.forEach(u => TtlSub.afterDown(server, uuid, u.id, u.fate, `battle vs ${plan.force}`, 0))
    falls.forEach(id => {
      var r2 = TtlSub.record(server, uuid)
      var x2 = TtlSub.entry(r2, id)
      if (x2) {
        x2.stats = x2.stats || {}
        x2.stats.downs = Number(x2.stats.downs || 0) + 1
        TtlSub.save(server, uuid, r2)
      }
      TtlSub.fall(server, uuid, id, `battle vs ${plan.force}`)
    })
    this.takeStock(server, this.force(plan.force), out)
  },

  takeStock(server, f, out) {
    if (!f) return
    var now = Date.now()
    var hold = this.num(this.res().routed_hours, 12) * this.H
    if (f.camp && typeof TtlEnemies !== 'undefined') {
      var st = TtlEnemies.state(server)
      var s = st[String(f.camp)]
      if (!s) return
      s.stock = Math.max(0, Number(s.stock) - out.killed)
      if (out.routed) {
        s.routed = now + hold
        s.regen = s.routed
      } else if (out.killed && !s.regen) s.regen = now + Number((this.campDef(f.camp) || {}).regen_minutes || 8) * 60000
      TtlEnemies.save(server, st)
      return
    }
    if (f.stock === undefined) return
    var all = this.json(server, this.STOCK, {})
    var cur = this.stockOf(server, f)
    all[String(f.id)] = { stock: Math.max(0, cur.stock - out.killed), until: now + hold, routed: !!out.routed }
    this.put(server, this.STOCK, all)
  },

  // ---- the log --------------------------------------------------------------------------------------------------------

  log(server) {
    var l = this.json(server, this.LOG, [])
    return Array.isArray(l) ? l : []
  },

  entry(server, ref) {
    var l = this.log(server)
    if (!l.length) return null
    if (ref === 'last' || ref === undefined) return l[l.length - 1]
    for (var i = 0; i < l.length; i++) if (Number(l[i].id) === Number(ref)) return l[i]
    return null
  },

  // X3: the same id and the same plan give the same outcome. '' when the stored outcome is reproduced, else what differs.
  replay(server, ref) {
    var e = this.entry(server, ref)
    if (!e) throw `no battle ${ref}`
    var draws = e.forced ? e.draws : this.draws(server, e.id, e.draws.length)
    var same = JSON.stringify(draws) === JSON.stringify(e.draws)
    var out = this.compute(e.plan, draws)
    var a = JSON.stringify(out)
    var b = JSON.stringify(e.out)
    if (!same) return `draws differ (${JSON.stringify(draws.slice(0, 2))} vs ${JSON.stringify(e.draws.slice(0, 2))})`
    return a === b ? '' : `outcome differs: ${a.substring(0, 200)} vs ${b.substring(0, 200)}`
  },

  lines(e) {
    var o = e.out
    return [
      `Battle #${e.id} · ${e.n} vs ${e.plan.title} (${e.force}) · ${new Date(Number(e.t)).toISOString().substring(0, 16)} UTC`,
      `  S ${Math.round(e.plan.sA)} (CP ${e.plan.cpA}, ${e.plan.a.length} units${e.plan.lead ? ', led by the General' : ''}, supplies ${e.plan.supply}) vs ${Math.round(e.plan.sB)} (CP ${e.plan.cpB}, ${e.plan.b.length})`,
      `  p ${this.pct(o.p)}% · draws ${e.draws.slice(0, 2).map(d => Math.round(d * 1000) / 1000).join(' / ')}${e.forced ? ' (test)' : ''} · ${o.win ? 'WIN' : 'LOSS'} · lost ${Math.round(o.shareA * 100)}% of hp · enemy -${o.killed}`,
      `  ${o.units.map(u => `${u.name} ${Math.round(u.before * 10) / 10}->${Math.round(u.after * 10) / 10}${u.down ? (u.fate && u.fate.fallen ? ' FALLEN' : ` down (${u.fate ? u.fate.hours : '?'} h)`) : ''}${u.xp ? ` +${u.xp} xp` : ''}`).join(' · ')}`
    ]
  },

  // ---- the sample cache -----------------------------------------------------------------------------------------------

  tensuraVersion() {
    try {
      return String(Platform.getInfo('tensura').version)
    } catch (e) {
      return '?'
    }
  },

  // Summons n of a type in the probe cell (x 0, z -3000, y 150; forceloaded for the read), reads their sheets after 40
  // ticks, discards them and stores the mean. cb(result | error text).
  sample(server, type, cb) {
    var n = 5
    var tag = 'ttl.battle.sample'
    TtlCmd.run(server, 'execute in minecraft:overworld run forceload add 0 -3000')
    TtlCmd.run(server, `kill @e[tag=${tag}]`)
    for (var i = 0; i < n; i++) {
      var r = TtlCmd.attempt(server, `execute in minecraft:overworld run summon ${type} ${i * 2} 151 -3000 {Tags:["${tag}"],NoAI:1b,PersistenceRequired:1b,Invulnerable:1b}`)
      if (!r.result) {
        cb(`summon failed: ${r.error}`)
        return
      }
    }
    var self = this
    server.scheduleInTicks(40, () => {
      try {
        var rows = []
        server.getLevel('minecraft:overworld').getEntities().forEach(e => {
          if (!e.getTags().contains(tag) || !e.isAlive()) return
          var id = 9000000 + rows.length
          e.addTag(`ttl.sid.${id}`)
          rows.push({ hp: TtlSub.attr(server, id, 'minecraft:generic.max_health'), atk: TtlSub.attr(server, id, 'minecraft:generic.attack_damage'), arm: TtlSub.attr(server, id, 'minecraft:generic.armor'), ep: TtlSub.ep(e) })
        })
        TtlCmd.run(server, `kill @e[tag=${tag}]`)
        TtlCmd.run(server, 'execute in minecraft:overworld run forceload remove 0 -3000')
        if (!rows.length) {
          cb('no sample could be read')
          return
        }
        var mean = k => Math.round((rows.reduce((s, r) => s + Number(r[k]), 0) / rows.length) * 100) / 100
        var row = { hp: mean('hp'), atk: mean('atk'), arm: mean('arm'), ep: mean('ep'), n: rows.length, ver: self.tensuraVersion(), at: Date.now() }
        var all = self.json(server, self.SAMPLES, {})
        all[String(type)] = row
        self.put(server, self.SAMPLES, all)
        console.info(`[ttl] battle: sampled ${type}: ${JSON.stringify(row)}`)
        cb(row)
      } catch (e) {
        cb(`sampling failed: ${e}`)
      }
    })
  },

  // A Tensura update changes `ver`: the old samples are dropped at load, so the next sample run reads the new mobs.
  checkSamples(server) {
    var all = this.json(server, this.SAMPLES, {})
    var ver = this.tensuraVersion()
    var keep = {}
    var dropped = 0
    Object.keys(all).forEach(k => {
      if (String(all[k].ver) === ver) keep[k] = all[k]
      else dropped++
    })
    if (dropped) {
      this.put(server, this.SAMPLES, keep)
      console.info(`[ttl] battle: ${dropped} samples of another Tensura version dropped`)
    }
  }
}

TtlBattle.started = false
ServerEvents.tick(event => {
  if (TtlBattle.started) return
  TtlBattle.started = true
  try {
    TtlBattle.checkSamples(event.server)
  } catch (e) {
    console.error(`[ttl] battle: sample check failed: ${e}`)
  }
})
