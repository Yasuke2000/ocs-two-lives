// priority: 63
// The typed treaty ledger (SO-P1 + SO-I3, SOCIETY_RESEARCH P1/I3, ECONOMY_POLITICS_DESIGN §5.6; knobs design/data/nations.toml
// [treaty]). Words bind; betrayal has a price. Types: alliance (until broken), nap (no war for N days), trade (a trade pact:
// needs road-linked nation markets, EP6, so it is refused until they exist), tribute (weekly coins from the offering
// nation's treasury to the other's: a transfer, never new money), vassal (the offering nation becomes the other's vassal),
// ceasefire (ends a war between them and forbids a new one for N days). Both owners sign: `/ttl nation treaty offer <nation>
// <type> [days] [secret] [coins]` then the other owner `/ttl nation treaty sign <nation> <type>`; offers lapse after
// offer_hours. Breaking one (`/ttl nation treaty break <nation> <type>`, also declaring war through a nap, an alliance or a
// ceasefire, or the old `/ttl nation unally`) costs the breaker's owner break_renown renown, marks the nation an
// OATHBREAKER for oathbreaker_days (one band worse at every canon market: market/shop.js +line) and gives the victim a casus
// belli for casus_days (SO-P4 reads TtlTreaty.casus). A SECRET treaty is never posted and never shown in `/ttl nation info`;
// only its two nations see it (`/ttl nation treaty list`); a covert intel report may turn it up (intel/intel.js); it comes
// to light when it is broken or invoked (TtlTreaty.reveal: "A secret pact comes to light: ...").
// The old alliance flag (`ally_to` in ttl.nations, both nations offering each other) is migrated at load into alliance
// treaties; `/ttl nation ally <nation>` now offers or signs an alliance treaty and TtlNations.allied reads the ledger
// (+lines in nations.js).
//
// API: TtlTreaty.of(server, key) -> [treaty] (both nations' view, secret ones included) · has(server, a, b, type)
//      offer/sign/breakTreaty(server, player, otherName, type, opts) · casus(server, victimKey, againstKey) · reveal(server, id, why)
//      oathbreaker(server, key) -> true while marked · onWar(server, attackerKey, defenderKey, player)
// Server persistentData `ttl.treaties` (JSON {seq, list: [{id, type, a (offered by), b, secret, at, until, coins, paid}],
//   offers: [{id, type, from, to, days, secret, coins, at}], oath: {key: until}, casus: {victimKey: {againstKey: until}},
//   wk (last tribute week), migrated}).
const TtlTreaty = {
  KEY: 'ttl.treaties',
  D: 86400000,
  TYPES: ['alliance', 'nap', 'trade', 'tribute', 'vassal', 'ceasefire'],

  conf() {
    return (TtlData.nations && TtlData.nations.treaty) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  read(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] treaties: ledger unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['list', 'offers'].forEach(k => { if (!Array.isArray(v[k])) v[k] = [] })
    ;['oath', 'casus'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  // Expired treaties and offers, and those of nations that no longer exist, drop out.
  prune(server, v) {
    var now = Date.now()
    var all = TtlNations.all(server)
    var hours = this.num(this.conf().offer_hours, 72)
    v.list = v.list.filter(t => all[t.a] && all[t.b] && (!t.until || Number(t.until) > now))
    v.offers = v.offers.filter(o => all[o.from] && all[o.to] && now - Number(o.at) < hours * 3600000)
    Object.keys(v.oath).forEach(k => { if (Number(v.oath[k]) <= now) delete v.oath[k] })
    Object.keys(v.casus).forEach(k => {
      Object.keys(v.casus[k]).forEach(j => { if (Number(v.casus[k][j]) <= now) delete v.casus[k][j] })
      if (!Object.keys(v.casus[k]).length) delete v.casus[k]
    })
    return v
  },

  state(server) {
    return this.prune(server, this.read(server))
  },

  pair(t, a, b) {
    return (t.a === a && t.b === b) || (t.a === b && t.b === a)
  },

  of(server, key) {
    return this.state(server).list.filter(t => t.a === key || t.b === key)
  },

  find(server, a, b, type) {
    var out = null
    this.state(server).list.forEach(t => { if (this.pair(t, a, b) && (!type || t.type === type)) out = t })
    return out
  },

  has(server, a, b, type) {
    return !!this.find(server, a, b, type)
  },

  oathbreaker(server, key) {
    return Number(this.state(server).oath[String(key)] || 0) > Date.now()
  },

  casus(server, victim, against) {
    return Number(((this.state(server).casus[String(victim)] || {})[String(against)]) || 0) > Date.now()
  },

  // SO-I4 (intel/covert.js): an exposed covert op gives its victim a casus belli against the actor for `days` days.
  grantCasus(server, victim, against, days) {
    var v = this.state(server)
    if (!v.casus[String(victim)]) v.casus[String(victim)] = {}
    v.casus[String(victim)][String(against)] = Date.now() + Number(days || this.num(this.conf().casus_days, 30)) * this.D
    this.write(server, v)
  },

  // A soul's nation is an oathbreaker: market/shop.js lowers their band one step at every canon market.
  playerOathbreaker(server, player) {
    try {
      var n = TtlNations.of(server, player)
      return !!n && this.oathbreaker(server, n.key)
    } catch (e) {
      return false
    }
  },

  typeDef(type) {
    return (this.conf().types || {})[String(type)] || {}
  },

  what(t, all) {
    var d = this.typeDef(t.type)
    var days = t.until ? Math.max(1, Math.round((Number(t.until) - Number(t.at)) / this.D)) : 0
    var txt = String(d.what || t.type).replace('{days}', String(days)).replace('{coins}', TtlEcon.text(Number(t.coins || 0)))
    if (t.type === 'tribute' || t.type === 'vassal') txt = txt.replace('{a}', all[t.a] ? all[t.a].name : '?').replace('{b}', all[t.b] ? all[t.b].name : '?')
    return txt
  },

  // ---- actions (owners; each throws a message for the player) --------------------------------------------------------

  offer(server, player, otherName, type, opts) {
    opts = opts || {}
    type = String(type)
    if (this.TYPES.indexOf(type) < 0) throw `a treaty is one of: ${this.TYPES.join(', ')}`
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    if (other.key === me.key) throw 'that is your own nation'
    var d = this.typeDef(type)
    if (d.enabled === false) throw String(d.refused || `${type} treaties are not possible yet`)
    if (typeof TtlRecognition !== 'undefined') TtlRecognition.treatyGate(server, me.key, other.key, type) // SO-P2: trade and vassal need recognised nations
    if (type === 'trade' && typeof TtlPolitics !== 'undefined') TtlPolitics.tradeGate(server, me.key, other.key) // EP5/EP6: two nation markets joined by road
    var war = TtlNations.warState(server, me.key, other.key)
    if (type === 'ceasefire' && war === 'none') throw `there is no war with ${other.rec.name} to end`
    if (type !== 'ceasefire' && war !== 'none') throw `you are at war with ${other.rec.name}: offer a ceasefire first`
    if (this.has(server, me.key, other.key, type)) throw `a ${type} with ${other.rec.name} is already in force`
    var days = opts.days ? Math.floor(Number(opts.days)) : this.num(d.days, 0)
    var lim = d.max_days ? this.num(d.max_days, 0) : 0
    if (days < 0 || (lim && days > lim) || (d.needs_days && days < 1)) throw `${type}: 1-${lim || 'any'} days`
    var coins = 0
    if (type === 'tribute') {
      coins = TtlEcon.amount(opts.coins || 0)
      if (coins < 1) throw 'a tribute needs a weekly sum (bronze)'
    }
    var v = this.state(server)
    v.offers = v.offers.filter(o => !(o.from === me.key && o.to === other.key && o.type === type))
    v.seq += 1
    var off = { id: v.seq, type: type, from: me.key, to: other.key, days: days, secret: !!opts.secret, coins: coins, at: Date.now() }
    v.offers.push(off)
    this.write(server, v)
    var all = TtlNations.all(server)
    TtlNations.tell(server, other.key, `${all[me.key].name} offers a ${opts.secret ? 'SECRET ' : ''}${type}: ${this.what({ type: type, a: me.key, b: other.key, at: 0, until: days ? days * this.D : 0, coins: coins }, all)}. The owner answers with /ttl nation treaty sign ${all[me.key].name} ${type}.`)
    console.info(`[ttl] treaties: ${all[me.key].name} offers ${type}${off.secret ? ' (secret)' : ''} to ${other.rec.name}`)
    return off
  },

  sign(server, player, otherName, type) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.state(server)
    var off = null
    v.offers.forEach(o => { if (o.from === other.key && o.to === me.key && o.type === String(type)) off = o })
    if (!off) throw `${other.rec.name} has not offered you a ${type}`
    v.offers = v.offers.filter(o => o !== off)
    v.seq += 1
    var now = Date.now()
    var t = { id: v.seq, type: off.type, a: off.from, b: off.to, secret: !!off.secret, at: now, until: off.days ? now + off.days * this.D : 0, coins: off.coins || 0, paid: '' }
    v.list.push(t)
    this.write(server, v)
    if (t.type === 'ceasefire' && TtlNations.warState(server, t.a, t.b) !== 'none') this.endWarQuiet(server, t.a, t.b)
    var all = TtlNations.all(server)
    var line = `${all[t.a].name} and ${all[t.b].name} sign ${t.secret ? 'a SECRET' : 'a'} ${t.type}: ${this.what(t, all)}.`
    TtlNations.tell(server, t.a, line)
    TtlNations.tell(server, t.b, line)
    if (!t.secret) {
      try {
        TtlNews.kind(server, 'treaty', { a: all[t.a].name, b: all[t.b].name, what: this.what(t, all) })
      } catch (e) {
        console.warn(`[ttl] treaties: news failed: ${e}`)
      }
      ;[t.a, t.b].forEach(k => {
        try {
          if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, k, 'treaty', { what: `${all[t.a].name} and ${all[t.b].name} signed a ${t.type}` })
        } catch (e) {
          console.warn(`[ttl] treaties: away note failed: ${e}`)
        }
      })
    }
    console.info(`[ttl] treaties: ${all[t.a].name} and ${all[t.b].name} signed ${t.type}${t.secret ? ' (secret)' : ''} #${t.id}`)
    return t
  },

  // The war ends without the usual player action (a signed ceasefire).
  endWarQuiet(server, a, b) {
    var all = TtlNations.all(server)
    all[a].wars = (all[a].wars || []).filter(w => w.with !== b)
    all[b].wars = (all[b].wars || []).filter(w => w.with !== a)
    TtlNations.save(server, all)
    try {
      TtlNews.kind(server, 'peace', { a: all[a].name, b: all[b].name })
    } catch (e) {
      console.warn(`[ttl] treaties: peace news failed: ${e}`)
    }
  },

  // Breaks a treaty in force: the breaker pays (renown, oathbreaker), the victim gets a casus belli, a secret one comes to
  // light. `player` may be null (a war declared through it is broken by the declaring nation's owner: player given).
  breakTreaty(server, player, breakerKey, otherKey, type, why) {
    var v = this.state(server)
    var t = null
    v.list.forEach(x => { if (this.pair(x, breakerKey, otherKey) && x.type === String(type)) t = x })
    if (!t) throw `no ${type} is in force with that nation`
    v.list = v.list.filter(x => x !== t)
    var c = this.conf()
    var now = Date.now()
    v.oath[breakerKey] = now + this.num(c.oathbreaker_days, 14) * this.D
    if (!v.casus[otherKey]) v.casus[otherKey] = {}
    v.casus[otherKey][breakerKey] = now + this.num(c.casus_days, 30) * this.D
    this.write(server, v)
    if (typeof TtlNotice !== 'undefined') try { TtlNotice.heat(server, breakerKey, 'oathbreaker') } catch (e) { console.error(`[ttl] treaties: notice heat failed: ${e}`) } // GD-T12a: oathbreaker heat (dark)
    var all = TtlNations.all(server)
    if (player) {
      try {
        TtlRep.addRenown(server, player, -this.num(c.break_renown, 10), `broke a ${t.type}`)
      } catch (e) {
        console.warn(`[ttl] treaties: renown cost failed: ${e}`)
      }
    }
    var a = all[breakerKey] ? all[breakerKey].name : '?'
    var b = all[otherKey] ? all[otherKey].name : '?'
    try {
      TtlNews.kind(server, 'treaty_broken', { a: a, b: b })
    } catch (e) {
      console.warn(`[ttl] treaties: news failed: ${e}`)
    }
    if (t.secret) this.revealed(server, t, all, 'broken')
    TtlNations.tell(server, breakerKey, `You broke the ${t.type} with ${b}. Every canon market will remember: oathbreaker for ${this.num(c.oathbreaker_days, 14)} days.`)
    TtlNations.tell(server, otherKey, `${a} broke its ${t.type} with you. You have a just cause against them for ${this.num(c.casus_days, 30)} days.`)
    try {
      if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, otherKey, 'treaty', { what: `${a} broke its ${t.type} with you` }, { urgent: true })
    } catch (e) {
      console.warn(`[ttl] treaties: away note failed: ${e}`)
    }
    console.info(`[ttl] treaties: ${a} broke ${t.type} #${t.id} with ${b} (${why || 'by hand'})`)
    return t
  },

  breakBy(server, player, otherName, type) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    return this.breakTreaty(server, player, me.key, other.key, type, 'by hand')
  },

  revealed(server, t, all, why) {
    try {
      TtlNews.post(server, 'world_news', `A secret pact comes to light: **${all[t.a] ? all[t.a].name : '?'}** and **${all[t.b] ? all[t.b].name : '?'}** were bound by ${this.what(t, all)} (${why}).`)
    } catch (e) {
      console.warn(`[ttl] treaties: reveal news failed: ${e}`)
    }
  },

  // A secret treaty that is invoked (a secret ally joins a war, SO-W1) comes to light and is public from then on.
  reveal(server, id, why) {
    var v = this.state(server)
    var t = null
    v.list.forEach(x => { if (Number(x.id) === Number(id)) t = x })
    if (!t || !t.secret) return false
    t.secret = false
    this.write(server, v)
    this.revealed(server, t, TtlNations.all(server), why || 'invoked')
    return true
  },

  // nations.js declareWar (+line): a war through a nap, an alliance or a ceasefire breaks it; refused under a vassal pact.
  onWar(server, attackerKey, defenderKey, player) {
    var self = this
    ;['nap', 'ceasefire', 'alliance', 'trade', 'tribute', 'vassal'].forEach(type => {
      if (self.has(server, attackerKey, defenderKey, type)) self.breakTreaty(server, player, attackerKey, defenderKey, type, 'war declared')
    })
  },

  // The old `/ttl nation ally <nation>`: signs the other's alliance offer, else offers one (public). 'allied' | 'offered'.
  allyCompat(server, player, otherName) {
    var me = TtlNations.requireOwner(server, player)
    var other = TtlNations.find(server, otherName)
    var v = this.state(server)
    if (v.offers.some(o => o.from === other.key && o.to === me.key && o.type === 'alliance')) {
      this.sign(server, player, otherName, 'alliance')
      return 'allied'
    }
    this.offer(server, player, otherName, 'alliance', {})
    return 'offered'
  },

  // ---- the weekly tick: tribute ----------------------------------------------------------------------------------------

  daily(server) {
    var v = this.state(server)
    var wk = TtlEcon.weekKey()
    if (v.wk === wk) return this.write(server, v)
    v.wk = wk
    var all = TtlNations.all(server)
    var changed = false
    v.list.forEach(t => {
      if (t.type !== 'tribute' || t.paid === wk) return
      var from = all[t.a]
      var to = all[t.b]
      var pay = Math.min(Number(from.treasury || 0), Number(t.coins || 0))
      from.treasury = Number(from.treasury || 0) - pay
      to.treasury = Number(to.treasury || 0) + pay
      t.paid = wk
      changed = true
      console.info(`[ttl] treaties: tribute ${from.name} -> ${to.name}: ${pay} of ${t.coins} bronze`)
      if (pay < Number(t.coins || 0)) {
        TtlNations.tell(server, t.b, `${from.name} could pay only ${TtlEcon.text(pay)} of its tribute this week.`)
        TtlNations.tell(server, t.a, `Your treasury could pay only ${TtlEcon.text(pay)} of the tribute to ${to.name}.`)
      }
    })
    if (changed) TtlNations.save(server, all)
    this.write(server, v)
  },

  // ---- migration of the old alliance flag ----------------------------------------------------------------------------

  migrate(server) {
    var v = this.read(server)
    if (v.migrated) return 0
    var all = TtlNations.all(server)
    var n = 0
    var keys = Object.keys(all)
    keys.forEach(a => keys.forEach(b => {
      if (a >= b) return
      var mutual = (all[a].ally_to || []).indexOf(b) >= 0 && (all[b].ally_to || []).indexOf(a) >= 0
      if (!mutual || v.list.some(t => t.type === 'alliance' && ((t.a === a && t.b === b) || (t.a === b && t.b === a)))) return
      v.seq += 1
      v.list.push({ id: v.seq, type: 'alliance', a: a, b: b, secret: false, at: Date.now(), until: 0, coins: 0, paid: '' })
      n++
    }))
    keys.forEach(k => { all[k].ally_to = [] })
    v.migrated = Date.now()
    TtlNations.save(server, all)
    this.write(server, v)
    console.info(`[ttl] treaties: migrated ${n} alliance(s) from ally_to`)
    return n
  },

  // ---- read-outs -------------------------------------------------------------------------------------------------------

  // `/ttl nation info` (+line in nations.js lines): the PUBLIC treaties of a nation (secret ones never).
  infoLines(server, key) {
    var all = TtlNations.all(server)
    var pub = this.of(server, key).filter(t => !t.secret).map(t => `${t.type} with ${all[t.a === key ? t.b : t.a].name}`)
    var out = [`  treaties: ${pub.join(', ') || 'none'}`]
    if (this.oathbreaker(server, key)) out.push('  OATHBREAKER: a treaty was broken; every canon market remembers.')
    return out
  },

  // `/ttl nation treaty list`: the soul's own nation sees its secret treaties and its offers.
  listLines(server, key) {
    var all = TtlNations.all(server)
    var v = this.state(server)
    var self = this
    var out = []
    this.of(server, key).forEach(t => {
      var other = all[t.a === key ? t.b : t.a].name
      out.push(`${t.secret ? '[secret] ' : ''}${t.type} with ${other}: ${self.what(t, all)}${t.until ? ` (until ${new Date(Number(t.until)).toISOString().substring(0, 10)})` : ''}`)
    })
    v.offers.filter(o => o.to === key).forEach(o => out.push(`offer from ${all[o.from].name}: ${o.secret ? 'secret ' : ''}${o.type} (sign with /ttl nation treaty sign ${all[o.from].name} ${o.type})`))
    v.offers.filter(o => o.from === key).forEach(o => out.push(`your offer to ${all[o.to].name}: ${o.secret ? 'secret ' : ''}${o.type}`))
    if (!out.length) out.push('no treaties and no offers')
    return out
  }
}

