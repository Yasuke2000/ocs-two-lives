// priority: 51
// The World's Notice (GD-T7b, world/build/GRAND_DESIGN.md §4 T7 "The world reacts", §5.1 "the bridge from Might to T12", §6
// G11; knobs design/data/battle.toml [might.notice]). Gazel has Rimuru followed; Milim comes once the Orc Disaster has fallen.
//   Class    battle/might.js (+line) calls TtlWorldNotice.onClass after its refresh when a nation's Might class changed: a
//            #world-news line with the class only (G11: never the number; news_up / news_down) and a `threat` ledger line for
//            every member. GD-T12a's TtlNotice.touch keeps the Notice score in step (might.js calls it too).
//   Calamity the Church's band shift, the tariff step and the observer are the WARY column of GD-T12a's rule table (§5.1:
//            church_mood -1 from tier 4, which a Calamity class reaches on its own: 65 points). This file adds the CHALLENGERS:
//            on a change to the top class, and then every challenge_days while the nation stays there (the `notice_t7` step of
//            world_day, order 63, after `might` 62), a challenge is REGISTERED (r.chal; also queued in TtlNotice's reaction
//            queue as kind `challenge`, watcher guild, for GD-T12b). The poll fights it once a member who is not a test bot is
//            online and the capital (else the first settlement) keeps a garrison: CL4's TtlDefence.start with challenge_force
//            (an Easy NPC party: by the numbers, settle/defence.js), kind `challenge` (injuries only: no infra, no happiness).
//            Held: win_renown to the owner, at most win_renown_week a week. Nobody could meet it within challenge_lapse_days: it
//            lapses.
// API: TtlWorldNotice.onClass(server, key, from, to) · register(server, key, why) · run(server, key, opts) · daily(server) ·
//      poll(server) · of(server, key)
// Server persistentData `ttl.worldnotice` (JSON {"<key>": {chal: {id, at, state (queued|open|done|lapsed), why, raid, ev, held},
//   hist: [chal] (10), wk: {week, n} (challenge renown this week), cls (the class last announced)}, bots (test hook)}),
//   `ttl.worldnotice.loop`.
const TtlWorldNotice = {
  KEY: 'ttl.worldnotice',
  LOOP: 'ttl.worldnotice.loop',
  D: 86400000,

  conf() {
    return (((TtlData.battle || {}).might) || {}).notice || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  load(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] worldnotice: records unreadable, starting over: ${e}`)
      return {}
    }
  },

  save(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  rec(v, key) {
    var r = v[String(key)]
    if (!r || typeof r !== 'object') r = v[String(key)] = {}
    if (!Array.isArray(r.hist)) r.hist = []
    return r
  },

  of(server, key) {
    return this.load(server)[String(key)] || null
  },

  classes() {
    var m = (TtlData.battle || {}).might || {}
    return (m.classes || []).map(c => String(c[1])).concat([String(m.class_top || 'Calamity')])
  },

  top() {
    var c = this.classes()
    return c[c.length - 1]
  },

  name(server, key) {
    return TtlNations.nameOfKey(server, key)
  },

  // ---- the class line ---------------------------------------------------------------------------------------------------

  onClass(server, key, from, to) {
    var list = this.classes()
    var up = list.indexOf(String(to)) > list.indexOf(String(from))
    var c = this.conf()
    var name = this.name(server, key)
    var line = String(up ? (c.news_up || '{nation} is now rated {class}.') : (c.news_down || '{nation} is no longer rated {old}: {class} now.'))
      .replace(/\{nation\}/g, name).replace(/\{class\}/g, String(to)).replace(/\{old\}/g, String(from))
    console.info(`[ttl] worldnotice: ${name} ${from} -> ${to}: ${line}`)
    try {
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', line)
    } catch (e) {
      console.warn(`[ttl] worldnotice: news failed: ${e}`)
    }
    try {
      if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, key, 'threat', { place: name, what: `the world now rates ${name} ${to} (was ${from})` }, { urgent: String(to) === this.top(), key: `might:${key}` })
    } catch (e) {
      console.error(`[ttl] worldnotice: ledger line failed: ${e}`)
    }
    var v = this.load(server)
    this.rec(v, key).cls = String(to)
    this.save(server, v)
    if (String(to) === this.top()) this.register(server, key, 'rated ' + to)
  },

  // ---- challengers ------------------------------------------------------------------------------------------------------

  register(server, key, why) {
    var v = this.load(server)
    var r = this.rec(v, key)
    if (r.chal && (r.chal.state === 'queued' || r.chal.state === 'open')) return r.chal
    var ev = ''
    try {
      if (typeof TtlNotice !== 'undefined') ev = String(TtlNotice.queue(server, key, { w: 'guild', kind: 'challenge', due: Date.now() }).id)
    } catch (e) {
      console.warn(`[ttl] worldnotice: notice queue unread: ${e}`)
    }
    if (r.chal) r.hist = r.hist.concat([r.chal]).slice(-10)
    r.chal = { id: `${String(key).substring(0, 8)}-${Date.now()}`, at: Date.now(), state: 'queued', why: String(why || ''), raid: 0, ev: ev, held: null }
    this.save(server, v)
    console.info(`[ttl] worldnotice: a challenger party is registered against ${this.name(server, key)} (${why})`)
    try {
      TtlNations.tell(server, key, `Word travels: a party of rogue adventurers means to test ${this.name(server, key)}'s garrison.`)
    } catch (e) {
      // nobody online
    }
    return r.chal
  },

  setState(server, key, state, extra) {
    var v = this.load(server)
    var r = this.rec(v, key)
    if (!r.chal) return
    r.chal.state = state
    Object.keys(extra || {}).forEach(k => { r.chal[k] = extra[k] })
    this.save(server, v)
    // The Notice queue entry follows (GD-T12b reads it).
    try {
      if (typeof TtlNotice !== 'undefined' && r.chal.ev) {
        var all = TtlNotice.read(server)
        var nr = all[String(key)]
        if (nr && Array.isArray(nr.ev)) {
          nr.ev.forEach(e => { if (String(e.id) === String(r.chal.ev)) e.state = state })
          TtlNotice.save(server, all)
        }
      }
    } catch (e) {
      console.warn(`[ttl] worldnotice: notice queue not updated: ${e}`)
    }
  },

  // The settlement the challengers come to: the capital, else the first.
  target(server, key) {
    var list = TtlSettle.of(server, key)
    var cap = list.filter(s => s.capital)[0]
    return cap || list[0] || null
  },

  manned(server, key) {
    var v = this.load(server)
    if (typeof TtlDefence !== 'undefined') return TtlDefence.manned(server, key, v.bots ? { bots: true } : null)
    return TtlNations.membersOf(key).some(u => !!TtlSub.online(server, String(u)))
  },

  // Fights a queued challenge now when it can be met. Returns the TtlDefence.start result or a refusal.
  run(server, key, opts) {
    opts = opts || {}
    var r = this.of(server, key)
    if (!r || !r.chal || r.chal.state !== 'queued') return { ok: false, why: 'none', text: 'No challenge waits.' }
    if (typeof TtlDefence === 'undefined') return { ok: false, why: 'defence', text: 'No settlement defence.' }
    var s = this.target(server, key)
    if (!s) return { ok: false, why: 'settlement', text: 'No settlement to challenge.' }
    if (!opts.anyone && !this.manned(server, key)) return { ok: false, why: 'nobody', text: 'No member online.' }
    var res = TtlDefence.start(server, key, s.n, { force: String(this.conf().challenge_force || 'rogue_party'), kind: 'challenge', ev: r.chal.id, auto: !!opts.auto })
    if (!res.ok) return res
    // The fight may already be over (fought by the numbers): only mark it open when the listener has not settled it.
    var now = this.of(server, key)
    if (now && now.chal && now.chal.state === 'queued') this.setState(server, key, 'open', { raid: res.id })
    return res
  },

  // TtlDefence listener: a challenge fight is over.
  done(server, raid, held, fought) {
    if (raid.kind !== 'challenge') return
    var r = this.of(server, raid.key)
    if (!r || !r.chal || String(r.chal.id) !== String(raid.ev)) return
    if (!fought) {
      this.setState(server, raid.key, 'queued', { raid: 0 })
      return
    }
    this.setState(server, raid.key, 'done', { raid: raid.id, held: !!held })
    console.info(`[ttl] worldnotice: the challengers against ${this.name(server, raid.key)} ${held ? 'were beaten' : 'won'}`)
    if (!held) return
    var c = this.conf()
    var v = this.load(server)
    var rr = this.rec(v, raid.key)
    var wk = TtlEcon.weekKey()
    if (!rr.wk || rr.wk.week !== wk) rr.wk = { week: wk, n: 0 }
    var give = Math.min(this.num(c.win_renown, 1), Math.max(0, this.num(c.win_renown_week, 2) - Number(rr.wk.n || 0)))
    if (give <= 0) {
      this.save(server, v)
      return
    }
    var rec = TtlNations.all(server)[raid.key]
    var owner = rec && rec.owner ? TtlSub.online(server, String(rec.owner)) : null
    if (owner && typeof TtlRep !== 'undefined') {
      rr.wk.n = Number(rr.wk.n || 0) + give
      this.save(server, v)
      TtlRep.addRenown(server, owner, give, 'challengers beaten')
    } else this.save(server, v)
  },

  // The step after `might`: a Calamity nation without a challenge in challenge_days gets one; a queued one too old lapses.
  daily(server) {
    var top = this.top()
    var nations = TtlNations.all(server)
    var v = this.load(server)
    var now = Date.now()
    var self = this
    var c = this.conf()
    Object.keys(v).forEach(k => { if (k !== 'bots' && !nations[k]) delete v[k] })
    this.save(server, v)
    Object.keys(nations).forEach(key => {
      try {
        var last = TtlMight.last(server, key)
        var r = self.of(server, key) || {}
        if (r.chal && r.chal.state === 'queued' && now - Number(r.chal.at) >= self.num(c.challenge_lapse_days, 7) * self.D) self.setState(server, key, 'lapsed')
        if (!last || String(last.cls) !== top) return
        r = self.of(server, key) || {}
        if (!r.chal || (r.chal.state !== 'queued' && r.chal.state !== 'open' && now - Number(r.chal.at) >= self.num(c.challenge_days, 7) * self.D)) self.register(server, key, 'the weekly challenge')
      } catch (e) {
        console.error(`[ttl] worldnotice: the day of ${key} failed: ${e}`)
      }
    })
  },

  poll(server) {
    var v = this.load(server)
    var self = this
    Object.keys(v).forEach(key => {
      if (key === 'bots') return
      var r = v[key]
      if (!r || !r.chal || r.chal.state !== 'queued') return
      try {
        self.run(server, key, {})
      } catch (e) {
        console.error(`[ttl] worldnotice: challenge against ${key} failed: ${e}`)
      }
    })
  }
}

