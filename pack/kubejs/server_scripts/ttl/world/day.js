// priority: 71
// The tick spine (GD-A1, world/build/GRAND_DESIGN.md §2.1): one server clock and server-side timers. Nothing is computed
// at login (GR2): daily work runs on `world_day`, timed work finishes on its own timer, whoever is online.
//
//   world_day  once a day at [day] utc_hour (away.toml). Runs the registered steps in `order`; a step that throws is logged
//              `[ttl] day <id> failed: ...` and the next step still runs. After downtime at most [day] max_catchup_days
//              missed runs are replayed, [day] catchup_gap_seconds apart. `ttl events fire world_day` runs the steps now
//              (the director event of the same id; a manual run does not use up the day's scheduled run).
//   timers     TtlDay.timer(server, id, startMs, durMs, kind, payload): finished by the poll once start + dur has passed
//              (or at boot), through the handler registered with TtlDay.onTimer(kind, fn(server, timer)).
//
// API (other packages, at the top level of a script with a lower priority than 71):
//   TtlDay.step(order, id, fn(server, dayIndex, why))   order: subs 10 · settle 20 · mandate 30 · contracts 40 ·
//                                                        market_day 50 · nations 60 · away 70 · rumours 80 (§2.1)
//   TtlDay.onTimer(kind, fn(server, timer))             timer = {id, s, d, k, p}
//   TtlDay.timer(server, id, startMs, durMs, kind, payload) · TtlDay.cancel(server, id) · TtlDay.finish(server, id, why)
//   TtlDay.index(ms)                                    the world_day index of an epoch time (days since the epoch, shifted
//                                                        by utc_hour)
// Server persistentData: ttl.day (JSON {last, runs: [{d, at, why, steps, failed, ms, bad}], catchup: {at, n}}),
// ttl.day.timers (JSON {id: {s, d, k, p}}), ttl.day.loop (loop stamp).
const TtlDay = {
  H: 3600000,
  D: 86400000,
  KEY: 'ttl.day',
  TIMERS: 'ttl.day.timers',
  steps: {},
  kinds: {},

  conf() {
    var d = (typeof TtlData !== 'undefined' && TtlData.away && TtlData.away.day) || {}
    var num = (v, dflt) => (v !== undefined && v !== null && isFinite(Number(v)) ? Number(v) : dflt)
    return {
      utc_hour: num(d.utc_hour, 6),
      poll_seconds: Math.max(5, num(d.poll_seconds, 60)),
      max_catchup_days: Math.max(0, num(d.max_catchup_days, 2)),
      catchup_gap_seconds: Math.max(1, num(d.catchup_gap_seconds, 5)),
      history: Math.max(1, num(d.history, 14))
    }
  },

  step(order, id, fn) {
    if (typeof fn !== 'function') throw `TtlDay.step ${id}: no function`
    this.steps[String(id)] = { order: Number(order), id: String(id), fn: fn }
  },

  onTimer(kind, fn) {
    this.kinds[String(kind)] = fn
  },

  index(ms) {
    return Math.floor((Number(ms) - this.conf().utc_hour * this.H) / this.D)
  },

  // Epoch ms at which world_day number `day` starts.
  startOf(day) {
    return Number(day) * this.D + this.conf().utc_hour * this.H
  },

  read(server, key, empty) {
    try {
      var raw = String(server.persistentData.getString(key) || '')
      var v = raw ? JSON.parse(raw) : null
      return v && typeof v === 'object' ? v : empty
    } catch (e) {
      console.error(`[ttl] day: ${key} unreadable, starting empty: ${e}`)
      return empty
    }
  },

  write(server, key, value) {
    server.persistentData.putString(key, JSON.stringify(value))
  },

  state(server) {
    var st = this.read(server, this.KEY, {})
    if (!Array.isArray(st.runs)) st.runs = []
    return st
  },

  ordered() {
    var self = this
    return Object.keys(this.steps).map(id => self.steps[id]).sort((a, b) => a.order - b.order || (a.id < b.id ? -1 : 1))
  },

  // Runs every step for day `day`. why: clock | catchup | fire | ops. Returns the run record.
  run(server, day, why) {
    var t0 = Date.now()
    var rec = { d: Number(day), at: t0, why: String(why || 'ops'), steps: 0, failed: 0, ms: 0, bad: [] }
    this.ordered().forEach(s => {
      rec.steps++
      try {
        s.fn(server, Number(day), rec.why)
      } catch (e) {
        rec.failed++
        rec.bad.push(s.id)
        console.error(`[ttl] day ${s.id} failed: ${e}`)
      }
    })
    rec.ms = Date.now() - t0
    var st = this.state(server)
    st.runs.push(rec)
    st.runs = st.runs.slice(-this.conf().history)
    this.write(server, this.KEY, st)
    console.info(`[ttl] day ${rec.d} done steps=${rec.steps} broken=${rec.failed} (${rec.why}, ${rec.ms} ms)${rec.bad.length ? ` broken: ${rec.bad.join(', ')}` : ''}`)
    return rec
  },

  // One clock pass: due world_day runs (with the catch-up cap), then due timers.
  tick(server) {
    var now = Date.now()
    var cur = this.index(now)
    var st = this.state(server)
    if (st.last === undefined || st.last === null) {
      st.last = cur
      this.write(server, this.KEY, st)
      console.info(`[ttl] day: clock started at day ${cur}; the next world_day runs at ${new Date(this.startOf(cur + 1)).toISOString()}`)
    } else if (cur > Number(st.last)) {
      var missed = cur - Number(st.last)
      var n = Math.min(missed, Math.max(1, this.conf().max_catchup_days))
      st.last = cur
      if (missed > 1) st.catchup = { at: now, n: n, missed: missed }
      this.write(server, this.KEY, st)
      if (missed > n) console.warn(`[ttl] day: ${missed} world_day runs missed, replaying the last ${n}`)
      var self = this
      var gap = this.conf().catchup_gap_seconds * 20
      for (var i = 0; i < n; i++) {
        var day = cur - n + 1 + i
        var why = missed > 1 ? 'catchup' : 'clock'
        if (i === 0) {
          this.run(server, day, why)
        } else {
          this.later(server, gap * i, day, why)
        }
      }
    }
    this.finishDue(server, now)
  },

  // A replayed run, `ticks` from now (a function per call: the loop variable must not leak into the closure).
  later(server, ticks, day, why) {
    var self = this
    server.scheduleInTicks(ticks, () => self.run(server, day, why))
  },

  // ---- timers -------------------------------------------------------------------------------------------------------

  timers(server) {
    return this.read(server, this.TIMERS, {})
  },

  timer(server, id, startMs, durMs, kind, payload) {
    var all = this.timers(server)
    all[String(id)] = { s: Number(startMs), d: Math.max(0, Number(durMs)), k: String(kind), p: payload === undefined ? null : payload }
    this.write(server, this.TIMERS, all)
    return all[String(id)]
  },

  cancel(server, id) {
    var all = this.timers(server)
    if (!all[String(id)]) return false
    delete all[String(id)]
    this.write(server, this.TIMERS, all)
    return true
  },

  // Removes the timer first (a handler that throws never fires twice), then runs its kind's handler.
  finish(server, id, why) {
    var all = this.timers(server)
    var t = all[String(id)]
    if (!t) return false
    delete all[String(id)]
    this.write(server, this.TIMERS, all)
    var fn = this.kinds[t.k]
    try {
      if (fn) fn(server, { id: String(id), s: t.s, d: t.d, k: t.k, p: t.p })
      else console.warn(`[ttl] day: timer ${id} has no handler for kind ${t.k}`)
    } catch (e) {
      console.error(`[ttl] day timer ${id} (${t.k}) failed: ${e}`)
    }
    console.info(`[ttl] day: timer ${id} finished (${why || 'due'})`)
    return true
  },

  finishDue(server, now) {
    var all = this.timers(server)
    var self = this
    Object.keys(all).filter(id => Number(all[id].s) + Number(all[id].d) <= now).forEach(id => self.finish(server, id, 'due'))
  },

  // ---- status -------------------------------------------------------------------------------------------------------

  lines(server) {
    var st = this.state(server)
    var c = this.conf()
    var out = []
    var cur = this.index(Date.now())
    out.push(`day ${cur}, last world_day ${st.last === undefined ? 'never' : st.last}, next at ${new Date(this.startOf(cur + 1)).toISOString().slice(0, 16)} UTC (utc_hour ${c.utc_hour})`)
    out.push(`steps: ${this.ordered().map(s => `${s.order} ${s.id}`).join(', ') || 'none'}`)
    var last = st.runs[st.runs.length - 1]
    if (last) out.push(`day done steps=${last.steps} broken=${last.failed} (day ${last.d}, ${last.why}, ${last.ms} ms${last.bad && last.bad.length ? `, broken: ${last.bad.join(', ')}` : ''})`)
    if (st.catchup) out.push(`last catch-up: ${st.catchup.n} of ${st.catchup.missed} missed runs`)
    var t = this.timers(server)
    out.push(`timers: ${Object.keys(t).length}${Object.keys(t).length ? ` (${Object.keys(t).slice(0, 5).map(id => `${id} ${t[id].k} in ${Math.max(0, Math.ceil((t[id].s + t[id].d - Date.now()) / 60000))} min`).join(', ')})` : ''}`)
    return out
  }
}

