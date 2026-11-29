// priority: 60
// PvP commands (WP-W4; the rules pass is pvp/pvp.js, data design/data/pvp.toml).
// Players: /ttl pvp                       the rules in one screen and whether war hours are on now
// Ops:     /ttl pvp why <a> <b>           the verdict for a blow of a on b, and why
//          /ttl pvp simulate <a> <b>      the same, as a test step: "pvp simulate: allowed (<why>)" or "pvp simulate: refused (<why>)"
//          /ttl pvp test hours on|never|off   war hours always on / never (tests) / back to pvp.toml war_hours
//          /ttl pvp test stage <player> <id> on|off   the quest window stage ttl.quest.pvp.<id>
//          /ttl pvp expect <a> <b> allowed|refused [why]   "ttl: ..." when the verdict (and the reason word, when given) differs
//          /ttl pvp log                   the last cancelled blows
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
      console.info(`[ttl] pvp: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var verdict = (ctx, simulate) => {
    var s = server(ctx)
    var a = words(ctx)
    var v = TtlPvp.allowed(s, who(s, a[0]), who(s, a[1]))
    say(ctx, `pvp ${simulate ? 'simulate' : 'why'}: ${v.ok ? 'allowed' : 'refused'} (${v.why})`)
    console.info(`[ttl] pvp: ${a[0]} -> ${a[1]}: ${v.ok ? 'allowed' : 'refused'} (${v.why})`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('pvp')
    .executes(logged(ctx => {
      var s = server(ctx)
      var al = TtlPvp.allow()
      say(ctx, `PvP in Life 2: arenas, declared wars in war hours (${(al.war_hours || []).length ? `${al.war_hours[0]}:00-${Number(al.war_hours[1]) + 1}:00 Brussels` : 'any hour'}), quests that open a window, duel pacts${String(al.duel_pact) === 'arenas' ? ' (arenas only)' : ''}. Life 1 stays open.`)
      say(ctx, `War hours are ${TtlPvp.inWarHours(s) ? 'ON' : 'off'} now.`)
      return 1
    }))
    .then(Commands.literal('why').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => verdict(ctx, false)))))
    .then(Commands.literal('simulate').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => verdict(ctx, true)))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var s = server(ctx)
      var a = words(ctx)
      if (a[0] === 'hours') {
        if (a[1] === 'on') s.persistentData.putInt('ttl.pvp.testhours', 1)
        else if (a[1] === 'never') s.persistentData.putInt('ttl.pvp.testhours', 2)
        else s.persistentData.remove('ttl.pvp.testhours')
      } else if (a[0] === 'stage') {
        var p = who(s, a[1])
        var st = `ttl.quest.pvp.${a[2]}`
        if (a[3] === 'off') p.stages.remove(st)
        else p.stages.add(st)
      } else throw 'pvp test hours on|never|off | stage <player> <id> on|off'
      say(ctx, `pvp: test ${a.join(' ')} done`)
      return 1
    }))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var s = server(ctx)
      var a = words(ctx)
      var v = TtlPvp.allowed(s, who(s, a[0]), who(s, a[1]))
      var got = v.ok ? 'allowed' : 'refused'
      if (got !== a[2] || (a[3] && String(v.why).split(/[ ,]/)[0] !== a[3])) throw `pvp ${a[0]} -> ${a[1]}: expected ${a.slice(2).join(' ')}, got ${got} (${v.why})`
      say(ctx, `pvp ${a.join(' ')} as expected (${v.why})`)
      return 1
    }))))
    .then(Commands.literal('log').requires(ops).executes(logged(ctx => {
      var raw = String(TtlStore.getRaw(server(ctx).persistentData, 'ttl.pvp.log') || '[]')
      JSON.parse(raw).forEach(r => say(ctx, `${new Date(r.t).toISOString().slice(11, 19)} ${r.a} -> ${r.b}: ${r.why}`))
      return 1
    })))))
})
