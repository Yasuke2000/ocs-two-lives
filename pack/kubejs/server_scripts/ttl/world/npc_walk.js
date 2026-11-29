// priority: 80
// NPCs walk instead of teleporting (fix 29/11/2026, Yasuke: "NPCs just teleport instead of walk; have them walk").
// The caravans (market/caravan.js) carried their master along the road with a `tp` every poll (NoAI) and teleported the
// guards to him whenever he was 10 blocks ahead; hired companions and escort clients follow with Easy NPC's FOLLOW
// objective, whose default teleport distance is 12 blocks, so they hopped after every player who walked off.
// This helper drives an NPC's own navigation (PathfinderMob.getNavigation().moveTo, real pathfinding over the ground):
//   TtlWalk.prepare(server, e)                     drop the Easy NPC objectives that steer movement by themselves
//                                                  (random stroll, back to home), so they do not fight the script
//   TtlWalk.go(server, e, x, y, z, bps, opts)      walk towards a point at bps blocks per second: a new path at most
//                                                  every repath_ms (or when
//                                                  the last one is done or the point moved), a stuck detector (no progress
//                                                  for stuck_ms: a short hop towards the point, at most `hops` times, then
//                                                  a teleport only when opts.teleport allows it: the last resort).
//                                                  Returns 'arrived' | 'walk' | 'hop' | 'teleport' | 'stuck' | 'fail'.
//   TtlWalk.tuneFollow(e, type, speed, teleport)   Easy NPC follow objective (FOLLOW_OWNER / FOLLOW_PLAYER): walking speed
//                                                  and the distance at which Easy NPC itself teleports
//   TtlWalk.ground(server, dim, x, z, dflt)        the walking level at a column (heightmap), dflt when unloaded
//   TtlWalk.modFor(e, bps)                         the navigation speed modifier that walks this mob at bps blocks/s
// Speed: a mob's ground speed in blocks per tick is about 2.92 x (movement_speed x modifier)^2 (Mob.setSpeed also sets
// zza, and travel() multiplies them: measured 29/11 on the probe platform, a mule 0.175 x 0.9 -> 0.08 b/t, an Easy NPC
// humanoid 0.6 x 1.1 -> ~0.9 b/t). Easy NPCs have movement_speed 0.6, so a modifier of 1 is a 20 b/s dash: callers ask for
// blocks per second and modFor turns that into this mob's modifier.
// Cheap: the callers only walk entities that exist near a soul (the caravan spawns its entities within spawn_radius of a
// Life 2 soul and removes them 32 blocks farther out; far from souls its position stays simulated from the record).
// Knobs: design/data/market.toml [caravan.walk] (TtlWalk.knobs merges them over the defaults below).
// Test hooks (ops): /ttl walk track <tag> <seconds> (samples every 10 ticks) · /ttl walk expect <tag> gait <maxStep> <minMoved>
// (every tracked entity: each 10-tick step at most maxStep blocks, moved at least minMoved overall, at least 4 samples) ·
// /ttl walk expect <tag> near <x> <z> <r> · /ttl walk expect <tag> teleports <n> (last-resort teleports while tracked) ·
// /ttl walk expect <tag> dump (the samples). Test: tests/ingame/caravans_walk.rcon, companions_walk.rcon.
const TtlWalk = {
  DEFAULTS: { repath_ms: 2500, stuck_ms: 5000, hops: 2, arrive: 1.5, retarget: 2.5 },
  // In memory: uuid -> {tx, ty, tz, pathAt, refX, refZ, refAt, hops, tps}.
  st: {},
  // Test tracking: {tag, until, samples: {uuid: [[x, z]]}, tps: {uuid: n}}.
  tr: null,
  types: undefined,
  navWarned: false,

  knobs() {
    var k = {}
    var w = (TtlData.market && TtlData.market.caravan && TtlData.market.caravan.walk) || {}
    for (var a in this.DEFAULTS) k[a] = w[a] !== undefined ? Number(w[a]) : this.DEFAULTS[a]
    return k
  },

  uuid(e) {
    try {
      return String(e.uuid)
    } catch (x) {
      return ''
    }
  },

  // Easy NPC's ObjectiveType enum, or null (an older Easy NPC: the command fallback is used).
  objectiveTypes() {
    if (this.types !== undefined) return this.types
    try {
      this.types = Java.loadClass('de.markusbordihn.easynpc.data.objective.ObjectiveType')
    } catch (e) {
      console.warn(`[ttl] walk: Easy NPC ObjectiveType not reachable, using the objective command (${e})`)
      this.types = null
    }
    return this.types
  },

  // Removes the objectives that move an Easy NPC on their own. Harmless on a mob that is not an Easy NPC.
  prepare(server, e) {
    if (String(e.type).indexOf('easy_npc:') !== 0) return
    var T = this.objectiveTypes()
    var self = this
    ;['RANDOM_STROLL_AROUND_HOME', 'MOVE_BACK_TO_HOME', 'RANDOM_STROLL', 'WATER_AVOIDING_RANDOM_STROLL', 'RANDOM_STROLL_IN_VILLAGE'].forEach(name => {
      var done = false
      if (T) {
        try {
          var t = T[name]
          // Explicit overloads: Rhino calls these ambiguous (ObjectiveType / ObjectiveDataEntry / String).
          if (t && e['hasObjective(de.markusbordihn.easynpc.data.objective.ObjectiveType)'](t)) e['removeCustomObjective(de.markusbordihn.easynpc.data.objective.ObjectiveType)'](t)
          done = true
        } catch (x) {
          done = false
        }
      }
      if (!done) TtlCmd.run(server, `easy_npc objective ${self.uuid(e)} remove ${name}`)
    })
  },

  // Easy NPC follow objective: speed and its own teleport distance (default 12: the hop players saw). False when it failed.
  tuneFollow(e, type, speed, teleport) {
    var T = this.objectiveTypes()
    if (!T) return false
    try {
      var entry = e['getObjective(de.markusbordihn.easynpc.data.objective.ObjectiveType)'](T[type])
      if (!entry) return false
      // The running goal was built from the old values, and the entry's setters drop its cached goal: take the old goal
      // out of the selector first, then add the entry again (a new goal from the new values).
      e['removeCustomObjective(de.markusbordihn.easynpc.data.objective.ObjectiveDataEntry)'](entry)
      entry.setSpeedModifier(Number(speed))
      entry.setTeleportDistance(Number(teleport))
      e['addOrUpdateCustomObjective(de.markusbordihn.easynpc.data.objective.ObjectiveDataEntry)'](entry)
      return true
    } catch (x) {
      console.warn(`[ttl] walk: tuning ${type} of ${this.uuid(e)} failed: ${x}`)
      return false
    }
  },

  attrHolder: undefined,
  speedAttr(e) {
    try {
      if (this.attrHolder === undefined) this.attrHolder = Java.loadClass('net.minecraft.world.entity.ai.attributes.Attributes').MOVEMENT_SPEED
      return Number(e.getAttributeValue(this.attrHolder))
    } catch (x) {
      return 0.25
    }
  },

  modFor(e, bps) {
    var a = this.speedAttr(e) || 0.25
    return Math.max(0.05, Math.min(3, Math.sqrt(Math.max(0, Number(bps)) / 20 / 2.92) / a))
  },

  heightmap: undefined,
  ground(server, dim, x, z, dflt) {
    try {
      if (this.heightmap === undefined) this.heightmap = Java.loadClass('net.minecraft.world.level.levelgen.Heightmap$Types').MOTION_BLOCKING_NO_LEAVES
      var level = server.getLevel(dim)
      var bx = Math.floor(x)
      var bz = Math.floor(z)
      if (!level || !level.hasChunk(bx >> 4, bz >> 4)) return dflt
      var y = Number(level.getHeight(this.heightmap, bx, bz))
      return y > level.getMinBuildHeight() ? y : dflt
    } catch (e) {
      return dflt
    }
  },

  // Entities that left (despawned caravans, dismissed companions) are forgotten after ten minutes.
  prune(now) {
    var ids = Object.keys(this.st)
    if (ids.length < 64) return
    var self = this
    ids.forEach(id => { if (now - Number(self.st[id].seen || 0) > 600000) delete self.st[id] })
  },

  stop(e) {
    try {
      e.getNavigation().stop()
    } catch (x) {
      // not a PathfinderMob
    }
    delete this.st[this.uuid(e)]
  },

  // One step towards (x, y, z) at bps blocks per second. opts: {teleport: true (a last-resort teleport is allowed), arrive
  // (blocks)}.
  go(server, e, x, y, z, bps, opts) {
    opts = opts || {}
    var speed = this.modFor(e, bps)
    var k = this.knobs()
    var id = this.uuid(e)
    var now = Date.now()
    var s = this.st[id]
    if (!s) {
      this.prune(now)
      s = { tx: x, ty: y, tz: z, pathAt: 0, refX: e.getX(), refZ: e.getZ(), refAt: now, hops: 0, tps: 0 }
      this.st[id] = s
    }
    s.seen = now
    var dx = x - e.getX()
    var dz = z - e.getZ()
    var d = Math.sqrt(dx * dx + dz * dz)
    var arrive = opts.arrive !== undefined ? Number(opts.arrive) : k.arrive
    if (d <= arrive && Math.abs(y - e.getY()) < 3) {
      s.refX = e.getX()
      s.refZ = e.getZ()
      s.refAt = now
      s.hops = 0
      return 'arrived'
    }
    // Progress: a block since the reference point resets the stuck clock.
    var mx = e.getX() - s.refX
    var mz = e.getZ() - s.refZ
    if (mx * mx + mz * mz >= 1) {
      s.refX = e.getX()
      s.refZ = e.getZ()
      s.refAt = now
      s.hops = 0
    } else if (now - s.refAt >= k.stuck_ms) {
      s.refAt = now
      if (s.hops < k.hops) {
        s.hops++
        this.hop(e, dx / d, dz / d)
        s.pathAt = 0
        return 'hop'
      }
      if (opts.teleport) {
        s.hops = 0
        s.tps++
        this.noteTeleport(e)
        e.teleportTo(x, y, z)
        s.refX = x
        s.refZ = z
        console.info(`[ttl] walk: ${e.type} ${id} stuck at ${Math.floor(e.getX())} ${Math.floor(e.getZ())}, put at ${Math.floor(x)} ${Math.floor(y)} ${Math.floor(z)} (last resort)`)
        return 'teleport'
      }
      return 'stuck'
    }
    var tdx = x - s.tx
    var tdz = z - s.tz
    var moved = tdx * tdx + tdz * tdz > k.retarget * k.retarget
    var nav = null
    try {
      nav = e.getNavigation()
    } catch (x2) {
      if (!this.navWarned) console.warn(`[ttl] walk: ${e.type} has no navigation: ${x2}`)
      this.navWarned = true
      return 'fail'
    }
    if (moved || nav.isDone() || now - s.pathAt >= k.repath_ms) {
      s.tx = x
      s.ty = y
      s.tz = z
      s.pathAt = now
      var ok = false
      try {
        ok = !!nav['moveTo(double,double,double,double)'](x, y, z, Number(speed))
      } catch (x3) {
        ok = false
      }
      if (!ok) return 'fail'
    } else {
      // Same path, new pace.
      try {
        nav.setSpeedModifier(Number(speed))
      } catch (x4) {
        // older mappings: the next path carries it
      }
    }
    return 'walk'
  },

  // A short jump towards the point: out of a hole, over a fence post, off a ledge corner. A push, never a teleport.
  hop(e, nx, nz) {
    try {
      // KubeJS's setMotion: Rhino does not see Entity.setDeltaMovement(double, double, double) next to its Vec3 overload.
      e.setMotion(nx * 0.3, 0.45, nz * 0.3)
      e.hurtMarked = true
    } catch (x) {
      console.warn(`[ttl] walk: hop failed: ${x}`)
    }
  },

  // ---- test tracking ----------------------------------------------------------------------------------------------

  noteTeleport(e) {
    if (!this.tr || !e.getTags().contains(this.tr.tag)) return
    var id = this.uuid(e)
    this.tr.tps[id] = (this.tr.tps[id] || 0) + 1
  },

  track(server, tag, seconds) {
    this.tr = { tag: String(tag), until: Date.now() + seconds * 1000, samples: {}, tps: {} }
    var self = this
    var tr = this.tr
    var sample = () => {
      if (self.tr !== tr || Date.now() > tr.until) return
      server.getAllLevels().forEach(level => {
        level.getEntities().forEach(e => {
          if (!e.isAlive() || !e.getTags().contains(tr.tag)) return
          var id = self.uuid(e)
          tr.samples[id] = tr.samples[id] || []
          tr.samples[id].push([e.getX(), e.getZ()])
        })
      })
      server.scheduleInTicks(10, sample)
    }
    sample()
  },

  // 'ok <detail>' or throws what does not hold.
  expect(server, tag, what, a) {
    var tr = this.tr
    if (what === 'near') {
      var x = Number(a[0])
      var z = Number(a[1])
      var r = Number(a[2])
      var best = Infinity
      server.getAllLevels().forEach(level => level.getEntities().forEach(e => {
        if (!e.isAlive() || !e.getTags().contains(String(tag))) return
        var dd = Math.sqrt((e.getX() - x) * (e.getX() - x) + (e.getZ() - z) * (e.getZ() - z))
        if (dd < best) best = dd
      }))
      if (!(best <= r)) throw `walk: no ${tag} within ${r} of ${x} ${z} (nearest ${best === Infinity ? 'none' : best.toFixed(1)})`
      return `${tag} within ${r} of ${x} ${z} (${best.toFixed(1)})`
    }
    if (!tr || tr.tag !== String(tag)) throw `walk: ${tag} is not tracked (/ttl walk track ${tag} <seconds>)`
    if (what === 'dump') {
      return Object.keys(tr.samples).map(id => `${id.substring(0, 8)}: ${tr.samples[id].map(p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ')}`).join(' | ')
    }
    if (what === 'teleports') {
      var n = 0
      Object.keys(tr.tps).forEach(id => { n += tr.tps[id] })
      if (String(n) !== String(a[0])) throw `walk: expected ${a[0]} last-resort teleports of ${tag}, got ${n}`
      return `${tag} teleports ${n}`
    }
    if (what === 'gait') {
      var maxStep = Number(a[0])
      var minMoved = Number(a[1])
      var ids = Object.keys(tr.samples)
      if (ids.length === 0) throw `walk: no ${tag} was sampled`
      var out = []
      ids.forEach(id => {
        var sm = tr.samples[id]
        if (sm.length < 4) throw `walk: ${tag} ${id} has ${sm.length} samples, need 4`
        var worst = 0
        for (var i = 1; i < sm.length; i++) {
          var st = Math.sqrt((sm[i][0] - sm[i - 1][0]) * (sm[i][0] - sm[i - 1][0]) + (sm[i][1] - sm[i - 1][1]) * (sm[i][1] - sm[i - 1][1]))
          if (st > worst) worst = st
        }
        var f = sm[0]
        var l = sm[sm.length - 1]
        var net = Math.sqrt((l[0] - f[0]) * (l[0] - f[0]) + (l[1] - f[1]) * (l[1] - f[1]))
        if (worst > maxStep) throw `walk: ${tag} ${id} jumped ${worst.toFixed(2)} blocks in 10 ticks (max ${maxStep})`
        if (net < minMoved) throw `walk: ${tag} ${id} moved ${net.toFixed(2)} blocks, wanted at least ${minMoved}`
        out.push(`${sm.length} samples, largest step ${worst.toFixed(2)}, moved ${net.toFixed(1)}`)
      })
      return `${tag} gait ok: ${out.join('; ')}`
    }
    throw 'walk expect <tag> gait <maxStep> <minMoved> | near <x> <z> <r> | teleports <n>'
  }
}

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] walk: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  event.register(Commands.literal('ttl').then(Commands.literal('walk').requires(src => src.hasPermission(2))
    .then(Commands.literal('track').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var a = words(ctx)
      TtlWalk.track(ctx.source.getServer(), a[0], Math.max(1, Math.min(600, Number(a[1] || 30))))
      say(ctx, `walk: tracking ${a[0]} for ${a[1] || 30} s`)
      return 1
    }))))
    .then(Commands.literal('expect').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var a = words(ctx)
      say(ctx, `walk: ${TtlWalk.expect(ctx.source.getServer(), a[0], a[1], a.slice(2))}`)
      return 1
    }))))))
})
