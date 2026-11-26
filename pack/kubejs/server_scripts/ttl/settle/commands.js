// priority: 60
// Settlement commands (CL1; the engine is settle/settle.js, data design/data/settle.toml).
// Players (Life 2, nation members; at a Build Desk where it says so):
//   /ttl settle                                   your nation's settlements: tier, infra, slots, buildings, happiness
//   /ttl settle types                             the building types and what each needs
//   /ttl settle found <name>                      the owner, at a Build Desk in the nation's claims (the Town Hall)
//   /ttl settle infra [steps]                     the owner, at a desk of the settlement: buy infrastructure from the treasury
//   /ttl settle register <type> <x1> <y1> <z1> <x2> <y2> <z2>   a member, at a desk of the settlement: register your own build
//   /ttl settle unregister <n|type>               the owner frees a building's slot
// Ops:
//   /ttl settle test <player> desk | nodesk | daily | wipe | infra <n>
//   /ttl settle expect <player> settlements <n> | tier <id> | infra <n> | slots <n> | buildings <n> | building <type> <n> |
//                               happiness <n> | value <n> | lastscan ok|<reason> | tryfound <name> ok|<reason> |
//                               tryinfra <steps> ok|<reason> | tryregister <type> <x1 y1 z1 x2 y2 z2> scanning|<reason>
//   (<reason> = the first word of the refusal: desk, exists, claims, rank, gap, name, funds, slots, tier, size, radius,
//   overlap, needs, none, notowner)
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
      console.info(`[ttl] settle: command refused: ${e}`)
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
      console.info(`[ttl] settle: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])

  var report = (ctx, p) => {
    var s = server(ctx)
    var n = TtlNations.require(s, p)
    p.tell(Text.gold(`Settlements of ${n.rec.name}:`))
    TtlSettle.lines(s, n.key).forEach(l => p.tell(Text.of(l)))
    return 1
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    if (a[1] === 'desk') TtlSettle.addDesk(s, p, Math.floor(p.getX()), Math.floor(p.getY()), Math.floor(p.getZ()))
    else if (a[1] === 'nodesk') {
      var n = TtlNations.of(s, p)
      TtlSettle.saveDesks(s, TtlSettle.desks(s).filter(d => !n || d.nation !== n.key))
    } else if (a[1] === 'daily') TtlSettle.daily(s)
    else if (a[1] === 'wipe') {
      var w = TtlNations.of(s, p)
      var all = TtlSettle.readAll(s)
      if (w) delete all[w.key]
      TtlSettle.saveAll(s, all)
      if (w) TtlSettle.saveDesks(s, TtlSettle.desks(s).filter(d => d.nation !== w.key))
    } else if (a[1] === 'infra') {
      var m = TtlNations.require(s, p)
      var al = TtlSettle.readAll(s)
      var r = TtlSettle.rec(al, m.key)
      if (!r.list.length) throw 'no settlement'
      r.list[0].infra = Math.max(0, Math.floor(Number(a[2])))
      TtlSettle.saveAll(s, al)
    } else throw 'settle test <player> desk | nodesk | daily | wipe | infra <n>'
    say(ctx, `settle: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var list = n ? TtlSettle.of(s, n.key) : []
    var first = list.length ? list[0] : null
    var got
    var attempt = fn => {
      try {
        fn()
        return 'ok'
      } catch (e) {
        console.info(`[ttl] settle: refused: ${e}`)
        return reason(e)
      }
    }
    if (a[1] === 'settlements') got = String(list.length)
    else if (a[1] === 'tier') got = first ? TtlSettle.tierOf(first) : 'none'
    else if (a[1] === 'infra') got = String(first ? first.infra : 0)
    else if (a[1] === 'slots') got = String(first ? TtlSettle.slots(first) : 0)
    else if (a[1] === 'buildings') got = String(first ? first.buildings.length : 0)
    else if (a[1] === 'building') got = String(first ? first.buildings.filter(b => b.type === a[2]).length : 0)
    else if (a[1] === 'happiness') got = String(first ? first.happiness : 0)
    else if (a[1] === 'value') got = String(n ? TtlSettle.valueOf(s, n.key) : 0)
    else if (a[1] === 'lastscan') {
      var last = n ? (TtlSettle.readAll(s)[n.key] || {}).last : null
      got = !last ? 'none' : last.ok ? 'ok' : String(last.why).split(':')[0]
    } else if (a[1] === 'tryfound') got = attempt(() => TtlSettle.found(s, p, a.slice(2, a.length - 1).join(' ')))
    else if (a[1] === 'tryinfra') got = attempt(() => TtlSettle.buyInfra(s, p, Number(a[2])))
    else if (a[1] === 'tryregister') {
      try {
        got = TtlSettle.register(s, p, a[2], a.slice(3, 9).map(Number), null)
      } catch (e) {
        console.info(`[ttl] settle: register refused: ${e}`)
        got = reason(e)
      }
    } else throw 'settle expect <player> settlements|tier|infra|slots|buildings|building <type>|happiness|value|lastscan|tryfound <name>|tryinfra <n>|tryregister <type> <box> <value>'
    if (got !== want) throw `settle ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `settle ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('settle')
    .executes(own(report))
    .then(Commands.literal('types').executes(own((ctx, p) => {
      p.tell(Text.gold('Building types (register your own build at a Build Desk):'))
      TtlSettle.types().forEach(t => {
        var needs = (t.needs || []).map(nd => `${nd.min} ${nd.what}`)
        if (t.height) needs.push(`a tower ${t.height} high`)
        p.tell(Text.of(`  ${t.id} (${t.title}, ${t.tier}+): ${needs.join(', ') || 'nothing special'}`))
      })
      return 1
    })))
    .then(Commands.literal('found').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var st = TtlSettle.found(server(ctx), p, String(Arguments.GREEDY_STRING.getResult(ctx, 'args')))
      p.tell(Text.green(`${st.name} is founded. Buy infrastructure at the desk to open improvement slots.`))
      return 1
    }))))
    .then(Commands.literal('infra').executes(own((ctx, p) => {
      var r = TtlSettle.buyInfra(server(ctx), p, 1)
      p.tell(Text.green(`Infrastructure ${r.infra} (${r.tier}), ${r.slots} slots. Paid ${TtlEcon.text(r.cost)}.`))
      return 1
    })).then(Commands.argument('steps', Arguments.INTEGER.create(event)).executes(own((ctx, p) => {
      var r = TtlSettle.buyInfra(server(ctx), p, Arguments.INTEGER.getResult(ctx, 'steps'))
      p.tell(Text.green(`Infrastructure ${r.infra} (${r.tier}), ${r.slots} slots. Paid ${TtlEcon.text(r.cost)}.`))
      return 1
    }))))
    .then(Commands.literal('register').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      if (w.length < 7) throw 'register <type> <x1> <y1> <z1> <x2> <y2> <z2>'
      TtlSettle.register(server(ctx), p, w[0], w.slice(1, 7).map(Number), (ok, text) => p.tell(ok ? Text.green(text) : Text.red(String(text).replace(/^[a-z0-9]+: /, ''))))
      p.tell(Text.gray('Surveying the building...'))
      return 1
    }))))
    .then(Commands.literal('unregister').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var b = TtlSettle.unregister(server(ctx), p, words(ctx)[0])
      p.tell(Text.gray(`The ${b.type} no longer counts; its slot is free.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
