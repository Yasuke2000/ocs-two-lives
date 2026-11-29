// priority: 90
// The one stat model (GD-B3a, world/build/GRAND_DESIGN.md §3.2 + §3.5; formula v2.1 27/11/2026): pure functions, no KubeJS
// globals, so the same file runs in KubeJS (TtlBattleFormula) and in node (tests/battle_formula.js, golden vectors of §3.3
// and the examples of §3.5-3.6). Every constant is a knob in design/data/battle.toml [cp] (TtlData.battle.cp); DEFAULTS
// mirror that table (tests/test_battle_formula.py checks they agree) and stand in when a knob is missing.
//
// Formula v2 (26/11/2026, calibrated against live spars: world/build/receipts/cp_calibration.json). v1 summed CP with a
// numbers bonus (Lanchester's square law); real Minecraft fights do not work that way. Tensura's melee mobs swing every
// 5-10 ticks and a target is immune for 10 ticks after a hit (vanilla i-frames), so ONE attacker already lands about all
// the blows a target can take: a second attacker on the same target adds little, a crowd adds bodies (hp), not damage.
// Armour is vanilla and depends on the blow (a weak blow loses more of itself to armour than a strong one).
// v2.1 (27/11/2026, Wave 7b spars): Easy NPC enemies (role npc) swing every 2-4 s (rates.npc), turn on whoever hit them last
// and lose their swing when outnumbered (focus), and fight erratic duels but decisive group fights (p_exp_role,
// p_exp_role_size). Tensura types are untouched by these knobs.
//
//   cut(arm, dmg) = clamp(arm - dmg / armour_pierce, arm x armour_floor, armour_cap) x armour_per    (vanilla, toughness 0)
//   hp_eff  = hp x (1 + level_step x (lvl - 1))
//   atk_eff = atk x (1 + level_step x (lvl - 1)) x (morale_base + morale_step x loy) x stance.atk
//   arm_eff = arm + stance.arm
//   AURA    = clamp((ep / 1000) ^ aura_exp, aura_min, aura_max)
//   blow    = atk_eff x rates[role] x AURA x (1 - cut(arm_target, atk_eff)) x m ^ -focus[role]   one unit's damage per
//             swing window; m = max(1, units of the enemy side / units of its own side)
//   CP      = round(scale x AURA x sqrt(EHP x DPS)),  EHP = hp_now_eff / (1 - cut(arm_eff, cp_ref_atk)), DPS = atk_eff x rate
//             (the unit's rating: its duel strength against a reference blow; ranks, Might, the roster card)
//   S_A     = scale x sqrt(HP_A x D_A) x LEAD x GROUND x SUPPLY                  (a force against a given enemy force B)
//             HP_A = sum hp_now x AURA;  D_A = A's damage per window on B: e = min(nA, nB) targets are engaged, A's units
//             (strongest first) are dealt over them round-robin; per target the best blow counts in full and every further
//             attacker adds crowd_extra x its blow; blows are taken against B's units weighted by their share of B's hp
//   p_A     = clamp(S_A^e / (S_A^e + S_B^e), p_min, p_max), e = p_exp; with a unit of a role in p_exp_role (npc):
//             e = min(p_exp, p_exp_role x (units in the fight / 2) ^ p_exp_role_size). Both sides share e.
//   L_win   = clamp(lw_k x q^2, lw_min, lw_max) x (lw_base + lw_span x u2),  L_los = clamp(ll_base - ll_k x q, ll_min, ll_max)
// A single unit against a single unarmoured unit has S = its CP: one scale for ratings and fights.
// API (all pure): sheet(unit, cfg) -> {hp, hpNow, atk, arm, rate, aura, ehp, dps, cp, role} · cp(unit, cfg) · rank(cp, cfg)
//                 cut(arm, dmg, cfg) · fighter(sheet) · force(A, B, mods, cfg) -> S · battle(A, B, modsA, modsB, cfg) -> {sA, sB, p, pexp}
//                 strength(cps, mods, cfg) (a rating: sum CP x LEAD x GROUND x SUPPLY; Might) · chance(sA, sB, cfg[, e]) · pexp(A, B, cfg)
//                 losses(sWin, sLose, u2, cfg) · expedition(o, cfg) · cfgOf(table) -> DEFAULTS with the table's values over them
// unit = {hp, atk, arm, ep, lvl (1), loy (50), role ('infantry'), stance (null = none), hpNow (effective current hp)}
// fighter (force/battle) = {hp (effective CURRENT hp), atk, arm, rate, aura, role}: fighter(sheet) makes one; the auto
// resolver's plan units carry these fields (a plan frozen before v2.1 has no role: it fights as infantry).
const TtlBattleFormula = {
  DEFAULTS: {
    level_step: 0.04,
    morale_base: 0.8,
    morale_step: 0.004,
    armour_per: 0.04,
    armour_cap: 20,
    armour_floor: 0.2,
    armour_pierce: 2,
    cp_ref_atk: 4,
    aura_exp: 0.05,
    aura_min: 0.8,
    aura_max: 4.0,
    scale: 10,
    default_ep: 1000,
    rates: { infantry: 1.0, cavalry: 1.0, ranged: 0.8, beast: 0.6, npc: 0.3 },
    focus: { npc: 1.5 },
    stances: { line: { atk: 1.0, arm: 0 }, wedge: { atk: 1.15, arm: -2 }, guard: { atk: 0.9, arm: 4 }, skirmish: { atk: 0.85, arm: 0 } },
    ranks: [[40, 'F'], [75, 'E'], [110, 'D'], [200, 'C'], [400, 'B'], [800, 'A'], [1600, 'Special A']],
    rank_top: 'S',
    crowd_extra: 0.0,
    lead: 1.1,
    supply_paid: 1.0,
    supply_unpaid: 0.8,
    supply_logout: 0.9,
    p_exp: 32,
    p_exp_role: { npc: 3 },
    p_exp_role_size: 2,
    p_min: 0.02,
    p_max: 0.98,
    lw_k: 0.3,
    lw_min: 0.03,
    lw_max: 0.6,
    lw_base: 0.85,
    lw_span: 0.3,
    ll_base: 0.8,
    ll_k: 0.3,
    ll_min: 0.45,
    ll_max: 0.8,
    ex_base: 0.5,
    ex_level: 0.06,
    ex_office: 0.1,
    ex_loyalty: 0.05,
    ex_min: 0.05,
    ex_max: 0.95
  },

  cfgOf(table) {
    var out = {}
    var d = this.DEFAULTS
    Object.keys(d).forEach(k => { out[k] = d[k] })
    if (table && typeof table === 'object') Object.keys(table).forEach(k => { out[k] = table[k] })
    return out
  },

  num(v, dflt) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : dflt
  },

  clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v))
  },

  // Vanilla armour (LivingEntity.getDamageAfterArmorAbsorb, toughness 0): the share of a blow of dmg that armour takes.
  cut(arm, dmg, cfg) {
    cfg = cfg || this.DEFAULTS
    var a = Math.max(0, this.num(arm, 0))
    var v = a - Math.max(0, this.num(dmg, 0)) / this.num(cfg.armour_pierce, 2)
    var lo = a * this.num(cfg.armour_floor, 0.2)
    v = v < lo ? lo : Math.min(v, this.num(cfg.armour_cap, 20))
    return this.clamp(v * this.num(cfg.armour_per, 0.04), 0, 0.95)
  },

  sheet(unit, cfg) {
    cfg = cfg || this.DEFAULTS
    var lvl = this.num(unit.lvl, 1)
    var loy = this.num(unit.loy, 50)
    var st = unit.stance ? (cfg.stances || {})[String(unit.stance)] || { atk: 1, arm: 0 } : { atk: 1, arm: 0 }
    var grow = 1 + this.num(cfg.level_step, 0.04) * (lvl - 1)
    var hp = this.num(unit.hp, 1) * grow
    var hpNow = unit.hpNow === undefined || unit.hpNow === null ? hp : Math.min(hp, this.num(unit.hpNow, hp))
    var atk = this.num(unit.atk, 0) * grow * (this.num(cfg.morale_base, 0.8) + this.num(cfg.morale_step, 0.004) * loy) * this.num(st.atk, 1)
    var arm = this.num(unit.arm, 0) + this.num(st.arm, 0)
    var ehp = hpNow / Math.max(0.05, 1 - this.cut(arm, this.num(cfg.cp_ref_atk, 4), cfg))
    var rate = this.num((cfg.rates || {})[String(unit.role || 'infantry')], 1)
    var dps = atk * rate
    var ep = this.num(unit.ep, this.num(cfg.default_ep, 1000))
    var aura = this.clamp(Math.pow(Math.max(0, ep) / 1000, this.num(cfg.aura_exp, 0.25)), this.num(cfg.aura_min, 0.8), this.num(cfg.aura_max, 4))
    var cp = Math.round(this.num(cfg.scale, 10) * Math.sqrt(Math.max(0, ehp * dps)) * aura)
    return { hp: hp, hpNow: hpNow, atk: atk, arm: arm, rate: rate, aura: aura, ehp: ehp, dps: dps, cp: cp, role: String(unit.role || 'infantry') }
  },

  // The fighter of a sheet (force/battle): current hp, attack, armour, rate, AURA, role (v2.1: focus and p_exp_role).
  fighter(sh) {
    return { hp: sh.hpNow === undefined ? sh.hp : sh.hpNow, atk: sh.atk, arm: sh.arm, rate: sh.rate, aura: sh.aura, role: String(sh.role || 'infantry') }
  },

  // v2.1: a unit's blow x (enemies per unit of its side, at least 1) ^ -focus[role]. Easy NPC units (role npc) turn on
  // whoever hit them last and lose their swing (Wave 7b spars: one bandit beats one goblin 19-1 and loses to three 0-20).
  focusOf(u, m, cfg) {
    var f = this.num(((cfg || this.DEFAULTS).focus || {})[String((u && u.role) || 'infantry')], 0)
    return f > 0 && m > 1 ? Math.pow(m, -f) : 1
  },

  // v2.1: the exponent of p for a fight of A against B. Only Tensura-style units: p_exp. A unit of a role with a softer
  // curve (p_exp_role: Easy NPC fights are erratic one against one) makes it soft x (units / 2) ^ p_exp_role_size, never
  // above p_exp (a crowd of them averages out). The same for both sides, so p(A, B) + p(B, A) = 1 still holds.
  pexp(A, B, cfg) {
    cfg = cfg || this.DEFAULTS
    var e = this.num(cfg.p_exp, 2)
    var byRole = cfg.p_exp_role || {}
    var soft = null
    var self = this
    ;(A || []).concat(B || []).forEach(u => {
      var r = byRole[String((u && u.role) || 'infantry')]
      if (r !== undefined && r !== null && (soft === null || self.num(r, e) < soft)) soft = self.num(r, e)
    })
    if (soft === null) return e
    var n = (A || []).length + (B || []).length
    return Math.min(e, soft * Math.pow(Math.max(2, n) / 2, this.num(cfg.p_exp_role_size, 0)))
  },

  cp(unit, cfg) {
    return this.sheet(unit, cfg).cp
  },

  rank(cp, cfg) {
    cfg = cfg || this.DEFAULTS
    var r = cfg.ranks || this.DEFAULTS.ranks
    for (var i = 0; i < r.length; i++) if (cp < Number(r[i][0])) return String(r[i][1])
    return String(cfg.rank_top || 'S')
  },

  // mods = {lead (bool), ground (factor), supply: 'paid' | 'unpaid' | 'logout' | factor} -> the product LEAD x GROUND x SUPPLY
  mods(mods, cfg) {
    cfg = cfg || this.DEFAULTS
    mods = mods || {}
    var lead = mods.lead ? this.num(cfg.lead, 1.1) : 1
    var ground = this.num(mods.ground, 1)
    var sup = mods.supply
    var supply = sup === undefined || sup === 'paid' ? this.num(cfg.supply_paid, 1) : sup === 'unpaid' ? this.num(cfg.supply_unpaid, 0.8) : sup === 'logout' ? this.num(cfg.supply_logout, 0.9) : this.num(sup, 1)
    return lead * ground * supply
  },

  // A rating, not a fight: sum CP x LEAD x GROUND x SUPPLY (Might, musters; a lone unit's S against an unarmoured equal).
  strength(cps, mods, cfg) {
    cfg = cfg || this.DEFAULTS
    var sum = cps.reduce((a, b) => a + Number(b), 0)
    return cps.length ? sum * this.mods(mods, cfg) : 0
  },

  // One fighter's blow on another: atk x rate x AURA, less the target's armour against a blow of that size.
  blow(a, d, cfg) {
    var atk = this.num(a.atk, 0)
    return atk * this.num(a.rate, 1) * this.num(a.aura, 1) * (1 - this.cut(d ? d.arm : 0, atk, cfg))
  },

  // D_A: A's damage per swing window on B (see the header). B empty: against one unarmoured target.
  throughput(A, B, cfg) {
    cfg = cfg || this.DEFAULTS
    var self = this
    var foes = B && B.length ? B : [{ hp: 1, arm: 0 }]
    var e = Math.min(A.length, foes.length)
    if (!e) return 0
    var m = B && B.length ? B.length / A.length : 1
    var raw = u => self.num(u.atk, 0) * self.num(u.rate, 1) * self.num(u.aura, 1) * self.focusOf(u, m, cfg)
    var att = A.map((u, i) => ({ u: u, i: i })).sort((p, q) => raw(q.u) - raw(p.u) || p.i - q.i).map(x => x.u)
    var w = foes.reduce((s, d) => s + Math.max(0, self.num(d.hp, 0)), 0)
    var extra = this.num(cfg.crowd_extra, 0.1)
    var D = 0
    for (var k = 0; k < e; k++) {
      var g = []
      for (var i = k; i < att.length; i += e) g.push(att[i])
      foes.forEach(d => {
        var share = w > 0 ? Math.max(0, self.num(d.hp, 0)) / w : 1 / foes.length
        var bl = g.map(a => self.blow(a, d, cfg) * self.focusOf(a, m, cfg)).sort((p, q) => q - p)
        var sum = bl[0]
        for (var j = 1; j < bl.length; j++) sum += extra * bl[j]
        D += share * sum
      })
    }
    return D
  },

  // S of fighters A against fighters B (formula v2): scale x sqrt(HP_A x D_A) x LEAD x GROUND x SUPPLY.
  force(A, B, mods, cfg) {
    cfg = cfg || this.DEFAULTS
    if (!A || !A.length) return 0
    var self = this
    var hp = A.reduce((s, u) => s + Math.max(0, self.num(u.hp, 0)) * self.num(u.aura, 1), 0)
    return this.num(cfg.scale, 10) * Math.sqrt(Math.max(0, hp * this.throughput(A, B, cfg))) * this.mods(mods, cfg)
  },

  // A fight between two lists of fighters: {sA, sB, p} (p = A's chance).
  battle(A, B, modsA, modsB, cfg) {
    cfg = cfg || this.DEFAULTS
    var sA = this.force(A, B, modsA, cfg)
    var sB = this.force(B, A, modsB, cfg)
    var e = this.pexp(A, B, cfg)
    return { sA: sA, sB: sB, p: this.chance(sA, sB, cfg, e), pexp: e }
  },

  // S_A^e / (S_A^e + S_B^e), clamped; e = p_exp unless given (battle passes pexp(A, B)). Log form: no overflow at big e.
  chance(sA, sB, cfg, e) {
    cfg = cfg || this.DEFAULTS
    e = e === undefined ? this.num(cfg.p_exp, 2) : e
    var a = Math.max(0, this.num(sA, 0))
    var b = Math.max(0, this.num(sB, 0))
    var p
    if (a <= 0 && b <= 0) p = 0.5
    else if (b <= 0) p = 1
    else if (a <= 0) p = 0
    else p = 1 / (1 + Math.exp(this.clamp(e * (Math.log(b) - Math.log(a)), -700, 700)))
    return this.clamp(p, this.num(cfg.p_min, 0.05), this.num(cfg.p_max, 0.95))
  },

  // Shares of each side's total hp lost: {win, lose}.
  losses(sWin, sLose, u2, cfg) {
    cfg = cfg || this.DEFAULTS
    var q = sWin > 0 ? sLose / sWin : 1
    var lw = this.clamp(this.num(cfg.lw_k, 0.3) * q * q, this.num(cfg.lw_min, 0.03), this.num(cfg.lw_max, 0.6)) * (this.num(cfg.lw_base, 0.85) + this.num(cfg.lw_span, 0.3) * this.num(u2, 0.5))
    var ll = this.clamp(this.num(cfg.ll_base, 0.8) - this.num(cfg.ll_k, 0.3) * q, this.num(cfg.ll_min, 0.45), this.num(cfg.ll_max, 0.8))
    return { q: q, win: lw, lose: ll }
  },

  // A job that is not a fight (§3.5 example 3): o = {lvl, jobLvl, office (bool), loy}.
  expedition(o, cfg) {
    cfg = cfg || this.DEFAULTS
    var p = this.num(cfg.ex_base, 0.5) + this.num(cfg.ex_level, 0.06) * (this.num(o.lvl, 1) - this.num(o.jobLvl, 1)) +
      (o.office ? this.num(cfg.ex_office, 0.1) : 0) + this.num(cfg.ex_loyalty, 0.05) * (this.num(o.loy, 50) - 50) / 50
    return this.clamp(p, this.num(cfg.ex_min, 0.05), this.num(cfg.ex_max, 0.95))
  }
}

if (typeof module !== 'undefined' && module.exports) module.exports = TtlBattleFormula
