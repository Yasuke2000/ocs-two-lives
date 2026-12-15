// priority: 59
// Workers and production (CL3, world/build/ECONOMY_POLITICS_DESIGN.md §6.4.1, world/build/COLONY_LITE.md §1.2-1.4 and §3,
// world/build/GRAND_DESIGN.md §2.2, §2.3 A1/A2/A8, §2.6; knobs design/data/settle.toml [workers] [upkeep] [[job]] [[recipe]]).
// NOTHING WALKS AROUND DOING JOBS: work is abstract output on the daily tick, into real chests.
//   Worker     One per production building (a building type with a [[job]]), at most [workers] per_tier per settlement:
//              a named subordinate (`/ttl settle worker assign <building> <id>`, any member for their own roster entry, at a
//              Build Desk of the settlement): its post becomes `worker:<settlement n>.<building b>` (GR3: one post; refused
//              while fallen, away, injured, unsustained, holding an office or another post, or within the post cooldown),
//              an awake one is stowed (TtlSub.stow: no second stow code); or a HIRED hand (`/ttl settle worker hire
//              <building>`, the owner): an abstract record (no entity), hire_cost from the treasury (a sink) and the weekly
//              wage on the first world_day of each economy week (a sink; unpaid, the hand leaves). `/ttl settle worker clear
//              <building>` (the owner, or the subordinate's own owner) frees the post.
//   Daily      The `workers` step of world_day (order 22, after `settle` 20 and `site` 21). Per settlement: each worker eats
//              [upkeep] food_per_day meal units from the Granary chests (the best tier first; s.food keeps the leftover units;
//              an unfed worker makes nothing and settle.js happiness takes unfed_happiness the next day, a fed settlement the
//              meal_happiness of the best tier eaten). Then each fed worker works, producers before converters:
//                units = base x away (TtlAway.factor of the nation, A1) x regency (only while no member of the nation is
//                        present, i.e. online and not test-offline: [workers] regency, x1.0 while the Steward's `regency`
//                        counts, TtlOffice) x (0.5 + happiness / 100) x level (1 + level_step x (level - 1)) x tool (a job with
//                        `tool` needs a matching item in the building's chests, else tool_missing; the tool loses tool_wear
//                        durability, a sink) x every multiplier registered with TtlWorkers.mult (GD-T8, GD-T9)
//              with the fraction carried to the next day. Producers make `output`; converters make `per_day` batches of the
//              first recipe whose inputs lie in the building's chests or the Warehouse. Output goes to the Granary first for a
//              job with to = "granary", then the nation's Warehouse, then the building's own chests; what does not fit waits
//              in the building's buffer (at most buffer_days days of output) and goes in at the next run. Chests in chunks
//              that are not loaded are reached by loading the (claimed, existing) chunk, at most [workers] chunk_loads a run;
//              past that the output is buffered. Members who are not online get one `output` ledger line per settlement
//              (key output:<nation>:<n>, merged); the nation's units made count for SO-M3 (TtlObjectives.count 'produce').
//   Needs      Each building keeps what it lacked at the last run (b.lack): `/ttl settle needs` and the desk menu (the Needs
//              board); GD-T13c duties read TtlWorkers.needs / granaryDays.
// API: TtlWorkers.assign(server, player, ref, sid) · hire(server, player, ref) · clear(server, player, ref) · daily(server)
//      · mult(fn(server, key, s, b, job) -> number)            a building output multiplier (GD-T8 specialists, GD-T9 signature)
//      · count(server, key, item) · take(server, key, item, n) -> taken · put(server, key, item, n) -> put   the Warehouse
//      · hasWarehouse(server, key) · granaryDays(server, key) -> days of meals · needs(server, key) -> [{s, b, type, what}]
//      · needMet(server, key, ref) (GD-T13c: the duties feed and fill_need are registered at the end of this file)
//      · foodHappiness(s) (settle.js +line) · workersOf(s) · natOf(server, uuid)
// Record (inside `ttl.settle`, settle/settle.js): building b.worker = {kind: sub|hired, sid, owner, name, since, days},
//   b.chests [[x, y, z]] (storage blocks found in the box, rescanned when stale), b.buf {item: n}, b.carry {item|batch: frac},
//   b.lack [text], b.last {day, out {item: n}, why}; settlement s.food {day, bank, fed, unfed, tier, units}; nation r.wageWk.
const TtlWorkers = {
  mults: [],
  loads: 0,
  RANKS: [],

  conf() {
    return (TtlData.settle || {}).workers || {}
  },

  up() {
    return (TtlData.settle || {}).upkeep || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  jobs() {
    return (TtlData.settle || {}).job || []
  },

  jobFor(type) {
    var out = null
    this.jobs().forEach(j => { if (!out && String(j.building) === String(type)) out = j })
    return out
  },

  recipe(id) {
    var out = null
    ;((TtlData.settle || {}).recipe || []).forEach(r => { if (String(r.id) === String(id)) out = r })
    return out
  },

  // GD-T8 / GD-T9: fn(server, key, s, b, job) -> a multiplier of that building's output (1 = none).
  mult(fn) {
    if (typeof fn === 'function') this.mults.push(fn)
  },

  // ---- lookups -----------------------------------------------------------------------------------------------------------

  natOf(server, uuid) {
    var all = TtlNations.all(server)
    var keys = Object.keys(all)
    for (var i = 0; i < keys.length; i++) {
      try {
        if (TtlNations.membersOf(keys[i]).map(String).indexOf(String(uuid)) >= 0) return keys[i]
      } catch (e) {
        // no party data
      }
    }
    return null
  },

  workersOf(s) {
    return (s.buildings || []).filter(b => b.worker)
  },

  cap(s) {
    return this.num((this.conf().per_tier || {})[TtlSettle.tierOf(s)], 3)
  },

  // A building of a settlement by its number or its type (the first of that type).
  bref(s, ref) {
    var out = null
    ;(s.buildings || []).forEach(b => { if (!out && String(b.b) === String(ref)) out = b })
    ;(s.buildings || []).forEach(b => { if (!out && String(b.type) === String(ref)) out = b })
    return out
  },

  title(b) {
    return (TtlSettle.type(b.type) || { title: b.type }).title
  },

  post(s, b) {
    return `worker:${s.n}.${b.b}`
  },

  levelOf(server, b) {
    var w = b.worker || {}
    var days = this.conf().level_days || [7, 21, 42, 70]
    var lvl = 1
    days.forEach(d => { if (Number(w.days || 0) >= Number(d)) lvl++ })
    if (w.kind === 'sub') {
      var f = TtlSub.find(server, w.sid)
      if (f && f.entry.evo && String(f.entry.evo) !== '0') lvl += this.num(this.conf().evolved_level, 1)
    }
    return Math.min(5, lvl)
  },

  // ---- containers --------------------------------------------------------------------------------------------------------

  level(server) {
    return server.getLevel(TtlLife.OVERWORLD)
  },

  // The box's chunks are loaded (loading at most [workers] chunk_loads a run).
  reach(level, box) {
    try {
      for (var cx = box[0] >> 4; cx <= box[3] >> 4; cx++) {
        for (var cz = box[2] >> 4; cz <= box[5] >> 4; cz++) {
          if (level.hasChunk(cx, cz)) continue
          if (this.loads <= 0) return false
          this.loads--
          level.getChunk(cx, cz)
        }
      }
      return true
    } catch (e) {
      console.warn(`[ttl] workers: chunks of ${box.join(' ')} unreachable: ${e}`)
      return false
    }
  },

  cont(level, p) {
    try {
      var be = level.getBlock(p[0], p[1], p[2]).getEntity()
      return be && be.getContainerSize ? be : null
    } catch (e) {
      return null
    }
  },

  // The containers inside a building's box (positions cached in b.chests, rescanned when one is gone or none was found).
  // null when its chunks cannot be reached.
  chests(server, b) {
    var level = this.level(server)
    if (!this.reach(level, b.box)) return null
    var self = this
    var list = Array.isArray(b.chests) ? b.chests.map(p => self.cont(level, p)).filter(x => x) : []
    if (!Array.isArray(b.chests) || !b.chests.length || list.length < b.chests.length) {
      var store = (this.conf().storage || ['minecraft:chest', 'minecraft:barrel', 'minecraft:trapped_chest']).map(String)
      var pos = []
      var box = b.box
      for (var x = box[0]; x <= box[3]; x++) {
        for (var y = box[1]; y <= box[4]; y++) {
          for (var z = box[2]; z <= box[5]; z++) {
            if (store.indexOf(String(level.getBlock(x, y, z).id)) >= 0) pos.push([x, y, z])
          }
        }
      }
      b.chests = pos
      list = pos.map(p => self.cont(level, p)).filter(x => x)
    }
    return list
  },

  countIn(bes, item) {
    var n = 0
    ;(bes || []).forEach(be => {
      for (var i = 0; i < be.getContainerSize(); i++) {
        var st = be.getItem(i)
        if (st && !st.isEmpty() && String(st.id) === item) n += Number(st.getCount())
      }
    })
    return n
  },

  takeFrom(bes, item, n) {
    var left = Math.floor(Number(n))
    ;(bes || []).forEach(be => {
      var changed = false
      for (var i = 0; i < be.getContainerSize() && left > 0; i++) {
        var st = be.getItem(i)
        if (!st || st.isEmpty() || String(st.id) !== item) continue
        var k = Math.min(left, Number(st.getCount()))
        st.shrink(k)
        left -= k
        changed = true
      }
      if (changed) be.setChanged()
    })
    return Math.floor(Number(n)) - left
  },

  // Puts up to n of an item into the containers; returns how many went in.
  putIn(bes, item, n) {
    var left = Math.floor(Number(n))
    if (left <= 0 || !bes || !bes.length) return 0
    var max = 64
    try {
      max = Number(Item.of(item).getMaxStackSize())
    } catch (e) {
      return 0
    }
    bes.forEach(be => {
      var changed = false
      for (var i = 0; i < be.getContainerSize() && left > 0 && max > 1; i++) {
        var st = be.getItem(i)
        if (!st || st.isEmpty() || String(st.id) !== item || Number(st.getCount()) >= max) continue
        var k = Math.min(left, max - Number(st.getCount()))
        st.grow(k)
        left -= k
        changed = true
      }
      for (var j = 0; j < be.getContainerSize() && left > 0; j++) {
        var s2 = be.getItem(j)
        if (s2 && !s2.isEmpty()) continue
        var k2 = Math.min(left, max)
        be.setItem(j, Item.of(item, k2))
        left -= k2
        changed = true
      }
      if (changed) be.setChanged()
    })
    return Math.floor(Number(n)) - left
  },

  // ---- the Warehouse and the Granary ---------------------------------------------------------------------------------------

  buildingsOf(server, key, type) {
    var out = []
    TtlSettle.of(server, key).forEach(s => (s.buildings || []).forEach(b => { if (String(b.type) === type) out.push({ s: s, b: b }) }))
    return out
  },

  hasWarehouse(server, key) {
    return !!key && this.buildingsOf(server, key, 'warehouse').length > 0
  },

  // The containers of every building of a type in a settlement (or the nation when s is null), from the record `all`.
  storeOf(server, all, key, s, type) {
    var self = this
    var out = []
    ;((all[key] || {}).list || []).forEach(x => {
      if (s && x.n !== s.n) return
      ;(x.buildings || []).forEach(b => {
        if (String(b.type) !== type) return
        var bes = self.chests(server, b)
        if (bes) bes.forEach(be => out.push(be))
      })
    })
    return out
  },

  // The Warehouse API (GD-T9 export contracts, GD-T13 duties and standing orders): every Warehouse of the nation.
  count(server, key, item) {
    this.loads = this.num(this.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var n = this.countIn(this.storeOf(server, all, key, null, 'warehouse'), String(item))
    TtlSettle.saveAll(server, all)
    return n
  },

  take(server, key, item, n) {
    this.loads = this.num(this.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var bes = this.storeOf(server, all, key, null, 'warehouse')
    if (this.countIn(bes, String(item)) < Number(n)) return 0
    var got = this.takeFrom(bes, String(item), n)
    TtlSettle.saveAll(server, all)
    console.info(`[ttl] workers: ${got} ${item} taken from the Warehouse of ${key}`)
    return got
  },

  put(server, key, item, n) {
    this.loads = this.num(this.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var got = this.putIn(this.storeOf(server, all, key, null, 'warehouse'), String(item), n)
    TtlSettle.saveAll(server, all)
    return got
  },

  foods() {
    return this.up().food || []
  },

  foodUnits(bes) {
    var self = this
    var n = 0
    this.foods().forEach(f => { n += self.countIn(bes, String(f.item)) * self.num(f.value, 1) })
    return n
  },

  // Days of meals in the Granaries of the nation for its workers now (GD-T13c duty `feed`); 99 with no worker.
  granaryDays(server, key) {
    this.loads = this.num(this.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var workers = 0
    var self = this
    var bank = 0
    ;((all[key] || {}).list || []).forEach(s => {
      workers += self.workersOf(s).length
      bank += Number((s.food || {}).bank || 0)
    })
    if (!workers) return 99
    var units = bank + this.foodUnits(this.storeOf(server, all, key, null, 'granary'))
    TtlSettle.saveAll(server, all)
    return Math.floor((units / (workers * this.num(this.up().food_per_day, 1))) * 10) / 10
  },

  // The Needs board (GD-T13c duty `fill_need`): what each building lacked at its last run.
  needs(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => (s.buildings || []).forEach(b => {
      if (!self.jobFor(b.type)) return
      ;(b.lack || []).forEach(w => out.push({ s: s.name, n: s.n, b: b.b, type: String(b.type), what: String(w) }))
    }))
    return out
  },

  // GD-T13c duty `fill_need` done? ref = "<settlement n>.<building b>:<lack text>": a tool now lies in the building's chests, or
  // (inputs) the line was cleared at the last run.
  needMet(server, key, ref) {
    var m = /^(\d+)\.(\d+):(.*)$/.exec(String(ref))
    if (!m) return true
    var all = TtlSettle.readAll(server)
    var s = ((all[key] || {}).list || []).filter(x => Number(x.n) === Number(m[1]))[0]
    var b = s ? (s.buildings || []).filter(x => Number(x.b) === Number(m[2]))[0] : null
    if (!b) return true
    if (m[3].indexOf('a tool') === 0) {
      var job = this.jobFor(b.type)
      this.loads = this.num(this.conf().chunk_loads, 64)
      var bes = this.chests(server, b)
      TtlSettle.saveAll(server, all)
      return !job || !job.tool || !!(bes && this.findTool(bes, job.tool))
    }
    return (b.lack || []).map(String).indexOf(m[3]) < 0
  },

  // settle.js happiness (+line): the last run's meals.
  foodHappiness(s) {
    var f = s.food
    if (!f || !(Number(f.fed) + Number(f.unfed) > 0)) return 0
    if (Number(f.unfed) > 0) return this.num(this.conf().unfed_happiness, -10)
    var m = this.conf().meal_happiness || [0, 5, 10]
    return this.num(m[Math.max(0, Math.min(m.length - 1, Number(f.tier || 1) - 1))], 0)
  },

  // ---- assigning ---------------------------------------------------------------------------------------------------------

  // {all, r, s, b, job, nat} for a building of the desk's settlement.
  locate(server, player, ref) {
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var all = TtlSettle.readAll(server)
    var r = TtlSettle.rec(all, at.nat.key)
    var s = null
    r.list.forEach(x => { if (x.n === at.s.n) s = x })
    var b = s ? this.bref(s, ref) : null
    if (!b) throw `building: no building ${ref} in ${at.s.name}`
    var job = this.jobFor(b.type)
    if (!job) throw `job: a ${this.title(b)} takes no worker`
    return { all: all, r: r, s: s, b: b, job: job, nat: at.nat }
  },

  roomFor(L) {
    if (L.b.worker) throw `taken: the ${this.title(L.b)} already has a worker (${L.b.worker.name})`
    var cap = this.cap(L.s)
    if (this.workersOf(L.s).length >= cap) throw `cap: a ${TtlSettle.tierOf(L.s)} keeps ${cap} workers`
  },

  idOf(server, uuid, ref) {
    var list = TtlSub.list(server, uuid)
    if (ref === 'first') return list.length ? list[0].id : 0
    if (ref === 'last') return list.length ? list[list.length - 1].id : 0
    if (String(ref).indexOf('@') === 0) return list.length >= Number(String(ref).substring(1)) ? list[Number(String(ref).substring(1)) - 1].id : 0
    return Number(ref)
  },

  assign(server, player, ref, sref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var L = this.locate(server, player, ref)
    this.roomFor(L)
    var uuid = TtlSub.uid(player)
    var sid = this.idOf(server, uuid, sref)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, sid)
    if (!x) throw 'sub: no such subordinate on your roster'
    if (x.st === 'fallen') throw `sub: ${x.tname} has fallen`
    if (x.st === 'away') throw `sub: ${x.tname} is away on a job`
    if (x.st === 'injured' && Number(x.until) > Date.now()) throw `sub: ${x.tname} is injured`
    if (x.unsustained) throw `sub: ${x.tname} carries no name slot: it takes no post`
    var post = String(x.post || 'retinue')
    if (post.indexOf('office:') === 0) throw `post: ${x.tname} holds an office: relieve it first`
    if (['retinue', 'rest', 'none', ''].indexOf(post) < 0) throw `post: ${x.tname} holds a post (${post})`
    var cd = TtlSub.num(TtlSub.part('orders').post_cooldown_minutes, 10) * 60000
    if (!TtlSub.fast(server) && x.postAt && Date.now() - Number(x.postAt) < cd) throw `post: ${x.tname} only just changed its post: wait ${Math.ceil((cd - (Date.now() - Number(x.postAt))) / 60000)} min`
    if (x.st === 'awake') {
      var st = TtlSub.stow(server, uuid, x.id, { force: true, why: 'goes to work' })
      if (!st.ok) throw `stow: ${x.tname} cannot be stowed (${st.why})`
      rec = TtlSub.record(server, uuid)
      x = TtlSub.entry(rec, sid)
    }
    x.post = this.post(L.s, L.b)
    x.postAt = Date.now()
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'post') // chapter 26
    TtlSub.save(server, uuid, rec)
    L.b.worker = { kind: 'sub', sid: Number(x.id), owner: String(uuid), name: String(x.tname), since: Date.now(), days: 0 }
    L.b.lack = []
    TtlSettle.log(L.s, `${x.tname} works the ${this.title(L.b)} (${player.username})`)
    TtlSettle.saveAll(server, L.all)
    console.info(`[ttl] workers: #${x.id} ${x.tname} of ${player.username} works the ${L.b.type} #${L.b.b} of ${L.s.name}`)
    return L.b.worker
  },

  hire(server, player, ref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var L = this.locate(server, player, ref)
    this.roomFor(L)
    var cost = TtlEcon.amount(this.conf().hire_cost || { silver: 20 })
    var nall = TtlNations.all(server)
    if (Number(nall[nat.key].treasury || 0) < cost) throw `funds: hiring a hand costs ${TtlEcon.text(cost)} from the treasury`
    nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - cost
    TtlNations.save(server, nall)
    if (cost > 0) TtlEcon.note(server, 'sink', cost, 'settle:hire')
    L.b.worker = { kind: 'hired', name: `a hired ${String(L.job.title).toLowerCase()}`, since: Date.now(), days: 0 }
    L.b.lack = []
    if (!L.r.wageWk) L.r.wageWk = TtlEcon.weekKey()
    TtlSettle.log(L.s, `${player.username} hired a ${String(L.job.title).toLowerCase()} for the ${this.title(L.b)} (${cost} bronze)`)
    TtlSettle.saveAll(server, L.all)
    console.info(`[ttl] workers: ${player.username} hired a ${L.job.id} for the ${L.b.type} #${L.b.b} of ${L.s.name} (${cost} bronze)`)
    return L.b.worker
  },

  // Frees a sub's post (back to the retinue) when it still points at this building.
  freePost(server, w, post) {
    if (!w || w.kind !== 'sub') return
    var rec = TtlSub.record(server, w.owner)
    var x = TtlSub.entry(rec, w.sid)
    if (x && String(x.post) === post) {
      x.post = 'retinue'
      x.postAt = Date.now()
      TtlSub.save(server, w.owner, rec)
    }
  },

  clear(server, player, ref) {
    var L = this.locate(server, player, ref)
    var w = L.b.worker
    if (!w) throw `none: the ${this.title(L.b)} has no worker`
    var isOwner = false
    try {
      isOwner = !!TtlNations.requireOwner(server, player)
    } catch (e) {
      isOwner = false
    }
    if (!isOwner && !(w.kind === 'sub' && String(w.owner) === String(TtlSub.uid(player)))) throw 'notowner: only the owner or the subordinate\'s own soul frees a worker'
    this.freePost(server, w, this.post(L.s, L.b))
    delete L.b.worker
    L.b.lack = ['no worker']
    TtlSettle.log(L.s, `${w.name} left the ${this.title(L.b)} (${player.username})`)
    TtlSettle.saveAll(server, L.all)
    console.info(`[ttl] workers: ${w.name} left the ${L.b.type} #${L.b.b} of ${L.s.name}`)
    return w
  },

  // ---- the daily run -----------------------------------------------------------------------------------------------------

  // Someone of the nation is present: online and not test-offline (TtlAway testOffline).
  present(server, key) {
    var away = {}
    try {
      away = TtlAway.load(server)
    } catch (e) {
      away = {}
    }
    return TtlNations.membersOf(key).map(String).some(u => TtlSub.online(server, u) && !(away[u] && away[u].test))
  },

  // The nation's factor before the building's own: away (A1) x regency.
  natFactor(server, key) {
    var away = 1
    try {
      if (typeof TtlAway !== 'undefined') away = Number(TtlAway.factor(server, key))
    } catch (e) {
      away = 1
    }
    var reg = 1
    if (!this.present(server, key)) {
      reg = this.num(this.conf().regency, 0.8)
      try {
        if (typeof TtlOffice !== 'undefined') reg = Number(TtlOffice.effect(server, key, 'regency', reg))
      } catch (e) {
        console.warn(`[ttl] workers: regency of ${key} unreadable: ${e}`)
      }
    }
    return { away: away, regency: reg, f: away * reg }
  },

  // Validates a worker: '' when it can work, 'gone' when it no longer works here, else why it rests today.
  check(server, s, b) {
    var w = b.worker
    if (!w) return 'gone'
    if (w.kind !== 'sub') return ''
    var f = TtlSub.find(server, w.sid)
    if (!f || String(f.owner) !== String(w.owner)) return 'gone'
    var x = f.entry
    if (x.st === 'fallen' || String(x.post) !== this.post(s, b)) return 'gone'
    if (x.st === 'away') return `${x.tname} is away`
    if (x.st === 'injured' && Number(x.until) > Date.now()) return `${x.tname} is injured`
    return ''
  },

  // Draws a day's meals for one worker from the settlement's bank and Granary; returns the tier eaten or 0 (unfed).
  eat(s, granary) {
    var need = this.num(this.up().food_per_day, 1)
    var f = s.food
    var foods = this.foods().slice().sort((p, q) => this.num(q.tier, 1) - this.num(p.tier, 1))
    var tier = Number(f.btier || 0)
    for (var i = 0; i < foods.length && Number(f.bank) < need; i++) {
      var it = String(foods[i].item)
      var v = this.num(foods[i].value, 1)
      while (Number(f.bank) < need && this.takeFrom(granary, it, 1) === 1) {
        f.bank = Number(f.bank) + v
        tier = Math.max(tier, this.num(foods[i].tier, 1))
      }
    }
    if (Number(f.bank) < need) return 0
    f.bank = Math.round((Number(f.bank) - need) * 1000) / 1000
    f.btier = tier
    return Math.max(1, tier)
  },

  findTool(bes, globs) {
    var out = null
    ;(bes || []).forEach(be => {
      for (var i = 0; i < be.getContainerSize() && !out; i++) {
        var st = be.getItem(i)
        if (st && !st.isEmpty() && TtlSettle.matches(String(st.id), globs)) out = { be: be, st: st }
      }
    })
    return out
  },

  wear(tool) {
    try {
      var st = tool.st
      if (!st.isDamageableItem()) return
      var d = Number(st.getDamageValue()) + this.num(this.conf().tool_wear, 8)
      if (d >= Number(st.getMaxDamage())) st.shrink(1)
      else st.setDamageValue(d)
      tool.be.setChanged()
    } catch (e) {
      console.warn(`[ttl] workers: tool wear failed: ${e}`)
    }
  },

  shortName(item) {
    return String(item).replace(/^[a-z0-9_]+:/, '').replace(/_/g, ' ')
  },

  // The most of an item a building may hold in its buffer: buffer_days days of its output at x1.
  bufCap(job, item) {
    var days = this.num(this.conf().buffer_days, 3)
    if (job.output && job.output[item] !== undefined) return Math.ceil(days * Number(job.output[item]))
    var self = this
    var most = 0
    ;(job.recipes || []).forEach(id => {
      var r = self.recipe(id)
      if (r && r.output && r.output[item] !== undefined) most = Math.max(most, Number(r.output[item]) * self.num(job.per_day, 1))
    })
    return Math.ceil(days * most)
  },

  // Puts n of an item where a job's output goes; the rest into the buffer (capped). Returns what was placed or buffered.
  deliver(ctx, b, job, item, n) {
    var left = n
    if (job.to === 'granary') left -= this.putIn(ctx.granary, item, left)
    if (left > 0) left -= this.putIn(ctx.warehouse, item, left)
    if (left > 0) left -= this.putIn(ctx.own, item, left)
    if (left > 0) {
      if (!b.buf) b.buf = {}
      var cap = this.bufCap(job, item)
      var before = Number(b.buf[item] || 0)
      b.buf[item] = Math.min(cap, before + left)
      if (before + left > cap) console.info(`[ttl] workers: ${b.type} #${b.b} buffer full, ${before + left - cap} ${item} lost`)
      ctx.full = true
    }
  },

  flush(ctx, b, job) {
    var self = this
    Object.keys(b.buf || {}).forEach(item => {
      var n = Number(b.buf[item] || 0)
      if (n <= 0) {
        delete b.buf[item]
        return
      }
      var left = n
      if (job.to === 'granary') left -= self.putIn(ctx.granary, item, left)
      if (left > 0) left -= self.putIn(ctx.warehouse, item, left)
      if (left > 0) left -= self.putIn(ctx.own, item, left)
      if (left > 0) b.buf[item] = left
      else delete b.buf[item]
    })
  },

  // One fed worker's day: {out {item: n}, lack [text], units}.
  work(server, key, s, b, job, nf, ctx) {
    if (typeof TtlStudies !== 'undefined') job = TtlStudies.regional(server, s, job) // CL5: the region's crops ([food.region])
    var res = { out: {}, lack: [], units: 0 }
    var f = nf.f * (0.5 + Number(s.happiness || 0) / 100)
    f *= 1 + this.num(this.conf().level_step, 0.1) * (this.levelOf(server, b) - 1)
    if (job.tool && job.tool.length) {
      var tool = this.findTool(ctx.own, job.tool.map(String))
      if (tool) this.wear(tool)
      else {
        f *= this.num(this.conf().tool_missing, 0.5)
        res.lack.push(`a tool (${job.tool.map(g => String(g).replace(/^\*_?/, '').replace(/^minecraft:/, '').replace(/_/g, ' ')).join(' or ')})`)
      }
    }
    this.mults.forEach(fn => {
      try {
        var m = Number(fn(server, key, s, b, job))
        if (isFinite(m) && m >= 0) f *= m
      } catch (e) {
        console.error(`[ttl] workers: an output multiplier failed: ${e}`)
      }
    })
    if (!b.carry) b.carry = {}
    var self = this
    if (job.output) {
      Object.keys(job.output).forEach(item => {
        var raw = Number(job.output[item]) * f + Number(b.carry[item] || 0)
        var n = Math.floor(raw + 1e-9)
        b.carry[item] = Math.round((raw - n) * 1000) / 1000
        if (n <= 0) return
        self.deliver(ctx, b, job, item, n)
        res.out[item] = n
        res.units += n
      })
      return res
    }
    var rawB = this.num(job.per_day, 1) * f + Number(b.carry.batch || 0)
    var batches = Math.floor(rawB + 1e-9)
    b.carry.batch = Math.round((rawB - batches) * 1000) / 1000
    var short = ''
    for (var i = 0; i < batches; i++) {
      var r = null
      ;(job.recipes || []).forEach(id => {
        if (r) return
        var rc = self.recipe(id)
        if (!rc) return
        var ok = Object.keys(rc.input || {}).every(it => self.countIn(ctx.own, it) + self.countIn(ctx.warehouse, it) >= Number(rc.input[it]))
        if (ok) r = rc
      })
      if (!r) {
        var first = this.recipe((job.recipes || [])[0])
        short = first ? Object.keys(first.input || {}).map(it => `${first.input[it]} ${self.shortName(it)}`).join(', ') : 'inputs'
        b.carry.batch = 0
        break
      }
      Object.keys(r.input || {}).forEach(it => {
        var need = Number(r.input[it])
        need -= self.takeFrom(ctx.own, it, need)
        if (need > 0) self.takeFrom(ctx.warehouse, it, need)
      })
      Object.keys(r.output || {}).forEach(it => {
        self.deliver(ctx, b, job, it, Number(r.output[it]))
        res.out[it] = Number(res.out[it] || 0) + Number(r.output[it])
        res.units += Number(r.output[it])
      })
    }
    if (short) res.lack.push(`inputs (${short})`)
    return res
  },

  outText(out) {
    var self = this
    return Object.keys(out).map(k => `${out[k]} ${self.shortName(k)}`).join(', ')
  },

  // The weekly wage of hired hands (the first run of an economy week): from the treasury, a sink; unpaid hands leave.
  wages(server, all, key, force) {
    var r = all[key]
    if (!r) return
    var wk = TtlEcon.weekKey()
    var hands = []
    ;(r.list || []).forEach(s => (s.buildings || []).forEach(b => { if (b.worker && b.worker.kind === 'hired') hands.push({ s: s, b: b }) }))
    if (!hands.length) {
      r.wageWk = wk
      return
    }
    if (!force && r.wageWk === wk) return
    r.wageWk = wk
    var wage = TtlEcon.amount(this.conf().wage || { silver: 5 })
    var nall = TtlNations.all(server)
    var nat = nall[key]
    var paid = 0
    var self = this
    hands.forEach(h => {
      if (Number(nat.treasury || 0) >= wage) {
        nat.treasury = Number(nat.treasury || 0) - wage
        paid += wage
      } else {
        var who = h.b.worker.name
        delete h.b.worker
        h.b.lack = ['no worker']
        TtlSettle.log(h.s, `${who} left the ${self.title(h.b)}: no wage`)
        console.info(`[ttl] workers: ${who} left the ${h.b.type} #${h.b.b} of ${h.s.name}: the treasury could not pay`)
        try {
          if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, key, 'output', { place: h.s.name, what: `${who} left the ${self.title(h.b)}: the treasury could not pay the wage` }, { urgent: true })
        } catch (e) {
          console.warn(`[ttl] workers: ledger line failed: ${e}`)
        }
      }
    })
    TtlNations.save(server, nall)
    if (paid > 0) TtlEcon.note(server, 'sink', paid, 'settle:wages')
    console.info(`[ttl] workers: ${nat.name} paid ${paid} bronze in wages (${hands.length} hired)`)
  },

  // Roster entries posted to a building that no longer holds them go back to the retinue.
  sweepPosts(server, all, key) {
    var self = this
    var ok = {}
    ;((all[key] || {}).list || []).forEach(s => (s.buildings || []).forEach(b => {
      if (b.worker && b.worker.kind === 'sub') ok[`${b.worker.sid}|${self.post(s, b)}`] = true
    }))
    TtlNations.membersOf(key).map(String).forEach(u => {
      var rec = TtlSub.record(server, u)
      var dirty = false
      rec.list.forEach(x => {
        if (String(x.post || '').indexOf('worker:') !== 0 || ok[`${x.id}|${x.post}`]) return
        x.post = 'retinue'
        x.postAt = Date.now()
        dirty = true
        console.info(`[ttl] workers: #${x.id} ${x.tname} has no building any more: back to the retinue`)
      })
      if (dirty) TtlSub.save(server, u, rec)
    })
  },

  runSettlement(server, key, s, nf, all, day) {
    var self = this
    var granary = this.storeOf(server, all, key, s, 'granary')
    var warehouse = this.storeOf(server, all, key, s, 'warehouse')
    if (!warehouse.length) warehouse = this.storeOf(server, all, key, null, 'warehouse')
    s.food = s.food || {}
    s.food.bank = Number(s.food.bank || 0)
    s.food.btier = 0
    if (typeof TtlStudies !== 'undefined') s.food.kinds = TtlStudies.foodKinds(granary) // CL5: food diversity (settle.js part `variety`)
    var fed = 0
    var unfed = 0
    var tier = 0
    var made = {}
    var units = 0
    var idle = []
    var list = (s.buildings || []).filter(b => self.jobFor(b.type)).sort((p, q) => {
      var cp = self.jobFor(p.type).output ? 0 : 1
      var cq = self.jobFor(q.type).output ? 0 : 1
      return cp - cq || Number(p.b) - Number(q.b)
    })
    list.forEach(b => {
      var job = self.jobFor(b.type)
      var why = self.check(server, s, b)
      if (why === 'gone') {
        if (b.worker) {
          console.info(`[ttl] workers: ${b.worker.name} no longer works the ${b.type} #${b.b} of ${s.name}`)
          TtlSettle.log(s, `${b.worker.name} no longer works the ${self.title(b)}`)
          delete b.worker
        }
        b.lack = ['no worker']
        b.last = { day: day, out: {}, why: 'no worker' }
        return
      }
      var own = self.chests(server, b)
      var ctx = { granary: granary, warehouse: warehouse, own: own || [], full: false }
      if (own === null) {
        b.lack = ['its chunks could not be reached']
        b.last = { day: day, out: {}, why: 'unreachable' }
        return
      }
      self.flush(ctx, b, job)
      if (why) {
        b.lack = [why]
        b.last = { day: day, out: {}, why: why }
        return
      }
      var t = self.eat(s, granary)
      if (!t) {
        unfed++
        b.lack = ['food (the Granary is empty)']
        b.last = { day: day, out: {}, why: 'unfed' }
        idle.push(`${self.title(b)} idle: no food`)
        return
      }
      fed++
      tier = Math.max(tier, t)
      var res = self.work(server, key, s, b, job, nf, ctx)
      b.worker.days = Number(b.worker.days || 0) + 1
      if (ctx.full) res.lack.push('room (its chests are full)')
      b.lack = res.lack
      b.last = { day: day, out: res.out, why: '' }
      units += res.units
      if (res.units) made[self.title(b)] = self.outText(res.out)
      else if (res.lack.length) idle.push(`${self.title(b)} idle: no ${res.lack[0]}`)
      console.info(`[ttl] workers: ${s.name} ${b.type} #${b.b} (${b.worker.name}): ${self.outText(res.out) || 'nothing'} (x${Math.round(nf.f * 1000) / 1000}${res.lack.length ? `; lacks ${res.lack.join(', ')}` : ''})`)
    })
    s.food.fed = fed
    s.food.unfed = unfed
    s.food.tier = tier
    s.food.day = day
    s.food.units = Math.round((s.food.bank + this.foodUnits(granary)) * 10) / 10
    return { units: units, made: made, idle: idle }
  },

  // The `workers` step of world_day.
  daily(server) {
    var all = TtlSettle.readAll(server)
    var nations = TtlNations.all(server)
    var self = this
    var day = TtlDay.index(Date.now())
    Object.keys(all).forEach(key => {
      if (!nations[key]) return
      try {
        self.loads = self.num(self.conf().chunk_loads, 64)
        self.wages(server, all, key, false)
        var nf = self.natFactor(server, key)
        var total = 0
        ;((all[key] || {}).list || []).forEach(s => {
          if (!(s.buildings || []).some(b => self.jobFor(b.type))) return
          var r = self.runSettlement(server, key, s, nf, all, day)
          total += r.units
          var made = Object.keys(r.made).map(k => `${k} ${r.made[k]}`)
          var what = made.concat(r.idle).join(' · ')
          if (what) self.ledger(server, key, s, what)
        })
        TtlSettle.saveAll(server, all)
        self.sweepPosts(server, all, key)
        if (total > 0 && typeof TtlObjectives !== 'undefined') {
          try {
            TtlObjectives.count(server, key, 'produce', total)
          } catch (e) {
            console.error(`[ttl] workers: objective count failed: ${e}`)
          }
        }
        if (total > 0 || nf.f < 1) console.info(`[ttl] workers: ${nations[key].name} made ${total} units (away ${nf.away}, regency ${nf.regency})`)
      } catch (e) {
        console.error(`[ttl] workers: the day of ${key} failed: ${e}`)
      }
    })
  },

  // One `output` line per settlement for members not online (A9 merges a day's line per key).
  ledger(server, key, s, what) {
    if (typeof TtlAway === 'undefined') return
    TtlNations.membersOf(key).map(String).forEach(u => {
      if (TtlSub.online(server, u)) return
      try {
        TtlAway.note(server, u, 'output', { place: s.name, what: what }, { key: `output:${key}:${s.n}` })
      } catch (e) {
        console.warn(`[ttl] workers: ledger line failed: ${e}`)
      }
    })
  },

  // ---- display -------------------------------------------------------------------------------------------------------------

  lines(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => {
      var ws = (s.buildings || []).filter(b => self.jobFor(b.type))
      if (!ws.length) return
      var f = s.food || {}
      out.push(`  ${s.name}: ${self.workersOf(s).length}/${self.cap(s)} workers · meals in store ${Number(f.units || 0)} · last day fed ${Number(f.fed || 0)}, unfed ${Number(f.unfed || 0)}`)
      ws.forEach(b => {
        var w = b.worker
        var last = b.last || {}
        var buf = Object.keys(b.buf || {}).map(k => `${b.buf[k]} ${self.shortName(k)}`).join(', ')
        out.push(`    #${b.b} ${self.title(b)} (${self.jobFor(b.type).title}): ${w ? `${w.name}${w.kind === 'sub' ? ` #${w.sid}` : ''}, level ${self.levelOf(server, b)}` : 'no worker'} · last ${self.outText(last.out || {}) || last.why || '-'}${buf ? ` · waiting ${buf}` : ''}`)
      })
    })
    return out.length ? out : ['  no production buildings (register a farm, a lodge, a mine... and put a worker in it)']
  },

  needLines(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => {
      var f = s.food || {}
      if (Number(f.unfed || 0) > 0) out.push(`  ${s.name}: the Granary ran out (${f.unfed} unfed)`)
    })
    this.needs(server, key).forEach(n => out.push(`  ${n.s} #${n.b} ${(TtlSettle.type(n.type) || { title: n.type }).title}: ${n.what}`))
    return out.length ? out : ['  nothing: every worker has what it needs']
  }
}

