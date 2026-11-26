// priority: 62
// War (SO-W1 + SO-P4 + SO-W3: design/architecture/world-state.md §6.5, SOCIETY_RESEARCH W1/W3/P4, world/build/GRAND_DESIGN.md
// §5.1; knobs design/data/nations.toml [war]; PvP itself is pvp/pvp.js). COUNTRIES FIGHT COUNTRIES, FAIRLY.
//   Muster     `/ttl nation muster`: the members' named subordinates and legionnaires from their RECORDS (TtlSub.forceOf, GR1:
//              not fallen/unsustained, not injured or away, no office but the General's; legion entries with a name), only
//              members seen within seen_days (X13); the General's owner's units x the office's `muster` (SO-S1). Stored on the
//              nation as rec.muster {n, cp, at, by} (intel reports read it) for muster_valid_hours.
//   Declare    TtlNations.declareWar (+line) comes here: owner, Life 2, rank min_rank+, a fresh muster >= army_min, the
//              target not an ally, not Rebuilding, active (a member seen within accept_or_active_days) and within value_band
//              of our value unless we hold a CASUS BELLI against it (SO-P4: TtlTreaty.casus). Without one: renown
//              declare_renown x unprovoked_mult and the AGGRESSOR mark for aggressor_days (market/shop.js +line: one band
//              worse). With one: declare_renown. The war starts after [diplomacy] war_notice_hours or when the defender
//              accepts. The declaration line shows both nations' Might (T7).
//   During     kills between the two nations' members (EntityEvents.death; pvp.js allows the blows only in war hours) score
//              score.kill; TtlWar.score(server, a, b, n, why) for raid objectives (SO-W2 later).
//   Ending     surrender (surrender_cost_pct of the loser's treasury to the winner), max_days on points (the `war` step of
//              world_day, order 65), a champion duel, or a mutual peace. The loser is Rebuilding for rebuilding_days (no
//              declarations against it; nations.js +line: upkeep x rebuilding_upkeep). A winning DEFENDER may demand
//              reparations within reparations_hours (cap reparations_cap_pct of the attacker's treasury, plus tribute_weeks of
//              its weekly upkeep); what the attacker lacks is owed and paid by the `war` step.
//   Champions  (SO-W3) an owner offers a champion duel (stake score | surrender | honour), the other owner accepts; the two
//              champions fight inside an arena (pvp.js: arenas allow PvP); the blow that would be fatal is cancelled and
//              decides the duel (TtlWar.duelBlow, called by pvp.js).
// API: TtlWar.muster(server, player) · declare(server, player, targetName) · accept(server, player, attackerName) ·
//      surrender(server, player, otherName) · peace(server, player, otherName) · reparations(server, player, otherName, gold)
//      · score(server, keyA, keyB, n, why) · warOf(server, a, b) · rebuilding(server, key) · upkeepMult(server, key) ·
//      aggressor(server, key) · playerAggressor(server, player) · duelOffer/duelAccept/duelOpen/duelBlow/duelResolve ·
//      daily(server) · lines(server, key)
// Server persistentData `ttl.wars` (JSON {seq, list: [{id, a (attacker), b, declared, active_at, casus, score: {a, b},
//   ends, state: pending|active|over, winner, how, over_at, peace: [key]}], rebuild: {key: until}, aggressor: {key: until},
//   repar: {defenderKey: {from, until, done}}, owed: [{from, to, n}], duels: [{id, a, b, stake, ca, cb, at, until, open, war}],
//   waive: {key: true} (test hook)}).
// The nations' own `wars` entries (nations.js) keep {with, declared, active_at, by} + `id` (this ledger's).
const TtlWar = {
  KEY: 'ttl.wars',
  H: 3600000,
  D: 86400000,

  conf() {
    return (TtlData.nations && TtlData.nations.war) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] war: ledger unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['list', 'owed', 'duels'].forEach(k => { if (!Array.isArray(v[k])) v[k] = [] })
    ;['rebuild', 'aggressor', 'repar', 'waive'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  name(server, key) {
    return TtlNations.nameOfKey(server, key)
  },

  // The open war (pending or active) between two nations, or null.
  warOf(server, a, b) {
    var w = null
    this.read(server).list.forEach(x => {
      if (x.state !== 'over' && ((x.a === a && x.b === b) || (x.a === b && x.b === a))) w = x
    })
    return w
  },

  rebuilding(server, key) {
    return Number(this.read(server).rebuild[String(key)] || 0) > Date.now()
  },

  upkeepMult(server, key) {
    return this.rebuilding(server, key) ? this.num(this.conf().rebuilding_upkeep, 0.5) : 1
  },

  aggressor(server, key) {
    return Number(this.read(server).aggressor[String(key)] || 0) > Date.now()
  },

  playerAggressor(server, player) {
    try {
      var n = TtlNations.of(server, player)
      return !!n && this.aggressor(server, n.key)
    } catch (e) {
      return false
    }
  },

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  mightText(server, key) {
    try {
      if (typeof TtlMight !== 'undefined') return TtlMight.ofNation(server, key).cls
    } catch (e) {
      console.warn(`[ttl] war: might unreadable: ${e}`)
    }
    return '?'
  },

  note(server, key, what, urgent) {
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'war', { what: what }, { urgent: !!urgent }) } catch (e) { console.error(`[ttl] war: away note failed: ${e}`) }
  },

  news(server, text) {
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', text) } catch (e) { console.warn(`[ttl] war: news failed: ${e}`) }
  },

  // ---- the muster ------------------------------------------------------------------------------------------------------

  // Seen within `days` (TtlAway: online counts unless a test marked the soul offline; the ledger's last seen otherwise).
  seenWithin(server, uuid, days) {
    try {
      if (typeof TtlAway === 'undefined') return true
      var r = TtlAway.load(server)[String(uuid)]
      if (TtlSub.online(server, String(uuid)) && !(r && r.test)) return true
      return !!(r && r.seen && Date.now() - Number(r.seen) <= Number(days) * this.D)
    } catch (e) {
      return true
    }
  },

  seen(server, uuid) {
    return this.seenWithin(server, uuid, this.num(this.conf().seen_days, 7))
  },

  // Counts now: {n, cp, by: {name: n}}.
  count(server, key) {
    var general = null
    try {
      if (typeof TtlOffice !== 'undefined') general = TtlOffice.holder(server, key, 'general')
    } catch (e) {
      general = null
    }
    var mult = 1
    try {
      if (typeof TtlOffice !== 'undefined') mult = Number(TtlOffice.effect(server, key, 'muster', 1))
    } catch (e) {
      mult = 1
    }
    var total = 0
    var cp = 0
    var by = {}
    var self = this
    TtlNations.membersOf(key).forEach(u => {
      var uid = String(u)
      if (!self.seen(server, uid)) return
      var units = TtlSub.forceOf(server, uid, x => {
        var e = x.entry || {}
        if (x.src === 'legion') return String(x.name || '') !== ''
        if (e.st === 'injured' || e.st === 'away') return false
        var post = String(e.post || '')
        if (post.indexOf('office:') === 0 && post !== 'office:general') return false
        return true
      })
      var m = general && general.counts && general.owner === uid ? mult : 1
      var n = units.length * m
      total += n
      units.forEach(x => { cp += Number(x.cp || 0) })
      if (units.length) by[TtlNations.nameOfId(server, u)] = n
    })
    return { n: Math.floor(total), cp: Math.round(cp), by: by }
  },

  muster(server, player) {
    TtlNations.requireLife2(player)
    var nat = TtlNations.require(server, player)
    var c = this.count(server, nat.key)
    var all = TtlNations.all(server)
    all[nat.key].muster = { n: c.n, cp: c.cp, at: Date.now(), by: String(player.username) }
    TtlNations.save(server, all)
    console.info(`[ttl] war: ${nat.rec.name} mustered ${c.n} under arms (CP ${c.cp}) by ${player.username}`)
    TtlNations.tell(server, nat.key, `${player.username} musters the army of ${nat.rec.name}: ${c.n} under arms (needed to declare war: ${this.num(this.conf().army_min, 5)}).`)
    return c
  },

  freshMuster(rec) {
    var m = rec.muster
    if (!m || !m.at) return 0
    if (Date.now() - Number(m.at) > this.num(this.conf().muster_valid_hours, 24) * this.H) return 0
    return Number(m.n || 0)
  },

  // ---- declaring -------------------------------------------------------------------------------------------------------

  active(server, key) {
    var days = this.num(this.conf().accept_or_active_days, 7)
    var self = this
    return TtlNations.membersOf(key).some(u => self.seenWithin(server, String(u), days))
  },

  // The refusal of a declaration (first word = the reason key), or '' with ctx {casus}.
  declareRefusal(server, me, other, ctx) {
    var c = this.conf()
    // Test hook (`ttl nation war test <p> waive on`): the older nation tests check the flag mechanics without an army.
    var waived = !!this.read(server).waive[me.key]
    if (other.key === me.key) return 'self: that is your own nation'
    if (typeof TtlCouncil !== 'undefined' && TtlCouncil.lawEffect(server, 'no_war', false) === true) return 'truce: the Walpurgis Truce holds: no nation may declare a war' // SO-P3: a council world law
    if (TtlNations.allied(server, me.key, other.key)) return `allied: ${other.rec.name} is your ally: end the alliance first`
    if (TtlNations.warState(server, me.key, other.key) !== 'none') return `war: there already is a war with ${other.rec.name}`
    if (!waived && this.rankIndex(me.rec.rank) < this.rankIndex(c.min_rank)) return `rank: a nation of rank ${c.min_rank} or higher may declare war`
    if (this.rebuilding(server, other.key)) return `rebuilding: ${other.rec.name} is rebuilding after a lost war`
    if (waived) return ''
    var army = this.freshMuster(me.rec)
    if (army < this.num(c.army_min, 5)) return `army: no army: a fresh muster of ${c.army_min} named subordinates is needed (/ttl nation muster; last: ${army})`
    if (!this.active(server, other.key)) return `dormant: nobody of ${other.rec.name} was seen for ${c.accept_or_active_days} days: a dormant nation cannot be attacked`
    ctx.casus = typeof TtlTreaty !== 'undefined' && TtlTreaty.casus(server, me.key, other.key)
    if (!ctx.casus) {
      var band = c.value_band || [0.5, 2.0]
      var mine = Number((TtlNations.value(server, me.key) || {}).total || 0)
      var theirs = Number((TtlNations.value(server, other.key) || {}).total || 0)
      if (theirs < mine * Number(band[0]) || theirs > mine * Number(band[1])) return `band: ${other.rec.name} (value ${theirs}) is outside ${Math.round(Number(band[0]) * 100)}-${Math.round(Number(band[1]) * 100)}% of your value (${mine}); only a casus belli allows it`
    }
    var fee = this.declareFee()
    if (fee > 0 && Number((TtlNations.all(server)[me.key] || {}).treasury || 0) < fee) return `funds: a declaration of war costs ${TtlEcon.text(fee)} from the treasury` // EP5: economy.toml [sinks] war_declare
    return ''
  },

  // EP5 (ECONOMY_POLITICS_DESIGN §5.6 war demand): the declaration fee, economy.toml [sinks] war_declare (0 without it).
  declareFee() {
    try {
      return TtlEcon.fee('war_declare')
    } catch (e) {
      return 0
    }
  },

  declare(server, player, targetName) {
    var me = TtlNations.requireOwner(server, player)
    TtlNations.requireLife2(player)
    var other = TtlNations.find(server, targetName)
    var ctx = {}
    var why = this.declareRefusal(server, me, other, ctx)
    if (why) throw why
    var c = this.conf()
    if (typeof TtlTreaty !== 'undefined') TtlTreaty.onWar(server, me.key, other.key, player) // SO-P1: a war breaks a nap, ceasefire, pact
    if (!this.read(server).waive[me.key]) {
      var fee = this.declareFee()
      if (fee > 0) {
        var fall = TtlNations.all(server)
        fall[me.key].treasury = Math.max(0, Number(fall[me.key].treasury || 0) - fee)
        TtlNations.save(server, fall)
        TtlEcon.note(server, 'sink', fee, 'war:declare')
      }
    }
    var renown = this.num(c.declare_renown, 5) * (ctx.casus ? 1 : this.num(c.unprovoked_mult, 2))
    try {
      if (renown > 0) TtlRep.addRenown(server, player, -renown, ctx.casus ? 'declared a just war' : 'declared war without a cause')
    } catch (e) {
      console.warn(`[ttl] war: renown cost failed: ${e}`)
    }
    var hours = Number(TtlNations.conf().diplomacy.war_notice_hours)
    var now = Date.now()
    var v = this.read(server)
    v.seq += 1
    var id = v.seq
    var w = { id: id, a: me.key, b: other.key, declared: now, active_at: now + hours * this.H, casus: !!ctx.casus, score: { a: 0, b: 0 }, state: 'pending', peace: [] }
    w.ends = w.active_at + this.num(c.max_days, 7) * this.D
    v.list.push(w)
    if (!ctx.casus) v.aggressor[me.key] = now + this.num(c.aggressor_days, 14) * this.D
    this.write(server, v)
    var all = TtlNations.all(server)
    all[me.key].wars = (all[me.key].wars || []).concat([{ with: other.key, declared: now, active_at: w.active_at, by: me.key, id: id }])
    all[other.key].wars = (all[other.key].wars || []).concat([{ with: me.key, declared: now, active_at: w.active_at, by: me.key, id: id }])
    all[me.key].ally_to = (all[me.key].ally_to || []).filter(k => k !== other.key)
    all[other.key].ally_to = (all[other.key].ally_to || []).filter(k => k !== me.key)
    TtlNations.save(server, all)
    try { if (typeof TtlChronicle !== 'undefined') TtlChronicle.note(server, 'war_declared', player, { a: me.key, b: other.key }) } catch (e) { console.error(`[ttl] war: chronicle note failed: ${e}`) }
    if (typeof TtlNotice !== 'undefined') try { TtlNotice.heat(server, me.key, ctx.casus ? 'war_declared' : 'war_unprovoked') } catch (e) { console.error(`[ttl] war: notice heat failed: ${e}`) } // GD-T12a
    var when = hours > 0 ? `in ${hours} hours, or when ${other.rec.name} accepts` : 'now'
    var cause = ctx.casus ? 'with a just cause' : 'without a cause'
    var line = `${me.rec.name} (${this.mightText(server, me.key)}) has declared war on ${other.rec.name} (${this.mightText(server, other.key)}) ${cause}. It begins ${when}.`
    console.info(`[ttl] war: ${line} (war #${id})`)
    try {
      TtlDiscordStory.post(server, 'war', [player.username, TtlRegistry.nameOf(server, other.rec.owner)], line, TtlDiscord.isBot(me.rec.name) || TtlDiscord.isBot(other.rec.name))
    } catch (e) {
      console.warn(`[ttl] war: story post failed: ${e}`)
    }
    this.news(server, line)
    TtlNations.tell(server, me.key, `War on ${other.rec.name} is declared ${cause}; it begins ${when}.${ctx.casus ? '' : ` The canon markets mark you an aggressor for ${c.aggressor_days} days.`}`)
    TtlNations.tell(server, other.key, `${me.rec.name} has declared war on you; it begins ${when}. The owner may accept it now: /ttl nation war accept ${me.rec.name}`)
    this.note(server, other.key, `${me.rec.name} declared war on you`, true)
    this.note(server, me.key, `you declared war on ${other.rec.name}`, false)
    return hours
  },

  // The defender's owner accepts: the war starts now.
  accept(server, player, attackerName) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, attackerName)
    var v = this.read(server)
    var w = null
    v.list.forEach(x => { if (x.state === 'pending' && x.a === other.key && x.b === me.key) w = x })
    if (!w) throw `nowar: ${other.rec.name} has not declared war on you (or it already began)`
    this.activate(server, v, w)
    this.write(server, v)
    TtlNations.tell(server, me.key, `You accept the war with ${other.rec.name}: it begins now.`)
    TtlNations.tell(server, other.key, `${me.rec.name} accepts the war: it begins now.`)
    this.news(server, `${me.rec.name} accepts the war of ${other.rec.name}. It begins now.`)
    return w
  },

  activate(server, v, w) {
    var now = Date.now()
    w.active_at = Math.min(Number(w.active_at), now - 1000)
    w.state = 'active'
    w.ends = w.active_at + this.num(this.conf().max_days, 7) * this.D
    var all = TtlNations.all(server)
    ;[[w.a, w.b], [w.b, w.a]].forEach(pair => {
      if (!all[pair[0]]) return
      ;(all[pair[0]].wars || []).forEach(x => { if (x.with === pair[1]) x.active_at = w.active_at })
    })
    TtlNations.save(server, all)
  },

  // Keeps the ledger in step: wars whose notice ran out are active; wars the nations no longer carry are over.
  sync(server, v) {
    var now = Date.now()
    var self = this
    v.list.forEach(w => {
      if (w.state === 'over') return
      if (TtlNations.warState(server, w.a, w.b) === 'none') {
        w.state = 'over'
        w.how = w.how || 'ended'
        w.over_at = now
        return
      }
      if (w.state === 'pending' && Number(w.active_at) <= now) {
        w.state = 'active'
        w.ends = Number(w.active_at) + self.num(self.conf().max_days, 7) * self.D
      }
    })
  },

  // ---- scoring ---------------------------------------------------------------------------------------------------------

  score(server, killerKey, victimKey, n, why) {
    var v = this.read(server)
    this.sync(server, v)
    var w = null
    v.list.forEach(x => { if (x.state === 'active' && ((x.a === killerKey && x.b === victimKey) || (x.a === victimKey && x.b === killerKey))) w = x })
    if (!w) return false
    var side = w.a === killerKey ? 'a' : 'b'
    w.score[side] = Number(w.score[side] || 0) + Number(n)
    this.write(server, v)
    console.info(`[ttl] war: #${w.id} ${this.name(server, killerKey)} +${n} (${why}) -> ${this.name(server, w.a)} ${w.score.a} : ${w.score.b} ${this.name(server, w.b)}`)
    return true
  },

  onKill(server, killer, victim) {
    var a = TtlNations.of(server, killer)
    var b = TtlNations.of(server, victim)
    if (!a || !b || a.key === b.key || !TtlNations.atWar(server, a.key, b.key)) return
    if (typeof TtlPvp !== 'undefined' && !TtlPvp.inWarHours(server)) return
    this.score(server, a.key, b.key, this.num((this.conf().score || {}).kill, 1), `${killer.username} killed ${victim.username}`)
  },

  // ---- ending ----------------------------------------------------------------------------------------------------------

  // Ends war w: winner (key or ''), how (surrender, points, draw, peace, champion). Writes v.
  finish(server, v, w, winner, how) {
    var c = this.conf()
    var now = Date.now()
    w.state = 'over'
    w.winner = winner || ''
    w.how = how
    w.over_at = now
    var loser = winner ? (winner === w.a ? w.b : w.a) : ''
    if (loser) v.rebuild[loser] = now + this.num(c.rebuilding_days, 7) * this.D
    if (winner && winner === w.b) v.repar[w.b] = { from: w.a, until: now + this.num(c.reparations_hours, 48) * this.H, done: false }
    this.write(server, v)
    var all = TtlNations.all(server)
    if (all[w.a]) all[w.a].wars = (all[w.a].wars || []).filter(x => x.with !== w.b)
    if (all[w.b]) all[w.b].wars = (all[w.b].wars || []).filter(x => x.with !== w.a)
    TtlNations.save(server, all)
    try { if (typeof TtlChronicle !== 'undefined') TtlChronicle.note(server, 'war_ended', null, { a: w.a, b: w.b, name: winner ? this.name(server, winner) : '' }) } catch (e) { console.error(`[ttl] war: chronicle note failed: ${e}`) }
    if (winner && typeof TtlNotice !== 'undefined') try { TtlNotice.heat(server, winner, 'war_won') } catch (e) { console.error(`[ttl] war: notice heat failed: ${e}`) } // GD-T12a
    var an = this.name(server, w.a)
    var bn = this.name(server, w.b)
    var line = !winner ? `The war between ${an} and ${bn} ends (${how}): ${w.score.a} : ${w.score.b}.`
      : `${this.name(server, winner)} wins the war against ${this.name(server, loser)} (${how}, ${w.score.a} : ${w.score.b}).`
    console.info(`[ttl] war: ${line} (war #${w.id})`)
    this.news(server, line)
    ;[w.a, w.b].forEach(k => {
      TtlNations.tell(server, k, line)
      this.note(server, k, line, true)
    })
    if (loser) TtlNations.tell(server, loser, `${this.name(server, loser)} is rebuilding: no nation may declare war on it for ${c.rebuilding_days} days, and its upkeep is halved.`)
    if (winner && winner === w.b) TtlNations.tell(server, w.b, `As the winning defender you may demand reparations within ${c.reparations_hours} hours: /ttl nation reparations ${an} <gold>.`)
    return line
  },

  transfer(server, fromKey, toKey, bronze) {
    var all = TtlNations.all(server)
    if (!all[fromKey] || !all[toKey]) return 0
    var n = Math.max(0, Math.min(Math.floor(Number(bronze)), Number(all[fromKey].treasury || 0)))
    all[fromKey].treasury = Number(all[fromKey].treasury || 0) - n
    all[toKey].treasury = Number(all[toKey].treasury || 0) + n
    TtlNations.save(server, all)
    return n
  },

  surrender(server, player, otherName) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.read(server)
    this.sync(server, v)
    var w = null
    v.list.forEach(x => { if (x.state !== 'over' && ((x.a === me.key && x.b === other.key) || (x.a === other.key && x.b === me.key))) w = x })
    if (!w) throw `nowar: there is no war with ${other.rec.name}`
    var cost = Math.floor(Number(me.rec.treasury || 0) * this.num(this.conf().surrender_cost_pct, 25) / 100)
    var paid = this.transfer(server, me.key, other.key, cost)
    console.info(`[ttl] war: ${me.rec.name} surrenders to ${other.rec.name}, paying ${paid} bronze`)
    return this.finish(server, v, w, other.key, 'surrender')
  },

  // A peace both owners offer ends the war without a winner.
  peace(server, player, otherName) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.read(server)
    this.sync(server, v)
    var w = null
    v.list.forEach(x => { if (x.state !== 'over' && ((x.a === me.key && x.b === other.key) || (x.a === other.key && x.b === me.key))) w = x })
    if (!w) throw `nowar: there is no war with ${other.rec.name}`
    if (!Array.isArray(w.peace)) w.peace = []
    if (w.peace.indexOf(me.key) < 0) w.peace.push(me.key)
    if (w.peace.indexOf(other.key) >= 0) {
      this.finish(server, v, w, '', 'peace')
      return true
    }
    this.write(server, v)
    TtlNations.tell(server, other.key, `${me.rec.name} offers peace: the owner answers with /ttl nation peace ${me.rec.name}.`)
    return false
  },

  reparations(server, player, otherName, gold) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.read(server)
    var r = v.repar[me.key]
    if (!r || r.from !== other.key || r.done) throw `norepar: ${me.rec.name} has no claim to reparations from ${other.rec.name}`
    if (Date.now() > Number(r.until)) throw `late: the ${this.conf().reparations_hours} hours to demand reparations are over`
    var want = Math.floor(Number(gold)) * 100
    if (!(want >= 0)) throw 'gold: give a whole number of gold'
    var c = this.conf()
    var cap = Math.floor(Number(other.rec.treasury || 0) * this.num(c.reparations_cap_pct, 50) / 100)
    if (want > cap) throw `cap: at most ${TtlEcon.text(cap) || '0 bronze'} (${c.reparations_cap_pct}% of their treasury)`
    var tribute = 0
    try {
      var team = TtlNations.teamByKey(other.key)
      tribute = Math.round(TtlEcon.fee('upkeep_per_chunk_week') * (team ? TtlNationClaims.count(team) : 0) * this.num(c.tribute_weeks, 2))
    } catch (e) {
      tribute = 0
    }
    var total = want + tribute
    var paid = this.transfer(server, other.key, me.key, total)
    v = this.read(server)
    v.repar[me.key].done = true
    if (paid < total) v.owed.push({ from: other.key, to: me.key, n: total - paid })
    this.write(server, v)
    var line = `${other.rec.name} pays ${me.rec.name} reparations: ${TtlEcon.text(paid) || '0 bronze'}${paid < total ? `, ${TtlEcon.text(total - paid)} owed` : ''}.`
    console.info(`[ttl] war: ${line} (asked ${want}, tribute ${tribute})`)
    this.news(server, line)
    TtlNations.tell(server, me.key, line)
    TtlNations.tell(server, other.key, line)
    return { paid: paid, owed: total - paid, tribute: tribute }
  },

  // The `war` step of world_day (and the test hook): pending wars start, wars past max_days end on points, owed
  // reparations are paid from what the debtor holds.
  daily(server, forceEnd) {
    var v = this.read(server)
    this.sync(server, v)
    var now = Date.now()
    var self = this
    var due = v.list.filter(w => w.state === 'active' && (forceEnd || Number(w.ends) <= now))
    this.write(server, v)
    due.forEach(w => {
      var vv = self.read(server)
      var ww = null
      vv.list.forEach(x => { if (x.id === w.id) ww = x })
      if (!ww || ww.state === 'over') return
      var winner = ww.score.a > ww.score.b ? ww.a : ww.score.b > ww.score.a ? ww.b : ''
      self.finish(server, vv, ww, winner, winner ? 'points' : 'draw')
    })
    v = this.read(server)
    v.owed = v.owed.filter(o => {
      var paid = self.transfer(server, o.from, o.to, o.n)
      o.n -= paid
      if (paid > 0) console.info(`[ttl] war: ${self.name(server, o.from)} paid ${paid} owed reparations to ${self.name(server, o.to)}`)
      return o.n > 0
    })
    v.duels = v.duels.filter(d => Number(d.until) > now)
    this.write(server, v)
  },

  // ---- champion duels (SO-W3) ------------------------------------------------------------------------------------------

  STAKES: ['score', 'surrender', 'honour'],

  memberUuid(server, key, name, fallback) {
    if (!name) return fallback
    var p = server.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `champion: ${name} is not online`
    if (TtlNations.membersOf(key).map(String).indexOf(TtlLife.uuid(p)) < 0) throw `champion: ${name} is not a member of your nation`
    return TtlLife.uuid(p)
  },

  duelOffer(server, player, otherName, stake, champion) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    if (other.key === me.key) throw 'self: that is your own nation'
    if (this.STAKES.indexOf(String(stake)) < 0) throw `stake: the stake is ${this.STAKES.join(', ')}`
    var war = TtlNations.atWar(server, me.key, other.key)
    if (stake !== 'honour' && !war) throw `nowar: a duel for ${stake} needs an active war with ${other.rec.name} (stake honour needs none)`
    var v = this.read(server)
    v.duels = v.duels.filter(d => !(d.a === me.key && d.b === other.key))
    var c = this.conf()
    v.seq += 1
    var d = { id: v.seq, a: me.key, b: other.key, stake: String(stake), ca: this.memberUuid(server, me.key, champion, TtlLife.uuid(player)), cb: '', at: Date.now(),
      until: Date.now() + this.num(c.champion_hours, 24) * this.H, open: false, war: !!war }
    v.duels.push(d)
    this.write(server, v)
    TtlNations.tell(server, other.key, `${me.rec.name} challenges you to a champion duel (stake: ${stake}). The owner answers with /ttl nation duel accept ${me.rec.name} [champion]; the champions meet in an arena.`)
    console.info(`[ttl] war: ${me.rec.name} offers ${other.rec.name} a champion duel for ${stake}`)
    return d
  },

  duelAccept(server, player, otherName, champion) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.read(server)
    var d = null
    v.duels.forEach(x => { if (x.a === other.key && x.b === me.key && !x.open && Number(x.until) > Date.now()) d = x })
    if (!d) throw `noduel: ${other.rec.name} has offered you no champion duel`
    d.cb = this.memberUuid(server, me.key, champion, TtlLife.uuid(player))
    d.open = true
    this.write(server, v)
    var line = `A champion duel between ${other.rec.name} and ${me.rec.name} (stake: ${d.stake}): the champions meet in an arena.`
    TtlNations.tell(server, me.key, line)
    TtlNations.tell(server, other.key, line)
    this.news(server, line)
    console.info(`[ttl] war: duel #${d.id} open: ${other.rec.name} vs ${me.rec.name} (${d.stake})`)
    return d
  },

  // The open duel between two souls (by uuid), or null.
  duelOpen(server, ua, ub) {
    var d = null
    var now = Date.now()
    this.read(server).duels.forEach(x => {
      if (x.open && Number(x.until) > now && ((x.ca === ua && x.cb === ub) || (x.ca === ub && x.cb === ua))) d = x
    })
    return d
  },

  // pvp.js: a blow between two champions inside an arena. true = it was the fatal one and is taken (cancel it).
  duelBlow(server, attacker, victim, damage) {
    var d = this.duelOpen(server, TtlLife.uuid(attacker), TtlLife.uuid(victim))
    if (!d) return false
    if (Number(damage) < Number(victim.getHealth())) return false
    this.duelResolve(server, d.id, TtlLife.uuid(attacker))
    return true
  },

  duelResolve(server, id, winnerUuid) {
    var v = this.read(server)
    var d = null
    v.duels.forEach(x => { if (x.id === Number(id)) d = x })
    if (!d) throw `noduel: no duel #${id}`
    v.duels = v.duels.filter(x => x !== d)
    this.write(server, v)
    var winKey = String(winnerUuid) === d.ca ? d.a : d.b
    var loseKey = winKey === d.a ? d.b : d.a
    var c = this.conf()
    var line = `${this.name(server, winKey)}'s champion defeats ${this.name(server, loseKey)}'s in a champion duel (stake: ${d.stake}).`
    console.info(`[ttl] war: ${line} (duel #${d.id})`)
    this.news(server, line)
    TtlNations.tell(server, winKey, line)
    TtlNations.tell(server, loseKey, line)
    if (d.stake === 'score') this.score(server, winKey, loseKey, this.num((c.score || {}).champion, 10), 'champion duel')
    else if (d.stake === 'surrender') {
      var vv = this.read(server)
      this.sync(server, vv)
      var w = null
      vv.list.forEach(x => { if (x.state !== 'over' && ((x.a === winKey && x.b === loseKey) || (x.a === loseKey && x.b === winKey))) w = x })
      if (w) {
        var loserRec = TtlNations.all(server)[loseKey]
        this.transfer(server, loseKey, winKey, Math.floor(Number(loserRec ? loserRec.treasury : 0) * this.num(c.surrender_cost_pct, 25) / 100))
        this.finish(server, vv, w, winKey, 'champion')
      }
    } else {
      var champ = TtlSub.online(server, String(winnerUuid))
      if (champ) try { TtlRep.addRenown(server, champ, this.num(c.champion_renown, 5), 'won a champion duel') } catch (e) { console.warn(`[ttl] war: renown failed: ${e}`) }
    }
    return line
  },

  // ---- display ---------------------------------------------------------------------------------------------------------

  lines(server, key) {
    var v = this.read(server)
    this.sync(server, v)
    var self = this
    var out = []
    v.list.filter(w => w.state !== 'over' && (w.a === key || w.b === key)).forEach(w => {
      var mine = w.a === key ? 'a' : 'b'
      var other = w.a === key ? w.b : w.a
      out.push(`  war #${w.id} with ${self.name(server, other)}: ${w.state}${w.casus ? '' : ' (no casus belli)'} · score ${w.score[mine]} : ${w.score[mine === 'a' ? 'b' : 'a']}` +
        (w.state === 'active' ? ` · ends ${new Date(Number(w.ends)).toISOString().slice(0, 16)}` : ` · begins ${new Date(Number(w.active_at)).toISOString().slice(0, 16)}`))
    })
    if (this.rebuilding(server, key)) out.push('  REBUILDING: no declarations against you, upkeep halved')
    if (this.aggressor(server, key)) out.push('  AGGRESSOR: the canon markets serve you one band worse')
    var rec = TtlNations.all(server)[key]
    var army = rec ? this.freshMuster(rec) : 0
    out.push(`  army: ${army ? `${army} under arms (mustered)` : 'no fresh muster (/ttl nation muster)'}`)
    return out
  }
}

