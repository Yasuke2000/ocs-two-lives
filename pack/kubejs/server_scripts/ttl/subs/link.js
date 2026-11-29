// priority: 55
// Thought Link (GD-T5, world/build/GRAND_DESIGN.md §4 T5; knobs design/data/away.toml [link]). Souei carries word (N6).
//   The Link  a nation HAS the Link while one of its [link] office ids (the Envoy) is filled and counts (TtlOffice.holder).
//             Thought communication in a roster member's ability list is not read: the office alone is enough (§4 T5
//             "(verify)": Tensura's ability list is not reachable from Rhino here).
//   Alerts    a ledger line of an [link] alerts kind for an online member of a nation (world/away.js +lines): with the Link
//             it arrives live anywhere; without it only inside the nation's own claims, else it is stored unread for the
//             report (a soul without a nation keeps every line live: there is no Link to lack).
//   Recall    `/ttl link recall <job>`: an expedition of yours comes back in recall_share of the time it had left, with no
//             result and no pay (subs/expedition.js reads rec.recalled). With the Link anywhere (the roster card's button,
//             subs/menu.js +lines); without it only at a Build Desk of your nation.
//   Limits    the Link never rouses, stows or moves an entity. Raid warning: TtlLink.raidWarning(server, key) seconds for
//             CL4 (Wave 6). Discord pings (G7) are not built here.
// API: TtlLink.has(server, key) · inClaims(server, player, key) · live(server, player, kind) · recall(server, player, ref)
//      · raidWarning(server, key) · lines(server, player)
// Server persistentData: none (the office record and the expedition record hold everything).
const TtlLink = {
  conf() {
    return (TtlData.away && TtlData.away.link) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  isAlert(kind) {
    return (this.conf().alerts || []).map(String).indexOf(String(kind)) >= 0
  },

  // The office that carries the Link for a nation now, or null.
  holder(server, key) {
    if (!key || typeof TtlOffice === 'undefined') return null
    var ids = (this.conf().office || ['envoy']).map(String)
    for (var i = 0; i < ids.length; i++) {
      try {
        var h = TtlOffice.holder(server, key, ids[i])
        if (h && h.counts) return { office: ids[i], name: h.name }
      } catch (e) {
        console.warn(`[ttl] link: office ${ids[i]} unreadable: ${e}`)
      }
    }
    return null
  },

  has(server, key) {
    return !!this.holder(server, key)
  },

  keyOf(server, player) {
    try {
      var n = TtlNations.of(server, player)
      return n ? n.key : ''
    } catch (e) {
      return ''
    }
  },

  inClaims(server, player, key) {
    try {
      var team = TtlNationClaims.teamAt(server, TtlLife.dimensionOf(player), Math.floor(player.getX()), Math.floor(player.getZ()))
      return !!team && String(team) === String(key)
    } catch (e) {
      return false
    }
  },

  // world/away.js +line: may this line reach the online soul now?
  live(server, player, kind) {
    if (!this.isAlert(kind)) return true
    var key = this.keyOf(server, player)
    if (!key) return true
    if (this.has(server, key)) return true
    return this.inClaims(server, player, key)
  },

  raidWarning(server, key) {
    return this.has(server, key) ? this.num(this.conf().raid_warning_seconds, 120) : 0
  },

  // The open job of the soul by "last" or its number.
  jobOf(server, player, ref) {
    var uuid = TtlSub.uid(player)
    var v = TtlExped.read(server)
    var mine = Object.keys(v.jobs).map(n => v.jobs[n]).filter(j => j.owner === uuid)
    var j = String(ref) === 'last' ? mine[mine.length - 1] : v.jobs[String(ref)]
    if (!j || j.owner !== uuid) throw `job: you have no expedition ${ref} on the road (/ttl exped)`
    return { v: v, j: j }
  },

  // Why the soul may not recall now ('' = allowed): the Link anywhere, else a Build Desk of its nation.
  recallRefusal(server, player) {
    var key = this.keyOf(server, player)
    if (key && this.has(server, key)) return ''
    try {
      var at = TtlSettle.deskAt(server, player)
      if (at && at.nat && String(at.nat.key) === String(key)) return ''
    } catch (e) {
      // no desk in reach
    }
    return 'desk: without the Thought Link (an Envoy in office) an expedition is recalled only at a Build Desk of your nation'
  },

  recall(server, player, ref) {
    if (typeof TtlExped === 'undefined') throw 'none: no expeditions'
    var why = this.recallRefusal(server, player)
    if (why) throw why
    var f = this.jobOf(server, player, ref)
    var j = f.j
    if (j.recalled) throw `recalled: ${j.names} are already on their way back`
    var now = Date.now()
    var left = Math.max(0, Number(j.at) + Number(j.dur) - now)
    var back = Math.round(left * Math.max(0, Math.min(1, this.num(this.conf().recall_share, 0.25))))
    j.dur = Math.max(0, now - Number(j.at)) + back
    j.recalled = 1
    TtlExped.write(server, f.v)
    TtlDay.timer(server, j.tid, Number(j.at), j.dur, 'exped', { n: j.n })
    console.info(`[ttl] link: ${player.username} recalled #${j.n} ${j.job} (${j.names}): back in ${Math.round(back / 60000)} min`)
    return { job: j, back: back }
  },

  lines(server, player) {
    var key = this.keyOf(server, player)
    if (!key) return ['Thought Link: you are in no nation (every report line reaches you as it happens).']
    var h = this.holder(server, key)
    return [h ? `Thought Link: held by your ${h.office} ${h.name}. Alerts reach every member anywhere; expeditions are recalled from the roster.`
      : 'Thought Link: none (fill the Envoy office). Alerts reach you only inside your claims, else at your next report; recall only at a Build Desk.']
  }
}

// Players: /ttl link                         who carries your nation's Link
//          /ttl link recall <job|last>       call an expedition back (recall_share of its time left, no result)
// Ops:     /ttl link expect <player> has yes|no | tryrecall <job|last> ok|<reason> | due <job|last> <minutes> [tol]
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
      console.info(`[ttl] link: command refused: ${e}`)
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
      console.info(`[ttl] link: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = s.getPlayerList().getPlayerByName(String(a[0]))
    if (!p) throw `no player ${a[0]} online`
    var want = a[a.length - 1]
    var got
    var ok = null
    if (a[1] === 'has') got = TtlLink.has(s, TtlLink.keyOf(s, p)) ? 'yes' : 'no'
    else if (a[1] === 'tryrecall') {
      try {
        TtlLink.recall(s, p, a[2])
        got = 'ok'
      } catch (e) {
        got = String(e).split(':')[0]
      }
    } else if (a[1] === 'due') {
      var j = TtlLink.jobOf(s, p, a[2]).j
      var mins = (Number(j.at) + Number(j.dur) - Date.now()) / 60000
      want = a[3]
      got = String(Math.round(mins * 10) / 10)
      ok = Math.abs(mins - Number(a[3])) <= (a.length > 4 ? Number(a[4]) : 2)
    } else throw 'link expect <player> has yes|no | tryrecall <job|last> ok|<reason> | due <job|last> <minutes> [tol]'
    if (ok === null) ok = got === want
    if (!ok) throw `link ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `link ${a.join(' ')} as expected`)
    return 1
  }
  event.register(Commands.literal('ttl').then(Commands.literal('link')
    .executes(own((ctx, p) => {
      TtlLink.lines(server(ctx), p).forEach(l => p.tell(Text.aqua(l)))
      return 1
    }))
    .then(Commands.literal('recall').then(Commands.argument('job', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var r = TtlLink.recall(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'job')))
      p.tell(Text.gold(`${r.job.names} turn back: home in ${Math.max(1, Math.round(r.back / 60000))} min, with nothing to show for it.`))
      return 1
    }))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
