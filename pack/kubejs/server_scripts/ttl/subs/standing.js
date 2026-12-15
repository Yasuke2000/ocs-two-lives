// priority: 56
// Standing orders (GD-T13b, world/build/GRAND_DESIGN.md §4b.2 "Standing orders", limits Q8, Q9, Q12; data
// design/data/requests.toml [delegate], expedition.toml [[job]] request, battle.toml [[force]] req_cull_f..c).
// A SUBORDINATE WORKS THE BOARD BY ITSELF, also while its owner is away. `/ttl sub standing <id> <source> [filter]` (or the
// roster card): `city <market>` (that market's delegable city orders: parcels; supply orders ship from a nation Warehouse,
// CL3, so without one they are not delegated), `guild [F|E|D|C]` (the desk's kill bounties up to that rank, the
// subordinate's rating letter and the owner's guild rank when the order was set). Never delegable (Q12): Fuze's contracts,
// lore rows, rank exams, culls of rank B and up (no req_cull force), anything that pays boss credit. `nation` (duties) comes
// with GD-T13c (Wave 5). The post becomes `expedition:request` (no new post); the 10-minute post cooldown applies; at most
// [delegate] per_soul orders per soul.
// The `standing` step of world_day (order 56, right after `requests` rolled the boards): each order takes the first
// matching row it has not done and becomes an SO-S2 job of kind `request` (TtlExped.dispatchFor: the nation's open-job cap
// and one job per subordinate hold, Q8) with a TtlDay timer of [delegate] hours (2-6 h, seeded per subordinate and day).
// Parcels are the check of §3.5 example 3; guild culls fight the force req_cull_<rank> (§3.5; context normal: injured, never
// fallen). Paid when the timer finishes: [delegate] pay (50%) of the row's pay x 0.5 from the second run of the away period
// x the away factor (A1), FROM A COFFER (the row's market; guild rows the board's market [delegate] guild_market) into the
// owner's purse, ledger kind `exped` with key `req:<source>` (A9 merges them). No guild points, no book progress,
// reputation at 50% rounded down; the subordinate gets the job's xp.
// It does not run (a quiet log line): the subordinate injured or away, already ran today (per_sub_per_day), the away period
// already had runs_per_away runs (Q9), no matching row, an empty coffer. It STOPS (the order is cleared, a ledger line):
// loyalty under subs.toml [loyalty] office_min (25), the subordinate fallen or gone.
// API: TtlStanding.set(server, player, sid, src, filter) · clear(server, player, sid) · orders(server, uuid) · daily(server)
//      · runOne(server, uuid, order) · done(server, job, res) (the request job's result, from subs/expedition.js)
// Server persistentData `ttl.req.orders` (JSON {"<owner uuid>": [{sid, src, filter, runs, since, last, set, orank, done:
//   [rid], day}]}).
const TtlStanding = {
  KEY: 'ttl.req.orders',
  RANKS: ['F', 'E', 'D', 'C', 'B', 'A', 'S'],

  conf() {
    return ((typeof TtlData !== 'undefined' && TtlData.requests) || {}).delegate || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  read(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] standing: orders unreadable, starting empty: ${e}`)
      return {}
    }
  },

  write(server, v) {
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  orders(server, uuid) {
    var v = this.read(server)
    return Array.isArray(v[String(uuid)]) ? v[String(uuid)] : []
  },

  job() {
    return typeof TtlExped !== 'undefined' ? TtlExped.job('request') || { id: 'request', kind: 'request', title: 'Standing order', lvl: 1 } : null
  },

  minLoy() {
    return TtlSub.num(TtlSub.part('loyalty').office_min, 25)
  },

  day() {
    return TtlDay.index(Date.now())
  },

  // The rating letter of a subordinate (§3.2) as a rank index (F 0 .. S 6).
  letterIndex(x) {
    var l = TtlBattleFormula.rank(TtlSub.cpOf(x), TtlSub.cfg())
    var i = this.RANKS.indexOf(l === 'Special A' ? 'A' : l)
    return i < 0 ? 0 : i
  },

  guildRankIndex(player) {
    try {
      var g = TtlGuild.read(player)
      return this.RANKS.indexOf(String(TtlGuild.rankOf(g).id))
    } catch (e) {
      return 0
    }
  },

  // A guild bounty a standing order may never take, with why, or ''.
  notDelegable(b) {
    if (!b) return 'no such bounty'
    if (String(b.giver || 'desk') === 'fuze') return 'Fuze\'s contracts are not delegable: he hires souls, not their servants'
    if (b.lore) return 'a story contract is not delegable'
    if (b.delegable === false) return 'not delegable'
    if (b.kind !== 'kill') return 'only kill bounties are delegable'
    if (!TtlBattle.force(this.cullForce(b.min_rank))) return `rank ${b.min_rank} culls are not delegable`
    return ''
  },

  cullForce(rank) {
    return `${String(this.conf().cull_force || 'req_cull_')}${String(rank || 'F').toLowerCase()}`
  },

  // ---- set and clear ----------------------------------------------------------------------------------------------------

  set(server, player, sid, src, filter) {
    if (TtlLife.phase(player) !== 'life2') throw 'Only a soul in its second life gives standing orders.'
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, sid)
    if (!x) throw 'No such subordinate on your roster.'
    src = String(src || '').toLowerCase()
    filter = String(filter || '')
    if (src === 'nation') throw 'Nation duties cannot be delegated yet (they come with the duties of a settlement).'
    if (src === 'city') {
      if (!filter) throw 'Name the market: /ttl sub standing <id> city <market>.'
      var m = TtlMarket.markets().filter(mm => String(mm.id) === filter.toLowerCase())[0]
      if (!m) throw `No market ${filter} (${TtlMarket.markets().map(mm => mm.id).join(', ')}).`
      filter = String(m.id)
    } else if (src === 'guild') {
      var f = filter.toUpperCase()
      if (filter.toLowerCase() === 'fuze') throw this.notDelegable({ giver: 'fuze' })
      if (filter && this.RANKS.indexOf(f) < 0) {
        var b = TtlGuild.find(filter)
        var nd = this.notDelegable(b)
        if (nd) throw `${b ? b.title : filter}: ${nd}.`
      } else filter = f || 'C'
    } else throw 'A standing order works city <market> or guild [rank].'
    var list = this.orders(server, uuid)
    var mine = list.filter(o => Number(o.sid) === Number(sid))[0]
    if (!mine && list.length >= this.num(this.conf().per_soul, 2)) throw `At most ${this.num(this.conf().per_soul, 2)} subordinates on standing orders.`
    if (x.st === 'fallen' || x.unsustained) throw `${x.tname} cannot (${x.unsustained ? 'unsustained' : 'fallen'}).`
    if (x.st === 'away') throw `${x.tname} is away on a job.`
    if (x.st === 'injured' && Number(x.until) > Date.now()) throw `${x.tname} is still healing.`
    if (x.pair && x.pair.as === 'rider') throw `${x.tname} rides with its mount: give the mount the order.`
    if (Number(x.loy) < this.minLoy()) throw `${x.tname} refuses: its loyalty (${x.loy}) is below ${this.minLoy()}.`
    var post = String(x.post || 'retinue')
    if (['retinue', 'rest', 'none', '', 'expedition:request'].indexOf(post) < 0) throw `${x.tname} holds a post (${post}).`
    var cd = this.num(TtlSub.part('orders').post_cooldown_minutes, 10) * 60000
    if (!mine && !TtlSub.fast(server) && x.postAt && Date.now() - Number(x.postAt) < cd) throw `${x.tname} only just changed its post: wait ${Math.ceil((cd - (Date.now() - Number(x.postAt))) / 60000)} min.`
    if (x.st === 'awake') {
      var st = TtlSub.stow(server, uuid, x.id, { force: true, why: 'standing order' })
      if (!st.ok) throw `${x.tname} cannot be sent off (${TtlSub.why(st.why)}).`
      rec = TtlSub.record(server, uuid)
      x = TtlSub.entry(rec, sid)
    }
    x.post = 'expedition:request'
    x.postAt = Date.now()
    TtlSub.save(server, uuid, rec)
    var v = this.read(server)
    var all = Array.isArray(v[uuid]) ? v[uuid] : []
    all = all.filter(o => Number(o.sid) !== Number(sid))
    all.push({ sid: Number(sid), src: src, filter: filter, runs: 0, since: 0, last: -1, set: Date.now(), orank: this.guildRankIndex(player), done: [], day: -1 })
    v[uuid] = all
    this.write(server, v)
    var what = src === 'city' ? `city orders at ${TtlMarket.title(filter)}` : `guild culls up to rank ${filter}`
    console.info(`[ttl] standing: ${player.username} set #${sid} ${x.tname} on ${src} ${filter}`)
    if (!player.stages.has('ttl.quest.req.first_order')) player.stages.add('ttl.quest.req.first_order') // GD-T13d: the request book's one-off
    player.tell(Text.gold(`${x.tname} will work ${what} by itself.`))
    return all[all.length - 1]
  },

  // Removes the order (and its post) of one subordinate. why: by the owner, or why it stopped.
  drop(server, uuid, sid, why) {
    var v = this.read(server)
    var all = Array.isArray(v[String(uuid)]) ? v[String(uuid)] : []
    var had = all.some(o => Number(o.sid) === Number(sid))
    v[String(uuid)] = all.filter(o => Number(o.sid) !== Number(sid))
    if (!v[String(uuid)].length) delete v[String(uuid)]
    this.write(server, v)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, sid)
    if (x && String(x.post) === 'expedition:request' && x.st !== 'away') {
      x.post = 'retinue'
      TtlSub.save(server, uuid, rec)
    }
    if (had) console.info(`[ttl] standing: #${sid} order cleared (${why || 'by the owner'})`)
    return had
  },

  clear(server, player, sid) {
    if (!this.drop(server, TtlSub.uid(player), sid, 'by the owner')) throw 'That one has no standing order.'
    player.tell(Text.yellow('Standing order cleared.'))
  },

  // ---- the daily run ----------------------------------------------------------------------------------------------------

  // The start of the owner's away period (Q9): the last login (TtlAway); runs are counted per period.
  periodOf(server, uuid) {
    try {
      var r = TtlAway.load(server)[String(uuid)]
      return r ? Number(r.login || 0) : 0
    } catch (e) {
      return 0
    }
  },

  // The first row this order may take now: {rid, src, market, pay, place, force?, title} or null.
  pick(server, uuid, order, x) {
    var done = order.done || []
    var self = this
    if (order.src === 'city') {
      var mid = String(order.filter)
      var tpls = {}
      ;((TtlData.requests || {}).template || []).forEach(t => { tpls[String(t.id)] = t })
      var rows = TtlReq.rows(server, mid).filter(r => {
        if (!r) return false
        var t = tpls[String(r.tpl)]
        if (!t || !t.delegable || done.indexOf(String(r.rid)) >= 0) return false
        if (r.kind === 'parcel') return true
        if (r.kind === 'supply') return self.shipFor(server, uuid, r) !== null // CL3: supply ships from the nation Warehouse
        return false
      })
      if (!rows.length) return null
      var row = rows[0]
      var out = { rid: String(row.rid), src: 'city', market: mid, pay: Number(row.pay || 0), place: `${TtlMarket.title(mid)}: ${TtlReq.describe({ kind: row.kind, market: mid, dest: row.dest, good: row.good, n: row.n })}`, kind: String(row.kind) }
      if (row.kind === 'supply') out.ship = self.shipFor(server, uuid, row)
      return out
    }
    if (order.src === 'guild') {
      var cap = Math.min(this.letterIndex(x), Number(order.orank || 0))
      var only = this.RANKS.indexOf(String(order.filter)) >= 0 ? this.RANKS.indexOf(String(order.filter)) : -1
      var es = TtlGuild.entries(server, 'desk').filter(e => {
        var b = e.b
        if (self.notDelegable(b) || done.indexOf(`g:${b.id}:${e.stamp}`) >= 0) return false
        if (only < 0 && String(order.filter) !== String(b.id)) return false
        var ri = self.RANKS.indexOf(String(b.min_rank || 'F'))
        return ri <= cap && (only < 0 || ri <= only)
      })
      if (!es.length) return null
      var e = es[0]
      var coins = TtlEcon.amount(((e.b.reward || {}).coins) || 0)
      return { rid: `g:${e.b.id}:${e.stamp}`, src: 'guild', market: String(this.conf().guild_market || 'blumund'), pay: coins, place: `the guild board: ${e.b.title}`, force: this.cullForce(e.b.min_rank), bounty: String(e.b.id), rep: (e.b.reward || {}).rep || {} }
    }
    return null
  },

  // CL3: a supply row ships from the owner's nation Warehouse: {key, item, n} when it holds the units, else null.
  shipFor(server, uuid, row) {
    if (typeof TtlWorkers === 'undefined') return null
    var key = TtlWorkers.natOf(server, uuid)
    if (!key || !TtlWorkers.hasWarehouse(server, key)) return null
    var good = TtlShop.good(row.good)
    var n = Number(row.n || 0) * Number(good.count || 1)
    if (n <= 0 || TtlWorkers.count(server, key, String(good.item)) < n) return null
    return { key: key, item: String(good.item), n: n }
  },

  hoursOf(server, uuid, sid) {
    var h = this.conf().hours || [2, 6]
    var u = TtlBattle.draws(server, `standing:${uuid}:${sid}:${this.day()}`, 1)[0]
    return Number(h[0]) + Math.floor(u * (Number(h[1]) - Number(h[0]) + 1))
  },

  // One order's daily run: '' when a job started, else why not (logged).
  runOne(server, uuid, order) {
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, order.sid)
    var oname = ''
    try {
      oname = String(TtlNations.nameOfId(server, TtlSub.juuid(uuid)) || uuid)
    } catch (e) {
      oname = String(uuid)
    }
    if (!x || x.st === 'fallen') {
      this.drop(server, uuid, order.sid, x ? 'fallen' : 'gone')
      return 'gone'
    }
    if (Number(x.loy) < this.minLoy()) {
      this.drop(server, uuid, order.sid, 'loyalty')
      try {
        TtlAway.note(server, uuid, 'sub', { name: x.tname, what: `stopped working the board: its loyalty (${x.loy}) is too low` }, { key: `standing:${x.id}` })
      } catch (e) {
        console.error(`[ttl] standing: ledger line failed: ${e}`)
      }
      return 'loyalty'
    }
    if (x.st === 'away') return 'away'
    if (x.st === 'injured' && Number(x.until) > Date.now()) return 'injured'
    var day = this.day()
    var period = this.periodOf(server, uuid)
    if (Number(order.since) !== period) {
      order.since = period
      order.runs = 0
    }
    if (Number(order.last) === day && Number(order.day) >= this.num(this.conf().per_sub_per_day, 1)) return 'today'
    if (Number(order.last) !== day) order.day = 0
    if (Number(order.runs) >= this.num(this.conf().runs_per_away, 3)) return `refused: ${order.runs} runs this away period`
    var row = this.pick(server, uuid, order, x)
    if (!row) return 'no matching row'
    var coffer = Number(TtlMarket.read(server).coffer[String(row.market)] || 0)
    if (coffer <= 0) return `the ${TtlMarket.title(row.market)} coffer is empty`
    if (row.ship && TtlWorkers.take(server, row.ship.key, row.ship.item, row.ship.n) < row.ship.n) return 'the Warehouse is short' // CL3: the goods leave with the subordinate
    var half = Number(order.runs) >= 1 ? this.num(this.conf().later_mult, 0.5) : 1
    var factor = 1
    try {
      factor = Number(TtlAway.factor(server, uuid))
    } catch (e) {
      factor = 1
    }
    var pay = Math.floor(Number(row.pay) * this.num(this.conf().pay, 0.5) * half * factor)
    var extra = { src: row.src, rid: row.rid, market: row.market, pay: pay, place: row.place, hours: this.hoursOf(server, uuid, x.id), sid: Number(x.id), bounty: row.bounty || '', rep: row.rep || {} }
    if (row.force) extra.force = row.force
    TtlExped.dispatchFor(server, uuid, oname, x, this.job(), extra)
    order.runs = Number(order.runs) + 1
    order.last = day
    order.day = Number(order.day || 0) + 1
    order.done = (order.done || []).concat([row.rid]).slice(-40)
    return ''
  },

  daily(server) {
    var v = this.read(server)
    var self = this
    Object.keys(v).forEach(uuid => {
      ;(Array.isArray(v[uuid]) ? v[uuid] : []).slice().forEach(o => {
        var why = ''
        try {
          why = self.runOne(server, uuid, o)
        } catch (e) {
          why = `failed: ${e}`
        }
        // runOne may have dropped the order: write back only what still stands.
        var cur = self.read(server)
        var list = Array.isArray(cur[uuid]) ? cur[uuid] : []
        var i = list.map(x => Number(x.sid)).indexOf(Number(o.sid))
        if (i >= 0) {
          list[i] = o
          cur[uuid] = list
          self.write(server, cur)
        }
        console.info(`[ttl] standing: #${o.sid} (${o.src} ${o.filter}): ${why || `a run started (${o.runs} this away period)`}`)
      })
    })
  },

  // The request job's result (subs/expedition.js effects): reputation at 50% rounded down, the line's text.
  done(server, job, res) {
    var ex = job.extra || {}
    var rep = ex.rep || {}
    var gave = []
    Object.keys(rep).forEach(f => {
      var n = Math.floor(Number(rep[f]) * TtlStanding.num(TtlStanding.conf().rep, 0.5))
      if (n > 0 && typeof TtlEnvoy !== 'undefined') {
        TtlEnvoy.repTo(server, job.owner, f, n, 'standing order')
        gave.push(`+${n} ${f}`)
      }
    })
    res.what = `${ex.src === 'guild' ? 'did a guild job' : 'filled a city order'}${gave.length ? ` (${gave.join(', ')})` : ''}`
  },

  lines(server, player) {
    var uuid = TtlSub.uid(player)
    var list = this.orders(server, uuid)
    var out = [`Standing orders: ${list.length} of ${this.num(this.conf().per_soul, 2)}`]
    var rec = TtlSub.record(server, uuid)
    list.forEach(o => {
      var x = TtlSub.entry(rec, o.sid)
      out.push(`#${o.sid} ${x ? x.tname : '?'} · ${o.src} ${o.filter} · ${o.runs} runs this away period`)
    })
    return out
  },

  // The roster card's "Standing order" screen.
  menu(server, player, sid) {
    var x = TtlSub.entry(TtlSub.record(server, TtlSub.uid(player)), sid)
    if (!x) throw 'No such subordinate.'
    var cur = this.orders(server, TtlSub.uid(player)).filter(o => Number(o.sid) === Number(sid))[0]
    var items = [{ slot: 4, item: 'minecraft:paper', name: `${x.tname}: standing order`, color: '#FDC300', lore: [cur ? `Now: ${cur.src} ${cur.filter}` : 'None', 'It takes one request a day, also while you are away.'] }]
    var slot = 19
    TtlMarket.markets().forEach(m => {
      items.push({ slot: slot++, item: 'minecraft:chest', name: `City orders at ${TtlMarket.title(m.id)}`, color: '#FFFFFF', lore: ['Parcels (supply orders need a Warehouse).'], command: `ttl sub standing ${sid} city ${m.id}` })
    })
    items.push({ slot: slot++, item: 'minecraft:iron_sword', name: 'Guild culls', color: '#FFFFFF', lore: ['Desk kill bounties up to its rating and your guild rank.'], command: `ttl sub standing ${sid} guild` })
    if (cur) items.push({ slot: 31, item: 'minecraft:barrier', name: 'Clear the order', color: '#E74C3C', lore: [], command: `ttl sub standing ${sid} clear` })
    items.push({ slot: 49, item: 'minecraft:arrow', name: 'Back', color: '#FFFFFF', lore: [], command: `ttl sub card ${sid}` })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Standing order', rows: 6, items: items })}`)
    return 1
  }
}

