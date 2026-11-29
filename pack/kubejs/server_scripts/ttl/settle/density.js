// priority: 54
// Magicule geography (GD-T10, world/build/GRAND_DESIGN.md §4 T10; knobs design/data/settle.toml [density]). Veldora's long
// sealing soaked the Jura with magicules (N11, memory); Tensura keeps a magicule value per chunk (base 500, + its biome's entry:
// dark forest +1,500, ancient forest +19,500) and we READ it, we keep no second grid.
//   Density  the mean ChunkStorage.getMaxMagicule() of the (2 radius_chunks + 1)^2 chunks around a settlement's Town Hall,
//            read only while every one of those chunks is loaded (nothing is loaded for it) and cached on the settlement
//            (s.density); the world_day step `density` (order 18, before `settle` 20) re-reads a cache older than cache_days.
//   Band     [density] bands (mean below the bound -> that band, else band_top): thin < 500 <= normal < 1,500 <= rich <
//            10,000 <= saturated (the Wave 0 survey's quartiles all fell on Tensura's base 500: see settle.toml). A running
//            magicule_storm (events/storm.js) in the settlement's canon region lifts it one band. Never surveyed: normal.
//   Effects  [density.effects.<band>] mult {building type: x} through TtlWorkers.mult (Apothecary x1.25 / x1.5 when rich /
//            saturated, Farm x1.1 when thin) and `raid`, the raid weight factor (settle/defence.js: x0.8 / x1.25 / x1.5).
//   Survey   `/ttl settle survey`: any Life 2 soul, anywhere: the band of the chunks around them, survey_cost from the purse (a
//            sink). At a Build Desk of a settlement it also refreshes that settlement's cache. "Where you found matters."
// Not built here: training xp +10/+20% (subs/dojo.js), the Mine's magic-ore share, Mandate drift +1, a datapack pin of canon
// sites (§4 T10 lists them; none of their packages is on Wave 6a's list).
// API: TtlDensity.bandOf(s) -> 'thin'|'normal'|'rich'|'saturated' · effect(s) · mult(s, b) · raid(s) · read(server, dim, x, z)
//      -> {mean, n, band} | null · refresh(server, key, s, force) · survey(server, player) · lines(server, key)
// Record (inside `ttl.settle`): settlement s.density = {mean, band, at, n, test (a pinned band)}.
const TtlDensity = {
  D: 86400000,
  api: undefined,

  conf() {
    return (TtlData.settle || {}).density || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  BANDS: ['thin', 'normal', 'rich', 'saturated'],

  bandFor(mean) {
    var rows = this.conf().bands || []
    for (var i = 0; i < rows.length; i++) if (Number(mean) < Number(rows[i][0])) return String(rows[i][1])
    return String(this.conf().band_top || 'saturated')
  },

  // ---- reading Tensura's chunk storage ----------------------------------------------------------------------------------

  storages() {
    if (this.api !== undefined) return this.api
    try {
      this.api = Java.loadClass('io.github.manasmods.tensura.storage.TensuraStorages')
    } catch (e) {
      console.warn(`[ttl] density: Tensura's chunk storage is not reachable: ${e}`)
      this.api = null
    }
    return this.api
  },

  loaded(server, level, dim, cx, cz) {
    try {
      return !!level.hasChunk(cx, cz)
    } catch (e) {
      return TtlCmd.run(server, `execute in ${dim} if loaded ${cx * 16 + 8} 64 ${cz * 16 + 8}`) > 0
    }
  },

  // The mean max magicule of the chunks around x z, or null when the storage is unreachable or a chunk is not loaded.
  read(server, dim, x, z) {
    var api = this.storages()
    var level = server.getLevel(String(dim || 'minecraft:overworld'))
    if (!api || !level) return null
    var r = this.num(this.conf().radius_chunks, 2)
    var cx0 = Math.floor(Number(x)) >> 4
    var cz0 = Math.floor(Number(z)) >> 4
    var sum = 0
    var n = 0
    for (var dx = -r; dx <= r; dx++) {
      for (var dz = -r; dz <= r; dz++) {
        if (!this.loaded(server, level, dim, cx0 + dx, cz0 + dz)) return null
        try {
          var cs = api.getChunkFrom(level.getChunk(cx0 + dx, cz0 + dz))
          sum += Number(cs.getMaxMagicule())
          n++
        } catch (e) {
          console.warn(`[ttl] density: chunk ${cx0 + dx},${cz0 + dz} unreadable: ${e}`)
          return null
        }
      }
    }
    if (!n) return null
    var mean = Math.round(sum / n)
    return { mean: mean, n: n, band: this.bandFor(mean) }
  },

  // ---- a settlement's band ----------------------------------------------------------------------------------------------

  // A magicule_storm running in the settlement's canon region (events/storm.js keeps its region key in ttl.events.active).
  storm(server, s) {
    try {
      if (typeof TtlEvents === 'undefined' || String(s.dim || 'minecraft:overworld') !== 'minecraft:overworld') return false
      var entry = TtlEvents.read(server, 'ttl.events.active', {}).magicule_storm
      if (!entry || Number(entry.e) <= Date.now() || !entry.d) return false
      var region = TtlEvents.regionAt(Math.floor(s.at[0]), Math.floor(s.at[2]))
      return !!region && String(region.key) === String(entry.d.key)
    } catch (e) {
      return false
    }
  },

  baseBand(s) {
    var d = s && s.density
    if (d && d.test) return String(d.test)
    return d && d.band ? String(d.band) : 'normal'
  },

  bandOf(s, server) {
    var b = this.baseBand(s)
    if (server && this.storm(server, s)) {
      var i = this.BANDS.indexOf(b)
      if (i >= 0 && i < this.BANDS.length - 1) b = this.BANDS[i + 1]
    }
    return b
  },

  effect(s, server) {
    return ((this.conf().effects || {})[this.bandOf(s, server)]) || {}
  },

  mult(s, b, server) {
    var m = this.effect(s, server).mult || {}
    return this.num(m[String(b.type)], 1)
  },

  raid(s, server) {
    return this.num(this.effect(s, server).raid, 1)
  },

  // Re-reads a settlement's density when the cache is older than cache_days (or `force`) and its chunks are loaded. Changes
  // s in place; true when it was read.
  refresh(server, key, s, force) {
    var d = s.density || {}
    if (d.test && !force) return false
    var age = Date.now() - Number(d.at || 0)
    if (!force && d.at && age < this.num(this.conf().cache_days, 7) * this.D) return false
    var r = this.read(server, s.dim, s.at[0], s.at[2])
    if (!r) return false
    var before = d.band
    s.density = { mean: r.mean, band: r.band, at: Date.now(), n: r.n }
    if (before !== r.band) TtlSettle.log(s, `Magicule survey: ${r.band} (${r.mean})`)
    return true
  },

  // The world_day step: every settlement's cache, where its chunks happen to be loaded.
  daily(server) {
    var all = TtlSettle.readAll(server)
    var self = this
    var changed = false
    Object.keys(all).forEach(key => (all[key].list || []).forEach(s => {
      try {
        if (self.refresh(server, key, s, false)) changed = true
      } catch (e) {
        console.error(`[ttl] density: ${s.name} not read: ${e}`)
      }
    }))
    if (changed) TtlSettle.saveAll(server, all)
  },

  // `/ttl settle survey`: the band where the soul stands; at a desk of a settlement, that settlement's cache too.
  survey(server, player) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: surveys are for souls in their second life'
    var dim = TtlLife.dimensionOf(player)
    var r = this.read(server, dim, player.getX(), player.getZ())
    if (!r) throw 'unread: the ground around you cannot be read right now (stand still a moment and try again)'
    var cost = TtlEcon.amount(this.conf().survey_cost || { silver: 5 })
    if (!TtlEcon.charge(server, player, cost, 'settle:survey')) throw `funds: a survey costs ${TtlEcon.text(cost)}`
    var at = null
    try {
      at = TtlSettle.deskAt(server, player)
    } catch (e) {
      at = null
    }
    if (at && at.s) {
      var all = TtlSettle.readAll(server)
      TtlSettle.rec(all, at.nat.key).list.forEach(s => {
        if (Number(s.n) !== Number(at.s.n)) return
        var before = s.density && s.density.band
        s.density = { mean: r.mean, band: r.band, at: Date.now(), n: r.n }
        if (before !== r.band) TtlSettle.log(s, `Magicule survey: ${r.band} (${r.mean})`)
      })
      TtlSettle.saveAll(server, all)
    }
    var e = ((this.conf().effects || {})[r.band]) || {}
    var mult = Object.keys(e.mult || {}).map(k => `${(TtlSettle.type(k) || { title: k }).title} x${e.mult[k]}`)
    console.info(`[ttl] density: ${player.username} surveyed ${dim} ${Math.floor(player.getX())} ${Math.floor(player.getZ())}: ${r.band} (mean ${r.mean} of ${r.n} chunks, ${cost} bronze)`)
    return { band: r.band, mean: r.mean, n: r.n, cost: cost, mult: mult, raid: this.num(e.raid, 1), settle: at && at.s ? at.s.name : '' }
  },

  lines(server, key) {
    var self = this
    return TtlSettle.of(server, key).map(s => {
      var d = s.density || {}
      var b = self.bandOf(s, server)
      var e = self.effect(s, server)
      var mult = Object.keys(e.mult || {}).map(k => `${(TtlSettle.type(k) || { title: k }).title} x${e.mult[k]}`)
      var what = d.test ? 'pinned' : d.at ? `mean ${d.mean}, ${Math.max(0, Math.floor((Date.now() - Number(d.at)) / self.D))} d ago` : 'not surveyed yet'
      return `  ${s.name}: ${b}${b !== self.baseBand(s) ? ' (a magicule storm)' : ''} (${what}) · raid weight x${self.num(e.raid, 1)}${mult.length ? ` · ${mult.join(', ')}` : ''}`
    })
  }
}

