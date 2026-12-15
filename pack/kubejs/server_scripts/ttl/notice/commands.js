// priority: 48
// /ttl notice (GD-T12a, notice/notice.js; GD-T12b, notice/events.js and notice/pacts.js; data design/data/notice.toml).
// Players (Life 2): /ttl notice     your nation's tier, the four score parts, each watcher's stance, the rules in force and the
//                                   cheapest way down (any member; solo souls have no Notice, G22)
//                   /ttl notice envoy                the waiting envoy's menu (GD-T12b, notice/events.js; also a right-click on it)
//                   /ttl notice answer <choice> [id] the owner answers the waiting envoy (the menu's buttons run this)
//                   /ttl notice credit               the owner: a champion takes the credit for a calamity kill (48 h, 2 gold)
//                   /ttl notice hearing <type> [target]   a warm tier 4+ owner's own council motion, once a month
//                   /ttl notice desk open | post <duty> <bronze>   the owner: a guild board (guild_desk), public duties
// Ops: /ttl notice test <player> class minor|hazard|calamity|off · age <days>|off · heat <kind> · heatclear · step (the notice
//                    step for that nation now) · shift <watcher> <-1|0|1> [days] · tier <n> · reset
//                    GD-T12b: envoy <kind> [now] [nolimit] (offer that envoy; refused with the reason) · challenge (offer one) ·
//                    force <force> [raid|challenge] (queue a fight) · runforce (the queued fight now, anyone online counts) ·
//                    treasury <bronze> · pact <watcher> on|off · tend (the queue and expiries of that nation) · day (the
//                    notice_events step) · poll · hold on|off (the poll) · evclear (the reaction events, tribute, steps) ·
//                    age_ev <days> (every event of the nation that many days older) · survey (roll its survey jobs now) ·
//                    seen (mark the open envoys seen) · coffer <market> <bronze> (set a market coffer)
//      /ttl notice expect <player> tier <n> | score <n> | heat <n> | below <n> | part cls|rank|standing|heat <n> |
//                    stance <watcher> cold|wary|warm | rule <key> [watcher] <value|null> | mood <faction> <n> |
//                    embargo <market> yes|no | inforce <key> yes|no
//                    GD-T12b: event <kind> <state|none> (the newest of that kind) · events <state> <n> · can <envoy> ok|<reason> ·
//                    pact <watcher> yes|no · coffer <market> <bronze> · treasury <bronze> · npc <n> (envoys standing for its
//                    open events) · tsteps <n> · tribute <paid weeks> · survey <rows this week> · counter <p x 100, rounded> ·
//                    fire <event> open|queued|beneath|<first word of the refusal> (fires the director event as ops do)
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
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z0-9]+: /, '')))
      console.info(`[ttl] notice: ${p.username} refused: ${e}`)
      return 0
    }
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
    if (a[1] === 'hold') {
      s.persistentData.putBoolean(TtlNoticeEvents.HOLD, a[2] === 'on')
      say(ctx, `notice: test hold ${a[2]} done`)
      return 1
    }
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
      if (all[key] && all[key].ev) (all[key].ev || []).forEach(e => TtlNoticeEvents.removeNpc(s, e.id))
      delete all[key]
      TtlNotice.save(s, all)
    } else if (a[1] === 'envoy') {
      var o = TtlNoticeEvents.offer(s, key, String(a[2]), { now: a.indexOf('now') > 2, nolimit: a.indexOf('nolimit') > 2 })
      if (!o.ok) throw `envoy refused: ${o.why}`
      say(ctx, `notice: ${a[2]} ${o.state}`)
      return 1
    } else if (a[1] === 'challenge') {
      var oc = TtlNoticeEvents.offer(s, key, 'challenge', {})
      if (!oc.ok) throw `challenge refused: ${oc.why}`
      say(ctx, `notice: challenge ${oc.state}`)
      return 1
    } else if (a[1] === 'force') TtlNoticeEvents.queueForce(s, key, { force: String(a[2]), fk: String(a[3] || 'raid'), w: 'west' })
    else if (a[1] === 'runforce') {
      var fe = (TtlNotice.view(s, key).ev || []).filter(e => e.src === 'notice' && ((e.kind === 'force' && e.state === 'queued') || (e.kind === 'challenge' && e.state === 'open' && !e.raid)))[0]
      if (!fe) throw 'no queued fight'
      var fr = TtlNoticeEvents.runForce(s, key, fe, { anyone: true })
      if (!fr.ok) throw `fight refused: ${fr.why} (${fr.text || ''})`
      say(ctx, `notice: ${fe.force} started (defence #${fr.id}, mode ${fr.mode})`)
      return 1
    } else if (a[1] === 'treasury') {
      var na = TtlNations.all(s)
      na[key].treasury = Math.max(0, Math.floor(Number(a[2])))
      TtlNations.save(s, na)
    } else if (a[1] === 'pact') {
      if (a[3] === 'off') TtlPacts.end(s, key, String(a[2]), 'test')
      else TtlPacts.grant(s, key, String(a[2]), 'test')
    } else if (a[1] === 'tend') TtlNoticeEvents.tend(s, key)
    else if (a[1] === 'day') TtlNoticeEvents.daily(s)
    else if (a[1] === 'poll') TtlNoticeEvents.poll(s)
    else if (a[1] === 'evclear') {
      ;(TtlNotice.view(s, key).ev || []).forEach(e => TtlNoticeEvents.removeNpc(s, e.id))
      edit(s, key, r => {
        r.ev = []
        r.tribute = {}
        r.tsteps = []
        r.fl = {}
        r.pacts = {}
        r.shift = {}
        delete r.sv
        delete r.desk
        delete r.file
        delete r.svx
      })
    } else if (a[1] === 'age_ev') edit(s, key, r => {
      var d = Number(a[2] || 0) * TtlNotice.D
      ;(r.ev || []).forEach(e => {
        ;['at', 'op', 'due', 'until', 'stay'].forEach(f => { if (e[f]) e[f] = Number(e[f]) - d })
      })
      if (r.tribute && r.tribute.next) r.tribute.next = Number(r.tribute.next) - d
      ;(r.heat || []).forEach(h => { h.t = Number(h.t) - d })
    })
    else if (a[1] === 'survey') say(ctx, `notice: ${TtlNoticeEvents.surveyRoll(s, key, true)} survey job(s)`)
    else if (a[1] === 'coffer') {
      var mst = TtlMarket.read(s)
      mst.coffer[String(a[2])] = Math.max(0, Math.floor(Number(a[3] || 0)))
      TtlMarket.write(s, mst)
    }
    else if (a[1] === 'seen') edit(s, key, r => { ;(r.ev || []).forEach(e => { if (e.env && e.state === 'open') e.seen = 1 }) })
    else throw 'notice test <player> class <c>|off · age <days>|off · heat <kind> · heatclear · step · shift <watcher> <d> [days] · tier <n> · reset · envoy <kind> [now] [nolimit] · challenge · force <id> [kind] · runforce · treasury <bronze> · pact <w> on|off · tend · day · poll · hold on|off · evclear · age_ev <days> · survey · seen'
    say(ctx, `notice: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'pactmilestone') {
      // `pactmilestone <watcher> yes|no`: that watcher's pact milestone is reached (C13 church_in_tempest), no soul needed
      var pd = TtlPacts.def(a[1])
      if (!pd) throw `no pact for watcher ${a[1]}`
      var pm = pd.milestone === undefined ? 'yes' : TtlNotice.milestone(s, pd.milestone) ? 'yes' : 'no'
      if (pm !== a[2]) throw `expected pact milestone of ${a[1]} ${a[2]}, got ${pm}`
      say(ctx, `notice: pact milestone of ${a[1]} ${pm} as expected`)
      return 1
    }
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
    else if (a[1] === 'event') {
      var evs = (r.ev || []).filter(e => e.kind === a[2])
      got = evs.length ? String(evs[evs.length - 1].state) : 'none'
    } else if (a[1] === 'events') got = String((r.ev || []).filter(e => e.state === a[2]).length)
    else if (a[1] === 'can') {
      var why = TtlNoticeEvents.envoyRefusal(s, key, TtlNoticeEvents.envoyDef(a[2]), {})
      got = why ? why.split(':')[0] : 'ok'
    } else if (a[1] === 'pact') got = TtlPacts.has(s, key, a[2]) ? 'yes' : 'no'
    else if (a[1] === 'coffer') got = String(Number(TtlMarket.read(s).coffer[String(a[2])] || 0))
    else if (a[1] === 'treasury') got = String(Number(TtlNations.all(s)[key].treasury || 0))
    else if (a[1] === 'npc') {
      var n = 0
      ;(r.ev || []).filter(e => e.env && e.state === 'open').forEach(e => { n += TtlNoticeEvents.npcsOf(s, e.id).length })
      got = String(n)
    } else if (a[1] === 'tsteps') got = String((r.tsteps || []).filter(t => Number(t.until) > Date.now()).length)
    else if (a[1] === 'tribute') got = String(Number((r.tribute || {}).paid || 0))
    else if (a[1] === 'survey') got = String((((r.sv || {}).list) || []).length)
    else if (a[1] === 'counter') got = String(Math.round(TtlNoticeEvents.counterP(s, key) * 100))
    else if (a[1] === 'fire') {
      // The director event fired as ops do: open | queued, or the refusal's first word (beneath for "beneath notice").
      var fr = TtlEvents.fire(s, String(a[2]), {})
      if (fr.ok) got = String((fr.ctx.data || {}).state || 'ok')
      else {
        var msg = String(fr.error).replace(/^start failed: /, '')
        got = /beneath notice/.test(msg) ? 'beneath' : msg.split(':')[0].split(' ')[0]
      }
    }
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
    .then(Commands.literal('envoy').executes(own((ctx, p) => TtlNoticeEvents.menu(server(ctx), p))))
    .then(Commands.literal('answer').then(Commands.argument('choice', Arguments.STRING.create(event))
      .executes(own((ctx, p) => {
        p.tell(Text.gold(TtlNoticeEvents.answer(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'choice')), null)))
        return 1
      }))
      .then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        p.tell(Text.gold(TtlNoticeEvents.answer(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'choice')), String(Arguments.STRING.getResult(ctx, 'id')))))
        return 1
      })))))
    .then(Commands.literal('credit').executes(own((ctx, p) => {
      p.tell(Text.gold(TtlNoticeEvents.credit(server(ctx), p)))
      return 1
    })))
    .then(Commands.literal('hearing').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var a = words(ctx)
      var m = TtlNoticeEvents.hearing(server(ctx), p, a[0], a.slice(1).join(' ') || '')
      p.tell(Text.gold(`Your hearing is on the council's table: motion #${m.n}.`))
      return 1
    }))))
    .then(Commands.literal('desk')
      .then(Commands.literal('open').executes(own((ctx, p) => {
        var st = TtlNoticeEvents.deskOpen(server(ctx), p)
        p.tell(Text.gold(`The Free Guild opens a board in ${st.name}: post public duties with /ttl notice desk post <duty> <bronze>.`))
        return 1
      })))
      .then(Commands.literal('post').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var a = words(ctx)
        var post = TtlNoticeEvents.deskPost(server(ctx), p, a[0], Number(a[1]))
        p.tell(Text.gold(`Posted on the guild board: ${post.what} for ${TtlEcon.text(post.bounty)} (desk fee ${TtlEcon.text(post.fee)}).`))
        return 1
      })))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