// `ttl events fire world_day` runs the steps now; the announcement goes to nobody (audience []) and not to Discord.
if (typeof TtlEvents !== 'undefined') {
  TtlEvents.register({
    id: 'world_day',
    start(server, ctx) {
      var rec = TtlDay.run(server, TtlDay.index(Date.now()), 'fire')
      return { audience: [], steps: rec.steps, failed: rec.failed }
    }
  })
}

// A test timer kind: `ttl day timer test <id> <seconds>` (the test hook of tests/ingame/away.rcon).
TtlDay.onTimer('test', (server, t) => console.info(`[ttl] day: test timer ${t.id} fired (${JSON.stringify(t.p)})`))

// The loop starts on the first tick after a (re)load: a /reload does not fire ServerEvents.loaded, and a loop of the older
// scripts would finish timers with the older handlers (a kind added since would be dropped as "no handler"). The stamp
// makes the older loop stop instead of doubling up.
TtlDay.started = false
ServerEvents.tick(event => {
  if (TtlDay.started) return
  TtlDay.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.day.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.day.loop')) === stamp
  var loop = () => server.scheduleInTicks(TtlDay.conf().poll_seconds * 20, () => {
    if (!alive()) return
    try {
      TtlDay.tick(server)
    } catch (e) {
      console.error(`[ttl] day: clock pass failed: ${e}`)
    }
    loop()
  })
  // The first pass a little after the start: due timers finish and missed days are replayed (catch-up, §2.1).
  server.scheduleInTicks(200, () => {
    if (!alive()) return
    try {
      TtlDay.tick(server)
    } catch (e) {
      console.error(`[ttl] day: boot pass failed: ${e}`)
    }
  })
  loop()
})
