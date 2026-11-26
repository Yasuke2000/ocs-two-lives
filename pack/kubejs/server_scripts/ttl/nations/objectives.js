// priority: 57
// Nation weekly objectives (SO-M3, SOCIETY_RESEARCH M3, ECONOMY_POLITICS_DESIGN §5.10, world/build/GRAND_DESIGN.md §4b.2;
// data design/data/nations.toml [objectives] [[objective]]). MEMBERS PULL TOGETHER: three shared goals per nation per week.
//   Roll     the world_day step `objectives` (order 66) gives every nation per_week objectives on the first run of an ISO
//            week (TtlEcon.weekKey); a nation without this week's objectives (founded mid-week) gets them on the next run.
//            Rows are drawn by weight from the enabled rows whose `needs` the nation meets, one per type; each draws its
//            target from [low, high] + per_member x (members - 1). Nothing rolls at login (GR2).
//   Count    the packages that see a deed call TtlObjectives.count(server, nationKey, type, n) (or countPlayer / countUuid):
//            deposit (nations.js), requests (quests/requests.js), wants (market/market.js), haul (market/caravan.js), envoy
//            (nations/envoy.js), produce (settle/workers.js). State types (treaty, road, and later ones registered with
//            TtlObjectives.type(id, {check(server, key) -> progress})) are read by the step, by `/ttl nation objectives`
//            and by the test hook. Offline members count: the counters live on the server.
//   Done     the first time an objective reaches its target: `reward` into the treasury (a faucet `objective:<id>`, at most
//            [objectives] reward_cap a week per nation; above it renown only), `renown` bonus renown for every member seen in
//            the last seen_days days (online now, offline at their next login: an award stored, not computed at login), a
//            `treaty` ledger line for every member and a nation message.
//   T13      they are the weekly rows of the request source `nation` (`/ttl req board nation`, quests/commands.js +line);
//            GD-T13c's duties (nations/duties.js) are its daily rows: listed, taken and reported through the same source,
//            counted as type `duties` (the row is enabled since Wave 5c).
// API: TtlObjectives.count(server, key, type, n) · countPlayer(server, player, type, n) · countUuid(server, uuid, type, n) ·
//      type(id, impl) · roll(server, key, force) · daily(server) · check(server, key) · of(server, key) · lines(server, key)
// Server persistentData `ttl.objectives` (JSON {nations: {key: {wk, list: [{id, type, title, text, n, got, done, at, reward}],
//   paid}}, renown: {uuid: n}}).
const TtlObjectives = {
  KEY: 'ttl.objectives',
  types: {},

  conf() {
    return (TtlData.nations && TtlData.nations.objectives) || {}
  },

  rows() {
    return (TtlData.nations && TtlData.nations.objective) || []
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  // A state type (GD-T11 feasts, GD-T9 contracts, GD-T6 wards register theirs): impl = {check(server, key) -> progress}.
  type(id, impl) {
    this.types[String(id)] = impl
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] objectives: state unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.nations || typeof v.nations !== 'object') v.nations = {}
    if (!v.renown || typeof v.renown !== 'object') v.renown = {}
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  of(server, key) {
    var r = this.read(server).nations[String(key)]
    return r && r.wk === TtlEcon.weekKey() ? r : null
  },

  natKeyOf(server, uuid) {
    var all = TtlNations.all(server)
    var keys = Object.keys(all)
    for (var i = 0; i < keys.length; i++) {
      try {
        if (TtlNations.membersOf(keys[i]).map(String).indexOf(String(uuid)) >= 0) return keys[i]
      } catch (e) {
        // no party data
      }
    }
    return ''
  },

  // ---- the roll ------------------------------------------------------------------------------------------------------

  meets(server, key, needs) {
    if (!needs) return true
    try {
      if (needs === 'market') return typeof TtlNationMarket !== 'undefined' && !!TtlNationMarket.of(server, key)
      if (needs === 'settlement') return typeof TtlSettle !== 'undefined' && TtlSettle.of(server, key).length > 0
      if (needs === 'workers') return typeof TtlWorkers !== 'undefined' && typeof TtlSettle !== 'undefined' && TtlSettle.of(server, key).some(s => TtlWorkers.workersOf(s).length > 0)
      if (needs === 'partner') return Object.keys(TtlNations.all(server)).length > 1
      if (needs === 'ward') return typeof TtlMandate !== 'undefined' && TtlMandate.wardsOf(server, key).length > 0 // GD-T6
    } catch (e) {
      console.warn(`[ttl] objectives: needs ${needs} unreadable: ${e}`)
      return false
    }
    return true
  },

  members(key) {
    try {
      return TtlNations.membersOf(key).length
    } catch (e) {
      return 1
    }
  },

  // Draws this week's objectives for one nation (force: even when it has them).
  roll(server, key, force, pick) {
    var v = this.read(server)
    var wk = TtlEcon.weekKey()
    var cur = v.nations[String(key)]
    if (cur && cur.wk === wk && !force) return cur
    var self = this
    var pool = this.rows().filter(r => r.enabled !== false && self.meets(server, key, r.needs ? String(r.needs) : ''))
    var n = this.num(this.conf().per_week, 3)
    var extra = Math.max(0, this.members(key) - 1)
    var list = []
    var types = {}
    if (pick && pick.length) pool = pick.map(id => self.rows().filter(r => String(r.id) === String(id))[0]).filter(r => !!r)
    while (list.length < n && pool.length) {
      var total = 0
      pool.forEach(r => { total += self.num(r.weight, 1) })
      var u = Math.random() * total
      var idx = 0
      if (pick && pick.length) idx = 0
      else {
        for (var i = 0; i < pool.length; i++) {
          u -= self.num(pool[i].weight, 1)
          if (u <= 0) {
            idx = i
            break
          }
        }
      }
      var row = pool.splice(idx, 1)[0]
      if (types[String(row.type)]) continue
      types[String(row.type)] = 1
      var t = row.target || [1, 1]
      var per = this.num(row.per_member, 0) * extra
      var lo = this.num(t[0], 1) + per
      var hi = this.num(t[1], lo) + per
      var target = Math.max(1, Math.round(lo + Math.random() * Math.max(0, hi - lo)))
      list.push({ id: String(row.id), type: String(row.type), title: String(row.title || row.id), text: String(row.text || '').replace('{n}', String(target)), n: target, got: 0, done: 0, reward: TtlEcon.amount(row.reward || {}) })
    }
    v.nations[String(key)] = { wk: wk, list: list, paid: cur && cur.wk === wk ? Number(cur.paid || 0) : 0 }
    this.write(server, v)
    console.info(`[ttl] objectives: ${(TtlNations.all(server)[key] || {}).name || key} gets ${list.map(o => `${o.id} ${o.n}`).join(', ')} for ${wk}`)
    return v.nations[String(key)]
  },

  // The world_day step: every nation without this week's objectives gets them; state types are checked.
  daily(server) {
    var all = TtlNations.all(server)
    var v = this.read(server)
    var self = this
    Object.keys(v.nations).forEach(k => { if (!all[k]) delete v.nations[k] })
    this.write(server, v)
    Object.keys(all).forEach(k => {
      try {
        self.roll(server, k, false)
        self.check(server, k)
      } catch (e) {
        console.error(`[ttl] objectives: ${k} failed: ${e}`)
      }
    })
  },

  // ---- progress ------------------------------------------------------------------------------------------------------

  stateOf(server, key, type) {
    if (type === 'treaty') return typeof TtlTreaty !== 'undefined' && TtlTreaty.of(server, key).length > 0 ? 1 : 0
    if (type === 'road') return typeof TtlNationMarket !== 'undefined' && TtlNationMarket.of(server, key) && TtlNationMarket.links(server, key) > 0 ? 1 : 0
    var impl = this.types[String(type)]
    if (impl && impl.check) return Number(impl.check(server, key)) || 0
    return null
  },

  // Reads the state types of a nation's open objectives and completes those that hold.
  check(server, key) {
    var r = this.of(server, key)
    if (!r) return 0
    var self = this
    var done = 0
    r.list.forEach(o => {
      if (o.done) return
      var st = null
      try {
        st = self.stateOf(server, key, o.type)
      } catch (e) {
        console.warn(`[ttl] objectives: ${o.type} unreadable: ${e}`)
      }
      if (st === null) return
      if (st > Number(o.got || 0)) {
        self.count(server, key, o.type, st - Number(o.got || 0))
        done++
      }
    })
    return done
  },

  count(server, key, type, n) {
    if (!key) return false
    var v = this.read(server)
    var r = v.nations[String(key)]
    if (!r || r.wk !== TtlEcon.weekKey()) return false
    var hit = null
    r.list.forEach(o => { if (!hit && !o.done && o.type === String(type)) hit = o })
    if (!hit) return false
    hit.got = Math.min(Number(hit.n), Number(hit.got || 0) + Math.max(0, Number(n || 1)))
    var finished = hit.got >= Number(hit.n)
    if (finished) {
      hit.done = 1
      hit.at = Date.now()
    }
    this.write(server, v)
    if (finished) this.complete(server, String(key), hit)
    return true
  },

  countPlayer(server, player, type, n) {
    try {
      var nat = TtlNations.of(server, player)
      return nat ? this.count(server, nat.key, type, n) : false
    } catch (e) {
      console.error(`[ttl] objectives: count ${type} failed: ${e}`)
      return false
    }
  },

  countUuid(server, uuid, type, n) {
    return this.count(server, this.natKeyOf(server, uuid), type, n)
  },

  seen(server, uuid) {
    var days = this.num(this.conf().seen_days, 7)
    if (typeof TtlWar !== 'undefined') return TtlWar.seenWithin(server, uuid, days)
    return true
  },

  complete(server, key, o) {
    var v = this.read(server)
    var r = v.nations[key]
    var all = TtlNations.all(server)
    var rec = all[key]
    if (!r || !rec) return
    var cap = TtlEcon.amount(this.conf().reward_cap || { gold: 3 })
    var pay = Math.max(0, Math.min(Number(o.reward || 0), cap - Number(r.paid || 0)))
    r.paid = Number(r.paid || 0) + pay
    var ren = this.num(this.conf().renown, 1)
    var self = this
    var given = []
    TtlNations.membersOf(key).forEach(u => {
      var id = String(u)
      if (ren <= 0 || !self.seen(server, id)) return
      var p = TtlSub.online(server, id)
      if (p) {
        try {
          TtlRep.addRenown(server, p, ren, `nation objective ${o.id}`)
          given.push(String(p.username))
        } catch (e) {
          console.warn(`[ttl] objectives: renown for ${id} failed: ${e}`)
        }
      } else {
        v.renown[id] = Number(v.renown[id] || 0) + ren
        given.push(id.substring(0, 8))
      }
    })
    this.write(server, v)
    if (pay > 0) {
      rec.treasury = Number(rec.treasury || 0) + pay
      TtlNations.save(server, all)
      TtlEcon.note(server, 'faucet', pay, `objective:${o.id}`)
    }
    var line = `${rec.name} completed the weekly objective "${o.title}"${pay > 0 ? `: ${TtlEcon.text(pay)} into the treasury` : ''}${ren > 0 ? `, +${ren} renown for every active member` : ''}.`
    console.info(`[ttl] objectives: ${line} (renown to ${given.join(', ') || 'nobody'})`)
    TtlNations.tell(server, key, line)
    try {
      if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, key, 'treaty', { what: `the weekly objective "${o.title}" is done${pay > 0 ? ` (${TtlEcon.text(pay)} to the treasury)` : ''}` }, { key: `objective:${r.wk}:${o.id}` })
    } catch (e) {
      console.error(`[ttl] objectives: ledger line failed: ${e}`)
    }
  },

  // Renown earned while offline (an award stored at completion, paid at login: nothing is computed here).
  login(server, player) {
    var v = this.read(server)
    var id = TtlLife.uuid(player)
    var n = Number(v.renown[id] || 0)
    if (n <= 0) return
    delete v.renown[id]
    this.write(server, v)
    try {
      TtlRep.addRenown(server, player, n, 'nation objectives')
      player.tell(Text.gold(`Your nation's weekly objectives earned you +${n} renown while you were away.`))
    } catch (e) {
      console.error(`[ttl] objectives: login renown for ${player.username} failed: ${e}`)
    }
  },

  lines(server, key) {
    var r = this.of(server, key)
    if (!r || !r.list.length) return ['  objectives: none this week yet (they are drawn at the next world_day)']
    var out = [`  objectives this week (${TtlEcon.text(Number(r.paid || 0)) || 'nothing'} of ${TtlEcon.text(TtlEcon.amount(this.conf().reward_cap || { gold: 3 }))} earned):`]
    r.list.forEach(o => out.push(`    ${o.done ? '[done]' : `[${o.got}/${o.n}]`} ${o.title}: ${o.text} (reward ${TtlEcon.text(o.reward) || 'renown'})`))
    return out
  }
}

