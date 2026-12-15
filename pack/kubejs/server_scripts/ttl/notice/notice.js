// priority: 54
// The Notice ladder (GD-T12a, world/build/GRAND_DESIGN.md §4b.1 T12; data design/data/notice.toml -> TtlData.notice; commands
// in notice/commands.js). How much the world watches a player nation, and what that changes. Solo souls have no Notice (G22).
//   Score    clamp(class + rank + standing + heat, 0, 100): the Might class (battle/might.js, T7: Minor 0 · Hazard 25 ·
//            Calamity 65), the nation's rank, standing (recognised SO-P2, ruled canon thrones TtlChronicle.rule, a Forest
//            Mandate ward GD-T6) and HEAT (0-30) from deeds: TtlNotice.heat(server, key, kind) (+lines nations/war.js,
//            nations/treaties.js; rank_up and festival are seen by the step). The score is recomputed at once on a heat event
//            and on a class change (TtlNotice.touch, battle/might.js +line); the TIER moves only in the step.
//   Step     `notice` of world_day (order 65, after `might` 62): heat - heat_decay (- heat_decay_envoy while the Envoy office
//            counts), the Calm-ward lever, rank_up and festival heat, the score, then the tier: it RISES at once to the band of
//            the score; it FALLS only after fall_days runs in a row under its band (to the band the score is in); a nation
//            younger than grace_days is held at tier 1 or below (NG2); tier 5 needs tier5_milestone (G17). A change is a
//            #world-news line (G14: the tier name only), a `notice` ledger line for every member that lists the rules now in
//            force (urgent when it rises to 3+), and the tier listeners (TtlNotice.onTier: GD-T12b).
//   Stance   per watcher, from the OWNER's band with its factions (TtlPolitics.ownerRank: live, else the recognition snapshot):
//            warm = Friendly+ with all, cold = Unfriendly or worse with any, else wary; guild warm also while a member holds guild
//            rank C+; church at best wary while half the members are monster races or one has the Church's Sense (cached per
//            member when seen online); every watcher one step colder for dark_stance_days after a dark heat event; + an envoy
//            answer's shift (r.shift, GD-T12b; test hook). -1 cold, 0 wary, 1 warm.
//   Rules    TtlNotice.rule(server, key, ruleKey[, watcher]) -> the [[rule]] value for the nation's tier and that watcher's
//            stance, or null. Read by: intel/intel.js (intel_price, the cheapest level's extra line), world/rumours.js
//            (rumour_weight), market/politics.js through stepFns/refusalFns registered here (tariff_step and the western
//            embargo: cold, tier embargo_from+, embargo_days after each dark heat event, never at a neutral market: NG6),
//            rep/rep.js (church_mood through TtlNotice.moodOf), market/contracts.js (export_slots), the gazette and the report.
//            The rows marked `wave = 6` are acted on by GD-T12b (notice/events.js, notice/pacts.js: envoys, pacts, tribute,
//            challengers, ...); a row with `soon = true` is listed "(soon)" and acts on nothing yet (none since hero_eye, 12/2026).
// Hooks for GD-T12b: TtlNotice.onTier(fn(server, key, from, to)) · stance(server, key, watcher) · queue(server, key, ev) (the
//   reaction queue, r.ev) · waiting(server, key, days) (open envoys older than `days`: the T13 duty `envoy`) · shiftStance ·
//   heatFns.push(fn(server, key, kind, def) -> factor) (the examiner's double dark heat).
// API: TtlNotice.tier(server, key) · score(server, key) · rule(server, key, ruleKey, watcher) · stance(server, key, watcher)
//      · mood(server, key, faction) · moodOf(player, faction) · heat(server, key, kind) · touch(server, key) · step(server)
//      · embargo(server, key, marketId) · lines(server, key) · rulesInForce(server, key) · tierName(t)
// Server persistentData `ttl.notice` (JSON, one record per nation key, readable while the nation is offline):
//   {"<key>": {score, tier, since, below, parts: {cls, rank, standing, heat}, h (heat now), heat: [{t, k, n, dark}], dark (ms of
//    the last dark event), st: {watcher: -1|0|1} (last computed), shift: {watcher: {d, until}}, pacts: {}, ev: [{id, w, kind,
//    at, due, state}], tribute: {}, last (ms of the last step), wk: {week, endow}, hist: [{t, from, to}], rk (rank index seen),
//    fest (ms of the last festival counted), calm (week of the last Calm-ward lever), gw (guild-rank warmth when last seen),
//    mon: {uuid: 1|0} (monster race or Sense when last seen), test: {cls, age}}}.
const TtlNotice = {
  KEY: 'ttl.notice',
  D: 86400000,
  WATCHERS: ['guild', 'west', 'church', 'dwargon', 'lords'],
  STANCES: ['cold', 'wary', 'warm'],
  listeners: [],
  heatFns: [],
  cacheRaw: null,
  cacheObj: null,

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.notice) || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  watchers() {
    return this.conf().watcher || []
  },

  watcher(id) {
    var out = null
    this.watchers().forEach(w => { if (String(w.id) === String(id)) out = w })
    return out
  },

  rules() {
    return this.conf().rule || []
  },

  heatDef(kind) {
    var out = null
    ;(this.conf().heat || []).forEach(h => { if (String(h.kind) === String(kind)) out = h })
    return out
  },

  tierName(t) {
    var names = this.part('tiers').names || ['Unremarked', 'Rumoured', 'Watched', 'Reckoned with', 'Calamity-rated', 'Disaster-rated']
    return String(names[Math.max(0, Math.min(names.length - 1, Number(t)))])
  },

  stanceName(s) {
    return this.STANCES[Math.max(-1, Math.min(1, Number(s))) + 1]
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  // The parsed records, cached while the stored text is unchanged (rep/rep.js asks on every guard and shop check). Read only.
  peek(server) {
    var raw = ''
    try {
      raw = TtlStore.getRaw(server.persistentData, this.KEY)
    } catch (e) {
      raw = ''
    }
    if (raw === this.cacheRaw && this.cacheObj) return this.cacheObj
    var v = {}
    try {
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] notice: records unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    this.cacheRaw = raw
    this.cacheObj = v
    return v
  },

  // A copy to change and save.
  read(server) {
    return JSON.parse(JSON.stringify(this.peek(server)))
  },

  save(server, all) {
    var raw = JSON.stringify(all)
    TtlStore.putRaw(server.persistentData, this.KEY, raw)
    this.cacheRaw = raw
    this.cacheObj = JSON.parse(raw)
  },

  rec(all, key) {
    var k = String(key)
    if (!all[k] || typeof all[k] !== 'object') all[k] = { score: 0, tier: 0, since: Date.now(), made: Date.now(), below: 0, h: 0 }
    var r = all[k]
    r.score = this.num(r.score, 0)
    r.tier = this.num(r.tier, 0)
    r.below = this.num(r.below, 0)
    r.h = this.num(r.h, 0)
    if (!r.parts || typeof r.parts !== 'object') r.parts = { cls: 0, rank: 0, standing: 0, heat: 0 }
    ;['shift', 'pacts', 'st', 'tribute', 'mon', 'test'].forEach(f => { if (!r[f] || typeof r[f] !== 'object') r[f] = {} })
    ;['heat', 'ev', 'hist'].forEach(f => { if (!Array.isArray(r[f])) r[f] = [] })
    if (!r.wk || typeof r.wk !== 'object') r.wk = {}
    return r
  },

  // A record to read (never saved): defaults for a nation not seen yet.
  view(server, key) {
    var all = this.peek(server)
    var r = all[String(key)]
    if (r) return r
    return this.rec({}, key)
  },

  nations(server) {
    return typeof TtlNations !== 'undefined' ? TtlNations.all(server) : {}
  },

  nameOf(server, key) {
    var n = this.nations(server)[String(key)]
    return n ? String(n.name) : String(key)
  },

  natKeyOf(server, player) {
    try {
      var n = TtlNations.of(server, player)
      return n ? String(n.key) : ''
    } catch (e) {
      return ''
    }
  },

  // ---- the score -------------------------------------------------------------------------------------------------------

  clsOf(server, key, r) {
    if (r && r.test && r.test.cls) return String(r.test.cls)
    var cls = ''
    try {
      if (typeof TtlMight !== 'undefined') {
        var last = TtlMight.last(server, key)
        cls = last && last.cls ? String(last.cls) : String(TtlMight.ofNation(server, key).cls)
      }
    } catch (e) {
      console.warn(`[ttl] notice: might of ${key} unreadable: ${e}`)
    }
    return (cls || 'minor').toLowerCase()
  },

  rankIndex(rank) {
    try {
      return TtlNations.ranks().map(x => String(x.id)).indexOf(String(rank))
    } catch (e) {
      return 0
    }
  },

  standingOf(server, key, rec) {
    var s = this.part('score').standing || {}
    var out = 0
    try {
      if (typeof TtlRecognition !== 'undefined' && TtlRecognition.recognised(server, key)) out += this.num(s.recognised, 4)
    } catch (e) {
      console.warn(`[ttl] notice: recognition unreadable: ${e}`)
    }
    try {
      if (typeof TtlChronicle !== 'undefined') {
        var rule = TtlChronicle.load(server).rule || {}
        var ruled = Object.keys(rule).filter(f => rule[f] && (String(rule[f].nation) === String(key) || String(rule[f].nation) === String(rec.name))).length
        out += Math.min(this.num(s.ruled_max, 8), ruled * this.num(s.ruled, 4))
      }
    } catch (e) {
      console.warn(`[ttl] notice: thrones unreadable: ${e}`)
    }
    try {
      if (typeof TtlMandate !== 'undefined' && TtlMandate.wardsOf(server, key).length > 0) out += this.num(s.warden, 2)
    } catch (e) {
      console.warn(`[ttl] notice: wards unreadable: ${e}`)
    }
    return out
  },

  partsOf(server, key, r) {
    var sc = this.part('score')
    var rec = this.nations(server)[String(key)] || {}
    var cls = this.clsOf(server, key, r)
    return {
      cls: this.num((sc.class || {})[cls], 0),
      rank: this.num((sc.rank || {})[String(rec.rank || 'hamlet')], 0),
      standing: this.standingOf(server, key, rec),
      heat: Math.round(this.num(r.h, 0)),
      clsName: cls
    }
  },

  recompute(server, key, r) {
    var p = this.partsOf(server, key, r)
    r.parts = { cls: p.cls, rank: p.rank, standing: p.standing, heat: p.heat }
    r.clsName = p.clsName
    r.score = Math.max(0, Math.min(100, p.cls + p.rank + p.standing + p.heat))
    return r.score
  },

  ageDays(server, key, r) {
    if (r && r.test && r.test.age !== undefined && r.test.age !== null) return Number(r.test.age)
    var rec = this.nations(server)[String(key)]
    return rec && rec.founded ? (Date.now() - Number(rec.founded)) / this.D : 0
  },

  milestone(server, id) {
    if (!id) return false
    try {
      return typeof TtlChronicle !== 'undefined' && TtlChronicle.reached(server, String(id))
    } catch (e) {
      return false
    }
  },

  maxTier(server) {
    var t = this.part('tiers')
    var max = this.num(t.max_tier, 4)
    if (max < 5 && this.milestone(server, t.tier5_milestone)) max = 5
    return max
  },

  // The tier a score stands in, with the caps (max tier, the founding grace).
  bandOf(server, key, r, score) {
    var b = this.part('tiers').bands || {}
    var bounds = [this.num(b.rumoured, 10), this.num(b.watched, 25), this.num(b.reckoned, 45), this.num(b.calamity, 65), this.num(b.disaster, 85)]
    var t = 0
    while (t < bounds.length && Number(score) >= bounds[t]) t++
    t = Math.min(t, this.maxTier(server))
    if (this.ageDays(server, key, r) < this.num(this.part('tiers').grace_days, 14)) t = Math.min(t, 1)
    return t
  },

  // ---- stances ---------------------------------------------------------------------------------------------------------

  ownerRank(server, rec, faction) {
    try {
      if (typeof TtlPolitics !== 'undefined') return Number(TtlPolitics.ownerRank(server, rec, faction))
    } catch (e) {
      console.warn(`[ttl] notice: owner band unreadable: ${e}`)
    }
    return 2
  },

  onlineMembers(server, key) {
    var out = []
    try {
      TtlNations.membersOf(key).forEach(u => {
        var p = TtlSub.online(server, String(u))
        if (p) out.push(p)
      })
    } catch (e) {
      // no party data
    }
    return out
  },

  // Guild rank `need` or better among the members seen online now (cached in r.gw while nobody is online).
  guildWarm(server, key, r, need) {
    var online = this.onlineMembers(server, key)
    if (!online.length || typeof TtlGuild === 'undefined') return !!(r && r.gw)
    var want = TtlGuild.rankIndexOf(String(need || 'C'))
    var ok = online.some(p => {
      try {
        return TtlGuild.rankIndexForPoints(Number(TtlGuild.read(p).points || 0)) >= want
      } catch (e) {
        return false
      }
    })
    if (r) r.gw = ok ? 1 : 0
    return ok
  },

  // Half or more of the members monster races, or one with the Church's Sense (cached per member in r.mon).
  monsterish(server, key, r) {
    var mon = (r && r.mon) || {}
    this.onlineMembers(server, key).forEach(p => {
      var m = 0
      try {
        if (typeof TtlPolitics !== 'undefined' && TtlPolitics.monster(p)) m = 1
        if (typeof TtlNecro !== 'undefined' && Number(TtlNecro.sense(p) || 0) > 0) m = 2
      } catch (e) {
        // unknown: keep the cache
      }
      mon[String(TtlLife.uuid(p))] = m
    })
    if (r) r.mon = mon
    var members = []
    try {
      members = TtlNations.membersOf(key).map(String)
    } catch (e) {
      members = []
    }
    if (!members.length) return false
    var monsters = members.filter(u => Number(mon[u] || 0) >= 1).length
    return members.some(u => Number(mon[u] || 0) >= 2) || monsters * 2 >= members.length
  },

  // -1 cold · 0 wary · 1 warm, for a nation (r may be a record to refresh its caches).
  stanceOf(server, key, w, r) {
    var def = this.watcher(w)
    var rec = this.nations(server)[String(key)]
    if (!def || !rec) return 0
    r = r || this.view(server, key)
    var ranks = (def.factions || []).map(f => this.ownerRank(server, rec, String(f)))
    var s = 0
    if (ranks.length && ranks.every(x => x >= 3)) s = 1
    if (ranks.some(x => x <= 1)) s = -1
    if (def.special === 'guild_rank' && s < 1 && this.guildWarm(server, key, r, def.guild_rank)) s = 1
    if (def.special === 'monsters' && s > 0 && !this.milestone(server, def.milestone) && this.monsterish(server, key, r)) s = 0
    var now = Date.now()
    if (Number(r.dark || 0) > 0 && now - Number(r.dark) < this.num(this.part('limits').dark_stance_days, 14) * this.D) s -= 1
    var sh = (r.shift || {})[String(w)]
    if (sh && Number(sh.until) > now) s += Number(sh.d || 0)
    return Math.max(-1, Math.min(1, s))
  },

  stance(server, key, w) {
    return this.stanceOf(server, key, w, null)
  },

  // GD-T12b: an envoy answer's temporary shift (also the test hook).
  shiftStance(server, key, w, d, days) {
    var all = this.read(server)
    var r = this.rec(all, key)
    if (!Number(d)) delete r.shift[String(w)]
    else r.shift[String(w)] = { d: Math.max(-1, Math.min(1, Number(d))), until: Date.now() + Number(days || 14) * this.D }
    this.save(server, all)
  },

  // ---- rules -----------------------------------------------------------------------------------------------------------

  rowsFor(ruleKey, w) {
    return this.rules().filter(x => String(x.key) === String(ruleKey) && (!w || String(x.watcher) === String(w) || String(x.watcher) === 'all'))
  },

  // The stance a rule row reads.
  rowStance(server, key, row, r) {
    var w = String(row.watcher) === 'all' ? String(row.stance_of || '') : String(row.watcher)
    return w ? this.stanceOf(server, key, w, r) : 0
  },

  valueOf(server, key, row, r, tier) {
    if (tier < Number(row.tier)) return null
    if (row.milestone && !this.milestone(server, row.milestone)) return null
    var s = this.stanceName(this.rowStance(server, key, row, r))
    if ((row.off || []).map(String).indexOf(s) >= 0) return null
    var arr = row[s] || row.wary
    if (!Array.isArray(arr) || !arr.length) return null
    var v = arr[Math.min(arr.length - 1, tier - Number(row.tier))]
    return v === undefined || v === null ? null : Number(v)
  },

  // The value of rule `ruleKey` for this nation now (its stored tier), or null. `w` picks the row of a watcher.
  rule(server, key, ruleKey, w) {
    if (!key || !this.nations(server)[String(key)]) return null
    var r = this.view(server, key)
    var rows = this.rowsFor(ruleKey, w)
    if (!rows.length) return null
    return this.valueOf(server, key, rows[0], r, Number(r.tier || 0))
  },

  tier(server, key) {
    return key && this.nations(server)[String(key)] ? Number(this.view(server, key).tier || 0) : 0
  },

  score(server, key) {
    return key ? Number(this.view(server, key).score || 0) : 0
  },

  // Bands for a faction (negative = worse): every `mood = true` row whose watcher reads that faction.
  mood(server, key, faction) {
    if (!key) return 0
    var self = this
    var out = 0
    this.rules().forEach(row => {
      if (!row.mood) return
      var def = self.watcher(row.watcher)
      if (!def || (def.factions || []).map(String).indexOf(String(faction)) < 0) return
      var v = self.rule(server, key, row.key, row.watcher)
      if (v) out += Number(v)
    })
    return out
  },

  // rep/rep.js +line: the band shift of a soul's nation with a faction (0 for factions no mood rule reads, without a lookup).
  moodOf(player, faction) {
    var f = String(faction)
    var self = this
    var read = this.rules().some(row => {
      if (!row.mood) return false
      var def = self.watcher(row.watcher)
      return !!def && (def.factions || []).map(String).indexOf(f) >= 0
    })
    if (!read) return 0
    var server = player.getServer()
    var key = this.natKeyOf(server, player)
    return key ? this.mood(server, key, f) : 0
  },

  // The watcher whose factions hold a market's faction (export_slots, the embargo).
  watcherOfMarket(marketId) {
    var m = null
    try {
      m = TtlShop.market(String(marketId))
    } catch (e) {
      m = null
    }
    var fac = m ? String(m.faction || '') : ''
    if (!fac) return ''
    var out = ''
    this.watchers().forEach(w => { if (!out && (w.factions || []).map(String).indexOf(fac) >= 0) out = String(w.id) })
    return out
  },

  // The western embargo (G16): cold `west`, tier embargo_from+, within embargo_days of a dark heat event, at the rule's markets.
  // Never at a market whose watcher is neutral (Dwargon, NG6).
  embargo(server, key, marketId) {
    if (!key) return false
    var r = this.view(server, key)
    var self = this
    return this.rowsFor('tariff_step').some(row => {
      if ((row.markets || []).map(String).indexOf(String(marketId)) < 0) return false
      var w = self.watcherOfMarket(marketId)
      var def = self.watcher(w)
      if (def && def.special === 'neutral') return false
      if (Number(r.tier || 0) < self.num(row.embargo_from, 4)) return false
      if (self.stanceOf(server, key, String(row.watcher), r) >= 0) return false
      return Number(r.dark || 0) > 0 && Date.now() - Number(r.dark) < self.num(row.embargo_days, 7) * self.D
    })
  },

  // The rules in force for a nation: [{key, w, v, text}] (values that change something).
  inForce(server, key) {
    var r = this.view(server, key)
    var tier = Number(r.tier || 0)
    var self = this
    var out = []
    this.rules().forEach(row => {
      var v = self.valueOf(server, key, row, r, tier)
      if (v === null || v === self.num(row.idle, null)) return
      var s = self.stanceName(self.rowStance(server, key, row, r))
      var tpl = String(((row.texts || {})[s]) || row.text || row.key)
      out.push({ key: String(row.key), w: String(row.watcher), v: v, wave: self.num(row.wave, 5), soon: !!row.soon, text: tpl.replace(/\{v\}/g, String(v)) })
    })
    return out
  },

  rulesInForce(server, key) {
    return this.inForce(server, key).map(x => x.text)
  },

  // ---- heat ------------------------------------------------------------------------------------------------------------

  // A deed of a nation: heat + n (capped), a dark one also turns every watcher one step colder for a while. The score moves now,
  // the tier at the next world_day. Returns the heat added (0 for a solo soul, an unknown nation or a capped kind).
  heat(server, key, kind, opts) {
    key = String(key || '')
    if (!key || !this.nations(server)[key]) return 0
    var def = this.heatDef(kind)
    if (!def) throw `notice: unknown heat kind ${kind} (notice.toml [[heat]])`
    var all = this.read(server)
    var r = this.rec(all, key)
    var wk = TtlEcon.weekKey()
    if (r.wk.week !== wk) r.wk = { week: wk }
    if (def.week_max !== undefined && Number(r.wk[kind] || 0) >= Number(def.week_max)) {
      console.info(`[ttl] notice: ${this.nameOf(server, key)} heat ${kind} capped this week`)
      return 0
    }
    r.wk[kind] = Number(r.wk[kind] || 0) + 1
    var n = this.num((opts || {}).n, this.num(def.n, 0))
    // GD-T12b: heatFns multiply a deed (an examiner who stays doubles dark heat).
    this.heatFns.forEach(fn => {
      try {
        var m = Number(fn(server, key, kind, def))
        if (isFinite(m) && m >= 0) n *= m
      } catch (e) {
        console.error(`[ttl] notice: a heat hook failed: ${e}`)
      }
    })
    n = Math.round(n)
    var max = this.num(this.part('score').heat_max, 30)
    var before = r.h
    r.h = Math.max(0, Math.min(max, r.h + n))
    var dark = !!def.dark
    var now = Date.now()
    var wasEmbargo = Number(r.tier) >= 4 && this.embargoAny(server, key)
    if (dark) r.dark = now
    r.heat.push({ t: now, k: String(kind), n: r.h - before, dark: dark ? 1 : 0 })
    r.heat = r.heat.slice(-this.num(this.part('limits').history, 20))
    this.recompute(server, key, r)
    this.save(server, all)
    console.info(`[ttl] notice: ${this.nameOf(server, key)} heat ${kind} +${r.h - before}${dark ? ' (dark)' : ''}: heat ${r.h}, score ${r.score}, tier ${r.tier}`)
    if (dark && !wasEmbargo && this.embargoAny(server, key)) {
      try {
        TtlAway.noteNation(server, key, 'notice', { place: this.nameOf(server, key), what: `the western markets embargo ${this.nameOf(server, key)} for ${this.num((this.rowsFor('tariff_step')[0] || {}).embargo_days, 7)} days after a dark deed` }, { urgent: true, key: `notice:embargo:${key}` })
      } catch (e) {
        console.error(`[ttl] notice: embargo line failed: ${e}`)
      }
    }
    return r.h - before
  },

  embargoAny(server, key) {
    var self = this
    var markets = []
    this.rowsFor('tariff_step').forEach(row => (row.markets || []).forEach(m => markets.push(String(m))))
    return markets.some(m => self.embargo(server, key, m))
  },

  // battle/might.js +line: a class changed; the score follows now (the tier at the next world_day).
  touch(server, key) {
    key = String(key || '')
    if (!key || !this.nations(server)[key]) return
    var all = this.read(server)
    var r = this.rec(all, key)
    this.recompute(server, key, r)
    this.save(server, all)
  },

  // ---- Wave 6 hooks ----------------------------------------------------------------------------------------------------

  onTier(fn) {
    if (typeof fn === 'function') this.listeners.push(fn)
  },

  // GD-T12b: a reaction event joins the nation's queue (r.ev). ev = {w, kind, due}; returns the stored event.
  queue(server, key, ev) {
    var all = this.read(server)
    var r = this.rec(all, key)
    var e = { id: `${String(key).substring(0, 8)}-${Date.now()}`, w: String(ev.w || ''), kind: String(ev.kind || ''), at: Date.now(), due: Number(ev.due || 0), state: 'queued' }
    r.ev.push(e)
    this.save(server, all)
    return e
  },

  // Open envoys (state `open`, GD-T12b's `env` events) older than `days` (T13's duty `envoy`, nations/duties.js).
  waiting(server, key, days) {
    var cut = Date.now() - Number(days || 0) * this.D
    return (this.view(server, key).ev || []).filter(e => e.state === 'open' && !!e.env && Number(e.op || e.at) <= cut)
  },

  // ---- the step --------------------------------------------------------------------------------------------------------

  envoyCounts(server, key) {
    try {
      if (typeof TtlOffice === 'undefined') return false
      var h = TtlOffice.holder(server, key, 'envoy')
      return !!(h && h.counts)
    } catch (e) {
      return false
    }
  },

  // A festival with guests this nation held since the last one counted (events/feast.js history).
  festivalSince(server, key, r) {
    if (typeof TtlFeast === 'undefined') return 0
    try {
      var hist = TtlFeast.read(server).hist || []
      var newest = 0
      hist.forEach(h => {
        if (String(h.key) === String(key) && h.mode === 'festival' && Number(h.guests || 0) > 0 && Number(h.at) > Number(r.fest || r.made || 0)) newest = Math.max(newest, Number(h.at))
      })
      return newest
    } catch (e) {
      return 0
    }
  },

  // The Calm-ward lever: a ward of the nation Calm for calm_days (GD-T6), once an economy week.
  calmWard(server, key, r) {
    if (typeof TtlMandate === 'undefined') return false
    var wk = TtlEcon.weekKey()
    if (r.calm === wk) return false
    try {
      var st = TtlMandate.read(server)
      var need = this.num(this.part('levers').calm_days, 7)
      return TtlMandate.wardsOf(server, key).some(id => Number(((st.regions || {})[String(id)] || {}).calm || 0) >= need)
    } catch (e) {
      return false
    }
  },

  // One nation's daily pass inside the step (r is changed; the caller saves). Returns {from, to} when the tier moved.
  dayOf(server, key, r, rec) {
    var sc = this.part('score')
    var decay = this.envoyCounts(server, key) ? this.num(sc.heat_decay_envoy, 3) : this.num(sc.heat_decay, 2)
    r.h = Math.max(0, r.h - decay)
    var max = this.num(sc.heat_max, 30)
    var add = (kind, n) => {
      var before = r.h
      r.h = Math.max(0, Math.min(max, r.h + n))
      r.heat.push({ t: Date.now(), k: kind, n: r.h - before, dark: 0 })
    }
    var rk = this.rankIndex(rec.rank)
    if (r.rk !== undefined && rk > Number(r.rk)) add('rank_up', this.num((this.heatDef('rank_up') || {}).n, 3))
    r.rk = rk
    var fest = this.festivalSince(server, key, r)
    if (fest) {
      add('festival', this.num((this.heatDef('festival') || {}).n, 2))
      r.fest = fest
    }
    if (this.calmWard(server, key, r)) {
      add('calm_ward', this.num(this.part('levers').calm_ward, -3))
      r.calm = TtlEcon.weekKey()
    }
    r.heat = r.heat.slice(-this.num(this.part('limits').history, 20))
    var now = Date.now()
    Object.keys(r.shift).forEach(w => { if (Number(r.shift[w].until) <= now) delete r.shift[w] })
    this.recompute(server, key, r)
    this.WATCHERS.forEach(w => { r.st[w] = this.stanceOf(server, key, w, r) })
    var target = this.bandOf(server, key, r, r.score)
    var from = Number(r.tier || 0)
    var to = from
    if (target > from) {
      to = target
      r.below = 0
    } else if (target < from) {
      r.below = Number(r.below || 0) + 1
      if (r.below >= this.num(this.part('tiers').fall_days, 3)) {
        to = target
        r.below = 0
      }
    } else r.below = 0
    r.last = now
    if (to !== from) {
      r.tier = to
      r.since = now
      r.hist.push({ t: now, from: from, to: to })
      r.hist = r.hist.slice(-this.num(this.part('limits').history, 20))
      return { from: from, to: to }
    }
    return null
  },

  // The world_day step (also `ttl notice test <p> step` for one nation).
  step(server, only) {
    var nations = this.nations(server)
    var all = this.read(server)
    var self = this
    if (!only) Object.keys(all).forEach(k => { if (!nations[k]) delete all[k] })
    var moved = []
    Object.keys(nations).forEach(key => {
      if (only && String(only) !== key) return
      try {
        var r = self.rec(all, key)
        var ch = self.dayOf(server, key, r, nations[key])
        if (ch) moved.push({ key: key, from: ch.from, to: ch.to })
      } catch (e) {
        console.error(`[ttl] notice: the day of ${key} failed: ${e}`)
      }
    })
    this.save(server, all)
    moved.forEach(m => {
      try {
        self.announce(server, m.key, m.from, m.to)
      } catch (e) {
        console.error(`[ttl] notice: announcing ${m.key} failed: ${e}`)
      }
    })
    return moved
  },

  announce(server, key, from, to) {
    var name = this.nameOf(server, key)
    var t = this.part('tiers')
    var rising = to > from
    var news = rising ? String((t.news || [])[to] || '{nation} draws the world\'s notice: {tier}.') : String(t.news_fall || 'The world\'s notice of {nation} cools: {tier}.')
    news = news.replace(/\{nation\}/g, name).replace(/\{tier\}/g, this.tierName(to))
    console.info(`[ttl] notice: ${name} tier ${from} -> ${to} (${this.tierName(to)}), score ${this.score(server, key)}`)
    try {
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', news)
    } catch (e) {
      console.warn(`[ttl] notice: news failed: ${e}`)
    }
    var rules = this.inForce(server, key).filter(x => !x.soon).map(x => x.text)
    var what = `${rising ? 'The world' : 'The world\'s notice cools:'} ${rising ? `now rates ${name} ${this.tierName(to)}` : `${name} is ${this.tierName(to)}`} (tier ${to})${rules.length ? `: ${rules.join('; ')}` : ''}`
    try {
      TtlAway.noteNation(server, key, 'notice', { place: name, what: what }, { urgent: rising && to >= 3, key: `notice:tier:${key}` })
    } catch (e) {
      console.error(`[ttl] notice: ledger line failed: ${e}`)
    }
    this.listeners.forEach(fn => {
      try {
        fn(server, key, from, to)
      } catch (e) {
        console.error(`[ttl] notice: a tier listener failed: ${e}`)
      }
    })
  },

  // ---- reading ---------------------------------------------------------------------------------------------------------

  // The cheapest way down (for /ttl notice).
  wayDown(server, key, r) {
    var p = r.parts || {}
    if (Number(r.h || 0) > 0) return `let your heat cool (-${this.envoyCounts(server, key) ? this.num(this.part('score').heat_decay_envoy, 3) : this.num(this.part('score').heat_decay, 2)} a day${this.envoyCounts(server, key) ? '' : '; an Envoy in office makes it -3'}) and keep a ward of the forest Calm`
    if (Number(p.cls || 0) > 0) return 'only a smaller Might lowers your class'
    return 'nothing presses you: quiet days keep it so'
  },

  lines(server, key) {
    var r = this.view(server, key)
    var p = r.parts || {}
    var self = this
    var out = [`${this.nameOf(server, key)}: ${this.tierName(r.tier)} (tier ${r.tier}) · score ${r.score} = class ${p.cls || 0} + rank ${p.rank || 0} + standing ${p.standing || 0} + heat ${p.heat || 0}`]
    var band = this.bandOf(server, key, r, r.score)
    if (band < Number(r.tier)) out.push(`  under its band for ${r.below} of ${this.num(this.part('tiers').fall_days, 3)} days: it falls to ${this.tierName(band)} then`)
    if (band > Number(r.tier)) out.push(`  it rises to ${this.tierName(band)} at the next world_day`)
    if (this.ageDays(server, key, r) < this.num(this.part('tiers').grace_days, 14)) out.push(`  young nation: held at tier 1 until it is ${this.num(this.part('tiers').grace_days, 14)} days old`)
    out.push(`  watchers: ${this.WATCHERS.map(w => `${w} ${self.stanceName(self.stanceOf(server, key, w, r))}`).join(' · ')}`)
    var rules = this.inForce(server, key)
    if (!rules.length) out.push('  rules in force: none')
    else rules.forEach(x => out.push(`  - ${x.text}${x.soon ? ' (soon)' : ''}`))
    if (this.embargoAny(server, key)) out.push('  EMBARGO: the western markets refuse your members after a dark deed')
    if (typeof TtlNoticeEvents !== 'undefined') try { TtlNoticeEvents.lines(server, key).forEach(l => out.push(l)) } catch (e) { console.warn(`[ttl] notice: event lines failed: ${e}`) } // GD-T12b
    out.push(`  the cheapest way down: ${this.wayDown(server, key, r)}`)
    return out
  },

  // The gazette's tier list (G14: names only): ["Name (Watched)"], tier 1+.
  gazette(server) {
    var nations = this.nations(server)
    var self = this
    return Object.keys(nations).map(k => ({ k: k, t: self.tier(server, k) })).filter(x => x.t > 0).sort((a, b) => b.t - a.t)
      .map(x => `${String(nations[x.k].name)} (${self.tierName(x.t)})`)
  }
}

