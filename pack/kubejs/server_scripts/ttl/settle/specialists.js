// priority: 55
// Craftsmen of Dwargon (GD-T8, world/build/GRAND_DESIGN.md §4 T8; knobs design/data/settle.toml [specialists] [[specialist]]).
// Rimuru goes to Dwargon for artisans (ep. 3); Kaijin and his men join him (ep. 5).
//   Hire     `/ttl settle specialist hire <specialist> <building>` (the nation's owner, at the Dwargo market: by a keeper of a
//            shop of [specialists] market, or from the "Hire a master" button of the Dwargo smith's screen): the owner
//            min_band or better with `faction`, a registered building of the specialist's type in one of the nation's
//            settlements (<building> = its number in the first settlement, <settlement n>.<building n>, or the type) with
//            no master yet, a free bed (TtlTribes.freeHousing: buildings' housing - tribe residents - masters), at most
//            per_tier masters in that settlement; hire_cost from the treasury (a sink). A TtlDay timer of arrive_hours.
//   Arrive   a real Tensura dwarf with the specialist's vanilla profession (NoAI, persistent, invulnerable: its own trade
//            screen; tags ttl.specialist, ttl.spec.<nation>.<n>) stands in the building; summoned again by the keeper pass
//            when it is missing and its chunk is loaded. While it is there the building's matching job (`job`) works
//            x `mult` (TtlWorkers.mult).
//   Wage     the `specialists` step of world_day (order 19): on the first run of an economy week every master's wage from the
//            treasury (a sink); unpaid_weeks unpaid weeks in a row, or the owner Hostile with the faction, and it goes home
//            (entity removed, an urgent `output` ledger line). Battlewill and magic trainers are never specialists (G10).
// Hooks: TtlSpecialists.feeFns.push(fn(server, key, def) -> multiplier) (GD-T12b: a pact with Dwargon halves the fee, notice/pacts.js;
//        SO-M1 "request craftsmen"); the cap per settlement + TtlPacts.slots (the same pact: one more master).
// API: TtlSpecialists.defs() · def(id) · hire(server, player, id, bref) · arrive(server, key, sn, n) · daily(server)
//      · wages(server, key, force) · here(s) · count(server, key) · lines(server, key) · keep(server)
// Record (inside `ttl.settle`): settlement s.specialists [{n, id, b, st (coming|here), at, due, tid, by, unpaid, paidWk,
//   since}]; nation record r.specSeq; server `ttl.spec.test` (JSON {atmarket: {uuid: 1}}).
const TtlSpecialists = {
  TAG: 'ttl.specialist',
  TEST: 'ttl.spec.test',
  H: 3600000,
  feeFns: [],

  conf() {
    return (TtlData.settle || {}).specialists || {}
  },

  defs() {
    return (TtlData.settle || {}).specialist || []
  },

  def(id) {
    var out = null
    this.defs().forEach(d => { if (String(d.id) === String(id)) out = d })
    return out
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  tag(key, n) {
    return `ttl.spec.${key}.${n}`
  },

  here(s) {
    return (s && s.specialists || []).filter(x => x.st === 'here')
  },

  // Masters of a nation (coming or there): they take beds.
  count(server, key) {
    var n = 0
    TtlSettle.of(server, key).forEach(s => { n += (s.specialists || []).length })
    return n
  },

  testState(server) {
    try {
      var raw = String(server.persistentData.getString(this.TEST) || '')
      var v = raw ? JSON.parse(raw) : {}
      if (!v.atmarket) v.atmarket = {}
      return v
    } catch (e) {
      return { atmarket: {} }
    }
  },

  // By a keeper of a shop of the market (or the test hook).
  atMarket(server, player) {
    if (this.testState(server).atmarket[String(TtlLife.uuid(player))]) return true
    var m = String(this.conf().market || 'dwargo')
    try {
      return (TtlShop.conf().shop || []).some(sh => String(sh.market) === m && TtlShop.near(server, player, String(sh.id)))
    } catch (e) {
      return false
    }
  },

  // {s, b} of a building reference in the nation's record list.
  locate(list, ref) {
    var r = String(ref)
    var m = /^(\d+)\.(\d+)$/.exec(r)
    var out = null
    if (m) {
      list.forEach(s => { if (Number(s.n) === Number(m[1])) (s.buildings || []).forEach(b => { if (Number(b.b) === Number(m[2])) out = { s: s, b: b } }) })
      return out
    }
    if (/^\d+$/.test(r)) {
      var first = list[0]
      ;((first || {}).buildings || []).forEach(b => { if (Number(b.b) === Number(r)) out = { s: first, b: b } })
      return out
    }
    list.forEach(s => (s.buildings || []).forEach(b => {
      if (!out && String(b.type) === r && !(s.specialists || []).some(x => Number(x.b) === Number(b.b))) out = { s: s, b: b }
    }))
    return out
  },

  fee(server, key, d) {
    var fee = TtlEcon.amount(this.conf().hire_cost || { gold: 15 })
    this.feeFns.forEach(fn => {
      try {
        var m = Number(fn(server, key, d))
        if (isFinite(m) && m >= 0) fee = Math.round(fee * m)
      } catch (e) {
        console.error(`[ttl] specialists: a fee hook failed: ${e}`)
      }
    })
    return fee
  },

  hire(server, player, id, bref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: masters come only to souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var c = this.conf()
    var d = this.def(id)
    if (!d) throw `kind: no specialist ${id} (${this.defs().map(x => x.id).join(', ')})`
    if (!this.atMarket(server, player)) throw `market: hire a master at the ${TtlMarket.title(c.market || 'dwargo')} market`
    var fac = String(c.faction || 'dwargon')
    if (typeof TtlRep !== 'undefined' && !TtlRep.atLeast(player, fac, String(c.min_band || 'friendly'))) throw `standing: the masters of ${fac} come only to souls ${c.min_band || 'friendly'} with them`
    var all = TtlSettle.readAll(server)
    var r = TtlSettle.rec(all, nat.key)
    var at = this.locate(r.list, bref || d.building)
    if (!at) throw `building: ${nat.rec.name} has no ${(TtlSettle.type(d.building) || { title: d.building }).title} ${bref || ''} without a master`
    if (String(at.b.type) !== String(d.building)) throw `building: a ${d.title} works in a ${(TtlSettle.type(d.building) || { title: d.building }).title}`
    at.s.specialists = at.s.specialists || []
    if (at.s.specialists.some(x => Number(x.b) === Number(at.b.b))) throw `taken: a master already works the ${(TtlSettle.type(at.b.type) || { title: at.b.type }).title} #${at.b.b}`
    var cap = this.num((c.per_tier || {})[TtlSettle.tierOf(at.s)], 1) + (typeof TtlPacts !== 'undefined' ? TtlPacts.slots(server, nat.key) : 0) // GD-T12b: a pact with Dwargon
    if (at.s.specialists.length >= cap) throw `cap: a ${TtlSettle.tierOf(at.s)} houses at most ${cap} master${cap === 1 ? '' : 's'}`
    var beds = typeof TtlTribes !== 'undefined' ? TtlTribes.freeHousing(server, nat.key) : 1
    if (beds < 1) throw 'housing: no free bed for a master (register a house or an inn)'
    var fee = this.fee(server, nat.key, d)
    var nall = TtlNations.all(server)
    if (Number(nall[nat.key].treasury || 0) < fee) throw `funds: a master costs ${TtlEcon.text(fee)} from the treasury`
    nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - fee
    nall[nat.key].specSeq = Number(nall[nat.key].specSeq || 0) + 1
    var n = nall[nat.key].specSeq
    TtlNations.save(server, nall)
    if (fee > 0) TtlEcon.note(server, 'sink', fee, 'settle:specialist')
    var now = Date.now()
    var dur = Math.round(this.num(c.arrive_hours, 24) * this.H)
    var tid = `spec.${nat.key}.${n}`
    var sp = { n: n, id: String(d.id), b: Number(at.b.b), st: 'coming', at: now, due: now + dur, tid: tid, by: String(player.username), unpaid: 0, paidWk: TtlEcon.weekKey() }
    at.s.specialists.push(sp)
    TtlSettle.log(at.s, `A ${d.title} is hired in Dwargo for the ${(TtlSettle.type(at.b.type) || { title: at.b.type }).title}`)
    TtlSettle.saveAll(server, all)
    TtlDay.timer(server, tid, now, dur, 'specialist', { key: nat.key, s: Number(at.s.n), n: n })
    console.info(`[ttl] specialists: ${player.username} hired a ${d.id} for the ${at.b.type} #${at.b.b} of ${at.s.name} (${fee} bronze), due in ${this.num(c.arrive_hours, 24)} h`)
    return { sp: sp, s: at.s, fee: fee, d: d }
  },

  // {all, s, sp} of a record, or null.
  find(server, key, sn, n) {
    var all = TtlSettle.readAll(server)
    var out = null
    TtlSettle.rec(all, key).list.forEach(s => {
      if (Number(s.n) !== Number(sn)) return
      ;(s.specialists || []).forEach(sp => { if (Number(sp.n) === Number(n)) out = { all: all, s: s, sp: sp } })
    })
    return out
  },

  // The timer `specialist` handler: the master arrives and stands in the building.
  arrive(server, key, sn, n) {
    var f = this.find(server, key, sn, n)
    if (!f) {
      console.warn(`[ttl] specialists: no master ${n} in settlement ${sn} of ${key} to arrive`)
      return false
    }
    var d = this.def(f.sp.id) || { title: f.sp.id }
    f.sp.st = 'here'
    f.sp.since = Date.now()
    TtlSettle.log(f.s, `The ${d.title} from Dwargo arrives`)
    TtlSettle.saveAll(server, f.all)
    this.summon(server, key, f.s, f.sp)
    console.info(`[ttl] specialists: the ${f.sp.id} #${n} arrived at ${f.s.name} (${key})`)
    try {
      TtlAway.noteNation(server, key, 'output', { place: f.s.name, what: `a ${d.title} from Dwargo arrived` }, { key: `spec:${key}:${n}` })
    } catch (e) {
      console.warn(`[ttl] specialists: ledger line failed: ${e}`)
    }
    return true
  },

  buildingOf(s, sp) {
    var out = null
    ;(s.buildings || []).forEach(b => { if (Number(b.b) === Number(sp.b)) out = b })
    return out
  },

  // A standing place inside the box: the first column cell from the middle with a solid block under two free ones.
  standIn(server, box) {
    var level = server.getLevel('minecraft:overworld')
    var x0 = Math.min(box[0], box[3])
    var x1 = Math.max(box[0], box[3])
    var z0 = Math.min(box[2], box[5])
    var z1 = Math.max(box[2], box[5])
    var y0 = Math.min(box[1], box[4])
    var y1 = Math.max(box[1], box[4]) + 1
    var cx = Math.floor((x0 + x1) / 2)
    var cz = Math.floor((z0 + z1) / 2)
    var cells = [[cx, cz]]
    for (var x = x0; x <= x1; x++) for (var z = z0; z <= z1; z++) if (x !== cx || z !== cz) cells.push([x, z])
    cells.sort((a, b) => (Math.abs(a[0] - cx) + Math.abs(a[1] - cz)) - (Math.abs(b[0] - cx) + Math.abs(b[1] - cz)))
    var free = (x, y, z) => {
      var bl = level.getBlock(x, y, z)
      return bl.id === 'minecraft:air' || bl.id === 'minecraft:cave_air' || !bl.blockState.isSolid()
    }
    for (var i = 0; i < cells.length; i++) {
      var c = cells[i]
      for (var y = y0; y <= y1; y++) {
        var under = level.getBlock(c[0], y - 1, c[1])
        if (under.blockState.isSolid() && free(c[0], y, c[1]) && free(c[0], y + 1, c[1])) return { x: c[0] + 0.5, y: y, z: c[1] + 0.5 }
      }
    }
    return { x: cx + 0.5, y: y0 + 1, z: cz + 0.5 }
  },

  loaded(server, x, y, z) {
    return TtlCmd.run(server, `execute in minecraft:overworld if loaded ${Math.floor(x)} ${Math.floor(y)} ${Math.floor(z)}`) > 0
  },

  entities(server, key, n) {
    var out = []
    var tag = this.tag(key, n)
    try {
      server.getLevel('minecraft:overworld').getEntities().forEach(e => { if (e.getTags().contains(tag)) out.push(e) })
    } catch (e) {
      console.warn(`[ttl] specialists: entity scan failed: ${e}`)
    }
    return out
  },

  summon(server, key, s, sp) {
    var b = this.buildingOf(s, sp)
    if (!b || !b.box) return false
    var mid = [Math.floor((b.box[0] + b.box[3]) / 2), Math.floor((b.box[1] + b.box[4]) / 2), Math.floor((b.box[2] + b.box[5]) / 2)]
    if (!this.loaded(server, mid[0], mid[1], mid[2])) return false
    if (this.entities(server, key, sp.n).length) return true
    var d = this.def(sp.id) || {}
    var pos = this.standIn(server, b.box)
    var nbt = `{NoAI:1b,PersistenceRequired:1b,Invulnerable:1b,Silent:1b,Profession:"${String(d.profession || 'minecraft:weaponsmith')}",MerchantLevel:3,CustomName:'${JSON.stringify(String(d.title || 'Master'))}',Tags:["${this.TAG}","${this.tag(key, sp.n)}"]}`
    var ok = TtlCmd.run(server, `execute in minecraft:overworld run summon tensura:dwarf ${pos.x} ${pos.y} ${pos.z} ${nbt}`) > 0
    if (ok) console.info(`[ttl] specialists: the ${sp.id} #${sp.n} stands at ${pos.x} ${pos.y} ${pos.z} (${s.name})`)
    else console.error(`[ttl] specialists: summoning the ${sp.id} #${sp.n} at ${pos.x} ${pos.y} ${pos.z} failed`)
    return ok
  },

  // Masters present whose entity is missing (a chunk unloaded at arrival, a kill command) stand again; strays go.
  keep(server) {
    var self = this
    var all = TtlSettle.readAll(server)
    var known = {}
    Object.keys(all).forEach(key => (all[key].list || []).forEach(s => (s.specialists || []).forEach(sp => {
      known[self.tag(key, sp.n)] = 1
      if (sp.st === 'here') self.summon(server, key, s, sp)
    })))
    try {
      server.getLevel('minecraft:overworld').getEntities().forEach(e => {
        if (!e.getTags().contains(self.TAG)) return
        var mine = false
        var arr = e.getTags().toArray()
        for (var i = 0; i < arr.length; i++) if (known[String(arr[i])]) mine = true
        if (!mine) e.discard()
      })
    } catch (e) {
      console.warn(`[ttl] specialists: stray check failed: ${e}`)
    }
  },

  leave(server, key, s, sp, why) {
    var d = this.def(sp.id) || { title: sp.id }
    s.specialists = (s.specialists || []).filter(x => Number(x.n) !== Number(sp.n))
    this.entities(server, key, sp.n).forEach(e => e.discard())
    TtlDay.cancel(server, sp.tid)
    TtlSettle.log(s, `The ${d.title} went home: ${why}`)
    console.info(`[ttl] specialists: the ${sp.id} #${sp.n} of ${s.name} went home (${why})`)
    try {
      TtlAway.noteNation(server, key, 'output', { place: s.name, what: `the ${d.title} went home to Dwargon: ${why}` }, { urgent: true, key: `spec:${key}:${sp.n}` })
    } catch (e) {
      console.warn(`[ttl] specialists: ledger line failed: ${e}`)
    }
  },

  // The weekly wage (the first run of an economy week, or force): unpaid weeks in a row send a master home.
  wages(server, key, force) {
    var all = TtlSettle.readAll(server)
    var r = TtlSettle.rec(all, key)
    var wk = TtlEcon.weekKey()
    var c = this.conf()
    var wage = TtlEcon.amount(c.wage || { gold: 2 })
    var nall = TtlNations.all(server)
    var nat = nall[key]
    if (!nat) return 0
    var hostile = false
    try {
      var op = TtlSub.online(server, String(nat.owner || ''))
      if (op && typeof TtlRep !== 'undefined') hostile = TtlRep.atMost(op, String(c.faction || 'dwargon'), 'hostile')
    } catch (e) {
      hostile = false
    }
    var paid = 0
    var gone = []
    var self = this
    r.list.forEach(s => (s.specialists || []).slice().forEach(sp => {
      if (hostile) {
        gone.push({ s: s, sp: sp, why: `your owner is hostile with ${c.faction || 'dwargon'}` })
        return
      }
      if (!force && sp.paidWk === wk) return
      sp.paidWk = wk
      if (Number(nat.treasury || 0) >= wage) {
        nat.treasury = Number(nat.treasury || 0) - wage
        paid += wage
        sp.unpaid = 0
      } else {
        sp.unpaid = Number(sp.unpaid || 0) + 1
        console.info(`[ttl] specialists: the ${sp.id} #${sp.n} of ${s.name} was not paid (${sp.unpaid} week${sp.unpaid === 1 ? '' : 's'})`)
        if (sp.unpaid >= self.num(c.unpaid_weeks, 2)) gone.push({ s: s, sp: sp, why: `${sp.unpaid} weeks without a wage` })
      }
    }))
    TtlNations.save(server, nall)
    if (paid > 0) TtlEcon.note(server, 'sink', paid, 'settle:specialist_wage')
    gone.forEach(g => self.leave(server, key, g.s, g.sp, g.why))
    TtlSettle.saveAll(server, all)
    return paid
  },

  daily(server) {
    var self = this
    Object.keys(TtlSettle.readAll(server)).forEach(key => {
      try {
        if (TtlNations.all(server)[key]) self.wages(server, key, false)
      } catch (e) {
        console.error(`[ttl] specialists: wages of ${key} failed: ${e}`)
      }
    })
    this.keep(server)
  },

  lines(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => (s.specialists || []).forEach(sp => {
      var d = self.def(sp.id) || { title: sp.id }
      var b = self.buildingOf(s, sp)
      out.push(`  ${s.name}: ${d.title} at the ${b ? (TtlSettle.type(b.type) || { title: b.type }).title : '?'} #${sp.b} · ${sp.st === 'here' ? `x${d.mult || 1} output` : `arrives in ${Math.max(0, Math.ceil((Number(sp.due) - Date.now()) / 3600000))} h`}${sp.unpaid ? ` · unpaid ${sp.unpaid} week${sp.unpaid === 1 ? '' : 's'}` : ''}`)
    }))
    if (!out.length) out.push(`  no masters (hire one at the ${TtlMarket.title(this.conf().market || 'dwargo')} market: /ttl settle specialist hire <kind> <building>)`)
    return out
  }
}