TtlDay.step(65, 'war', (server, day) => TtlWar.daily(server, false))

// War points for a kill between the two nations' members.
EntityEvents.death(event => {
  try {
    var victim = event.entity
    if (!victim || !victim.isPlayer()) return
    var killer = event.source ? event.source.actual : null
    if (!killer || !killer.isPlayer() || TtlLife.uuid(killer) === TtlLife.uuid(victim)) return
    TtlWar.onKill(victim.getServer(), killer, victim)
  } catch (e) {
    console.error(`[ttl] war: kill scoring failed: ${e}`)
  }
})

// /ttl nation muster | surrender <nation> | reparations <nation> <gold> | duel <nation> <stake> [champion] |
//            duel accept <nation> [champion] | war accept <nation> | war status    (Brigadier merges these into /ttl nation)
// Ops:     /ttl nation war test <player> muster <n> | nomuster | activate | kill <victim> | end | daily | duelwin <winner> | reset |
//                                        rebuild off | waive on|off (no rank, army, activity or band check: the older nation tests)
//          /ttl nation war expect <player> army <n> | state <nation> none|pending|active | score <nation> <mine> <theirs> |
//                                        rebuilding yes|no | aggressor yes|no | upkeep <mult> | trydeclare <nation> ok|<reason> |
//                                        winner <nation> <winner|draw|none> | duel <nation> open|offered|none
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] war: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z]+: /, '')))
      console.info(`[ttl] war: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /no nation called/.test(String(e)) ? 'unknown' : /Life 2/.test(String(e)) ? 'life2' : String(e).split(':')[0])
  var strArg = name => Commands.argument(name, Arguments.STRING.create(event))
  var str = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.require(s, p)
    var v
    if (a[1] === 'muster') {
      var all = TtlNations.all(s)
      all[n.key].muster = { n: Number(a[2]), cp: 0, at: Date.now(), by: 'test' }
      TtlNations.save(s, all)
    } else if (a[1] === 'nomuster') {
      var al = TtlNations.all(s)
      delete al[n.key].muster
      TtlNations.save(s, al)
    } else if (a[1] === 'activate') {
      v = TtlWar.read(s)
      v.list.forEach(w => { if (w.state === 'pending' && (w.a === n.key || w.b === n.key)) TtlWar.activate(s, v, w) })
      TtlWar.write(s, v)
    } else if (a[1] === 'kill') TtlWar.onKill(s, p, who(s, a[2]))
    else if (a[1] === 'end') TtlWar.daily(s, true)
    else if (a[1] === 'daily') TtlWar.daily(s, false)
    else if (a[1] === 'duelwin') {
      var winner = who(s, a[2])
      var d = null
      TtlWar.read(s).duels.forEach(x => { if (x.open && (x.a === n.key || x.b === n.key)) d = x })
      if (!d) throw 'no open duel'
      TtlWar.duelResolve(s, d.id, TtlLife.uuid(winner))
    } else if (a[1] === 'reset') {
      v = TtlWar.read(s)
      v.list = v.list.filter(w => w.a !== n.key && w.b !== n.key)
      delete v.rebuild[n.key]
      delete v.aggressor[n.key]
      delete v.repar[n.key]
      delete v.waive[n.key]
      v.owed = v.owed.filter(o => o.from !== n.key && o.to !== n.key)
      v.duels = v.duels.filter(x => x.a !== n.key && x.b !== n.key)
      TtlWar.write(s, v)
    } else if (a[1] === 'waive') {
      v = TtlWar.read(s)
      if (a[2] === 'off') delete v.waive[n.key]
      else v.waive[n.key] = true
      TtlWar.write(s, v)
    } else if (a[1] === 'rebuild') {
      v = TtlWar.read(s)
      delete v.rebuild[n.key]
      TtlWar.write(s, v)
    } else throw 'nation war test <player> muster <n> | nomuster | activate | kill <victim> | end | daily | duelwin <player> | reset | rebuild off | waive on|off'
    say(ctx, `war: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.of(s, p)
    var want = a[a.length - 1]
    var got
    var other = () => TtlNations.find(s, a[2])
    var lastWar = o => {
      var w = null
      TtlWar.read(s).list.forEach(x => { if ((x.a === n.key && x.b === o.key) || (x.a === o.key && x.b === n.key)) w = x })
      return w
    }
    if (a[1] === 'army') got = String(n ? TtlWar.freshMuster(TtlNations.all(s)[n.key]) : 0)
    else if (a[1] === 'state') got = n ? TtlNations.warState(s, n.key, other().key) : 'none'
    else if (a[1] === 'score') {
      var w = lastWar(other())
      got = w ? `${w.score[w.a === n.key ? 'a' : 'b']}` : 'none'
      if (w && a.length > 4) {
        got = `${got} ${w.score[w.a === n.key ? 'b' : 'a']}`
        want = `${a[3]} ${a[4]}`
      }
    } else if (a[1] === 'rebuilding') got = n && TtlWar.rebuilding(s, n.key) ? 'yes' : 'no'
    else if (a[1] === 'aggressor') got = n && TtlWar.aggressor(s, n.key) ? 'yes' : 'no'
    else if (a[1] === 'upkeep') got = String(n ? TtlWar.upkeepMult(s, n.key) : 1)
    else if (a[1] === 'trydeclare') {
      try {
        TtlNations.declareWar(s, p, a[2])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] war: declaration refused: ${e}`)
        got = reason(e)
      }
    } else if (a[1] === 'winner') {
      var ww = lastWar(other())
      got = !ww ? 'none' : ww.state !== 'over' ? 'none' : ww.winner ? TtlWar.name(s, ww.winner) : 'draw'
    } else if (a[1] === 'duel') {
      var o = other()
      var d = null
      TtlWar.read(s).duels.forEach(x => { if ((x.a === n.key && x.b === o.key) || (x.a === o.key && x.b === n.key)) d = x })
      got = !d ? 'none' : d.open ? 'open' : 'offered'
    } else throw 'nation war expect <player> army|state <nation>|score <nation> <mine> [theirs]|rebuilding|aggressor|upkeep|trydeclare <nation>|winner <nation>|duel <nation> <value>'
    if (got !== want) throw `war ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `war ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation')
    .then(Commands.literal('muster').executes(own((ctx, p) => {
      var c = TtlWar.muster(server(ctx), p)
      p.tell(Text.gold(`Mustered: ${c.n} under arms${Object.keys(c.by).length ? ` (${Object.keys(c.by).map(k => `${k} ${c.by[k]}`).join(', ')})` : ''}.`))
      return 1
    })))
    .then(Commands.literal('surrender').then(strArg('name').executes(own((ctx, p) => {
      TtlWar.surrender(server(ctx), p, str(ctx, 'name'))
      return 1
    }))))
    .then(Commands.literal('reparations').then(strArg('name').then(Commands.argument('gold', Arguments.INTEGER.create(event)).executes(own((ctx, p) => {
      var r = TtlWar.reparations(server(ctx), p, str(ctx, 'name'), Arguments.INTEGER.getResult(ctx, 'gold'))
      p.tell(Text.green(`Reparations: ${TtlEcon.text(r.paid) || '0 bronze'} paid${r.owed ? `, ${TtlEcon.text(r.owed)} owed` : ''}.`))
      return 1
    })))))
    .then(Commands.literal('duel')
      .then(Commands.literal('accept').then(strArg('name').executes(own((ctx, p) => {
        TtlWar.duelAccept(server(ctx), p, str(ctx, 'name'), '')
        return 1
      })).then(strArg('champion').executes(own((ctx, p) => {
        TtlWar.duelAccept(server(ctx), p, str(ctx, 'name'), str(ctx, 'champion'))
        return 1
      })))))
      .then(strArg('name').then(strArg('stake').executes(own((ctx, p) => {
        TtlWar.duelOffer(server(ctx), p, str(ctx, 'name'), str(ctx, 'stake'), '')
        p.tell(Text.gold('The challenge is sent.'))
        return 1
      })).then(strArg('champion').executes(own((ctx, p) => {
        TtlWar.duelOffer(server(ctx), p, str(ctx, 'name'), str(ctx, 'stake'), str(ctx, 'champion'))
        p.tell(Text.gold('The challenge is sent.'))
        return 1
      }))))))
    .then(Commands.literal('war')
      .then(Commands.literal('accept').then(strArg('name').executes(own((ctx, p) => {
        TtlWar.accept(server(ctx), p, str(ctx, 'name'))
        return 1
      }))))
      .then(Commands.literal('status').executes(own((ctx, p) => {
        var n = TtlNations.require(server(ctx), p)
        TtlWar.lines(server(ctx), n.key).forEach(l => p.tell(Text.of(l)))
        return 1
      })))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
