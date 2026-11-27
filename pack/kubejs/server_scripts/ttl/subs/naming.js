// priority: 59
// The Name Ledger (GD-T1, world/build/GRAND_DESIGN.md §4 T1; data design/data/subs.toml [naming] [names]). Naming is an
// act of state, and Tensura already charges for it (the namer's magicule, sleep mode): we add no second naming command
// and no extra cost. A listener on Tensura's NAMING_EVENT (an Architectury event, Wave 0 probe `naming`: the script
// function registers as the listener and EventResult.interruptFalse vetoes) checks every naming by a Life 2 soul:
//   refused (vetoed, the soul is told why): a name outside [names] min..max letters, a reserved name (rule R1, G6: the
//   [names] reserved list and every story.toml cast id), a name already given on this server (the ledger ttl.names), a
//   soul whose name slots are full (TtlSub.slots; "Your soul cannot carry another name (5/5)").
//   accepted: one tick later the entity is enlisted on the roster with the naming type (loyalty seed Subdue 40 / Evolve 60
//   / Endow 80), the ledger gets the row, the namer gains [naming] renown (low/medium/high; at most renown_week a week),
//   #world-news gets "X names the goblin Y" (news kind `naming`) and the namer's nation an away note.
// When Tensura puts a namer into sleep mode (ENTER_SLEEP_MODE_EVENT), the nation gets a regency line in the away ledger.
// A /reload cannot remove a registered listener (Wave 0): each load registers a new one and the older ones go inert
// (a generation stamp in server persistentData ttl.naming.gen).
//
// API: TtlNaming.refusal(server, player, name) -> reason | null · ledger(server) · accept(server, player, entity, type, name)
//      TtlNaming.nameAs(server, player, entity, type, name) (tests: Tensura's own server-side naming call)
// Server persistentData `ttl.names` (JSON {lowercase name: {owner, sid, at, type}}). Player persistentData
// `ttl.naming.week` (JSON {week, n}: renown from names this ISO week).
const TtlNaming = {
  KEY: 'ttl.names',
  WEEK: 'ttl.naming.week',
  GEN: 'ttl.naming.gen',

  cls(name) {
    try {
      return Java.loadClass(name)
    } catch (e) {
      console.warn(`[ttl] naming: ${name} not reachable: ${e}`)
      return null
    }
  },

  conf() {
    return (TtlData.subs || {}).naming || {}
  },

  names() {
    return (TtlData.subs || {}).names || {}
  },

  ledger(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] naming: ledger unreadable: ${e}`)
      return {}
    }
  },

  saveLedger(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  reserved() {
    var out = (this.names().reserved || []).map(n => String(n).toLowerCase())
    try {
      ;((TtlData.story && TtlData.story.npc) || []).forEach(n => {
        if (n.id) out.push(String(n.id).toLowerCase())
        if (n.name) out.push(String(n.name).toLowerCase().split(' ')[0])
      })
    } catch (e) {
      // no cast table
    }
    return out
  },

  // Why this soul may not give this name now, or null.
  refusal(server, player, name) {
    name = String(name || '').trim()
    var n = this.names()
    var min = Number(n.min || 3)
    var max = Number(n.max || 16)
    if (!new RegExp(`^[A-Za-z][A-Za-z' -]{${min - 1},${max - 1}}$`).test(name)) return `A name has ${min}-${max} letters.`
    var low = name.toLowerCase()
    if (this.reserved().indexOf(low) >= 0) return `"${name}" belongs to someone the world already knows.`
    if (this.ledger(server)[low]) return `The name "${name}" is already given.`
    if (typeof TtlSub !== 'undefined') {
      var uuid = TtlSub.uid(player)
      var used = TtlSub.used(server, uuid)
      var slots = TtlSub.slots(server, player)
      if (used >= slots) return `Your soul cannot carry another name (${used}/${slots}).`
    }
    return null
  },

  typeKey(type) {
    var t = String(type || '').toUpperCase()
    return t === 'LOW' ? 'low' : t === 'MEDIUM' ? 'medium' : t === 'HIGH' ? 'high' : ''
  },

  // After an accepted naming: roster, ledger, renown (weekly cap), news, away note.
  accept(server, player, entity, type, name) {
    var key = this.typeKey(type)
    var sid = 0
    if (typeof TtlSub !== 'undefined') {
      var r = TtlSub.enlist(server, player, entity, key)
      if (r.ok) sid = r.id
      else if (r.why === 'enlisted') {
        // The poll was quicker: give the entry its naming type and loyalty seed.
        sid = TtlSub.sidOf(entity)
        var f = TtlSub.find(server, sid)
        if (f) {
          var rec = TtlSub.record(server, f.owner)
          var x = TtlSub.entry(rec, sid)
          x.naming = key
          x.loy = Number(((TtlSub.part('loyalty').start || {})[key || 'unknown']) || x.loy)
          TtlSub.save(server, f.owner, rec)
        }
      } else console.warn(`[ttl] naming: ${name} not enlisted (${r.why})`)
    }
    var led = this.ledger(server)
    led[String(name).toLowerCase()] = { owner: TtlLife.uuid(player), sid: sid, at: Date.now(), type: key }
    this.saveLedger(server, led)
    var c = this.conf()
    var want = Number((c.renown || {})[key] || 0)
    var week = TtlEcon.weekKey()
    var w = {}
    try {
      w = JSON.parse(String(player.persistentData.getString(this.WEEK) || '{}'))
    } catch (e) {
      w = {}
    }
    if (w.week !== week) w = { week: week, n: 0 }
    var gain = Math.max(0, Math.min(want, Number(c.renown_week || 6) - Number(w.n || 0)))
    if (gain > 0) {
      w.n = Number(w.n || 0) + gain
      player.persistentData.putString(this.WEEK, JSON.stringify(w))
      TtlRep.addRenown(server, player, gain, `named ${name}`)
    }
    var kind = String(entity.type).replace(/^.*:/, '').replace(/_/g, ' ')
    var nation = null
    try {
      nation = TtlNations.of(server, player)
    } catch (e) {
      nation = null
    }
    if (c.news !== false && typeof TtlNews !== 'undefined') {
      try {
        TtlNews.kind(server, 'naming', { a: nation ? nation.rec.name : 'the wilds', what: `${player.username} names the ${kind} ${name}` })
      } catch (e) {
        console.warn(`[ttl] naming: news failed: ${e}`)
      }
    }
    if (nation && key === 'high' && typeof TtlNotice !== 'undefined') try { TtlNotice.heat(server, nation.key, 'endow') } catch (e) { console.error(`[ttl] naming: notice heat failed: ${e}`) } // GD-T12b: an Endow naming (Tensura's HIGH type; heat max 3 a week)
    try {
      if (nation && typeof TtlAway !== 'undefined') TtlAway.noteNation(server, nation.key, 'name', { what: `${player.username} named the ${kind} ${name}` })
    } catch (e) {
      console.warn(`[ttl] naming: away note failed: ${e}`)
    }
    console.info(`[ttl] naming: ${player.username} named the ${kind} ${name} (${key || 'unknown'}), #${sid}, renown +${gain}`)
    return { sid: sid, renown: gain }
  },

  // ---- the listeners -------------------------------------------------------------------------------------------------

  // The generation in force (server persistentData survives a /reload; java.lang.System is not allowed from scripts).
  gen(server) {
    try {
      return String(server.persistentData.getString(this.GEN) || '')
    } catch (e) {
      return ''
    }
  },

  register(server) {
    var TEE = this.cls('io.github.manasmods.tensura.event.TensuraEntityEvents')
    var ER = this.cls('dev.architectury.event.EventResult')
    if (!TEE || !ER) return false
    var mine = String(Date.now())
    server.persistentData.putString(this.GEN, mine)
    var self = this
    var naming = (sub, owner, ep, cost, type, nm) => {
      try {
        if (!owner || self.gen(owner.getServer()) !== mine) return ER.pass()
        if (!owner || !owner.isPlayer || !owner.isPlayer() || TtlLife.phase(owner) !== 'life2') return ER.pass()
        var name = String(nm.get())
        var srv = owner.getServer()
        var why = self.refusal(srv, owner, name)
        if (why) {
          owner.tell(Text.red(why))
          console.info(`[ttl] naming: ${owner.username} refused "${name}": ${why}`)
          return ER.interruptFalse()
        }
        var t = String(type.get())
        srv.scheduleInTicks(1, () => {
          try {
            self.accept(srv, owner, sub, t, name)
          } catch (e) {
            console.error(`[ttl] naming: accepting ${name} failed: ${e}`)
          }
        })
      } catch (e) {
        console.error(`[ttl] naming: listener failed: ${e}`)
      }
      return ER.pass()
    }
    var sleep = (e, time, drain) => {
      try {
        if (!e || self.gen(e.getServer()) !== mine) return ER.pass()
        if (e && e.isPlayer && e.isPlayer() && typeof TtlAway !== 'undefined') {
          var n = TtlNations.of(e.getServer(), e)
          if (n) TtlAway.noteNation(e.getServer(), n.key, 'name', { what: `${e.username} fell into a deep sleep after giving a name; the others keep the realm` })
          console.info(`[ttl] naming: ${e.username} sleeps after a naming (regency line)`)
        }
      } catch (err) {
        console.error(`[ttl] naming: sleep listener failed: ${err}`)
      }
      return ER.pass()
    }
    var ok = true
    try {
      TEE.NAMING_EVENT.register(naming)
    } catch (e) {
      ok = false
      console.error(`[ttl] naming: NAMING_EVENT listener not registered, the poll enlists instead: ${e}`)
    }
    try {
      TEE.ENTER_SLEEP_MODE_EVENT.register(sleep)
    } catch (e) {
      console.warn(`[ttl] naming: sleep listener not registered: ${e}`)
    }
    console.info(`[ttl] naming: listeners registered (generation ${mine})`)
    return ok
  },

  // Tensura's own server-side naming (what its naming screen sends; Wave 0 probe `naming`): for tests and staff.
  nameAs(server, player, entity, type, name) {
    var RNP = this.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket')
    var NT = this.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket$NamingType')
    if (!RNP || !NT) throw 'Tensura naming classes not reachable'
    RNP.name(entity, player, NT[String(type).toUpperCase()], String(name))
  }
}

