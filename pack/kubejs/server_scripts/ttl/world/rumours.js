// priority: 64
// The rumour mill (SO-I2, SOCIETY_RESEARCH I2; texts and rules in design/data/rumours.toml). On every world_day (step
// `rumours`, order 80) real server state becomes [settings] per_day_min..per_day_max vague rumours: true by construction
// (each rumour's `when` must hold now), never a player's name (a text that contains the name of any known soul is refused),
// never coordinates, never Life 1. They go to Discord #rumours (TtlNews; Discord is a news feed only) and into the World group
// of the return report (TtlRumours.recent).
// Server persistentData `ttl.rumours` (JSON ring [{t, id, text}]).
// Ops: /ttl rumour roll [n] · /ttl rumour list · /ttl rumour expect noname | count <n>
const TtlRumours = {
  KEY: 'ttl.rumours',
  DIRS: ['east', 'south', 'west', 'north'],

  conf() {
    return (TtlData.rumours && TtlData.rumours.settings) || {}
  },

  defs() {
    return (TtlData.rumours && TtlData.rumours.rumour) || []
  },

  ring(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : []
      return Array.isArray(v) ? v : []
    } catch (e) {
      return []
    }
  },

  pick(list) {
    return list[Math.floor(Math.random() * list.length)]
  },

  // A fact's vars by weight `w` (GD-T12a: a watched nation's facts are picked more often; default 1).
  pickW(list) {
    var total = list.reduce((s, v) => s + (Number(v.w) > 0 ? Number(v.w) : 1), 0)
    var r = Math.random() * total
    for (var i = 0; i < list.length; i++) {
      r -= Number(list[i].w) > 0 ? Number(list[i].w) : 1
      if (r <= 0) return list[i]
    }
    return list[list.length - 1]
  },

  // The canon region name of a letter, or ''.
  regionName(letter) {
    try {
      var g = TtlWorld.grid()
      var r = g && letter ? g.region(String(letter).charAt(0)) : null
      return r ? String(r.name()) : ''
    } catch (e) {
      return ''
    }
  },

  // A compass word for a canon letter (the region's centre against Tempest at 0, 0), random when unknown.
  dirOf(nation) {
    try {
      var c = nation && nation.center
      if (c) {
        var ang = Math.atan2(Number(c[1]), Number(c[0]))
        return this.DIRS[((Math.round(ang / (Math.PI / 2)) % 4) + 4) % 4]
      }
    } catch (e) {
      // fall through
    }
    return this.pick(this.DIRS)
  },

  // Every soul name the rumour must not contain: online players and nation members (by FTB name).
  names(server) {
    var out = {}
    try {
      server.getPlayerList().getPlayers().forEach(p => { out[String(p.username).toLowerCase()] = true })
      if (typeof TtlNations !== 'undefined') {
        var all = TtlNations.all(server)
        Object.keys(all).forEach(k => TtlNations.membersOf(k).forEach(id => {
          var n = String(TtlNations.nameOfId(server, id))
          if (n && !/^[0-9a-f-]{36}$/.test(n)) out[n.toLowerCase()] = true
        }))
      }
    } catch (e) {
      console.warn(`[ttl] rumours: name list incomplete: ${e}`)
    }
    return Object.keys(out).filter(n => n.length >= 3)
  },

  named(text, names) {
    var low = String(text).toLowerCase()
    return names.some(n => new RegExp(`(^|[^a-z0-9_])${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}($|[^a-z0-9_])`).test(low))
  },

  // {when: [vars, ...]}: the states that hold now, each with the slot values it can fill.
  facts(server) {
    var f = { always: [{}] }
    var now = Date.now()
    var self = this
    var places = (this.conf().places || ['Blumund']).map(String)
    var add = (k, v) => {
      if (!f[k]) f[k] = []
      f[k].push(v)
    }
    if (typeof TtlNations !== 'undefined') {
      var all = TtlNations.all(server)
      Object.keys(all).forEach(k => {
        var r = all[k]
        var vars = { region: self.regionName(r.homeRegion) || 'the forest', dir: self.dirOf(null) }
        if (typeof TtlNotice !== 'undefined') try { vars.w = Number(TtlNotice.rule(server, k, 'rumour_weight')) || 1; var nt = TtlNotice.tier(server, k); if (nt >= 2) add(nt >= 4 ? 'nation_feared' : 'nation_watched', vars) } catch (e) { console.warn(`[ttl] rumours: notice unread: ${e}`) } // GD-T12a: rumour_weight, the watched nations
        if (Number(r.owed || 0) > 0 || Number(r.debuff || 0) > 0) add('nation_unrest', vars)
        if (Number(r.treasury || 0) >= Number(self.conf().rich_bronze || 2000)) add('nation_rich', vars)
        if (now - Number(r.founded || 0) < 7 * 86400000) add('nation_new', vars)
        if ((r.wars || []).length) add('war', vars)
      })
    }
    if (typeof TtlEvents !== 'undefined') {
      TtlEvents.activeIds(server).forEach(id => {
        var def = TtlEvents.get(id)
        if (def && id !== 'world_day' && id !== 'omen') add('event', { event: TtlEvents.label(def) })
      })
    }
    if (typeof TtlChronicle !== 'undefined') {
      var tide = TtlChronicle.tide(server)
      if (tide === 'dark') add('tide_dark', {})
      if (tide === 'light') add('tide_light', {})
    }
    if (typeof TtlMarket !== 'undefined') try { TtlMarket.rumourFacts(server, add) } catch (e) { console.warn(`[ttl] rumours: market facts skipped: ${e}`) } // EP2
    if (typeof TtlHall !== 'undefined') {
      try {
        var w = TtlHall.week(server)
        if ((w.rebirths || []).length > 0) add('arrival', {})
      } catch (e) {
        // no Hall data: no arrival rumour
      }
    }
    Object.keys(f).forEach(k => f[k].forEach(v => {
      if (!v.place) v.place = self.pick(places)
      if (!v.dir) v.dir = self.pick(self.DIRS)
      if (!v.region) v.region = 'the forest'
    }))
    return f
  },

  fill(tpl, vars) {
    return String(tpl).replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined ? String(vars[k]) : ''))
  },

  // Rolls n rumours (distinct ids, weighted among those whose `when` holds). Returns the new ring entries.
  roll(server, n, post) {
    var facts = this.facts(server)
    var names = this.names(server)
    var pool = this.defs().filter(d => facts[String(d.when)])
    var out = []
    var self = this
    var used = {}
    for (var i = 0; i < n && pool.length; i++) {
      var left = pool.filter(d => !used[d.id])
      if (!left.length) break
      var total = left.reduce((s, d) => s + Number(d.weight || 1), 0)
      var r = Math.random() * total
      var def = left[left.length - 1]
      for (var j = 0; j < left.length; j++) {
        r -= Number(left[j].weight || 1)
        if (r <= 0) {
          def = left[j]
          break
        }
      }
      used[def.id] = true
      var text = this.fill(this.pick(def.texts), this.pickW(facts[String(def.when)]))
      if (this.named(text, names)) {
        console.warn(`[ttl] rumours: ${def.id} refused, it would name a soul`)
        continue
      }
      out.push({ t: Date.now(), id: String(def.id), text: text })
    }
    var ring = this.ring(server).concat(out)
    server.persistentData.putString(this.KEY, JSON.stringify(ring.slice(-Math.max(5, Number(this.conf().ring || 40)))))
    out.forEach(e => {
      console.info(`[ttl] rumour ${e.id}: ${e.text}`)
      if (post !== false && typeof TtlNews !== 'undefined') TtlNews.post(server, 'rumours', `*${e.text}*`)
    })
    return out
  },

  daily(server) {
    var lo = Math.max(0, Number(this.conf().per_day_min || 1))
    var hi = Math.max(lo, Number(this.conf().per_day_max || 3))
    return this.roll(server, lo + Math.floor(Math.random() * (hi - lo + 1)), true)
  },

  // The newest n rumours after `since` (epoch ms), newest first.
  recent(server, since, n) {
    return this.ring(server).filter(r => Number(r.t) > Number(since || 0)).slice(-Math.max(1, Number(n || 2))).reverse()
  }
}

