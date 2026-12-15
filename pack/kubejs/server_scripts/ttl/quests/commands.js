// priority: 57
// /ttl req (GD-T13a, quests/requests.js; data design/data/requests.toml).
// Players (Life 2): /ttl req                                   your requests and caps (also /ttl req status)
//                   /ttl req board [guild [desk|fuze] | city <market|shop> | nation | survey | desk]   a board (city at a shop: the chest menu too; nation: SO-M3;
//                                                             survey / desk: GD-T12b's survey jobs and public duties of other nations)
//                   /ttl req take <n|rid> [shop] · take guild <slot|id> [desk|fuze] · take survey|desk <id>
//                   /ttl req turnin [shop] · turnin guild [desk|fuze] · turnin survey|desk
//                   /ttl req drop <n|rid>                     a dropped city order cannot be taken again this period
// Ops:              /ttl req roll [week]                      roll today's city orders now (week: also new drives)
//                   /ttl req test <player> reset | nextday | row <market> <i> supply <good> <n> <unit> | row <market> <i> parcel <dest> |
//                                 drive <market> <good> <quota> <unit> | faucetmark
//                   /ttl req expect board <market> daily <n> | board <market> drive yes|no | drive <market> got <n> |
//                                   faucet_delta <n> | <player> held <n> | <player> paid <n> | <player> coins <n> |
//                                   <player> taken <n|rid> yes|no | <player> stage <name> yes|no | <player> guild_lines_min <n> |
//                                   <player> try_take <ref> <shop> ok|refused
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => {
    try {
      return String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/).filter(w => w !== '')
    } catch (e) {
      return []
    }
  }
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] req: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var isShop = id => (TtlShop.conf().shop || []).some(x => String(x.id) === String(id))
  var isMarket = id => TtlMarket.markets().some(m => String(m.id) === String(id))

  var status = ctx => {
    var p = ctx.source.getPlayerOrException()
    TtlReq.statusLines(server(ctx), p).forEach(l => say(ctx, l))
    return 1
  }

  var board = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = ctx.source.getPlayer()
    if (a[0] === 'nation') { // SO-M3 / GD-T13c: the nation board (objectives, later duties)
      if (!p) throw 'the nation board is read by a player'
      if (!TtlReq.sources.nation) throw 'no nation board yet'
      TtlReq.sources.nation.lines(s, p).forEach(l => say(ctx, l))
      return 1
    }
    if (a[0] === 'guild') {
      if (!p) throw 'the guild board is read by a player'
      TtlReq.sources.guild.lines(s, p, a[1]).forEach(l => say(ctx, l))
      return 1
    }
    if (a[0] === 'survey' || a[0] === 'desk') { // GD-T12b: survey jobs, public duties
      TtlReq.sources[a[0]].lines(s, p).forEach(l => say(ctx, l))
      return 1
    }
    var where = a[0] === 'city' ? a[1] : a[0]
    if (!where) {
      var here = p ? TtlReq.nearMarket(s, p, null) : null
      if (!here) {
        TtlReq.markets().forEach(m => say(ctx, `${TtlReq.title(m.id)}: ${TtlReq.rows(s, m.id).length} city orders (/ttl req board city ${m.id})`))
        say(ctx, 'The guild board: /ttl req board guild')
        return 1
      }
      where = here
    }
    var mid = where
    if (isShop(where)) {
      mid = String(TtlShop.shop(where).market)
      if (p) TtlReq.menu(s, p, where)
    } else if (!isMarket(where)) throw `no market or shop ${where}`
    TtlReq.cityLines(s, p, mid).forEach(l => say(ctx, l))
    return 1
  }

  var take = ctx => {
    var p = ctx.source.getPlayerOrException()
    var a = words(ctx)
    if (a[0] === 'guild') {
      var e = TtlReq.sources.guild.take(server(ctx), p, a[1], a[2])
      say(ctx, `Free Guild: you accepted "${e.b.title}".`)
      return 1
    }
    if (a[0] === 'survey' || a[0] === 'desk') {
      TtlReq.sources[a[0]].take(server(ctx), p, a[1])
      say(ctx, a[0] === 'survey' ? `Survey job ${a[1]} taken: stand at its point, then /ttl req turnin survey.` : `Public duty ${a[1]} taken: fix the shortage, then /ttl req turnin desk.`)
      return 1
    }
    TtlReq.take(server(ctx), p, a[0], a[1] || null)
    return 1
  }

  var turnin = ctx => {
    var p = ctx.source.getPlayerOrException()
    var a = words(ctx)
    if (a[0] === 'guild') {
      var n = TtlReq.sources.guild.turnin(server(ctx), p, a[1])
      say(ctx, `Free Guild: ${n} bounty${n === 1 ? '' : 'ies'} handed in.`)
      return 1
    }
    if (a[0] === 'survey' || a[0] === 'desk') {
      var paid = TtlReq.sources[a[0]].turnin(server(ctx), p)
      say(ctx, `Handed in: ${TtlEcon.text(paid)}.`)
      return 1
    }
    var k = TtlReq.turnin(server(ctx), p, a[0] || null)
    say(ctx, `${k} request${k === 1 ? '' : 's'} handed in.`)
    return 1
  }

  var drop = ctx => {
    var e = TtlReq.drop(server(ctx), ctx.source.getPlayerOrException(), words(ctx)[0])
    say(ctx, `Dropped: ${TtlReq.describe(e)}.`)
    return 1
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'faucetmark') {
      s.persistentData.putInt(TtlReq.MARK, Number(TtlEcon.load(s).faucet))
    } else if (a[0] === 'row') {
      // row <market> <i> supply <good> <n> <unit> | row <market> <i> parcel <dest>
      var b = TtlReq.board(s)
      var m = TtlMarket.market(a[1])
      var c = b.city[m.id] = b.city[m.id] || {}
      c.daily = c.daily || []
      var i = Number(a[2])
      var row = { rid: `c${TtlReq.day()}_${m.id}_${i}`, day: TtlReq.day() }
      if (a[3] === 'supply') {
        TtlShop.good(a[4])
        var t = TtlReq.template('supply')
        row.tpl = t ? String(t.id) : 'city_supply'
        row.kind = 'supply'
        row.key = `supply:${a[4]}`
        row.good = a[4]
        row.n = Number(a[5])
        row.unit = Number(a[6])
        row.pay = Math.round(row.unit * row.n * (1 + TtlReq.num(TtlReq.city().supply_bonus, 0.1)))
      } else if (a[3] === 'parcel') {
        TtlMarket.market(a[4])
        var tp = TtlReq.template('parcel')
        row.tpl = tp ? String(tp.id) : 'city_parcel'
        row.kind = 'parcel'
        row.key = `parcel:${a[4]}`
        row.dest = a[4]
        row.n = 1
        row.pay = TtlReq.parcelPay(m.id, a[4])
      } else throw 'req test row <market> <i> supply <good> <n> <unit> | parcel <dest>'
      c.daily[i - 1] = row
      TtlReq.write(s, b)
    } else if (a[0] === 'drive') {
      var bd = TtlReq.board(s)
      var md = TtlMarket.market(a[1])
      TtlShop.good(a[2])
      bd.city[md.id] = bd.city[md.id] || {}
      var td = TtlReq.template('drive')
      bd.city[md.id].drive = { rid: `d${String(TtlReq.week()).replace(/-/g, '')}_${md.id}`, tpl: td ? String(td.id) : 'city_drive', kind: 'drive', good: a[2], quota: Number(a[3]),
        unit: Number(a[4]), got: 0, by: {}, names: {}, week: TtlReq.week(), met: false }
      TtlReq.write(s, bd)
    } else if (a[1] === 'reset') {
      var pr = who(s, a[0])
      pr.persistentData.remove(TtlReq.PKEY)
      ;['city_open', 'city_day', 'city_week', 'guild_open', 'guild_day', 'guild_week', 'nation_day', 'nation_week', 'first_order'].forEach(st => { if (pr.stages.has(`ttl.quest.req.${st}`)) pr.stages.remove(`ttl.quest.req.${st}`) })
    } else if (a[1] === 'nextday') {
      // GD-T13d test hook: the soul's day counters as if a new world day began (paid city count, the book's day stages)
      var pn = who(s, a[0])
      var pv = TtlReq.pread(pn)
      pv.paid.day = Number(pv.paid.day) - 1
      TtlReq.pwrite(pn, pv)
    } else throw 'req test <player> reset | nextday | row ... | drive <market> <good> <quota> <unit> | faucetmark'
    say(ctx, `req: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var got
    var ok = null
    if (a[0] === 'board') {
      var c = TtlReq.board(s).city[String(TtlMarket.market(a[1]).id)] || {}
      if (a[2] === 'daily') got = String((c.daily || []).length)
      else if (a[2] === 'drive') got = c.drive ? 'yes' : 'no'
      else throw 'req expect board <market> daily <n> | drive yes|no'
    } else if (a[0] === 'drive') {
      var d = (TtlReq.board(s).city[String(TtlMarket.market(a[1]).id)] || {}).drive
      if (a[2] === 'got') got = String(d ? d.got : 0)
      else if (a[2] === 'met') got = d && d.met ? 'yes' : 'no'
      else throw 'req expect drive <market> got <n> | met yes|no'
    } else if (a[0] === 'faucet_delta') {
      got = String(Number(TtlEcon.load(s).faucet) - Number(s.persistentData.getInt(TtlReq.MARK)))
    } else {
      var p = who(s, a[0])
      var f = a[1]
      var pr = TtlReq.pread(p)
      if (f === 'held') got = String(TtlReq.caps(p).held)
      else if (f === 'paid') got = String(TtlReq.caps(p).paidToday)
      else if (f === 'coins') got = String(TtlReq.caps(p).coins)
      else if (f === 'taken') {
        var keys = Object.keys(pr.taken)
        var rid = /^\d+$/.test(a[2]) ? keys[Number(a[2]) - 1] : a[2]
        got = rid && pr.taken[rid] ? 'yes' : 'no'
      } else if (f === 'stage') got = p.stages.has(`ttl.quest.req.${a[2]}`) ? 'yes' : 'no'
      else if (f === 'guild_lines_min') {
        var n = TtlReq.sources.guild.lines(s, p, null).length - 1
        got = String(n)
        ok = n >= Number(want)
      } else if (f === 'try_take') {
        try {
          TtlReq.take(s, p, a[2], a[3])
          got = 'ok'
        } catch (e) {
          got = 'refused'
          console.info(`[ttl] req: take refused: ${e}`)
        }
      } else throw 'req expect <player> held|paid|coins <n> | taken <ref> yes|no | stage <name> yes|no | guild_lines_min <n> | try_take <ref> <shop> ok|refused'
    }
    if (ok === null) ok = got === want
    if (!ok) throw `req ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `req ${a.join(' ')} as expected`)
    return 1
  }

  var greedy = () => Commands.argument('args', Arguments.GREEDY_STRING.create(event))
  event.register(Commands.literal('ttl').then(Commands.literal('req')
    .executes(logged(status))
    .then(Commands.literal('status').executes(logged(status)))
    .then(Commands.literal('board').executes(logged(board)).then(greedy().executes(logged(board))))
    .then(Commands.literal('take').then(greedy().executes(logged(take))))
    .then(Commands.literal('turnin').executes(logged(turnin)).then(greedy().executes(logged(turnin))))
    .then(Commands.literal('drop').then(greedy().executes(logged(drop))))
    .then(Commands.literal('roll').requires(ops).executes(logged(ctx => {
      TtlReq.roll(server(ctx), 'staff', true)
      say(ctx, 'req: city orders rolled')
      return 1
    })).then(Commands.literal('week').executes(logged(ctx => {
      TtlReq.roll(server(ctx), 'staff', 'week')
      say(ctx, 'req: city orders and drives rolled')
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(greedy().executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(greedy().executes(logged(expect))))))
})