// Registered on the first tick after a (re)load (a /reload does not fire ServerEvents.loaded); the new generation makes
// the listeners of the older load inert.
TtlNaming.started = false
ServerEvents.tick(event => {
  if (TtlNaming.started) return
  TtlNaming.started = true
  try {
    TtlNaming.register(event.server)
  } catch (e) {
    console.error(`[ttl] naming: registration failed: ${e}`)
  }
})

// Ops: /ttl naming test <player> name <low|medium|high> <name>   Tensura names the nearest unowned goblin-kind for the soul
//      /ttl naming test <player> forget <name>                    the ledger row goes (test reset)
//      /ttl naming expect <player> refused <name> yes|no · ledger <name> yes|no · renownweek <n> · enlisted <name> yes|no
// Every expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] naming: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }

  var test = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    if (a[0] === 'name') {
      var best = null
      var bd = 1e9
      p.level.getEntitiesWithin(p.boundingBox.inflate(16)).forEach(e => {
        if (e.isPlayer() || !e.isLiving() || String(e.type).indexOf('tensura:') !== 0) return
        if (TtlSub.tname(e) || TtlSub.powner(e) || e.getTags().contains('ttl.probe')) return
        var d = Math.abs(e.x - p.x) + Math.abs(e.z - p.z)
        if (d < bd) {
          bd = d
          best = e
        }
      })
      if (!best) throw `no unnamed Tensura entity within 16 blocks of ${p.username}`
      TtlNaming.nameAs(s, p, best, a[1], a[2])
      say(ctx, `naming: ${p.username} named the ${best.type} "${a[2]}" (${a[1]}); name now "${TtlSub.tname(best)}"`)
    } else if (a[0] === 'forget') {
      var led = TtlNaming.ledger(s)
      delete led[String(a[1]).toLowerCase()]
      TtlNaming.saveLedger(s, led)
      p.persistentData.remove(TtlNaming.WEEK)
      say(ctx, `naming: ${a[1]} forgotten`)
    } else throw 'naming test <player> name <low|medium|high> <name> | forget <name>'
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var got
    if (a[0] === 'refused') got = TtlNaming.refusal(s, p, a[1]) ? 'yes' : 'no'
    else if (a[0] === 'ledger') got = TtlNaming.ledger(s)[String(a[1]).toLowerCase()] ? 'yes' : 'no'
    else if (a[0] === 'renownweek') {
      var w = {}
      try {
        w = JSON.parse(String(p.persistentData.getString(TtlNaming.WEEK) || '{}'))
      } catch (e) {
        w = {}
      }
      got = String(w.week === TtlEcon.weekKey() ? Number(w.n || 0) : 0)
    } else if (a[0] === 'enlisted') got = TtlSub.list(s, TtlSub.uid(p)).some(x => String(x.tname) === a[1]) ? 'yes' : 'no'
    else throw 'naming expect <player> refused <name> yes|no | ledger <name> yes|no | renownweek <n> | enlisted <name> yes|no'
    if (got !== want) throw `naming ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `naming ${p.username}: ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('naming').requires(src => src.hasPermission(2))
    .then(Commands.literal('test').then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test)))))
    .then(Commands.literal('expect').then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
