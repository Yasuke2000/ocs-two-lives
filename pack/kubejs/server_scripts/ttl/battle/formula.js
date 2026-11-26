// priority: 90
// The one stat model (GD-B3a, world/build/GRAND_DESIGN.md §3.2 + §3.5): pure functions, no KubeJS globals, so the same
// file runs in KubeJS (TtlBattleFormula) and in node (tests/battle_formula.js, golden vectors of §3.3 and the examples of
// §3.5-3.6). Every constant is a knob in design/data/battle.toml [cp] (TtlData.battle.cp); DEFAULTS mirror that table
// (tests/test_battle_formula.py checks they agree) and stand in when a knob is missing.
//
//   hp_eff  = hp x (1 + level_step x (lvl - 1))
//   atk_eff = atk x (1 + level_step x (lvl - 1)) x (morale_base + morale_step x loy) x stance.atk
//   arm_eff = arm + stance.arm
//   EHP     = hp_now_eff / (1 - armour_per x min(arm_eff, armour_cap))        (vanilla armour, toughness ignored)
//   DPS     = atk_eff x rates[role]
//   AURA    = clamp((ep / 1000) ^ aura_exp, aura_min, aura_max)
//   CP      = round(scale x sqrt(EHP x DPS) x AURA)
//   S       = sum CP x COH x LEAD x GROUND x SUPPLY,  COH = 1 + coh_step x min(n - 1, coh_cap)
//   p_A     = clamp(S_A^p_exp / (S_A^p_exp + S_B^p_exp), p_min, p_max)
//   L_win   = clamp(lw_k x q^2, lw_min, lw_max) x (lw_base + lw_span x u2),  L_los = clamp(ll_base - ll_k x q, ll_min, ll_max)
// API (all pure): TtlBattleFormula.sheet(unit, cfg) -> {hp, atk, arm, ehp, dps, aura, cp} · cp(unit, cfg) · rank(cp, cfg)
//                 strength(cps, mods, cfg) · chance(sA, sB, cfg) · losses(sWin, sLose, u2, cfg) · expedition(o, cfg)
//                 cfgOf(table) -> DEFAULTS with the table's values over them
// unit = {hp, atk, arm, ep, lvl (1), loy (50), role ('infantry'), stance (null = none), hpNow (effective current hp)}
const TtlBattleFormula = {
  DEFAULTS: {
    level_step: 0.04,
    morale_base: 0.8,
    morale_step: 0.004,
    armour_per: 0.04,
    armour_cap: 20,
    aura_exp: 0.25,
    aura_min: 0.8,
    aura_max: 4.0,
    scale: 10,
    default_ep: 1000,
    rates: { infantry: 1.0, cavalry: 1.0, ranged: 0.8, beast: 1.1 },
    stances: { line: { atk: 1.0, arm: 0 }, wedge: { atk: 1.15, arm: -2 }, guard: { atk: 0.9, arm: 4 }, skirmish: { atk: 0.85, arm: 0 } },
    ranks: [[40, 'F'], [80, 'E'], [150, 'D'], [300, 'C'], [600, 'B'], [1200, 'A'], [2400, 'Special A']],
    rank_top: 'S',
    coh_step: 0.05,
    coh_cap: 6,
    lead: 1.1,
    supply_paid: 1.0,
    supply_unpaid: 0.8,
    supply_logout: 0.9,
    p_exp: 2,
    p_min: 0.05,
    p_max: 0.95,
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
    var cut = this.num(cfg.armour_per, 0.04) * this.clamp(arm, 0, this.num(cfg.armour_cap, 20))
    var ehp = hpNow / Math.max(0.05, 1 - cut)
    var rate = this.num((cfg.rates || {})[String(unit.role || 'infantry')], 1)
    var dps = atk * rate
    var ep = this.num(unit.ep, this.num(cfg.default_ep, 1000))
    var aura = this.clamp(Math.pow(Math.max(0, ep) / 1000, this.num(cfg.aura_exp, 0.25)), this.num(cfg.aura_min, 0.8), this.num(cfg.aura_max, 4))
    var cp = Math.round(this.num(cfg.scale, 10) * Math.sqrt(Math.max(0, ehp * dps)) * aura)
    return { hp: hp, hpNow: hpNow, atk: atk, arm: arm, ehp: ehp, dps: dps, aura: aura, cp: cp }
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

  // cps = [CP]; mods = {lead (bool), ground (factor), supply: 'paid' | 'unpaid' | 'logout' | factor}
  strength(cps, mods, cfg) {
    cfg = cfg || this.DEFAULTS
    mods = mods || {}
    var n = cps.length
    var sum = cps.reduce((a, b) => a + Number(b), 0)
    if (!n) return 0
    var coh = 1 + this.num(cfg.coh_step, 0.05) * Math.min(n - 1, this.num(cfg.coh_cap, 6))
    var lead = mods.lead ? this.num(cfg.lead, 1.1) : 1
    var ground = this.num(mods.ground, 1)
    var sup = mods.supply
    var supply = sup === undefined || sup === 'paid' ? this.num(cfg.supply_paid, 1) : sup === 'unpaid' ? this.num(cfg.supply_unpaid, 0.8) : sup === 'logout' ? this.num(cfg.supply_logout, 0.9) : this.num(sup, 1)
    return sum * coh * lead * ground * supply
  },

  chance(sA, sB, cfg) {
    cfg = cfg || this.DEFAULTS
    var e = this.num(cfg.p_exp, 2)
    var a = Math.pow(Math.max(0, sA), e)
    var b = Math.pow(Math.max(0, sB), e)
    if (a + b <= 0) return 0.5
    return this.clamp(a / (a + b), this.num(cfg.p_min, 0.05), this.num(cfg.p_max, 0.95))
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