TtlDay.step(66, 'objectives', (server, day) => TtlObjectives.daily(server))

PlayerEvents.loggedIn(event => {
  try {
    TtlObjectives.login(event.server, event.player)
  } catch (e) {
    console.error(`[ttl] objectives: login of ${event.player.username} failed: ${e}`)
  }
})

// GD-T13 (§4b.2): the objectives are the weekly rows of the request source `nation`; GD-T13c adds its duties to it.
if (typeof TtlReq !== 'undefined') {
  TtlReq.source('nation', {
    lines(server, player) {
      var n = TtlNations.of(server, player)
      if (!n) return ['You belong to no nation: nation objectives and duties are for its members.']
      TtlObjectives.check(server, n.key)
      var out = [`Nation board of ${n.rec.name}:`].concat(TtlObjectives.lines(server, n.key))
      if (typeof TtlDuties !== 'undefined') try { out = out.concat(TtlDuties.lines(server, n.key, player)) } catch (e) { console.error(`[ttl] objectives: duty lines failed: ${e}`) } // GD-T13c: the daily rows
      return out
    },
    take(server, player, ref) {
      if (typeof TtlDuties !== 'undefined') return TtlDuties.take(server, player, ref) // GD-T13c: a duty
      throw 'Nation objectives need no taking: every member\'s deeds count toward them.'
    },
    turnin(server, player) {
      if (typeof TtlDuties !== 'undefined') return TtlDuties.done(server, player) // GD-T13c: held duties
      throw 'Nation objectives complete by themselves when their target is reached.'
    }
  })
}

