// priority: 70
// The away ledger (GD-A1, world/build/GRAND_DESIGN.md §2.3-2.4): what happened while a soul was offline waits here as
// lines, and personal coin results wait in a purse. The return report (world/report.js) only READS this ledger: nothing is
// computed at login (GR2, A3), so relogging changes nothing. Numbers in design/data/away.toml, texts in story.toml
// [[away.line]].
//
// API (other packages):
//   TtlAway.note(server, uuid, kind, args, opts)          one line for one soul. args = {name, place, what, ...} (text slots),
//                                                         opts = {coins, urgent, key}. Same kind + same non-empty key merge
//                                                         into one unread line with a count and a sum (A9). An online soul
//                                                         gets it as chat at once and it is stored as read (an [link] alert
//                                                         kind only with the nation's Thought Link or inside its claims:
//                                                         subs/link.js, GD-T5; else it waits unread)
//   TtlAway.noteNation(server, nationKey, kind, args, opts)   the same for every member of a nation
//   TtlAway.purse(server, uuid, bronze, why)              personal coins wait here (cap [ledger] purse_cap; overflow to the
//                                                         nation treasury, to nothing for a solo soul); paid at claim
//   TtlAway.claim(server, player)                         pays the purse through TtlEcon.pay (a faucet, per stored why)
//   TtlAway.factor(server, uuidOrNationKey)               1.0 / 0.5 / 0 by days since seen (A1, [decay])
// Server persistentData `ttl.away` (JSON): {"<uuid>": {seen, login, awayMs, n, purse, pw: {why: bronze}, test,
//   lines: [{t, k, key, a, c, u, x, r}]}} (u 1 = unread, x = merged count, r 1 = urgent).
const TtlAway = {
  KEY: 'ttl.away',
  H: 3600000,
  D: 86400000,

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.away) || {}
  },

  num(v, dflt) {
    return v !== undefined && v !== null && isFinite(Number(v)) ? Number(v) : dflt
  },

  groups() {
    return this.conf().groups || {}
  },

  groupOf(kind) {
    return String(this.groups()[String(kind)] || '')
  },

  load(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] away: ledger unreadable, starting empty: ${e}`)
      return {}
    }
  },

  save(server, all) {
    server.persistentData.putString(this.KEY, JSON.stringify(all))
  },

  rec(all, uuid) {
    var id = String(uuid)
    if (!all[id]) all[id] = { seen: 0, n: 0, purse: 0, pw: {}, lines: [] }
    var r = all[id]
    if (!Array.isArray(r.lines)) r.lines = []
    if (!r.pw || typeof r.pw !== 'object') r.pw = {}
    return r
  },

  online(server, uuid) {
    try {
      var found = null
      server.getPlayerList().getPlayers().forEach(p => {
        if (String(TtlLife.uuid(p)) === String(uuid)) found = p
      })
      return found
    } catch (e) {
      return null
    }
  },

  purseCap() {
    var cap = (this.conf().ledger || {}).purse_cap
    try {
      return cap ? TtlEcon.amount(cap) : 2000
    } catch (e) {
      return 2000
    }
  },

  coinsText(n) {
    try {
      return TtlEcon.text(Number(n))
    } catch (e) {
      return `${n} bronze`
    }
  },

  // The text of a line: story.toml [[away.line]] for its kind, slots filled. Count and sum come from merged lines.
  text(line) {
    var tpl = null
    var all = (typeof TtlData !== 'undefined' && TtlData.story && TtlData.story.away && TtlData.story.away.line) || []
    all.forEach(l => { if (String(l.kind) === String(line.k)) tpl = String(l.text) })
    var a = line.a || {}
    if (!tpl) tpl = `${line.k}: {what}`
    var self = this
    var out = tpl.replace(/\{(\w+)\}/g, (m, k) => {
      if (k === 'coins') return self.coinsText(line.c || 0)
      if (k === 'n') return String(line.x || 1)
      return a[k] !== undefined && a[k] !== null ? String(a[k]) : ''
    })
    if ((line.x || 1) > 1) out += ` (x${line.x})`
    return out.replace(/\s+/g, ' ').trim()
  },

  isUrgent(kind, opts) {
    var list = ((this.conf().report || {}).urgent || []).map(String)
    return !!(opts && opts.urgent) || list.indexOf(String(kind)) >= 0
  },

  prune(r) {
    var max = this.num((this.conf().ledger || {}).max_lines, 60)
    while (r.lines.length > max) {
      var i = 0
      while (i < r.lines.length && r.lines[i].u) i++
      r.lines.splice(i < r.lines.length ? i : 0, 1)
    }
    r.n = r.lines.filter(l => l.u).length
  },

  note(server, uuid, kind, args, opts) {
    kind = String(kind)
    if (!this.groupOf(kind)) throw `away: unknown kind ${kind} (away.toml [groups])`
    opts = opts || {}
    var coins = 0
    try {
      coins = opts.coins ? TtlEcon.amount(opts.coins) : 0
    } catch (e) {
      coins = this.num(opts.coins, 0)
    }
    var key = opts.key ? String(opts.key) : ''
    var all = this.load(server)
    var r = this.rec(all, uuid)
    var p = this.online(server, uuid)
    var now = Date.now()
    var urgent = this.isUrgent(kind, opts)
    var live = !!p && !r.test
    if (live && typeof TtlLink !== 'undefined') try { live = TtlLink.live(server, p, kind) } catch (e) { console.warn(`[ttl] away: link check failed: ${e}`) } // GD-T5: an alert outside the claims waits without the Link
    var unread = live ? 0 : 1
    var line = null
    if (key) r.lines.forEach(l => { if (l.k === kind && l.key === key && (l.u ? 1 : 0) === unread) line = l })
    if (line) {
      line.x = (line.x || 1) + 1
      line.c = (line.c || 0) + coins
      line.a = args || line.a
      line.t = now
      if (urgent) line.r = 1
    } else {
      line = { t: now, k: kind, key: key, a: args || {}, c: coins, u: unread, x: 1 }
      if (urgent) line.r = 1
      r.lines.push(line)
    }
    this.prune(r)
    this.save(server, all)
    if (live) this.tell(server, p, line)
    return line
  },

  noteNation(server, nationKey, kind, args, opts) {
    if (typeof TtlNations === 'undefined') return 0
    var self = this
    var n = 0
    TtlNations.membersOf(String(nationKey)).forEach(id => {
      try {
        self.note(server, String(id), kind, args, opts)
        n++
      } catch (e) {
        console.error(`[ttl] away: nation note ${kind} for ${id} failed: ${e}`)
      }
    })
    return n
  },

  tell(server, player, line) {
    var color = line.r ? 'red' : 'aqua'
    server.runCommandSilent(`tellraw ${player.username} ${JSON.stringify([{ text: '[Report] ', color: color }, { text: this.text(line), color: 'gray' }])}`)
  },

  // The nation key a soul is a member of, or null.
  nationOf(server, uuid) {
    if (typeof TtlNations === 'undefined') return null
    var all = TtlNations.all(server)
    var keys = Object.keys(all)
    for (var i = 0; i < keys.length; i++) {
      if (TtlNations.membersOf(keys[i]).map(String).indexOf(String(uuid)) >= 0) return keys[i]
    }
    return null
  },

  purse(server, uuid, bronze, why) {
    var n = Math.max(0, Math.floor(this.num(bronze, 0)))
    if (n <= 0) return 0
    var all = this.load(server)
    var r = this.rec(all, uuid)
    var room = Math.max(0, this.purseCap() - Number(r.purse || 0))
    var kept = Math.min(room, n)
    var over = n - kept
    var tag = String(why || 'away').replace(/[^a-z0-9_:.-]/gi, '_')
    r.purse = Number(r.purse || 0) + kept
    if (kept > 0) r.pw[tag] = Number(r.pw[tag] || 0) + kept
    this.save(server, all)
    if (over > 0) {
      var key = this.nationOf(server, uuid)
      if (key) {
        var nations = TtlNations.all(server)
        nations[key].treasury = Number(nations[key].treasury || 0) + over
        TtlNations.save(server, nations)
        console.info(`[ttl] away: purse of ${uuid} full, ${over} bronze to the treasury of ${nations[key].name}`)
      } else {
        console.info(`[ttl] away: purse of ${uuid} full, ${over} bronze lost (solo soul, A2)`)
      }
    }
    return kept
  },

  // Pays the purse once (a faucet per stored why). Returns the bronze paid (0 = nothing to claim).
  claim(server, player) {
    var all = this.load(server)
    var r = this.rec(all, TtlLife.uuid(player))
    var n = Number(r.purse || 0)
    if (n <= 0) return 0
    var pw = r.pw
    r.purse = 0
    r.pw = {}
    this.save(server, all)
    var paid = 0
    Object.keys(pw).forEach(why => {
      paid += TtlEcon.pay(server, player, Number(pw[why]), why.indexOf(':') >= 0 ? why : `away:${why}`)
    })
    if (paid < n) paid += TtlEcon.pay(server, player, n - paid, 'away:purse')
    console.info(`[ttl] away: ${player.username} claimed ${paid} bronze`)
    return paid
  },

  markRead(server, uuid) {
    var all = this.load(server)
    var r = this.rec(all, uuid)
    r.lines.forEach(l => { l.u = 0 })
    r.n = 0
    this.save(server, all)
  },

  // A1: by days since the soul (or, for a nation key, any member) was last seen.
  factor(server, id) {
    var key = String(id)
    if (typeof TtlNations !== 'undefined' && TtlNations.all(server)[key]) {
      var self = this
      var best = 0
      TtlNations.membersOf(key).forEach(m => { best = Math.max(best, self.factor(server, String(m))) })
      return best
    }
    var all = this.load(server)
    var r = all[key]
    if (this.online(server, key) && !(r && r.test)) return 1
    if (!r || !r.seen) return 0
    var d = this.conf().decay || {}
    var days = (Date.now() - Number(r.seen)) / this.D
    if (days <= this.num(d.full_days, 3)) return 1
    if (days <= this.num(d.half_days, 7)) return 0.5
    return 0
  },

  // Login: how long the soul was away (for the report), then it is seen now.
  login(server, player) {
    var all = this.load(server)
    var r = this.rec(all, TtlLife.uuid(player))
    var now = Date.now()
    r.awayMs = r.seen ? Math.max(0, now - Number(r.seen)) : 0
    r.login = now
    if (!r.test) r.seen = now
    this.save(server, all)
    return r
  },

  logout(server, player) {
    var all = this.load(server)
    var r = all[String(TtlLife.uuid(player))]
    if (!r || r.test) return
    r.seen = Date.now()
    this.save(server, all)
  },

  // The `away` step of world_day: drop lines older than [ledger] max_days, refresh `seen` of online souls.
  daily(server) {
    var all = this.load(server)
    var cut = Date.now() - this.num((this.conf().ledger || {}).max_days, 14) * this.D
    var self = this
    var dropped = 0
    Object.keys(all).forEach(id => {
      var r = self.rec(all, id)
      var before = r.lines.length
      r.lines = r.lines.filter(l => Number(l.t) >= cut)
      dropped += before - r.lines.length
      r.n = r.lines.filter(l => l.u).length
      if (!r.test && self.online(server, id)) r.seen = Date.now()
    })
    this.save(server, all)
    if (dropped) console.info(`[ttl] away: ${dropped} old ledger lines dropped`)
  },

  // Test hooks (A4: they shift stored stamps, never the clock).
  testReset(server, uuid) {
    var all = this.load(server)
    delete all[String(uuid)]
    this.save(server, all)
  },

  testOffline(server, uuid, hours) {
    var all = this.load(server)
    var r = this.rec(all, uuid)
    r.test = 1
    r.seen = Date.now() - Number(hours) * this.H
    r.awayMs = Number(hours) * this.H
    this.save(server, all)
  },

  fact(server, uuid, field, arg) {
    var all = this.load(server)
    var r = this.rec(all, uuid)
    if (field === 'lines') return String(r.lines.filter(l => !arg || l.k === arg).length)
    if (field === 'unread') return String(r.lines.filter(l => l.u && (!arg || l.k === arg)).length)
    if (field === 'purse') return String(Number(r.purse || 0))
    if (field === 'factor') return String(this.factor(server, uuid))
    if (field === 'count') return String(r.lines.filter(l => l.k === arg).reduce((s, l) => s + (l.x || 1), 0))
    throw `unknown field ${field} (lines [kind] | unread [kind] | purse | factor | count <kind>)`
  }
}

TtlDay.step(70, 'away', (server, day) => TtlAway.daily(server))

PlayerEvents.loggedIn(event => {
  try {
    TtlAway.login(event.server, event.player)
  } catch (e) {
    console.error(`[ttl] away: login of ${event.player.username} failed: ${e}`)
  }
})

PlayerEvents.loggedOut(event => {
  try {
    TtlAway.logout(event.server, event.player)
  } catch (e) {
    console.error(`[ttl] away: logout of ${event.player.username} failed: ${e}`)
  }
})
