// priority: 57
// The Walpurgis council (SO-P3, SOCIETY_RESEARCH P3, ECONOMY_POLITICS_DESIGN §5.6 "Council trade sanctions", §9 #13; data
// design/data/world.toml [council] [council.motion.*] [[council.law]]). A TABLE WHERE WORDS START WARS.
//   Session  Once a month: the first `council` step of world_day (order [council] step_order) in a new UTC month opens one
//            (ops: `/ttl council open [nodraw]`). SEATS are fixed when it opens: the owners of nations recognised by the
//            World (TtlRecognition.recognised, SO-P2) + the holders of a Legendary unique (TtlRegistry.legendaryHolders, the
//            Ten) when legendary_seats. Solo souls have no seat. A month with fewer than min_seats seats holds no session.
//   Motions  For session_days a seat may table per_seat motion(s), at most max_motions a session: `/ttl council propose
//            <type> [target]` with type trade_sanction <nation> · sanction <nation> · pardon <nation> (an oathbreaker) ·
//            world_law <law id> · recognise_claim (a disabled knob until thrones exist). draw_law tables one drawn world law
//            when the session opens; TtlCouncil.table(server, spec) lets later packages table motions (the Notice ledger's
//            automatic sanction, Wave 5c/6).
//   Votes    `/ttl council vote <n> yes|no|abstain`: one vote per seat, final; vote_hours to vote. The motion closes on its
//            own TtlDay timer (kind `council`, id `council.<n>`, so `ttl day timer finish council.<n>` closes it now and a
//            restart keeps it). It passes when at least quorum x seats voted and yes / (yes + no) > majority. The result is
//            applied at once (effects with an `until`, a pardon clears TtlTreaty's oathbreaker mark), posted to #world-news
//            with the tally and noted in the away ledger of every seat (kind `council`) and of the target's members.
// API: TtlCouncil.effect(server, nationKey, knob, dflt) -> dflt x the factors of the effects that hold on the nation (a
//      trade_sanction: 'tariff' 1.5; a sanction: 'upkeep' 1.25) x the numeric `knob` of every world law in force (open_roads:
//      'tariff' 0.5); dflt when nothing applies · lawEffect(server, knob, dflt) -> the knob of the first world law in force
//      that carries it (walpurgis_truce: 'no_war' true; nations/war.js +line) · laws(server) -> [{id, title, until}] ·
//      seats(server) -> the open session's seats · open(server, why, opts) · table(server, spec) · propose(server, player,
//      type, target) · vote(server, player, n, choice) · close(server, n, why) · listen(fn(server, ev)) with ev = {type:
//      'opened', session} | {type: 'tabled', motion} | {type: 'closed', motion, passed} (the Notice ledger reads sanction
//      and summons through it later).
// Server persistentData `ttl.council` (JSON {seq, sseq, month, session: {n, opened, closes, seats: [{u, name, key, why}],
//   tabled: {u: n}} | null, motions: [{n, type, target, law, by, byName, s, at, closes, votes: {u: choice}, state
//   (open|passed|failed), tally: {yes, no, abstain, seats}}], effects: [{t, key, v, until, n}], laws: [{id, until, n}]}).
// Closed motions keep the last 30.
const TtlCouncil = {
  KEY: 'ttl.council',
  TIMER: 'council',
  TESTSEATS: 'ttl.council.testseats',
  D: 86400000,
  H: 3600000,
  listeners: [],

  conf() {
    return (TtlData.world && TtlData.world.council) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  motionDef(type) {
    return (this.conf().motion || {})[String(type)] || null
  },

  lawDef(id) {
    var out = null
    ;(this.conf().law || []).forEach(l => { if (String(l.id) === String(id)) out = l })
    return out
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] council: ledger unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['motions', 'effects', 'laws'].forEach(k => { if (!Array.isArray(v[k])) v[k] = [] })
    v.seq = Number(v.seq || 0)
    v.sseq = Number(v.sseq || 0)
    if (!v.session || typeof v.session !== 'object') v.session = null
    return v
  },

  write(server, v) {
    var now = Date.now()
    v.effects = v.effects.filter(e => Number(e.until) > now)
    v.laws = v.laws.filter(l => Number(l.until) > now)
    var closed = v.motions.filter(m => m.state !== 'open')
    if (closed.length > 30) {
      var drop = closed.slice(0, closed.length - 30)
      v.motions = v.motions.filter(m => drop.indexOf(m) < 0)
    }
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  listen(fn) {
    if (typeof fn === 'function') this.listeners.push(fn)
  },

  emit(server, ev) {
    this.listeners.forEach(fn => {
      try {
        fn(server, ev)
      } catch (e) {
        console.error(`[ttl] council: listener failed: ${e}`)
      }
    })
  },

  fill(tpl, vars) {
    var s = String(tpl || '')
    Object.keys(vars).forEach(k => { s = s.split(`{${k}}`).join(String(vars[k])) })
    return s
  },

  news(server, text) {
    try {
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', text)
    } catch (e) {
      console.warn(`[ttl] council: news failed: ${e}`)
    }
  },

  low(u) {
    return String(u || '').toLowerCase()
  },

  // ---- effects (other packages read these) ---------------------------------------------------------------------------

  effect(server, key, knob, dflt) {
    var v = this.read(server)
    var now = Date.now()
    var m = 1
    var hit = false
    v.effects.forEach(e => {
      if (e.t === String(knob) && e.key === String(key) && Number(e.until) > now) {
        m *= Number(e.v)
        hit = true
      }
    })
    var self = this
    v.laws.forEach(l => {
      var d = self.lawDef(l.id)
      if (d && Number(l.until) > now && typeof d[knob] === 'number') {
        m *= Number(d[knob])
        hit = true
      }
    })
    return hit ? Number(dflt) * m : dflt
  },

  lawEffect(server, knob, dflt) {
    var now = Date.now()
    var out = dflt
    var found = false
    var self = this
    this.read(server).laws.forEach(l => {
      var d = self.lawDef(l.id)
      if (!found && d && Number(l.until) > now && d[knob] !== undefined) {
        out = d[knob]
        found = true
      }
    })
    return out
  },

  laws(server) {
    var self = this
    return this.read(server).laws.map(l => ({ id: l.id, title: String((self.lawDef(l.id) || {}).title || l.id), until: Number(l.until) }))
  },

  // ---- seats ---------------------------------------------------------------------------------------------------------

  // The seats the council would have now: [{u, name, key, why}].
  seatsNow(server) {
    var out = []
    var seen = {}
    var self = this
    var all = TtlNations.all(server)
    Object.keys(all).forEach(k => {
      var rec = all[k]
      if (!rec || !rec.owner) return
      if (typeof TtlRecognition === 'undefined' || !TtlRecognition.recognised(server, k)) return
      var u = self.low(rec.owner)
      if (seen[u]) return
      seen[u] = true
      out.push({ u: u, name: TtlNations.nameOfId(server, String(rec.owner)), key: k, why: 'nation' })
    })
    // Test hook (`ttl council test seats nations`): only the nations' seats, whatever Legendary records the server holds.
    if (this.conf().legendary_seats !== false && typeof TtlRegistry !== 'undefined' && !server.persistentData.getBoolean(this.TESTSEATS)) {
      try {
        TtlRegistry.legendaryHolders(server).forEach(id => {
          var u = self.low(id)
          if (seen[u]) return
          seen[u] = true
          out.push({ u: u, name: TtlNations.nameOfId(server, String(id)), key: '', why: 'legendary' })
        })
      } catch (e) {
        console.warn(`[ttl] council: Legendary holders unreadable: ${e}`)
      }
    }
    return out
  },

  seats(server) {
    var s = this.read(server).session
    return s ? s.seats : []
  },

  seatOf(session, player) {
    if (!session) return null
    var u = this.low(TtlLife.uuid(player))
    var out = null
    session.seats.forEach(x => { if (x.u === u) out = x })
    return out
  },

  // ---- sessions ------------------------------------------------------------------------------------------------------

  monthKey(ms) {
    var d = new Date(ms)
    return `${d.getUTCFullYear()}-${d.getUTCMonth() + 1}`
  },

  sessionOpen(v) {
    return !!(v.session && Number(v.session.closes) > Date.now())
  },

  open(server, why, opts) {
    opts = opts || {}
    var c = this.conf()
    var v = this.read(server)
    var seats = this.seatsNow(server)
    v.month = this.monthKey(Date.now())
    if (seats.length < this.num(c.min_seats, 2)) {
      this.write(server, v)
      console.info(`[ttl] council: no session this month (${why}): ${seats.length} seat${seats.length === 1 ? '' : 's'}, ${this.num(c.min_seats, 2)} needed`)
      return null
    }
    v.sseq += 1
    var now = Date.now()
    var days = this.num(c.session_days, 3)
    v.session = { n: v.sseq, opened: now, closes: now + days * this.D, seats: seats, tabled: {} }
    this.write(server, v)
    console.info(`[ttl] council: session #${v.sseq} opens (${why}): ${seats.map(x => `${x.name} (${x.why})`).join(', ')}`)
    this.news(server, this.fill(c.news_open, { seats: seats.length, days: days }))
    var self = this
    seats.forEach(x => {
      var p = TtlNations.onlinePlayer(server, x.u)
      if (p) p.tell(Text.gold(`The Walpurgis council sits and you hold a seat. Table a motion (/ttl council propose) or vote (/ttl council).`))
    })
    this.emit(server, { type: 'opened', session: v.session })
    if (c.draw_law !== false && !opts.nodraw) {
      var active = v.laws.map(l => l.id)
      var pool = (c.law || []).filter(l => l.drawn && active.indexOf(String(l.id)) < 0)
      if (pool.length) {
        var law = pool[Math.floor(Math.random() * pool.length)]
        try {
          self.table(server, { type: 'world_law', target: String(law.id), by: 'council' })
        } catch (e) {
          console.warn(`[ttl] council: drawn law ${law.id} not tabled: ${e}`)
        }
      }
    }
    return this.read(server).session
  },

  // The world_day step: the first run in a new month opens the month's session.
  daily(server) {
    if (this.conf().month_step === false) return
    var v = this.read(server)
    if (v.month === this.monthKey(Date.now())) return
    this.open(server, 'world_day', {})
  },

  // ---- motions -------------------------------------------------------------------------------------------------------

  what(server, m) {
    var d = this.motionDef(m.type) || {}
    var all = TtlNations.all(server)
    var law = m.law ? this.lawDef(m.law) : null
    return this.fill(d.what || m.type, {
      nation: m.target && all[m.target] ? all[m.target].name : String(m.targetName || m.target || ''),
      days: law ? this.num(law.days, 14) : this.num(d.days, 14),
      law: law ? String(law.title || law.id) : String(m.law || '')
    })
  },

  // Checks a motion's type and target: {type, target (nation key), law, targetName}. Throws a refusal.
  resolve(server, type, target) {
    type = String(type || '')
    var d = this.motionDef(type)
    if (!d) throw `type: a motion is one of ${Object.keys(this.conf().motion || {}).join(', ')}`
    if (d.enabled === false) throw `disabled: ${d.refused || `${type} motions are not possible yet`}`
    var out = { type: type, target: '', law: '', targetName: '' }
    if (d.target === 'nation') {
      if (!target) throw `target: ${type} names a nation`
      var n = TtlNations.byName(server, String(target))
      if (!n) throw `target: no nation ${target}`
      out.target = n.key
      out.targetName = String(n.rec.name)
      if (type === 'pardon' && !(typeof TtlTreaty !== 'undefined' && TtlTreaty.oathbreaker(server, n.key))) throw `target: ${n.rec.name} is no oathbreaker`
    } else if (d.target === 'law') {
      var law = this.lawDef(target)
      if (!law) throw `target: no world law ${target} (${(this.conf().law || []).map(l => l.id).join(', ')})`
      if (this.read(server).laws.some(l => l.id === String(law.id))) throw `target: ${law.title} is already in force`
      out.law = String(law.id)
    }
    return out
  },

  // Puts a motion on the table of the open session. spec = {type, target, by ('council' or a uuid), byName}. Returns it.
  table(server, spec) {
    var c = this.conf()
    var v = this.read(server)
    if (!this.sessionOpen(v)) throw 'session: the council is not in session'
    var r = this.resolve(server, spec.type, spec.target)
    var open = v.motions.filter(m => m.s === v.session.n)
    if (open.length >= this.num(c.max_motions, 3)) throw `full: the table holds ${this.num(c.max_motions, 3)} motions this session`
    if (v.motions.some(m => m.state === 'open' && m.type === r.type && m.target === r.target && m.law === r.law)) throw 'duplicate: that motion is already on the table'
    v.seq += 1
    var now = Date.now()
    var hours = this.num(c.vote_hours, 48)
    var m = { n: v.seq, type: r.type, target: r.target, targetName: r.targetName, law: r.law, by: String(spec.by || 'council'), byName: String(spec.byName || 'the council'), s: v.session.n, at: now, closes: now + hours * this.H, votes: {}, state: 'open' }
    v.motions.push(m)
    if (m.by !== 'council') v.session.tabled[m.by] = Number(v.session.tabled[m.by] || 0) + 1
    this.write(server, v)
    TtlDay.timer(server, `council.${m.n}`, now, hours * this.H, this.TIMER, { n: m.n })
    var what = this.what(server, m)
    console.info(`[ttl] council: motion #${m.n} tabled by ${m.byName}: ${what}`)
    this.news(server, this.fill(c.news_motion, { n: m.n, what: what, hours: hours }))
    var self = this
    v.session.seats.forEach(x => {
      var p = TtlNations.onlinePlayer(server, x.u)
      if (p) p.tell(Text.gold(`Motion #${m.n}: ${what}. Vote: /ttl council vote ${m.n} yes|no|abstain`))
    })
    this.emit(server, { type: 'tabled', motion: m })
    return m
  },

  propose(server, player, type, target) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: the council seats souls in their second life'
    var v = this.read(server)
    if (!this.sessionOpen(v)) throw 'session: the council is not in session (it sits once a month)'
    var seat = this.seatOf(v.session, player)
    if (!seat) throw 'seat: you hold no seat at the Walpurgis (owners of recognised nations and the Ten)'
    var per = this.num(this.conf().per_seat, 1)
    if (Number(v.session.tabled[seat.u] || 0) >= per) throw `tabled: a seat tables ${per} motion${per === 1 ? '' : 's'} a session`
    return this.table(server, { type: type, target: target, by: seat.u, byName: String(player.username) })
  },

  motion(v, ref) {
    if (String(ref) === 'last') return v.motions.length ? v.motions[v.motions.length - 1] : null
    var out = null
    v.motions.forEach(m => { if (String(m.n) === String(ref)) out = m })
    return out
  },

  vote(server, player, ref, choice) {
    choice = String(choice || '').toLowerCase()
    if (['yes', 'no', 'abstain'].indexOf(choice) < 0) throw 'choice: vote yes, no or abstain'
    if (TtlLife.phase(player) !== 'life2') throw 'life2: the council seats souls in their second life'
    var v = this.read(server)
    var m = this.motion(v, ref)
    if (!m) throw `motion: no motion #${ref}`
    if (m.state !== 'open') throw `closed: motion #${m.n} is closed (${m.state})`
    var session = null
    if (v.session && v.session.n === m.s) session = v.session
    var seat = this.seatOf(session, player)
    if (!seat) throw 'seat: you hold no seat on this motion'
    if (m.votes[seat.u]) throw `voted: your seat voted ${m.votes[seat.u]} on motion #${m.n}`
    m.votes[seat.u] = choice
    this.write(server, v)
    console.info(`[ttl] council: ${player.username} votes ${choice} on motion #${m.n}`)
    return m
  },

  tally(m, seats) {
    var t = { yes: 0, no: 0, abstain: 0, seats: seats }
    Object.keys(m.votes).forEach(u => { t[m.votes[u]] = Number(t[m.votes[u]] || 0) + 1 })
    return t
  },

  // Closes a motion (its timer or ops): tally, apply, post. Returns the motion.
  close(server, ref, why) {
    var c = this.conf()
    var v = this.read(server)
    var m = this.motion(v, ref)
    if (!m || m.state !== 'open') return m
    var seats = v.session && v.session.n === m.s ? v.session.seats : []
    var t = this.tally(m, seats.length)
    var cast = t.yes + t.no + t.abstain
    var need = Math.ceil(this.num(c.quorum, 0.5) * seats.length)
    var reason = ''
    if (cast < need || cast === 0) reason = `, no quorum (${cast} of ${need})`
    var passed = !reason && t.yes > 0 && t.yes / (t.yes + t.no) > this.num(c.majority, 0.5)
    m.state = passed ? 'passed' : 'failed'
    m.tally = t
    m.closed = Date.now()
    var d = this.motionDef(m.type) || {}
    var now = Date.now()
    if (passed) {
      if (m.type === 'trade_sanction' || m.type === 'sanction') {
        var knob = m.type === 'trade_sanction' ? 'tariff' : 'upkeep'
        var dflt = knob === 'tariff' ? 1.5 : 1.25
        v.effects = v.effects.filter(e => !(e.t === knob && e.key === m.target))
        v.effects.push({ t: knob, key: m.target, v: this.num(d[knob], dflt), until: now + this.num(d.days, 14) * this.D, n: m.n })
      } else if (m.type === 'world_law') {
        var law = this.lawDef(m.law)
        v.laws = v.laws.filter(l => l.id !== m.law)
        if (law) v.laws.push({ id: m.law, until: now + this.num(law.days, 14) * this.D, n: m.n })
      }
    }
    this.write(server, v)
    TtlDay.cancel(server, `council.${m.n}`)
    if (passed && m.type === 'pardon' && typeof TtlTreaty !== 'undefined') {
      try {
        var tv = TtlTreaty.read(server)
        delete tv.oath[String(m.target)]
        TtlTreaty.write(server, tv)
      } catch (e) {
        console.error(`[ttl] council: pardon of ${m.target} failed: ${e}`)
      }
    }
    var what = this.what(server, m)
    var vars = { n: m.n, what: what, yes: t.yes, no: t.no, abstain: t.abstain, why: reason }
    console.info(`[ttl] council: motion #${m.n} ${m.state} (${why}): ${what} (${t.yes}/${t.no}/${t.abstain} of ${t.seats} seats)`)
    this.news(server, this.fill(passed ? c.news_passed : c.news_failed, vars))
    var line = `motion #${m.n} ${passed ? 'passed' : 'rejected'}: ${what} (${t.yes} for, ${t.no} against)`
    if (typeof TtlAway !== 'undefined') {
      var noted = {}
      seats.forEach(x => {
        noted[x.u] = true
        try {
          TtlAway.note(server, x.u, 'council', { what: line })
        } catch (e) {
          console.warn(`[ttl] council: away note failed: ${e}`)
        }
      })
      if (m.target) {
        try {
          TtlNations.membersOf(m.target).forEach(u => {
            if (!noted[TtlCouncil.low(u)]) TtlAway.note(server, String(u), 'council', { what: line }, { urgent: passed && (m.type === 'sanction' || m.type === 'trade_sanction') })
          })
        } catch (e) {
          console.warn(`[ttl] council: away note for the target failed: ${e}`)
        }
      }
    }
    this.emit(server, { type: 'closed', motion: m, passed: passed })
    return m
  },

  // ---- display -------------------------------------------------------------------------------------------------------

  lines(server) {
    var v = this.read(server)
    var self = this
    var out = []
    var now = Date.now()
    if (this.sessionOpen(v)) out.push(`Session #${v.session.n}: motions may be tabled for ${Math.max(1, Math.ceil((v.session.closes - now) / this.H))} h more · seats: ${v.session.seats.map(x => x.name).join(', ')}`)
    else out.push('The council is not in session; it sits once a month.')
    v.motions.filter(m => m.state === 'open').forEach(m => {
      var t = self.tally(m, 0)
      out.push(`  #${m.n} ${self.what(server, m)} · ${t.yes} for, ${t.no} against, ${t.abstain} abstaining · closes in ${Math.max(0, Math.ceil((m.closes - now) / self.H))} h`)
    })
    var all = TtlNations.all(server)
    v.effects.filter(e => Number(e.until) > now).forEach(e => out.push(`  in force: ${e.t} x${e.v} on ${all[e.key] ? all[e.key].name : e.key} for ${Math.ceil((e.until - now) / self.D)} d`))
    this.laws(server).forEach(l => out.push(`  law: ${l.title} for ${Math.ceil((l.until - now) / self.D)} d`))
    return out
  }
}