TtlDay.step(56, 'standing', (server, day, why) => TtlStanding.daily(server))

// Ops: /ttl standing test <player> nextday (the soul's orders may run again today) | period (a new away period) | reset
//      /ttl standing expect <player> count <n> | runs <id|first> <n> | has <id|first> yes|no
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] standing: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var sidOf = (s, p, ref) => {
    var list = TtlSub.list(s, TtlSub.uid(p))
    if (ref === 'first') return list.length ? Number(list[0].id) : 0
    if (ref === 'last') return list.length ? Number(list[list.length - 1].id) : 0
    return Number(ref)
  }
  var test = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var uuid = TtlSub.uid(p)
    var v = TtlStanding.read(s)
    var list = Array.isArray(v[uuid]) ? v[uuid] : []
    if (a[0] === 'nextday') list.forEach(o => { o.last = -1; o.day = 0 })
    else if (a[0] === 'period') list.forEach(o => { o.since = -1 })
    else if (a[0] === 'reset') list = []
    else throw 'standing test <player> nextday | period | reset'
    if (list.length) v[uuid] = list
    else delete v[uuid]
    TtlStanding.write(s, v)
    if (a[0] === 'reset') {
      var rec = TtlSub.record(s, uuid)
      rec.list.forEach(x => { if (String(x.post) === 'expedition:request' && x.st !== 'away') x.post = 'retinue' })
      TtlSub.save(s, uuid, rec)
    }
    say(ctx, `standing ${p.username}: test ${a.join(' ')} done`)
    return 1
  }
  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var list = TtlStanding.orders(s, TtlSub.uid(p))
    var want = a[a.length - 1]
    var got
    var one = () => list.filter(o => Number(o.sid) === sidOf(s, p, a[1]))[0]
    if (a[0] === 'count') got = String(list.length)
    else if (a[0] === 'runs') got = String(one() ? one().runs : 'none')
    else if (a[0] === 'has') got = one() ? 'yes' : 'no'
    else if (a[0] === 'tryset') {
      // tryset <id> <source> [filter] ok|refused: sets the order when it is accepted.
      try {
        TtlStanding.set(s, p, sidOf(s, p, a[1]), a[2], a.length > 4 ? a[3] : '')
        got = 'ok'
      } catch (e) {
        got = 'refused'
        console.info(`[ttl] standing: order refused: ${e}`)
      }
    } else throw 'standing expect <player> count <n> | runs <id> <n> | has <id> yes|no | tryset <id> <source> [filter] ok|refused'
    if (got !== want) throw `standing ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `standing ${p.username}: ${a.join(' ')} as expected`)
    return 1
  }
  event.register(Commands.literal('ttl').then(Commands.literal('standing').requires(ops)
    .then(Commands.literal('test').then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test)))))
    .then(Commands.literal('expect').then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
