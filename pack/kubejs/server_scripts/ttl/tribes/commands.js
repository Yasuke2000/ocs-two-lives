// priority: 57
// Tribe commands (GD-T2; the engine is tribes/tribes.js, data design/data/tribes.toml).
// Players (Life 2): /ttl tribe                              the tribes you can visit, your attitude, your petitioners
//                   /ttl tribe menu <tribe>                 the chief's menu (also a right-click on the chief)
//                   /ttl tribe gift <tribe>                 at the chief: the food in your main hand
//                   /ttl tribe duel <tribe> [<sub>|first]   at the chief: one subordinate against the champion (once a day)
//                   /ttl tribe protect <tribe>              at the chief, the nation owner: the tribe swears (attitude, housing)
//                   /ttl tribe contract <tribe> <food|guards|scouts|none>   the owner of the sworn nation
//                   /ttl tribe name <n|first> <name> [low|medium|high]       name a petitioner (Tensura's naming: a name slot)
//                   /ttl tribe settle <n|first>             settle a petitioner as a resident (a housing bed)
//                   /ttl tribe larder                       take what the food contracts brought
//                   /ttl tribe envoy accept [<sub>|first] | refuse          answer the Boastful Envoy
// Ops:              /ttl tribe test <tribe> chief <x> <y> <z> | chief at <player> | chief clear   a test position for the chief
//                   /ttl tribe test <tribe> gate open|closed|clear · att <player> <n> · unfed <n> · petruns <n> · weekruns <n> ·
//                                   petition <player> [n] · envoy <player> · reset
//                   /ttl tribe test loop                     the chief and petitioner loop now
//                   /ttl tribe expect <tribe> att <player> <n> | sworn <player> yes|no | contract <kind|none> | chief <n> |
//                                     unfed <n> | residents <player> <n> | named <n> | open yes|no |
//                                     try <gift|duel|protect> <player> ok|<reason>
//                   /ttl tribe expect pets <player> <n> | petentities <player> <n> | housing <player> <n> | guards <player> <n> |
//                                     intel <player> <percent> | envoy yes|no | larder <player> <n>
//   <reason>: gate, far, attitude, housing, sworn, notowner, today, food, unfit, nation, none
// Every expect answers "ttl: ..." when the value is wrong.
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
      console.info(`[ttl] tribes: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      if (TtlLife.phase(p) !== 'life2') throw 'Only a soul in its second life deals with the tribes.'
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z]+: /, '')))
      console.info(`[ttl] tribes: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var playerNamed = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  // The refusal code of a thrown text (tests).
  var reasonOf = text => {
    var t = String(text)
    var map = [['do not treat', 'gate'], ['cannot be found', 'gate'], ['Go to the chief', 'far'], ['trust you enough', 'attitude'], ['housing', 'housing'],
      ['already sworn', 'sworn'], ['are sworn to', 'sworn'], ['only the owner', 'notowner'], ['today', 'today'], ['eaten their fill', 'today'],
      ['no use for that', 'food'], ['Hold the food', 'food'], ['cannot fight', 'unfit'], ['Choose one', 'unfit'], ['not in a nation', 'nation'], ['not sworn', 'none']]
    for (var i = 0; i < map.length; i++) if (t.indexOf(map[i][0]) >= 0) return map[i][1]
    return t.split(/\s+/)[0].toLowerCase()
  }
  var keyOf = (s, p) => TtlTribes.who(s, p).key

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'loop') {
      TtlTribes.loop(s)
      say(ctx, 'tribes: loop run')
      return 1
    }
    var d = TtlTribes.need(a[0])
    var all = TtlTribes.read(s)
    var r = TtlTribes.rec(all, d.id)
    var what = a[1]
    if (what === 'chief') {
      if (a[2] === 'clear') delete all.testAt[d.id]
      else if (a[2] === 'at') {
        var p0 = playerNamed(s, a[3])
        all.testAt[d.id] = { dim: String(p0.level.dimension), x: Math.floor(p0.x) + 0.5, y: Math.floor(p0.y), z: Math.floor(p0.z) + 0.5 }
      } else all.testAt[d.id] = { dim: 'minecraft:overworld', x: Number(a[2]) + 0.5, y: Number(a[3]), z: Number(a[4]) + 0.5 }
      TtlTribes.save(s, all)
      TtlTribes.loop(s)
    } else if (what === 'gate') {
      if (a[2] === 'clear') delete all.gates[d.id]
      else if (a[2] === 'open' || a[2] === 'closed') all.gates[d.id] = a[2]
      else throw 'gate open|closed|clear'
      TtlTribes.save(s, all)
    } else if (what === 'att') {
      r.att[keyOf(s, playerNamed(s, a[2]))] = TtlTribes.clampAtt(Number(a[3]))
      TtlTribes.save(s, all)
    } else if (what === 'unfed' || what === 'petruns' || what === 'weekruns') {
      r[{ unfed: 'unfed', petruns: 'petRuns', weekruns: 'weekRuns' }[what]] = Number(a[2])
      TtlTribes.save(s, all)
    } else if (what === 'petition') {
      TtlTribes.addPetitioners(s, all, d, keyOf(s, playerNamed(s, a[2])), Number(a[3] || 1), 'test')
      TtlTribes.save(s, all)
    } else if (what === 'envoy') {
      TtlTribes.envoyOpen(s, playerNamed(s, a[2]), d.id)
    } else if (what === 'reset') {
      all.pets.filter(p => p.tribe === d.id).forEach(p => {
        var e = TtlTribes.petEntity(s, p)
        if (e) e.discard()
      })
      all.pets = all.pets.filter(p => p.tribe !== d.id)
      delete all.tribes[d.id]
      delete all.gates[d.id]
      delete all.testAt[d.id]
      if (all.envoy && all.envoy.tribe === d.id) all.envoy = null
      TtlTribes.save(s, all)
      TtlTribes.ents(s, 'minecraft:overworld', `${TtlTribes.CHIEF}.${d.id}`).forEach(e => e.discard())
    } else throw 'tribe test <tribe> chief <x y z>|at <player>|clear · gate open|closed|clear · att <player> <n> · unfed|petruns|weekruns <n> · petition <player> [n] · envoy <player> · reset | loop'
    say(ctx, `tribes: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var got
    var want = a[a.length - 1]
    var all = TtlTribes.read(s)
    var mine = p => all.pets.filter(x => x.key === keyOf(s, p))
    if (a[0] === 'pets') got = String(mine(playerNamed(s, a[1])).length)
    else if (a[0] === 'petentities') got = String(mine(playerNamed(s, a[1])).filter(x => TtlTribes.petEntity(s, x)).length)
    else if (a[0] === 'housing') got = String(TtlTribes.freeHousing(s, keyOf(s, playerNamed(s, a[1]))))
    else if (a[0] === 'guards') got = String(TtlTribes.guards(s, keyOf(s, playerNamed(s, a[1]))).reduce((n, g) => n + g.n, 0))
    else if (a[0] === 'intel') got = String(Math.round(TtlTribes.intelMult(s, playerNamed(s, a[1])) * 100))
    else if (a[0] === 'envoy') got = all.envoy ? 'yes' : 'no'
    else if (a[0] === 'larder') {
      var key = keyOf(s, playerNamed(s, a[1]))
      var n = 0
      Object.keys(all.tribes).forEach(id => {
        var r0 = TtlTribes.rec(all, id)
        if (r0.sworn === key) Object.keys(r0.larder).forEach(i => { n += Number(r0.larder[i] || 0) })
      })
      got = String(n)
    } else {
      var d = TtlTribes.need(a[0])
      var r = TtlTribes.rec(all, d.id)
      var f = a[1]
      if (f === 'att') got = String(Number(r.att[keyOf(s, playerNamed(s, a[2]))] || 0))
      else if (f === 'sworn') got = r.sworn && r.sworn === keyOf(s, playerNamed(s, a[2])) ? 'yes' : 'no'
      else if (f === 'contract') got = r.contract || 'none'
      else if (f === 'chief') got = String(TtlTribes.ents(s, 'minecraft:overworld', `${TtlTribes.CHIEF}.${d.id}`).length)
      else if (f === 'unfed') got = String(r.unfed)
      else if (f === 'residents') got = String(Number(r.residents[keyOf(s, playerNamed(s, a[2]))] || 0))
      else if (f === 'named') got = String(r.named)
      else if (f === 'open') got = TtlTribes.open(s, d, all) ? 'yes' : 'no'
      else if (f === 'try') {
        var p = playerNamed(s, a[3])
        try {
          if (a[2] === 'gift') TtlTribes.gift(s, p, d.id)
          else if (a[2] === 'duel') TtlTribes.duel(s, p, d.id, a.length > 5 ? a[4] : 'first')
          else if (a[2] === 'protect') TtlTribes.protect(s, p, d.id)
          else throw 'try gift|duel|protect'
          got = 'ok'
        } catch (e) {
          got = reasonOf(e)
          say(ctx, `tribes: ${a[2]} refused: ${e}`)
        }
      } else throw 'tribe expect <tribe> att|sworn|contract|chief|unfed|residents|named|open|try ... | pets|petentities|housing|guards|intel|larder <player> <n> | envoy yes|no'
    }
    if (got !== want) throw `tribes: expected ${a.join(' ')}, got ${got}`
    say(ctx, `tribes: ${a.join(' ')} as expected (${got})`)
    return 1
  }

  var arg = name => Commands.argument(name, Arguments.STRING.create(event))
  var greedy = () => Commands.argument('args', Arguments.GREEDY_STRING.create(event))
  var str = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))

  event.register(Commands.literal('ttl')
    .then(Commands.literal('tribe')
      .executes(own((ctx, p) => {
        var lines = TtlTribes.lines(server(ctx), p)
        if (!lines.length) p.tell(Text.gray('No tribe of the Jura treats with outsiders where you can reach it yet.'))
        lines.forEach(l => p.tell(Text.of(l)))
        return lines.length
      }))
      .then(Commands.literal('menu').then(arg('tribe').executes(own((ctx, p) => TtlTribes.menu(server(ctx), p, str(ctx, 'tribe'), false)))))
      .then(Commands.literal('gift').then(arg('tribe').executes(own((ctx, p) => {
        TtlTribes.gift(server(ctx), p, str(ctx, 'tribe'))
        return 1
      }))))
      .then(Commands.literal('duel').then(arg('tribe').executes(own((ctx, p) => {
        TtlTribes.duel(server(ctx), p, str(ctx, 'tribe'), 'first')
        return 1
      })).then(arg('sub').executes(own((ctx, p) => {
        TtlTribes.duel(server(ctx), p, str(ctx, 'tribe'), str(ctx, 'sub'))
        return 1
      })))))
      .then(Commands.literal('protect').then(arg('tribe').executes(own((ctx, p) => {
        var r = TtlTribes.protect(server(ctx), p, str(ctx, 'tribe'))
        if (r === 'sworn') p.tell(Text.gold(`${TtlTribes.need(str(ctx, 'tribe')).title} swear to your nation.`))
        return 1
      }))))
      .then(Commands.literal('contract').then(arg('tribe').then(arg('kind').executes(own((ctx, p) => {
        TtlTribes.contract(server(ctx), p, str(ctx, 'tribe'), str(ctx, 'kind'))
        return 1
      })))))
      .then(Commands.literal('name').then(arg('pet').then(arg('name').executes(own((ctx, p) => {
        var n = TtlTribes.nameOf(server(ctx), p, str(ctx, 'pet'), str(ctx, 'name'), 'low')
        p.tell(Text.gold(`The petitioner takes the name ${n}.`))
        return 1
      })).then(arg('naming').executes(own((ctx, p) => {
        var n = TtlTribes.nameOf(server(ctx), p, str(ctx, 'pet'), str(ctx, 'name'), str(ctx, 'naming'))
        p.tell(Text.gold(`The petitioner takes the name ${n}.`))
        return 1
      }))))))
      .then(Commands.literal('settle').then(arg('pet').executes(own((ctx, p) => {
        TtlTribes.settleOf(server(ctx), p, str(ctx, 'pet'))
        return 1
      }))))
      .then(Commands.literal('larder').executes(own((ctx, p) => TtlTribes.larder(server(ctx), p))))
      .then(Commands.literal('envoy')
        .then(Commands.literal('accept').executes(own((ctx, p) => {
          TtlTribes.envoyAnswer(server(ctx), p, true, 'first')
          return 1
        })).then(arg('sub').executes(own((ctx, p) => {
          TtlTribes.envoyAnswer(server(ctx), p, true, str(ctx, 'sub'))
          return 1
        }))))
        .then(Commands.literal('refuse').executes(own((ctx, p) => {
          TtlTribes.envoyAnswer(server(ctx), p, false)
          return 1
        }))))
      .then(Commands.literal('test').requires(ops).then(greedy().executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(greedy().executes(logged(expect))))))
})
