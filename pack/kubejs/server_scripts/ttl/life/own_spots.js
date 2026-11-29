// Own-world spots (owner approval 25/11/2026; design/data/own/spots.toml -> TtlData.own_spots, decisions.md 26/11/2026).
// On an own world (life/own_world.js) the Lerfing-era placers are off, so the records the scripts read to find where an NPC,
// a resident or a quest place stands (`ttl.tempest.arrival`, `ttl.build.<name>.corner`, Tempest's base and residents) never
// exist. The registered spots of the hand-built towns stand in for them, and only there: every lookup below returns null
// on any other world (Lerfing, staging), so the placers' records decide as before.
//
//   TtlOwnSpots.npc(server, spotId)        {dim, x, y, z, yaw, surface: false} of an npcs.toml [[spot]], or null
//   TtlOwnSpots.place(server, placeId)     the same for a sidequests.toml [[place]] (its day spot)
//   TtlOwnSpots.inn(server, placeId)       that place's night home
//   TtlOwnSpots.arrival(server, siteId)    a site's arrival point (Tempest's stands in for ttl.tempest.arrival)
//   TtlOwnSpots.arrivalText(server)        "x y z" of Tempest's arrival: the placer's record, else the own spot, else ''
//   TtlOwnSpots.residents(server)          [{id, name, x, y, z, yaw}] of Tempest's residents, or null when not an own world
//   TtlOwnSpots.tribe(server, tribeId)     where a tribes.toml tribe's chief stands (GD-T2 tribes/tribes.js), or null
//   TtlOwnSpots.hasSite(server, id)        true when the own world registers at least one spot for that site (a stand-in
//                                          npcs.toml spot with unless_build = <id> is then off)
// Ops: /ttl spots list [site] | verify [site] | load | unload | mark <npc|place|inn|resident|arrival|tribe> <ref> | unmark
// (verify: ground solid, feet and head free, for every spot in a loaded chunk; load/unload force-load every spot's chunk;
// both only on an own world)
// `mark` resolves through the world's own lookup (placer records on Lerfing, the spots here on an own world) and summons a
// marker tagged ttl.spot and ttl.spot.<kind>.<ref> there, so a test can `execute at` it on either kind of world.
const TtlOwnSpots = {
  DIM: 'minecraft:overworld',
  MARK: 'ttl.spot',
  KINDS: ['npc', 'place', 'inn', 'resident', 'arrival', 'tribe'],
  idx: null,

  sites() {
    return (TtlData.own_spots && TtlData.own_spots.sites) || []
  },

  site(id) {
    var all = this.sites()
    for (var i = 0; i < all.length; i++) {
      if (String(all[i].id) === String(id)) return all[i]
    }
    return null
  },

  on(server) {
    return typeof TtlOwnWorld !== 'undefined' && TtlOwnWorld.on(server)
  },

  key(role, ref) {
    return `${role}:${ref}`
  },

  // {role:ref -> {site, spot}} over every spot with coordinates (arrival is keyed by its site).
  index() {
    if (this.idx) return this.idx
    var out = {}
    var self = this
    this.sites().forEach(site => {
      ;(site.spot || []).forEach(s => {
        if (s.pending !== undefined) return
        var ref = String(s.role) === 'arrival' ? String(site.id) : String(s.ref || s.id)
        out[self.key(String(s.role), ref)] = { site: site, spot: s }
      })
    })
    this.idx = out
    return out
  },

  find(role, ref) {
    return this.index()[this.key(role, ref)] || null
  },

  pos(spot) {
    return { dim: this.DIM, x: Number(spot.x) + 0.5, y: Number(spot.y), z: Number(spot.z) + 0.5, yaw: Number(spot.yaw), surface: false }
  },

  lookup(server, role, ref) {
    if (!this.on(server)) return null
    var hit = this.find(role, ref)
    return hit ? this.pos(hit.spot) : null
  },

  npc(server, spotId) {
    return this.lookup(server, 'npc', String(spotId))
  },

  place(server, placeId) {
    return this.lookup(server, 'place', String(placeId))
  },

  inn(server, placeId) {
    return this.lookup(server, 'inn', String(placeId))
  },

  arrival(server, siteId) {
    return this.lookup(server, 'arrival', String(siteId))
  },

  tribe(server, tribeId) {
    return this.lookup(server, 'tribe', String(tribeId))
  },

  arrivalText(server) {
    var rec = String(server.persistentData.getString('ttl.tempest.arrival') || '')
    if (rec) return rec
    var a = this.arrival(server, 'tempest')
    return a ? `${a.x} ${a.y} ${a.z}` : ''
  },

  residents(server) {
    if (!this.on(server)) return null
    var out = []
    var self = this
    this.sites().forEach(site => {
      ;(site.spot || []).forEach(s => {
        if (String(s.role) !== 'resident' || s.pending !== undefined) return
        var p = self.pos(s)
        out.push({ id: String(s.ref), name: String(s.name || ''), x: p.x, y: p.y, z: p.z, yaw: p.yaw })
      })
    })
    return out
  },

  hasSite(server, id) {
    if (!this.on(server)) return false
    var site = this.site(id)
    return !!(site && (site.spot || []).some(s => s.pending === undefined))
  },

  // ---- staff / tests ------------------------------------------------------------------------------------------------

  // The position `kind ref` has in THIS world, through the same lookup the feature uses; null when it does not resolve.
  resolveAny(server, kind, ref) {
    if (kind === 'npc') {
      if (typeof TtlGuildNpc === 'undefined') return null
      var spot = TtlGuildNpc.spot(ref)
      return spot ? TtlGuildNpc.resolve(server, spot) : null
    }
    if (kind === 'place' || kind === 'inn') {
      if (typeof TtlSidePlaces === 'undefined') return null
      var p = TtlSidePlaces.get(ref)
      if (!p) return null
      if (kind === 'inn') return p.inn ? TtlSidePlaces.resolve(server, p, p.inn) : null
      return TtlSidePlaces.resolve(server, p)
    }
    if (kind === 'resident') {
      if (typeof TtlDomains === 'undefined') return null
      var r = TtlDomains.residents(server).filter(x => x.id === ref)[0]
      return r ? { dim: r.dim, x: r.x, y: r.y, z: r.z } : null
    }
    if (kind === 'tribe') return this.tribe(server, ref)
    if (kind === 'arrival') {
      if (ref !== 'tempest') return this.arrival(server, ref)
      var t = this.arrivalText(server).split(/\s+/).map(Number)
      return t.length === 3 && t.every(n => !isNaN(n)) ? { dim: this.DIM, x: t[0], y: t[1], z: t[2] } : null
    }
    return null
  },

  // Live check of one spot in a loaded chunk: '' when it holds, 'unloaded', else what is wrong.
  problem(server, s) {
    var level = server.getLevel(this.DIM)
    var x = Number(s.x)
    var y = Number(s.y)
    var z = Number(s.z)
    if (!(TtlCmd.run(server, `execute in ${this.DIM} if loaded ${x} ${y} ${z}`) > 0)) return 'unloaded'
    var BlockPos = Java.loadClass('net.minecraft.core.BlockPos')
    var Axis = Java.loadClass('net.minecraft.core.Direction$Axis')
    var at = dy => {
      var bp = new BlockPos(x, y + dy, z)
      var st = level.getBlockState(bp)
      var shape = st.getCollisionShape(level, bp)
      var empty = shape.isEmpty()
      // Carpet and a thin snow layer (at most 3/16 high) are fine to stand in.
      return { id: String(level.getBlock(x, y + dy, z).id), empty: empty, low: empty || Number(shape.max(Axis.Y)) <= 0.1875, dry: st.getFluidState().isEmpty() }
    }
    var g = at(-1)
    var feet = at(0)
    var head = at(1)
    var out = []
    if (g.empty || !g.dry || g.id.indexOf('leaves') >= 0) out.push(`stands on ${g.id}`)
    if (!feet.low || !feet.dry) out.push(`feet in ${feet.id}`)
    if (!head.empty || !head.dry) out.push(`head in ${head.id}`)
    return out.join(', ')
  }
}

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var fail = (ctx, line) => {
    ctx.source.sendSystemMessage(Text.red(`ttl: ${line}`))
    return 0
  }
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] own spots command failed: ${e}`)
      return fail(ctx, `${e}`)
    }
  }
  var server = ctx => ctx.source.getServer()
  var str = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))
  var spotsOf = only => TtlOwnSpots.sites().filter(s => !only || String(s.id) === only)

  var list = only => ctx => {
    var s = server(ctx)
    say(ctx, `own spots (${TtlOwnSpots.on(s) ? 'own world: in force' : 'not an own world: not read'}):`)
    spotsOf(only).forEach(site => {
      var lines = (site.spot || []).map(p => p.pending !== undefined
        ? `${p.id} (${p.role}) pending: ${p.pending}`
        : `${p.id} (${p.role}${p.ref ? ' ' + p.ref : ''}) ${p.x} ${p.y} ${p.z} ${p.facing}`)
      say(ctx, `${site.id}: ${lines.join(' · ')}`)
    })
    return 1
  }

  var verify = only => ctx => {
    var s = server(ctx)
    if (!TtlOwnSpots.on(s)) {
      say(ctx, 'own spots: not an own world, the spots are not read here (nothing to verify)')
      return 1
    }
    var ok = 0
    var bad = 0
    var unloaded = 0
    spotsOf(only).forEach(site => {
      ;(site.spot || []).forEach(p => {
        if (p.pending !== undefined) return
        var why = TtlOwnSpots.problem(s, p)
        if (why === 'unloaded') unloaded++
        else if (why) {
          bad++
          fail(ctx, `own spot ${site.id}.${p.id} at ${p.x} ${p.y} ${p.z}: ${why}`)
        } else ok++
      })
    })
    say(ctx, `own spots: ${ok} ok, ${bad} wrong, ${unloaded} in unloaded chunks (not checked)`)
    return bad ? 0 : 1
  }

  // Force-loads (or releases) the chunk of every registered spot; only on an own world.
  var load = on => ctx => {
    var s = server(ctx)
    if (!TtlOwnSpots.on(s)) {
      say(ctx, 'own spots: not an own world, nothing to load')
      return 1
    }
    var done = {}
    TtlOwnSpots.sites().forEach(site => (site.spot || []).forEach(p => {
      if (p.pending !== undefined) return
      var k = `${Math.floor(Number(p.x) / 16)} ${Math.floor(Number(p.z) / 16)}`
      if (done[k]) return
      done[k] = 1
      TtlCmd.run(s, `execute in ${TtlOwnSpots.DIM} run forceload ${on ? 'add' : 'remove'} ${p.x} ${p.z}`)
    }))
    say(ctx, `own spots: ${Object.keys(done).length} chunk(s) ${on ? 'force-loaded' : 'released'}`)
    return 1
  }

  var mark = ctx => {
    var s = server(ctx)
    var kind = str(ctx, 'kind')
    var ref = str(ctx, 'ref')
    if (TtlOwnSpots.KINDS.indexOf(kind) < 0) return fail(ctx, `kind must be one of ${TtlOwnSpots.KINDS.join(', ')}`)
    var pos = TtlOwnSpots.resolveAny(s, kind, ref)
    if (!pos) return fail(ctx, `${kind} ${ref} does not resolve in this world`)
    var tag = `${TtlOwnSpots.MARK}.${kind}.${ref}`
    TtlCmd.run(s, `kill @e[type=minecraft:marker,tag=${tag}]`)
    var r = TtlCmd.run(s, `execute in ${pos.dim} run summon minecraft:marker ${pos.x} ${pos.y} ${pos.z} {Tags:["${TtlOwnSpots.MARK}","${tag}"]}`)
    if (!(r > 0)) return fail(ctx, `could not summon the marker for ${kind} ${ref} at ${pos.x} ${pos.y} ${pos.z} (chunk not loaded?)`)
    say(ctx, `marked ${kind} ${ref} at ${pos.dim} ${pos.x} ${pos.y} ${pos.z} (tag ${tag})`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('spots')
      .requires(src => src.hasPermission(2))
      .then(Commands.literal('list').executes(logged(list('')))
        .then(Commands.argument('site', Arguments.STRING.create(event)).executes(logged(ctx => list(str(ctx, 'site'))(ctx)))))
      .then(Commands.literal('verify').executes(logged(verify('')))
        .then(Commands.argument('site', Arguments.STRING.create(event)).executes(logged(ctx => verify(str(ctx, 'site'))(ctx)))))
      .then(Commands.literal('load').executes(logged(load(true))))
      .then(Commands.literal('unload').executes(logged(load(false))))
      .then(Commands.literal('mark')
        .then(Commands.argument('kind', Arguments.STRING.create(event))
          .then(Commands.argument('ref', Arguments.STRING.create(event)).executes(logged(mark)))))
      .then(Commands.literal('unmark').executes(logged(ctx => {
        var n = TtlCmd.run(server(ctx), `kill @e[type=minecraft:marker,tag=${TtlOwnSpots.MARK}]`)
        say(ctx, `own spots: ${n} marker(s) removed`)
        return 1
      })))))
})
