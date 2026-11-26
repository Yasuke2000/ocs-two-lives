// priority: 60
// Recognition by the World (SO-P2, SOCIETY_RESEARCH P2; data design/data/nations.toml [recognition]). BEING A REAL COUNTRY
// IS EARNED. A nation is RECOGNISED while it is of rank min_rank or higher and at least factions_needed canon factions
// ([recognition] factions) stand with it: its owner is `band` (Friendly) or better with the faction, or an envoy of the
// nation was received by that faction within envoy_days (SO-M1 envoy missions, nations/envoy.js, and the expedition job
// `envoy`, subs/expedition.js). The owner's reputation lives in the owner's own data, so it is read while the owner is
// online and kept as a snapshot in the nation record (`repSnap`), which offline checks use. Checked by the world_day step
// `recognition` (order 63), after every received envoy and with `/ttl nation recognition`. Gaining it: "The World recognises
// the nation X." (#world-news, every member, a `treaty` ledger line); losing it: "X is no longer recognised by the World.".
// It unlocks the treaty types in [recognition] unlocks (trade, vassal: both nations must be recognised; nations/treaties.js
// +line), the title, and the council seat of SO-P3 (Wave 5: TtlRecognition.recognised).
// API: TtlRecognition.check(server, key, why) -> bool · recognised(server, key) · factionsOf(server, key) · envoyStanding(server,
//      key, faction, why) · treatyGate(server, a, b, type) · snapshot(server, key) · lines(server, key)
// Nation record fields: recognised (ms since, 0 = no), repSnap {at, f: {faction: band rank}}, envoys {faction: until ms},
//   recogFactions [faction].
const TtlRecognition = {
  D: 86400000,

  conf() {
    return (TtlData.nations && TtlData.nations.recognition) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  factions() {
    return (this.conf().factions || []).map(String)
  },

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  recognised(server, key) {
    var rec = TtlNations.all(server)[String(key)]
    return !!(rec && Number(rec.recognised || 0) > 0)
  },

  // The owner's bands with the canon factions, read while the owner is online.
  snapshot(server, key) {
    var all = TtlNations.all(server)
    var rec = all[String(key)]
    if (!rec || !rec.owner) return false
    var p = TtlSub.online(server, rec.owner)
    if (!p) return false
    var f = {}
    this.factions().forEach(id => {
      try {
        f[id] = TtlRep.rank(TtlRep.band(p, id))
      } catch (e) {
        f[id] = 2
      }
    })
    rec.repSnap = { at: Date.now(), f: f }
    TtlNations.save(server, all)
    return true
  },

  factionsOf(server, key) {
    var rec = TtlNations.all(server)[String(key)] || {}
    var need = TtlRep.rank(String(this.conf().band || 'friendly'))
    var snap = (rec.repSnap || {}).f || {}
    var env = rec.envoys || {}
    var now = Date.now()
    return this.factions().filter(f => Number(snap[f] === undefined ? -1 : snap[f]) >= need || Number(env[f] || 0) > now)
  },

  check(server, key, why) {
    key = String(key)
    this.snapshot(server, key)
    var all = TtlNations.all(server)
    var rec = all[key]
    if (!rec) return false
    var rankOk = this.rankIndex(rec.rank || 'hamlet') >= this.rankIndex(this.conf().min_rank || 'village')
    var fs = this.factionsOf(server, key)
    var now = rankOk && fs.length >= this.num(this.conf().factions_needed, 3)
    var was = Number(rec.recognised || 0) > 0
    rec.recogFactions = fs
    if (now !== was) rec.recognised = now ? Date.now() : 0
    TtlNations.save(server, all)
    if (now !== was) {
      var line = now ? String(this.conf().gained || 'The World recognises the nation {nation}.').replace('{nation}', rec.name)
        : String(this.conf().lost || '{nation} is no longer recognised by the World.').replace('{nation}', rec.name)
      console.info(`[ttl] recognition: ${line} (${why || 'check'}: rank ${rec.rank}, factions ${fs.join(', ') || 'none'})`)
      TtlNations.tell(server, key, line)
      if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] recognition: news failed: ${e}`) }
      if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'treaty', { what: line }, { urgent: !now }) } catch (e) { console.error(`[ttl] recognition: ledger line failed: ${e}`) }
    }
    return now
  },

  // A received envoy: the faction stands with the nation for envoy_days.
  envoyStanding(server, key, faction, why) {
    if (this.factions().indexOf(String(faction)) < 0) return false
    var all = TtlNations.all(server)
    var rec = all[String(key)]
    if (!rec) return false
    rec.envoys = rec.envoys && typeof rec.envoys === 'object' ? rec.envoys : {}
    rec.envoys[String(faction)] = Date.now() + this.num(this.conf().envoy_days, 30) * this.D
    TtlNations.save(server, all)
    console.info(`[ttl] recognition: ${rec.name} has the standing of ${faction} (${why || 'envoy'})`)
    this.check(server, key, `envoy ${faction}`)
    return true
  },

  daily(server) {
    var self = this
    Object.keys(TtlNations.all(server)).forEach(k => {
      try {
        self.check(server, k, 'world_day')
      } catch (e) {
        console.error(`[ttl] recognition: check of ${k} failed: ${e}`)
      }
    })
  },

  // nations/treaties.js +line: a treaty type of [recognition] unlocks needs both nations recognised.
  treatyGate(server, a, b, type) {
    if ((this.conf().unlocks || []).map(String).indexOf(String(type)) < 0) return
    var all = TtlNations.all(server)
    var bad = [a, b].filter(k => !this.recognised(server, k))
    if (bad.length) throw `A ${type} treaty needs two nations recognised by the World (${bad.map(k => (all[k] || {}).name || k).join(', ')} ${bad.length === 1 ? 'is' : 'are'} not).`
  },

  lines(server, key) {
    var rec = TtlNations.all(server)[String(key)] || {}
    var fs = this.factionsOf(server, key)
    var need = this.num(this.conf().factions_needed, 3)
    return [Number(rec.recognised || 0) > 0 ? `  ${String(this.conf().title || 'Recognised by the World')} (${fs.map(f => TtlRep.title(f)).join(', ')})`
      : `  not yet recognised by the World: ${fs.length} of ${need} canon factions stand with it${fs.length ? ` (${fs.map(f => TtlRep.title(f)).join(', ')})` : ''}, rank ${String(this.conf().min_rank || 'village')} or higher`]
  }
}

TtlDay.step(63, 'recognition', (server, day) => TtlRecognition.daily(server))

// Players: /ttl nation envoy                      your nation's envoy and favoured trade
//          /ttl nation envoy send <court> · present
//          /ttl nation recognition                your nation's standing with the World (and a check now)
// Ops:     /ttl nation envoy test <player> reset (the nation's envoy, cooldowns and pending reputation)
//          /ttl nation envoy expect <player> open yes|no | standing <faction> yes|no | favoured <market> yes|no | last ok|failed
//          /ttl nation recognition expect <player> yes|no | factions <n>
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] envoy: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] envoy: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var natOf = (s, p) => {
    var n = TtlNations.of(s, p)
    if (!n) throw `${p.username} is in no nation`
    return n
  }

  var envoyTest = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var n = natOf(s, p)
    if (a[0] !== 'reset') throw 'nation envoy test <player> reset'
    var v = TtlEnvoy.read(s)
    var o = v.open[n.key]
    if (o) TtlNations.membersOf(n.key).forEach(u => {
      var pl = TtlSub.online(s, String(u))
      if (pl) TtlCmd.run(s, `clear ${pl.username} ${TtlEnvoy.letterPredicate(o)} 64`)
    })
    delete v.open[n.key]
    delete v.last[n.key]
    TtlNations.membersOf(n.key).forEach(u => delete v.pend[String(u)])
    v.log = v.log.filter(x => x.key !== n.key)
    TtlEnvoy.write(s, v)
    var all = TtlNations.all(s)
    delete all[n.key].favoured
    delete all[n.key].envoys
    delete all[n.key].repSnap
    all[n.key].recognised = 0
    TtlNations.save(s, all)
    say(ctx, `envoy ${p.username}: test reset done`)
    return 1
  }

  var envoyExpect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var n = natOf(s, p)
    var want = a[a.length - 1]
    var got
    var v = TtlEnvoy.read(s)
    var rec = TtlNations.all(s)[n.key]
    if (a[0] === 'open') got = v.open[n.key] ? 'yes' : 'no'
    else if (a[0] === 'standing') got = Number((rec.envoys || {})[a[1]] || 0) > Date.now() ? 'yes' : 'no'
    else if (a[0] === 'favoured') got = Number((rec.favoured || {})[a[1]] || 0) > Date.now() ? 'yes' : 'no'
    else if (a[0] === 'last') {
      var mine = v.log.filter(x => x.key === n.key)
      got = mine.length ? (mine[mine.length - 1].ok ? 'ok' : 'failed') : 'none'
    } else throw 'nation envoy expect <player> open yes|no | standing <faction> yes|no | favoured <market> yes|no | last ok|failed'
    if (got !== want) throw `envoy ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `envoy ${p.username}: ${a.join(' ')} as expected`)
    return 1
  }

  var recExpect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var n = natOf(s, p)
    var want = a[a.length - 1]
    var got
    if (a[0] === 'yes' || a[0] === 'no') {
      want = a[0]
      got = TtlRecognition.recognised(s, n.key) ? 'yes' : 'no'
    } else if (a[0] === 'factions') got = String(TtlRecognition.factionsOf(s, n.key).length)
    else throw 'nation recognition expect <player> yes|no | factions <n>'
    if (got !== want) throw `recognition ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `recognition ${p.username}: ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation')
    .then(Commands.literal('envoy')
      .executes(own((ctx, p) => {
        var n = TtlNations.require(server(ctx), p)
        var out = TtlEnvoy.lines(server(ctx), n.key)
        p.tell(Text.of(out.length ? out.join('\n') : `${n.rec.name} has no envoy on the road. Courts: ${TtlEnvoy.courts().map(c => `${c.id} (${c.title})`).join(', ')}.`))
        return 1
      }))
      .then(Commands.literal('send').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        TtlEnvoy.send(server(ctx), p, words(ctx)[0])
        return 1
      }))))
      .then(Commands.literal('present').executes(own((ctx, p) => {
        TtlEnvoy.present(server(ctx), p)
        return 1
      })))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
        .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(envoyTest)))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
        .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(envoyExpect))))))
    .then(Commands.literal('recognition')
      .executes(own((ctx, p) => {
        var n = TtlNations.require(server(ctx), p)
        TtlRecognition.check(server(ctx), n.key, 'command')
        TtlRecognition.lines(server(ctx), n.key).forEach(l => p.tell(Text.of(l.trim())))
        return 1
      }))
      .then(Commands.literal('check').requires(ops).executes(logged(ctx => {
        TtlRecognition.daily(server(ctx))
        say(ctx, 'recognition: every nation checked')
        return 1
      })))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
        .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(recExpect))))))))
})
