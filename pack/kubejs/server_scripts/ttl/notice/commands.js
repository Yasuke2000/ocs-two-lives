// priority: 54
// /ttl notice (GD-T12a, notice/notice.js; data design/data/notice.toml).
// Players (Life 2): /ttl notice     your nation's tier, the four score parts, each watcher's stance, the rules in force and the
//                                   cheapest way down (any member; solo souls have no Notice, G22)
// Ops: /ttl notice test <player> class minor|hazard|calamity|off · age <days>|off · heat <kind> · heatclear · step (the notice
//                    step for that nation now) · shift <watcher> <-1|0|1> [days] · tier <n> · reset
//      /ttl notice expect <player> tier <n> | score <n> | heat <n> | below <n> | part cls|rank|standing|heat <n> |
//                    stance <watcher> cold|wary|warm | rule <key> [watcher] <value|null> | mood <faction> <n> |
//                    embargo <market> yes|no | inforce <key> yes|no
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/).filter(w => w !== '')
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] notice: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var keyOf = (s, p) => {
    var k = TtlNotice.natKeyOf(s, p)
    if (!k) throw `${p.username} is in no nation (solo souls have no Notice)`
    return k
  }
  var edit = (s, key, fn) => {
    var all = TtlNotice.read(s)
    var r = TtlNotice.rec(all, key)
    fn(r, all)
    TtlNotice.recompute(s, key, r)
    TtlNotice.save(s, all)
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    if (a[1] === 'reset' && !TtlNotice.natKeyOf(s, p)) {
      say(ctx, `notice: ${p.username} is in no nation, nothing to reset`)
      return 1
    }
    var key = keyOf(s, p)
    if (a[1] === 'class') {
      var cls = String(a[2] || '')
      if (['minor', 'hazard', 'calamity', 'off'].indexOf(cls) < 0) throw 'class minor|hazard|calamity|off'
      edit(s, key, r => { if (cls === 'off') delete r.test.cls; else r.test.cls = cls })
    } else if (a[1] === 'age') {
      edit(s, key, r => { if (a[2] === 'off') delete r.test.age; else r.test.age = Number(a[2]) })
    } else if (a[1] === 'heat') say(ctx, `notice: heat +${TtlNotice.heat(s, key, a[2])}`)
    else if (a[1] === 'heatclear') edit(s, key, r => {
      r.h = 0
      r.dark = 0
      r.heat = []
      r.wk = {}
    })
    else if (a[1] === 'step') say(ctx, `notice: step moved ${TtlNotice.step(s, key).length} tier(s)`)
    else if (a[1] === 'shift') {
      if (TtlNotice.WATCHERS.indexOf(String(a[2])) < 0) throw `watcher one of ${TtlNotice.WATCHERS.join(', ')}`
      TtlNotice.shiftStance(s, key, String(a[2]), Number(a[3] || 0), Number(a[4] || 14))
    } else if (a[1] === 'tier') edit(s, key, r => {
      r.tier = Math.max(0, Math.min(5, Number(a[2] || 0)))
      r.below = 0
    })
    else if (a[1] === 'reset') {
      var all = TtlNotice.read(s)
      delete all[key]
      TtlNotice.save(s, all)
    } else throw 'notice test <player> class <c>|off · age <days>|off · heat <kind> · heatclear · step · shift <watcher> <d> [days] · tier <n> · reset'
    say(ctx, `notice: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var key = keyOf(s, p)
    var r = TtlNotice.view(s, key)
    var got
    if (a[1] === 'tier') got = String(Number(r.tier || 0))
    else if (a[1] === 'score') got = String(Number(r.score || 0))
    else if (a[1] === 'heat') got = String(Number(r.h || 0))
    else if (a[1] === 'below') got = String(Number(r.below || 0))
    else if (a[1] === 'part') got = String(Number((r.parts || {})[a[2]] || 0))
    else if (a[1] === 'stance') got = TtlNotice.stanceName(TtlNotice.stance(s, key, a[2]))
    else if (a[1] === 'rule') {
      var v = TtlNotice.rule(s, key, a[2], a.length > 4 ? a[3] : undefined)
      got = v === null ? 'null' : String(v)
    } else if (a[1] === 'mood') got = String(TtlNotice.mood(s, key, a[2]))
    else if (a[1] === 'embargo') got = TtlNotice.embargo(s, key, a[2]) ? 'yes' : 'no'
    else if (a[1] === 'inforce') got = TtlNotice.inForce(s, key).some(x => x.key === a[2]) ? 'yes' : 'no'
    else throw 'notice expect <player> tier|score|heat|below <n> | part <name> <n> | stance <watcher> <s> | rule <key> [watcher] <v|null> | mood <faction> <n> | embargo <market> yes|no | inforce <key> yes|no'
    if (got !== want) throw `notice ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `notice ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('notice')
    .executes(logged(ctx => {
      var s = server(ctx)
      var p = ctx.source.getPlayerOrException()
      if (TtlLife.phase(p) !== 'life2') throw 'the World\'s Notice watches souls in their second life'
      var key = TtlNotice.natKeyOf(s, p)
      if (!key) {
        say(ctx, 'Solo souls have no Notice: your reputation and guild rank speak for you.')
        return 1
      }
      TtlNotice.lines(s, key).forEach(l => say(ctx, l))
      return 1
    }))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
