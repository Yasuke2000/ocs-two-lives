// priority: 62
// Nation offices (SO-S1: SOCIETY_RESEARCH S1, ECONOMY_POLITICS_DESIGN §5.10, world/build/GRAND_DESIGN.md §2.2, §2.6, §5.1;
// data design/data/nations.toml [[office]], subs.toml [loyalty] office_min, [orders] post_cooldown_minutes).
// YOUR NAMED MONSTERS RUN YOUR COUNTRY. The nation's owner appoints a roster entry (GD-B1) of any member, by its id, no
// look-at check: `/ttl nation office appoint <office> <id>`. One holder per office; the office is the holder's POST
// (`office:<id>`, GR3: it cannot be on a job, guard or be mustered elsewhere; a subordinate holds at most one office).
// Refused: a fallen, unsustained or away subordinate, loyalty below office_min, a post changed within post_cooldown_minutes.
// An office COUNTS while its holder is not fallen, its loyalty is at least office_min and its owner is still a member: read
// from the records every time (offline nations keep their offices, GR1). A holder that falls (TtlSub.fall calls onFallen),
// leaves the roster or whose owner left the nation EMPTIES the office: an urgent `office` line for every member, a
// #world-news line ("X has lost its Steward"), the post goes back to the retinue.
// Effects (knobs per office row; rebates and small bonuses only, never a new faucet):
//   General   retinue 6 for its owner (subs.js retinueOf), LEAD in a battle it fights in (battle/battle.js), muster x1.5 (SO-W1)
//   Steward   weekly upkeep x0.9 (nations.js +line), regency 1.0 (CL3), nation-market coffer 50% (EP6: market.js hook)
//   Envoy     canon markets serve members one band better (market/shop.js +line), intel x0.75 (SO-I1 hook)
//   Builder   Public Works merit x1.2 (economy/merit.js +line), Road Charter x0.9 and lay speed x1.25 (EP3 reads
//             TtlOffice.effect(server, key, 'charter' | 'charter_speed', 1); life/road_charter.js does not exist yet)
//   Smith     +1 artificer commission a day (hook: TtlOffice.memberEffect(server, player, 'commissions', 0))
//   Priestess the `offices` step of world_day rolls the weekly blessing on Mondays (`blessing` chance); a blessed nation's
//             members regenerate inside their own claims for blessing_days (a 10 s loop)
// API: TtlOffice.effect(server, key, knob, dflt) · memberEffect(server, player, knob, dflt) · ownerEffect(server, uuid, knob,
//      dflt) · holderEffect(server, entry, knob, dflt) · holder(server, key, office) -> {sid, owner, name, entry, counts, why}
//      · appoint(server, player, office, sid) · dismiss(server, player, office) · vacate(server, key, office, why) ·
//      onFallen(server, ownerUuid, sid, post) · check(server) · lines(server, key) · nationOf(server, uuid)
// Record: ttl.nations[key].offices = {office: {sid, owner, name, at}}, .blessed = until (ms).
const TtlOffice = {
  D: 86400000,

  defs() {
    return (TtlData.nations && TtlData.nations.office) || []
  },

  def(id) {
    var out = null
    this.defs().forEach(o => { if (String(o.id) === String(id)) out = o })
    return out
  },

  minLoy() {
    return TtlSub.num(TtlSub.part('loyalty').office_min, 25)
  },

  offices(rec) {
    return rec && rec.offices && typeof rec.offices === 'object' ? rec.offices : {}
  },

  nationOf(server, uuid) {
    var all = TtlNations.all(server)
    var keys = Object.keys(all)
    for (var i = 0; i < keys.length; i++) {
      if (TtlNations.membersOf(keys[i]).map(String).indexOf(String(uuid)) >= 0) return keys[i]
    }
    return null
  },

  // The holder of an office and whether it counts now.
  holder(server, key, office) {
    var rec = TtlNations.all(server)[key]
    var h = this.offices(rec)[String(office)]
    if (!h) return null
    var f = TtlSub.find(server, h.sid)
    var out = { sid: Number(h.sid), owner: String(h.owner), name: String(h.name), entry: f ? f.entry : null, counts: false, why: '' }
    if (!f || f.owner !== out.owner) out.why = 'gone'
    else if (f.entry.st === 'fallen') out.why = 'fallen'
    else if (TtlNations.membersOf(key).map(String).indexOf(out.owner) < 0) out.why = 'left'
    else if (Number(f.entry.loy) < this.minLoy()) out.why = 'loyalty'
    else out.counts = true
    return out
  },

  // The value of an effect knob for a nation: the first office that carries it and counts, else dflt.
  effect(server, key, knob, dflt) {
    if (!key) return dflt
    var defs = this.defs()
    for (var i = 0; i < defs.length; i++) {
      if (defs[i][knob] === undefined) continue
      var h = this.holder(server, key, defs[i].id)
      if (h && h.counts) return defs[i][knob]
    }
    return dflt
  },

  memberEffect(server, player, knob, dflt) {
    try {
      var n = TtlNations.of(server, player)
      return n ? this.effect(server, n.key, knob, dflt) : dflt
    } catch (e) {
      return dflt
    }
  },

  // An effect that belongs to the holder's owner (the General's retinue).
  ownerEffect(server, uuid, knob, dflt) {
    var key = this.nationOf(server, uuid)
    if (!key) return dflt
    var defs = this.defs()
    for (var i = 0; i < defs.length; i++) {
      if (defs[i][knob] === undefined) continue
      var h = this.holder(server, key, defs[i].id)
      if (h && h.counts && h.owner === String(uuid)) return defs[i][knob]
    }
    return dflt
  },

  // An effect that belongs to the holder itself (the General's LEAD in its battle).
  holderEffect(server, entry, knob, dflt) {
    var post = String(entry.post || '')
    if (post.indexOf('office:') !== 0) return dflt
    var d = this.def(post.substring(7))
    if (!d || d[knob] === undefined) return dflt
    var f = TtlSub.find(server, entry.id)
    var key = f ? this.nationOf(server, f.owner) : null
    var h = key ? this.holder(server, key, d.id) : null
    return h && h.counts && h.sid === Number(entry.id) ? d[knob] : dflt
  },

  title(id) {
    var d = this.def(id)
    return d ? String(d.title) : String(id)
  },

  setPost(server, ownerUuid, sid, post) {
    var rec = TtlSub.record(server, ownerUuid)
    var x = TtlSub.entry(rec, sid)
    if (!x) return
    x.post = post
    x.postAt = Date.now()
    TtlSub.save(server, ownerUuid, rec)
  },

  appoint(server, player, officeId, sid) {
    var d = this.def(officeId)
    if (!d) throw `No office ${officeId} (${this.defs().map(o => o.id).join(', ')}).`
    var n = TtlNations.requireOwner(server, player)
    var f = TtlSub.find(server, sid)
    if (!f) throw `No subordinate #${sid}.`
    if (TtlNations.membersOf(n.key).map(String).indexOf(String(f.owner)) < 0) throw `#${sid} does not belong to a member of ${n.rec.name}.`
    var x = f.entry
    if (x.st === 'fallen') throw `${x.tname} has fallen.`
    if (x.unsustained) throw `${x.tname} is unsustained: no name slot carries it.`
    if (x.st === 'away') throw `${x.tname} is away on a job.`
    if (Number(x.loy) < this.minLoy()) throw `${x.tname} refuses: its loyalty (${x.loy}) is below ${this.minLoy()}.`
    var held = this.offices(n.rec)
    var already = held[d.id]
    if (already && Number(already.sid) === Number(sid)) throw `${x.tname} already is your ${d.title}.`
    var cd = TtlSub.num(TtlSub.part('orders').post_cooldown_minutes, 10) * 60000
    if (!TtlSub.fast(server) && x.postAt && Date.now() - Number(x.postAt) < cd) throw `${x.tname} only just changed its post: wait ${Math.ceil((cd - (Date.now() - Number(x.postAt))) / 60000)} min.`
    var all = TtlNations.all(server)
    var rec = all[n.key]
    rec.offices = this.offices(rec)
    // GR3: one post. Another office it held empties quietly; the office's former holder goes back to the retinue.
    var self = this
    Object.keys(rec.offices).forEach(o => {
      if (o !== d.id && Number(rec.offices[o].sid) === Number(sid)) delete rec.offices[o]
    })
    var before = rec.offices[d.id]
    rec.offices[d.id] = { sid: Number(sid), owner: String(f.owner), name: String(x.tname), at: Date.now() }
    TtlNations.save(server, all)
    if (before) self.setPost(server, before.owner, before.sid, 'retinue')
    this.setPost(server, f.owner, sid, `office:${d.id}`)
    if (typeof TtlBook !== 'undefined') TtlBook.markUuid(server, f.owner, 'cmd', 'post') // chapter 26
    var line = `${x.tname} has been appointed ${d.title} of ${rec.name}.`
    console.info(`[ttl] offices: ${line} (#${sid}, by ${player.username})`)
    TtlNations.tell(server, n.key, line)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] offices: news failed: ${e}`) }
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, n.key, 'office', { place: rec.name, what: line }, {}) } catch (e) { console.error(`[ttl] offices: away note failed: ${e}`) }
    return d
  },

  dismiss(server, player, officeId) {
    var d = this.def(officeId)
    if (!d) throw `No office ${officeId}.`
    var n = TtlNations.requireOwner(server, player)
    if (!this.offices(n.rec)[d.id]) throw `${n.rec.name} has no ${d.title}.`
    this.vacate(server, n.key, d.id, 'dismissed', false)
    return d
  },

  // Empties an office. urgent: a holder lost (fallen, gone, left): an urgent ledger line and a news line.
  vacate(server, key, officeId, why, urgent) {
    var all = TtlNations.all(server)
    var rec = all[key]
    if (!rec) return
    var h = this.offices(rec)[officeId]
    if (!h) return
    delete rec.offices[officeId]
    TtlNations.save(server, all)
    var f = TtlSub.find(server, h.sid)
    if (f && f.entry.st !== 'fallen' && String(f.entry.post) === `office:${officeId}`) this.setPost(server, f.owner, h.sid, 'retinue')
    var t = this.title(officeId)
    var line = why === 'fallen' ? `${rec.name} has lost its ${t}: ${h.name} has fallen.` : why === 'dismissed' ? `${h.name} is no longer ${t} of ${rec.name}.`
      : `The office of ${t} of ${rec.name} stands empty (${h.name}: ${why}).`
    console.info(`[ttl] offices: ${line}`)
    TtlNations.tell(server, key, line)
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'office', { place: rec.name, what: line }, { urgent: !!urgent }) } catch (e) { console.error(`[ttl] offices: away note failed: ${e}`) }
    if (urgent && typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] offices: news failed: ${e}`) }
  },

  // TtlSub.fall: the office the fallen one held empties at once.
  onFallen(server, ownerUuid, sid, post) {
    var all = TtlNations.all(server)
    var self = this
    Object.keys(all).forEach(key => {
      var held = self.offices(all[key])
      Object.keys(held).forEach(o => {
        if (Number(held[o].sid) === Number(sid)) self.vacate(server, key, o, 'fallen', true)
      })
    })
  },

  // The `offices` step of world_day (and every value refresh): offices whose holder is gone or left empty themselves.
  check(server) {
    var all = TtlNations.all(server)
    var self = this
    Object.keys(all).forEach(key => {
      Object.keys(self.offices(all[key])).forEach(o => {
        var h = self.holder(server, key, o)
        if (h && (h.why === 'gone' || h.why === 'left' || h.why === 'fallen')) self.vacate(server, key, o, h.why, true)
      })
    })
  },

  // Mondays: the Priestess's weekly blessing roll.
  bless(server, force) {
    var all = TtlNations.all(server)
    var now = Date.now()
    var monday = new Date(now).getUTCDay() === 1
    var self = this
    var changed = false
    Object.keys(all).forEach(key => {
      var chance = self.effect(server, key, 'blessing', 0)
      if (!chance || (!monday && !force)) return
      var days = self.effect(server, key, 'blessing_days', 7)
      var roll = force === 'yes' ? 0 : force === 'no' ? 1 : Math.random()
      if (roll < Number(chance)) {
        all[key].blessed = now + Number(days) * self.D
        changed = true
        TtlNations.tell(server, key, `The Priestess's prayers are heard: your people heal faster on your own land for ${days} days.`)
        if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'office', { place: all[key].name, what: `a blessing for ${days} days` }, { key: 'blessing' }) } catch (e) { console.error(`[ttl] offices: away note failed: ${e}`) }
      }
    })
    if (changed) TtlNations.save(server, all)
  },

  blessed(rec) {
    return rec && Number(rec.blessed || 0) > Date.now()
  },

  // Blessed members standing in their own nation's claims regenerate (10 s loop, 12 s of Regeneration I).
  blessLoop(server) {
    var all = TtlNations.all(server)
    var self = this
    Object.keys(all).forEach(key => {
      if (!self.blessed(all[key])) return
      TtlNations.membersOf(key).forEach(u => {
        var p = TtlSub.online(server, String(u))
        if (!p) return
        try {
          var team = TtlNationClaims.teamAt(server, TtlLife.dimensionOf(p), Math.floor(p.x), Math.floor(p.z))
          if (team && String(TtlNations.keyOf(team)) === String(key)) TtlCmd.run(server, `effect give ${p.username} minecraft:regeneration 12 0 true`)
        } catch (e) {
          // no claim data: no blessing this time
        }
      })
    })
  },

  lines(server, key) {
    var self = this
    var rec = TtlNations.all(server)[key]
    var held = this.offices(rec)
    var parts = this.defs().filter(d => held[d.id]).map(d => {
      var h = self.holder(server, key, d.id)
      return `${d.title} ${h.name}${h.counts ? '' : ` (${h.why === 'loyalty' ? 'disloyal: no effect' : h.why})`}`
    })
    return [`  offices: ${parts.join(', ') || 'none (the owner appoints a named subordinate: /ttl nation office appoint <office> <id>)'}${this.blessed(rec) ? ' · blessed' : ''}`]
  }
}