TtlWorkers.mult((server, key, s, b, job) => TtlDensity.mult(s, b, server))
TtlDay.step(18, 'density', (server, day) => TtlDensity.daily(server))

// Players (Life 2):  /ttl settle survey                          the magicule band where you stand (survey_cost, a sink)
//                    /ttl settle density                         your settlements' bands and what they change
// Ops: /ttl settle density test <player> band thin|normal|rich|saturated|off   pin (or unpin) the first settlement's band
//      /ttl settle density test <player> read                     re-read the first settlement's chunks now (they must be loaded)
//      /ttl settle density expect <player> band <b> | mult <building> <x> | raid <x> | trysurvey ok|<reason> | read <band>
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
      console.info(`[ttl] density: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z0-9]+: /, '')))
      console.info(`[ttl] density: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var first = (s, p) => {
    var n = TtlNations.require(s, p)
    var all = TtlSettle.readAll(s)
    var st = TtlSettle.rec(all, n.key).list[0]
    if (!st) throw 'no settlement'
    return { all: all, s: st, key: n.key }
  }
  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var f = first(s, p)
    if (a[1] === 'band') {
      if (a[2] === 'off') {
        if (f.s.density) delete f.s.density.test
      } else {
        if (TtlDensity.BANDS.indexOf(String(a[2])) < 0) throw `band: ${TtlDensity.BANDS.join(', ')} or off`
        f.s.density = f.s.density || {}
        f.s.density.test = String(a[2])
      }
      TtlSettle.saveAll(s, f.all)
    } else if (a[1] === 'read') {
      if (f.s.density) delete f.s.density.test
      if (!TtlDensity.refresh(s, f.key, f.s, true)) throw 'the chunks around the Town Hall are not loaded'
      TtlSettle.saveAll(s, f.all)
    } else throw 'settle density test <player> band <b>|off | read'
    say(ctx, `density: test ${a.slice(1).join(' ')} done`)
    return 1
  }
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var got
    if (a[1] === 'trysurvey') {
      try {
        TtlDensity.survey(s, p)
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] density: refused: ${e}`)
        got = String(e).split(':')[0]
      }
    } else if (a[1] === 'read') {
      var r = TtlDensity.read(s, TtlLife.dimensionOf(p), p.getX(), p.getZ())
      got = r ? r.band : 'unread'
    } else {
      var st = first(s, p).s
      if (a[1] === 'band') got = TtlDensity.bandOf(st, s)
      else if (a[1] === 'mult') got = String(TtlDensity.mult(st, { type: a[2] }, s))
      else if (a[1] === 'raid') got = String(TtlDensity.raid(st, s))
      else throw 'settle density expect <player> band <b> | mult <building> <x> | raid <x> | trysurvey ok|<reason> | read <band>'
    }
    if (got !== want) throw `density ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `density ${a.join(' ')} as expected`)
    return 1
  }
  event.register(Commands.literal('ttl').then(Commands.literal('settle')
    .then(Commands.literal('survey').executes(own((ctx, p) => {
      var r = TtlDensity.survey(server(ctx), p)
      p.tell(Text.gold(`Magicule survey (${TtlEcon.text(r.cost)}): ${r.band} ground, ${r.mean} magicules on average over ${r.n} chunks.`))
      p.tell(Text.gray(`Raid weight x${r.raid}${r.mult.length ? ` · ${r.mult.join(', ')}` : ''}${r.settle ? ` · recorded for ${r.settle}` : ''}`))
      return 1
    })))
    .then(Commands.literal('density')
      .executes(own((ctx, p) => {
        var s = server(ctx)
        var n = TtlNations.require(s, p)
        p.tell(Text.gold(`Magicule density of ${n.rec.name}'s settlements:`))
        var lines = TtlDensity.lines(s, n.key)
        if (!lines.length) p.tell(Text.gray('  no settlements'))
        lines.forEach(l => p.tell(Text.of(l)))
        return 1
      }))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
