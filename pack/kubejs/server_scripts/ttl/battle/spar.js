// priority: 59
// Calibration spars (GD-B5, world/build/GRAND_DESIGN.md §3.8; data design/data/battle.toml [spar]; driven by
// tools/calibrate_cp.py over RCON). `/ttl battle spar <A> <B> <n>` (ops) runs n real fights with AI on in the closed probe
// cell (the glass-walled Wave 0 platform at [spar] cell, open sea, off the continent: `ttl probe setup` first, with
// TtlBotProbe online): one side spawns gap/2 north of the centre, the other gap/2 south (the ends, the spawn order and the
// targeting order swap every fight; every unit turned to face the centre); every 10 ticks a unit without a
// living target is set on the nearest unit of the other side (mobs of one faction do not fight on their own). A fight ends
// when one side has no unit left (a win) or after max_seconds (a draw, scored 0.5). Every fight writes a row into
// ttl.battle.calib with the predicted p (the same sheets and formula as the auto resolver: ground 1, supplies paid) and the
// result; the dojo (subs/dojo.js) writes its bouts there too. Fight by day: Tensura's orcs do not fight at night (probed
// 26/11/2026), so tools/calibrate_cp.py holds the time at noon for a calibration run; a spar at night measures sleepers.
// A side is a [[force]] id or an inline list "tensura:orc*2+tensura:goblin*3" (npc:<archetype>*n for an Easy NPC enemy).
// API: TtlSpar.start(server, a, b, n, opts) -> {ok, why, id} · status(server) · stop(server) · calib(server) · addCalib(server, row)
// Server persistentData: ttl.battle.spar (JSON session {id, a, b, n, i, wins {a, b, draw}, p, sa, sb, state, t0, fight {t0}, setup}),
// ttl.battle.calib (JSON ring of rows {src, a, b, p, win, secs, hpA, hpB, at}), ttl.battle.spar.loop (the tick's stamp).
const TtlSpar = {
  KEY: 'ttl.battle.spar',
  CALIB: 'ttl.battle.calib',
  LOOP: 'ttl.battle.spar.loop',
  TAG: 'ttl.spar',
  DIM: 'minecraft:overworld',

  conf() {
    return ((TtlData.battle || {}).spar) || {}
  },

  k(name, d) {
    var n = Number(this.conf()[name])
    return isFinite(n) && this.conf()[name] !== undefined ? n : d
  },

  cell() {
    var c = this.conf().cell || [0, 150, -3000]
    return { x: Number(c[0]), y: Number(c[1]), z: Number(c[2]) }
  },

  json(server, key, d) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, key)
      return raw ? JSON.parse(raw) : d
    } catch (e) {
      return d
    }
  },

  put(server, key, v) {
    TtlStore.putRaw(server.persistentData, key, v === null ? '' : JSON.stringify(v))
  },

  // ---- sides ----------------------------------------------------------------------------------------------------------

  // "<force id>" | "tensura:orc*2+npc:bandit*1" -> [{type}|{npc}] (one per unit)
  parse(spec) {
    var f = TtlBattle.force(spec)
    var out = []
    if (f) {
      if (f.boss) throw `${spec} is a boss: never sparred`
      if (f.camp) {
        var c = TtlBattle.campDef(f.camp)
        return TtlBattle.scaleMix(c ? c.mix : {}, Number(c ? c.count : 0))
      }
      ;(f.units || []).forEach(u => { for (var i = 0; i < Number(u.n || 1); i++) out.push(u.npc ? { npc: String(u.npc) } : { type: String(u.type) }) })
      return out
    }
    String(spec).split('+').forEach(part => {
      var m = String(part).match(/^(npc:)?([a-z0-9_]+:?[a-z0-9_/]*)(?:\*(\d+))?$/)
      if (!m) throw `bad side ${part} (a force id or type*n+type*n)`
      var n = Number(m[3] || 1)
      for (var i = 0; i < n; i++) out.push(m[1] ? { npc: m[2] } : { type: m[2] })
    })
    if (!out.length || out.length > 12) throw `a side has 1-12 units (${spec}: ${out.length})`
    return out
  },

  // The side's sheets (frozen into the session; tools/calibrate_cp.py refits the knobs from them) and its CPs.
  sheets(server, units) {
    var cfg = TtlBattle.cfg()
    return units.map(u => {
      var sh = TtlBattle.unitSheet(server, u)
      if (!sh) throw `no sheet for ${u.npc || u.type}`
      var full = TtlBattleFormula.sheet({ hp: sh.hp, atk: sh.atk, arm: sh.arm, ep: sh.ep, role: sh.role }, cfg)
      return { key: String(u.npc || u.type), hp: sh.hp, atk: sh.atk, arm: sh.arm, ep: sh.ep, role: sh.role, cp: full.cp }
    })
  },

  // The auto resolver's own numbers (formula v2: ground 1, supplies paid) over the frozen sheets.
  predict(sa, sb) {
    var cfg = TtlBattle.cfg()
    var fighters = list => list.map(s => TtlBattleFormula.fighter(TtlBattleFormula.sheet({ hp: s.hp, atk: s.atk, arm: s.arm, ep: s.ep, role: s.role }, cfg)))
    return TtlBattleFormula.battle(fighters(sa), fighters(sb), { ground: 1, supply: 'paid' }, { ground: 1, supply: 'paid' }, cfg)
  },

  // ---- the session ----------------------------------------------------------------------------------------------------

  start(server, a, b, n, opts) {
    opts = opts || {}
    var cur = this.json(server, this.KEY, null)
    if (cur && cur.state === 'running') return { ok: false, why: 'busy', text: `spar #${cur.id} is still running (${cur.i} of ${cur.n})` }
    var max = this.k('max_fights', 50)
    if (!(n >= 1 && n <= max)) return { ok: false, why: 'n', text: `n must be 1-${max}` }
    var ua = this.parse(a)
    var ub = this.parse(b)
    var sa = this.sheets(server, ua)
    var sb = this.sheets(server, ub)
    var pr = this.predict(sa, sb)
    var setup = false
    var c = this.cell()
    if (!this.cellReady(server)) return { ok: false, why: 'cell', text: 'the probe cell is not set up (ttlbot spawn TtlBotProbe, ttl probe setup)' }
    TtlCmd.run(server, `execute in ${this.DIM} run forceload add ${c.x} ${c.z}`)
    var id = Number((cur && cur.id) || 0) + 1
    var s = { id: id, a: String(a), b: String(b), ua: ua, ub: ub, n: Number(n), i: 0, wins: { a: 0, b: 0, draw: 0 }, p: pr.p, sA: pr.sA, sB: pr.sB, sa: sa, sb: sb,
      state: 'running', t0: Date.now(), fight: null, setup: setup, src: String(opts.src || 'spar') }
    this.put(server, this.KEY, s)
    console.info(`[ttl] spar: #${id} ${a} (S ${Math.round(pr.sA)}) vs ${b} (S ${Math.round(pr.sB)}): ${n} fights, predicted p ${Math.round(pr.p * 1000) / 1000}`)
    return { ok: true, id: id, p: pr.p }
  },

  cellReady(server) {
    var c = this.cell()
    return TtlCmd.run(server, `execute in ${this.DIM} if block ${c.x} ${c.y - 1} ${c.z} minecraft:smooth_stone`) > 0
  },

  clearCell(server) {
    var c = this.cell()
    TtlCmd.run(server, `kill @e[tag=${this.TAG}]`)
    TtlCmd.run(server, `execute in ${this.DIM} run kill @e[type=minecraft:item,x=${c.x - 12},y=${c.y - 3},z=${c.z - 12},dx=24,dy=10,dz=24]`)
    TtlCmd.run(server, `execute in ${this.DIM} run kill @e[type=minecraft:experience_orb,x=${c.x - 12},y=${c.y - 3},z=${c.z - 12},dx=24,dy=10,dz=24]`)
  },

  // north: the side spawns north of the centre (else south); every unit is turned to face the centre (a mob spawns facing
  // south). tick() alternates the ends and the spawn order every fight (GD-B5 spars of 26/11/2026: three goblins against
  // three won 30 of 30 for side A, the side always summoned first, before this).
  spawnSide(server, units, side, north) {
    var c = this.cell()
    var gap = this.k('gap', 8)
    var self = this
    var n = 0
    units.forEach((u, i) => {
      var x = c.x + ((i % 4) - 1.5) * 2 + 0.5
      var z = c.z + (north ? -1 : 1) * (gap / 2 + Math.floor(i / 4) * 2) + 0.5
      var tags = [self.TAG, `${self.TAG}.${side}`]
      if (u.npc && typeof TtlEnemies !== 'undefined') {
        var e = TtlEnemies.spawnOne(server, { dim: self.DIM, x: x, y: c.y, z: z }, u.npc, null)
        if (e) {
          tags.forEach(t => e.addTag(t))
          n++
        }
      } else if (u.type) {
        var r = TtlCmd.attempt(server, `execute in ${self.DIM} run summon ${u.type} ${x} ${c.y} ${z} {Tags:[${tags.map(t => JSON.stringify(t)).join(',')}],PersistenceRequired:1b}`)
        if (r.result) n++
        else console.warn(`[ttl] spar: could not summon ${u.type}: ${r.error}`)
      }
    })
    TtlCmd.run(server, `execute in ${this.DIM} as @e[tag=${this.TAG}.${side}] at @s run tp @s ~ ~ ~ facing ${c.x + 0.5} ${c.y} ${c.z + 0.5}`)
    return n
  },

  sideOf(server) {
    var out = { a: [], b: [] }
    var self = this
    server.getLevel(this.DIM).getEntities().forEach(e => {
      if (!e.isAlive() || !e.getTags().contains(self.TAG)) return
      if (e.getTags().contains(`${self.TAG}.a`)) out.a.push(e)
      else if (e.getTags().contains(`${self.TAG}.b`)) out.b.push(e)
    })
    return out
  },

  nearest(list, e) {
    var best = null
    var bd = Infinity
    list.forEach(o => {
      var d = Math.pow(o.x - e.x, 2) + Math.pow(o.z - e.z, 2)
      if (d < bd) {
        bd = d
        best = o
      }
    })
    return best
  },

  hpShare(list, sheets) {
    var max = sheets.reduce((s, x) => s + Number(x.hp), 0)
    var now = list.reduce((s, e) => s + Number(e.getHealth()), 0)
    return max > 0 ? Math.round((now / max) * 1000) / 1000 : 0
  },

  tick(server) {
    var s = this.json(server, this.KEY, null)
    if (!s || s.state !== 'running') return
    if (!s.fight) {
      this.clearCell(server)
      // The ends AND the spawn order alternate: the side summoned first ticks first, and in an even fight that alone
      // decided it (three goblins against three: 8 of 8 for whichever side was summoned first, from either end).
      var aFirst = s.i % 2 === 0
      var na = 0
      var nb = 0
      if (aFirst) {
        na = this.spawnSide(server, s.ua, 'a', true)
        nb = this.spawnSide(server, s.ub, 'b', false)
      } else {
        nb = this.spawnSide(server, s.ub, 'b', true)
        na = this.spawnSide(server, s.ua, 'a', false)
      }
      if (!na || !nb) {
        s.state = 'failed'
        s.why = 'the sides could not be summoned'
        this.put(server, this.KEY, s)
        this.finish(server, s)
        return
      }
      s.fight = { t0: Date.now() }
      this.put(server, this.KEY, s)
      return
    }
    var sides = this.sideOf(server)
    var secs = (Date.now() - Number(s.fight.t0)) / 1000
    var res = null
    if (!sides.a.length && !sides.b.length) res = 'draw'
    else if (!sides.b.length) res = 'a'
    else if (!sides.a.length) res = 'b'
    else if (secs >= this.k('max_seconds', 60)) res = 'draw'
    if (res) {
      var row = { src: s.src, a: s.a, b: s.b, p: Math.round(s.p * 10000) / 10000, win: res === 'a' ? 1 : res === 'b' ? 0 : 0.5, secs: Math.round(secs),
        hpA: this.hpShare(sides.a, s.sa), hpB: this.hpShare(sides.b, s.sb), first: s.i % 2 === 0 ? 'a' : 'b', at: Date.now() }
      this.addCalib(server, row)
      s.wins[res === 'a' ? 'a' : res === 'b' ? 'b' : 'draw']++
      s.i++
      s.fight = null
      console.info(`[ttl] spar: #${s.id} fight ${s.i}/${s.n}: ${s.a} vs ${s.b} -> ${res === 'draw' ? 'draw' : `side ${res}`} (p ${Math.round(s.p * 100)}%, ${Math.round(secs)} s, hp left ${row.hpA} / ${row.hpB})`)
      this.clearCell(server)
      if (s.i >= s.n) {
        s.state = 'done'
        this.put(server, this.KEY, s)
        this.finish(server, s)
        return
      }
      this.put(server, this.KEY, s)
      return
    }
    // Targets: a unit without a living enemy target goes for the nearest unit of the other side.
    var self = this
    var aim = (list, other) => list.forEach(e => {
      try {
        var t = e.getTarget ? e.getTarget() : null
        if (!t || !t.isAlive() || !t.getTags().contains(self.TAG)) {
          var n = self.nearest(other, e)
          if (n) e.setTarget(n)
        }
      } catch (err) {
        // an entity that takes no target
      }
    })
    if (s.i % 2 === 0) {
      aim(sides.a, sides.b)
      aim(sides.b, sides.a)
    } else {
      aim(sides.b, sides.a)
      aim(sides.a, sides.b)
    }
  },

  finish(server, s) {
    var c = this.cell()
    this.clearCell(server)
    TtlCmd.run(server, `execute in ${this.DIM} run forceload remove ${c.x} ${c.z}`)
    if (s.setup && typeof TtlProbe !== 'undefined') try { TtlProbe.cleanup(server) } catch (e) { console.error(`[ttl] spar: cell cleanup failed: ${e}`) }
    var obs = s.i ? (s.wins.a + 0.5 * s.wins.draw) / s.i : 0
    console.info(`[ttl] spar: #${s.id} ${s.state}: ${s.a} ${s.wins.a}, ${s.b} ${s.wins.b}, draws ${s.wins.draw} of ${s.i}; predicted ${Math.round(s.p * 100)}%, observed ${Math.round(obs * 100)}%${s.why ? ` (${s.why})` : ''}`)
  },

  stop(server) {
    var s = this.json(server, this.KEY, null)
    if (!s || s.state !== 'running') return false
    s.state = 'stopped'
    s.fight = null
    this.put(server, this.KEY, s)
    this.finish(server, s)
    return true
  },

  status(server) {
    return this.json(server, this.KEY, null)
  },

  calib(server) {
    var c = this.json(server, this.CALIB, [])
    return Array.isArray(c) ? c : []
  },

  addCalib(server, row) {
    var c = this.calib(server)
    c.push(row)
    var max = this.k('calib_size', 2000)
    while (c.length > max) c.shift()
    this.put(server, this.CALIB, c)
  }
}