TtlDay.step(22, 'workers', (server, day) => TtlWorkers.daily(server))

ServerEvents.loaded(event => {
  try {
    var bad = []
    var ids = {}
    TtlWorkers.jobs().forEach(j => Object.keys(j.output || {}).forEach(k => { ids[k] = 1 }))
    ;((TtlData.settle || {}).recipe || []).forEach(r => Object.keys(r.input || {}).concat(Object.keys(r.output || {})).forEach(k => { ids[k] = 1 }))
    TtlWorkers.foods().forEach(f => { ids[String(f.item)] = 1 })
    Object.keys(ids).forEach(k => { if (!Item.exists(k)) bad.push(k) })
    if (bad.length) console.error(`[ttl] workers: unknown item ids in settle.toml: ${bad.join(', ')}`)
  } catch (e) {
    console.error(`[ttl] workers: item check failed: ${e}`)
  }
})

// Players (Life 2, nation members; at a Build Desk of the settlement where it says so):
//   /ttl settle workers                              workers, levels, the last day's output and what waits in buffers
//   /ttl settle needs                                the Needs board: what each worker lacked at the last run
//   /ttl settle worker assign <building> <id>        post your own subordinate to a production building (at a desk)
//   /ttl settle worker hire <building>               the owner hires a hand (treasury; weekly wage) (at a desk)
//   /ttl settle worker clear <building>              the owner or the subordinate's soul frees the worker (at a desk)
// Ops: /ttl settle worker test <player> daily | wages | lvl <building> <days>
//      /ttl settle worker expect <player> worker <building> none|sub|hired | last <building> <n> | made <building> <item> <n> |
//        chest <building> <item> <n> | warehouse <item> <n> | granary <item> <n> | buffer <building> <item> <n> | tool <building>
//        <damage> | lack <building> <word>|none | fed <n> | unfed <n> | level <building> <n> | days <n> | needs <n> |
//        try assign <building> <id> ok|<reason> | try hire <building> ok|<reason>
//   (<building> = its number or type in the player's first settlement; <reason> = the first word of the refusal)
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
      console.info(`[ttl] workers: command refused: ${e}`)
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
      console.info(`[ttl] workers: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.require(s, p)
    if (a[1] === 'daily') TtlWorkers.daily(s)
    else if (a[1] === 'wages') {
      var all = TtlSettle.readAll(s)
      TtlWorkers.wages(s, all, n.key, true)
      TtlSettle.saveAll(s, all)
    } else if (a[1] === 'lvl') {
      var al = TtlSettle.readAll(s)
      var first = TtlSettle.rec(al, n.key).list[0]
      var b = first ? TtlWorkers.bref(first, a[2]) : null
      if (!b || !b.worker) throw `no worker at ${a[2]}`
      b.worker.days = Number(a[3])
      TtlSettle.saveAll(s, al)
    } else throw 'settle worker test <player> daily | wages | lvl <building> <days>'
    say(ctx, `workers: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var n = TtlNations.of(s, p)
    var first = n ? TtlSettle.of(s, n.key)[0] : null
    var bld = () => {
      var b = first ? TtlWorkers.bref(first, a[2]) : null
      if (!b) throw `no building ${a[2]}`
      return b
    }
    var withChests = fn => {
      TtlWorkers.loads = 8
      var all = TtlSettle.readAll(s)
      var out = fn(all)
      TtlSettle.saveAll(s, all)
      return out
    }
    var got
    var f = a[1]
    if (f === 'worker') {
      var w = bld().worker
      got = w ? String(w.kind) : 'none'
    } else if (f === 'last') {
      var last = bld().last || {}
      got = String(Object.keys(last.out || {}).reduce((t, k) => t + Number(last.out[k]), 0))
    } else if (f === 'made') got = String(Number(((bld().last || {}).out || {})[a[3]] || 0))
    else if (f === 'chest') {
      var b0 = bld()
      got = String(withChests(all => {
        var b1 = TtlWorkers.bref(TtlSettle.rec(all, n.key).list[0], b0.b)
        return TtlWorkers.countIn(TtlWorkers.chests(s, b1) || [], a[3])
      }))
    } else if (f === 'warehouse' || f === 'granary') got = String(withChests(all => TtlWorkers.countIn(TtlWorkers.storeOf(s, all, n.key, null, f), a[2])))
    else if (f === 'buffer') got = String(Number((bld().buf || {})[a[3]] || 0))
    else if (f === 'tool') {
      var bt = bld()
      got = String(withChests(all => {
        var b2 = TtlWorkers.bref(TtlSettle.rec(all, n.key).list[0], bt.b)
        var t = TtlWorkers.findTool(TtlWorkers.chests(s, b2) || [], (TtlWorkers.jobFor(b2.type).tool || []).map(String))
        return t ? Number(t.st.getDamageValue()) : -1
      }))
    } else if (f === 'lack') {
      var lk = bld().lack || []
      got = lk.length ? (lk.some(x => String(x).indexOf(want) >= 0) ? want : String(lk[0]).split(' ')[0]) : 'none'
    } else if (f === 'fed') got = String(Number(((first || {}).food || {}).fed || 0))
    else if (f === 'unfed') got = String(Number(((first || {}).food || {}).unfed || 0))
    else if (f === 'level') got = String(TtlWorkers.levelOf(s, bld()))
    else if (f === 'days') got = String(n ? TtlWorkers.granaryDays(s, n.key) : 0)
    else if (f === 'needs') got = String(n ? TtlWorkers.needs(s, n.key).length : 0)
    else if (f === 'try') {
      try {
        if (a[2] === 'assign') TtlWorkers.assign(s, p, a[3], a[4])
        else if (a[2] === 'hire') TtlWorkers.hire(s, p, a[3])
        else throw 'try assign|hire'
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] workers: refused: ${e}`)
        got = reason(e)
      }
    } else throw 'settle worker expect <player> worker|last|made|chest|warehouse|granary|buffer|tool|lack|fed|unfed|level|days|needs|try ...'
    if (got !== want) throw `workers ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `workers ${a.join(' ')} as expected`)
    return 1
  }

  var wordsArgs = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)

  event.register(Commands.literal('ttl').then(Commands.literal('settle')
    .then(Commands.literal('workers').executes(own((ctx, p) => {
      var s = server(ctx)
      var nat = TtlNations.require(s, p)
      p.tell(Text.gold(`Workers of ${nat.rec.name}:`))
      TtlWorkers.lines(s, nat.key).forEach(l => p.tell(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('needs').executes(own((ctx, p) => {
      var s = server(ctx)
      var nat = TtlNations.require(s, p)
      p.tell(Text.gold(`Needs board of ${nat.rec.name}:`))
      TtlWorkers.needLines(s, nat.key).forEach(l => p.tell(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('worker')
      .then(Commands.literal('assign').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var w = wordsArgs(ctx)
        if (w.length < 2) throw 'assign <building> <id>'
        var r = TtlWorkers.assign(server(ctx), p, w[0], w[1])
        p.tell(Text.green(`${r.name} goes to work.`))
        return 1
      }))))
      .then(Commands.literal('hire').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlWorkers.hire(server(ctx), p, wordsArgs(ctx)[0])
        p.tell(Text.green(`You hired ${r.name}. The wage of ${TtlEcon.text(TtlEcon.amount(TtlWorkers.conf().wage || { silver: 5 }))} a week comes from the treasury.`))
        return 1
      }))))
      .then(Commands.literal('clear').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlWorkers.clear(server(ctx), p, wordsArgs(ctx)[0])
        p.tell(Text.gray(`${r.name} stops work.`))
        return 1
      }))))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})

// GD-T13c (nations/duties.js): this package owns the duties `feed` (the Granaries under [nation] feed_open_days of meals, done at
// feed_done_days) and `fill_need` (a Needs board line for a tool or inputs: done when the tool is in the building's chests).
if (typeof TtlDuties !== 'undefined') {
  TtlDuties.trigger('feed', {
    open: (server, key) => { var d = TtlWorkers.granaryDays(server, key); return d < TtlDuties.num(TtlDuties.conf().feed_open_days, 2) ? [{ ref: 'granary', what: `the Granary holds ${d} days of meals` }] : [] },
    done: (server, key, row) => TtlWorkers.granaryDays(server, key) >= TtlDuties.num(TtlDuties.conf().feed_done_days, 3)
  })
  TtlDuties.trigger('fill_need', {
    open: (server, key) => TtlWorkers.needs(server, key).filter(x => /^(a tool|inputs)/.test(x.what)).map(x => ({ ref: `${x.n}.${x.b}:${x.what}`, what: `${x.s}, ${x.type} #${x.b} lacks ${x.what}` })),
    done: (server, key, row) => TtlWorkers.needMet(server, key, row.ref)
  })
}