TtlDay.onTimer('specialist', (server, t) => {
  var p = t.p || {}
  TtlSpecialists.arrive(server, String(p.key), Number(p.s), Number(p.n))
})
TtlDay.step(19, 'specialists', (server, day) => TtlSpecialists.daily(server))

// The masters' output multiplier (CL3 hook): x mult for the job its kind works, in the building it stands in.
TtlWorkers.mult((server, key, s, b, job) => {
  var m = 1
  TtlSpecialists.here(s).forEach(sp => {
    var d = TtlSpecialists.def(sp.id)
    if (d && Number(sp.b) === Number(b.b) && String(d.job) === String(job.id)) m *= TtlSpecialists.num(d.mult, 1.5)
  })
  return m
})

// "Hire a master" at the Dwargo market's shops.
;(function () {
  var m = String(TtlSpecialists.conf().market || 'dwargo')
  ;(TtlShop.conf().shop || []).filter(sh => String(sh.market) === m).forEach(sh => {
    var h = TtlShop.hooks[String(sh.id)] || {}
    var prev = h.buttons
    h.buttons = (server, player, shop) => (prev ? prev(server, player, shop) || [] : []).concat([{ slot: 53, item: 'minecraft:anvil', name: 'Hire a master', color: '#FDC300',
      lore: [`${TtlEcon.text(TtlEcon.amount(TtlSpecialists.conf().hire_cost || { gold: 15 }))} from your treasury, ${TtlEcon.text(TtlEcon.amount(TtlSpecialists.conf().wage || { gold: 2 }))} a week`, '/ttl settle specialist hire <kind> <building>'],
      command: 'ttl settle specialist' }])
    TtlShop.hooks[String(sh.id)] = h
  })
})()