TtlSpar.started = false
ServerEvents.tick(event => {
  if (TtlSpar.started) return
  TtlSpar.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlSpar.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlSpar.LOOP)) === stamp
  // A session left running by a restart or a reload starts its current fight over.
  try {
    var s = TtlSpar.status(server)
    if (s && s.state === 'running' && s.fight) {
      s.fight = null
      TtlSpar.put(server, TtlSpar.KEY, s)
    }
  } catch (e) {
    console.error(`[ttl] spar: session check failed: ${e}`)
  }
  var loop = () => server.scheduleInTicks(10, () => {
    if (!alive()) return
    try {
      TtlSpar.tick(server)
    } catch (e) {
      console.error(`[ttl] spar: tick failed: ${e}`)
    }
    loop()
  })
  loop()
})

// /ttl battle spar <A> <B> <n> [src] · spar status · spar stop · spar calib [n] [src] · spar clear <src> ·
// spar expect last state|done|p <v> · spar expect last rows <src> <n>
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
      console.info(`[ttl] spar: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var run = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'status') {
      var st = TtlSpar.status(s)
      if (!st) say(ctx, 'spar: {}')
      else say(ctx, `spar: ${JSON.stringify({ id: st.id, a: st.a, b: st.b, n: st.n, i: st.i, wins: st.wins, p: st.p, sA: st.sA, sB: st.sB, sa: st.sa, sb: st.sb, state: st.state })}`)
      return 1
    }
    if (a[0] === 'stop') {
      say(ctx, TtlSpar.stop(s) ? 'spar: stopped' : 'spar: nothing running')
      return 1
    }
    if (a[0] === 'calib') {
      var n = Number(a[1] || 20)
      var rows = TtlSpar.calib(s).filter(r => !a[2] || String(r.src) === a[2])
      say(ctx, `spar calib: ${JSON.stringify(rows.slice(-n))}`)
      return 1
    }
    if (a[0] === 'clear') {
      // clear <src>: the rows of one source (a test's own), never the dojo's or the calibration's by accident
      if (!a[1]) throw 'battle spar clear <src>'
      var keep = TtlSpar.calib(s).filter(r => String(r.src) !== a[1])
      TtlSpar.put(s, TtlSpar.CALIB, keep)
      say(ctx, `spar: rows of ${a[1]} cleared`)
      return 1
    }
    if (a[0] === 'expect') {
      // expect last state <s> | done <n> | rows <src> <n> | p <pct>
      var cur = TtlSpar.status(s) || {}
      var got
      if (a[2] === 'state') got = String(cur.state)
      else if (a[2] === 'done') got = String(cur.i)
      else if (a[2] === 'p') got = String(Math.round(Number(cur.p) * 100))
      else if (a[2] === 'rows') got = String(TtlSpar.calib(s).filter(r => String(r.src) === a[3]).length)
      else throw 'battle spar expect last state|done|p <v> | last rows <src> <n>'
      var want = a[a.length - 1]
      if (got !== want) throw `spar: expected ${a.slice(1).join(' ')}, got ${got}`
      say(ctx, `spar: ${a.slice(1).join(' ')} as expected (${got})`)
      return 1
    }
    var r = TtlSpar.start(s, a[0], a[1], Number(a[2]), { src: a[3] || 'spar' })
    if (!r.ok) throw `spar refused: ${r.why} (${r.text})`
    say(ctx, `spar: #${r.id} started, predicted p ${Math.round(r.p * 100)}%`)
    return 1
  }
  event.register(Commands.literal('ttl')
    .then(Commands.literal('battle')
      .then(Commands.literal('spar').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(run))))))
})
