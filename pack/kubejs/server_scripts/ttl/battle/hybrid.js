// priority: 59
// Hybrid fights: when a fight is live and when it is auto (GD-B4, world/build/GRAND_DESIGN.md §3.6, GR1 GR5 GR7 GR8; data
// design/data/battle.toml [hybrid] and the [[force]] rows). A fight against a soul's GARRISON (its subordinates at a post: a
// settlement, a banner, a camp of its own) starts through TtlHybrid.start (CL4 raids and SO-W2 banners call it; ops start one
// with `/ttl battle hybrid start`). The side is the owner and the members of the owner's nation.
//   live     a member is within live_radius of the post when the fight starts: the enemy force spawns from its [[force]]
//            row, up to garrison_live garrison units are roused at the post (subs.toml caps garrison_live, GR7), the rest is
//            the RESERVE and steps in one by one as live units go down (the downed rule of subs/guard.js still holds).
//            Won when no enemy is left, lost when no garrison unit and no reserve is left.
//   horn     a member is online but farther away: "The horn sounds at <place>: <force> (S) against your garrison (S), p%.
//            Arrive within 3 minutes to fight in person." A member arriving within live_radius before hornEnd -> live; at
//            hornEnd -> auto. The horn is a stored stamp (GR2): it survives a reload and a restart.
//   auto     the horn ran out (or a caller asked for auto): TtlBattle.fight with the garrison's plan (ground garrison_ground,
//            supplies paid: a garrison is at home), seeded and logged like every auto fight (GR8). Nobody online: a raid
//            does not start (refused 'nobody'), unless the caller allows auto.
//   convert  every member logs out, or stays farther than leave_radius for leave_seconds, during a live fight (or the
//            post's chunk unloads, or the fight ran max_seconds): the current hp of every loaded unit on both sides is
//            written back (hpNow; the last snapshot when nothing is loaded), the enemies despawn, the garrison is stowed and
//            the rest resolves in auto with SUPPLY [cp] supply_logout (0.90). Logging out never improves the odds (§3.6).
// Every fight is a record in ttl.hybrid (a ring of [hybrid] log_size) with its mode, odds, units and the battle id of its
// auto part; console lines "[ttl] hybrid: #<n> mode <horn|live|auto|convert> ...".
// API: TtlHybrid.start(server, {owner, force, at {dim, x, y, z}, place, ground, ids, horn (s), auto, still, nolive}) -> {ok, id,
//      mode, why} · fights(server) · fight(server, ref) · poll(server) · openOf(server, uuid) · lines(f)
//      (`nolive`, CL4: auto at once, no horn and no live entities; still refused when nobody of the side is online)
// Test hooks (ops): start option `still` (NoAI on both sides: nothing moves or strikes, the hp hooks decide), `horn <s>`,
// `/ttl battle hybrid test hornnow <ref>` (the horn runs out now), `hp <ref> a <n> <hp>` / `hp <ref> b <n> <hp>` (health of
// the n-th live garrison unit / enemy), `wipe` (every fight record; the entities of open fights discarded).
// Server persistentData: ttl.hybrid (JSON {seq, list: [fight]}), ttl.hybrid.loop (the poll's stamp).
// fight = {id, o, n, nation, force, title, at {dim, x, y, z}, place, ground, ids, mode, state (open|done), t0, hornEnd, p, sA, sB,
//          live {t, units [ids], reserve [ids], spawned, killed, far}, snap {a {id: hp}, b [{key, hp}], t}, still, battle,
//          pConv, result (won|lost|auto win|auto loss|convert win|convert loss), tEnd}
const TtlHybrid = {
  KEY: 'ttl.hybrid',
  LOOP: 'ttl.hybrid.loop',
  TAG: 'ttl.hybrid',
  ENEMY: 'ttl.hybrid.enemy',

  conf() {
    return ((TtlData.battle || {}).hybrid) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  k(name, d) {
    return this.num(this.conf()[name], d)
  },

  // ---- records --------------------------------------------------------------------------------------------------------

  load(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      if (!Array.isArray(v.list)) v.list = []
      v.seq = Number(v.seq || 0)
      return v
    } catch (e) {
      console.error(`[ttl] hybrid: records unreadable, starting over: ${e}`)
      return { seq: 0, list: [] }
    }
  },

  save(server, v) {
    var max = this.k('log_size', 50)
    var open = v.list.filter(f => f.state === 'open')
    var done = v.list.filter(f => f.state !== 'open')
    while (done.length + open.length > max && done.length) done.shift()
    v.list = done.concat(open).sort((a, b) => a.id - b.id)
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  fights(server) {
    return this.load(server).list
  },

  // id | last | last-<n> (the n-th before the last)
  refIndex(list, ref) {
    var r = String(ref || 'last')
    if (r === 'last') return list.length - 1
    var m = r.match(/^last-(\d+)$/)
    if (m) return list.length - 1 - Number(m[1])
    for (var i = 0; i < list.length; i++) if (Number(list[i].id) === Number(r)) return i
    return -1
  },

  fight(server, ref) {
    var list = this.fights(server)
    var i = this.refIndex(list, ref)
    return i >= 0 && i < list.length ? list[i] : null
  },

  update(server, id, fn) {
    var v = this.load(server)
    var f = null
    v.list.forEach(x => { if (Number(x.id) === Number(id)) f = x })
    if (!f) return null
    fn(f)
    this.save(server, v)
    return f
  },

  log(f, line) {
    console.info(`[ttl] hybrid: #${f.id} ${line}`)
  },

  // ---- the side -------------------------------------------------------------------------------------------------------

  members(server, f) {
    var out = [String(f.o)]
    if (f.nation && typeof TtlNations !== 'undefined') {
      try {
        TtlNations.membersOf(f.nation).forEach(m => { if (out.indexOf(String(m)) < 0) out.push(String(m)) })
      } catch (e) {
        // no party data: the owner alone
      }
    }
    return out
  },

  // Online members of the side: [{p, d}] with d the distance to the post (Infinity in another dimension).
  present(server, f) {
    var out = []
    this.members(server, f).forEach(u => {
      var p = TtlSub.online(server, u)
      if (!p) return
      var d = String(p.level.dimension) === String(f.at.dim) ? Math.sqrt(Math.pow(p.x - f.at.x, 2) + Math.pow(p.y - f.at.y, 2) + Math.pow(p.z - f.at.z, 2)) : Infinity
      out.push({ p: p, d: d })
    })
    return out
  },

  tellSide(server, f, text, color) {
    this.present(server, f).forEach(m => m.p.tell((color || Text.gold)(text)))
  },

  // ---- start ----------------------------------------------------------------------------------------------------------

  start(server, o) {
    var f0 = TtlBattle.force(o.force)
    if (!f0) return { ok: false, why: 'unknown', text: `No force ${o.force}.` }
    if (f0.boss) return { ok: false, why: 'refused', text: `${f0.title} is not fought by the numbers.` } // X14
    var uuid = String(o.owner)
    var nation = null
    try {
      var op = TtlSub.online(server, uuid)
      var n = op && typeof TtlNations !== 'undefined' ? TtlNations.of(server, op) : null
      nation = n ? String(n.key) : (o.nation ? String(o.nation) : null)
    } catch (e) {
      nation = o.nation ? String(o.nation) : null
    }
    var ground = this.num(o.ground, this.k('garrison_ground', 1.1))
    var plan = TtlBattle.planFor(server, uuid, f0.id, { ids: o.ids, ground: ground, supply: 'paid' })
    if (!plan.ok) return { ok: false, why: plan.why, text: plan.text }
    var v = this.load(server)
    if (v.list.some(x => x.state === 'open' && String(x.o) === uuid)) return { ok: false, why: 'busy', text: 'Your garrison is already fighting.' }
    var id = v.seq + 1
    v.seq = id
    var f = {
      id: id, o: uuid, n: String(o.name || TtlNations.nameOfId(server, uuid)), nation: nation, force: String(f0.id), title: String(f0.title),
      at: { dim: String(o.at.dim || 'minecraft:overworld'), x: Number(o.at.x), y: Number(o.at.y), z: Number(o.at.z) },
      place: String(o.place || `${Math.floor(o.at.x)} ${Math.floor(o.at.y)} ${Math.floor(o.at.z)}`), ground: ground,
      ids: plan.a.map(u => Number(u.id)), mode: '', state: 'open', t0: Date.now(), hornEnd: 0, p: plan.p, sA: Math.round(plan.sA), sB: Math.round(plan.sB),
      live: null, snap: null, still: !!o.still, battle: 0, pConv: null, result: ''
    }
    var near = this.present(server, f)
    var r = this.k('live_radius', 64)
    // CL4 (Wave 6a): `nolive` = fought by the numbers at once (a force of Easy NPC enemies: their live AI does not match the
    // formula, settle/defence.js); a member of the side must still be online (GR5) unless the caller allows auto.
    if (o.nolive) {
      if (!near.length && !o.auto) return { ok: false, why: 'nobody', text: 'Nobody of that side is online: a raid does not start (GR5).' }
      f.nolive = true
      v.list.push(f)
      this.save(server, v)
      this.goAuto(server, f.id, 'fought by the numbers')
      return { ok: true, id: id, mode: 'auto' }
    }
    if (near.some(m => m.d <= r)) {
      v.list.push(f)
      this.save(server, v)
      this.goLive(server, f.id, 'a member at the post')
      return { ok: true, id: id, mode: 'live' }
    }
    if (near.length) {
      var secs = this.num(o.horn, this.k('horn_seconds', 180))
      f.mode = 'horn'
      f.hornEnd = Date.now() + secs * 1000
      v.list.push(f)
      this.save(server, v)
      this.log(f, `mode horn: ${f.n}'s garrison (${f.ids.length}, S ${f.sA}) vs ${f.force} (S ${f.sB}) at ${f.place}, p ${Math.round(f.p * 100)}%, ${secs} s`)
      var mins = secs >= 60 && secs % 60 === 0 ? `${secs / 60} minute${secs === 60 ? '' : 's'}` : `${secs} seconds`
      this.tellSide(server, f, `The horn sounds at ${f.place}: ${f.title} (${f.sB}) against your garrison (${f.sA}), ${Math.round(f.p * 100)}%. Arrive within ${mins} to fight in person.`, Text.gold)
      return { ok: true, id: id, mode: 'horn' }
    }
    if (!o.auto) return { ok: false, why: 'nobody', text: 'Nobody of that side is online: a raid does not start (GR5).' }
    v.list.push(f)
    this.save(server, v)
    this.goAuto(server, f.id, 'nobody online')
    return { ok: true, id: id, mode: 'auto' }
  },

  // ---- auto -----------------------------------------------------------------------------------------------------------

  goAuto(server, id, why) {
    var f = this.fight(server, id)
    if (!f || f.state !== 'open') return null
    var plan = TtlBattle.planFor(server, f.o, f.force, { ids: f.ids, ground: f.ground, supply: 'paid' })
    if (!plan.ok) {
      this.update(server, id, x => {
        x.mode = 'auto'
        x.state = 'done'
        x.result = `no fight (${plan.why})`
        x.tEnd = Date.now()
      })
      this.log(f, `mode auto: no fight (${plan.text})`)
      return null
    }
    var r = TtlBattle.fight(server, f.o, plan, { name: f.n, why: `hybrid #${id} auto` })
    var g = this.update(server, id, x => {
      x.mode = 'auto'
      x.state = 'done'
      x.battle = r.id
      x.pAuto = plan.p
      x.result = r.out.win ? 'auto win' : 'auto loss'
      x.tEnd = Date.now()
    })
    this.log(g, `mode auto (${why}): battle #${r.id}, p ${Math.round(plan.p * 100)}% (horn said ${Math.round(f.p * 100)}%) -> ${r.out.win ? 'win' : 'loss'}`)
    this.tellSide(server, g, `The garrison at ${g.place} fought without you: ${r.out.win ? 'held' : 'beaten'} (${Math.round(plan.p * 100)}%, battle #${r.id}).`, r.out.win ? Text.gold : Text.red)
    this.note(server, g, r.out.win ? 'held without you' : 'was beaten without you')
    return r
  },

  note(server, f, what) {
    if (typeof TtlAway === 'undefined') return
    try {
      TtlAway.note(server, f.o, 'battle', { name: `The garrison at ${f.place}`, what: `${what} against ${f.title}` }, { key: `hybrid:${f.id}` })
    } catch (e) {
      console.error(`[ttl] hybrid: away note failed: ${e}`)
    }
  },

  // ---- live -----------------------------------------------------------------------------------------------------------

  level(server, f) {
    return server.getLevel(f.at.dim)
  },

  loaded(server, f) {
    return TtlCmd.run(server, `execute in ${f.at.dim} if loaded ${Math.floor(f.at.x)} ${Math.floor(f.at.y)} ${Math.floor(f.at.z)}`) > 0
  },

  ftag(f) {
    return `${this.TAG}.${f.id}`
  },

  // Rouses one garrison entry at the post (not at a player: no retinue cap, the garrison cap of GR7 instead). True when an
  // entity stands.
  rouseAt(server, f, entryId, slot) {
    var sp = this.k('spawn_spread', 3)
    var pos = { dim: f.at.dim, x: f.at.x + ((slot % 3) - 1) * sp + 0.5, y: Math.floor(f.at.y), z: f.at.z - Math.floor(slot / 3) * 2 + 0.5 }
    var e = this.summonEntry(server, f.o, entryId, pos, [this.TAG, this.ftag(f)], f.still, { garrison: f.id })
    if (e && !f.still && typeof TtlSubOrders !== 'undefined') try { TtlSubOrders.call(server, e, 'setAggressive', '{Behaviour:2}') } catch (err) { /* it fights back anyway */ }
    return !!e
  },

  // Summons a resting roster entry at a position with extra tags (GD-B4 garrisons, GD-T4 dojo bouts): from its stowed NBT,
  // or, for a fixture record without NBT (`ttl sub test <p> fake`), fresh from its type with its base sheet as attributes.
  // The record turns awake (with `mark` fields merged in). Returns the entity or null.
  summonEntry(server, ownerUuid, entryId, pos, extraTags, still, mark) {
    var rec = TtlSub.record(server, ownerUuid)
    var x = TtlSub.entry(rec, entryId)
    if (!x || x.st === 'awake' || x.st === 'fallen' || x.st === 'away' || (x.st === 'injured' && Number(x.until) > Date.now())) return null
    if (TtlSub.countTagged(server, x.id) > 0) return null
    var tags = [TtlSub.TAG, `ttl.sub.o.${ownerUuid}`, `ttl.sid.${x.id}`].concat(extraTags || [])
    var nbt = x.nbt ? TtlSub.withTags(x.nbt, tags) : `{Tags:[${tags.map(t => JSON.stringify(t)).join(',')}],PersistenceRequired:1b${still ? ',NoAI:1b' : ''}}`
    if (x.nbt && still) nbt = nbt.replace(/^\{/, '{NoAI:1b,')
    TtlSub.rousing = Number(x.id)
    try {
      TtlCmd.run(server, `execute in ${pos.dim} run summon ${x.type} ${pos.x} ${pos.y} ${pos.z} ${nbt}`)
    } finally {
      TtlSub.rousing = 0
    }
    var e = null
    server.getLevel(pos.dim).getEntities().forEach(c => { if (!e && c.getTags().contains(`ttl.sid.${x.id}`)) e = c })
    if (!e) return null
    var sel = TtlSub.sel(x.id)
    if (!x.nbt && x.sheet) {
      TtlCmd.run(server, `attribute ${sel} minecraft:generic.max_health base set ${Number(x.sheet.hp)}`)
      TtlCmd.run(server, `attribute ${sel} minecraft:generic.attack_damage base set ${Number(x.sheet.atk)}`)
      TtlCmd.run(server, `attribute ${sel} minecraft:generic.armor base set ${Number(x.sheet.arm)}`)
      if (x.tname) TtlCmd.run(server, `data merge entity ${sel} {CustomName:'${JSON.stringify(String(x.tname))}'}`)
    }
    var owner = TtlSub.online(server, ownerUuid)
    try {
      if (x.tname && !TtlSub.tname(e) && x.nbt) TtlCmd.run(server, `tensura edit owner ${sel} name set ${x.tname}`)
      if (owner && TtlSub.powner(e) !== String(ownerUuid)) TtlCmd.run(server, `tensura edit owner ${sel} permanent set ${owner.username}`)
    } catch (err) {
      // a fixture of another type: the tags make it ours
    }
    rec = TtlSub.record(server, ownerUuid)
    x = TtlSub.entry(rec, entryId)
    if (typeof TtlSubStance !== 'undefined') try { TtlSubStance.apply(server, x, e) } catch (err) { console.error(`[ttl] hybrid: modifiers of #${x.id} failed: ${err}`) }
    try {
      var max = Number(e.getMaxHealth())
      e.setHealth(x.hpNow ? Math.min(Number(x.hpNow), max) : max)
    } catch (err) {
      // health as summoned
    }
    x.e = String(e.uuid)
    x.st = 'awake'
    x.nbt = x.nbt || ''
    x.moved = Date.now()
    x.dim = String(pos.dim)
    x.x = Math.floor(pos.x)
    x.y = Math.floor(pos.y)
    x.z = Math.floor(pos.z)
    Object.keys(mark || {}).forEach(k => { x[k] = mark[k] })
    TtlSub.save(server, ownerUuid, rec)
    return e
  },

  // The force's units as a list of {npc} / {type} (a camp: its mix at the current stock).
  enemyUnits(server, f0) {
    var st = TtlBattle.stockOf(server, f0)
    var list = []
    if (f0.camp) {
      var c = TtlBattle.campDef(f0.camp)
      list = TtlBattle.scaleMix(c ? c.mix : {}, st.stock)
    } else (f0.units || []).forEach(u => { for (var i = 0; i < Number(u.n || 1); i++) list.push(u.npc ? { npc: u.npc } : { type: u.type }) })
    if (f0.stock !== undefined || f0.camp) list = list.slice(0, Math.max(0, st.stock))
    return list
  },

  spawnEnemies(server, f) {
    var f0 = TtlBattle.force(f.force)
    var list = this.enemyUnits(server, f0)
    var gap = this.k('enemy_gap', 8)
    var sp = this.k('spawn_spread', 3)
    var n = 0
    var self = this
    list.forEach((u, i) => {
      var px = f.at.x + ((i % 3) - 1) * sp + 0.5
      var pz = f.at.z + gap + Math.floor(i / 3) * 2 + 0.5
      var tags = [self.ENEMY, self.TAG, self.ftag(f), `ttl.hybrid.key.${String(u.npc || u.type).replace(/[^a-z0-9_]/g, '_')}`]
      var e = null
      if (u.npc && typeof TtlEnemies !== 'undefined') {
        e = TtlEnemies.spawnOne(server, { dim: f.at.dim, x: px, y: Math.floor(f.at.y), z: pz, level: self.level(server, f) }, u.npc, null)
        if (e) tags.forEach(t => e.addTag(t))
        if (e && f.still) TtlCmd.run(server, `data merge entity ${e.uuid} {NoAI:1b}`)
      } else if (u.type) {
        var nbt = `{Tags:[${tags.map(t => JSON.stringify(t)).join(',')}],PersistenceRequired:1b${f.still ? ',NoAI:1b' : ''}}`
        var r = TtlCmd.attempt(server, `execute in ${f.at.dim} run summon ${u.type} ${px} ${Math.floor(f.at.y)} ${pz} ${nbt}`)
        if (r.result) e = true
        else console.warn(`[ttl] hybrid: #${f.id} could not summon ${u.type}: ${r.error}`)
      }
      if (e) n++
    })
    return n
  },

  goLive(server, id, why) {
    var f = this.fight(server, id)
    if (!f || f.state !== 'open') return
    var cap = Math.min(this.k('garrison_live', 6), TtlSub.num(TtlSub.part('caps').garrison_live, 6))
    var plan = TtlBattle.planFor(server, f.o, f.force, { ids: f.ids, ground: f.ground, supply: 'paid' })
    var ids = plan.ok ? plan.a.map(u => Number(u.id)) : []
    var units = []
    var self = this
    ids.forEach(eid => {
      if (units.length >= cap) return
      if (self.rouseAt(server, f, eid, units.length)) units.push(eid)
    })
    var reserve = ids.filter(x => units.indexOf(x) < 0)
    var spawned = units.length ? this.spawnEnemies(server, f) : 0
    var g = this.update(server, id, x => {
      x.mode = 'live'
      x.live = { t: Date.now(), units: units, reserve: reserve, spawned: spawned, killed: 0, far: 0 }
      if (plan.ok) {
        x.p = plan.p
        x.sA = Math.round(plan.sA)
        x.sB = Math.round(plan.sB)
      }
    })
    this.log(g, `mode live (${why}): ${units.length} garrison units at ${f.place}, ${reserve.length} in reserve, ${spawned} of ${f.force} spawned, p ${Math.round(g.p * 100)}%`)
    if (!units.length || !spawned) {
      this.discard(server, g)
      this.update(server, id, x => { x.mode = 'live'; x.live.units = []; x.live.reserve = [] })
      this.goAuto(server, id, 'nothing could stand at the post')
      return
    }
    this.tellSide(server, g, `To arms at ${g.place}: ${g.title} attacks. Your garrison stands (${units.length}, ${reserve.length} in reserve).`, Text.gold)
  },

  // Live entities of a fight: {a: [{id, e}], b: [e]}.
  liveEntities(server, f) {
    var a = []
    var b = []
    var tag = this.ftag(f)
    var self = this
    var lvl = this.level(server, f)
    if (!lvl) return { a: a, b: b }
    lvl.getEntities().forEach(e => {
      if (!e.isAlive() || !e.getTags().contains(tag)) return
      if (e.getTags().contains(self.ENEMY)) b.push(e)
      else {
        var sid = TtlSub.sidOf(e)
        if (sid) a.push({ id: Number(sid), e: e })
      }
    })
    return { a: a, b: b }
  },

  keyOf(e) {
    var out = ''
    e.getTags().forEach(t => {
      var s = String(t)
      if (s.indexOf('ttl.hybrid.key.') === 0) out = s.substring(15)
    })
    return out
  },

  unitKey(f0, key) {
    var out = null
    ;(f0.units || []).forEach(u => { if (String(u.npc || u.type).replace(/[^a-z0-9_]/g, '_') === key) out = u })
    if (!out && f0.camp) {
      var c = TtlBattle.campDef(f0.camp)
      Object.keys((c && c.mix) || {}).forEach(k => { if (k.replace(/[^a-z0-9_]/g, '_') === key) out = { npc: k } })
    }
    return out
  },

  snapshot(server, f, ents) {
    var a = {}
    ents.a.forEach(u => { a[String(u.id)] = Number(u.e.getHealth()) })
    var self = this
    var b = ents.b.map(e => ({ key: self.keyOf(e), hp: Number(e.getHealth()) }))
    return { a: a, b: b, t: Date.now() }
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

  // One live tick: targets, reserve, the end, conversion.
  tickLive(server, f) {
    if (!this.loaded(server, f)) {
      this.convert(server, f.id, 'the post is not loaded')
      return
    }
    var ents = this.liveEntities(server, f)
    var snap = this.snapshot(server, f, ents)
    var present = this.present(server, f)
    var now = Date.now()
    var far = present.length && !present.some(m => m.d <= this.k('leave_radius', 96))
    if (!present.length) {
      this.update(server, f.id, x => { x.snap = snap })
      this.convert(server, f.id, 'every member logged out')
      return
    }
    if (now - Number(f.live.t) > this.k('max_seconds', 900) * 1000) {
      this.update(server, f.id, x => { x.snap = snap })
      this.convert(server, f.id, 'the fight ran too long')
      return
    }
    var farSince = far ? (f.live.far || now) : 0
    if (far && now - farSince >= this.k('leave_seconds', 15) * 1000) {
      this.update(server, f.id, x => { x.snap = snap })
      this.convert(server, f.id, 'every member left the post')
      return
    }
    // The reserve steps in, one per tick, as live units go down.
    var standing = ents.a.map(u => u.id)
    var units = f.live.units.filter(id => standing.indexOf(Number(id)) >= 0)
    var reserve = f.live.reserve.slice()
    var cap = Math.min(this.k('garrison_live', 6), TtlSub.num(TtlSub.part('caps').garrison_live, 6))
    if (units.length < cap && reserve.length) {
      var next = reserve.shift()
      if (this.rouseAt(server, f, next, units.length)) {
        units.push(next)
        this.log(f, `reserve #${next} steps in`)
      }
    }
    var killed = Math.max(0, Number(f.live.spawned) - ents.b.length)
    this.update(server, f.id, x => {
      x.snap = snap
      x.live.units = units
      x.live.reserve = reserve
      x.live.killed = killed
      x.live.far = farSince
    })
    if (!ents.b.length) {
      this.endLive(server, f.id, true)
      return
    }
    if (!ents.a.length && !reserve.length && !units.length) {
      this.endLive(server, f.id, false)
      return
    }
    if (f.still) return
    // Targets: every enemy on the nearest garrison unit, every garrison unit on the nearest enemy.
    var self = this
    var aEs = ents.a.map(u => u.e)
    ents.b.forEach(e => {
      try {
        var t = e.getTarget ? e.getTarget() : null
        if (!t || !t.isAlive() || !t.getTags().contains(self.ftag(f))) {
          var n = self.nearest(aEs, e)
          if (n) e.setTarget(n)
        }
      } catch (err) {
        // an entity that takes no target
      }
    })
    aEs.forEach(e => {
      try {
        var t = e.getTarget ? e.getTarget() : null
        if (!t || !t.isAlive()) {
          var n = self.nearest(ents.b, e)
          if (n) e.setTarget(n)
        }
      } catch (err) {
        // it follows its owner's orders
      }
    })
  },

  // Stows a garrison entry (a fixture without NBT keeps its record sheet: its entity is only discarded).
  stowUnit(server, f, eid, e) {
    this.stowEntry(server, f.o, eid, e, `hybrid #${f.id}`)
  },

  // Stows a roster entry summoned by summonEntry (GD-B4, GD-T4): a fixture without NBT keeps its record sheet (its entity is
  // only discarded); a real one goes through TtlSub.stow.
  stowEntry(server, owner, eid, e, why) {
    var f = { o: owner, id: why }
    var rec = TtlSub.record(server, f.o)
    var x = TtlSub.entry(rec, eid)
    if (!x || x.st !== 'awake') return
    if (x.fake && !x.nbt) {
      x.hpNow = e ? Number(e.getHealth()) : x.hpNow
      x.st = 'stowed'
      x.moved = Date.now()
      delete x.garrison
      delete x.bout
      TtlSub.save(server, f.o, rec)
      if (e) e.discard()
      return
    }
    delete x.garrison
    delete x.bout
    TtlSub.save(server, f.o, rec)
    var r = TtlSub.stow(server, f.o, eid, { force: true, why: String(why) })
    if (!r.ok) {
      console.warn(`[ttl] hybrid: ${why}: #${eid} could not be stowed (${r.why}): the record is set stowed`)
      rec = TtlSub.record(server, f.o)
      x = TtlSub.entry(rec, eid)
      if (x && x.st === 'awake') {
        x.st = x.nbt || x.fake ? 'stowed' : x.st
        TtlSub.save(server, f.o, rec)
      }
    }
  },

  discard(server, f) {
    var ents = this.liveEntities(server, f)
    var self = this
    ents.a.forEach(u => self.stowUnit(server, f, u.id, u.e))
    ents.b.forEach(e => {
      try {
        if (typeof TtlEnemies !== 'undefined' && TtlEnemies.isEnemy(e)) TtlEnemies.remove(server, e)
        else e.discard()
      } catch (err) {
        e.discard()
      }
    })
    // Records left awake by this fight whose entity is gone (an unloaded post): back to stowed.
    var rec = TtlSub.record(server, f.o)
    var changed = false
    rec.list.forEach(x => {
      if (Number(x.garrison) === Number(f.id) && x.st === 'awake') {
        if (f.snap && f.snap.a && f.snap.a[String(x.id)] !== undefined) x.hpNow = Number(f.snap.a[String(x.id)])
        x.st = x.nbt || x.fake ? 'stowed' : x.st
        delete x.garrison
        changed = true
      }
    })
    if (changed) TtlSub.save(server, f.o, rec)
  },

  endLive(server, id, won) {
    var f = this.fight(server, id)
    if (!f || f.state !== 'open') return
    this.discard(server, f)
    var f0 = TtlBattle.force(f.force)
    var killed = won ? Number(f.live.spawned) : Number(f.live.killed || 0)
    try {
      TtlBattle.takeStock(server, f0, { killed: killed, routed: won })
    } catch (e) {
      console.error(`[ttl] hybrid: stock after #${id} failed: ${e}`)
    }
    var g = this.update(server, id, x => {
      x.state = 'done'
      x.result = won ? 'won' : 'lost'
      x.tEnd = Date.now()
    })
    this.log(g, `live ${won ? 'won' : 'lost'} at ${g.place}: ${killed} of ${g.live.spawned} enemies beaten`)
    this.tellSide(server, g, won ? `${g.place} holds: ${g.title} is beaten.` : `${g.place} has fallen to ${g.title}.`, won ? Text.gold : Text.red)
    this.note(server, g, won ? 'held' : 'was beaten')
  },

  // Live -> auto from the current hp (§3.6 convert).
  convert(server, id, why) {
    var f = this.fight(server, id)
    if (!f || f.state !== 'open' || f.mode !== 'live') return null
    var ents = this.liveEntities(server, f)
    var snap = ents.a.length || ents.b.length ? this.snapshot(server, f, ents) : (f.snap || { a: {}, b: [], t: 0 })
    if (ents.a.length || ents.b.length) this.update(server, id, x => { x.snap = snap })
    f = this.fight(server, id)
    // hpNow written back (the stow reads the entity; the snapshot stands in for an unloaded one).
    this.discard(server, f)
    var cfg = TtlBattle.cfg()
    var f0 = TtlBattle.force(f.force)
    var a = []
    TtlSub.list(server, f.o).forEach(x => {
      if (f.ids.indexOf(Number(x.id)) < 0 || !TtlBattle.eligible(x, Date.now())) return
      if (x.pair && x.pair.as === 'rider') return
      a.push(TtlBattle.unitOf(x))
    })
    var b = []
    snap.b.forEach(s => {
      var u = TtlHybrid.unitKey(f0, s.key)
      var sh = u ? TtlBattle.unitSheet(server, u) : null
      if (!sh) return
      var full = TtlBattleFormula.sheet({ hp: sh.hp, atk: sh.atk, arm: sh.arm, ep: sh.ep, role: sh.role, hpNow: s.hp }, cfg)
      b.push({ key: String(u.npc || u.type), cp: full.cp, hp: full.hpNow, arm: full.arm, atk: full.atk, rate: full.rate, aura: full.aura, role: full.role })
    })
    if (!a.length || !b.length) {
      var won = !b.length && a.length > 0
      this.update(server, id, x => {
        x.mode = 'convert'
        x.state = 'done'
        x.result = won ? 'convert win' : 'convert loss'
        x.tEnd = Date.now()
      })
      this.log(f, `mode convert (${why}): nothing left to fight (${a.length} garrison, ${b.length} enemies) -> ${won ? 'win' : 'loss'}`)
      return null
    }
    var fight = TtlBattleFormula.battle(a, b, { ground: f.ground, supply: 'logout' }, { ground: TtlBattle.num(f0.ground, 1) }, cfg) // formula v2
    var sA = fight.sA
    var sB = fight.sB
    var p = fight.p
    var plan = { ok: true, force: String(f0.id), title: String(f0.title), ctx: String(f0.context || 'normal'), a: a, b: b, sA: sA, sB: sB, p: p, cost: 0, groundA: f.ground,
      supply: 'logout', lead: false, hours: 0, stock: b.length, owner: f.o, cpA: a.reduce((s, u) => s + u.cp, 0), cpB: b.reduce((s, u) => s + u.cp, 0) }
    var liveKilled = Number(f.live && f.live.killed || 0)
    if (liveKilled) try { TtlBattle.takeStock(server, f0, { killed: liveKilled, routed: false }) } catch (e) { console.error(`[ttl] hybrid: live losses of #${id} failed: ${e}`) }
    var r = TtlBattle.fight(server, f.o, plan, { name: f.n, why: `hybrid #${id} convert` })
    var g = this.update(server, id, x => {
      x.mode = 'convert'
      x.state = 'done'
      x.battle = r.id
      x.pConv = p
      x.sConv = [Math.round(sA), Math.round(sB)]
      x.result = r.out.win ? 'convert win' : 'convert loss'
      x.tEnd = Date.now()
    })
    this.log(g, `mode convert (${why}): ${a.length} garrison (S ${Math.round(sA)}, supplies x${cfg.supply_logout}) vs ${b.length} left (S ${Math.round(sB)}), p ${Math.round(p * 100)}% from hpNow -> battle #${r.id} ${r.out.win ? 'win' : 'loss'}`)
    this.note(server, g, r.out.win ? 'held after you left' : 'was beaten after you left')
    return r
  },

  // ---- the poll -------------------------------------------------------------------------------------------------------

  poll(server) {
    var self = this
    this.fights(server).filter(f => f.state === 'open').forEach(f => {
      try {
        if (f.mode === 'horn') {
          var r = self.k('live_radius', 64)
          if (self.present(server, f).some(m => m.d <= r)) self.goLive(server, f.id, 'a member answered the horn')
          else if (Date.now() >= Number(f.hornEnd)) self.goAuto(server, f.id, 'the horn ran out')
        } else if (f.mode === 'live') self.tickLive(server, f)
      } catch (e) {
        console.error(`[ttl] hybrid: #${f.id} tick failed: ${e}`)
      }
    })
  },

  openOf(server, uuid) {
    return this.fights(server).filter(f => f.state === 'open' && (String(f.o) === String(uuid) || this.members(server, f).indexOf(String(uuid)) >= 0))
  },

  lines(f) {
    var left = f.mode === 'horn' ? Math.max(0, Math.round((Number(f.hornEnd) - Date.now()) / 1000)) : 0
    var out = [`#${f.id} ${f.place}: ${f.title} (S ${f.sB}) vs ${f.n}'s garrison (S ${f.sA}) · ${Math.round(Number(f.p) * 100)}% · ${f.mode}${f.mode === 'horn' ? `, ${left} s left` : ''}${f.state === 'done' ? ` · ${f.result}` : ''}`]
    if (f.live) out.push(`  live: ${f.live.units.length} standing, ${f.live.reserve.length} in reserve, ${f.live.killed} of ${f.live.spawned} enemies beaten`)
    if (f.battle) out.push(`  battle #${f.battle}${f.pConv !== null && f.pConv !== undefined ? ` (converted at ${Math.round(Number(f.pConv) * 100)}%)` : ''}`)
    return out
  },

  wipe(server) {
    var self = this
    this.fights(server).forEach(f => {
      if (f.state === 'open') self.discard(server, f)
    })
    server.persistentData.putString(this.KEY, '')
  }
}

// The poll starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlHybrid.started = false
ServerEvents.tick(event => {
  if (TtlHybrid.started) return
  TtlHybrid.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlHybrid.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlHybrid.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(TtlHybrid.k('poll_ticks', 20), () => {
    if (!alive()) return
    try {
      TtlHybrid.poll(server)
    } catch (e) {
      console.error(`[ttl] hybrid: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

// Commands: /ttl battle horn (a soul's open fights) and the ops hooks.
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
      console.info(`[ttl] hybrid: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var playerNamed = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }

  // start <player> <force> <x> <y> <z> [ground <g>] [horn <s>] [still] [auto] [ids <a,b,..>] [place <word>]
  var start = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = playerNamed(s, a[0])
    var o = { owner: TtlLife.uuid(p), name: String(p.username), force: a[1], at: { dim: String(p.level.dimension), x: Number(a[2]), y: Number(a[3]), z: Number(a[4]) } }
    if (a[2] === 'here') o.at = { dim: String(p.level.dimension), x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }
    if (!isFinite(o.at.x) || !isFinite(o.at.y) || !isFinite(o.at.z)) throw 'battle hybrid start <player> <force> <x> <y> <z> [ground <g>] [horn <s>] [still] [auto] [ids <a,b>] [place <name>]'
    for (var i = 5; i < a.length; i++) {
      if (a[i] === 'ground') o.ground = Number(a[++i])
      else if (a[i] === 'horn') o.horn = Number(a[++i])
      else if (a[i] === 'still') o.still = true
      else if (a[i] === 'auto') o.auto = true
      else if (a[i] === 'ids') o.ids = String(a[++i]).split(',').map(Number)
      else if (a[i] === 'place') o.place = String(a[++i]).replace(/_/g, ' ')
    }
    var r = TtlHybrid.start(s, o)
    if (!r.ok) throw `hybrid start refused: ${r.why} (${r.text})`
    say(ctx, `hybrid: fight #${r.id} started in mode ${r.mode}`)
    return 1
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'wipe') TtlHybrid.wipe(s)
    else if (a[0] === 'hornnow') {
      var f = TtlHybrid.fight(s, a[1] || 'last')
      if (!f || f.mode !== 'horn' || f.state !== 'open') throw `no open horn fight ${a[1] || 'last'}`
      TtlHybrid.update(s, f.id, x => { x.hornEnd = Date.now() - 1 })
      TtlHybrid.poll(s)
    } else if (a[0] === 'hp') {
      var g = TtlHybrid.fight(s, a[1])
      if (!g || g.mode !== 'live' || g.state !== 'open') throw `no live fight ${a[1]}`
      var ents = TtlHybrid.liveEntities(s, g)
      var n = Number(a[3])
      var list = a[2] === 'a' ? ents.a.slice().sort((p, q) => p.id - q.id).map(u => u.e) : ents.b.slice().sort((p, q) => String(p.uuid) < String(q.uuid) ? -1 : 1)
      if (!(n >= 1 && n <= list.length)) throw `fight ${g.id} side ${a[2]} has ${list.length} live units`
      list[n - 1].setHealth(Number(a[4]))
    } else if (a[0] === 'poll') TtlHybrid.poll(s)
    else throw 'battle hybrid test wipe | hornnow <ref> | hp <ref> a|b <n> <hp> | poll'
    say(ctx, `hybrid: test ${a.join(' ')} done`)
    return 1
  }

  // expect <ref> mode <m> | state <s> | result <r> | garrison <n> | enemies <n> | reserve <n> | p <pct> | pconv <pct> |
  //        battle win yes|no | battle p <pct> | open <player> <n>
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var got
    var want = a[a.length - 1]
    if (a[0] === 'open') got = String(TtlHybrid.openOf(s, TtlLife.uuid(playerNamed(s, a[1]))).length)
    else {
      var f = TtlHybrid.fight(s, a[0])
      if (!f) throw `no hybrid fight ${a[0]}`
      var k = a[1]
      if (k === 'mode') got = String(f.mode)
      else if (k === 'state') got = String(f.state)
      else if (k === 'result') got = String(f.result).replace(/ /g, '_')
      else if (k === 'garrison') got = String(f.state === 'open' && f.mode === 'live' ? TtlHybrid.liveEntities(s, f).a.length : TtlCmd.run(s, `execute if entity @e[tag=${TtlHybrid.ftag(f)},tag=!${TtlHybrid.ENEMY}]`))
      else if (k === 'enemies') got = String(TtlCmd.run(s, `execute if entity @e[tag=${TtlHybrid.ftag(f)},tag=${TtlHybrid.ENEMY}]`))
      else if (k === 'reserve') got = String(f.live ? f.live.reserve.length : 0)
      else if (k === 'p') got = String(Math.round(Number(f.p) * 100))
      else if (k === 'pconv') got = f.pConv === null || f.pConv === undefined ? 'none' : String(Math.round(Number(f.pConv) * 100))
      else if (k === 'battle') {
        var e = f.battle ? TtlBattle.entry(s, f.battle) : null
        if (!e) throw `hybrid fight ${f.id} has no battle in the log`
        if (a[2] === 'win') got = e.out.win ? 'yes' : 'no'
        else if (a[2] === 'p') got = String(TtlBattle.pct(e.out.p))
        else if (a[2] === 'supply') got = String(e.plan.supply)
        else throw 'battle hybrid expect <ref> battle win|p|supply <v>'
      } else throw 'battle hybrid expect <ref> mode|state|result|garrison|enemies|reserve|p|pconv <v> | <ref> battle win|p|supply <v> | open <player> <n>'
    }
    if (got !== want) throw `hybrid: expected ${a.join(' ')}, got ${got}`
    say(ctx, `hybrid: ${a.join(' ')} as expected (${got})`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('battle')
      .then(Commands.literal('horn').executes(ctx => {
        var p = ctx.source.getPlayerOrException()
        var list = TtlHybrid.openOf(server(ctx), TtlLife.uuid(p))
        if (!list.length) p.tell(Text.gray('No horn sounds for you.'))
        list.forEach(f => TtlHybrid.lines(f).forEach(l => p.tell(Text.of(l))))
        return list.length
      }))
      .then(Commands.literal('hybrid').requires(ops)
        .then(Commands.literal('start').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(start))))
        .then(Commands.literal('list').executes(logged(ctx => {
          var list = TtlHybrid.fights(server(ctx)).slice(-8)
          if (!list.length) say(ctx, 'hybrid: no fights')
          list.forEach(f => TtlHybrid.lines(f).forEach(l => say(ctx, l)))
          return 1
        })))
        .then(Commands.literal('test').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
        .then(Commands.literal('expect').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
