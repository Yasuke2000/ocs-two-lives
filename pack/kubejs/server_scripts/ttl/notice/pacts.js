// priority: 50
// Court pacts (GD-T12b, world/build/GRAND_DESIGN.md §4b.1 "Court pact with"; data design/data/notice.toml [[pact]]). Gazel's
// treaty (ep. 16), Carrion's non-aggression pact (ep. 19): a WARM watcher's envoy may offer a pact (the `pact` envoy of
// notice/events.js, from tier `court_pact`); accepting costs a gift bought at that court's market (nations.toml
// [[envoy.court]] gift: from the treasury, the market's coffer share and trade, a sink like SO-M1's gift) and holds `days`.
//   Held at once   tier - 1 (two at tier 3); a pact ends (nothing owed, never "oathbreaker": that is for player treaties) when
//                  the watcher's stance is no longer warm (checked in the notice_events step) or its days run out.
//   Effects        per [[pact]] row: dwargon fee_mult (specialist hire fee, settle/specialists.js feeFns) and slots (+ masters
//                  per settlement, specialists.js +line); guild no_challenge, survey (survey jobs a week at most) and desk_any
//                  (the guild_desk rule at any stance); west favoured (tariff -9 at those markets from favoured_tier) and
//                  no_tribute; lords no_fealty and tariff0 (markets at tariff 0); church needs `milestone` (C13, not yet in
//                  world.toml: refused).
// API: TtlPacts.def(w) · has(server, key, w) · list(server, key) · cap(server, key) · can(server, key, w) -> '' | reason ·
//      grant(server, key, w, why) · end(server, key, w, why) · effect(server, key, knob) -> [values] · feeMult · slots · daily
// Storage: inside TtlNotice's record (server `ttl.notice`): pacts {"<watcher>": {until, at, by}}.
const TtlPacts = {
  D: 86400000,

  defs() {
    return (typeof TtlData !== 'undefined' && TtlData.notice && TtlData.notice.pact) || []
  },

  def(w) {
    var out = null
    this.defs().forEach(p => { if (String(p.watcher) === String(w)) out = p })
    return out
  },

  view(server, key) {
    return TtlNotice.view(server, key)
  },

  has(server, key, w) {
    if (!key) return false
    var p = (this.view(server, key).pacts || {})[String(w)]
    return !!p && Number(p.until) > Date.now()
  },

  list(server, key) {
    var pacts = this.view(server, key).pacts || {}
    var now = Date.now()
    return Object.keys(pacts).filter(w => Number(pacts[w].until) > now)
  },

  cap(server, key) {
    return Math.max(0, TtlNotice.tier(server, key) - 1)
  },

  // Why the watcher's pact cannot be had now ('' = it can).
  can(server, key, w) {
    var d = this.def(w)
    if (!d) return `none: ${w} makes no court pacts`
    if (d.milestone !== undefined && !TtlNotice.milestone(server, d.milestone)) return `milestone: a pact with ${TtlNotice.watcher(w) ? TtlNotice.watcher(w).title : w} waits for its time`
    // The court_pact row is a watcher = "all" row (warm only): its tier gates, each watcher's own stance decides.
    var row = TtlNotice.rowsFor('court_pact')[0]
    if (!row || TtlNotice.tier(server, key) < Number(row.tier)) return `rule: no court pact below tier ${row ? row.tier : 3}`
    if (TtlNotice.stance(server, key, w) < 1) return 'stance: only a warm watcher offers a pact'
    if (this.has(server, key, w)) return 'held: that pact holds already'
    if (this.list(server, key).length >= this.cap(server, key)) return `cap: tier ${TtlNotice.tier(server, key)} holds ${this.cap(server, key)} pact(s) at once`
    return ''
  },

  // The gift for a watcher's pact: {bronze, market, court} (nations.toml [[envoy.court]] of the row's `court`).
  gift(w) {
    var d = this.def(w) || {}
    var court = typeof TtlEnvoy !== 'undefined' && d.court ? TtlEnvoy.court(String(d.court)) : null
    return { bronze: TtlEcon.amount((court && court.gift) || d.gift || { silver: 5 }), market: court && court.market ? String(court.market) : '', court: court }
  },

  grant(server, key, w, why) {
    var d = this.def(w)
    if (!d) throw `none: ${w} makes no court pacts`
    var all = TtlNotice.read(server)
    var r = TtlNotice.rec(all, key)
    var now = Date.now()
    r.pacts[String(w)] = { at: now, until: now + TtlNotice.num(d.days, 30) * this.D, by: String(why || '') }
    TtlNotice.save(server, all)
    var name = TtlNotice.nameOf(server, key)
    var title = (TtlNotice.watcher(w) || { title: w }).title
    console.info(`[ttl] pacts: ${name} holds a court pact with ${w} for ${TtlNotice.num(d.days, 30)} days (${why || 'test'})`)
    try {
      TtlNations.tell(server, key, `A court pact with ${title}: ${d.text || ''} (${TtlNotice.num(d.days, 30)} days).`)
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', `${name} and ${title} seal a court pact.`)
      TtlAway.noteNation(server, key, 'notice', { place: name, what: `a court pact with ${title}: ${d.text || ''}` }, { key: `notice:pact:${key}:${w}` })
    } catch (e) {
      console.warn(`[ttl] pacts: announcing failed: ${e}`)
    }
    return r.pacts[String(w)]
  },

  end(server, key, w, why) {
    var all = TtlNotice.read(server)
    var r = TtlNotice.rec(all, key)
    if (!r.pacts[String(w)]) return false
    delete r.pacts[String(w)]
    TtlNotice.save(server, all)
    var title = (TtlNotice.watcher(w) || { title: w }).title
    console.info(`[ttl] pacts: ${TtlNotice.nameOf(server, key)}'s court pact with ${w} ends (${why})`)
    try {
      TtlAway.noteNation(server, key, 'notice', { place: TtlNotice.nameOf(server, key), what: `the court pact with ${title} ends (${why})` }, { key: `notice:pactend:${key}:${w}` })
    } catch (e) {
      console.warn(`[ttl] pacts: ledger line failed: ${e}`)
    }
    return true
  },

  // Every value of `knob` among the nation's pacts in force.
  effect(server, key, knob) {
    var self = this
    var out = []
    if (!key) return out
    this.list(server, key).forEach(w => {
      var d = self.def(w)
      if (d && d[knob] !== undefined) out.push(d[knob])
    })
    return out
  },

  feeMult(server, key) {
    return this.effect(server, key, 'fee_mult').reduce((m, v) => m * Number(v), 1)
  },

  slots(server, key) {
    return this.effect(server, key, 'slots').reduce((m, v) => m + Number(v), 0)
  },

  flag(server, key, knob) {
    return this.effect(server, key, knob).some(v => !!v)
  },

  // The notice_events step: pacts past their days, or whose watcher is no longer warm, end.
  daily(server) {
    var self = this
    var all = TtlNotice.peek(server)
    Object.keys(all).forEach(key => {
      var pacts = all[key].pacts || {}
      Object.keys(pacts).forEach(w => {
        try {
          if (Number(pacts[w].until) <= Date.now()) self.end(server, key, w, 'its days ran out')
          else if (TtlNotice.stance(server, key, w) < 1) self.end(server, key, w, 'the watcher is no longer warm')
        } catch (e) {
          console.error(`[ttl] pacts: ${key}/${w} not checked: ${e}`)
        }
      })
    })
  },

  lines(server, key) {
    var self = this
    var pacts = this.view(server, key).pacts || {}
    return this.list(server, key).map(w => `  court pact with ${(TtlNotice.watcher(w) || { title: w }).title}: ${(self.def(w) || {}).text || ''} · ${Math.max(0, Math.ceil((Number(pacts[w].until) - Date.now()) / self.D))} days left`)
  }
}

// T8 hook (settle/specialists.js feeFns): a pact with Dwargon halves a master's hire fee.
if (typeof TtlSpecialists !== 'undefined') TtlSpecialists.feeFns.push((server, key, d) => TtlPacts.feeMult(server, key))

// EP5 hook (market/politics.js stepFns): a western pact is favoured trade at its markets from favoured_tier; the lords' pact is
// tariff 0 at theirs (both: the step clamps at favoured).
if (typeof TtlPolitics !== 'undefined') {
  TtlPolitics.stepFns.push((server, player, market, nationKey) => {
    var d = 0
    TtlPacts.list(server, nationKey).forEach(w => {
      var p = TtlPacts.def(w) || {}
      var tier = TtlNotice.tier(server, nationKey)
      if ((p.favoured || []).map(String).indexOf(String(market.id)) >= 0 && tier >= TtlNotice.num(p.favoured_tier, 3)) d -= 9
      if ((p.tariff0 || []).map(String).indexOf(String(market.id)) >= 0) d -= 9
    })
    return d
  })
}
