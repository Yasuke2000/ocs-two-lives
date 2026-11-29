// priority: 55
// Signature industries (GD-T9, world/build/GRAND_DESIGN.md §4 T9; knobs design/data/settle.toml [signature]). Rimuru's
// potions open doors in Dwargon (ep. 4); Shuna's weaving.
//   Declare  `/ttl settle signature <kind>` (the owner, at a Build Desk of a settlement of tier min_tier or more): the
//            settlement's buildings of that kind ([signature.kinds] buildings) work x `mult` (TtlWorkers.mult) and its goods
//            are the nation market's speciality (TtlSignature.specialities: EP6's nation stalls are players' shops, so no
//            price is set from here). The first declaration is free and counts at once; a change costs change_cost from the
//            treasury (a sink) and change_days without the bonus.
//   Not here High potions need an Alchemist (GD-T8 specialists.js gives the apothecary its x1.5); full potions wait for the
//            vesta_research milestone: settle/workers.js has no high or full potion recipe yet.
// API: TtlSignature.kinds() · declare(server, player, kind) · of(s) -> {kind, since} | null · active(s) · mult(s, b)
//      · specialities(server, key) -> [kind] · lines(server, key)
// Record (inside `ttl.settle`): settlement s.sig = {kind, since (ms the bonus counts from), at, by}.
const TtlSignature = {
  D: 86400000,

  conf() {
    return (TtlData.settle || {}).signature || {}
  },

  kinds() {
    return this.conf().kinds || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  of(s) {
    return s && s.sig && s.sig.kind ? s.sig : null
  },

  tierOk(s) {
    return TtlSettle.tierIndex(TtlSettle.tierOf(s)) >= TtlSettle.tierIndex(String(this.conf().min_tier || 'village'))
  },

  active(s) {
    var g = this.of(s)
    return !!g && Date.now() >= Number(g.since || 0) && this.tierOk(s)
  },

  mult(s, b) {
    if (!this.active(s)) return 1
    var k = this.kinds()[String(s.sig.kind)]
    return k && (k.buildings || []).map(String).indexOf(String(b.type)) >= 0 ? this.num(this.conf().mult, 1.25) : 1
  },

  declare(server, player, kind) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var k = this.kinds()[String(kind)]
    if (!k) throw `kind: no signature ${kind} (${Object.keys(this.kinds()).join(', ')})`
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var all = TtlSettle.readAll(server)
    var s = null
    TtlSettle.rec(all, nat.key).list.forEach(x => { if (Number(x.n) === Number(at.s.n)) s = x })
    if (!this.tierOk(s)) throw `tier: a signature industry needs a ${this.conf().min_tier || 'village'} (${s.name} is a ${TtlSettle.tierOf(s)})`
    var cur = this.of(s)
    if (cur && cur.kind === String(kind)) throw `same: ${s.name} already has the ${k.title} signature`
    var now = Date.now()
    var cost = 0
    var since = now
    if (cur) {
      cost = TtlEcon.amount(this.conf().change_cost || { gold: 10 })
      var nall = TtlNations.all(server)
      if (Number(nall[nat.key].treasury || 0) < cost) throw `funds: changing the signature costs ${TtlEcon.text(cost)} from the treasury`
      nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - cost
      TtlNations.save(server, nall)
      if (cost > 0) TtlEcon.note(server, 'sink', cost, 'settle:signature')
      since = now + this.num(this.conf().change_days, 7) * this.D
    }
    s.sig = { kind: String(kind), since: since, at: now, by: String(player.username) }
    TtlSettle.log(s, `Signature industry: ${k.title}${cur ? ` (changed from ${(this.kinds()[cur.kind] || { title: cur.kind }).title}; the bonus counts in ${this.num(this.conf().change_days, 7)} days)` : ''}`)
    TtlSettle.saveAll(server, all)
    console.info(`[ttl] signature: ${s.name} of ${nat.rec.name} declares ${kind}${cur ? ` (was ${cur.kind}, ${cost} bronze, bonus from ${new Date(since).toISOString().slice(0, 10)})` : ''}`)
    return { s: s, k: k, cost: cost, since: since }
  },

  specialities(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => { if (self.active(s) && out.indexOf(s.sig.kind) < 0) out.push(String(s.sig.kind)) })
    return out
  },

  lines(server, key) {
    var self = this
    var out = []
    TtlSettle.of(server, key).forEach(s => {
      var g = self.of(s)
      if (!g) return
      var k = self.kinds()[g.kind] || { title: g.kind }
      out.push(`  ${s.name}: ${k.title} (x${self.num(self.conf().mult, 1.25)} for ${(k.buildings || []).map(b => (TtlSettle.type(b) || { title: b }).title).join(', ')})${self.active(s) ? '' : Date.now() < Number(g.since) ? ` · counts in ${Math.ceil((Number(g.since) - Date.now()) / self.D)} d` : ' · needs a bigger settlement'}`)
    })
    return out.length ? out : ['  none (/ttl settle signature <kind> at a desk of a village or larger)']
  }
}