// Players (Life 2, nation members):
//   /ttl settle specialist                                  your nation's masters and the kinds to hire
//   /ttl settle specialist hire <specialist> <building>     the owner, at the Dwargo market
// Ops: /ttl settle specialist test <player> atmarket on|off | arrive | wages | keep
//      /ttl settle specialist expect <player> count <n> | here <n> | entity <n> | unpaid <n> | timer yes|no |
//                                       tryhire <kind> <building> ok|<reason> | fee <kind> <bronze> (the hire fee now)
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
      console.info(`[ttl] specialists: command refused: ${e}`)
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
      console.info(`[ttl] specialists: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])
  var all = (s, key) => {
    var out = []
    TtlSettle.of(s, key).forEach(x => (x.specialists || []).forEach(sp => out.push({ s: x, sp: sp })))
    return out
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    if (a[1] === 'atmarket') {
      var st = TtlSpecialists.testState(s)
      if (a[2] === 'off') delete st.atmarket[String(TtlLife.uuid(p))]
      else st.atmarket[String(TtlLife.uuid(p))] = 1
      s.persistentData.putString(TtlSpecialists.TEST, JSON.stringify(st))
    } else {
      var n = TtlNations.require(s, p)
      if (a[1] === 'arrive') all(s, n.key).filter(x => x.sp.st === 'coming').forEach(x => { if (!TtlDay.finish(s, x.sp.tid, 'test')) TtlSpecialists.arrive(s, n.key, x.s.n, x.sp.n) })
      else if (a[1] === 'wages') TtlSpecialists.wages(s, n.key, true)
      else if (a[1] === 'keep') TtlSpecialists.keep(s)
      else throw 'settle specialist test <player> atmarket on|off | arrive | wages | keep'
    }
    say(ctx, `specialists: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var list = n ? all(s, n.key) : []
    var got
    if (a[1] === 'count') got = String(list.length)
    else if (a[1] === 'here') got = String(list.filter(x => x.sp.st === 'here').length)
    else if (a[1] === 'entity') {
      var c = 0
      list.forEach(x => { c += TtlSpecialists.entities(s, n.key, x.sp.n).length })
      got = String(c)
    } else if (a[1] === 'timer') {
      var t = TtlDay.timers(s)
      got = list.some(x => x.sp.st === 'coming' && t[x.sp.tid] && t[x.sp.tid].k === 'specialist') ? 'yes' : 'no'
    } else if (a[1] === 'unpaid') got = String(list.reduce((m, x) => Math.max(m, Number(x.sp.unpaid || 0)), 0))
    else if (a[1] === 'fee') got = String(TtlSpecialists.fee(s, TtlNations.require(s, p).key, TtlSpecialists.def(a[2]))) // GD-T12b: the pact's half fee
    else if (a[1] === 'tryhire') {
      try {
        TtlSpecialists.hire(s, p, a[2], a[3])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] specialists: refused: ${e}`)
        got = reason(e)
      }
    } else throw 'settle specialist expect <player> count|here|entity|unpaid <n> | timer yes|no | tryhire <kind> <building> ok|<reason> | fee <kind> <bronze>'
    if (got !== want) throw `specialists ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `specialists ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('settle').then(Commands.literal('specialist')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var nat = TtlNations.require(s, p)
      p.tell(Text.gold(`Masters of ${nat.rec.name}:`))
      TtlSpecialists.lines(s, nat.key).forEach(l => p.tell(Text.of(l)))
      TtlSpecialists.defs().forEach(d => p.tell(Text.gray(`  ${d.id}: ${d.title} for a ${(TtlSettle.type(d.building) || { title: d.building }).title} (x${d.mult} ${d.job})`)))
      return 1
    }))
    .then(Commands.literal('hire').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var r = TtlSpecialists.hire(server(ctx), p, w[0], w[1] || '')
      p.tell(Text.green(`A ${r.d.title} sets out from Dwargo for ${r.s.name} (${TtlEcon.text(r.fee)}): here in ${TtlSpecialists.num(TtlSpecialists.conf().arrive_hours, 24)} h.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