TtlDay.step(61, 'treaties', (server, day) => TtlTreaty.daily(server))

ServerEvents.loaded(event => {
  try {
    TtlTreaty.migrate(event.server)
  } catch (e) {
    console.error(`[ttl] treaties: migration failed: ${e}`)
  }
})

// Owners:  /ttl nation treaty offer <nation> <type> [days] [secret] [coins]  ·  sign <nation> <type>  ·  break <nation> <type>
// Members: /ttl nation treaty list
// Ops:     /ttl nation treaty expect <nationA> <nationB> <type> active|secret|offered|none
//          /ttl nation treaty expect oathbreaker <nation> yes|no · casus <victim> <against> yes|no · info <nation> has|lacks <word>
//          /ttl nation treaty test tribute   (runs this week's tribute now, the week mark cleared)
//          /ttl nation treaty test renown <player> <n>   (sets the renown bonus: a known start for the break cost)
// The player commands tell a refusal in red; expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] treaties: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] treaties: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }

  var offer = own((ctx, p) => {
    var a = words(ctx)
    if (a.length < 2) throw 'usage: /ttl nation treaty offer <nation> <type> [days] [secret] [coins]'
    var opts = {}
    a.slice(2).forEach(w => {
      if (w === 'secret') opts.secret = true
      else if (/^\d+$/.test(w) && opts.days === undefined) opts.days = Number(w)
      else if (/^\d+$/.test(w)) opts.coins = Number(w)
    })
    TtlTreaty.offer(server(ctx), p, a[0], a[1], opts)
    p.tell(Text.green(`Offered. It holds once the other owner signs.`))
    return 1
  })

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var key = name => {
      var n = TtlNations.byName(s, name)
      if (!n) throw `no nation ${name}`
      return n.key
    }
    var got
    if (a[0] === 'oathbreaker') got = TtlTreaty.oathbreaker(s, key(a[1])) ? 'yes' : 'no'
    else if (a[0] === 'casus') got = TtlTreaty.casus(s, key(a[1]), key(a[2])) ? 'yes' : 'no'
    else if (a[0] === 'info') {
      var text = TtlNations.lines(s, key(a[1])).join('\n')
      var has = text.indexOf(a[3]) >= 0
      got = a[2] === 'has' ? (has ? 'has' : 'lacks') : has ? 'has' : 'lacks'
      want = a[2]
    } else {
      var ka = key(a[0])
      var kb = key(a[1])
      var t = TtlTreaty.find(s, ka, kb, a[2])
      var v = TtlTreaty.state(s)
      got = t ? (t.secret ? 'secret' : 'active') : v.offers.some(o => o.type === a[2] && ((o.from === ka && o.to === kb) || (o.from === kb && o.to === ka))) ? 'offered' : 'none'
    }
    if (got !== want) throw `treaty: expected ${a.join(' ')}, got ${got}`
    say(ctx, `treaty: ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation').then(Commands.literal('treaty')
    .then(Commands.literal('offer').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(offer)))
    .then(Commands.literal('sign').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var a = words(ctx)
      TtlTreaty.sign(server(ctx), p, a[0], a[1])
      return 1
    }))))
    .then(Commands.literal('break').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var a = words(ctx)
      TtlTreaty.breakBy(server(ctx), p, a[0], a[1])
      return 1
    }))))
    .then(Commands.literal('list').executes(own((ctx, p) => {
      var n = TtlNations.require(server(ctx), p)
      TtlTreaty.listLines(server(ctx), n.key).forEach(l => p.tell(Text.gold(l)))
      return 1
    })))
    .then(Commands.literal('test').requires(ops).then(Commands.literal('renown').then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('n', Arguments.INTEGER.create(event)).executes(logged(ctx => {
        var p = Arguments.PLAYER.getResult(ctx, 'target')
        p.persistentData.putInt('ttl.renown.bonus', Number(Arguments.INTEGER.getResult(ctx, 'n')))
        say(ctx, `treaty: renown bonus of ${p.username} set`)
        return 1
      })))))
      .then(Commands.literal('tribute').executes(logged(ctx => {
      var v = TtlTreaty.read(server(ctx))
      v.wk = ''
      v.list.forEach(t => { t.paid = '' })
      TtlTreaty.write(server(ctx), v)
      TtlTreaty.daily(server(ctx))
      say(ctx, 'treaty: tribute run')
      return 1
    }))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
