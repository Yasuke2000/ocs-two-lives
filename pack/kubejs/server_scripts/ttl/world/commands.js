// priority: 60
// World Chronicle commands (Brigadier merges these into the /ttl tree; world/chronicle.js has the logic,
// design/data/world.toml the numbers; design/architecture/world-state.md §7.5). Every ops change logs `[ttl] world:`.
// Players: /ttl world                                  era, balance and tide, phases, milestones, thrones
//          /ttl world where                            is where you stand on the canon continent (story rules) or outside
// Ops:     /ttl world at <x> <z>                       the same for an overworld column
//          /ttl world log [n]                          the last n chronicle entries (default 10)
//          /ttl world balance add <n>                  move the balance (-100..100); the tide follows
//          /ttl world milestone list | fire <id>       list milestones / force one (its effects run, it stays reached)
//          /ttl world phase set <place> <phase>        set a place's growth phase (calls the place's hook outside a test mark)
//          /ttl world conflict open|close <faction>    the takeover path of a canon nation
//          /ttl world rule set <faction> <nation> <mode> | rule clear <faction>   who sits on a canon throne
//          /ttl world active set <key> <hours> | clear <key>   timed world states (e.g. rebuilding)
//          /ttl world recount                          backfill every online soul, recount from the ledger, evaluate
//          /ttl world sync <player>                    rewrite that soul's mirrors now (what login does)
//          /ttl world forget <player>                  remove that soul's ttl.world.* stages and heard Voice lines
//          /ttl world export                           one JSON line (Discord/BlueMap/Hall)
//          /ttl world testmark | testrestore           test hooks: save the world and start a blank one in which test bots
//                                                      count / put the saved world back
//          /ttl world testthreshold <souls> <pct> | testthreshold reset   test hook: replaces [threshold] until testrestore
//          /ttl world expect <what>                    test assertion: prints "ttl: ..." when it does not hold
//            continent <x> <z> <yes|no> · continentin <dim> <x> <z> <yes|no> · milestone <id> <yes|no> · phase <place> <phase>
//            tide <light|dark|none> · balance <n> · unlocked <event> <yes|no> · mood <faction> <n> · conflict <f> <yes|no>
//            rule <f> <mode|none> · first <boss> <yes|no> · threshold <n> · test <yes|no> · <dotted path in ttl.world> <value>
//            (e.g. counts.acts.light.2 3, counts.souls 4, rule.dwargon.mode vassal)
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event

  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] world command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var arg = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))
  var word = (ctx, name) => arg(ctx, name).toLowerCase()
  var num = (ctx, name) => Number(Arguments.INTEGER.getResult(ctx, name))
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var server = ctx => ctx.source.getServer()
  var by = ctx => String(ctx.source.getTextName())
  var ops = src => src.hasPermission(2)
  var check = err => {
    if (err) throw err
  }

  var status = ctx => {
    say(ctx, 'The world:')
    TtlChronicle.lines(server(ctx)).forEach(l => say(ctx, `  ${l}`))
    return 1
  }

  var placeText = d => `${d.inside ? 'on the continent' : 'outside the continent'}${d.owner ? ` (${d.region || d.owner})` : ''}${d.grid ? '' : ' [no canon grid: fallback]'}`

  var where = ctx => {
    var p = ctx.source.getPlayerOrException()
    var dim = TtlLife.dimensionOf(p)
    var d = TtlWorld.describe(dim, p.x, p.z)
    say(ctx, `${Math.floor(p.x)} ${Math.floor(p.z)} in ${dim}: ${placeText(d)}. ${d.inside ? 'The story rules hold here.' : 'The mods rule here, as shipped.'}`)
    return 1
  }

  var at = ctx => {
    var x = num(ctx, 'x')
    var z = num(ctx, 'z')
    say(ctx, `world: ${x} ${z}: ${placeText(TtlWorld.describe('minecraft:overworld', x, z))}`)
    return 1
  }

  var log = n => ctx => {
    var count = n ? num(ctx, 'n') : 10
    var lines = TtlChronicle.logLines(server(ctx), count)
    say(ctx, lines.length ? `world log (last ${lines.length}):` : 'world log: empty')
    lines.forEach(l => say(ctx, `  ${l}`))
    return 1
  }

  var balanceAdd = ctx => {
    var n = num(ctx, 'n')
    var now = TtlChronicle.addBalance(server(ctx), n, `ops ${by(ctx)}`)
    say(ctx, `world: balance ${n >= 0 ? '+' : ''}${n} -> ${Math.round(now)}, tide ${TtlChronicle.tide(server(ctx)) || 'none'}`)
    return 1
  }

  var milestoneList = ctx => {
    var ms = TtlChronicle.milestones(server(ctx))
    TtlChronicle.defs().forEach(d => say(ctx, `  ${d.id}: ${ms[d.id] ? `reached ${new Date(Number(ms[d.id])).toISOString().slice(0, 16)}` : 'not yet'}`))
    return 1
  }

  var milestoneFire = ctx => {
    var id = word(ctx, 'id')
    check(TtlChronicle.fire(server(ctx), id, `ops ${by(ctx)}`))
    say(ctx, `world: milestone ${id} fired`)
    return 1
  }

  var phaseSet = ctx => {
    var place = word(ctx, 'place')
    var phase = word(ctx, 'phase')
    check(TtlChronicle.setPhase(server(ctx), place, phase, `ops ${by(ctx)}`))
    say(ctx, `world: ${place} is now ${phase}`)
    return 1
  }

  var faction = (ctx, f) => {
    if (TtlChronicle.factionIds().indexOf(f) < 0) throw `unknown faction ${f} (${TtlChronicle.factionIds().join(', ')})`
    return f
  }

  var conflict = open => ctx => {
    var f = faction(ctx, word(ctx, 'faction'))
    check(open ? TtlChronicle.openConflict(server(ctx), f, `ops ${by(ctx)}`) : TtlChronicle.closeConflict(server(ctx), f, `ops ${by(ctx)}`))
    say(ctx, `world: conflict ${f} ${open ? 'opened' : 'closed'}`)
    return 1
  }

  // A nation by its name (TtlNations), stored by its team key; without the nations package the text is kept as is.
  var nationKey = (s, name) => {
    if (typeof TtlNations === 'undefined') return name
    return String(TtlNations.find(s, name).key)
  }

  var ruleSet = ctx => {
    var f = faction(ctx, word(ctx, 'faction'))
    var nation = arg(ctx, 'nation')
    var key = nationKey(server(ctx), nation)
    check(TtlChronicle.setRule(server(ctx), f, key, word(ctx, 'mode'), `ops ${by(ctx)}`))
    say(ctx, `world: ${f} is ruled by ${nation} (${word(ctx, 'mode')})`)
    return 1
  }

  var ruleClear = ctx => {
    var f = faction(ctx, word(ctx, 'faction'))
    check(TtlChronicle.clearRule(server(ctx), f, `ops ${by(ctx)}`))
    say(ctx, `world: the rule over ${f} is cleared`)
    return 1
  }

  var activeSet = on => ctx => {
    var key = word(ctx, 'key')
    TtlChronicle.setActive(server(ctx), key, on ? Date.now() + num(ctx, 'hours') * 3600000 : 0)
    console.info(`[ttl] world: active ${key} ${on ? `set for ${num(ctx, 'hours')} h` : 'cleared'} by ${by(ctx)}`)
    say(ctx, `world: ${key} ${on ? 'active' : 'cleared'}`)
    return 1
  }

  var recount = ctx => {
    TtlChronicle.pass(server(ctx))
    var c = TtlChronicle.load(server(ctx)).counts
    console.info(`[ttl] world: recount by ${by(ctx)}: ${c.souls} souls, ${c.active30} active`)
    say(ctx, `world: recounted ${c.souls} souls (${c.active30} active)`)
    return 1
  }

  var sync = ctx => {
    var p = who(ctx)
    TtlChronicle.onLogin(server(ctx), p)
    say(ctx, `world: ${p.username} synced`)
    return 1
  }

  var forget = ctx => {
    var p = who(ctx)
    var n = TtlChronicle.forget(p)
    console.info(`[ttl] world: ${p.username} forgot ${n} world stage(s) (by ${by(ctx)})`)
    say(ctx, `world: ${p.username} lost ${n} ttl.world.* stage(s)`)
    return 1
  }

  var exportLine = ctx => {
    var line = TtlChronicle.export(server(ctx))
    console.info(`[ttl] world: export ${line}`)
    say(ctx, line)
    return 1
  }

  var testmark = ctx => {
    say(ctx, TtlChronicle.testMark(server(ctx)) ? 'world: test mark set (blank test world)' : 'world: a test mark was already set, kept')
    return 1
  }

  var testrestore = ctx => {
    say(ctx, TtlChronicle.testRestore(server(ctx)) ? 'world: test state restored' : 'world: no test mark to restore')
    return 1
  }

  var testthreshold = reset => ctx => {
    if (reset) TtlChronicle.testThreshold(server(ctx), null, null)
    else TtlChronicle.testThreshold(server(ctx), num(ctx, 'souls'), num(ctx, 'pct'))
    var s = server(ctx)
    say(ctx, `world: threshold now ${TtlChronicle.threshold(s, TtlChronicle.load(s))}`)
    return 1
  }

  var yesno = v => (v ? 'yes' : 'no')

  // The value as text; numbers rounded to one decimal (the balance decays by fractions between two commands).
  var text = v => {
    if (v === undefined || v === null) return 'missing'
    if (typeof v === 'number') return String(Math.round(v * 10) / 10)
    if (typeof v === 'object') return JSON.stringify(v)
    return String(v)
  }

  var expect = ctx => {
    var s = server(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var field = parts[0]
    var need = n => {
      if (parts.length !== n + 1) throw `expect ${field} takes ${n} value(s): ${parts.slice(1).join(' ') || 'none given'}`
    }
    var got
    var want
    if (field === 'continent') {
      need(3)
      got = yesno(TtlWorld.onContinent('minecraft:overworld', Number(parts[1]), Number(parts[2])))
      want = parts[3]
    } else if (field === 'continentin') {
      need(4)
      got = yesno(TtlWorld.onContinent(parts[1], Number(parts[2]), Number(parts[3])))
      want = parts[4]
    } else if (field === 'milestone') {
      need(2)
      if (!TtlChronicle.def(parts[1])) throw `unknown milestone ${parts[1]}`
      got = yesno(TtlChronicle.reached(s, parts[1]))
      want = parts[2]
    } else if (field === 'phase') {
      need(2)
      got = TtlChronicle.phase(s, parts[1]) || 'missing'
      want = parts[2]
    } else if (field === 'tide') {
      need(1)
      got = TtlChronicle.tide(s) || 'none'
      want = parts[1]
    } else if (field === 'balance') {
      need(1)
      got = text(TtlChronicle.balance(s))
      want = text(Number(parts[1]))
    } else if (field === 'unlocked') {
      need(2)
      got = yesno(TtlChronicle.isUnlocked(s, parts[1]))
      want = parts[2]
    } else if (field === 'mood') {
      need(2)
      got = text(TtlChronicle.mood(parts[1], s))
      want = text(Number(parts[2]))
    } else if (field === 'conflict') {
      need(2)
      got = yesno(!!TtlChronicle.conflict(s, parts[1]))
      want = parts[2]
    } else if (field === 'rule') {
      need(2)
      var r = TtlChronicle.rule(s, parts[1])
      got = r ? String(r.mode) : 'none'
      want = parts[2]
    } else if (field === 'first') {
      need(2)
      got = yesno(!!TtlChronicle.firsts(s)[parts[1]])
      want = parts[2]
    } else if (field === 'threshold') {
      need(1)
      got = text(TtlChronicle.threshold(s, TtlChronicle.load(s)))
      want = text(Number(parts[1]))
    } else if (field === 'test') {
      need(1)
      got = yesno(TtlChronicle.testMode(s))
      want = parts[1]
    } else {
      need(1)
      var v = TtlChronicle.get(s, field)
      want = parts[1]
      // A count nobody has reached yet is absent from the record: it reads as 0.
      got = v === undefined && /^-?\d+(\.\d+)?$/.test(want) && field.indexOf('counts.') === 0 ? '0' : text(v)
      if (/^-?\d+(\.\d+)?$/.test(want)) want = text(Number(want))
    }
    if (got !== want) throw `world: expected ${parts.slice(0, parts.length - 1).join(' ')} = ${want}, got ${got}`
    say(ctx, `world: ${parts.join(' ')} as expected`)
    return 1
  }

  var playerArg = () => Commands.argument('target', Arguments.PLAYER.create(event))
  var strArg = name => Commands.argument(name, Arguments.STRING.create(event))
  var intArg = name => Commands.argument(name, Arguments.INTEGER.create(event))

  event.register(Commands.literal('ttl')
    .then(Commands.literal('world')
      .executes(logged(status))
      .then(Commands.literal('where').executes(logged(where)))
      .then(Commands.literal('at').requires(ops)
        .then(intArg('x').then(intArg('z').executes(logged(at)))))
      .then(Commands.literal('log').requires(ops)
        .executes(logged(log(false)))
        .then(intArg('n').executes(logged(log(true)))))
      .then(Commands.literal('balance').requires(ops)
        .then(Commands.literal('add').then(intArg('n').executes(logged(balanceAdd)))))
      .then(Commands.literal('milestone').requires(ops)
        .then(Commands.literal('list').executes(logged(milestoneList)))
        .then(Commands.literal('fire').then(strArg('id').executes(logged(milestoneFire)))))
      .then(Commands.literal('phase').requires(ops)
        .then(Commands.literal('set').then(strArg('place').then(strArg('phase').executes(logged(phaseSet))))))
      .then(Commands.literal('conflict').requires(ops)
        .then(Commands.literal('open').then(strArg('faction').executes(logged(conflict(true)))))
        .then(Commands.literal('close').then(strArg('faction').executes(logged(conflict(false))))))
      .then(Commands.literal('rule').requires(ops)
        .then(Commands.literal('set').then(strArg('faction').then(strArg('nation').then(strArg('mode').executes(logged(ruleSet))))))
        .then(Commands.literal('clear').then(strArg('faction').executes(logged(ruleClear)))))
      .then(Commands.literal('active').requires(ops)
        .then(Commands.literal('set').then(strArg('key').then(intArg('hours').executes(logged(activeSet(true))))))
        .then(Commands.literal('clear').then(strArg('key').executes(logged(activeSet(false))))))
      .then(Commands.literal('recount').requires(ops).executes(logged(recount)))
      .then(Commands.literal('sync').requires(ops).then(playerArg().executes(logged(sync))))
      .then(Commands.literal('forget').requires(ops).then(playerArg().executes(logged(forget))))
      .then(Commands.literal('export').requires(ops).executes(logged(exportLine)))
      .then(Commands.literal('testmark').requires(ops).executes(logged(testmark)))
      .then(Commands.literal('testrestore').requires(ops).executes(logged(testrestore)))
      .then(Commands.literal('testthreshold').requires(ops)
        .then(Commands.literal('reset').executes(logged(testthreshold(true))))
        .then(intArg('souls').then(intArg('pct').executes(logged(testthreshold(false))))))
      .then(Commands.literal('expect').requires(ops)
        .then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})

// The tick spine and the away ledger (GD-A1: world/day.js, world/away.js; GRAND_DESIGN §2). Ops only.
//   /ttl day [status]                        clock, steps, last run ("day done steps=N failed=F"), timers
//   /ttl day run                             run every world_day step now (does not use up today's scheduled run)
//   /ttl day tick                            one clock pass now (due runs with the catch-up cap, due timers)
//   /ttl day timer list | finish <id> | cancel <id> | test <id> <seconds>   timers; `test` starts a logging test timer
//   /ttl day test missed <n>                 test hook: the stored last run moves n days back (the clock never moves)
//   /ttl day expect <what> <value>           steps <n> · failed <n> · why <why> · catchup <n> · timers <n> · timer <id> <yes|no>
//   /ttl away note <player> <kind> <key> <bronze>   test hook: one line of <kind> and <bronze> into the purse
//   /ttl away test <player> reset | offline <hours>  test hooks: forget the soul's ledger / it was last seen <hours> ago
//   /ttl away expect <player> <field> [arg] <value>  lines [kind] · unread · purse · factor · count <kind>
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] day/away command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var str = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))
  var num = (ctx, name) => Number(Arguments.INTEGER.getResult(ctx, name))
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var server = ctx => ctx.source.getServer()
  var ops = src => src.hasPermission(2)
  var playerArg = () => Commands.argument('target', Arguments.PLAYER.create(event))
  var strArg = name => Commands.argument(name, Arguments.STRING.create(event))
  var intArg = name => Commands.argument(name, Arguments.INTEGER.create(event))
  var greedy = name => Commands.argument(name, Arguments.GREEDY_STRING.create(event))

  var status = ctx => {
    TtlDay.lines(server(ctx)).forEach(l => say(ctx, l))
    return 1
  }

  var dayExpect = ctx => {
    var s = server(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var st = TtlDay.state(s)
    var last = st.runs[st.runs.length - 1] || {}
    var timers = TtlDay.timers(s)
    var got
    var want = parts[parts.length - 1]
    if (parts[0] === 'steps') got = String(last.steps === undefined ? -1 : last.steps)
    else if (parts[0] === 'failed') got = String(last.failed === undefined ? -1 : last.failed)
    else if (parts[0] === 'why') got = String(last.why || 'none')
    else if (parts[0] === 'catchup') got = String(st.catchup ? st.catchup.n : 0)
    else if (parts[0] === 'timers') got = String(Object.keys(timers).length)
    else if (parts[0] === 'timer' && parts.length === 3) got = timers[parts[1]] ? 'yes' : 'no'
    else throw 'day expect: steps|failed|why|catchup|timers <value> or timer <id> <yes|no>'
    if (got !== want) throw `day: expected ${parts.slice(0, -1).join(' ')} = ${want}, got ${got}`
    say(ctx, `day: ${parts.join(' ')} as expected`)
    return 1
  }

  var awayExpect = ctx => {
    var p = who(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var want = parts[parts.length - 1]
    var got = TtlAway.fact(server(ctx), TtlLife.uuid(p), parts[0], parts.length > 2 ? parts[1] : '')
    if (parts[0] === 'factor') want = String(Number(want))
    if (got !== want) throw `away ${p.username}: expected ${parts.slice(0, -1).join(' ')} = ${want}, got ${got}`
    say(ctx, `away ${p.username}: ${parts.join(' ')} as expected`)
    return 1
  }

  var dayRun = ctx => {
    var r = TtlDay.run(server(ctx), TtlDay.index(Date.now()), 'ops')
    say(ctx, `day done steps=${r.steps} broken=${r.failed}`)
    return 1
  }
  var dayTick = ctx => {
    TtlDay.tick(server(ctx))
    say(ctx, 'day: clock pass done')
    return 1
  }
  var timerList = ctx => {
    var t = TtlDay.timers(server(ctx))
    Object.keys(t).forEach(id => say(ctx, `${id}: ${t[id].k}, due ${new Date(t[id].s + t[id].d).toISOString().slice(0, 16)} UTC`))
    if (!Object.keys(t).length) say(ctx, 'no timers')
    return 1
  }
  var timerFinish = ctx => {
    if (!TtlDay.finish(server(ctx), str(ctx, 'id'), 'ops')) throw `no timer ${str(ctx, 'id')}`
    say(ctx, `day: timer ${str(ctx, 'id')} finished`)
    return 1
  }
  var timerCancel = ctx => {
    if (!TtlDay.cancel(server(ctx), str(ctx, 'id'))) throw `no timer ${str(ctx, 'id')}`
    say(ctx, `day: timer ${str(ctx, 'id')} cancelled`)
    return 1
  }
  var timerTest = ctx => {
    TtlDay.timer(server(ctx), str(ctx, 'id'), Date.now(), num(ctx, 'seconds') * 1000, 'test', { by: 'ops' })
    say(ctx, `day: test timer ${str(ctx, 'id')} due in ${num(ctx, 'seconds')} s`)
    return 1
  }
  var testMissed = ctx => {
    var s = server(ctx)
    var st = TtlDay.state(s)
    st.last = TtlDay.index(Date.now()) - num(ctx, 'n')
    delete st.catchup
    TtlDay.write(s, TtlDay.KEY, st)
    console.info(`[ttl] day: test hook, last run moved to day ${st.last}`)
    say(ctx, `day: last run is now day ${st.last}`)
    return 1
  }
  var awayNote = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var id = TtlLife.uuid(p)
    var kind = str(ctx, 'kind')
    var key = str(ctx, 'key')
    var bronze = num(ctx, 'bronze')
    TtlAway.note(s, id, kind, { name: 'A test courier', place: key, what: `test line ${key}` }, { coins: bronze, key: key })
    if (bronze > 0) TtlAway.purse(s, id, bronze, `away:${kind}`)
    say(ctx, `away: noted ${kind} for ${p.username}`)
    return 1
  }
  var awayReset = ctx => {
    TtlAway.testReset(server(ctx), TtlLife.uuid(who(ctx)))
    say(ctx, `away: ${who(ctx).username} forgotten`)
    return 1
  }
  var awayOffline = ctx => {
    TtlAway.testOffline(server(ctx), TtlLife.uuid(who(ctx)), num(ctx, 'hours'))
    say(ctx, `away: ${who(ctx).username} last seen ${num(ctx, 'hours')} h ago`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('day').requires(ops)
      .executes(logged(status))
      .then(Commands.literal('status').executes(logged(status)))
      .then(Commands.literal('run').executes(logged(dayRun)))
      .then(Commands.literal('tick').executes(logged(dayTick)))
      .then(Commands.literal('timer')
        .then(Commands.literal('list').executes(logged(timerList)))
        .then(Commands.literal('finish').then(strArg('id').executes(logged(timerFinish))))
        .then(Commands.literal('cancel').then(strArg('id').executes(logged(timerCancel))))
        .then(Commands.literal('test').then(strArg('id').then(intArg('seconds').executes(logged(timerTest))))))
      .then(Commands.literal('test').then(Commands.literal('missed').then(intArg('n').executes(logged(testMissed)))))
      .then(Commands.literal('expect').then(greedy('what').executes(logged(dayExpect)))))
    .then(Commands.literal('away').requires(ops)
      .then(Commands.literal('note').then(playerArg().then(strArg('kind').then(strArg('key').then(intArg('bronze').executes(logged(awayNote)))))))
      .then(Commands.literal('test').then(playerArg()
        .then(Commands.literal('reset').executes(logged(awayReset)))
        .then(Commands.literal('offline').then(intArg('hours').executes(logged(awayOffline))))))
      .then(Commands.literal('expect').then(playerArg().then(greedy('what').executes(logged(awayExpect)))))))
})

