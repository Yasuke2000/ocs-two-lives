// priority: 71
// The PvP rules pass (WP-W4, design/architecture/world-state.md §6.2; knobs design/data/pvp.toml -> TtlData.pvp). DECIDED
// scope: special quests, arenas, declared wars. One EntityEvents.beforeHurt handler at priority 71 (before absorb.js at 70;
// a cancel stops the later handlers) decides every blow a player deals another player in Life 2:
//   arena      both inside an arena: an arenas.toml arena box (TtlArenas.arenaAt), a whole arena dimension ([pvp.allow]
//              arenas) or an arena build's box (arena_builds: ttl.build.<name>.box in the build's dimension)
//   war        both in nations at ACTIVE war (TtlNations.atWar through TtlAbsorb.atWar, which adds the staff war flags of
//              /ttl absorb war), inside war_hours (Brussels; [] = any hour; `ttl pvp test hours off` for the tests)
//   quest      both carry the same stage ttl.quest.pvp.<id>
//   event      opposite sides of a raid or uprising inside its zone (TtlRaid.opposed, when the events exist)
//   duel       an open /ttl absorb duel or challenge pact between the two: duel_pact "anywhere" (decisions.md 18/11/2026) or
//              "arenas" (only inside an arena)
// Everything else is cancelled with a line at most every warn_seconds ("Only an arena, a war or a quest allows that here").
// Life 1 (TtlLife.phase life1, the ttl:mortal_* dimensions) is never touched: owner decision 18/11/2026, Life 1 PvP stays open.
// Champion duels (SO-W3, nations/war.js): inside an arena, the blow between two champions of an open duel that would be fatal is
// cancelled and decides the duel (TtlWar.duelBlow).
// The legion's owner rule (necro/legion.js) and the subordinates' (subs/guard.js) ask TtlPvp.allowed, so a pocket army obeys the
// same scope as its owner.
// API: TtlPvp.allowed(server, a, b) -> {ok, why} · inArena(server, p) · inWarHours(server) · hour(server)
// Server persistentData `ttl.pvp.testhours` (1 = war hours always on, 2 = always off: the tests), `ttl.pvp.log` (the last 20 verdicts that
// cancelled a blow: [{t, a, b, why}]).
const TtlPvp = {
  warnedAt: {},

  conf() {
    return (TtlData.pvp && TtlData.pvp.pvp) || {}
  },

  allow() {
    return this.conf().allow || {}
  },

  uid(p) {
    return TtlLife.uuid(p)
  },

  // The hour in Brussels (java.time; UTC+1 when the zone cannot be read).
  hour(server) {
    try {
      var Z = Java.loadClass('java.time.ZonedDateTime')
      var Id = Java.loadClass('java.time.ZoneId')
      return Number(Z.now(Id.of('Europe/Brussels')).getHour())
    } catch (e) {
      return (new Date().getUTCHours() + 1) % 24
    }
  },

  inWarHours(server) {
    var th = Number(server.persistentData.getInt('ttl.pvp.testhours'))
    if (th === 1) return true
    if (th === 2) return false
    var h = this.allow().war_hours || []
    if (!h.length) return true
    var a = Number(h[0])
    var b = Number(h[1])
    var now = this.hour(server)
    return a <= b ? now >= a && now <= b : now >= a || now <= b
  },

  buildBox(server, name) {
    try {
      if (typeof TtlBuilds === 'undefined') return null
      var b = null
      TtlBuilds.all().forEach(x => { if (String(x.name) === String(name)) b = x })
      if (!b) return null
      var raw = String(server.persistentData.getString(TtlBuilds.key(b, 'box')) || '')
      var box = raw ? raw.split(' ').map(Number) : null
      return box && box.length === 4 ? { dim: String(b.dimension), x0: box[0], z0: box[1], x1: box[2], z1: box[3] } : null
    } catch (e) {
      return null
    }
  },

  inArena(server, p) {
    var dim = TtlLife.dimensionOf(p)
    if ((this.allow().arenas || []).map(String).indexOf(dim) >= 0) return true
    try {
      if (typeof TtlArenas !== 'undefined' && TtlArenas.arenaAt(dim, p.getX(), p.getY(), p.getZ()) !== null) return true
    } catch (e) {
      // no arena data: not an arena
    }
    var x = Math.floor(p.getX())
    var z = Math.floor(p.getZ())
    var builds = this.allow().arena_builds || []
    for (var i = 0; i < builds.length; i++) {
      var b = this.buildBox(server, builds[i])
      if (b && b.dim === dim && x >= b.x0 && x <= b.x1 && z >= b.z0 && z <= b.z1) return true
    }
    return false
  },

  sharedQuest(a, b) {
    try {
      var mine = []
      a.stages.getAll().forEach(s => {
        if (String(s).indexOf('ttl.quest.pvp.') === 0) mine.push(String(s))
      })
      for (var i = 0; i < mine.length; i++) if (b.stages.has(mine[i])) return true
    } catch (e) {
      // no stages readable: no quest window
    }
    return false
  },

  atWar(server, a, b) {
    try {
      if (typeof TtlAbsorb !== 'undefined') return !!TtlAbsorb.atWar(server, a, b)
      var na = TtlNations.of(server, a)
      var nb = TtlNations.of(server, b)
      return !!(na && nb && na.key !== nb.key && TtlNations.atWar(server, na.key, nb.key))
    } catch (e) {
      console.warn(`[ttl] pvp: war check failed: ${e}`)
      return false
    }
  },

  pact(server, a, b) {
    try {
      if (typeof TtlAbsorb === 'undefined') return false
      var ua = this.uid(a)
      var ub = this.uid(b)
      return !!(TtlAbsorb.openPact(server, ua, ub) || TtlAbsorb.openPact(server, ub, ua))
    } catch (e) {
      return false
    }
  },

  // May player a hurt player b? {ok, why}.
  allowed(server, a, b) {
    if (!a || !b) return { ok: false, why: 'nobody' }
    if (this.uid(a) === this.uid(b)) return { ok: true, why: 'self' }
    var mode = String(this.conf().mode || 'rules')
    if (mode === 'always') return { ok: true, why: 'mode always' }
    if (TtlLife.phase(b) === 'life1' || TtlLife.phase(a) === 'life1' || String(TtlLife.dimensionOf(b)).indexOf('ttl:mortal') === 0) return { ok: true, why: 'Life 1 (open)' }
    if (mode === 'never') return { ok: false, why: 'mode never' }
    var al = this.allow()
    var arena = this.inArena(server, a) && this.inArena(server, b)
    if (arena) return { ok: true, why: 'arena' }
    if (al.war !== false && this.atWar(server, a, b)) {
      if (this.inWarHours(server)) return { ok: true, why: 'war' }
      return { ok: false, why: `war, but outside war hours (${(al.war_hours || []).join('-')} Brussels)` }
    }
    if (al.quest_flags !== false && this.sharedQuest(a, b)) return { ok: true, why: 'quest' }
    try {
      if (al.event_sides !== false && typeof TtlRaid !== 'undefined' && typeof TtlRaid.opposed === 'function' && TtlRaid.opposed(server, a, b)) return { ok: true, why: 'event sides' }
    } catch (e) {
      console.warn(`[ttl] pvp: event sides check failed: ${e}`)
    }
    if (String(al.duel_pact || 'anywhere') === 'anywhere' && this.pact(server, a, b)) return { ok: true, why: 'duel pact' }
    return { ok: false, why: 'outside arenas, wars and quests' }
  },

  logCancel(server, a, b, why) {
    var ring = []
    try {
      var raw = String(server.persistentData.getString('ttl.pvp.log') || '')
      ring = raw ? JSON.parse(raw) : []
    } catch (e) {
      ring = []
    }
    ring.push({ t: Date.now(), a: String(a.username), b: String(b.username), why: String(why) })
    server.persistentData.putString('ttl.pvp.log', JSON.stringify(ring.slice(-20)))
  },

  warn(a, why) {
    var key = this.uid(a)
    var now = Date.now()
    var secs = Number(this.conf().warn_seconds || 10)
    if (this.warnedAt[key] && now - this.warnedAt[key] < secs * 1000) return
    this.warnedAt[key] = now
    a.tell(Text.gray(`Only an arena, a war or a quest allows that here (${why}).`))
  }
}

// One handler for every blow a player deals another player. The cancel leaves by throwing (KubeJS EventExit): outside the try.
EntityEvents.beforeHurt(event => {
  var cancel = false
  try {
    var victim = event.entity
    if (!victim || !victim.isPlayer()) return
    var a = event.source ? event.source.actual : null
    if (!a || !a.isPlayer() || TtlPvp.uid(a) === TtlPvp.uid(victim)) return
    var server = victim.getServer()
    var v = TtlPvp.allowed(server, a, victim)
    if (!v.ok) {
      cancel = true
      TtlPvp.logCancel(server, a, victim, v.why)
      TtlPvp.warn(a, v.why)
    } else if (v.why === 'arena' && typeof TtlWar !== 'undefined' && TtlWar.duelBlow(server, a, victim, Number(event.damage))) {
      cancel = true // SO-W3: the champion duel's deciding blow
    }
  } catch (e) {
    console.error(`[ttl] pvp: blow check failed: ${e}`)
  }
  if (cancel) event.cancel()
})
