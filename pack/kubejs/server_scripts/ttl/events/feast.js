// priority: 55
// Feasts, Promotion rites and Honours (GD-T11, world/build/GRAND_DESIGN.md §4 T11, T1 honours, T4 rites) and the festival
// (SO-E3, SOCIETY_RESEARCH E3, ECONOMY_POLITICS_DESIGN §5.10 "E3 festival"). Knobs: design/data/settle.toml [feast]
// [feast.festival], subs.toml [[honour]]. Food and a name win the orcs (N8); evolution needs witnesses (N5).
//   Feast     `/ttl feast hold` (the nation's owner, at a Build Desk of a settlement = its Town Hall, or inside one of its
//             registered Inns): meals_per_head meal units x (subordinates + residents + guests) from the settlement's
//             Granary chests (CL3 foods; the meal bank first) and `cost` from the treasury (a sink). For `minutes`
//             (`feast:<settlement>`, a TtlDay timer): every subordinate of the nation's members + loyalty (once per economy
//             week each), the settlement's happiness + happiness for happiness_days (settle.js +line), and each visitor of
//             another nation (a Life 2 soul within guest_radius of the hall) is a guest: + guest_rep with the host's home
//             faction, guest_volume of trade volume at the host's nation market (EP6). Counts for the SO-M3 objective `feast`.
//             During it only: the PROMOTION RITE (`/ttl feast rite <id>`: a subordinate the dojo marked ready gets its
//             level cap lifted to subs.toml [level] max) and HONOURS (`/ttl feast honour <id> <honour>`: one title from
//             subs.toml [[honour]] per subordinate, + honour_loyalty, no stats); a petitioner named during the feast starts
//             + petitioner_loyalty loyal (subs/subs.js +line). "Shion's pot": pot_chance of feasts end with a gag line and
//             pot_seconds of Nausea for the members at the table (0 switches it off).
//   Festival  `/ttl feast festival`: a feast plus a tournament, for [feast.festival] minutes. The host also pays the fee (a
//             sink) whose `prize` part goes to the tournament's winner (fee >= prize by rule, gen_data); every nation is
//             invited (a `feast` ledger line and #world-news); the host's nation market P + fair_p (the market fair; the
//             stalls' x0.85 needs Lightman's TradeCostEvent, which is not probed: not built); every visiting member of
//             another nation gives the host's owner + renown (at most renown_cap). The tournament: `/ttl feast enter <id>`
//             (one subordinate per soul, any nation); when the festival ends the entrants meet in rounds, each bout decided
//             by the battle formula on the two CPs and one seeded draw (TtlBattle.draws), no injuries; the last one
//             standing wins the prize into its soul's purse (a faucet when claimed). No entrant: the prize goes back to the
//             host's treasury.
// API: TtlFeast.hold(server, player, mode) · active(server, key) · rite(server, player, ref) · honour(server, player, ref, id)
//      · enter(server, player, ref) · end(server, key, why) · guest(server, key, player) · happiness(s) (settle.js +line)
//      · namingBonus(server, uuid, e) (subs.js +line) · lines(server, player)
// GD-T12b: a World's Notice envoy waiting at the hall is a guest (its meals count) and the feast hosts it (TtlNoticeEvents.feast).
// Server persistentData `ttl.feasts` (JSON {open: {nationKey: {n, s (settlement name), mode, at, until, tid, by, hall [x, z],
//   guests: {uuid: name}, renown, entrants: {uuid: {sid, name, cp, oname}}, prize, meals}}, last: {"<key>:<n>": ms},
//   hist: [{key, mode, at, guests, winner}], test: {pot: on|off|force}}); settlement field `feast` {until} (happiness).
// Subordinate entry fields: feastWk (the week of its last feast loyalty), rite (cap lifted), honours [id], htitle.
const TtlFeast = {
  KEY: 'ttl.feasts',
  H: 3600000,
  D: 86400000,

  conf() {
    return (TtlData.settle || {}).feast || {}
  },

  fest() {
    return this.conf().festival || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  honours() {
    return (TtlData.subs || {}).honour || []
  },

  honourDef(id) {
    var out = null
    this.honours().forEach(h => { if (String(h.id) === String(id)) out = h })
    return out
  },

  read(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] feast: records unreadable, starting over: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['open', 'last', 'test'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    if (!Array.isArray(v.hist)) v.hist = []
    return v
  },

  save(server, v) {
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  active(server, key) {
    var f = key ? this.read(server).open[String(key)] : null
    return f && Number(f.until) > Date.now() ? f : null
  },

  natOf(server, player) {
    try {
      return TtlNations.of(server, player)
    } catch (e) {
      return null
    }
  },

  // ---- where and how many ------------------------------------------------------------------------------------------------

  // {s, nat, where} of the player's venue: a Build Desk of a settlement (its Town Hall), else inside one of its Inns.
  venue(server, player) {
    var nat = TtlNations.require(server, player)
    try {
      var at = TtlSettle.deskAt(server, player)
      if (at.s) return { s: at.s, nat: nat, where: 'Town Hall' }
    } catch (e) {
      // no desk in reach: an Inn?
    }
    var px = Math.floor(player.getX())
    var py = Math.floor(player.getY())
    var pz = Math.floor(player.getZ())
    var hit = null
    TtlSettle.of(server, nat.key).forEach(s => (s.buildings || []).forEach(b => {
      if (hit || String(b.type) !== 'inn') return
      var x = b.box
      if (px >= Math.min(x[0], x[3]) && px <= Math.max(x[0], x[3]) && py >= Math.min(x[1], x[4]) - 1 && py <= Math.max(x[1], x[4]) && pz >= Math.min(x[2], x[5]) && pz <= Math.max(x[2], x[5])) hit = s
    }))
    if (!hit) throw 'venue: hold a feast at a Build Desk of your settlement (its Town Hall) or inside one of its Inns'
    return { s: hit, nat: nat, where: 'Inn' }
  },

  // Subordinates of the nation's members (not fallen), residents (tribe residents, hired hands, specialists).
  heads(server, key, s) {
    var subs = 0
    TtlNations.membersOf(key).map(String).forEach(u => { TtlSub.list(server, u).forEach(x => { if (x.st !== 'fallen') subs++ }) })
    var res = 0
    try {
      if (typeof TtlTribes !== 'undefined') res += TtlTribes.residentsOf(server, key)
    } catch (e) {
      console.warn(`[ttl] feast: tribe residents unreadable: ${e}`)
    }
    ;(s.buildings || []).forEach(b => { if (b.worker && b.worker.kind === 'hired') res++ })
    if (typeof TtlSpecialists !== 'undefined') try { res += TtlSpecialists.here(s).length } catch (e) { console.warn(`[ttl] feast: specialists unreadable: ${e}`) }
    return { subs: subs, residents: res }
  },

  // Life 2 souls near the hall who are not members of the host nation.
  visitorsNear(server, key, hall) {
    var r = this.num(this.conf().guest_radius, 32)
    var out = []
    var members = TtlNations.membersOf(key).map(String)
    server.getPlayerList().getPlayers().forEach(p => {
      try {
        if (TtlLife.phase(p) !== 'life2' || TtlLife.dimensionOf(p) !== TtlLife.OVERWORLD) return
        if (members.indexOf(String(TtlLife.uuid(p))) >= 0) return
        var dx = p.getX() - Number(hall[0])
        var dz = p.getZ() - Number(hall[1])
        if (dx * dx + dz * dz <= r * r) out.push(p)
      } catch (e) {
        // a player mid-login
      }
    })
    return out
  },

  // Takes `units` meal units from the settlement's Granary chests (the meal bank first, the plainest food first); throws
  // "meals: ..." when they hold too little.
  takeMeals(server, key, n, units) {
    TtlWorkers.loads = TtlWorkers.num(TtlWorkers.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var s = null
    TtlSettle.rec(all, key).list.forEach(x => { if (Number(x.n) === Number(n)) s = x })
    if (!s) throw 'none: the settlement is gone'
    var bes = TtlWorkers.storeOf(server, all, key, s, 'granary')
    s.food = s.food || {}
    var bank = Number(s.food.bank || 0)
    var have = bank + TtlWorkers.foodUnits(bes)
    if (have + 1e-9 < units) throw `meals: the Granary of ${s.name} holds ${Math.floor(have * 10) / 10} meal units; the feast needs ${units}`
    var need = units
    var fromBank = Math.min(bank, need)
    s.food.bank = Math.round((bank - fromBank) * 1000) / 1000
    need -= fromBank
    var foods = TtlWorkers.foods().slice().sort((a, b) => Number(a.tier || 1) - Number(b.tier || 1))
    foods.forEach(f => {
      if (need <= 1e-9) return
      var val = TtlWorkers.num(f.value, 1)
      var there = TtlWorkers.countIn(bes, String(f.item))
      var want = Math.min(there, Math.ceil((need - 1e-9) / val))
      if (want <= 0) return
      var got = TtlWorkers.takeFrom(bes, String(f.item), want)
      need -= got * val
    })
    if (need < 0) s.food.bank = Math.round((Number(s.food.bank || 0) - need) * 1000) / 1000
    s.food.units = Math.round((Number(s.food.bank || 0) + TtlWorkers.foodUnits(bes)) * 10) / 10
    TtlSettle.saveAll(server, all)
    return units
  },

  // ---- holding --------------------------------------------------------------------------------------------------------

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  hold(server, player, mode) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: feasts are for souls in their second life'
    mode = mode === 'festival' ? 'festival' : 'feast'
    var owner = TtlNations.requireOwner(server, player)
    var ven = this.venue(server, player)
    var key = owner.key
    var c = this.conf()
    var fc = this.fest()
    var v = this.read(server)
    if (this.active(server, key)) throw `open: ${owner.rec.name} is feasting already`
    var lastKey = `${key}:${ven.s.n}`
    var cd = this.num(c.cooldown_hours, 24) * this.H
    if (v.last[lastKey] && Date.now() - Number(v.last[lastKey]) < cd && !v.test.nocd) throw `soon: ${ven.s.name} held its last feast less than ${this.num(c.cooldown_hours, 24)} h ago`
    if (mode === 'festival' && this.rankIndex(owner.rec.rank) < this.rankIndex(fc.min_rank || 'village')) throw `rank: a festival needs a nation of rank ${fc.min_rank || 'village'}`
    var hall = [Number(ven.s.at[0]), Number(ven.s.at[2])]
    var visitors = this.visitorsNear(server, key, hall)
    var h = this.heads(server, key, ven.s)
    var envoys = typeof TtlNoticeEvents !== 'undefined' ? TtlNoticeEvents.guests(server, key) : 0 // GD-T12b: a waiting envoy is a guest
    var meals = this.num(c.meals_per_head, 2) * (h.subs + h.residents + visitors.length + envoys)
    var cost = TtlEcon.amount(c.cost || { gold: 2 })
    var fee = mode === 'festival' ? TtlEcon.amount(fc.fee || { gold: 10 }) : 0
    var prize = mode === 'festival' ? Math.min(fee, TtlEcon.amount(fc.prize || { gold: 5 })) : 0
    var all = TtlNations.all(server)
    if (Number(all[key].treasury || 0) < cost + fee) throw `funds: a ${mode} costs ${TtlEcon.text(cost + fee)} from the treasury`
    if (meals > 0) this.takeMeals(server, key, ven.s.n, meals)
    all = TtlNations.all(server)
    all[key].treasury = Number(all[key].treasury || 0) - cost - fee
    TtlNations.save(server, all)
    TtlEcon.note(server, 'sink', cost, 'feast:cost')
    if (fee > 0) TtlEcon.note(server, 'sink', fee, 'festival:fee')
    var mins = mode === 'festival' ? this.num(fc.minutes, 60) : this.num(c.minutes, 20)
    var now = Date.now()
    var tid = `feast.${key}`
    var rec = { n: Number(ven.s.n), s: String(ven.s.name), mode: mode, at: now, until: now + mins * 60000, tid: tid, by: String(player.username), hall: hall,
      guests: {}, renown: 0, entrants: {}, prize: prize, meals: meals, where: ven.where }
    v.open[key] = rec
    v.last[lastKey] = now
    this.save(server, v)
    TtlDay.timer(server, tid, now, mins * 60000, 'feast', { key: key })
    // The settlement's happiness for happiness_days (settle.js reads s.feast).
    var sall = TtlSettle.readAll(server)
    TtlSettle.rec(sall, key).list.forEach(x => {
      if (Number(x.n) !== Number(ven.s.n)) return
      x.feast = { until: now + this.num(c.happiness_days, 3) * this.D }
      TtlSettle.log(x, `${mode === 'festival' ? 'A festival' : 'A feast'} at the ${ven.where} (${meals} meals)`)
    })
    TtlSettle.saveAll(server, sall)
    var loyal = this.loyalty(server, key)
    console.info(`[ttl] feast: ${owner.rec.name} holds a ${mode} at ${ven.s.name} (${ven.where}): ${meals} meals (${h.subs} subordinates, ${h.residents} residents, ${visitors.length} guests), ${cost + fee} bronze, ${loyal} subordinates +${this.num(c.loyalty, 8)} loyalty`)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'feast') // chapter 26
    var self = this
    visitors.forEach(p => self.guest(server, key, p))
    if (envoys > 0) try { TtlNoticeEvents.feast(server, key) } catch (e) { console.error(`[ttl] feast: hosting the envoys failed: ${e}`) } // GD-T12b
    if (typeof TtlObjectives !== 'undefined') try { TtlObjectives.count(server, key, 'feast', 1) } catch (e) { console.error(`[ttl] feast: objective count failed: ${e}`) }
    var line = mode === 'festival' ? `${owner.rec.name} holds a festival at ${ven.s.name}: every nation is invited, and its tournament wants champions.` : `${owner.rec.name} holds a feast at ${ven.s.name}.`
    try {
      TtlNations.tell(server, key, mode === 'festival' ? `The festival begins at ${ven.s.name}: ${mins} minutes. Enter a champion with /ttl feast enter <id>.` : `The feast begins at ${ven.s.name} (${mins} minutes): rites and honours are open.`)
      if (typeof TtlNews !== 'undefined' && mode === 'festival') TtlNews.post(server, 'world_news', line)
      if (mode === 'festival') {
        Object.keys(TtlNations.all(server)).forEach(k => {
          if (k === key) return
          TtlAway.noteNation(server, k, 'feast', { place: ven.s.name, what: `${owner.rec.name} invites every nation to its festival` }, { key: `festival:${key}` })
        })
        this.fair(server, key)
      }
    } catch (e) {
      console.warn(`[ttl] feast: announcing failed: ${e}`)
    }
    this.pot(server, key, rec)
    return rec
  },

  // + loyalty to every subordinate of the nation's members, once per economy week each. Returns how many.
  loyalty(server, key) {
    var add = this.num(this.conf().loyalty, 8)
    var wk = TtlEcon.weekKey()
    var n = 0
    TtlNations.membersOf(key).map(String).forEach(u => {
      var rec = TtlSub.record(server, u)
      var dirty = false
      rec.list.forEach(x => {
        if (x.st === 'fallen' || x.feastWk === wk) return
        x.loy = TtlSub.clampLoy(Number(x.loy) + add)
        x.feastWk = wk
        dirty = true
        n++
      })
      if (dirty) TtlSub.save(server, u, rec)
    })
    return n
  },

  // The festival's market fair at the stalls (SO-E3, ECONOMY §5.10 E3): the discount in percent (stall_discount, 15 = x0.85)
  // for a trade at a stall inside nation `landKey`'s claims while its festival runs, else 0. Read by market/lightman.js on
  // Lightman's TradeCostEvent (the player stalls of the host's nation market).
  fairPct(server, landKey) {
    if (!landKey) return 0
    var f = this.active(server, String(landKey))
    if (!f || f.mode !== 'festival') return 0
    return Math.max(0, Math.min(90, Math.round(this.num(this.fest().stall_discount, 15))))
  },

  // The market fair of a festival: the host's nation market P + fair_p (EP6).
  fair(server, key) {
    var p = this.num(this.fest().fair_p, 5)
    if (!p || typeof TtlNationMarket === 'undefined') return
    var st = TtlMarket.read(server)
    var r = st.nation[String(key)]
    if (!r) return
    r.p = Math.max(0, Math.min(200, Number(r.p || 100) + p))
    TtlMarket.write(server, st)
  },

  // A visitor of another nation (or a solo soul) at the table: reputation, market volume, the festival's renown.
  guest(server, key, player) {
    var v = this.read(server)
    var f = v.open[String(key)]
    if (!f || Number(f.until) <= Date.now()) return false
    var uuid = String(TtlLife.uuid(player))
    if (f.guests[uuid]) return false
    if (TtlNations.membersOf(key).map(String).indexOf(uuid) >= 0) return false
    f.guests[uuid] = String(player.username)
    var c = this.conf()
    var fc = this.fest()
    var host = TtlNations.all(server)[key] || {}
    var renown = 0
    var visitorNat = this.natOf(server, player)
    if (f.mode === 'festival' && visitorNat && f.renown < this.num(fc.renown_cap, 5)) {
      renown = this.num(fc.renown, 1)
      f.renown += renown
    }
    this.save(server, v)
    try {
      if (host.home && this.num(c.guest_rep, 1) && typeof TtlRep !== 'undefined') TtlRep.add(server, player, String(host.home), this.num(c.guest_rep, 1), `guest at ${host.name}'s ${f.mode}`)
    } catch (e) {
      console.warn(`[ttl] feast: guest reputation failed: ${e}`)
    }
    try {
      var vol = TtlEcon.amount(c.guest_volume || { silver: 5 })
      if (vol > 0 && typeof TtlNationMarket !== 'undefined') TtlNationMarket.volume(server, key, vol)
    } catch (e) {
      console.warn(`[ttl] feast: guest volume failed: ${e}`)
    }
    if (renown > 0) {
      try {
        var op = TtlSub.online(server, String(host.owner || ''))
        if (op && typeof TtlRep !== 'undefined') TtlRep.addRenown(server, op, renown, `festival guest ${player.username}`)
      } catch (e) {
        console.warn(`[ttl] feast: festival renown failed: ${e}`)
      }
    }
    player.tell(Text.gold(`You are a guest at ${host.name || 'the'} ${f.mode} in ${f.s}.`))
    console.info(`[ttl] feast: ${player.username} is a guest at the ${f.mode} of ${host.name}${renown ? ` (+${renown} renown to the host)` : ''}`)
    return true
  },

  // Shion's pot: a gag line and a moment of Nausea for the members at the table.
  pot(server, key, rec) {
    var v = this.read(server)
    var mode = String(v.test.pot || '')
    var hit = mode === 'force' || (mode !== 'off' && Math.random() < this.num(this.conf().pot_chance, 0.05))
    if (!hit) return false
    var secs = Math.max(1, this.num(this.conf().pot_seconds, 5))
    var r = this.num(this.conf().guest_radius, 32)
    TtlNations.membersOf(key).map(String).forEach(u => {
      var p = TtlSub.online(server, u)
      if (!p) return
      p.tell(Text.darkPurple('Someone let Shion near the pot. The stew is purple and it is looking at you.'))
      var dx = p.getX() - Number(rec.hall[0])
      var dz = p.getZ() - Number(rec.hall[1])
      if (dx * dx + dz * dz <= r * r) server.runCommandSilent(`effect give ${p.username} minecraft:nausea ${secs} 0 true`)
    })
    console.info(`[ttl] feast: Shion's pot at the ${rec.mode} of ${key}`)
    return true
  },

  // ---- during the feast -----------------------------------------------------------------------------------------------

  mine(server, player, ref) {
    var list = TtlSub.list(server, TtlSub.uid(player))
    var out = null
    if (ref === 'first') out = list[0] || null
    else if (ref === 'last') out = list[list.length - 1] || null
    else if (String(ref).indexOf('@') === 0) out = list[Number(String(ref).substring(1)) - 1] || null
    else list.forEach(x => { if (Number(x.id) === Number(ref)) out = x })
    if (!out) throw `sub: no subordinate ${ref} on your roster`
    return out
  },

  needFeast(server, player) {
    var nat = TtlNations.require(server, player)
    var f = this.active(server, nat.key)
    if (!f) throw `nofeast: ${nat.rec.name} holds no feast now`
    return { nat: nat, f: f }
  },

  // The Promotion rite (T4): a subordinate marked ready by a dojo bout gets its level cap lifted to [level] max.
  rite(server, player, ref) {
    var w = this.needFeast(server, player)
    var x0 = this.mine(server, player, ref)
    if (x0.rite) throw `done: ${x0.tname} has had its rite`
    if (x0.promo !== 'ready') throw `notready: ${x0.tname} has not won a promotion bout at the dojo`
    if (x0.st === 'fallen') throw `fallen: ${x0.tname} has fallen`
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, x0.id)
    x.rite = true
    delete x.promo
    TtlSub.save(server, uuid, rec)
    var cap = TtlSub.num(TtlSub.part('level').max, 10)
    console.info(`[ttl] feast: the Promotion rite of #${x.id} ${x.tname} (${player.username}) at the feast of ${w.nat.rec.name}: cap ${cap}`)
    TtlNations.tell(server, w.nat.key, `${x.tname} is promoted before the feast: it may now grow to level ${cap}.`)
    return x
  },

  // Honours (T1): one title from subs.toml [[honour]] per subordinate, + honour_loyalty, no stats.
  honour(server, player, ref, hid) {
    var w = this.needFeast(server, player)
    var h = this.honourDef(hid)
    if (!h) throw `honour: no honour ${hid} (${this.honours().map(o => o.id).join(', ')})`
    var x0 = this.mine(server, player, ref)
    if ((x0.honours || []).length) throw `honoured: ${x0.tname} already carries ${x0.htitle || x0.honours[0]}`
    if (x0.st === 'fallen') throw `fallen: ${x0.tname} has fallen`
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, x0.id)
    x.honours = [String(h.id)]
    x.htitle = String(h.title || h.id).replace('{nation}', String(w.nat.rec.name))
    x.loy = TtlSub.clampLoy(Number(x.loy) + this.num(this.conf().honour_loyalty, 5))
    TtlSub.save(server, uuid, rec)
    console.info(`[ttl] feast: #${x.id} ${x.tname} is honoured "${x.htitle}" by ${player.username}`)
    TtlNations.tell(server, w.nat.key, `${x.tname}, ${x.htitle}: honoured at the feast.`)
    return x
  },

  // A champion for the festival's tournament (one per soul; any nation may enter).
  enter(server, player, ref, hostName) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: the tournament is for souls in their second life'
    var v = this.read(server)
    var keys = Object.keys(v.open).filter(k => v.open[k].mode === 'festival' && Number(v.open[k].until) > Date.now())
    if (hostName) {
      var hn = TtlNations.byName(server, hostName)
      keys = keys.filter(k => hn && k === hn.key)
    }
    if (!keys.length) throw 'nofestival: no festival is running'
    if (keys.length > 1) throw `which: name the host (${keys.map(k => (TtlNations.all(server)[k] || {}).name).join(', ')})`
    var f = v.open[keys[0]]
    var uuid = String(TtlSub.uid(player))
    if (f.entrants[uuid]) throw `entered: ${f.entrants[uuid].name} already fights for you`
    if (Object.keys(f.entrants).length >= this.num(this.fest().entrants_max, 8)) throw 'full: the tournament has its champions'
    var x = this.mine(server, player, ref)
    if (!TtlBattle.eligible(x, Date.now())) throw `unfit: ${x.tname} cannot fight now`
    f.entrants[uuid] = { sid: Number(x.id), name: String(x.tname), cp: TtlSub.cpOf(x), oname: String(player.username) }
    this.save(server, v)
    console.info(`[ttl] feast: ${player.username} enters #${x.id} ${x.tname} (CP ${f.entrants[uuid].cp}) in the tournament of ${keys[0]}`)
    return f.entrants[uuid]
  },

  // The tournament: rounds in entry order, each bout one formula draw; returns the winner {uuid, name, oname} or null.
  tournament(server, key, f) {
    var list = Object.keys(f.entrants).map(u => ({ uuid: u, e: f.entrants[u] }))
    var cfg = TtlSub.cfg()
    var round = 0
    var forced = TtlBattle.testDraws(server)
    while (list.length > 1) {
      round++
      var next = []
      for (var i = 0; i < list.length; i += 2) {
        var a = list[i]
        var b = list[i + 1]
        if (!b) {
          next.push(a)
          continue
        }
        var p = TtlBattleFormula.chance(Number(a.e.cp), Number(b.e.cp), cfg)
        var u = forced ? Number(forced[0]) : TtlBattle.draws(server, `festival:${key}:${f.at}:${round}:${i}`, 1)[0]
        var win = u < p ? a : b
        console.info(`[ttl] feast: tournament round ${round}: ${a.e.name} (CP ${a.e.cp}) vs ${b.e.name} (CP ${b.e.cp}): p ${Math.round(p * 1000) / 1000}, draw ${Math.round(u * 1000) / 1000} -> ${win.e.name}`)
        next.push(win)
      }
      list = next
    }
    return list.length ? { uuid: list[0].uuid, name: list[0].e.name, oname: list[0].e.oname } : null
  },

  // The timer `feast` handler (and the test hook): the feast ends; a festival's tournament is fought and the prize paid.
  end(server, key, why) {
    var v = this.read(server)
    var f = v.open[String(key)]
    if (!f) return null
    delete v.open[String(key)]
    this.save(server, v)
    var host = TtlNations.all(server)[key] || { name: key }
    var winner = null
    if (f.mode === 'festival') {
      try {
        winner = this.tournament(server, key, f)
      } catch (e) {
        console.error(`[ttl] feast: the tournament of ${key} failed: ${e}`)
      }
      var prize = Number(f.prize || 0)
      if (winner && prize > 0) {
        TtlAway.purse(server, winner.uuid, prize, 'festival:prize')
        try {
          TtlAway.note(server, winner.uuid, 'feast', { place: f.s, what: `${winner.name} won the tournament of ${host.name}'s festival` }, { coins: prize, key: `festival:${key}` })
        } catch (e) {
          console.warn(`[ttl] feast: winner line failed: ${e}`)
        }
        if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', `${winner.name} of ${winner.oname} wins the tournament of ${host.name}'s festival.`) } catch (e) { console.warn(`[ttl] feast: news failed: ${e}`) }
      } else if (prize > 0 && TtlNations.all(server)[key]) {
        var all = TtlNations.all(server)
        all[key].treasury = Number(all[key].treasury || 0) + prize
        TtlNations.save(server, all)
        TtlEcon.note(server, 'faucet', prize, 'festival:prize_back')
      }
    }
    var v2 = this.read(server)
    v2.hist.push({ key: String(key), mode: f.mode, at: f.at, guests: Object.keys(f.guests).length, winner: winner ? winner.name : '' })
    v2.hist = v2.hist.slice(-20)
    this.save(server, v2)
    try {
      TtlAway.noteNation(server, key, 'feast', { place: f.s, what: `the ${f.mode} ended (${Object.keys(f.guests).length} guests${winner ? `; ${winner.name} won the tournament` : ''})` }, { key: `feast:${key}` })
    } catch (e) {
      console.warn(`[ttl] feast: ledger line failed: ${e}`)
    }
    console.info(`[ttl] feast: the ${f.mode} of ${host.name} at ${f.s} ended (${why || 'due'}; ${Object.keys(f.guests).length} guests${winner ? `, winner ${winner.name}` : ''})`)
    return { f: f, winner: winner }
  },

  // ---- hooks for other packages ---------------------------------------------------------------------------------------

  happiness(s) {
    return s && s.feast && Number(s.feast.until) > Date.now() ? this.num(this.conf().happiness, 10) : 0
  },

  // subs/subs.js enlist: a petitioner named while its new owner's nation feasts starts more loyal.
  namingBonus(server, uuid, e) {
    try {
      if (!e || !e.getTags().contains('ttl.petitioner')) return 0
      var key = typeof TtlAway !== 'undefined' ? TtlAway.nationOf(server, uuid) : null
      return key && this.active(server, key) ? this.num(this.conf().petitioner_loyalty, 10) : 0
    } catch (err) {
      return 0
    }
  },

  lines(server, player) {
    var nat = this.natOf(server, player)
    var v = this.read(server)
    var out = []
    Object.keys(v.open).forEach(k => {
      var f = v.open[k]
      var host = (TtlNations.all(server)[k] || {}).name || k
      out.push(`${f.mode === 'festival' ? 'Festival' : 'Feast'} of ${host} at ${f.s}: ${Math.max(0, Math.ceil((Number(f.until) - Date.now()) / 60000))} min left · ${Object.keys(f.guests).length} guests${f.mode === 'festival' ? ` · ${Object.keys(f.entrants).length} champions, prize ${TtlEcon.text(Number(f.prize || 0)) || 'none'}` : ''}`)
    })
    if (!out.length) out.push('No feast is being held.')
    if (nat) {
      var ready = TtlSub.list(server, TtlSub.uid(player)).filter(x => x.promo === 'ready')
      if (ready.length) out.push(`Ready for the Promotion rite: ${ready.map(x => `#${x.id} ${x.tname}`).join(', ')}`)
      out.push(`Honours: ${this.honours().map(h => `${h.id} (${String(h.title).replace('{nation}', nat.rec.name)})`).join(', ')}`)
    }
    return out
  }
}

TtlDay.onTimer('feast', (server, t) => TtlFeast.end(server, String((t.p || {}).key), 'due'))

// Guests: online Life 2 souls of other nations near an open feast's hall, every 10 s (the loop starts on the first tick after
// a (re)load with a stamp, as world/day.js).
TtlFeast.started = false
ServerEvents.tick(event => {
  if (TtlFeast.started) return
  TtlFeast.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.feasts.loop', stamp)
  var loop = () => server.scheduleInTicks(200, () => {
    if (String(server.persistentData.getString('ttl.feasts.loop')) !== stamp) return
    try {
      var v = TtlFeast.read(server)
      Object.keys(v.open).forEach(k => {
        var f = v.open[k]
        if (Number(f.until) <= Date.now()) return
        TtlFeast.visitorsNear(server, k, f.hall).forEach(p => TtlFeast.guest(server, k, p))
      })
    } catch (e) {
      console.error(`[ttl] feast: guest pass failed: ${e}`)
    }
    loop()
  })
  loop()
})

// SO-M3 objective `feast` is counted when a feast or festival is held (TtlObjectives.count); no state type.

// Players (Life 2):  /ttl feast                        open feasts, your subordinates ready for the rite, the honours
//                    /ttl feast hold · festival        the owner, at a Build Desk (Town Hall) or in an Inn of a settlement
//                    /ttl feast rite <id>              the Promotion rite during your nation's feast
//                    /ttl feast honour <id> <honour>   one honour for a subordinate during your nation's feast
//                    /ttl feast enter <id> [host]      your champion for a festival's tournament
// Ops:  /ttl feast test <player> end | guest <host player> | pot on|off|force|clear | nocd on|off | ready <id> | xp <id> <n>
//       /ttl feast expect <player> open yes|no | mode feast|festival | guests <n> | entrants <n> | happiness <n> |
//                     tryhold feast|festival ok|<reason> | tryrite <id> ok|<reason> | tryhonour <id> <honour> ok|<reason> |
//                     tryenter <id> ok|<reason> | rite <id> yes|no | honour <id> <id|none> | winner <name|none>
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
      console.info(`[ttl] feast: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z]+: /, '')))
      console.info(`[ttl] feast: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var why = e => String(e).split(':')[0].replace(/^only the owner.*/, 'notowner').replace(/^you are not in a nation.*/, 'nonation')

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var v = TtlFeast.read(s)
    if (a[1] === 'end') {
      var n = TtlNations.require(s, p)
      if (!TtlDay.finish(s, `feast.${n.key}`, 'test')) TtlFeast.end(s, n.key, 'test')
    } else if (a[1] === 'guest') {
      var hn = TtlNations.require(s, who(s, a[2]))
      if (!TtlFeast.guest(s, hn.key, p)) throw `${p.username} is no new guest of ${hn.rec.name}`
    } else if (a[1] === 'pot') {
      if (a[2] === 'clear') delete v.test.pot
      else v.test.pot = String(a[2])
      TtlFeast.save(s, v)
    } else if (a[1] === 'nocd') {
      if (a[2] === 'off') delete v.test.nocd
      else v.test.nocd = 1
      TtlFeast.save(s, v)
    } else if (a[1] === 'ready') {
      var uuid = TtlSub.uid(p)
      var rec = TtlSub.record(s, uuid)
      var x = TtlFeast.mine(s, p, a[2])
      TtlSub.entry(rec, x.id).promo = 'ready'
      TtlSub.save(s, uuid, rec)
    } else if (a[1] === 'xp') {
      // The xp path every job and fight uses (TtlExped.addXp: the level cap, lifted by the rite).
      var xu = TtlSub.uid(p)
      var xr = TtlSub.record(s, xu)
      var xx = TtlSub.entry(xr, TtlFeast.mine(s, p, a[2]).id)
      TtlExped.addXp(xx, Number(a[3]))
      TtlSub.save(s, xu, xr)
    } else throw 'feast test <player> end | guest <host player> | pot on|off|force|clear | nocd on|off | ready <id> | xp <id> <n>'
    say(ctx, `feast: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var nat = TtlFeast.natOf(s, p)
    var f = nat ? TtlFeast.active(s, nat.key) : null
    var got
    var tryIt = fn => {
      try {
        fn()
        return 'ok'
      } catch (e) {
        console.info(`[ttl] feast: refused: ${e}`)
        return why(e)
      }
    }
    var subOf = ref => TtlFeast.mine(s, p, ref)
    if (a[1] === 'open') got = f ? 'yes' : 'no'
    else if (a[1] === 'mode') got = f ? f.mode : 'none'
    else if (a[1] === 'fair') got = String(TtlLightman.costPct(s, TtlLife.OVERWORLD, p.x, p.z)) // the stall discount where the soul stands
    else if (a[1] === 'guests') got = String(f ? Object.keys(f.guests).length : 0)
    else if (a[1] === 'entrants') got = String(f ? Object.keys(f.entrants).length : 0)
    else if (a[1] === 'happiness') {
      var first = nat ? TtlSettle.of(s, nat.key)[0] : null
      got = String(first ? TtlFeast.happiness(first) : 0)
    } else if (a[1] === 'tryhold') got = tryIt(() => TtlFeast.hold(s, p, a[2]))
    else if (a[1] === 'tryrite') got = tryIt(() => TtlFeast.rite(s, p, a[2]))
    else if (a[1] === 'tryhonour') got = tryIt(() => TtlFeast.honour(s, p, a[2], a[3]))
    else if (a[1] === 'tryenter') got = tryIt(() => TtlFeast.enter(s, p, a[2], a.length > 4 ? a[3] : ''))
    else if (a[1] === 'rite') got = subOf(a[2]).rite ? 'yes' : 'no'
    else if (a[1] === 'honour') got = String((subOf(a[2]).honours || [])[0] || 'none')
    else if (a[1] === 'winner') {
      var h = TtlFeast.read(s).hist
      var last = h[h.length - 1]
      got = last && last.winner ? String(last.winner) : 'none'
    } else throw 'feast expect <player> open|mode|fair|guests|entrants|happiness|tryhold|tryrite|tryhonour|tryenter|rite|honour|winner ...'
    if (got !== want) throw `feast ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `feast ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('feast')
    .executes(own((ctx, p) => {
      TtlFeast.lines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('hold').executes(own((ctx, p) => {
      var r = TtlFeast.hold(server(ctx), p, 'feast')
      p.tell(Text.gold(`The feast is laid at ${r.s}: ${r.meals} meals.`))
      return 1
    })))
    .then(Commands.literal('festival').executes(own((ctx, p) => {
      var r = TtlFeast.hold(server(ctx), p, 'festival')
      p.tell(Text.gold(`The festival opens at ${r.s}: ${r.meals} meals, a prize of ${TtlEcon.text(r.prize)}.`))
      return 1
    })))
    .then(Commands.literal('rite').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var x = TtlFeast.rite(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
      p.tell(Text.gold(`${x.tname} receives the Promotion rite.`))
      return 1
    }))))
    .then(Commands.literal('honour').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var x = TtlFeast.honour(server(ctx), p, w[0], w[1])
      p.tell(Text.gold(`${x.tname}, ${x.htitle}.`))
      return 1
    }))))
    .then(Commands.literal('enter').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var e = TtlFeast.enter(server(ctx), p, w[0], w.slice(1).join(' '))
      p.tell(Text.gold(`${e.name} (CP ${e.cp}) fights in the tournament.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