TtlDay.step(65, 'notice', (server, day) => TtlNotice.step(server))

// EP5 hooks (market/politics.js): tariff_step at the rule's markets (never at a neutral market: politics returns before the
// hooks there), and the western embargo as a refusal.
if (typeof TtlPolitics !== 'undefined') {
  TtlPolitics.stepFns.push((server, player, market, nationKey) => {
    var self = TtlNotice
    var d = 0
    self.rowsFor('tariff_step').forEach(row => {
      if ((row.markets || []).map(String).indexOf(String(market.id)) < 0) return
      var v = self.rule(server, nationKey, 'tariff_step', row.watcher)
      if (v) d += Number(v)
    })
    return d
  })
  TtlPolitics.refusalFns.push((server, player, market) => {
    var key = TtlNotice.natKeyOf(server, player)
    if (key && TtlNotice.embargo(server, key, market.id)) return `${TtlMarket.title(market.id)} embargoes your nation after its dark deeds (the World's Notice).`
    return null
  })
}

// GD-T9 hook: a warm watcher of a contract's market adds reliability +1 more a week (export_slots).
if (typeof TtlContracts !== 'undefined') {
  TtlContracts.listen((server, c, ev) => {
    if (ev !== 'ship') return
    var w = TtlNotice.watcherOfMarket(c.market)
    if (!w || !(Number(TtlNotice.rule(server, c.key, 'export_slots', w)) > 0)) return
    var v = TtlContracts.read(server)
    v.rel[c.key] = Math.min(100, Number(v.rel[c.key] || 0) + 1)
    TtlContracts.save(server, v)
    console.info(`[ttl] notice: ${c.key} is warm with ${w}: contract reliability +1 (${v.rel[c.key]})`)
  })
}
