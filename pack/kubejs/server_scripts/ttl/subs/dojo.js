// priority: 58
// Hakurou's Dojo (GD-T4, world/build/GRAND_DESIGN.md §4 T4, §3.4 levels, §3.7 X9; data design/data/subs.toml [training],
// settle.toml [[building]] training_yard). Built on the roster (subs/subs.js), the settlement core (settle/settle.js: the
// training yard is a registered building) and the downed rule (subs/guard.js: a bout is context SAFE, the loser is injured
// [fate] safe hours, never fallen).
//   Training    `/ttl dojo train <id>` posts a subordinate to `training` (GR3: one post); a soul's trainees take
//               per_yard_level x the levels of its nation's training yards as slots (the first by id; the rest wait).
//               The `dojo` step of world_day (order 15) gives each trainee xp_day xp (x instructor_mult when the soul has an
//               INSTRUCTOR: `/ttl dojo instructor <id>`, level >= instructor_min_level), x the away factor (A1), up to the
//               level cap (subs.toml [level] cap_without_rite until the Promotion rite, T11). No xp from bouts (X9).
//   Bouts       `/ttl dojo spar <id> <id>` (two of your own) or `/ttl dojo spar <id> <player> <their id>` + their
//               `/ttl dojo accept` (an ally's, by invitation; G8: nations may spar each other's squads in the dojo), within
//               reach of a training yard of your nation: both are summoned at the yard (or keep standing if awake), set
//               on each other and fight live; a blow that would down one is the downed rule with context safe (guard.js asks
//               TtlDojo.sparring). The first down loses; spar_seconds without one is a draw. Every bout logs its predicted p
//               (the formula over both sheets) and the result into ttl.battle.calib (src 'dojo', §3.8).
//   Promotion   a winner of level >= promo_level that beat an equal or higher CP is READY (entry.promo = 'ready'); the rite at
//               a feast (T11, Wave 5) lifts its cap to [level] max.
//   Players     a soul that watched disciple_bouts bouts of its own gets the title (stage ttl.title.disciple, ttl.titles):
//               a title only (ER1).
// API: TtlDojo.yards(server, key) -> [{s, b, level, box}] · slots(server, uuid) · trainees(server, uuid) · instructor(server, uuid)
//      · daily(server) · spar(server, player, a, other, b) · sparring(entity) · bout(server, ref)
// Server persistentData: ttl.dojo (JSON {seq, bouts: [bout], invites: {uuid: {from, a, b, at}}}), ttl.dojo.loop.
// bout = {id, a {o, id, name, cp}, b {o, id, name, cp}, p, t0, yard [x, y, z], state (on|done), win ('a'|'b'|'draw'), ctx, secs}
const TtlDojo = {
  KEY: 'ttl.dojo',
  LOOP: 'ttl.dojo.loop',
  TAG: 'ttl.dojo.spar',

  conf() {
    return TtlSub.part('training')
  },

  k(name, d) {
    return TtlSub.num(this.conf()[name], d)
  },

  load(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      var v = raw ? JSON.parse(raw) : {}
      if (!Array.isArray(v.bouts)) v.bouts = []
      if (!v.invites || typeof v.invites !== 'object') v.invites = {}
      v.seq = Number(v.seq || 0)
      return v
    } catch (e) {
      console.error(`[ttl] dojo: records unreadable, starting over: ${e}`)
      return { seq: 0, bouts: [], invites: {} }
    }
  },

  save(server, v) {
    while (v.bouts.length > 50) v.bouts.shift()
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  // ---- yards and slots ------------------------------------------------------------------------------------------------

  natKeyOf(server, uuid) {
    if (typeof TtlNations === 'undefined') return null
    var all = TtlNations.all(server)
    var out = null
    Object.keys(all).forEach(k => {
      if (out) return
      try {
        if (TtlNations.membersOf(k).map(String).indexOf(String(uuid)) >= 0) out = k
      } catch (e) {
        // no party data
      }
    })
    return out
  },

  yards(server, key) {
    if (!key || typeof TtlSettle === 'undefined') return []
    var type = String(this.conf().yard || 'training_yard')
    var out = []
    TtlSettle.of(server, key).forEach(s => (s.buildings || []).forEach(b => {
      if (String(b.type) === type) out.push({ s: s, b: b, level: Number(b.level || 1), box: b.box })
    }))
    return out
  },

  slots(server, uuid) {
    var per = this.k('per_yard_level', 2)
    return this.yards(server, this.natKeyOf(server, uuid)).reduce((n, y) => n + per * y.level, 0)
  },

  trainees(server, uuid) {
    return TtlSub.list(server, uuid).filter(x => String(x.post) === 'training' && x.st !== 'fallen').sort((p, q) => p.id - q.id)
  },

  instructor(server, uuid) {
    var min = this.k('instructor_min_level', 5)
    var out = null
    TtlSub.list(server, uuid).forEach(x => {
      if (!out && String(x.post) === 'instructor' && x.st !== 'fallen' && x.st !== 'away' && Number(x.lvl) >= min) out = x
    })
    return out
  },

  // ---- posts ----------------------------------------------------------------------------------------------------------

  setPost(server, player, id, post) {
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, id)
    if (!x) throw 'No such subordinate.'
    if (x.st === 'fallen') throw `${x.tname} has fallen.`
    if (x.st === 'away') throw `${x.tname} is away on a job.`
    if (x.unsustained) throw `${x.tname} carries no name slot: it takes no post.`
    if (String(x.post).indexOf('office:') === 0) throw `${x.tname} holds an office: relieve it first.`
    if (post === 'training') {
      var slots = this.slots(server, uuid)
      if (!slots) throw 'Your nation has no training yard (settle.toml training_yard: register one at a Build Desk).'
      if (String(x.post) !== 'training' && this.trainees(server, uuid).length >= slots) throw `Your yards hold ${slots} trainee${slots === 1 ? '' : 's'}.`
    }
    if (post === 'instructor') {
      if (Number(x.lvl) < this.k('instructor_min_level', 5)) throw `An instructor needs level ${this.k('instructor_min_level', 5)} (${x.tname} is ${x.lvl}).`
      var cur = this.instructor(server, uuid)
      if (cur && cur.id !== x.id) throw `${cur.tname} already instructs.`
      if (!this.slots(server, uuid)) throw 'Your nation has no training yard.'
    }
    x.post = post
    TtlSub.save(server, uuid, rec)
    console.info(`[ttl] dojo: #${x.id} ${x.tname} of ${player.username} posted to ${post}`)
    return x
  },

  // ---- the daily step -------------------------------------------------------------------------------------------------

  xpNext(lvl) {
    return typeof TtlBattle !== 'undefined' ? TtlBattle.xpNext(lvl) : Math.round(50 * Math.pow(Number(lvl), 1.5))
  },

  capOf(x) {
    var lv = TtlSub.part('level')
    return x.rite ? TtlSub.num(lv.max, 10) : TtlSub.num(lv.cap_without_rite, 5)
  },

  daily(server) {
    var self = this
    var base = this.k('xp_day', 6)
    var mult = this.k('instructor_mult', 1.5)
    var n = 0
    TtlSub.owners(server).forEach(o => {
      var list = self.trainees(server, o)
      if (!list.length) return
      var slots = self.slots(server, o)
      var factor = 1
      try {
        if (typeof TtlAway !== 'undefined') factor = TtlAway.factor(server, o)
      } catch (e) {
        factor = 1
      }
      var inst = self.instructor(server, o)
      var gain = Math.round(base * (inst ? mult : 1) * factor)
      if (!gain || !slots) return
      var ids = list.slice(0, slots).filter(x => !(x.st === 'injured' && Number(x.until) > Date.now())).map(x => Number(x.id))
      if (!ids.length) return
      var rec = TtlSub.record(server, o)
      rec.list.forEach(x => {
        if (ids.indexOf(Number(x.id)) < 0) return
        var cap = self.capOf(x)
        x.xp = Number(x.xp || 0) + gain
        while (x.lvl < cap && x.xp >= self.xpNext(x.lvl)) {
          x.xp -= self.xpNext(x.lvl)
          x.lvl++
          console.info(`[ttl] dojo: #${x.id} ${x.tname} reached level ${x.lvl} in training`)
        }
        n++
      })
      TtlSub.save(server, o, rec)
      console.info(`[ttl] dojo: ${ids.length} trainee${ids.length === 1 ? '' : 's'} of ${o} +${gain} xp${inst ? ` (instructor ${inst.tname})` : ''}`)
      if (typeof TtlAway !== 'undefined') try { TtlAway.note(server, o, 'sub', { name: 'The dojo', what: `${ids.length} trainee${ids.length === 1 ? '' : 's'} +${gain} xp` }, { key: 'dojo' }) } catch (e) { console.error(`[ttl] dojo: away note failed: ${e}`) }
    })
    return n
  },

  // ---- bouts ----------------------------------------------------------------------------------------------------------

  near(player, box, reach) {
    var cx = (box[0] + box[3]) / 2
    var cz = (box[2] + box[5]) / 2
    return Math.abs(player.x - cx) <= reach + (box[3] - box[0]) / 2 && Math.abs(player.z - cz) <= reach + (box[5] - box[2]) / 2
  },

  yardAt(server, player) {
    var reach = this.k('reach', 24)
    var self = this
    var out = null
    this.yards(server, this.natKeyOf(server, TtlSub.uid(player))).forEach(y => { if (!out && self.near(player, y.box, reach)) out = y })
    return out
  },

  fit(x, who) {
    if (!x) throw `${who}: no such subordinate.`
    if (x.st === 'fallen') throw `${x.tname} has fallen.`
    if (x.st === 'away') throw `${x.tname} is away on a job.`
    if (x.st === 'injured' && Number(x.until) > Date.now()) throw `${x.tname} is still healing.`
    if (x.pair && x.pair.as === 'rider') throw `${x.tname} rides with its mount: spar the mount.`
  },

  // Starts a bout: own a vs own b, or own a vs another soul's b (only with that soul's acceptance: `fromInvite`).
  spar(server, player, aId, otherUuid, bId, fromInvite) {
    var v = this.load(server)
    if (v.bouts.some(b => b.state === 'on')) throw 'A bout is already being fought.'
    var uuid = TtlSub.uid(player)
    var yard = this.yardAt(server, player)
    if (!yard) throw 'Stand at a training yard of your nation to spar.'
    var ob = otherUuid || uuid
    var xa = TtlSub.entry(TtlSub.record(server, uuid), aId)
    var xb = TtlSub.entry(TtlSub.record(server, ob), bId)
    this.fit(xa, 'first')
    this.fit(xb, 'second')
    if (ob === uuid && Number(aId) === Number(bId)) throw 'A subordinate cannot spar itself.'
    if (ob !== uuid && !fromInvite) throw 'Another soul\'s subordinate spars only by invitation (/ttl dojo invite).'
    var cfg = TtlBattle.cfg()
    var ua = TtlBattle.unitOf(xa)
    var ub = TtlBattle.unitOf(xb)
    var p = TtlBattleFormula.battle([ua], [ub], {}, {}, cfg).p // formula v2: the duel of the two sheets (armour against each other's blow)
    var id = v.seq + 1
    v.seq = id
    var bx = yard.box
    var cx = Math.floor((bx[0] + bx[3]) / 2)
    var cz = Math.floor((bx[2] + bx[5]) / 2)
    var bout = { id: id, a: { o: uuid, id: Number(aId), name: String(xa.tname), cp: ua.cp, roused: false }, b: { o: ob, id: Number(bId), name: String(xb.tname), cp: ub.cp, roused: false },
      p: p, t0: Date.now(), yard: [cx, bx[1], cz], state: 'on', win: '', ctx: 'safe', by: String(player.username), secs: 0 }
    // Into the ring: summoned at the yard, or the awake one walks in.
    var self = this
    ;[['a', -2], ['b', 2]].forEach(pair => {
      var side = bout[pair[0]]
      var x = TtlSub.entry(TtlSub.record(server, side.o), side.id)
      var tags = [self.TAG, `${self.TAG}.${id}`]
      var e = null
      if (x.st === 'awake') {
        e = TtlSub.loadedEntity(server, x)
        if (!e) throw `${x.tname} is awake but too far away.`
        tags.forEach(t => e.addTag(t))
        try {
          e.teleportTo(cx + 0.5, bx[1], cz + pair[1] + 0.5)
        } catch (err) {
          // it walks in
        }
      } else {
        e = TtlHybrid.summonEntry(server, side.o, side.id, { dim: TtlLife.OVERWORLD, x: cx + 0.5, y: bx[1], z: cz + pair[1] + 0.5 }, tags, false, { bout: id })
        if (!e) throw `${x.tname} could not be called into the ring.`
        side.roused = true
      }
    })
    v.bouts.push(bout)
    this.save(server, v)
    console.info(`[ttl] dojo: bout #${id} ${bout.a.name} (CP ${ua.cp}) vs ${bout.b.name} (CP ${ub.cp}) at ${cx} ${bx[1]} ${cz}, p ${Math.round(p * 100)}% (safe)`)
    player.tell(Text.gold(`Bout #${id}: ${bout.a.name} against ${bout.b.name} (${Math.round(p * 100)}%). Safe: the loser is only bruised.`))
    return bout
  },

  // guard.js: a blow on a bout fighter is context safe.
  sparring(e) {
    try {
      return !!e && e.getTags().contains(this.TAG)
    } catch (err) {
      return false
    }
  },

  boutEntity(server, side, id) {
    var x = TtlSub.entry(TtlSub.record(server, side.o), side.id)
    if (!x || x.st !== 'awake') return null
    var e = TtlSub.loadedEntity(server, x)
    return e && e.getTags().contains(`${this.TAG}.${id}`) ? e : null
  },

  tick(server) {
    var v = this.load(server)
    var b = null
    v.bouts.forEach(x => { if (x.state === 'on') b = x })
    if (!b) return
    var ea = this.boutEntity(server, b.a, b.id)
    var eb = this.boutEntity(server, b.b, b.id)
    var secs = (Date.now() - Number(b.t0)) / 1000
    var res = ''
    if (!ea && !eb) res = 'draw'
    else if (!eb) res = 'a'
    else if (!ea) res = 'b'
    else if (secs >= this.k('spar_seconds', 120)) res = 'draw'
    if (!res) {
      try {
        if (!ea.getTarget() || !ea.getTarget().isAlive()) ea.setTarget(eb)
        if (!eb.getTarget() || !eb.getTarget().isAlive()) eb.setTarget(ea)
      } catch (err) {
        // the fighters choose their own blows
      }
      // Tensura makes two subordinates of one owner invulnerable to each other's blows: such a bout is fought with blows of
      // our own. They close in; within 3 blocks each lands its effective attack (the roster sheet: level, morale, stance) as a
      // plain, armour-reduced blow about once a second. The downed rule still decides the end (safe).
      if (String(b.a.o) === String(b.b.o)) this.sameOwnerBlows(server, b, ea, eb)
      return
    }
    this.end(server, b.id, res, ea, eb, secs)
  },

  sameOwnerBlows(server, b, ea, eb) {
    var d = Math.sqrt(Math.pow(ea.x - eb.x, 2) + Math.pow(ea.z - eb.z, 2))
    if (d > 3) {
      try {
        ea.getNavigation().moveTo(eb.x, eb.y, eb.z, 1.1)
        eb.getNavigation().moveTo(ea.x, ea.y, ea.z, 1.1)
      } catch (err) {
        // they stand where they were summoned, close enough
      }
      if (d > 6) return
    }
    var self = this
    ;[[b.a, b.b], [b.b, b.a]].forEach(pair => {
      if (Math.random() >= 0.5) return
      var x = TtlSub.entry(TtlSub.record(server, pair[0].o), pair[0].id)
      if (!x || x.st !== 'awake') return
      var atk = Math.round(TtlBattle.unitOf(x).atk * 100) / 100
      if (atk > 0) TtlCmd.run(server, `damage @e[tag=ttl.sid.${pair[1].id},tag=${self.TAG}.${b.id},limit=1] ${atk} minecraft:generic`)
    })
  },

  end(server, id, res, ea, eb, secs) {
    var v = this.load(server)
    var b = null
    v.bouts.forEach(x => { if (Number(x.id) === Number(id)) b = x })
    if (!b || b.state !== 'on') return
    b.state = 'done'
    b.win = res
    b.secs = Math.round(secs)
    this.save(server, v)
    var self = this
    // Out of the ring: tags off; the summoned ones go back to rest, the ones that walked in stay with their soul.
    ;[[b.a, ea], [b.b, eb]].forEach(pair => {
      var side = pair[0]
      var e = pair[1]
      if (!e) return
      e.removeTag(self.TAG)
      e.removeTag(`${self.TAG}.${b.id}`)
      try {
        e.setTarget(null)
      } catch (err) {
        // no target to drop
      }
      if (side.roused) TtlHybrid.stowEntry(server, side.o, side.id, e, `dojo bout #${b.id}`)
      else if (typeof TtlSubOrders !== 'undefined') {
        TtlSubOrders.call(server, e, 'setPassive', '{Behaviour:1}')
        TtlSubOrders.call(server, e, 'setFollow', '{OwnerCommand:0,Sitting:0b}')
      }
    })
    if (typeof TtlSpar !== 'undefined') TtlSpar.addCalib(server, { src: 'dojo', a: b.a.name, b: b.b.name, p: Math.round(b.p * 10000) / 10000, win: res === 'a' ? 1 : res === 'b' ? 0 : 0.5, secs: b.secs, cpA: b.a.cp, cpB: b.b.cp, ctx: 'safe', at: Date.now() })
    var winner = res === 'a' ? b.a : res === 'b' ? b.b : null
    var loser = res === 'a' ? b.b : res === 'b' ? b.a : null
    if (winner) {
      var rec = TtlSub.record(server, winner.o)
      var x = TtlSub.entry(rec, winner.id)
      if (x) {
        x.stats = x.stats || {}
        x.stats.bouts = Number(x.stats.bouts || 0) + 1
        x.stats.boutWins = Number(x.stats.boutWins || 0) + 1
        if (Number(x.lvl) >= this.k('promo_level', 5) && Number(loser.cp) >= Number(winner.cp) && x.promo !== 'ready' && !x.rite) {
          x.promo = 'ready'
          console.info(`[ttl] dojo: #${x.id} ${x.tname} won a promotion bout: ready for the rite`)
          var op = TtlSub.online(server, winner.o)
          if (op) op.tell(Text.gold(`${x.tname} won against an equal or stronger opponent: ready for the Promotion rite at the next feast.`))
        }
        TtlSub.save(server, winner.o, rec)
      }
      if (typeof TtlBook !== 'undefined') TtlBook.markUuid(server, winner.o, 'cmd', 'spar') // chapter 26
    }
    console.info(`[ttl] dojo: bout #${b.id} ${b.a.name} vs ${b.b.name} -> ${res === 'draw' ? 'draw' : `${winner.name} wins`} (p ${Math.round(b.p * 100)}%, ${b.secs} s, safe)`)
    // The watching soul's bouts (the disciple title, ER1: a title only).
    var watcher = TtlSub.online(server, b.a.o)
    if (watcher) {
      var n = Number(watcher.persistentData.getInt('ttl.dojo.bouts') || 0) + 1
      watcher.persistentData.putInt('ttl.dojo.bouts', n)
      watcher.tell((res === 'draw' ? Text.gray : Text.gold)(`Bout #${b.id}: ${res === 'draw' ? 'a draw' : `${winner.name} wins`}.`))
      if (n >= this.k('disciple_bouts', 10) && !watcher.stages.has('ttl.title.disciple')) {
        watcher.stages.add('ttl.title.disciple')
        var raw = String(watcher.persistentData.getString('ttl.titles') || '')
        var list = raw ? raw.split(',') : []
        if (list.indexOf('disciple') < 0) list.push('disciple')
        watcher.persistentData.putString('ttl.titles', list.join(','))
        watcher.tell(Text.gold(`Title earned: ${String(this.conf().disciple_title || 'Disciple of the Dojo')}.`))
        console.info(`[ttl] dojo: ${watcher.username} earned the title ${String(this.conf().disciple_title || 'Disciple of the Dojo')} (${n} bouts)`)
      }
    }
  },

  bout(server, ref) {
    var list = this.load(server).bouts
    if (!list.length) return null
    if (ref === 'last' || ref === undefined) return list[list.length - 1]
    var out = null
    list.forEach(b => { if (Number(b.id) === Number(ref)) out = b })
    return out
  },

  lines(server, player) {
    var uuid = TtlSub.uid(player)
    var slots = this.slots(server, uuid)
    var inst = this.instructor(server, uuid)
    var tr = this.trainees(server, uuid)
    var out = [`Dojo: ${tr.length} of ${slots} trainee slots${inst ? `, instructor ${inst.tname} (x${this.k('instructor_mult', 1.5)})` : ', no instructor'}`]
    tr.forEach((x, i) => out.push(`  #${x.id} ${x.tname}: level ${x.lvl}, ${x.xp} xp${i >= slots ? ' (waiting for a slot)' : ''}${x.promo === 'ready' ? ' · ready for the rite' : ''}`))
    TtlSub.list(server, uuid).filter(x => x.promo === 'ready' && String(x.post) !== 'training').forEach(x => out.push(`  #${x.id} ${x.tname}: ready for the rite`))
    return out
  }
}