TtlWorkers.mult((server, key, s, b, job) => TtlSignature.mult(s, b))

// Players (Life 2):  /ttl settle signature                    your settlements' signature industries and the kinds
//                    /ttl settle signature set <kind>         the owner, at a Build Desk of the settlement
// Ops: /ttl settle signature test <player> since <days>      the first settlement's bonus counts in <days> days (0 = now)
//      /ttl settle signature expect <player> kind <kind|none> | mult <building> <x> | tryset <kind> ok|<reason>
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
      console.info(`[ttl] signature: command refused: ${e}`)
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
      console.info(`[ttl] signature: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var n = TtlNations.require(s, who(s, a[0]))
    if (a[1] !== 'since') throw 'settle signature test <player> since <days>'
    var all = TtlSettle.readAll(s)
    var first = TtlSettle.rec(all, n.key).list[0]
    if (!first || !first.sig) throw 'no signature to shift'
    first.sig.since = Date.now() + Number(a[2]) * TtlSignature.D
    TtlSettle.saveAll(s, all)
    say(ctx, `signature: test since ${a[2]} done`)
    return 1
  }
  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var first = n ? TtlSettle.of(s, n.key)[0] : null
    var got
    if (a[1] === 'kind') got = first && TtlSignature.of(first) ? String(first.sig.kind) : 'none'
    else if (a[1] === 'mult') {
      var b = first ? TtlWorkers.bref(first, a[2]) : null
      if (!b) throw `no building ${a[2]}`
      got = String(TtlSignature.mult(first, b))
    } else if (a[1] === 'tryset') {
      try {
        TtlSignature.declare(s, p, a[2])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] signature: refused: ${e}`)
        got = /only the owner/.test(String(e)) ? 'notowner' : String(e).split(':')[0]
      }
    } else throw 'settle signature expect <player> kind <kind|none> | mult <building> <x> | tryset <kind> ok|<reason>'
    if (got !== want) throw `signature ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `signature ${a.join(' ')} as expected`)
    return 1
  }
  event.register(Commands.literal('ttl').then(Commands.literal('settle').then(Commands.literal('signature')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var nat = TtlNations.require(s, p)
      p.tell(Text.gold(`Signature industries of ${nat.rec.name}:`))
      TtlSignature.lines(s, nat.key).forEach(l => p.tell(Text.of(l)))
      p.tell(Text.gray(`Kinds: ${Object.keys(TtlSignature.kinds()).join(', ')}`))
      return 1
    }))
    .then(Commands.literal('set').then(Commands.argument('kind', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var r = TtlSignature.declare(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'kind')))
      p.tell(Text.green(`${r.s.name} is known for its ${r.k.title.toLowerCase()} now${r.cost ? ` (${TtlEcon.text(r.cost)}; the bonus counts in ${TtlSignature.num(TtlSignature.conf().change_days, 7)} days)` : ''}.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