// Players: /ttl nation objectives               this week's objectives of your nation
// Ops:     /ttl nation objectives test <player> roll [id id id] | count <type> <n> | check | reset | renown | age
//          /ttl nation objectives expect <player> count <n> | has <id> yes|no | got <id> <n> | done <id> yes|no | target <id> <n> |
//                                         paid <n> | pending <n> (renown waiting for that soul) | pendingof <member> <n>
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
      console.info(`[ttl] objectives: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var keyOf = (s, p) => {
    var n = TtlNations.of(s, p)
    if (!n) throw `${p.username} is in no nation`
    return n.key
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var key = keyOf(s, p)
    if (a[1] === 'roll') TtlObjectives.roll(s, key, true, a.slice(2))
    else if (a[1] === 'count') say(ctx, `objectives: counted ${TtlObjectives.count(s, key, a[2], Number(a[3] || 1))}`)
    else if (a[1] === 'check') TtlObjectives.check(s, key)
    else if (a[1] === 'reset') {
      var v = TtlObjectives.read(s)
      delete v.nations[key]
      TtlNations.membersOf(key).forEach(u => delete v.renown[String(u)])
      TtlObjectives.write(s, v)
    } else if (a[1] === 'renown') TtlObjectives.login(s, p)
    else if (a[1] === 'age') { // the stored week becomes last week's (A4: stamps shift, never the clock)
      var va = TtlObjectives.read(s)
      if (va.nations[key]) va.nations[key].wk = 'test-old'
      TtlObjectives.write(s, va)
    } else throw 'nation objectives test <player> roll [ids] | count <type> <n> | check | reset | renown | age'
    say(ctx, `objectives: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var key = keyOf(s, p)
    var r = TtlObjectives.of(s, key)
    var list = r ? r.list : []
    var find = id => list.filter(o => o.id === id)[0] || null
    var got
    if (a[1] === 'count') got = String(list.length)
    else if (a[1] === 'has') got = find(a[2]) ? 'yes' : 'no'
    else if (a[1] === 'got') got = String(find(a[2]) ? find(a[2]).got : -1)
    else if (a[1] === 'done') got = find(a[2]) && find(a[2]).done ? 'yes' : 'no'
    else if (a[1] === 'target') got = String(find(a[2]) ? find(a[2]).n : -1)
    else if (a[1] === 'paid') got = String(r ? Number(r.paid || 0) : 0)
    else if (a[1] === 'pending') got = String(Number(TtlObjectives.read(s).renown[TtlLife.uuid(p)] || 0))
    else if (a[1] === 'pendingof') { // a member who is offline now, by name
      var id = typeof TtlRegistry !== 'undefined' ? String(TtlRegistry.resolve(s, a[2])) : String(a[2])
      got = String(id ? Number(TtlObjectives.read(s).renown[id] || 0) : -1)
    } else throw 'nation objectives expect <player> count|has <id>|got <id>|done <id>|target <id>|paid|pending|pendingof <member> <value>'
    if (got !== want) throw `objectives ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `objectives ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation').then(Commands.literal('objectives')
    .executes(logged(ctx => {
      var s = server(ctx)
      var p = ctx.source.getPlayerOrException()
      var n = TtlNations.require(s, p)
      TtlObjectives.check(s, n.key)
      say(ctx, `Weekly objectives of ${n.rec.name}:`)
      TtlObjectives.lines(s, n.key).forEach(l => say(ctx, l))
      return 1
    }))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
