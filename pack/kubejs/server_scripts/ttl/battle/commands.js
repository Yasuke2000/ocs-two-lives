// priority: 60
// Battle and Might commands (GD-B3 battle/battle.js, GD-T7a battle/might.js).
// Players (Life 2): /ttl battle forces                         the forces that can be rated
//                   /ttl battle preview <force> [a|b|all] [nosupply]   your odds before any commit (closed form)
//                   /ttl battle log [<id>]                     your last battles · one battle in full
//                   /ttl might [<nation>]                       your nation's Might and class; another nation's class only (G11)
// Ops:              /ttl battle sample <type>                  live sample of a Tensura type into the cache (5 summoned, read)
//                   /ttl battle test seed <u1> <u2> [u3 ..]     the next fight's draws
//                   /ttl battle test reset                     sample cache and abstract stocks back to the data rows
//                   /ttl battle test <player> fight <force> [nosupply] [a|b|all]   commit a fight for the soul (supplies charged)
//                   /ttl battle test replay <id|last>          X3: recompute from the log; "ttl: ..." when it differs
//                   /ttl battle expect <player> preview <force> <pct|refused|empty|routed> [nosupply] [lead]
//                   /ttl battle expect <id|last> win yes|no | downed <n> | fallen <n> | killed <n> | p <pct> | supply paid|unpaid
//                   /ttl battle expect stock <force> <n>
//                   /ttl might expect <nation> might <n> | class <name> · /ttl might expect soul <player> might <n>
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
      console.info(`[ttl] battle: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      if (TtlLife.phase(p) !== 'life2') throw 'Only a soul in its second life commands subordinates.'
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      return 0
    }
  }
  var playerNamed = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var optsOf = rest => {
    var o = {}
    rest.forEach(w => {
      if (w === 'nosupply') o.nosupply = true
      else if (w === 'lead') o.lead = true
      else if (w === 'a' || w === 'b' || w === 'all') o.squad = w
    })
    return o
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'seed') TtlBattle.put(s, TtlBattle.TESTDRAWS, a.slice(1).map(Number))
    else if (a[0] === 'reset') {
      TtlStore.putRaw(s.persistentData, TtlBattle.SAMPLES, '')
      TtlStore.putRaw(s.persistentData, TtlBattle.STOCK, '')
      TtlStore.putRaw(s.persistentData, TtlBattle.TESTDRAWS, '')
    } else if (a[0] === 'replay') {
      var diff = TtlBattle.replay(s, a[1] || 'last')
      if (diff) throw `battle ${a[1] || 'last'} not reproduced: ${diff}`
      say(ctx, `battle ${a[1] || 'last'}: replay gives the same result`)
      return 1
    } else if (a[1] === 'fight') {
      var p = playerNamed(s, a[0])
      var r = TtlBattle.resolve(s, p, a[2], optsOf(a.slice(3)))
      say(ctx, `battle #${r.id}: ${r.out.win ? 'win' : 'loss'} at ${TtlBattle.pct(r.plan.p)}%`)
      return 1
    } else throw 'battle test seed <u1> <u2> .. | reset | replay <id|last> | <player> fight <force> [nosupply] [a|b|all]'
    say(ctx, `battle: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var got
    var want = a[a.length - 1]
    var ok = null
    if (a[0] === 'stock') {
      var f = TtlBattle.force(a[1])
      if (!f) throw `no force ${a[1]}`
      got = String(TtlBattle.stockOf(s, f).stock)
      want = a[2]
    } else if (a[1] === 'preview') {
      var p = playerNamed(s, a[0])
      var plan = TtlBattle.plan(s, p, a[2], optsOf(a.slice(4)))
      want = a[3]
      got = plan.ok ? String(TtlBattle.pct(plan.p)) : plan.why
      say(ctx, `battle preview ${a[2]}: ${TtlBattle.preview(plan)}`)
    } else {
      var e = TtlBattle.entry(s, a[0])
      if (!e) throw `no battle ${a[0]}`
      var o = e.out
      want = a[2]
      if (a[1] === 'win') got = o.win ? 'yes' : 'no'
      else if (a[1] === 'downed') got = String(o.units.filter(u => u.down).length)
      else if (a[1] === 'fallen') got = String(o.units.filter(u => u.down && u.fate && u.fate.fallen).length)
      else if (a[1] === 'killed') got = String(o.killed)
      else if (a[1] === 'p') got = String(TtlBattle.pct(o.p))
      else if (a[1] === 'supply') got = String(e.plan.supply)
      else throw 'battle expect <id|last> win|downed|fallen|killed|p|supply <v> | <player> preview <force> <pct|why> [nosupply] | stock <force> <n>'
    }
    if (ok === null) ok = got === want
    if (!ok) throw `battle: expected ${a.join(' ')}, got ${got}`
    say(ctx, `battle: ${a.join(' ')} as expected (${got})`)
    return 1
  }

  var mightExpect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var r
    if (a[0] === 'soul') r = TtlMight.ofSoul(s, TtlLife.uuid(playerNamed(s, a[1])))
    else {
      var n = TtlNations.byName(s, a[0])
      if (!n) throw `no nation ${a[0]}`
      r = TtlMight.ofNation(s, n.key)
    }
    var field = a[a.length - 2]
    var want = a[a.length - 1]
    var got = field === 'might' ? String(r.might) : field === 'class' ? r.cls : field === 'units' ? String(r.units) : null
    if (got === null) throw 'might expect <nation> might|class|units <v> | soul <player> might|class|units <v>'
    if (got !== want) throw `might ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `might ${a.join(' ')} as expected (${got})`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('battle')
      .then(Commands.literal('forces').executes(own((ctx, p) => {
        TtlBattle.forces().forEach(f => {
          if (f.boss) return
          var st = TtlBattle.stockOf(server(ctx), f)
          p.tell(Text.of(`${f.id}: ${f.title}${f.stock !== undefined || f.camp ? ` (${st.stock} of ${st.full}${st.routed ? ', routed' : ''})` : ''}`))
        })
        return 1
      })))
      .then(Commands.literal('preview').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var w = words(ctx)
        var plan = TtlBattle.plan(server(ctx), p, w[0], optsOf(w.slice(1)))
        p.tell((plan.ok ? Text.gold : Text.red)(`${plan.ok ? plan.title + ': ' : ''}${TtlBattle.preview(plan)}`))
        return plan.ok ? 1 : 0
      }))))
      .then(Commands.literal('log').executes(own((ctx, p) => {
        var mine = TtlBattle.log(server(ctx)).filter(e => e.o === TtlLife.uuid(p)).slice(-5)
        if (!mine.length) p.tell(Text.gray('No battles yet.'))
        mine.forEach(e => p.tell(Text.of(TtlBattle.lines(e)[0] + ` · ${e.out.win ? 'won' : 'lost'}`)))
        return mine.length
      })).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var e = TtlBattle.entry(server(ctx), words(ctx)[0])
        if (!e || (e.o !== TtlLife.uuid(p) && !p.hasPermissions(2))) throw 'No such battle of yours.'
        TtlBattle.lines(e).forEach(l => p.tell(Text.of(l)))
        return 1
      }))))
      .then(Commands.literal('sample').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
        var type = words(ctx)[0]
        var src = ctx.source
        TtlBattle.sample(server(ctx), type, r => src.sendSystemMessage(Text.of(typeof r === 'string' ? `ttl: ${r}` : `battle: sampled ${type}: ${JSON.stringify(r)}`)))
        say(ctx, `battle: sampling ${type} (2 s)`)
        return 1
      }))))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))
    .then(Commands.literal('might')
      .executes(own((ctx, p) => {
        TtlMight.tellOwn(server(ctx), p)
        return 1
      }))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(mightExpect))))
      .then(Commands.argument('nation', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
        var s = server(ctx)
        var n = TtlNations.byName(s, String(Arguments.GREEDY_STRING.getResult(ctx, 'nation')).trim())
        if (!n) throw 'No such nation.'
        say(ctx, `${n.rec.name}: ${TtlMight.ofNation(s, n.key).cls} (the exact Might is intelligence)`)
        return 1
      })))))
})