TtlDay.onTimer(TtlCouncil.TIMER, (server, t) => TtlCouncil.close(server, (t.p || {}).n, 'timer'))
TtlDay.step(TtlCouncil.num(TtlCouncil.conf().step_order, 64), 'council', (server, day) => TtlCouncil.daily(server))

// Players: /ttl council                              the session, open motions with their tally, effects and laws in force
//          /ttl council propose <type> [target]      a seat tables a motion (trade_sanction|sanction|pardon <nation>,
//                                                    world_law <law>)
//          /ttl council vote <n> yes|no|abstain      a seat votes (once, final)
// Ops:     /ttl council open [nodraw]                open a session now (nodraw: no drawn law)
//          /ttl council test reset | close <n|last> | oath <nation> | seats nations|all   (wipe the ledger and its timers;
//                                                    close a motion now; mark a nation oathbreaker for the pardon test;
//                                                    seats from nations only, ttl.council.testseats, or all again)
//          /ttl council expect session open|none | seats <n> | seat <player> yes|no | motions <n> (open) |
//                              motion <n|last> state|votes|type <value> | effect <nation> tariff|upkeep <value> |
//                              law <id> yes|no | lawknob <knob> <value> | <player> trypropose <type> [target] ok|<reason> |
//                              <player> tryvote <n|last> <choice> ok|<reason>
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var reason = e => String(e).split(':')[0]
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] council: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z0-9_]+: /, '')))
      console.info(`[ttl] council: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'reset') {
      var v = TtlCouncil.read(s)
      v.motions.forEach(m => TtlDay.cancel(s, `council.${m.n}`))
      s.persistentData.putString(TtlCouncil.KEY, JSON.stringify({ seq: 0, sseq: 0, month: TtlCouncil.monthKey(Date.now()), session: null, motions: [], effects: [], laws: [] }))
    } else if (a[0] === 'close') {
      var m = TtlCouncil.motion(TtlCouncil.read(s), a[1])
      if (!m) throw `no motion ${a[1]}`
      TtlCouncil.close(s, m.n, 'ops')
    } else if (a[0] === 'oath') {
      var n = TtlNations.byName(s, a[1])
      if (!n) throw `no nation ${a[1]}`
      var tv = TtlTreaty.read(s)
      tv.oath[n.key] = Date.now() + 14 * TtlCouncil.D
      TtlTreaty.write(s, tv)
    } else if (a[0] === 'seats') {
      if (a[1] === 'nations') s.persistentData.putBoolean(TtlCouncil.TESTSEATS, true)
      else s.persistentData.remove(TtlCouncil.TESTSEATS)
    } else throw 'council test reset | close <n|last> | oath <nation> | seats nations|all'
    say(ctx, `council: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var v = TtlCouncil.read(s)
    var got
    var nationKey = name => {
      var n = TtlNations.byName(s, name)
      if (!n) throw `no nation ${name}`
      return n.key
    }
    if (a[0] === 'session') got = TtlCouncil.sessionOpen(v) ? 'open' : 'none'
    else if (a[0] === 'seats') got = String(v.session ? v.session.seats.length : 0)
    else if (a[0] === 'seat') got = TtlCouncil.seatOf(v.session, who(s, a[1])) ? 'yes' : 'no'
    else if (a[0] === 'motions') got = String(v.motions.filter(m => m.state === 'open').length)
    else if (a[0] === 'motion') {
      var m = TtlCouncil.motion(v, a[1])
      if (!m) got = 'none'
      else if (a[2] === 'state') got = m.state
      else if (a[2] === 'votes') got = String(Object.keys(m.votes).length)
      else if (a[2] === 'type') got = m.type
      else throw 'council expect motion <n|last> state|votes|type <value>'
    } else if (a[0] === 'effect') got = String(Math.round(Number(TtlCouncil.effect(s, nationKey(a[1]), a[2], 1)) * 1000) / 1000)
    else if (a[0] === 'law') got = TtlCouncil.laws(s).some(l => l.id === a[1]) ? 'yes' : 'no'
    else if (a[0] === 'lawknob') got = String(TtlCouncil.lawEffect(s, a[1], 'none'))
    else if (a[1] === 'trypropose' || a[1] === 'tryvote') {
      var p = who(s, a[0])
      try {
        if (a[1] === 'trypropose') TtlCouncil.propose(s, p, a[2], a.length > 4 ? a[3] : '')
        else TtlCouncil.vote(s, p, a[2], a[3])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] council: refused: ${e}`)
        got = reason(e)
      }
    } else throw 'council expect session|seats|seat <player>|motions|motion <n> <field>|effect <nation> <knob>|law <id>|lawknob <knob>|<player> trypropose|tryvote ... <value>'
    if (got !== want) throw `council ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `council ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('council')
    .executes(logged(ctx => {
      TtlCouncil.lines(server(ctx)).forEach(l => say(ctx, l))
      return 1
    }))
    .then(Commands.literal('propose').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var a = words(ctx)
      var m = TtlCouncil.propose(server(ctx), p, a[0], a[1] || '')
      p.tell(Text.green(`Motion #${m.n} is on the table: ${TtlCouncil.what(server(ctx), m)}.`))
      return 1
    }))))
    .then(Commands.literal('vote').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var a = words(ctx)
      if (a.length < 2) throw 'usage: /ttl council vote <n> yes|no|abstain'
      var m = TtlCouncil.vote(server(ctx), p, a[0], a[1])
      p.tell(Text.green(`Your seat votes ${a[1].toLowerCase()} on motion #${m.n}.`))
      return 1
    }))))
    .then(Commands.literal('open').requires(ops).executes(logged(ctx => {
      var ses = TtlCouncil.open(server(ctx), 'ops', {})
      say(ctx, ses ? `council: session #${ses.n} open, ${ses.seats.length} seats` : 'council: too few seats, no session')
      return ses ? 1 : 0
    })).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var ses = TtlCouncil.open(server(ctx), 'ops', { nodraw: words(ctx)[0] === 'nodraw' })
      say(ctx, ses ? `council: session #${ses.n} open, ${ses.seats.length} seats` : 'council: too few seats, no session')
      return ses ? 1 : 0
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