TtlDay.step(15, 'dojo', (server, day) => TtlDojo.daily(server))

TtlDojo.started = false
ServerEvents.tick(event => {
  if (TtlDojo.started) return
  TtlDojo.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlDojo.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlDojo.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(10, () => {
    if (!alive()) return
    try {
      TtlDojo.tick(server)
    } catch (e) {
      console.error(`[ttl] dojo: tick failed: ${e}`)
    }
    loop()
  })
  loop()
})

// /ttl dojo · train <id> · instructor <id> · leave <id> · spar <id> <id> | <id> <player> <id> · invite <player> · accept ·
// ops: test <player> strike <id> <id> | end draw · expect <player> trainees <n> | slots <n> | promo <id> ready|no |
//      bouts <n> | expect bout <ref> win a|b|draw | ctx <c> | p <pct> | state <s>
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
      console.info(`[ttl] dojo: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      if (TtlLife.phase(p) !== 'life2') throw 'Only a soul in its second life commands subordinates.'
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] dojo: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var playerNamed = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  // id | first | last | @n of a soul's roster
  var idOf = (s, uuid, ref) => {
    var list = TtlSub.list(s, uuid)
    if (ref === 'first') return list.length ? list[0].id : 0
    if (ref === 'last') return list.length ? list[list.length - 1].id : 0
    if (String(ref).indexOf('@') === 0) return list.length >= Number(String(ref).substring(1)) ? list[Number(String(ref).substring(1)) - 1].id : 0
    return Number(ref)
  }
  var post = name => own((ctx, p) => {
    var x = TtlDojo.setPost(server(ctx), p, idOf(server(ctx), TtlSub.uid(p), words(ctx)[0]), name)
    if (name !== 'rest' && typeof TtlBook !== 'undefined') TtlBook.mark(p, 'cmd', 'post') // chapter 26
    p.tell(Text.gold(name === 'rest' ? `${x.tname} rests.` : `${x.tname} is posted to ${name === 'training' ? 'the training yard' : 'instruct'}.`))
    return 1
  })

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = playerNamed(s, a[0])
    var uuid = TtlSub.uid(p)
    if (a[1] === 'strike') {
      // strike <winner> <loser>: a killing blow from one fighter on the other (the downed rule decides)
      var w = idOf(s, uuid, a[2])
      var l = idOf(s, uuid, a[3])
      var r = TtlCmd.attempt(s, `damage @e[tag=ttl.sid.${l},limit=1] 999 minecraft:mob_attack by @e[tag=ttl.sid.${w},limit=1]`)
      // Tensura makes subordinates of one owner invulnerable to each other's mob_attack: a plain blow then (the downed
      // rule reads the victim's bout tag, not the attacker).
      if (!r.result) r = TtlCmd.attempt(s, `damage @e[tag=ttl.sid.${l},limit=1] 999 minecraft:generic`)
      if (!r.result) throw `strike failed: ${r.error}`
    } else if (a[1] === 'end') {
      var b = TtlDojo.bout(s, 'last')
      if (!b || b.state !== 'on') throw 'no bout on'
      TtlDojo.end(s, b.id, 'draw', TtlDojo.boutEntity(s, b.a, b.id), TtlDojo.boutEntity(s, b.b, b.id), (Date.now() - b.t0) / 1000)
    } else if (a[1] === 'reset') {
      var v = TtlDojo.load(s)
      v.bouts.forEach(x => { if (x.state === 'on') x.state = 'done' })
      v.invites = {}
      TtlDojo.save(s, v)
      p.persistentData.putInt('ttl.dojo.bouts', 0)
    } else throw 'dojo test <player> strike <id> <id> | end | reset'
    say(ctx, `dojo: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var got
    var want = a[a.length - 1]
    if (a[0] === 'bout') {
      var b = TtlDojo.bout(s, a[1])
      if (!b) throw `no bout ${a[1]}`
      if (a[2] === 'win') got = String(b.win || 'none')
      else if (a[2] === 'ctx') got = String(b.ctx)
      else if (a[2] === 'p') got = String(Math.round(Number(b.p) * 100))
      else if (a[2] === 'state') got = String(b.state)
      else throw 'dojo expect bout <ref> win|ctx|p|state <v>'
    } else if (a[0] === 'calib') {
      // calib last <field> <v>: the newest ttl.battle.calib row of the dojo
      var rows = (typeof TtlSpar !== 'undefined' ? TtlSpar.calib(s) : []).filter(r => String(r.src) === 'dojo')
      var row = rows[rows.length - 1]
      if (!row) throw 'no dojo row in ttl.battle.calib'
      got = String(row[a[2]])
    } else {
      var p = playerNamed(s, a[0])
      var uuid = TtlSub.uid(p)
      if (a[1] === 'trainees') got = String(TtlDojo.trainees(s, uuid).length)
      else if (a[1] === 'slots') got = String(TtlDojo.slots(s, uuid))
      else if (a[1] === 'instructor') got = TtlDojo.instructor(s, uuid) ? 'yes' : 'no'
      else if (a[1] === 'promo') {
        var x = TtlSub.entry(TtlSub.record(s, uuid), idOf(s, uuid, a[2]))
        got = x && x.promo === 'ready' ? 'ready' : 'no'
      } else if (a[1] === 'bouts') got = String(p.persistentData.getInt('ttl.dojo.bouts') || 0)
      else throw 'dojo expect <player> trainees|slots|instructor|bouts <v> | <player> promo <id> ready|no | bout <ref> win|ctx|p|state <v> | calib last <field> <v>'
    }
    if (got !== want) throw `dojo: expected ${a.join(' ')}, got ${got}`
    say(ctx, `dojo: ${a.join(' ')} as expected (${got})`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('dojo')
      .executes(own((ctx, p) => {
        TtlDojo.lines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
        return 1
      }))
      .then(Commands.literal('train').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(post('training'))))
      .then(Commands.literal('instructor').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(post('instructor'))))
      .then(Commands.literal('leave').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(post('rest'))))
      .then(Commands.literal('spar').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var s = server(ctx)
        var w = words(ctx)
        var uuid = TtlSub.uid(p)
        if (w.length >= 3) {
          // spar <mine> <player> <theirs>: an invitation they accept
          var other = playerNamed(s, w[1])
          var ou = TtlSub.uid(other)
          var mine = TtlNations.of(s, p)
          var theirs = TtlNations.of(s, other)
          if (!(mine && theirs && (mine.key === theirs.key || TtlNations.allied(s, mine.key, theirs.key)))) throw 'Only an ally\'s subordinates spar in your dojo.'
          var v = TtlDojo.load(s)
          v.invites[ou] = { from: uuid, a: idOf(s, uuid, w[0]), b: idOf(s, ou, w[2]), at: Date.now() }
          TtlDojo.save(s, v)
          other.tell(Text.gold(`${p.username} invites your subordinate to a bout in their dojo: /ttl dojo accept`))
          p.tell(Text.gold(`Invitation sent to ${other.username}.`))
          return 1
        }
        TtlDojo.spar(s, p, idOf(s, uuid, w[0]), null, idOf(s, uuid, w[1]), false)
        return 1
      }))))
      .then(Commands.literal('accept').executes(own((ctx, p) => {
        var s = server(ctx)
        var v = TtlDojo.load(s)
        var inv = v.invites[TtlSub.uid(p)]
        if (!inv || Date.now() - Number(inv.at) > 300000) throw 'No invitation to a bout stands.'
        delete v.invites[TtlSub.uid(p)]
        TtlDojo.save(s, v)
        var host = TtlSub.online(s, inv.from)
        if (!host) throw 'The host is not here.'
        TtlDojo.spar(s, host, inv.a, TtlSub.uid(p), inv.b, true)
        return 1
      })))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