// The Forest Mandate (GD-T6: world/mandate.js; data design/data/mandate.toml).
//   /ttl mandate                                the Jura's regions: threat, band, warden (and your ward's patrols this week)
//   /ttl mandate menu                           the dryad warden's screen (also a right-click on her at Treyni's shrine)
//   /ttl mandate ask <region>                   the owner, at the shrine: a wardenship for the nation
//   /ttl mandate release <region>               the owner gives a ward up
// Ops: /ttl mandate set <region> <threat>       set a region's threat (its band's effects run at once)
//      /ttl mandate test <player> shrine on|off | grant <region> | week | daily | won <region> | kills <region> <n> |
//                          isolate on|off (only the day, patrols and guild kills move threats) | reset
//      /ttl mandate expect threat <region> <n> | band <region> <name> | warden <region> <nation|none> | patrols <region> <n>
//                          | wave <region> yes|no | calm <region> <n> | value <player> <n> | wards <player> <n>
//                          | tryask <player> <region> ok|<reason>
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
      console.info(`[ttl] mandate: command refused: ${e}`)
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
      console.info(`[ttl] mandate: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reg = id => {
    if (!TtlMandate.region(id)) throw `no region ${id}`
    return String(id)
  }

  var set = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var id = reg(a[0])
    var v = TtlMandate.read(s)
    v.regions[id].threat = TtlMandate.clamp(Number(a[1]))
    v.regions[id].calm = 0
    TtlMandate.save(s, v)
    var fx = TtlMandate.effects(s, id)
    console.info(`[ttl] mandate: ${id} threat set to ${v.regions[id].threat}${fx ? ` (${fx})` : ''}`)
    say(ctx, `mandate: ${id} threat ${v.regions[id].threat} (${TtlMandate.bandName(v.regions[id].threat)})`)
    return 1
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var v = TtlMandate.read(s)
    if (a[1] === 'shrine') {
      if (a[2] === 'off') delete v.shrine[String(TtlLife.uuid(p))]
      else v.shrine[String(TtlLife.uuid(p))] = 1
      TtlMandate.save(s, v)
    } else if (a[1] === 'grant') TtlMandate.grant(s, TtlNations.require(s, p).key, reg(a[2]), 'test')
    else if (a[1] === 'week') TtlMandate.weekly(s, true)
    else if (a[1] === 'daily') TtlMandate.daily(s)
    else if (a[1] === 'won') TtlMandate.patrolWon(s, reg(a[2]), (TtlNations.of(s, p) || {}).key || '')
    else if (a[1] === 'kills') {
      v.regions[reg(a[2])].kills = Number(v.regions[a[2]].kills || 0) + Number(a[3])
      TtlMandate.save(s, v)
    } else if (a[1] === 'isolate') {
      if (a[2] === 'off') delete v.isolate
      else v.isolate = 1
      TtlMandate.save(s, v)
    } else if (a[1] === 'reset') {
      s.persistentData.remove(TtlMandate.KEY)
      if (typeof TtlMarket !== 'undefined') TtlMandate.regions().forEach(r => { if (r.market) TtlMarket.endEvent(s, String((TtlMandate.part('effects')).overrun_event || 'monster_wave'), String(r.market)) })
    } else throw 'mandate test <player> shrine on|off | grant <region> | week | daily | won <region> | kills <region> <n> | isolate on|off | reset'
    say(ctx, `mandate: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var v = TtlMandate.read(s)
    var got
    var f = a[0]
    if (f === 'threat') got = String(v.regions[reg(a[1])].threat)
    else if (f === 'band') got = TtlMandate.bandName(v.regions[reg(a[1])].threat)
    else if (f === 'warden') {
      var k = v.regions[reg(a[1])].warden
      got = k ? TtlMandate.nationName(s, k) || k : 'none'
    } else if (f === 'patrols') got = String(v.regions[reg(a[1])].patrols)
    else if (f === 'calm') got = String(v.regions[reg(a[1])].calm)
    else if (f === 'wave') {
      var r = TtlMandate.region(reg(a[1]))
      var ev = String(TtlMandate.part('effects').overrun_event || 'monster_wave')
      got = TtlMarket.activeEvents(TtlMarket.read(s), String(r.market)).some(e => e.id === ev) ? 'yes' : 'no'
    } else if (f === 'value' || f === 'wards') {
      var n = TtlNations.of(s, who(s, a[1]))
      got = String(!n ? 0 : f === 'value' ? TtlMandate.valueOf(s, n.key) : TtlMandate.wardsOf(s, n.key).length)
    } else if (f === 'tryask') {
      try {
        TtlMandate.ask(s, who(s, a[1]), a[2])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] mandate: ask refused: ${e}`)
        got = String(e).split(':')[0]
      }
    } else throw 'mandate expect threat|band|warden|patrols|wave|calm <region> <v> | value|wards <player> <n> | tryask <player> <region> ok|<reason>'
    if (got !== want) throw `mandate ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `mandate ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('mandate')
    .executes(own((ctx, p) => {
      TtlMandate.lines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('menu').executes(own((ctx, p) => TtlMandate.menu(server(ctx), p))))
    .then(Commands.literal('ask').then(Commands.argument('region', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var id = String(Arguments.STRING.getResult(ctx, 'region'))
      TtlMandate.ask(server(ctx), p, id)
      p.tell(Text.green(`The dryads give you ${TtlMandate.title(id)} to keep.`))
      return 1
    }))))
    .then(Commands.literal('release').then(Commands.argument('region', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var id = String(Arguments.STRING.getResult(ctx, 'region'))
      TtlMandate.release(server(ctx), p, id)
      p.tell(Text.gray(`You give up the ward of ${TtlMandate.title(id)}.`))
      return 1
    }))))
    .then(Commands.literal('set').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(set))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
