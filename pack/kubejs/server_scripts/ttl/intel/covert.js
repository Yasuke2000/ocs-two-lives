// priority: 55
// Covert operations (SO-I4, SOCIETY_RESEARCH I4, ECONOMY_POLITICS_DESIGN §5.10 "I4 covert ops"; owner go 09/12/2026 after the
// deferral of 27/11). Data: design/data/nations.toml [covert]. Information stays the brokers' (intel/intel.js); these are the
// schemes, one per nation per world day, run by the nation's owner while a named subordinate holds the spymaster office
// ([covert] office, the Envoy):
//   smear    the target nation's owner -rep with one canon faction (applied when the owner is next online if away)
//   bribe    the acting owner +rep with one canon faction, halving with every bribe of that faction in the same week
//   disrupt  the target's trade pacts (E1, market/politics.js pactDay) pay neither side for `days` days
//   counter  counter-intelligence: ops against your nation are blocked for `days` days and the first attempt is exposed
// Every op costs coins from the owner's purse (TtlEcon.charge, a SINK, why `covert:<op>`) and, for smear, bribe and disrupt,
// the dark road's costs through TtlRoads.pay (karma, balance, the wronged faction, renown only when witnessed; roads/roads.js).
// Success and exposure are rolled from the safety level (cheap / normal / covert: price x cost_mult). A blocked op fails.
// EXPOSED: #world-news names the actor's nation (TtlNews), the actor loses exposed_renown, the actor's nation gets the dark
// heat `covert_exposed` (notice/notice.js), the victim a casus belli against the actor (TtlTreaty.grantCasus, SO-P4) and an
// urgent line in its report. An unexposed op is never told to the victim. It never touches blocks, items, skills or story.
// Server persistentData `ttl.covert` (JSON {used: {natKey: day}, counter: {natKey: until}, revealed: {natKey: 1}, disrupt:
//   {natKey: until}, bribes: {week, n: {"<uuid>:<faction>": count}}, pend: {uuid: [{f, n, why}]}, log: [{t, a, b, op, ok,
//   exposed}] (ring of 100), seed: [success, exposure] (test hook)}).
// API: TtlCovert.run(server, player, op, target, arg, safety) -> {ok, exposed, lines} · disrupted(server, key) · counterOn(server,
//      key) · lines(server, key)
// Players: /ttl covert [status] | /ttl covert <smear|bribe|disrupt|counter> ... (the owner; see the command tree below)
// Ops:     /ttl covert test <player> seed <success 0-1> <exposure 0-1> | seed off | reset | used off | bribes | disrupt <nation> on|off
//          /ttl covert expect <player> used yes|no | counter yes|no | disrupted <nation> yes|no | casus <victim nation> yes|no |
//          rep <faction> <n> | last ok|failed|blocked|exposed | pend <n>
const TtlCovert = {
  KEY: 'ttl.covert',
  D: 86400000,
  OPS: ['smear', 'bribe', 'disrupt', 'counter'],

  conf() {
    return (TtlData.nations || {}).covert || {}
  },

  num(v, d) {
    var n = Number(v)
    return isNaN(n) ? d : n
  },

  op(id) {
    return (this.conf().op || {})[String(id)] || null
  },

  read(server) {
    var v = {}
    try {
      v = TtlStore.getJSON(server.persistentData, this.KEY, {}) || {}
    } catch (e) {
      console.error(`[ttl] covert: state unreadable, starting empty: ${e}`)
      v = {}
    }
    ;['used', 'counter', 'revealed', 'disrupt', 'pend'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    if (!v.bribes || typeof v.bribes !== 'object') v.bribes = { week: '', n: {} }
    if (!Array.isArray(v.log)) v.log = []
    return v
  },

  write(server, v) {
    if (v.log.length > 100) v.log = v.log.slice(v.log.length - 100)
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  day() {
    return typeof TtlDay !== 'undefined' ? TtlDay.index(Date.now()) : Math.floor(Date.now() / this.D)
  },

  disrupted(server, key) {
    return Number(this.read(server).disrupt[String(key)] || 0) > Date.now()
  },

  counterOn(server, key) {
    return Number(this.read(server).counter[String(key)] || 0) > Date.now()
  },

  // A roll in [0, 1): the test seed when set (`ttl covert test <p> seed`), else Math.random().
  roll(v, i) {
    return Array.isArray(v.seed) && v.seed.length > i ? Number(v.seed[i]) : Math.random()
  },

  factionOk(f) {
    return typeof TtlRep !== 'undefined' && TtlRep.ids().map(String).indexOf(String(f)) >= 0
  },

  // Why this owner may not run `op` now, or '' (before any coin is taken).
  refusal(server, player, op, me, other, arg, safety) {
    var c = this.conf()
    if (c.enabled === false) return 'off: covert operations are switched off'
    if (this.OPS.indexOf(op) < 0) return `op: one of ${this.OPS.join(', ')}`
    if ((c.safety || ['cheap', 'normal', 'covert']).map(String).indexOf(safety) < 0) return `safety: one of ${(c.safety || []).join(', ')}`
    var v = this.read(server)
    if (Number(v.used[me.key]) === this.day()) return 'used: your nation already ran its covert operation today'
    var office = String(c.office || 'envoy')
    var h = typeof TtlOffice !== 'undefined' ? TtlOffice.holder(server, me.key, office) : null
    if (!h || !h.counts) return `office: a named subordinate must hold the ${typeof TtlOffice !== 'undefined' ? TtlOffice.title(office) : office} office (your spymaster)`
    if (op !== 'counter') {
      if (!other) return 'target: name another nation'
      if (other.key === me.key) return 'target: that is your own nation'
    }
    if ((op === 'smear' || op === 'bribe') && !this.factionOk(arg)) return `faction: name a canon faction (${typeof TtlRep !== 'undefined' ? TtlRep.ids().join(', ') : ''})`
    if (op === 'disrupt' && !(typeof TtlTreaty !== 'undefined' && TtlTreaty.state(server).list.some(t => t.type === 'trade' && (t.a === other.key || t.b === other.key)))) return `pact: ${other.rec.name} holds no trade pact to disrupt`
    var cost = this.cost(op, safety)
    if (!TtlEcon.canPay(player, cost)) return `coins: the operation costs ${TtlEcon.text(cost)}`
    return ''
  },

  cost(op, safety) {
    var d = this.op(op) || {}
    var mult = this.num((this.conf().cost_mult || {})[safety], 1)
    return Math.max(1, Math.round(TtlEcon.amount(d.cost || { silver: 5 }) * mult))
  },

  // Runs one op for the owner `player`. Throws a refusal (a string with a reason key); returns {ok, exposed, blocked, lines}.
  run(server, player, op, targetName, arg, safety) {
    op = String(op)
    safety = String(safety || 'normal')
    var me = TtlNations.requireOwner(server, player)
    var other = op === 'counter' ? null : TtlNations.find(server, String(targetName || ''))
    var why = this.refusal(server, player, op, me, other, arg, safety)
    if (why) throw why
    var c = this.conf()
    var d = this.op(op) || {}
    var cost = this.cost(op, safety)
    if (!TtlEcon.charge(server, player, cost, `covert:${op}`)) throw `coins: the operation costs ${TtlEcon.text(cost)}`
    var v = this.read(server)
    v.used[me.key] = this.day()
    var now = Date.now()
    var out = { ok: false, exposed: false, blocked: false, lines: [] }
    if (op === 'counter') {
      v.counter[me.key] = now + this.num(d.days, 3) * this.D
      delete v.revealed[me.key]
      out.ok = true
      out.lines.push(`Counter-intelligence: operations against ${me.rec.name} are blocked for ${this.num(d.days, 3)} days.`)
      v.log.push({ t: now, a: me.key, b: me.key, op: op, ok: 1, exposed: 0 })
      this.write(server, v)
      console.info(`[ttl] covert: ${player.username} (${me.rec.name}) set counter-intelligence (${TtlEcon.text(cost)})`)
      return out
    }
    // The dark road's costs (karma, balance, the wronged faction, renown when witnessed).
    if (d.road && typeof TtlRoads !== 'undefined') {
      try {
        TtlRoads.pay(server, player, { system: 'covert', act: op, road: 'dark', costs: d.road, faction: arg || '', reason: `covert ${op}` })
      } catch (e) {
        console.error(`[ttl] covert: road costs of ${op} failed: ${e}`)
      }
    }
    var blocked = Number(v.counter[other.key] || 0) > now
    var success = !blocked && this.roll(v, 0) < this.num((c.success || {})[safety], 75) / 100
    var exposed = blocked ? !v.revealed[other.key] : this.roll(v, 1) < this.num((c.exposure || {})[safety], 20) / 100
    if (blocked && exposed) v.revealed[other.key] = 1
    out.blocked = blocked
    if (success) {
      out.ok = true
      if (op === 'smear') {
        var n = -Math.abs(this.num(d.rep, 5))
        v.pend[String(other.rec.owner)] = (v.pend[String(other.rec.owner)] || []).concat([{ f: String(arg), n: n, why: 'a smear' }])
        out.lines.push(`Whispers about ${other.rec.name} reach ${TtlRep.title(arg)}.`)
      } else if (op === 'bribe') {
        var wk = TtlEcon.weekKey()
        if (v.bribes.week !== wk) v.bribes = { week: wk, n: {} }
        var bk = `${TtlLife.uuid(player)}:${arg}`
        var k = Number(v.bribes.n[bk] || 0)
        var gain = Math.floor(this.num(d.rep, 5) / Math.pow(2, k))
        v.bribes.n[bk] = k + 1
        if (gain > 0) TtlRep.add(server, player, String(arg), gain, 'a bribe')
        out.lines.push(gain > 0 ? `${TtlRep.title(arg)}: +${gain} (a bribe; the next one this week buys half).` : `${TtlRep.title(arg)} takes the coin and gives nothing more this week.`)
      } else if (op === 'disrupt') {
        v.disrupt[other.key] = now + this.num(d.days, 7) * this.D
        out.lines.push(`${other.rec.name}'s trade pacts pay nothing for ${this.num(d.days, 7)} days.`)
      }
    } else out.lines.push(blocked ? `${other.rec.name}'s counter-intelligence stopped it.` : 'It failed: nothing came of it.')
    v.log.push({ t: now, a: me.key, b: other.key, op: op, ok: success ? 1 : 0, exposed: exposed ? 1 : 0, blocked: blocked ? 1 : 0 })
    this.write(server, v)
    console.info(`[ttl] covert: ${player.username} (${me.rec.name}) ${op} against ${other.rec.name} (${safety}, ${TtlEcon.text(cost)}): ${success ? 'success' : blocked ? 'blocked' : 'failed'}${exposed ? ', EXPOSED' : ''}`)
    if (exposed) {
      out.exposed = true
      out.lines = out.lines.concat(this.expose(server, player, me, other, op))
    }
    this.applyPending(server)
    return out
  },

  expose(server, player, me, other, op) {
    var c = this.conf()
    var lines = []
    var what = String((c.verbs || {})[op] || op)
    var text = String(c.news || '{actor} was caught {what} against {target}.').replace('{actor}', me.rec.name).replace('{what}', what).replace('{target}', other.rec.name)
    try {
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', text)
    } catch (e) {
      console.warn(`[ttl] covert: news failed: ${e}`)
    }
    var ren = this.num(c.exposed_renown, 10)
    try {
      if (ren) TtlRep.addRenown(server, player, -Math.abs(ren), `exposed ${op}`)
    } catch (e) {
      console.error(`[ttl] covert: renown failed: ${e}`)
    }
    try {
      if (typeof TtlNotice !== 'undefined') TtlNotice.heat(server, me.key, 'covert_exposed')
    } catch (e) {
      console.error(`[ttl] covert: notice heat failed: ${e}`)
    }
    try {
      if (typeof TtlTreaty !== 'undefined') TtlTreaty.grantCasus(server, other.key, me.key, this.num(c.casus_days, 30))
    } catch (e) {
      console.error(`[ttl] covert: casus belli failed: ${e}`)
    }
    try {
      TtlNations.tell(server, other.key, `${me.rec.name} was caught ${what} against your nation: you hold a casus belli against it.`)
      if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, other.key, 'notice', { place: other.rec.name, what: `${me.rec.name} was caught ${what} against you (a casus belli)` }, { key: `covert:${Date.now()}`, urgent: true })
    } catch (e) {
      console.warn(`[ttl] covert: victim lines failed: ${e}`)
    }
    lines.push(`Exposed: ${text} Renown -${Math.abs(ren)}; ${other.rec.name} holds a casus belli against you.`)
    console.info(`[ttl] covert: exposed: ${text}`)
    return lines
  },

  // A smear on an offline owner waits until they are online (no rep change without the player).
  applyPending(server) {
    var v = this.read(server)
    var changed = false
    Object.keys(v.pend).forEach(uuid => {
      var p = typeof TtlSub !== 'undefined' ? TtlSub.online(server, uuid) : null
      if (!p) return
      ;(v.pend[uuid] || []).forEach(x => {
        try {
          TtlRep.add(server, p, String(x.f), Number(x.n), String(x.why || 'covert'))
        } catch (e) {
          console.error(`[ttl] covert: pending rep for ${uuid} failed: ${e}`)
        }
      })
      delete v.pend[uuid]
      changed = true
    })
    if (changed) this.write(server, v)
  },

  lines(server, key) {
    var v = this.read(server)
    var now = Date.now()
    var out = []
    if (Number(v.counter[key] || 0) > now) out.push(`  counter-intelligence for ${Math.ceil((Number(v.counter[key]) - now) / this.D)} more days`)
    if (Number(v.disrupt[key] || 0) > now) out.push(`  your trade pacts are disrupted for ${Math.ceil((Number(v.disrupt[key]) - now) / this.D)} more days`)
    out.push(Number(v.used[key]) === this.day() ? '  today\'s operation is spent' : '  one operation is open today')
    return out
  }
}

ServerEvents.loaded(event => {
  var server = event.server
  var loop = () => server.scheduleInTicks(200, () => {
    try {
      TtlCovert.applyPending(server)
    } catch (e) {
      console.error(`[ttl] covert: pending poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(String(line)))
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] covert: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${String(e).replace(/^[a-z]+: /, '')}`))
      return 0
    }
  }
  var me = ctx => {
    var p = ctx.source.getPlayer()
    if (!p) throw 'players only'
    return p
  }
  var status = ctx => {
    var p = me(ctx)
    var n = TtlNations.of(server(ctx), p)
    if (!n) throw 'nation: you are in no nation'
    say(ctx, `Covert operations of ${n.rec.name}:`)
    TtlCovert.lines(server(ctx), n.key).forEach(l => say(ctx, l))
    return 1
  }
  // /ttl covert <op> <args>: smear <nation> <faction> [safety] | bribe <faction> [safety] (no target: your own standing; the
  // target slot is the nation you buy against, optional) | disrupt <nation> [safety] | counter
  var run = op => ctx => {
    var p = me(ctx)
    var a = op === 'counter' ? [] : words(ctx)
    var target = ''
    var arg = ''
    var safety = 'normal'
    if (op === 'smear') {
      target = a[0]
      arg = a[1]
      safety = a[2] || 'normal'
    } else if (op === 'bribe') {
      arg = a[0]
      target = a[1] || ''
      safety = a[2] || 'normal'
    } else if (op === 'disrupt') {
      target = a[0]
      safety = a[1] || 'normal'
    }
    if (op === 'bribe' && !target) {
      // a bribe needs no victim nation: it is run against the first other nation only for the counter-intel check; with no
      // target given it cannot be blocked or expose anyone but the actor
      var all = TtlNations.all(server(ctx))
      var mine = TtlNations.of(server(ctx), p)
      var other = Object.keys(all).filter(k => !mine || k !== mine.key)[0]
      if (!other) throw 'target: there is no other nation to buy against'
      target = all[other].name
    }
    var res = TtlCovert.run(server(ctx), p, op, target, arg, safety)
    res.lines.forEach(l => p.tell(res.exposed ? Text.red(l) : Text.gold(l)))
    return 1
  }
  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var v = TtlCovert.read(s)
    var p = who(s, a[0])
    var n = TtlNations.of(s, p)
    if (a[1] === 'seed') v.seed = a[2] === 'off' ? null : [Number(a[2]), Number(a[3])]
    else if (a[1] === 'reset') {
      if (n) {
        ;['used', 'counter', 'revealed', 'disrupt'].forEach(k => delete v[k][n.key])
        v.log = v.log.filter(x => x.a !== n.key)
      }
      delete v.pend[String(TtlLife.uuid(p))]
      v.bribes = { week: '', n: {} }
      v.seed = null
    } else if (a[1] === 'used' && n) delete v.used[n.key]
    else if (a[1] === 'bribes') v.bribes = { week: '', n: {} }
    else if (a[1] === 'disrupt') {
      var t = TtlNations.find(s, a[2])
      if (a[3] === 'off') delete v.disrupt[t.key]
      else v.disrupt[t.key] = Date.now() + 7 * TtlCovert.D
    } else throw 'covert test <player> seed <s> <e> | seed off | reset | used off | bribes | disrupt <nation> on|off'
    TtlCovert.write(s, v)
    say(ctx, `covert: test ${a.slice(1).join(' ')} done`)
    return 1
  }
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var v = TtlCovert.read(s)
    var got
    if (a[1] === 'used') got = n && Number(v.used[n.key]) === TtlCovert.day() ? 'yes' : 'no'
    else if (a[1] === 'counter') got = n && TtlCovert.counterOn(s, n.key) ? 'yes' : 'no'
    else if (a[1] === 'disrupted') got = TtlCovert.disrupted(s, TtlNations.find(s, a[2]).key) ? 'yes' : 'no'
    else if (a[1] === 'casus') got = TtlTreaty.casus(s, TtlNations.find(s, a[2]).key, n ? n.key : '') ? 'yes' : 'no'
    else if (a[1] === 'rep') got = String(TtlRep.get(p, a[2]))
    else if (a[1] === 'pend') got = String((v.pend[String(TtlLife.uuid(p))] || []).length)
    else if (a[1] === 'last') {
      var mine = v.log.filter(x => n && x.a === n.key)
      var l = mine[mine.length - 1]
      got = !l ? 'none' : l.exposed ? 'exposed' : l.blocked ? 'blocked' : l.ok ? 'ok' : 'failed'
    } else throw 'covert expect <player> used|counter yes|no | disrupted <nation> yes|no | casus <victim nation> yes|no | rep <faction> <n> | last <state> | pend <n>'
    if (got !== want) throw `covert ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `covert: ${a.join(' ')} as expected`)
    return 1
  }
  var op2 = (lit, fn) => Commands.literal(lit).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(fn)))
  event.register(Commands.literal('ttl').then(Commands.literal('covert')
    .executes(logged(status))
    .then(Commands.literal('status').executes(logged(status)))
    .then(op2('smear', run('smear')))
    .then(op2('bribe', run('bribe')))
    .then(op2('disrupt', run('disrupt')))
    .then(Commands.literal('counter').executes(logged(run('counter'))))
    .then(Commands.literal('test').requires(src => src.hasPermission(2)).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(src => src.hasPermission(2)).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