TtlDay.step(60, 'offices', (server, day) => {
  TtlOffice.check(server)
  TtlOffice.bless(server, false)
})

TtlOffice.started = false
ServerEvents.tick(event => {
  if (TtlOffice.started) return
  TtlOffice.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.offices.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.offices.loop')) === stamp
  var loop = () => server.scheduleInTicks(200, () => {
    if (!alive()) return
    try {
      TtlOffice.blessLoop(server)
    } catch (e) {
      console.error(`[ttl] offices: blessing loop failed: ${e}`)
    }
    loop()
  })
  loop()
})

// /ttl nation office ... (Brigadier merges this into the /ttl nation tree).
// Players: /ttl nation office                         the offices and their holders
//          /ttl nation office appoint <office> <id>   the owner appoints a roster entry of a member (any member's id)
//          /ttl nation office dismiss <office>        the owner empties an office
// Ops:     /ttl nation office test <player> check | bless yes|no | appoint <office> <member> <first|last|@n|id> | dismiss <office>
//          /ttl nation office expect <player> <office> <name|none> | counts <office> yes|no | effect <knob> <value> |
//                                   member <knob> <value> | retinue <n> | blessed yes|no | tryappoint <office> <member> <ref> ok|refused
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
      console.info(`[ttl] offices: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] offices: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }

  // <member> <first|last|@n|id>: a roster entry of that soul.
  var sidOf = (s, member, ref) => {
    var list = TtlSub.list(s, TtlLife.uuid(who(s, member)))
    if (ref === 'first') return list.length ? list[0].id : 0
    if (ref === 'last') return list.length ? list[list.length - 1].id : 0
    if (String(ref).indexOf('@') === 0) return list.length >= Number(String(ref).substring(1)) ? list[Number(String(ref).substring(1)) - 1].id : 0
    return Number(ref)
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var owner = who(s, a[0])
    if (a[1] === 'check') TtlOffice.check(s)
    else if (a[1] === 'appoint') TtlOffice.appoint(s, owner, a[2], sidOf(s, a[3], a[4]))
    else if (a[1] === 'dismiss') TtlOffice.dismiss(s, owner, a[2])
    else if (a[1] === 'bless') TtlOffice.bless(s, a[2] === 'no' ? 'no' : 'yes')
    else throw 'nation office test <player> check | bless yes|no | appoint <office> <member> <first|last|@n|id> | dismiss <office>'
    say(ctx, `offices: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.of(s, p)
    var got
    var want = a[a.length - 1]
    if (a[1] === 'effect') got = String(n ? TtlOffice.effect(s, n.key, a[2], 'none') : 'none')
    else if (a[1] === 'member') got = String(TtlOffice.memberEffect(s, p, a[2], 'none'))
    else if (a[1] === 'retinue') got = String(TtlSub.retinueOf(s, p))
    else if (a[1] === 'tryappoint') {
      // tryappoint <office> <member> <ref> ok|refused: the owner's real appointment (it goes through when ok).
      try {
        TtlOffice.appoint(s, p, a[2], sidOf(s, a[3], a[4]))
        got = 'ok'
      } catch (e) {
        got = 'refused'
        console.info(`[ttl] offices: appointment refused: ${e}`)
      }
    }
    else if (a[1] === 'blessed') got = n && TtlOffice.blessed(TtlNations.all(s)[n.key]) ? 'yes' : 'no'
    else if (a[1] === 'counts') {
      var hc = n ? TtlOffice.holder(s, n.key, a[2]) : null
      got = hc && hc.counts ? 'yes' : 'no'
    } else {
      if (!TtlOffice.def(a[1])) throw 'nation office expect <player> <office> <name|none> | counts <office> yes|no | effect <knob> <v> | member <knob> <v> | retinue <n> | blessed yes|no'
      var h = n ? TtlOffice.holder(s, n.key, a[1]) : null
      got = h ? h.name : 'none'
    }
    if (got !== want) throw `offices ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `offices ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation').then(Commands.literal('office')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var n = TtlNations.require(s, p)
      p.tell(Text.gold(`Offices of ${n.rec.name}:`))
      TtlOffice.defs().forEach(d => {
        var h = TtlOffice.holder(s, n.key, d.id)
        p.tell(Text.of(`  ${d.title}: ${h ? `${h.name} (#${h.sid})${h.counts ? '' : ` - no effect: ${h.why}`}` : 'empty'}`))
      })
      return 1
    }))
    .then(Commands.literal('appoint').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      TtlOffice.appoint(server(ctx), p, String(w[0]).toLowerCase(), Number(String(w[1] || '').replace('#', '')))
      return 1
    }))))
    .then(Commands.literal('dismiss').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      TtlOffice.dismiss(server(ctx), p, String(words(ctx)[0]).toLowerCase())
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
