// priority: 60
// Subordinate commands (GD-B1; the engine is subs/subs.js, the screen subs/menu.js).
// Players (Life 2): /ttl sub                      the roster screen
//                   /ttl sub list · card <id>      the roster in chat · one subordinate's card
//                   /ttl sub rouse <id|all> · stow <id|all> · release <id> · enlist (the nearest named, owned entity in 6 blocks)
//                   /ttl sub order <follow|hold|guard|protect|standdown|neutral> [a|b|all] · squad <id|all> <a|b> ·
//                   stance <line|wedge|guard|skirmish> [a|b|all] · table [a|b|all] (the War Table; GD-B2 subs/orders.js)
//                   /ttl sub pair <rider> <mount> · unpair <id> (Goblin Riders, GD-T3 subs/pair.js)
//                   /ttl sub standing [<id> city <market> | guild [rank] | clear | menu] (standing orders, GD-T13b subs/standing.js)
// Ops:              /ttl sub test <player> fast on|off       no cooldown or combat lock (test hook ttl.subs.testfast)
//                   /ttl sub test <player> slots <n>|clear   the soul's name slots fixed (test hook ttl.subs.testslots)
//                   /ttl sub test <player> enlist [naming]   enlist the nearest named, owned entity (32 blocks)
//                   /ttl sub test <player> cycle <id|first> <n>   n stow + rouse cycles (X1: still one entity)
//                   /ttl sub test <player> wipe              the soul's record goes, its subordinate entities are discarded
//                   /ttl sub test <player> fake <name> <type> <hp> <atk> <arm> <ep> [lvl] [loy] [role]   a stowed fixture record
//                   /ttl sub test <player> fall <id> · fate fallen|injured|clear · loy|lvl|post|stance|squad <id> <v> ·
//                                   baton entity <tag>|block <x> <y> <z>|table · raw <id> <behaviour> · sweep · sweephold on|off (GD-B2)
//                   /ttl sub test <player> nosaddle on|off   a pair's mount needs no saddle (GD-T3 test hook ttl.pair.testnosaddle)
//                   /ttl sub expect <player> count <n> | used <n> | slots <n> | unsustained <n> | awake <n> |
//                                   cp <id|first|last> <n> [tol] | cpmin <id|first|last> <n> | entities <id|first|last> <n> | st <id|first|last> <state> |
//                                   name <id|first|last> <name> | tryrouse <id|first|last> <ok|why> | units <n> |
//                                   riding <id> yes|no | paired <id> rider|mount|no   (GD-T3)
// Every expect answers "ttl: ..." when the value is wrong. A player's own refused action is told in red.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] subs: command refused: ${e}`)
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
      console.info(`[ttl] subs: ${p.username} refused: ${e}`)
      return 0
    }
  }

  // id | first | last | @n (the n-th entry) -> an id of the soul's roster
  var idOf = (s, p, ref) => {
    var list = TtlSub.list(s, TtlSub.uid(p))
    if (ref === 'first') return list.length ? list[0].id : 0
    if (ref === 'last') return list.length ? list[list.length - 1].id : 0
    if (String(ref).indexOf('@') === 0) return list.length >= Number(String(ref).substring(1)) ? list[Number(String(ref).substring(1)) - 1].id : 0
    return Number(ref)
  }

  var nearestNamed = (s, p, r, enlisted) => {
    var best = null
    var bd = 1e9
    p.level.getEntitiesWithin(p.boundingBox.inflate(r)).forEach(e => {
      if (e.isPlayer() || !e.isLiving()) return
      if (!enlisted && TtlSub.enlistRefusal(s, p, e)) return
      var d = e.distanceToEntity ? e.distanceToEntity(p) : Math.abs(e.x - p.x) + Math.abs(e.z - p.z)
      if (d < bd) {
        bd = d
        best = e
      }
    })
    return best
  }

  var each = (s, p, ref, fn) => {
    var list = TtlSub.list(s, TtlSub.uid(p))
    var ids = ref === 'all' ? list.map(x => x.id) : [Number(ref)]
    var ok = 0
    var last = ''
    ids.forEach(id => {
      var r = fn(id)
      if (r.ok) ok++
      else last = r.why
    })
    return { ok: ok, why: last }
  }

  var test = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var uuid = TtlSub.uid(p)
    if (a[0] === 'fast') s.persistentData.putBoolean('ttl.subs.testfast', a[1] !== 'off')
    else if (a[0] === 'slots') {
      var t = TtlSub.testSlots(s)
      if (a[1] === 'clear') delete t[uuid]
      else t[uuid] = Number(a[1])
      s.persistentData.putString('ttl.subs.testslots', JSON.stringify(t))
    } else if (a[0] === 'enlist') {
      var e = nearestNamed(s, p, 32, false)
      if (!e) throw `no named entity owned by ${p.username} within 32 blocks`
      var r = TtlSub.enlist(s, p, e, a[1] || '')
      if (!r.ok) throw `enlist refused: ${r.why}`
    } else if (a[0] === 'cycle') {
      var id = idOf(s, p, a[1])
      var n = Number(a[2] || 1)
      for (var i = 0; i < n; i++) {
        var st = TtlSub.stow(s, uuid, id, { force: true, why: 'test cycle' })
        if (!st.ok) throw `cycle ${i + 1}: stow refused: ${st.why}`
        var ro = TtlSub.rouse(s, p, id, { fromQueue: true })
        if (!ro.ok) throw `cycle ${i + 1}: rouse refused: ${ro.why}`
      }
    } else if (a[0] === 'wipe') {
      // Discarded, not killed: a /kill of an awake one is a killing blow the downed rule (subs/guard.js) cancels, and the
      // record went right after, so the body stayed as an orphan (GD-Q1 audit, Wave 7a). Bodies tagged with the soul's
      // owner tag but no record (left by an older wipe) go too.
      var sids = TtlSub.list(s, uuid).map(x => `ttl.sid.${x.id}`)
      var otag = `ttl.sub.o.${uuid}`
      var bodies = []
      var lit = s.getAllLevels().iterator()
      while (lit.hasNext()) lit.next().getEntities().forEach(e => {
        var tg = e.getTags()
        if (tg.contains(otag) || sids.some(t => tg.contains(t))) bodies.push(e)
      })
      bodies.forEach(e => e.discard())
      if (bodies.length) console.info(`[ttl] subs: test wipe of ${p.username} discarded ${bodies.length} bodies`)
      var c = s.persistentData.getCompound(TtlSub.KEY)
      c.remove(uuid)
      s.persistentData.put(TtlSub.KEY, c)
      TtlSub.saveQueue(s, TtlSub.queue(s).filter(q => q.o !== uuid))
    } else if (a[0] === 'fake') {
      // GD-B3 fixtures: a stowed record with a fixed base sheet and no entity (nothing to rouse).
      var kind = TtlSub.kindOf(a[2]) || { type: a[2], role: 'beast' }
      var fid = TtlSub.nextId(s)
      var frec = TtlSub.record(s, uuid)
      frec.list.push({
        id: fid, e: '', type: String(a[2]), kind: String(kind.type), role: String(a[9] || kind.role || 'beast'), tname: String(a[1]), naming: '', named: Date.now(),
        evo: '0', lvl: Number(a[7] || 1), xp: 0, loy: Number(a[8] || 50), post: 'retinue', st: 'stowed', until: 0,
        sheet: { hp: Number(a[3]), atk: Number(a[4]), arm: Number(a[5]), spd: 0.25, ep: Number(a[6]), at: Date.now() }, hpNow: null,
        stance: String(TtlSub.part('stance').default || 'line'), squad: 'a', honours: [], dim: 'minecraft:overworld', x: 0, y: 0, z: 0, nbt: '', moved: 0,
        unsustained: false, fake: true, stats: { wins: 0, losses: 0, jobs: 0, downs: 0 }
      })
      TtlSub.save(s, uuid, frec)
    } else if (a[0] === 'fall') TtlSub.fall(s, uuid, idOf(s, p, a[1]), 'test hook')
    else if (a[0] === 'fate') s.persistentData.putString(TtlSubGuard.TESTFATE, a[1] === 'clear' ? '' : String(a[1]))
    else if (a[0] === 'loy' || a[0] === 'lvl' || a[0] === 'post' || a[0] === 'stance' || a[0] === 'squad') {
      var lrec = TtlSub.record(s, uuid)
      var lx = TtlSub.entry(lrec, idOf(s, p, a[1]))
      if (!lx) throw `${p.username} has no subordinate ${a[1]}`
      lx[a[0]] = a[0] === 'post' || a[0] === 'stance' || a[0] === 'squad' ? String(a[2]) : Number(a[2])
      TtlSub.save(s, uuid, lrec)
      if (lx.st === 'awake') TtlSubStance.apply(s, lx)
    } else if (a[0] === 'baton') {
      // The baton's three uses without a click: entity <tag> (the nearest entity with that tag) | block <x> <y> <z> | table.
      if (a[1] === 'entity') {
        var tgt = null
        p.level.getEntitiesWithin(p.boundingBox.inflate(32)).forEach(e => { if (!tgt && e.getTags().contains(String(a[2]))) tgt = e })
        if (!tgt) throw `no entity tagged ${a[2]} within 32 blocks of ${p.username}`
        TtlSubOrders.baton(s, p, 'entity', tgt)
      } else if (a[1] === 'block') TtlSubOrders.baton(s, p, 'block', { x: Number(a[2]), y: Number(a[3]), z: Number(a[4]) })
      else TtlSubOrders.baton(s, p, 'table', null)
    } else if (a[0] === 'raw') {
      // Tensura's own cycling, as a player's right-click would: the behaviour set without our rules.
      var rx = TtlSub.entry(TtlSub.record(s, uuid), idOf(s, p, a[1]))
      var re = rx ? TtlSub.loadedEntity(s, rx) : null
      if (!re) throw `subordinate ${a[1]} is not loaded`
      var calls = { neutral: 'setNeutral', passive: 'setPassive', aggressive: 'setAggressive', protect: 'setProtect' }
      if (!calls[a[2]]) throw 'raw <id> neutral|passive|aggressive|protect'
      TtlSubOrders.call(s, re, calls[a[2]], `{Behaviour:${['neutral', 'passive', 'aggressive', 'protect'].indexOf(a[2])}}`)
    } else if (a[0] === 'nosaddle') s.persistentData.putBoolean('ttl.pair.testnosaddle', a[1] !== 'off') // GD-T3: a saddle is not checked
    else if (a[0] === 'sweep') TtlSubGuard.sweep(s)
    else if (a[0] === 'sweephold') s.persistentData.putBoolean('ttl.subs.sweephold', a[1] !== 'off') // the 5 s sweep loop waits (a test reads a raw state first)
    else throw 'sub test <player> fast on|off | slots <n>|clear | enlist [naming] | cycle <id> <n> | wipe | fake <name> <type> <hp> <atk> <arm> <ep> [lvl] [loy] [role] | fall <id> | fate fallen|injured|clear | loy|lvl|post|stance|squad <id> <v> | baton entity <tag>|block <x> <y> <z>|table | raw <id> <behaviour> | nosaddle on|off | sweep | sweephold on|off'
    say(ctx, `subs ${p.username}: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var uuid = TtlSub.uid(p)
    var list = TtlSub.list(s, uuid)
    var got
    var ok = null
    var want = a[a.length - 1]
    var one = () => {
      var id = idOf(s, p, a[1])
      var x = TtlSub.entry(TtlSub.record(s, uuid), id)
      if (!x) throw `${p.username} has no subordinate ${a[1]}`
      return x
    }
    if (a[0] === 'count') got = String(list.length)
    else if (a[0] === 'used') got = String(TtlSub.used(s, uuid))
    else if (a[0] === 'slots') got = String(TtlSub.slots(s, p))
    else if (a[0] === 'unsustained') got = String(list.filter(x => x.unsustained).length)
    else if (a[0] === 'awake') got = String(TtlSub.awakeOf(s, uuid))
    else if (a[0] === 'cp') {
      var cp = TtlSub.cpOf(one())
      var tol = a.length > 3 ? Number(a[3]) : 0
      want = a[2]
      got = String(cp)
      ok = Math.abs(cp - Number(a[2])) <= tol
    } else if (a[0] === 'cpmin') {
      var c2 = TtlSub.cpOf(one())
      want = a[2]
      got = String(c2)
      ok = c2 >= Number(a[2])
    } else if (a[0] === 'entities') got = String(TtlSub.countTagged(s, one().id))
    else if (a[0] === 'st') got = one().st
    else if (a[0] === 'name') got = one().tname
    else if (a[0] === 'tryrouse') {
      var r = TtlSub.rouseRefusal(s, p, one())
      got = r || 'ok'
    } else if (a[0] === 'behaviour' || a[0] === 'order' || a[0] === 'attack' || a[0] === 'armor' || a[0] === 'hp' || a[0] === 'maxhp') {
      // The live entity: Tensura's Behaviour int, the order (follow | hold | guard), attributes and health.
      var lx2 = one()
      var le = TtlSub.loadedEntity(s, lx2)
      if (!le) throw `subordinate ${a[1]} is not loaded (${lx2.st})`
      want = a[2]
      if (a[0] === 'behaviour') got = String(TtlSubOrders.state(le).beh)
      else if (a[0] === 'order') got = TtlSubOrders.orderName(le)
      else {
        var v = a[0] === 'attack' ? TtlSub.attr(s, lx2.id, 'minecraft:generic.attack_damage') : a[0] === 'armor' ? TtlSub.attr(s, lx2.id, 'minecraft:generic.armor')
          : a[0] === 'maxhp' ? Number(le.getMaxHealth()) : Number(le.getHealth())
        got = String(Math.round(v * 1000) / 1000)
        ok = Math.abs(v - Number(a[2])) <= (a.length > 3 ? Number(a[3]) : 0.01)
      }
    } else if (a[0] === 'until') {
      var ux = one()
      var h = (Number(ux.until) - Date.now()) / 3600000
      want = a[2]
      got = String(Math.round(h * 100) / 100)
      ok = Math.abs(h - Number(a[2])) <= (a.length > 3 ? Number(a[3]) : 0.1)
    } else if (a[0] === 'post' || a[0] === 'squad' || a[0] === 'stance' || a[0] === 'loy' || a[0] === 'lvl' || a[0] === 'xp' || a[0] === 'hpnow') {
      var fx = one()
      want = a[2]
      got = a[0] === 'hpnow' ? String(fx.hpNow === null || fx.hpNow === undefined ? 'full' : Math.round(Number(fx.hpNow) * 10) / 10) : String(fx[a[0]])
    } else if (a[0] === 'sheet') {
      // The stored base sheet (no ttl:* modifier in it): sheet <id> hp|atk|arm <v>.
      var sx = one()
      want = a[3]
      var sv = Number(sx.sheet[a[2]])
      got = String(Math.round(sv * 1000) / 1000)
      ok = Math.abs(sv - Number(a[3])) <= 0.01
    } else if (a[0] === 'tryattack') {
      // Would "attack that" be accepted on the nearest entity with this tag (32 blocks)? ok | refused.
      var tt = null
      p.level.getEntitiesWithin(p.boundingBox.inflate(32)).forEach(e => { if (!tt && e.getTags().contains(String(a[1]))) tt = e })
      if (!tt) throw `no entity tagged ${a[1]} within 32 blocks of ${p.username}`
      var tw = TtlSubOrders.attackRefusal(s, p, tt)
      got = tw ? 'refused' : 'ok'
      if (tw) console.info(`[ttl] subs: attack on ${a[1]} refused: ${tw}`)
    } else if (a[0] === 'fallen' || a[0] === 'injured') got = String(list.filter(x => x.st === a[0]).length)
    else if (a[0] === 'units') got = String(TtlSub.forceOf(s, uuid, it => it.src === 'sub').length) // GD-T3: a pair is one unit
    else if (a[0] === 'riding') {
      var rx = one()
      var re2 = TtlSub.loadedEntity(s, rx)
      want = a[2]
      got = re2 && re2.getVehicle() ? 'yes' : 'no'
    } else if (a[0] === 'paired') {
      var px = one()
      want = a[2]
      got = px.pair ? px.pair.as : 'no'
    }
    else throw 'sub expect: count|used|slots|unsustained|awake|fallen|injured <n> | cp <id> <n> [tol] | entities <id> <n> | st <id> <state> | name <id> <name> | tryrouse <id> <ok|why> | behaviour <id> <0-3> | order <id> follow|hold|guard | attack|armor|hp|maxhp <id> <v> [tol] | until <id> <hours> [tol] | post|squad|stance|loy|lvl|xp|hpnow <id> <v>'
    if (ok === null) ok = got === want
    if (!ok) throw `subs ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `subs ${p.username}: ${a.join(' ')} as expected (${got})`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('sub')
    .executes(own((ctx, p) => TtlSubMenu.open(server(ctx), p) >= 0 ? 1 : 0))
    .then(Commands.literal('list').executes(own((ctx, p) => {
      var s = server(ctx)
      var uuid = TtlSub.uid(p)
      var list = TtlSub.list(s, uuid)
      p.tell(Text.gold(`Roster: ${list.length} (names ${TtlSub.used(s, uuid)}/${TtlSub.slots(s, p)})`))
      list.forEach(x => p.tell(Text.of(`#${x.id} ${x.tname} · ${x.type.replace(/^.*:/, '')} · CP ${TtlSub.cpOf(x)} · ${x.st} · ${x.post}${x.unsustained ? ' · unsustained' : ''}`)))
      return 1
    })))
    .then(Commands.literal('card').then(Commands.argument('id', Arguments.INTEGER.create(event)).executes(own((ctx, p) => TtlSubMenu.card(server(ctx), p, Arguments.INTEGER.getResult(ctx, 'id'))))))
    .then(Commands.literal('rouse').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var r = each(server(ctx), p, words(ctx)[0], id => TtlSub.rouse(server(ctx), p, id, {}))
      if (!r.ok) throw TtlSub.why(r.why)
      return r.ok
    }))))
    .then(Commands.literal('stow').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var r = each(server(ctx), p, words(ctx)[0], id => TtlSub.stow(server(ctx), TtlSub.uid(p), id, {}))
      if (!r.ok) throw TtlSub.why(r.why)
      return r.ok
    }))))
    .then(Commands.literal('release').then(Commands.argument('id', Arguments.INTEGER.create(event)).executes(own((ctx, p) => {
      var x = TtlSub.release(server(ctx), p, Arguments.INTEGER.getResult(ctx, 'id'))
      p.tell(Text.yellow(`${x.tname} leaves your roster.`))
      return 1
    }))))
    .then(Commands.literal('order').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      if (w[0] === 'attack') throw 'Point the command baton at what they should attack.'
      var r = TtlSubOrders.give(server(ctx), p, w[0], w[1] || 'all', {})
      p.tell(Text.gold(`${r.n} ${r.n === 1 ? 'subordinate' : 'subordinates'}: ${r.order}.`))
      return r.n
    }))))
    .then(Commands.literal('squad').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var n = TtlSubOrders.squad(server(ctx), p, w[0] === 'all' ? 'all' : [idOf(server(ctx), p, w[0])], w[1] || 'a')
      p.tell(Text.gold(`${n} in squad ${String(w[1] || 'a').toUpperCase()}.`))
      return n
    }))))
    .then(Commands.literal('stance').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var n = TtlSubOrders.stance(server(ctx), p, w[1] || 'all', w[0])
      p.tell(Text.gold(`${n} ${n === 1 ? 'subordinate takes' : 'subordinates take'} the ${w[0]} stance.`))
      return n
    }))))
    .then(Commands.literal('table').executes(own((ctx, p) => TtlSubOrders.table(server(ctx), p, 'all')))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => TtlSubOrders.table(server(ctx), p, words(ctx)[0])))))
    .then(Commands.literal('pair').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      // GD-T3 (subs/pair.js): /ttl sub pair <rider> <mount>
      var w = words(ctx)
      if (w.length < 2) throw 'Pair a rider and a mount: /ttl sub pair <rider> <mount>.'
      TtlPair.pair(server(ctx), p, idOf(server(ctx), p, w[0]), idOf(server(ctx), p, w[1]))
      return 1
    }))))
    .then(Commands.literal('unpair').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      TtlPair.unpair(server(ctx), p, idOf(server(ctx), p, words(ctx)[0]))
      return 1
    }))))
    .then(Commands.literal('standing').executes(own((ctx, p) => {
      // GD-T13b (subs/standing.js): /ttl sub standing [<id> <city <market>|guild [rank]|clear|menu>]
      TtlStanding.lines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var w = words(ctx)
        var s = server(ctx)
        var list = TtlSub.list(s, TtlSub.uid(p))
        var sid = /^\d+$/.test(w[0]) && !list.some(x => Number(x.id) === Number(w[0])) && list[Number(w[0]) - 1] ? Number(list[Number(w[0]) - 1].id) : idOf(s, p, w[0])
        if (w[1] === 'clear') TtlStanding.clear(s, p, sid)
        else if (w[1] === 'menu' || !w[1]) TtlStanding.menu(s, p, sid)
        else TtlStanding.set(s, p, sid, w[1], w[2] || '')
        return 1
      }))))
    .then(Commands.literal('enlist').executes(own((ctx, p) => {
      var s = server(ctx)
      var e = nearestNamed(s, p, 6, false)
      if (!e) throw 'No monster you named stands within 6 blocks.'
      var r = TtlSub.enlist(s, p, e, '')
      if (!r.ok) throw `It cannot join your roster (${r.why}).`
      return 1
    })))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test)))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