TtlDay.step(80, 'rumours', (server, day) => TtlRumours.daily(server))

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] rumour command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var server = ctx => ctx.source.getServer()
  var roll = n => ctx => {
    var out = TtlRumours.roll(server(ctx), n(ctx), true)
    out.forEach(e => say(ctx, `rumour ${e.id}: ${e.text}`))
    if (!out.length) throw 'rumour: nothing rolled'
    return out.length
  }
  var expect = ctx => {
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var s = server(ctx)
    var ring = TtlRumours.ring(s)
    if (parts[0] === 'noname') {
      var names = TtlRumours.names(s)
      var bad = ring.filter(r => TtlRumours.named(r.text, names))
      if (bad.length) throw `rumour: ${bad.length} rumour(s) name a soul: ${bad[0].text}`
      say(ctx, `rumour: no rumour names any of ${names.length} known souls`)
      return 1
    }
    if (parts[0] === 'last' && parts.length === 2) {
      var got = String(ring.filter(r => Number(r.t) > Date.now() - 60000).length)
      if (got !== parts[1]) throw `rumour: expected ${parts[1]} rumour(s) in the last minute, got ${got}`
      say(ctx, `rumour: ${got} in the last minute as expected`)
      return 1
    }
    throw 'rumour expect: noname | last <n>'
  }
  event.register(Commands.literal('ttl').then(Commands.literal('rumour').requires(src => src.hasPermission(2))
    .then(Commands.literal('roll').executes(logged(roll(() => 1)))
      .then(Commands.argument('n', Arguments.INTEGER.create(event)).executes(logged(roll(ctx => Number(Arguments.INTEGER.getResult(ctx, 'n')))))))
    .then(Commands.literal('list').executes(logged(ctx => {
      TtlRumours.ring(server(ctx)).slice(-10).forEach(r => say(ctx, `${new Date(r.t).toISOString().slice(5, 16)} ${r.id}: ${r.text}`))
      return 1
    })))
    .then(Commands.literal('expect').then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