TtlDay.step(63, 'notice_t7', (server, day) => TtlWorldNotice.daily(server))
if (typeof TtlDefence !== 'undefined') TtlDefence.listen((server, raid, held, fought) => TtlWorldNotice.done(server, raid, held, fought))

// The challenge poll starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlWorldNotice.started = false
ServerEvents.tick(event => {
  if (TtlWorldNotice.started) return
  TtlWorldNotice.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlWorldNotice.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlWorldNotice.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(200, () => {
    if (!alive()) return
    try {
      if (!server.persistentData.getBoolean('ttl.worldnotice.hold')) TtlWorldNotice.poll(server)
    } catch (e) {
      console.error(`[ttl] worldnotice: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

// Ops: /ttl might notice test refresh                    the might refresh now (the class-change line if a class changed)
//      /ttl might notice test <nation> challenge         register a challenge now · run: fight it now (anyone online counts)
//      /ttl might notice test hold on|off | bots on|off | wipe
//      /ttl might notice expect <nation> challenge queued|open|done|lapsed|none · held yes|no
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
      console.info(`[ttl] worldnotice: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var nationOf = (s, name) => {
    var n = TtlNations.byName(s, name)
    if (!n) throw `no nation ${name}`
    return n
  }
  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'refresh') TtlMight.refresh(s)
    else if (a[0] === 'hold') s.persistentData.putBoolean('ttl.worldnotice.hold', a[1] === 'on')
    else if (a[0] === 'bots') {
      var v = TtlWorldNotice.load(s)
      v.bots = a[1] === 'on'
      TtlWorldNotice.save(s, v)
    } else if (a[0] === 'wipe') {
      s.persistentData.putString(TtlWorldNotice.KEY, '')
      s.persistentData.putBoolean('ttl.worldnotice.hold', false)
    } else {
      var n = nationOf(s, a[0])
      if (a[1] === 'challenge') TtlWorldNotice.register(s, n.key, 'test')
      else if (a[1] === 'run') {
        var r = TtlWorldNotice.run(s, n.key, { anyone: true })
        if (!r.ok) throw `challenge refused: ${r.why} (${r.text})`
      } else throw 'might notice test refresh | hold on|off | bots on|off | wipe | <nation> challenge|run'
    }
    say(ctx, `worldnotice: test ${a.join(' ')} done`)
    return 1
  }
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var n = nationOf(s, a[0])
    var r = TtlWorldNotice.of(s, n.key)
    var want = a[a.length - 1]
    var got
    if (a[1] === 'challenge') got = r && r.chal ? String(r.chal.state) : 'none'
    else if (a[1] === 'held') got = r && r.chal && r.chal.held ? 'yes' : 'no'
    else if (a[1] === 'queued') {
      var nr = typeof TtlNotice !== 'undefined' ? TtlNotice.view(s, n.key) : null
      got = String(nr && Array.isArray(nr.ev) ? nr.ev.filter(e => e.kind === 'challenge').length : 0)
    } else throw 'might notice expect <nation> challenge <state>|none | held yes|no | queued <n>'
    if (got !== want) throw `worldnotice ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `worldnotice ${a.join(' ')} as expected`)
    return 1
  }
  event.register(Commands.literal('ttl').then(Commands.literal('might').then(Commands.literal('notice')
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
