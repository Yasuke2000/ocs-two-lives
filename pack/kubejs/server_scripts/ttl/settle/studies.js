// priority: 52
// Studies, petitions, regional food and coach rides (CL5, world/build/COLONY_LITE.md §1.1-1.4 and §3, world/build/
// ECONOMY_POLITICS_DESIGN.md §8.1a; knobs design/data/settle.toml [studies] [[study]] [petitions] [[petition]] [food] [coach]).
// Kept small on purpose: 15 studies, never a second tech tree beside Create.
//   Studies    `/ttl settle study start <id>` (the owner, at a Build Desk of a settlement with a registered Library): the study's
//              tier (the desk's settlement), its `requires`, at most [studies] max_open running (+ finished studies' `open`),
//              `cost` from the treasury (a sink) and `items` from that settlement's Library chests, then the nation's Warehouse
//              (all or nothing). It runs `days` real days on a TtlDay timer (kind `study`, id study.<nation>.<id>): a restart
//              keeps it, nobody needs to be online. Finished: members are told (an away `site` line for those offline) and its
//              effects hold for the nation: templates whose `study` names it (CL2 site.js +line: TtlStudies.templateRefusal),
//              `level3` building types (every level 3 template needs one), `mult` per job family (TtlWorkers.mult), `warning`
//              seconds on a raid's horn (CL4 defence.js +line), `open` (one more study at once), `coach` (the fare x).
//              `/ttl settle study cancel <id>` (the owner) refunds nothing.
//   Petitions  The `petitions` step of world_day (order 25): per settlement with a registered building, untaken petitions older
//              than expire_days go, per_day new ones are posted (at most max_open). A member takes one at a desk of the
//              settlement (`/ttl settle petition take <n>`): a TtlSide job (fetch: `/ttl settle petition turnin` or `/ttl sidequest
//              turnin` hands the items in; cull: kill `count` of `entity`), one taker at a time. Done (TtlSide.listen
//              'petition'): the settlement + happiness for happiness_days (all petitions at most happiness_cap; settle.js +line
//              part `petition`), the taker + merit (economy.toml [merit] weekly cap) and + guild points. No coins. Failed or
//              abandoned: back on the board.
//   Food       A settlement's canon region (TtlEvents.regionAt at its Town Hall, cached as s.region) replaces the `output` of the
//              jobs [food.region.<letter>] names (workers.js +line in work()). At the `workers` step the distinct [[upkeep.food]]
//              items in the settlement's Granary are counted (workers.js +line: s.food.kinds); settle.js +line happiness part
//              `variety` = [food] variety[kinds].
//   Coach      `/ttl settle coach <settlement>` (a Life 2 member at a Build Desk of a settlement of their nation, both
//              settlements of [coach] min_tier+, the destination of the nation or an ally): only when both Town Halls lie within
//              the road graph's link radius of roads that join (life/road_charter.js graph + reach). The fare = base + per_100
//              per 100 blocks (the road distance, at least the straight line) x the study `coach`, checked at the start and paid
//              from the purse on arrival (a sink); after delay_seconds within max_move blocks the rider is set down beside the
//              destination's Town Hall. Rides wait in memory (a /reload or restart drops them, nothing is charged).
// API: TtlStudies.isDone(server, key, id) · effects(server, key) · multFor(server, key, job) · raidWarning(server, key)
//      · templateRefusal(server, key, template) · start(server, player, id) · cancel(server, player, id) · finish(server, key, id)
//      · petitionHappiness(s) · varietyHappiness(s) · foodKinds(granary containers) · regional(server, s, job) · link(server, a, b)
// Server persistentData `ttl.studies` (JSON {nationKey: {done: {id: ms}, open: {id: {s, by, at, until, tid}}, log: [[ms, text]]}}).
// Inside a settlement of `ttl.settle`: s.pet = {seq, list: [{n, id, posted, taker, tname, key, took}], bonus: [[until, h]]},
// s.region (the canon letter or ''), s.food.kinds (workers.js).
const TtlStudies = {
  KEY: 'ttl.studies',
  D: 86400000,
  rides: {},

  conf() {
    return TtlData.settle || {}
  },

  sc() {
    return this.conf().studies || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  list() {
    return this.conf().study || []
  },

  study(id) {
    var out = null
    this.list().forEach(x => { if (String(x.id) === String(id)) out = x })
    return out
  },

  // ---- the record --------------------------------------------------------------------------------------------------------

  read(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] studies: record unreadable, starting empty: ${e}`)
      return {}
    }
  },

  save(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  rec(v, key) {
    var r = v[key]
    if (!r || typeof r !== 'object') r = v[key] = {}
    if (!r.done || typeof r.done !== 'object') r.done = {}
    if (!r.open || typeof r.open !== 'object') r.open = {}
    if (!Array.isArray(r.log)) r.log = []
    return r
  },

  log(r, text) {
    r.log.push([Date.now(), String(text)])
    var max = this.num(this.sc().log_size, 20)
    if (r.log.length > max) r.log = r.log.slice(-max)
  },

  doneOf(server, key) {
    var r = this.read(server)[key]
    return r && r.done ? r.done : {}
  },

  isDone(server, key, id) {
    return !!this.doneOf(server, key)[String(id)]
  },

  tid(key, id) {
    return `study.${key}.${id}`
  },

  // ---- effects -----------------------------------------------------------------------------------------------------------

  familyOf(jobId) {
    var fam = this.sc().families || {}
    var out = ''
    Object.keys(fam).forEach(f => { if ((fam[f] || []).map(String).indexOf(String(jobId)) >= 0) out = f })
    return out
  },

  // {mult: {family: x}, warning, open, coach, level3: [types]} over the nation's finished studies.
  effects(server, key) {
    var done = this.doneOf(server, key)
    var out = { mult: {}, warning: 0, open: 0, coach: 1, level3: [] }
    var self = this
    Object.keys(done).forEach(id => {
      var st = self.study(id)
      if (!st) return
      Object.keys(st.mult || {}).forEach(f => { out.mult[f] = (out.mult[f] || 1) * self.num(st.mult[f], 1) })
      out.warning += self.num(st.warning, 0)
      out.open += self.num(st.open, 0)
      out.coach *= self.num(st.coach, 1)
      ;(st.level3 || []).forEach(t => { if (out.level3.indexOf(String(t)) < 0) out.level3.push(String(t)) })
    })
    return out
  },

  // workers.js mult hook: the job family's study multiplier.
  multFor(server, key, job) {
    var f = this.familyOf(job.id)
    if (!f) return 1
    var m = this.effects(server, key).mult[f]
    return m ? Math.round(m * 10000) / 10000 : 1
  },

  // defence.js +line: seconds added to a raid's horn.
  raidWarning(server, key) {
    return this.effects(server, key).warning
  },

  maxOpen(server, key) {
    return this.num(this.sc().max_open, 1) + this.effects(server, key).open
  },

  // site.js +line: '' or "study: ..." when a template needs a study the nation has not finished.
  templateRefusal(server, key, t) {
    if (!t) return ''
    var done = this.doneOf(server, key)
    if (t.study && !done[String(t.study)]) {
      var st = this.study(t.study)
      return `study: the ${t.title} needs the study ${st ? st.title : t.study} (/ttl settle study)`
    }
    if (Number(t.level) >= 3) {
      var b = String(t.building)
      var self = this
      var ok = Object.keys(done).some(id => ((self.study(id) || {}).level3 || []).map(String).some(x => x === b || x === '*'))
      if (!ok) {
        var need = this.list().filter(x => (x.level3 || []).map(String).some(y => y === b || y === '*')).map(x => x.title)
        return `study: a level 3 ${b} needs the study ${need.join(' or ') || '(none listed)'} (/ttl settle study)`
      }
    }
    return ''
  },

  // ---- starting and finishing a study -----------------------------------------------------------------------------------

  libraries(s) {
    var type = String(this.sc().building || 'library')
    return (s.buildings || []).filter(b => String(b.type) === type)
  },

  // The study's cost check at a desk: {nat, s, st, fee} or throws "<reason>: text".
  check(server, player, id) {
    var st = this.study(id)
    if (!st) throw `study: no study ${id} (/ttl settle study)`
    if (TtlLife.phase(player) !== 'life2') throw 'life2: studies are for souls in their second life'
    var at = TtlSettle.deskAt(server, player)
    var nat = TtlNations.requireOwner(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    if (!this.libraries(at.s).length) throw `library: ${at.s.name} has no Library (register one: /ttl settle register library ...)`
    var tier = TtlSettle.tierOf(at.s)
    if (TtlSettle.tierIndex(tier) < TtlSettle.tierIndex(st.tier || 'hamlet')) throw `tier: ${st.title} needs a ${st.tier} (${at.s.name} is a ${tier})`
    var r = this.rec(this.read(server), nat.key)
    if (r.done[st.id]) throw `done: ${nat.rec.name} has finished ${st.title}`
    if (r.open[st.id]) throw `open: ${st.title} is under way`
    var miss = (st.requires || []).filter(x => !r.done[String(x)]).map(x => (this.study(x) || { title: x }).title)
    if (miss.length) throw `requires: ${st.title} needs ${miss.join(', ')} first`
    var max = this.maxOpen(server, nat.key)
    if (Object.keys(r.open).length >= max) throw `busy: ${nat.rec.name} runs ${max} stud${max === 1 ? 'y' : 'ies'} at once`
    var fee = TtlEcon.amount(st.cost || {})
    var tre = Number(TtlNations.all(server)[nat.key].treasury || 0)
    if (tre < fee) throw `funds: ${st.title} costs ${TtlEcon.text(fee)} from the treasury (it holds ${TtlEcon.text(tre)})`
    return { nat: nat, s: at.s, st: st, fee: fee }
  },

  // The Library chests of the settlement and the nation's Warehouses: {all, lib, wh}.
  stores(server, key, sn) {
    TtlWorkers.loads = TtlWorkers.num(TtlWorkers.conf().chunk_loads, 64)
    var all = TtlSettle.readAll(server)
    var s = TtlSettle.rec(all, key).list.filter(x => Number(x.n) === Number(sn))[0]
    var lib = []
    if (s) this.libraries(s).forEach(b => (TtlWorkers.chests(server, b) || []).forEach(be => lib.push(be)))
    return { all: all, lib: lib, wh: TtlWorkers.storeOf(server, all, key, null, 'warehouse') }
  },

  missingItems(st, store) {
    var out = []
    Object.keys(st.items || {}).forEach(it => {
      var have = TtlWorkers.countIn(store.lib, it) + TtlWorkers.countIn(store.wh, it)
      if (have < Number(st.items[it])) out.push(`${Number(st.items[it]) - have} ${TtlWorkers.shortName(it)}`)
    })
    return out
  },

  start(server, player, id) {
    var g = this.check(server, player, id)
    var st = g.st
    var store = this.stores(server, g.nat.key, g.s.n)
    var miss = this.missingItems(st, store)
    if (miss.length) throw `items: ${st.title} still needs ${miss.join(', ')} (in the Library's chests or the Warehouse)`
    Object.keys(st.items || {}).forEach(it => {
      var need = Number(st.items[it])
      need -= TtlWorkers.takeFrom(store.lib, it, need)
      if (need > 0) TtlWorkers.takeFrom(store.wh, it, need)
    })
    TtlSettle.saveAll(server, store.all)
    var nall = TtlNations.all(server)
    nall[g.nat.key].treasury = Number(nall[g.nat.key].treasury || 0) - g.fee
    TtlNations.save(server, nall)
    if (g.fee > 0) TtlEcon.note(server, 'sink', g.fee, 'settle:study')
    var now = Date.now()
    var dur = Math.round(this.num(st.days, 1) * this.D)
    var tid = this.tid(g.nat.key, st.id)
    var v = this.read(server)
    var r = this.rec(v, g.nat.key)
    r.open[st.id] = { s: Number(g.s.n), by: String(player.username), at: now, until: now + dur, tid: tid }
    this.log(r, `${st.title} begun at ${g.s.name} by ${player.username}`)
    this.save(server, v)
    TtlDay.timer(server, tid, now, dur, 'study', { key: g.nat.key, id: String(st.id) })
    console.info(`[ttl] studies: ${g.nat.rec.name} began ${st.id} at ${g.s.name} (${g.fee} bronze, ${Object.keys(st.items || {}).length} item kinds, ${st.days} days, by ${player.username})`)
    TtlNations.tell(server, g.nat.key, `${g.s.name}: the scholars begin ${st.title} (${st.days} day${Number(st.days) === 1 ? '' : 's'}).`)
    return { st: st, s: g.s, fee: g.fee, until: now + dur }
  },

  cancel(server, player, id) {
    var nat = TtlNations.requireOwner(server, player)
    var v = this.read(server)
    var r = this.rec(v, nat.key)
    var o = r.open[String(id)]
    if (!o) throw `none: no study ${id} under way`
    delete r.open[String(id)]
    this.log(r, `${(this.study(id) || { title: id }).title} given up by ${player.username}`)
    this.save(server, v)
    TtlDay.cancel(server, o.tid)
    console.info(`[ttl] studies: ${nat.rec.name} gave up ${id} (${player.username})`)
    return o
  },

  // The timer's end (or the ops hook): the study is finished for the nation.
  finish(server, key, id, why) {
    var v = this.read(server)
    var r = this.rec(v, key)
    var o = r.open[String(id)]
    var st = this.study(id) || { id: id, title: id }
    if (!o && !why) return false
    if (o) delete r.open[String(id)]
    r.done[String(id)] = Date.now()
    this.log(r, `${st.title} finished`)
    this.save(server, v)
    var nat = TtlNations.all(server)[key]
    var nname = nat ? nat.name : key
    console.info(`[ttl] studies: ${nname} finished ${id} (${why || 'timer'})`)
    if (!nat) return true
    var what = this.effectText(st)
    TtlNations.tell(server, key, `The study ${st.title} is finished${what ? `: ${what}` : ''}.`)
    if (typeof TtlAway !== 'undefined') {
      try {
        TtlNations.membersOf(key).forEach(u => {
          if (TtlSub.online(server, String(u))) return
          TtlAway.note(server, String(u), 'site', { place: nname, what: `the study ${st.title} is finished` }, { key: `study:${key}:${id}` })
        })
      } catch (e) {
        console.error(`[ttl] studies: away note failed: ${e}`)
      }
    }
    return true
  },

  effectText(st) {
    var out = []
    var tpl = ((this.conf().template) || []).filter(t => String(t.study) === String(st.id)).map(t => t.title)
    if (tpl.length) out.push(`${tpl.join(', ')} can be built`)
    if ((st.level3 || []).length) out.push(`level 3 for ${st.level3.join(', ')}`)
    Object.keys(st.mult || {}).forEach(f => out.push(`${f} output x${st.mult[f]}`))
    if (st.warning) out.push(`raid warning +${st.warning} s`)
    if (st.open) out.push(`+${st.open} study at once`)
    if (st.coach && Number(st.coach) !== 1) out.push(`coach fares x${st.coach}`)
    return out.join(', ')
  },

  lines(server, key) {
    var r = this.rec(this.read(server), key)
    var self = this
    var now = Date.now()
    var out = []
    var done = Object.keys(r.done).map(id => (self.study(id) || { title: id }).title)
    out.push(`Finished: ${done.join(', ') || 'none'}`)
    Object.keys(r.open).forEach(id => {
      var o = r.open[id]
      out.push(`Under way: ${(self.study(id) || { title: id }).title}, ${Math.max(0, Math.ceil((Number(o.until) - now) / 3600000))} h left`)
    })
    out.push(`Studies at once: ${Object.keys(r.open).length}/${this.maxOpen(server, key)}`)
    this.list().forEach(st => {
      if (r.done[st.id] || r.open[st.id]) return
      var miss = (st.requires || []).filter(x => !r.done[String(x)])
      var items = Object.keys(st.items || {}).map(it => `${st.items[it]} ${TtlWorkers.shortName(it)}`).join(', ')
      out.push(`  ${st.id}: ${st.title} (${st.family}, ${st.tier}+, ${st.days} d) · ${TtlEcon.text(TtlEcon.amount(st.cost || {}))} + ${items} · ${self.effectText(st)}${miss.length ? ` · needs ${miss.join(', ')}` : ''}`)
    })
    return out
  },

  // ---- petitions ---------------------------------------------------------------------------------------------------------

  pc() {
    return this.conf().petitions || {}
  },

  prows() {
    return this.conf().petition || []
  },

  prow(id) {
    var out = null
    this.prows().forEach(x => { if (String(x.id) === String(id)) out = x })
    return out
  },

  pet(s) {
    if (!s.pet || typeof s.pet !== 'object') s.pet = {}
    if (!Array.isArray(s.pet.list)) s.pet.list = []
    if (!Array.isArray(s.pet.bonus)) s.pet.bonus = []
    s.pet.seq = Number(s.pet.seq || 0)
    return s.pet
  },

  post(s, row) {
    var P = this.pet(s)
    P.seq += 1
    var p = { n: P.seq, id: String(row.id), posted: Date.now(), taker: '', tname: '', key: '', took: 0 }
    P.list.push(p)
    TtlSettle.log(s, `petition #${p.n}: ${row.title}`)
    return p
  },

  // One settlement's board for the day: expired petitions go, new ones are posted.
  roll(s, now) {
    var c = this.pc()
    var P = this.pet(s)
    var exp = this.num(c.expire_days, 3) * this.D
    P.list = P.list.filter(p => (p.taker ? now - Number(p.took || 0) < 2 * exp : now - Number(p.posted) < exp))
    P.bonus = P.bonus.filter(b => Number(b[0]) > now)
    if (!(s.buildings || []).length) return 0
    var tier = TtlSettle.tierIndex(TtlSettle.tierOf(s))
    var posted = 0
    for (var i = 0; i < this.num(c.per_day, 1) && P.list.length < this.num(c.max_open, 3); i++) {
      var open = P.list.map(p => p.id)
      var pool = this.prows().filter(r => open.indexOf(String(r.id)) < 0 && TtlSettle.tierIndex(r.tier || 'hamlet') <= tier)
      if (!pool.length) break
      this.post(s, pool[Math.floor(Math.random() * pool.length)])
      posted++
    }
    return posted
  },

  // The `petitions` step of world_day (or one nation by the test hook).
  pdaily(server, onlyKey) {
    var all = TtlSettle.readAll(server)
    var nations = TtlNations.all(server)
    var now = Date.now()
    var self = this
    var n = 0
    Object.keys(all).forEach(key => {
      if (!nations[key] || (onlyKey && key !== onlyKey)) return
      ;(all[key].list || []).forEach(s => { n += self.roll(s, now) })
    })
    TtlSettle.saveAll(server, all)
    if (n) console.info(`[ttl] studies: ${n} petition${n === 1 ? '' : 's'} posted`)
    return n
  },

  // {all, s, p, row, key} of a petition by its TtlSide key, or null.
  byKey(server, sideKey) {
    var all = TtlSettle.readAll(server)
    var out = null
    Object.keys(all).forEach(key => (all[key].list || []).forEach(s => (((s.pet || {}).list) || []).forEach(p => {
      if (!out && p.key && p.key === String(sideKey)) out = { all: all, s: s, p: p, row: this.prow(p.id), key: key }
    })))
    return out
  },

  board(server, player) {
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var self = this
    var out = []
    this.pet(at.s).list.forEach(p => {
      var row = self.prow(p.id) || { title: p.id, kind: '?' }
      var what = row.kind === 'fetch' ? Object.keys(row.items || {}).map(it => `${row.items[it]} ${TtlWorkers.shortName(it)}`).join(', ') : `kill ${row.count} ${TtlWorkers.shortName(row.entity || '')}`
      var rw = row.reward || {}
      out.push(`  #${p.n} ${row.title}: ${what} · happiness +${rw.happiness || 0}, merit +${rw.merit || 0}, guild points +${rw.guild || 0}${p.taker ? ` · taken by ${p.tname}` : ''}`)
    })
    return { s: at.s, lines: out }
  },

  take(server, player, ref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: petitions are for souls in their second life'
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var all = TtlSettle.readAll(server)
    var s = TtlSettle.rec(all, at.nat.key).list.filter(x => Number(x.n) === Number(at.s.n))[0]
    var p = this.pet(s).list.filter(x => String(x.n) === String(ref).replace(/^#/, ''))[0]
    if (!p) throw `petition: no petition ${ref} on the board of ${s.name}`
    if (p.taker) throw `taken: ${p.tname} has taken that petition`
    var row = this.prow(p.id)
    if (!row) throw `petition: ${p.id} is no longer a petition`
    var key = `pet_${String(at.nat.key).slice(0, 8)}_${s.n}_${p.n}`
    var params = { id: `petition_${row.id}`, key: key, title: `${row.title} (${s.name})`, text: row.text, stage: false }
    if (row.kind === 'fetch') {
      params.items = row.items
      params.at = ''
    } else {
      params.entity = row.entity
      params.count = row.count
    }
    var r = TtlSide.start(server, player, row.kind, params)
    if (!r.ok) throw `side: ${r.error}`
    p.taker = TtlLife.uuid(player)
    p.tname = String(player.username)
    p.key = r.key
    p.took = Date.now()
    TtlSettle.saveAll(server, all)
    console.info(`[ttl] studies: ${player.username} took petition #${p.n} (${row.id}) of ${s.name}`)
    if (row.kind === 'fetch') player.tell(Text.gray('Bring the items to a Build Desk of the settlement: /ttl settle petition turnin.'))
    return { p: p, row: row, s: s }
  },

  // Hands in every petition fetch the soul carries the items for (at a desk of the nation).
  turnin(server, player) {
    TtlSettle.deskAt(server, player)
    var act = TtlSide.active(player)
    var n = 0
    Object.keys(act).forEach(key => {
      var rec = act[key]
      if (key.indexOf('pet_') !== 0 || rec.kind !== 'fetch') return
      var def = TtlSide.defOf(rec)
      if (!def || !TtlSide.hasItems(player, def.items || {})) return
      TtlSide.takeItems(server, player, def.items)
      if (TtlSide.complete(server, player, key, 'petition')) n++
    })
    return n
  },

  // TtlSide listener: a petition job ended.
  onSide(server, player, rec, outcome) {
    if (String(rec.key || '').indexOf('pet_') !== 0) return
    var f = this.byKey(server, rec.key)
    if (!f) return
    if (outcome === 'done') this.answered(server, player, f.all, f.s, f.p)
    else this.free(f.s, f.p, outcome)
    TtlSettle.saveAll(server, f.all)
  },

  free(s, p, why) {
    p.taker = ''
    p.tname = ''
    p.key = ''
    p.took = 0
    console.info(`[ttl] studies: petition #${p.n} of ${s.name} is back on the board (${why})`)
  },

  // A petition done: off the board, the rewards (the caller saves `all`).
  answered(server, player, all, s, p) {
    var P = this.pet(s)
    P.list = P.list.filter(x => x !== p)
    var rw = (this.prow(p.id) || {}).reward || {}
    var h = this.num(rw.happiness, 0)
    if (h) P.bonus.push([Date.now() + this.num(this.pc().happiness_days, 3) * this.D, h])
    TtlSettle.log(s, `petition #${p.n} (${p.id}) answered by ${player.username}`)
    var merit = this.addMerit(player, this.num(rw.merit, 0), s)
    var pts = this.addGuild(server, player, this.num(rw.guild, 0))
    console.info(`[ttl] studies: ${player.username} answered petition #${p.n} (${p.id}) of ${s.name}: happiness +${h}, merit +${merit}, guild points +${pts}`)
    player.tell(Text.green(`${s.name} thanks you: happiness +${h}, merit +${merit}, guild points +${pts}.`))
  },

  // The petition poll (every 10 s): a taken petition whose TtlSide job is gone from its online taker was answered (its id is in
  // the soul's done list since it was taken) or dropped. Catches what a listener missed (a TtlSide poll loop from an older
  // script load, a restart between the job and the listener).
  reconcile(server) {
    var all = TtlSettle.readAll(server)
    var self = this
    var changed = false
    Object.keys(all).forEach(key => (all[key].list || []).forEach(s => (((s.pet || {}).list) || []).slice().forEach(p => {
      if (!p.taker || !p.key) return
      var pl = server.getPlayerList().getPlayerByName(String(p.tname))
      if (!pl || TtlLife.uuid(pl) !== String(p.taker)) return
      var d = TtlSide.read(pl)
      if (d.active[p.key]) return
      if (Number(d.done[`petition_${p.id}`] || 0) >= Number(p.took || 0)) self.answered(server, pl, all, s, p)
      else self.free(s, p, 'the job is gone')
      changed = true
    })))
    if (changed) TtlSettle.saveAll(server, all)
  },

  addMerit(player, n, s) {
    if (!(n > 0) || typeof TtlMerit === 'undefined') return 0
    try {
      var c = TtlMerit.conf()
      var m = TtlMerit.read(player)
      var gain = Math.max(0, Math.min(n, Number(c.weekly_cap) - Number(m.week)))
      if (!gain) return 0
      m.total += gain
      m.week += gain
      var owed = Math.floor(m.total / 100) - m.paid
      if (owed > 0) {
        m.paid += owed
        var f = TtlMerit.faction(Number(s.at[0]), Number(s.at[2]))
        if (f && typeof TtlRep !== 'undefined') TtlRep.add(player.getServer(), player, f, owed * Number(c.rep_per_100), 'merit')
      }
      TtlMerit.write(player, m)
      TtlMerit.checkBuilder(player, m)
      return gain
    } catch (e) {
      console.error(`[ttl] studies: merit for ${player.username} failed: ${e}`)
      return 0
    }
  },

  addGuild(server, player, n) {
    if (!(n > 0) || typeof TtlGuild === 'undefined') return 0
    try {
      var g = TtlGuild.read(player)
      var before = TtlGuild.rankIndexForPoints(g.points)
      g.points += n
      TtlGuild.write(player, g)
      TtlGuild.sync(server, player, g)
      var after = TtlGuild.rankIndexForPoints(g.points)
      if (after > before) TtlGuild.rankUp(server, player, after)
      return n
    } catch (e) {
      console.error(`[ttl] studies: guild points for ${player.username} failed: ${e}`)
      return 0
    }
  },

  // settle.js +line: the happiness part `petition`.
  petitionHappiness(s) {
    var now = Date.now()
    var h = 0
    ;(((s.pet || {}).bonus) || []).forEach(b => { if (Number(b[0]) > now) h += Number(b[1] || 0) })
    return Math.min(this.num(this.pc().happiness_cap, 10), h)
  },

  // ---- regional food and diversity --------------------------------------------------------------------------------------

  fc() {
    return this.conf().food || {}
  },

  // The canon letter of the settlement's Town Hall ('' at sea or uncharted), cached on the record.
  regionOf(s) {
    if (typeof s.region === 'string') return s.region
    var letter = ''
    try {
      var r = typeof TtlEvents !== 'undefined' ? TtlEvents.regionAt(Math.floor(s.at[0]), Math.floor(s.at[2])) : null
      letter = r ? String(r.key) : ''
    } catch (e) {
      console.warn(`[ttl] studies: region lookup failed: ${e}`)
    }
    s.region = letter
    return letter
  },

  // workers.js +line: the job with its regional output (a copy), or the job itself.
  regional(server, s, job) {
    if (!job || !job.output) return job
    var reg = (this.fc().region || {})[this.regionOf(s)]
    if (!reg || !reg[job.id]) return job
    var out = {}
    Object.keys(job).forEach(k => { out[k] = job[k] })
    out.output = reg[job.id]
    return out
  },

  // workers.js +line: the distinct [[upkeep.food]] items in the Granary containers.
  foodKinds(granary) {
    var n = 0
    TtlWorkers.foods().forEach(f => { if (TtlWorkers.countIn(granary, String(f.item)) > 0) n++ })
    return n
  },

  // settle.js +line: the happiness part `variety`.
  varietyHappiness(s) {
    var t = this.fc().variety || []
    if (!t.length || !s.food || s.food.kinds === undefined) return 0
    return this.num(t[Math.max(0, Math.min(t.length - 1, Number(s.food.kinds)))], 0)
  },

  // ---- coach rides -------------------------------------------------------------------------------------------------------

  cc() {
    return this.conf().coach || {}
  },

  // {rid: distance} of roads within the graph's link radius of a Town Hall.
  roadsNear(g, at) {
    var lr = TtlRoadCharter.num(TtlRoadCharter.static().link_radius, 160)
    var out = {}
    Object.keys(g.roads).forEach(rid => {
      var d = TtlRoadCharter.nearest(g.roads[rid].pts, [Number(at[0]), Number(at[2])])
      if (d <= lr) out[rid] = d
    })
    return out
  },

  // {ok, dist, why}: do roads join the two settlements' Town Halls?
  link(server, a, b) {
    if (typeof TtlRoadCharter === 'undefined') return { ok: false, dist: 0, why: 'no road graph' }
    var g = TtlRoadCharter.graph(server)
    var na = this.roadsNear(g, a.at)
    var nb = this.roadsNear(g, b.at)
    if (!Object.keys(na).length) return { ok: false, dist: 0, why: `no road passes ${a.name}` }
    if (!Object.keys(nb).length) return { ok: false, dist: 0, why: `no road passes ${b.name}` }
    var best = -1
    Object.keys(na).forEach(ra => {
      var d = TtlRoadCharter.reach(server, ra, g)
      Object.keys(nb).forEach(rb => {
        if (d[rb] === undefined) return
        var total = Number(d[rb]) + na[ra] + nb[rb]
        if (best < 0 || total < best) best = total
      })
    })
    if (best < 0) return { ok: false, dist: 0, why: `no road joins ${a.name} and ${b.name}` }
    var straight = TtlSettle.dist(a.at[0], a.at[2], b.at[0], b.at[2])
    return { ok: true, dist: Math.round(Math.max(best, straight)), why: '' }
  },

  // Settlements a member of `nat` may ride to: [{key, s, nation}] (own and allied nations).
  destinations(server, nat) {
    var all = TtlSettle.readAll(server)
    var nations = TtlNations.all(server)
    var out = []
    Object.keys(all).forEach(k => {
      if (!nations[k]) return
      if (k !== nat.key && !TtlNations.allied(server, nat.key, k)) return
      ;(all[k].list || []).forEach(s => out.push({ key: k, s: s, nation: String(nations[k].name) }))
    })
    return out
  },

  fare(server, key, dist) {
    var c = this.cc()
    var base = TtlEcon.amount(c.base || {})
    var per = TtlEcon.amount(c.per_100 || {})
    return Math.round((base + Math.ceil(Number(dist) / 100) * per) * this.effects(server, key).coach)
  },

  // Checks a ride from the desk to `name`: {from, to, link, fare} or throws "<reason>: text".
  quote(server, player, name) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: coaches are for souls in their second life'
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var min = String(this.cc().min_tier || 'village')
    if (TtlSettle.tierIndex(TtlSettle.tierOf(at.s)) < TtlSettle.tierIndex(min)) throw `tier: coaches stop at a ${min} or larger (${at.s.name} is a ${TtlSettle.tierOf(at.s)})`
    var want = String(name || '').trim().toLowerCase()
    var to = this.destinations(server, at.nat).filter(d => String(d.s.name).toLowerCase() === want)[0]
    if (!to) throw `where: no settlement ${name} of ${at.nat.rec.name} or an ally`
    if (to.key === at.nat.key && Number(to.s.n) === Number(at.s.n)) throw `here: you are in ${at.s.name}`
    if (TtlSettle.tierIndex(TtlSettle.tierOf(to.s)) < TtlSettle.tierIndex(min)) throw `tier: coaches stop at a ${min} or larger (${to.s.name} is a ${TtlSettle.tierOf(to.s)})`
    var l = this.link(server, at.s, to.s)
    if (!l.ok) throw `road: ${l.why}; a coach runs only along a road`
    var fare = this.fare(server, at.nat.key, l.dist)
    if (!TtlEcon.canPay(player, fare)) throw `funds: the fare to ${to.s.name} is ${TtlEcon.text(fare)}`
    return { from: at.s, nat: at.nat, to: to, link: l, fare: fare }
  },

  ride(server, player, name) {
    var q = this.quote(server, player, name)
    var uid = TtlLife.uuid(player)
    var secs = this.num(this.cc().delay_seconds, 20)
    this.rides[uid] = { name: String(player.username), x: player.getX(), y: player.getY(), z: player.getZ(), due: Date.now() + secs * 1000,
      key: q.to.key, n: Number(q.to.s.n), to: String(q.to.s.name), from: String(q.from.name), fare: q.fare, dist: q.link.dist }
    console.info(`[ttl] studies: ${player.username} books a coach ${q.from.name} -> ${q.to.s.name} (${q.link.dist} blocks of road, ${q.fare} bronze)`)
    player.tell(Text.gold(`The coach to ${q.to.s.name} (${q.link.dist} blocks of road) leaves in ${secs} s. Fare ${TtlEcon.text(q.fare)}, paid on arrival. Stay close.`))
    return q
  },

  // The ride poll (once a second while rides wait); `force` sets every rider down now (test hook).
  poll(server, force) {
    var self = this
    Object.keys(this.rides).forEach(uid => {
      var r = self.rides[uid]
      var p = server.getPlayerList().getPlayerByName(r.name)
      if (!p) {
        delete self.rides[uid]
        return
      }
      var dx = p.getX() - r.x
      var dz = p.getZ() - r.z
      if (Math.sqrt(dx * dx + dz * dz) > self.num(self.cc().max_move, 3)) {
        delete self.rides[uid]
        p.tell(Text.red(`You walked away: the coach to ${r.to} left without you (no fare).`))
        console.info(`[ttl] studies: ${r.name} missed the coach to ${r.to}`)
        return
      }
      if (!force && Date.now() < r.due) return
      delete self.rides[uid]
      self.arrive(server, p, r)
    })
  },

  arrive(server, p, r) {
    var s = TtlSettle.of(server, r.key).filter(x => Number(x.n) === Number(r.n))[0]
    if (!s) {
      p.tell(Text.red(`${r.to} is gone: the coach does not run.`))
      return false
    }
    if (!TtlEcon.charge(server, p, r.fare, 'coach')) {
      p.tell(Text.red(`You cannot pay the fare (${TtlEcon.text(r.fare)}): the coach leaves without you.`))
      console.info(`[ttl] studies: ${r.name} could not pay the coach to ${r.to}`)
      return false
    }
    var dim = String(s.dim || TtlLife.OVERWORLD)
    TtlCmd.run(server, `execute in ${dim} run tp ${r.name} ${Number(s.at[0]) + 0.5} ${Number(s.at[1])} ${Number(s.at[2]) + 2.5}`)
    console.info(`[ttl] studies: ${r.name} rode the coach ${r.from} -> ${r.to} (${r.fare} bronze)`)
    p.tell(Text.green(`The coach sets you down at ${r.to}.`))
    return true
  }
}

TtlDay.onTimer('study', (server, t) => TtlStudies.finish(server, String(t.p.key), String(t.p.id), 'timer'))
TtlDay.step(25, 'petitions', (server, day) => TtlStudies.pdaily(server, null))
TtlWorkers.mult((server, key, s, b, job) => TtlStudies.multFor(server, key, job))
TtlSide.listen('petition', (server, player, rec, outcome) => TtlStudies.onSide(server, player, rec, outcome))

ServerEvents.tick(event => {
  var server = event.server
  var tick = server.getTickCount()
  if (tick % 200 === 7) {
    try {
      TtlStudies.reconcile(server)
    } catch (e) {
      console.error(`[ttl] studies: petition poll failed: ${e}`)
    }
  }
  if (!Object.keys(TtlStudies.rides).length || tick % 20 !== 0) return
  try {
    TtlStudies.poll(server, false)
  } catch (e) {
    console.error(`[ttl] studies: coach poll failed: ${e}`)
  }
})

// Players (Life 2, nation members; at a Build Desk where it says so):
//   /ttl settle study                       the nation's studies: finished, under way, what can start (cost, effect)
//   /ttl settle study start <id>            the owner, at a desk of a settlement with a Library
//   /ttl settle study cancel <id>           the owner; no refund
//   /ttl settle petition                    the petition board of the desk's settlement
//   /ttl settle petition take <n>           at a desk of the settlement: a TtlSide job
//   /ttl settle petition turnin             at a desk of the nation: hand in the items of every petition you carry them for
//   /ttl settle coach                       at a desk: where the coach runs, the road distance and the fare
//   /ttl settle coach <settlement>          at a desk: book a ride (leaves after delay_seconds)
// Ops: /ttl settle study finish <player> [id]           finish the nation's study now (the first one under way without an id)
//      /ttl settle study test <player> wipe | done <id> | undo <id>
//      /ttl settle study expect <player> done <id> yes|no | open <n> | trystart <id> ok|<reason> | mult <job> <x> |
//                                        warning <s> | template <template> ok|<reason> | coach <x>
//      /ttl settle petition test <player> post <row> | roll | clear
//      /ttl settle petition expect <player> open <n> | taken <n> yes|no | trytake <n> ok|<reason> | happiness <n>
//      /ttl settle food test <player> region <letter|none>
//      /ttl settle food expect <player> region <letter|none> | kinds <n> | variety <n> | output <job> <item> <n>
//      /ttl settle coach test <player> fixture <name> <x> <y> <z> <infra> | road <x1> <z1> <x2> <z2> | noroad | now | wipe
//      /ttl settle coach expect <player> link <settlement> yes|no | trycoach <settlement> ok|<reason> | fare <settlement> <n> |
//                                        riding yes|no
//   (<reason> = the first word of the refusal: study, life2, desk, none, notowner, library, tier, done, open, requires, busy,
//   funds, items, petition, taken, side, where, here, road)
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
      console.info(`[ttl] studies: command refused: ${e}`)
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
      console.info(`[ttl] studies: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0].trim().split(/\s+/)[0])
  var attempt = fn => {
    try {
      fn()
      return 'ok'
    } catch (e) {
      console.info(`[ttl] studies: refused: ${e}`)
      return reason(e)
    }
  }
  // The first settlement of the player's nation, from a fresh read: {all, s, key}.
  var first = (s, p) => {
    var n = TtlNations.require(s, p)
    var all = TtlSettle.readAll(s)
    var st = TtlSettle.rec(all, n.key).list[0]
    if (!st) throw 'no settlement'
    return { all: all, s: st, key: n.key, n: n }
  }
  var check = (ctx, a, got, ok) => {
    var want = a[a.length - 1]
    if (ok === undefined) ok = got === want
    if (!ok) throw `${a.slice(1).join(' ')}: expected ${want}, got ${got}`
    say(ctx, `${a.slice(1).join(' ')} as expected (${got})`)
    return 1
  }
  var near = (x, want) => Math.abs(Number(x) - Number(want)) < 0.0015

  var studyFinish = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var n = TtlNations.require(s, who(s, a[0]))
    var r = TtlStudies.rec(TtlStudies.read(s), n.key)
    var id = a[1] || Object.keys(r.open)[0]
    if (!id) throw `no study under way for ${n.rec.name}`
    var o = r.open[id]
    if (o && TtlDay.timers(s)[o.tid]) TtlDay.finish(s, o.tid, 'ops')
    else TtlStudies.finish(s, n.key, id, 'ops')
    say(ctx, `studies: ${id} finished for ${n.rec.name}`)
    return 1
  }

  var studyTest = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var n = TtlNations.of(s, who(s, a[0]))
    if (!n && a[1] === 'wipe') {
      say(ctx, 'studies: no nation, nothing to wipe')
      return 1
    }
    if (!n) throw 'not in a nation'
    var v = TtlStudies.read(s)
    var r = TtlStudies.rec(v, n.key)
    if (a[1] === 'wipe') {
      Object.keys(r.open).forEach(id => TtlDay.cancel(s, r.open[id].tid))
      delete v[n.key]
    } else if (a[1] === 'done') {
      if (!TtlStudies.study(a[2])) throw `no study ${a[2]}`
      r.done[a[2]] = Date.now()
    } else if (a[1] === 'undo') delete r.done[a[2]]
    else throw 'settle study test <player> wipe | done <id> | undo <id>'
    TtlStudies.save(s, v)
    say(ctx, `studies: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var studyExpect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var got
    if (a[1] === 'trystart') got = attempt(() => TtlStudies.start(s, p, a[2]))
    else {
      var n = TtlNations.require(s, p)
      var r = TtlStudies.rec(TtlStudies.read(s), n.key)
      if (a[1] === 'done') got = r.done[a[2]] ? 'yes' : 'no'
      else if (a[1] === 'open') got = String(Object.keys(r.open).length)
      else if (a[1] === 'mult') {
        got = String(TtlStudies.multFor(s, n.key, { id: a[2] }))
        return check(ctx, a, got, near(got, a[3]))
      } else if (a[1] === 'warning') got = String(TtlStudies.raidWarning(s, n.key))
      else if (a[1] === 'coach') {
        got = String(TtlStudies.effects(s, n.key).coach)
        return check(ctx, a, got, near(got, a[2]))
      } else if (a[1] === 'template') {
        var t = TtlSite.tpl(a[2])
        if (!t) throw `no template ${a[2]}`
        var why = TtlStudies.templateRefusal(s, n.key, t)
        got = why ? why.split(':')[0] : 'ok'
      } else throw 'settle study expect <player> done <id> yes|no | open <n> | trystart <id> ok|<reason> | mult <job> <x> | warning <s> | template <tpl> ok|<reason> | coach <x>'
    }
    return check(ctx, a, got)
  }

  var petTest = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    if (a[1] === 'roll') {
      var nat = TtlNations.require(s, p)
      say(ctx, `petitions: ${TtlStudies.pdaily(s, nat.key)} posted`)
      return 1
    }
    var f = first(s, p)
    if (a[1] === 'post') {
      var row = TtlStudies.prow(a[2])
      if (!row) throw `no petition row ${a[2]}`
      var pp = TtlStudies.post(f.s, row)
      say(ctx, `petitions: #${pp.n} ${row.id} posted in ${f.s.name}`)
    } else if (a[1] === 'clear') {
      delete f.s.pet
    } else throw 'settle petition test <player> post <row> | roll | clear'
    TtlSettle.saveAll(s, f.all)
    say(ctx, `petitions: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var petExpect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var got
    if (a[1] === 'trytake') got = attempt(() => TtlStudies.take(s, p, a[2]))
    else {
      var f = first(s, p)
      var P = TtlStudies.pet(f.s)
      if (a[1] === 'open') got = String(P.list.length)
      else if (a[1] === 'taken') {
        var x = P.list.filter(q => String(q.n) === String(a[2]))[0]
        got = x ? (x.taker ? 'yes' : 'no') : 'gone'
      } else if (a[1] === 'happiness') got = String(TtlStudies.petitionHappiness(f.s))
      else throw 'settle petition expect <player> open <n> | taken <n> yes|no|gone | trytake <n> ok|<reason> | happiness <n>'
    }
    return check(ctx, a, got)
  }

  var foodTest = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var f = first(s, who(s, a[0]))
    if (a[1] === 'region') f.s.region = a[2] === 'none' ? '' : String(a[2]).toUpperCase()
    else throw 'settle food test <player> region <letter|none>'
    TtlSettle.saveAll(s, f.all)
    say(ctx, `food: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var foodExpect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var f = first(s, who(s, a[0]))
    var got
    if (a[1] === 'region') got = TtlStudies.regionOf(f.s) || 'none'
    else if (a[1] === 'kinds') got = String((f.s.food || {}).kinds === undefined ? 'none' : f.s.food.kinds)
    else if (a[1] === 'variety') got = String(TtlStudies.varietyHappiness(f.s))
    else if (a[1] === 'output') {
      var job = TtlWorkers.jobs().filter(j => String(j.id) === a[2])[0]
      if (!job) throw `no job ${a[2]}`
      var rj = TtlStudies.regional(s, f.s, job)
      got = String(Number((rj.output || {})[a[3]] || 0))
    } else throw 'settle food expect <player> region <letter|none> | kinds <n> | variety <n> | output <job> <item> <n>'
    return check(ctx, a, got)
  }

  var coachTest = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.of(s, p)
    if (!n && a[1] === 'wipe') {
      delete TtlStudies.rides[TtlLife.uuid(p)]
      say(ctx, 'coach: no nation, nothing to wipe')
      return 1
    }
    if (!n) throw 'not in a nation'
    var tag = `coach_test_${String(n.key).slice(0, 8)}`
    if (a[1] === 'fixture') {
      var all = TtlSettle.readAll(s)
      var r = TtlSettle.rec(all, n.key)
      r.seq += 1
      r.list.push({ n: r.seq, name: a[2], capital: false, dim: TtlLife.OVERWORLD, at: [Number(a[3]), Number(a[4]), Number(a[5])], founded: Date.now(),
        infra: Number(a[6] || 0), happiness: 50, buildings: [], log: [], fixture: true })
      TtlSettle.saveAll(s, all)
    } else if (a[1] === 'road' || a[1] === 'noroad' || a[1] === 'wipe') {
      var v = TtlRoadCharter.read(s)
      delete v.roads[tag]
      if (a[1] === 'road') {
        var pts = [[Number(a[2]), Number(a[3])], [Number(a[4]), Number(a[5])]]
        v.roads[tag] = { nation: n.key, name: 'coach test road', by: 'test', at: Date.now(), pts: pts, len: Math.round(TtlRoadCharter.dist(pts[0], pts[1])), state: 'laid', done: Date.now(), test: true }
      }
      TtlRoadCharter.write(s, v)
      if (a[1] === 'wipe') {
        delete TtlStudies.rides[TtlLife.uuid(p)]
        var al = TtlSettle.readAll(s)
        var rr = TtlSettle.rec(al, n.key)
        rr.list = rr.list.filter(x => !x.fixture)
        TtlSettle.saveAll(s, al)
      }
    } else if (a[1] === 'now') TtlStudies.poll(s, true)
    else throw 'settle coach test <player> fixture <name> <x> <y> <z> <infra> | road <x1> <z1> <x2> <z2> | noroad | now | wipe'
    say(ctx, `coach: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var coachExpect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var name = a.slice(2, a.length - 1).join(' ')
    var got
    if (a[1] === 'trycoach') got = attempt(() => TtlStudies.ride(s, p, name))
    else if (a[1] === 'riding') got = TtlStudies.rides[TtlLife.uuid(p)] ? 'yes' : 'no'
    else {
      var at = TtlSettle.deskAt(s, p)
      if (!at.s) throw 'no settlement at the desk'
      var to = TtlStudies.destinations(s, at.nat).filter(d => String(d.s.name).toLowerCase() === name.toLowerCase())[0]
      if (!to) throw `no destination ${name}`
      var l = TtlStudies.link(s, at.s, to.s)
      if (a[1] === 'link') got = l.ok ? 'yes' : 'no'
      else if (a[1] === 'fare') got = String(l.ok ? TtlStudies.fare(s, at.nat.key, l.dist) : -1)
      else throw 'settle coach expect <player> link <settlement> yes|no | trycoach <settlement> ok|<reason> | fare <settlement> <n> | riding yes|no'
      if (!l.ok) say(ctx, `coach: ${l.why}`)
    }
    return check(ctx, a, got)
  }

  var greedy = fn => Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(fn)

  event.register(Commands.literal('ttl').then(Commands.literal('settle')
    .then(Commands.literal('study')
      .executes(own((ctx, p) => {
        var nat = TtlNations.require(server(ctx), p)
        p.tell(Text.gold(`Studies of ${nat.rec.name} (at a Library: /ttl settle study start <id>):`))
        TtlStudies.lines(server(ctx), nat.key).forEach(l => p.tell(Text.of(l)))
        return 1
      }))
      .then(Commands.literal('start').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlStudies.start(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
        p.tell(Text.green(`${r.st.title} begun: ${TtlEcon.text(r.fee)} from the treasury, ready in ${r.st.days} day${Number(r.st.days) === 1 ? '' : 's'}.`))
        return 1
      }))))
      .then(Commands.literal('cancel').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        TtlStudies.cancel(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
        p.tell(Text.gray('The study is given up (nothing is refunded).'))
        return 1
      }))))
      .then(Commands.literal('finish').requires(ops).then(greedy(logged(studyFinish))))
      .then(Commands.literal('test').requires(ops).then(greedy(logged(studyTest))))
      .then(Commands.literal('expect').requires(ops).then(greedy(logged(studyExpect)))))
    .then(Commands.literal('petition')
      .executes(own((ctx, p) => {
        var b = TtlStudies.board(server(ctx), p)
        p.tell(Text.gold(`Petitions of ${b.s.name} (take one: /ttl settle petition take <n>):`))
        if (!b.lines.length) p.tell(Text.gray('  The board is empty today.'))
        b.lines.forEach(l => p.tell(Text.of(l)))
        return 1
      }))
      .then(Commands.literal('take').then(Commands.argument('n', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        TtlStudies.take(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'n')))
        return 1
      }))))
      .then(Commands.literal('turnin').executes(own((ctx, p) => {
        var k = TtlStudies.turnin(server(ctx), p)
        if (!k) p.tell(Text.gray('You carry what no petition asks for yet (/ttl sidequest).'))
        return 1
      })))
      .then(Commands.literal('test').requires(ops).then(greedy(logged(petTest))))
      .then(Commands.literal('expect').requires(ops).then(greedy(logged(petExpect)))))
    .then(Commands.literal('food')
      .then(Commands.literal('test').requires(ops).then(greedy(logged(foodTest))))
      .then(Commands.literal('expect').requires(ops).then(greedy(logged(foodExpect)))))
    .then(Commands.literal('coach')
      .executes(own((ctx, p) => {
        var s = server(ctx)
        var at = TtlSettle.deskAt(s, p)
        if (!at.s) throw 'none: this desk stands in no settlement'
        p.tell(Text.gold(`Coaches from ${at.s.name}:`))
        var any = false
        TtlStudies.destinations(s, at.nat).forEach(d => {
          if (d.key === at.nat.key && Number(d.s.n) === Number(at.s.n)) return
          any = true
          var l = TtlStudies.link(s, at.s, d.s)
          p.tell(Text.of(`  ${d.s.name} (${d.nation}): ${l.ok ? `${l.dist} blocks of road, ${TtlEcon.text(TtlStudies.fare(s, at.nat.key, l.dist))}` : l.why}`))
        })
        if (!any) p.tell(Text.gray('  No other settlement of your nation or an ally.'))
        return 1
      }))
      .then(Commands.literal('test').requires(ops).then(greedy(logged(coachTest))))
      .then(Commands.literal('expect').requires(ops).then(greedy(logged(coachExpect))))
      .then(greedy(own((ctx, p) => {
        TtlStudies.ride(server(ctx), p, String(Arguments.GREEDY_STRING.getResult(ctx, 'args')))
        return 1
      }))))))
})
