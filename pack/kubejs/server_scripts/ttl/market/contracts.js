// priority: 55
// Export contracts (GD-T9, world/build/GRAND_DESIGN.md §4 T9, §2.2 "Trade pact, export contracts"; INSPIRATION X10; knobs
// design/data/market.toml [contract] [[contract.good]]). Trade with the Beast Kingdom (S2 ep. 25-26); Dwargon's coin.
//   Sign     `/ttl contract sign <market> <good> <units>` (the nation's owner, by a keeper of one of the market's shops; the
//            shop screen's "Export contracts" lists the offers): units a week for [contract] weeks at the good's price x
//            price_mult, fixed now. The nation needs a Warehouse (CL3); open contracts per nation by rank (per_rank) +
//            steward_extra while the Steward counts.
//   Ship     the `contracts` step of world_day (order 40, after the workers' output of the same day) counts each open
//            contract's days; every days_per_week it takes the units from the nation's Warehouse (TtlWorkers.take: all or
//            nothing; the Warehouse ships, there is no Trader worker: CL3 deferred it). Delivered: the market's coffer pays
//            units x price x (1 + bonus_max x reliability / 100) (x famine_mult for provisions in a famine there) into the
//            treasury (never more than the coffer holds, A7), reliability + reliability_week, + rep_week with the market's
//            faction for every member (TtlEnvoy.repTo: also offline), a `pact` ledger line for every member (live or
//            waiting, world/away.js). Short: a miss, reliability + reliability_miss, a `pact` line ("at risk"); misses_void misses void it,
//            void_fee from the treasury (a sink; what it holds) and an urgent `pact` line. Shipped `weeks` times: done
//            (SO-M3 objective `contract`).
//   Not here a haul contract covering a shortfall (EP4 hauls stay player work), the embargo/war void (canon markets have no
//            ruler until thrones), trade-pact volume (SO-E1 pacts are nation to nation).
// Hooks for GD-T12a (the Notice ledger): TtlContracts.reliability(server, key) · of(server, key) · listen(fn(server, c, ev))
//   with ev 'ship' | 'miss' | 'void' | 'done'. The Notice's export_slots (tier 3+): a cold western watcher / Dwargon refuses new
//   contracts at its markets (sign), a warm one gives +1 slot (capOf) and +1 reliability a week (notice/notice.js listener).
// API: goods() · good(id) · sign(server, player, market, good, units) · cancel(server, player, ref) · daily(server)
//      · ship(server, c) · capOf(server, key) · offers(market) · lines(server, key)
// Server persistentData `ttl.contracts` (JSON {seq, open: {n: {n, key, market, good, item, units, price, weeks, shipped,
//   misses, days, signed, by, paid, last: {day, ok, paid}}}, rel: {nationKey: 0-100}, hist: [{n, key, market, good, state,
//   shipped, misses, at}], test: {atmarket: {uuid: 1}}}).
const TtlContracts = {
  KEY: 'ttl.contracts',
  listeners: [],

  conf() {
    return (TtlData.market || {}).contract || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  goods() {
    return this.conf().good || []
  },

  good(id) {
    var out = null
    this.goods().forEach(g => { if (String(g.id) === String(id)) out = g })
    return out
  },

  offers(market) {
    return this.goods().filter(g => (g.markets || []).map(String).indexOf(String(market)) >= 0)
  },

  listen(fn) {
    if (typeof fn === 'function') this.listeners.push(fn)
  },

  tellAll(server, c, ev) {
    this.listeners.forEach(fn => {
      try {
        fn(server, c, ev)
      } catch (e) {
        console.error(`[ttl] contracts: a listener failed: ${e}`)
      }
    })
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] contracts: records unreadable, starting over: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['open', 'rel', 'test'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    if (!v.test.atmarket) v.test.atmarket = {}
    if (!Array.isArray(v.hist)) v.hist = []
    v.seq = Number(v.seq || 0)
    return v
  },

  save(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  reliability(server, key) {
    var r = this.read(server).rel[String(key)]
    return r === undefined ? this.num(this.conf().reliability_start, 50) : Number(r)
  },

  of(server, key) {
    var v = this.read(server)
    return Object.keys(v.open).map(n => v.open[n]).filter(c => c.key === String(key))
  },

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  capOf(server, key) {
    var rec = TtlNations.all(server)[key]
    if (!rec) return 0
    var n = this.num((this.conf().per_rank || {})[String(rec.rank)], 1)
    if (typeof TtlOffice !== 'undefined') {
      try {
        var h = TtlOffice.holder(server, key, 'steward')
        if (h && h.counts) n += this.num(this.conf().steward_extra, 1)
      } catch (e) {
        console.warn(`[ttl] contracts: steward unreadable: ${e}`)
      }
    }
    if (typeof TtlNotice !== 'undefined') try { if (['west', 'dwargon'].some(w => Number(TtlNotice.rule(server, key, 'export_slots', w)) > 0)) n += 1 } catch (e) { console.warn(`[ttl] contracts: notice slots unreadable: ${e}`) } // GD-T12a: a warm watcher, +1 slot
    return n
  },

  atMarket(server, player, market) {
    if (this.read(server).test.atmarket[String(TtlLife.uuid(player))]) return true
    try {
      return (TtlShop.conf().shop || []).some(sh => String(sh.market) === String(market) && TtlShop.near(server, player, String(sh.id)))
    } catch (e) {
      return false
    }
  },

  unitPrice(g) {
    return Math.max(1, Math.round(TtlEcon.amount(g.price || { bronze: 1 }) * this.num(this.conf().price_mult, 1.1) * 100) / 100)
  },

  sign(server, player, market, goodId, units) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: contracts are for souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var m = TtlMarket.markets().filter(x => String(x.id) === String(market))[0]
    if (!m) throw `market: no canon market ${market}`
    var g = this.good(goodId)
    if (!g || (g.markets || []).map(String).indexOf(String(m.id)) < 0) throw `good: ${TtlMarket.title(m.id)} signs no contract for ${goodId} (${this.offers(m.id).map(x => x.id).join(', ') || 'nothing'})`
    var c = this.conf()
    var n = Math.floor(Number(units))
    if (!(n >= this.num(c.units_min, 4) && n <= this.num(c.units_max, 64))) throw `units: ${this.num(c.units_min, 4)} to ${this.num(c.units_max, 64)} a week`
    if (!this.atMarket(server, player, m.id)) throw `market: sign at the ${TtlMarket.title(m.id)} market (by one of its shopkeepers)`
    if (typeof TtlNotice !== 'undefined' && TtlNotice.watcherOfMarket(m.id) && Number(TtlNotice.rule(server, nat.key, 'export_slots', TtlNotice.watcherOfMarket(m.id))) < 0) throw `notice: ${TtlMarket.title(m.id)} signs no new contract with a nation its rulers watch coldly (the World's Notice)` // GD-T12a: export_slots
    if (typeof TtlWorkers === 'undefined' || !TtlWorkers.hasWarehouse(server, nat.key)) throw 'warehouse: a contract ships from your nation\'s Warehouse (register one)'
    var open = this.of(server, nat.key).length
    var cap = this.capOf(server, nat.key)
    if (open >= cap) throw `cap: a ${nat.rec.rank} keeps ${cap} contract${cap === 1 ? '' : 's'} open`
    var v = this.read(server)
    v.seq += 1
    var rec = { n: v.seq, key: String(nat.key), market: String(m.id), good: String(g.id), item: String(g.item), units: n, price: this.unitPrice(g),
      weeks: this.num(c.weeks, 4), shipped: 0, misses: 0, days: 0, signed: Date.now(), by: String(player.username), paid: 0, last: null }
    v.open[String(v.seq)] = rec
    if (v.rel[nat.key] === undefined) v.rel[nat.key] = this.num(c.reliability_start, 50)
    this.save(server, v)
    console.info(`[ttl] contracts: ${nat.rec.name} signs #${rec.n} with ${m.id}: ${n} ${g.id} a week for ${rec.weeks} weeks at ${rec.price} bronze (${player.username})`)
    TtlNations.tell(server, nat.key, `${nat.rec.name} signs an export contract with ${TtlMarket.title(m.id)}: ${n} ${g.title.toLowerCase()} a week for ${rec.weeks} weeks.`)
    return rec
  },

  // The owner gives a contract up: it counts as void (the fee, reliability as two misses).
  cancel(server, player, ref) {
    var nat = TtlNations.requireOwner(server, player)
    var mine = this.of(server, nat.key)
    var c = String(ref) === 'last' ? mine[mine.length - 1] : mine.filter(x => Number(x.n) === Number(ref))[0]
    if (!c) throw `none: ${nat.rec.name} has no open contract ${ref}`
    var v = this.read(server)
    var rec = v.open[String(c.n)]
    v.rel[c.key] = Math.max(0, this.reliability(server, c.key) + 2 * this.num(this.conf().reliability_miss, -15))
    this.save(server, v)
    return this.voidIt(server, rec, 'given up')
  },

  famine(server, market) {
    try {
      return TtlMarket.activeEvents(TtlMarket.read(server), String(market)).some(e => e.id === 'famine')
    } catch (e) {
      return false
    }
  },

  // A ledger line for every member (world/away.js: live for an online soul, unread for one away; the Link rule for `pact`).
  members(server, key, kind, args, opts) {
    TtlNations.membersOf(key).map(String).forEach(u => {
      try {
        TtlAway.note(server, u, kind, args, { coins: opts.coins || 0, key: opts.key, urgent: !!opts.urgent })
      } catch (e) {
        console.warn(`[ttl] contracts: ledger line for ${u} failed: ${e}`)
      }
    })
  },

  // One week's shipment of contract `c` (a record of v.open; the caller saves nothing: this reads and writes itself).
  ship(server, n) {
    var v = this.read(server)
    var c = v.open[String(n)]
    if (!c) return null
    var cf = this.conf()
    var g = this.good(c.good) || { title: c.good, category: '' }
    var got = TtlWorkers.take(server, c.key, c.item, c.units)
    var day = TtlDay.index(Date.now())
    var place = TtlMarket.title(c.market)
    var rel = this.reliability(server, c.key)
    if (got >= c.units) {
      var mult = 1 + this.num(cf.bonus_max, 0.15) * rel / 100
      if (String(g.category) === 'provisions' && this.famine(server, c.market)) mult *= this.num(cf.famine_mult, 2)
      var want = Math.floor(c.units * Number(c.price) * mult)
      var paid = TtlMarket.cofferPay(server, c.market, want)
      var all = TtlNations.all(server)
      if (all[c.key] && paid > 0) {
        all[c.key].treasury = Number(all[c.key].treasury || 0) + paid
        TtlNations.save(server, all)
      }
      v = this.read(server)
      c = v.open[String(n)]
      c.shipped += 1
      c.paid = Number(c.paid || 0) + paid
      c.last = { day: day, ok: 1, paid: paid }
      rel = Math.min(100, rel + this.num(cf.reliability_week, 5))
      v.rel[c.key] = rel
      var done = c.shipped >= c.weeks
      if (done) {
        delete v.open[String(n)]
        v.hist.push({ n: c.n, key: c.key, market: c.market, good: c.good, state: 'done', shipped: c.shipped, misses: c.misses, at: Date.now() })
        v.hist = v.hist.slice(-40)
      }
      this.save(server, v)
      var rep = this.num(cf.rep_week, 1)
      var m = TtlShop.market(c.market)
      if (rep && m && m.faction && typeof TtlEnvoy !== 'undefined') TtlNations.membersOf(c.key).map(String).forEach(u => TtlEnvoy.repTo(server, u, String(m.faction), rep, `export contract #${c.n}`))
      var what = `shipped ${c.units} ${g.title.toLowerCase()} (week ${c.shipped} of ${c.weeks})${paid < want ? (paid > 0 ? `, the coffer paid only ${TtlEcon.text(paid)}` : ', the coffer is empty') : ''}; reliability ${rel}`
      this.members(server, c.key, 'pact', { place: place, what: what }, { coins: paid, key: `contract:${c.n}` })
      console.info(`[ttl] contracts: #${c.n} of ${c.key} shipped ${c.units} ${c.good} to ${c.market}: ${paid} of ${want} bronze, reliability ${rel}${done ? ' (done)' : ''}`)
      this.tellAll(server, c, 'ship')
      if (done) {
        if (typeof TtlObjectives !== 'undefined') try { TtlObjectives.count(server, c.key, 'contract', 1) } catch (e) { console.error(`[ttl] contracts: objective count failed: ${e}`) }
        this.members(server, c.key, 'pact', { place: place, what: `the export contract for ${g.title.toLowerCase()} is fulfilled` }, { key: `contract:${c.n}:done` })
        this.tellAll(server, c, 'done')
      }
      return { ok: true, paid: paid }
    }
    c.misses += 1
    c.last = { day: day, ok: 0, paid: 0 }
    rel = Math.max(0, rel + this.num(cf.reliability_miss, -15))
    v.rel[c.key] = rel
    this.save(server, v)
    console.info(`[ttl] contracts: #${c.n} of ${c.key} missed its week (${c.misses}): the Warehouse holds too few ${c.item}; reliability ${rel}`)
    this.tellAll(server, c, 'miss')
    if (c.misses >= this.num(cf.misses_void, 2)) {
      this.voidIt(server, c, `${c.misses} weeks missed`)
      return { ok: false, void: true }
    }
    this.members(server, c.key, 'pact', { place: place, what: `the contract for ${g.title.toLowerCase()} is at risk: the Warehouse lacked ${c.units} (miss ${c.misses}); reliability ${rel}` }, { key: `contract:${c.n}:miss` })
    return { ok: false }
  },

  voidIt(server, c, why) {
    var v = this.read(server)
    delete v.open[String(c.n)]
    v.hist.push({ n: c.n, key: c.key, market: c.market, good: c.good, state: 'void', shipped: c.shipped, misses: c.misses, at: Date.now() })
    v.hist = v.hist.slice(-40)
    this.save(server, v)
    var fee = TtlEcon.amount(this.conf().void_fee || { gold: 5 })
    var all = TtlNations.all(server)
    var took = 0
    if (all[c.key]) {
      took = Math.min(fee, Math.max(0, Number(all[c.key].treasury || 0)))
      all[c.key].treasury = Number(all[c.key].treasury || 0) - took
      TtlNations.save(server, all)
      if (took > 0) TtlEcon.note(server, 'sink', took, 'contract:void')
    }
    var g = this.good(c.good) || { title: c.good }
    console.info(`[ttl] contracts: #${c.n} of ${c.key} with ${c.market} is void (${why}); fee ${took} of ${fee} bronze`)
    this.members(server, c.key, 'pact', { place: TtlMarket.title(c.market), what: `the export contract for ${g.title.toLowerCase()} is void (${why}); a fee of ${TtlEcon.text(took) || 'nothing'}` }, { urgent: true, key: `contract:${c.n}:void` })
    this.tellAll(server, c, 'void')
    return { fee: took }
  },

  daily(server) {
    var v = this.read(server)
    var per = Math.max(1, this.num(this.conf().days_per_week, 7))
    var due = []
    var nations = TtlNations.all(server)
    Object.keys(v.open).forEach(n => {
      var c = v.open[n]
      if (!nations[c.key]) {
        delete v.open[n]
        return
      }
      c.days = Number(c.days || 0) + 1
      if (c.days % per === 0) due.push(n)
    })
    this.save(server, v)
    var self = this
    due.forEach(n => {
      try {
        self.ship(server, n)
      } catch (e) {
        console.error(`[ttl] contracts: shipping #${n} failed: ${e}`)
      }
    })
  },

  lines(server, key) {
    var self = this
    var out = [`  reliability ${this.reliability(server, key)} (up to +${Math.round(this.num(this.conf().bonus_max, 0.15) * 100)}% price) · ${this.of(server, key).length} of ${this.capOf(server, key)} contracts`]
    this.of(server, key).forEach(c => {
      var g = self.good(c.good) || { title: c.good }
      var per = Math.max(1, self.num(self.conf().days_per_week, 7))
      out.push(`  #${c.n} ${TtlMarket.title(c.market)}: ${c.units} ${g.title.toLowerCase()} a week at ${c.price} bronze · week ${c.shipped}/${c.weeks} · next in ${per - (Number(c.days) % per)} d${c.misses ? ` · ${c.misses} missed` : ''}`)
    })
    return out
  },

  offerLines(market) {
    var self = this
    var m = String(market)
    var list = this.offers(m)
    if (!list.length) return [`${TtlMarket.title(m)} signs no export contracts.`]
    return [`${TtlMarket.title(m)} signs (/ttl contract sign ${m} <good> <units a week>):`].concat(list.map(g => `  ${g.id}: ${g.title} at ${self.unitPrice(g)} bronze a unit, ${self.num(self.conf().weeks, 4)} weeks`))
  }
}

TtlDay.step(40, 'contracts', (server, day) => TtlContracts.daily(server))

// "Export contracts" in every canon market's shop screens.
;(TtlShop.conf().shop || []).forEach(sh => {
  var m = TtlMarket.markets().filter(x => String(x.id) === String(sh.market))[0]
  if (!m || !TtlContracts.offers(m.id).length) return
  var h = TtlShop.hooks[String(sh.id)] || {}
  var prev = h.buttons
  h.buttons = (server, player, shop) => (prev ? prev(server, player, shop) || [] : []).concat([{ slot: 52, item: 'minecraft:writable_book', name: 'Export contracts', color: '#009FE3',
    lore: ['Weekly deliveries from your Warehouse', 'paid from the city coffer'], command: `ttl contract offers ${m.id}` }])
  TtlShop.hooks[String(sh.id)] = h
})

// Players (Life 2): /ttl contract                              your nation's contracts and reliability
//                   /ttl contract offers <market>              what a canon market signs
//                   /ttl contract sign <market> <good> <units> the owner, by one of the market's shopkeepers
//                   /ttl contract cancel <n|last>              the owner gives one up (as void: the fee)
// Ops: /ttl contract test <player> atmarket on|off | week (the nation's contracts ship at the next world_day) | ship | reset
//      /ttl contract expect <player> open <n> | reliability <n> | shipped <n> | misses <n> | state <open|done|void> |
//                    paid <n> | trysign <market> <good> <units> ok|<reason>   (shipped/misses/state/paid: the newest contract)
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
      console.info(`[ttl] contracts: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z0-9]+: /, '')))
      console.info(`[ttl] contracts: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  // The newest contract of the player's nation, open or closed.
  var newest = (s, key) => {
    var v = TtlContracts.read(s)
    var open = Object.keys(v.open).map(n => v.open[n]).filter(c => c.key === key)
    var closed = v.hist.filter(h => h.key === key)
    var best = null
    open.forEach(c => { if (!best || c.n > best.n) best = { c: c, state: 'open' } })
    closed.forEach(h => { if (!best || h.n > best.c.n) best = { c: h, state: h.state } })
    return best
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var v = TtlContracts.read(s)
    if (a[1] === 'atmarket') {
      if (a[2] === 'off') delete v.test.atmarket[String(TtlLife.uuid(p))]
      else v.test.atmarket[String(TtlLife.uuid(p))] = 1
      TtlContracts.save(s, v)
    } else {
      var n = TtlNations.require(s, p)
      var per = Math.max(1, TtlContracts.num(TtlContracts.conf().days_per_week, 7))
      if (a[1] === 'week') {
        Object.keys(v.open).forEach(k => { if (v.open[k].key === n.key) v.open[k].days = per * Math.floor(Number(v.open[k].days) / per) + per - 1 })
        TtlContracts.save(s, v)
      } else if (a[1] === 'ship') TtlContracts.of(s, n.key).forEach(c => TtlContracts.ship(s, c.n))
      else if (a[1] === 'reset') {
        Object.keys(v.open).forEach(k => { if (v.open[k].key === n.key) delete v.open[k] })
        v.hist = v.hist.filter(h => h.key !== n.key)
        delete v.rel[n.key]
        TtlContracts.save(s, v)
      } else throw 'contract test <player> atmarket on|off | week | ship | reset'
    }
    say(ctx, `contracts: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var key = n ? n.key : ''
    var got
    var last = () => {
      var b = newest(s, key)
      if (!b) throw `${p.username}'s nation has no contract`
      return b
    }
    if (a[1] === 'open') got = String(key ? TtlContracts.of(s, key).length : 0)
    else if (a[1] === 'reliability') got = String(TtlContracts.reliability(s, key))
    else if (a[1] === 'shipped') got = String(last().c.shipped)
    else if (a[1] === 'misses') got = String(last().c.misses)
    else if (a[1] === 'state') got = last().state
    else if (a[1] === 'paid') got = String(Number(last().c.paid || 0))
    else if (a[1] === 'trysign') {
      try {
        TtlContracts.sign(s, p, a[2], a[3], a[4])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] contracts: refused: ${e}`)
        got = /only the owner/.test(String(e)) ? 'notowner' : String(e).split(':')[0]
      }
    } else throw 'contract expect <player> open|reliability|shipped|misses|state|paid <v> | trysign <market> <good> <units> ok|<reason>'
    if (got !== want) throw `contracts ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `contracts ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('contract')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var nat = TtlNations.require(s, p)
      p.tell(Text.gold(`Export contracts of ${nat.rec.name}:`))
      TtlContracts.lines(s, nat.key).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('offers').then(Commands.argument('market', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      TtlContracts.offerLines(String(Arguments.STRING.getResult(ctx, 'market'))).forEach(l => p.tell(Text.of(l)))
      return 1
    }))))
    .then(Commands.literal('sign').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      if (w.length < 3) throw 'sign <market> <good> <units a week>'
      var c = TtlContracts.sign(server(ctx), p, w[0], w[1], w[2])
      p.tell(Text.green(`Contract #${c.n} signed: ${c.units} a week for ${c.weeks} weeks at ${c.price} bronze a unit.`))
      return 1
    }))))
    .then(Commands.literal('cancel').then(Commands.argument('ref', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var r = TtlContracts.cancel(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'ref')))
      p.tell(Text.gray(`The contract is void (${TtlEcon.text(r.fee) || 'no fee'}).`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
