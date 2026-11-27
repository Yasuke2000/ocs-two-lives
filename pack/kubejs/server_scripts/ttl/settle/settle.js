// priority: 61
// Colony-lite, the settlement core (CL1, world/build/ECONOMY_POLITICS_DESIGN.md §6.4.1, world/build/COLONY_LITE.md §3;
// knobs design/data/settle.toml -> TtlData.settle). Nothing walks around doing jobs: a settlement is a record, buildings are
// registered boxes, work comes later as abstract output (CL3).
//   Build Desk  ttl:build_desk (startup_scripts/ttl/blocks.js): placed by a nation member in the nation's own claims (else the
//               placement is cancelled); right-click opens the settlement menu (/ttlmenu). Desks are kept in `ttl.settle.desks`.
//   Found       `/ttl settle found <name>` (the owner, at a desk of the nation within desk_reach): the desk's chunk claimed by
//               the nation, Town Halls min_gap apart, settlements <= 1 + [settle.by_rank] of the nation's rank, found_cost
//               from the treasury (a sink). The first one is the capital. The desk becomes the Town Hall.
//   Infra       `/ttl settle infra [steps]` (the owner, at a desk of the settlement): each step of [infra] step costs
//               k x (infra / step + 1)^1.5 bronze from the treasury (a sink); one improvement slot per step; the tier from
//               [infra] tiers (kingdom: the capital only).
//   Buildings   `/ttl settle register <type> <x1 y1 z1> <x2 y2 z2>` (any member, at a desk of the settlement): the box within
//               the settlement (every chunk of it claimed by the nation, within radius of the Town Hall), no overlap, at most
//               [scan] max_size, a free slot, the type's tier. It is scanned a slice per tick ([scan] budget_ms) and checked
//               against the type's needs; the result is a building or a refusal ("needs a furnace").
//   Happiness   0-100, the `settle` step of world_day (order 20): base + amenities + a guard post + roads that reach the Town
//               Hall (EP3 graph) + war (nations at war) + food (CL3 settle/workers.js: the last day's meals) + feast (GD-T11 events/feast.js).
//               + safety (CL4 settle/defence.js: a garrison, the last raid's buffer) + variety and petition (CL5 settle/studies.js:
//               the distinct foods in the Granary, answered petitions).
//   Value       nations.js +line: + infra x value_per_infra over the nation's settlements.
// API: TtlSettle.of(server, key) -> [settlement] · find(server, key, ref) · deskAt(server, player) · found(server, player, name)
//      · buyInfra(server, player, steps) · register(server, player, type, box, done) · happiness(server, key, s) · daily(server)
//      · valueOf(server, key) · tierOf(s) · slots(s) · lines(server, key)
// Server persistentData `ttl.settle` (JSON {nationKey: {seq, list: [{n, name, capital, dim, at: [x, y, z], founded, infra,
//   happiness, hparts, buildings: [{b, type, box: [x0, y0, z0, x1, y1, z1], at, by}], log: [[ms, text]]}], last: {type, ok, why}}}),
//   `ttl.settle.desks` (JSON [{x, y, z, dim, nation}]). The log is the settlement's own ring (20 lines) inside its record.
const TtlSettle = {
  KEY: 'ttl.settle',
  DESKS: 'ttl.settle.desks',
  DESK: 'ttl:build_desk',
  LOGMAX: 20,
  scans: 0,

  conf() {
    return TtlData.settle || {}
  },

  sc() {
    return this.conf().settle || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  types() {
    return this.conf().building || []
  },

  type(id) {
    var out = null
    this.types().forEach(t => { if (String(t.id) === String(id)) out = t })
    return out
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  readAll(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      console.error(`[ttl] settle: records unreadable, starting empty: ${e}`)
      return {}
    }
  },

  saveAll(server, all) {
    server.persistentData.putString(this.KEY, JSON.stringify(all))
  },

  rec(all, key) {
    var r = all[key]
    if (!r || typeof r !== 'object') r = all[key] = {}
    if (!Array.isArray(r.list)) r.list = []
    r.seq = Number(r.seq || 0)
    return r
  },

  of(server, key) {
    var all = this.readAll(server)
    return all[key] && Array.isArray(all[key].list) ? all[key].list : []
  },

  desks(server) {
    try {
      var raw = String(server.persistentData.getString(this.DESKS) || '')
      var v = raw ? JSON.parse(raw) : []
      return Array.isArray(v) ? v : []
    } catch (e) {
      return []
    }
  },

  saveDesks(server, list) {
    server.persistentData.putString(this.DESKS, JSON.stringify(list))
  },

  log(s, text) {
    if (!Array.isArray(s.log)) s.log = []
    s.log.push([Date.now(), String(text)])
    if (s.log.length > this.LOGMAX) s.log = s.log.slice(-this.LOGMAX)
  },

  // ---- geometry --------------------------------------------------------------------------------------------------------

  dist(ax, az, bx, bz) {
    return Math.sqrt((ax - bx) * (ax - bx) + (az - bz) * (az - bz))
  },

  teamAt(server, x, z) {
    try {
      return TtlNationClaims.teamAt(server, TtlLife.OVERWORLD, x, z)
    } catch (e) {
      return ''
    }
  },

  // The settlement of `key` whose Town Hall is within radius of x z, or null.
  settlementAt(server, key, x, z) {
    var r = this.num(this.sc().radius, 64)
    var self = this
    var hit = null
    this.of(server, key).forEach(s => { if (!hit && self.dist(s.at[0], s.at[2], x, z) <= r) hit = s })
    return hit
  },

  // The nearest desk of the player's nation within desk_reach: {desk, s (its settlement or null), nat}. Throws when none.
  deskAt(server, player) {
    var nat = TtlNations.require(server, player)
    var reach = this.num(this.sc().desk_reach, 6)
    var dim = TtlLife.dimensionOf(player)
    var best = null
    var bestD = 1e9
    var px = player.getX()
    var py = player.getY()
    var pz = player.getZ()
    this.desks(server).forEach(d => {
      if (d.nation !== nat.key || d.dim !== dim) return
      var dd = Math.sqrt(Math.pow(d.x + 0.5 - px, 2) + Math.pow(d.y + 0.5 - py, 2) + Math.pow(d.z + 0.5 - pz, 2))
      if (dd <= reach + 1 && dd < bestD) {
        best = d
        bestD = dd
      }
    })
    if (!best) throw `desk: stand by a Build Desk of ${nat.rec.name} (within ${reach} blocks)`
    return { desk: best, s: this.settlementAt(server, nat.key, best.x, best.z), nat: nat }
  },

  addDesk(server, player, x, y, z) {
    var nat = TtlNations.require(server, player)
    if (TtlLife.dimensionOf(player) !== TtlLife.OVERWORLD) throw 'A Build Desk works in the Tensura overworld only.'
    if (this.teamAt(server, x, z) !== nat.key) throw `A Build Desk stands in ${nat.rec.name}'s own claims.`
    var list = this.desks(server).filter(d => !(d.x === x && d.y === y && d.z === z))
    list.push({ x: x, y: y, z: z, dim: TtlLife.OVERWORLD, nation: nat.key })
    this.saveDesks(server, list)
    console.info(`[ttl] settle: ${player.username} set up a Build Desk for ${nat.rec.name} at ${x} ${y} ${z}`)
  },

  removeDesk(server, x, y, z) {
    this.saveDesks(server, this.desks(server).filter(d => !(d.x === x && d.y === y && d.z === z)))
  },

  // ---- tiers, slots, costs ---------------------------------------------------------------------------------------------

  tierIds() {
    var t = (this.conf().infra || {}).tiers || {}
    return Object.keys(t).sort((a, b) => Number(t[a]) - Number(t[b]))
  },

  tierOf(s) {
    var t = (this.conf().infra || {}).tiers || {}
    var best = this.tierIds()[0] || 'hamlet'
    var self = this
    this.tierIds().forEach(id => {
      if (Number(s.infra || 0) >= Number(t[id]) && (id !== 'kingdom' || s.capital)) best = id
    })
    return best
  },

  tierIndex(id) {
    return this.tierIds().indexOf(String(id))
  },

  slots(s) {
    return Math.floor(Number(s.infra || 0) / this.num((this.conf().infra || {}).step, 50))
  },

  stepCost(infra) {
    var c = this.conf().infra || {}
    var step = this.num(c.step, 50)
    return Math.round(this.num(c.k, 100) * Math.pow(Math.floor(Number(infra) / step) + 1, 1.5))
  },

  // Bronze for `steps` more steps from `infra` on.
  infraCost(infra, steps) {
    var step = this.num((this.conf().infra || {}).step, 50)
    var total = 0
    for (var i = 0; i < steps; i++) total += this.stepCost(Number(infra) + i * step)
    return total
  },

  allowed(server, nat) {
    var by = this.sc().by_rank || {}
    return 1 + this.num(by[String(nat.rec.rank)], 0)
  },

  // ---- founding --------------------------------------------------------------------------------------------------------

  checkName(server, key, raw) {
    var sc = this.sc()
    var name = String(raw || '').trim().replace(/\s+/g, ' ')
    if (name.length < this.num(sc.name_min, 3) || name.length > this.num(sc.name_max, 24)) throw `name: a settlement name has ${sc.name_min} to ${sc.name_max} characters`
    if (!/^[A-Za-z0-9][A-Za-z0-9 '\-]*$/.test(name)) throw "name: letters, digits, spaces, ' and - only"
    var all = this.readAll(server)
    Object.keys(all).forEach(k => (all[k].list || []).forEach(s => {
      if (String(s.name).toLowerCase() === name.toLowerCase()) throw `name: ${name} is taken`
    }))
    return name
  },

  found(server, player, rawName) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var at = this.deskAt(server, player)
    var nat = TtlNations.requireOwner(server, player)
    if (at.s) throw `exists: this desk already stands in ${at.s.name}`
    var d = at.desk
    if (this.teamAt(server, d.x, d.z) !== nat.key) throw `claims: the desk's chunk is not claimed by ${nat.rec.name}`
    var list = this.of(server, nat.key)
    var cap = this.allowed(server, nat)
    if (list.length >= cap) throw `rank: a ${TtlNations.rankOf(nat.rec).title} holds ${cap} settlement${cap === 1 ? '' : 's'}`
    var gap = this.num(this.sc().min_gap, 128)
    var self = this
    var all = this.readAll(server)
    Object.keys(all).forEach(k => (all[k].list || []).forEach(s => {
      if (self.dist(s.at[0], s.at[2], d.x, d.z) < gap) throw `gap: ${s.name} stands within ${gap} blocks`
    }))
    var name = this.checkName(server, nat.key, rawName)
    var cost = TtlEcon.amount(this.sc().found_cost || { gold: 5 })
    var nall = TtlNations.all(server)
    if (Number(nall[nat.key].treasury || 0) < cost) throw `funds: a Town Hall charter costs ${TtlEcon.text(cost)} from the treasury`
    nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - cost
    TtlNations.save(server, nall)
    if (cost > 0) TtlEcon.note(server, 'sink', cost, 'settle:found')
    all = this.readAll(server)
    var r = this.rec(all, nat.key)
    r.seq += 1
    var s = { n: r.seq, name: name, capital: r.list.length === 0, dim: d.dim, at: [d.x, d.y, d.z], founded: Date.now(), infra: 0, happiness: this.num((this.conf().happiness || {}).base, 50), buildings: [], log: [] }
    this.log(s, `founded by ${player.username}`)
    r.list.push(s)
    this.saveAll(server, all)
    var line = `${name} is founded${s.capital ? ', the capital of ' + nat.rec.name : ' by ' + nat.rec.name}.`
    console.info(`[ttl] settle: ${line} (at ${d.x} ${d.y} ${d.z}, by ${player.username})`)
    TtlNations.tell(server, nat.key, line)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] settle: news failed: ${e}`) }
    try {
      TtlNations.value(server, nat.key)
    } catch (e) {
      console.error(`[ttl] settle: value refresh failed: ${e}`)
    }
    return s
  },

  // ---- infrastructure --------------------------------------------------------------------------------------------------

  buyInfra(server, player, steps) {
    var n = Math.floor(Number(steps || 1))
    if (!(n >= 1) || n > 40) throw 'steps: buy 1 to 40 steps at a time'
    var at = this.deskAt(server, player)
    var nat = TtlNations.requireOwner(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement (found one here first)'
    var c = this.conf().infra || {}
    var step = this.num(c.step, 50)
    var max = this.num(c.max, 2000)
    if (Number(at.s.infra) + n * step > max) throw `max: infrastructure stops at ${max}`
    var cost = this.infraCost(at.s.infra, n)
    var nall = TtlNations.all(server)
    if (Number(nall[nat.key].treasury || 0) < cost) throw `funds: ${n * step} infrastructure costs ${TtlEcon.text(cost)}; the treasury holds ${TtlEcon.text(Number(nall[nat.key].treasury || 0)) || '0 bronze'}`
    nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - cost
    TtlNations.save(server, nall)
    TtlEcon.note(server, 'sink', cost, 'settle:infra')
    var all = this.readAll(server)
    var r = this.rec(all, nat.key)
    var s = null
    r.list.forEach(x => { if (x.n === at.s.n) s = x })
    var before = this.tierOf(s)
    s.infra = Number(s.infra || 0) + n * step
    this.log(s, `+${n * step} infrastructure (${cost} bronze, ${player.username})`)
    this.saveAll(server, all)
    var after = this.tierOf(s)
    console.info(`[ttl] settle: ${s.name} bought ${n * step} infra for ${cost} bronze (now ${s.infra}, ${after})`)
    if (after !== before) {
      TtlNations.tell(server, nat.key, `${s.name} has grown into a ${after}.`)
      if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', `${s.name} of ${nat.rec.name} has grown into a ${after}.`) } catch (e) { console.warn(`[ttl] settle: news failed: ${e}`) }
    }
    try {
      TtlNations.value(server, nat.key)
    } catch (e) {
      console.error(`[ttl] settle: value refresh failed: ${e}`)
    }
    return { cost: cost, infra: s.infra, tier: after, slots: this.slots(s) }
  },

  // ---- registering a building ------------------------------------------------------------------------------------------

  normBox(b) {
    return [Math.min(b[0], b[3]), Math.min(b[1], b[4]), Math.min(b[2], b[5]), Math.max(b[0], b[3]), Math.max(b[1], b[4]), Math.max(b[2], b[5])]
  },

  overlaps(a, b) {
    return a[0] <= b[3] && b[0] <= a[3] && a[1] <= b[4] && b[1] <= a[4] && a[2] <= b[5] && b[2] <= a[5]
  },

  // The refusal of a box for a type in a settlement, or ''.
  boxRefusal(server, nat, s, t, box) {
    var max = (this.conf().scan || {}).max_size || [32, 24, 32]
    if (box[3] - box[0] + 1 > max[0] || box[4] - box[1] + 1 > max[1] || box[5] - box[2] + 1 > max[2]) return `size: a building box is at most ${max.join(' x ')} blocks`
    if (t.min_size && (box[3] - box[0] + 1 < t.min_size[0] || box[4] - box[1] + 1 < t.min_size[1] || box[5] - box[2] + 1 < t.min_size[2])) return `size: a ${t.title} needs a box of at least ${t.min_size.join(' x ')} blocks` // GD-T4 (the training yard)
    if (this.tierIndex(this.tierOf(s)) < this.tierIndex(t.tier)) return `tier: a ${t.title} needs a ${t.tier} (${s.name} is a ${this.tierOf(s)})`
    if (s.buildings.length + (typeof TtlSite !== 'undefined' ? TtlSite.reserved(s) : 0) >= this.slots(s)) return `slots: ${s.name} has ${this.slots(s)} improvement slot${this.slots(s) === 1 ? '' : 's'}, all used (buy infrastructure)`
    var r = this.num(this.sc().radius, 64)
    for (var cx = box[0] >> 4; cx <= box[3] >> 4; cx++) {
      for (var cz = box[2] >> 4; cz <= box[5] >> 4; cz++) {
        var x = Math.max(box[0], Math.min(box[3], cx * 16 + 8))
        var z = Math.max(box[2], Math.min(box[5], cz * 16 + 8))
        if (this.teamAt(server, x, z) !== nat.key) return `claims: the box reaches a chunk ${nat.rec.name} has not claimed (${cx * 16} ${cz * 16})`
      }
    }
    var corners = [[box[0], box[2]], [box[3], box[2]], [box[0], box[5]], [box[3], box[5]]]
    for (var i = 0; i < corners.length; i++) {
      if (this.dist(s.at[0], s.at[2], corners[i][0], corners[i][1]) > r) return `radius: the box reaches beyond ${r} blocks of ${s.name}'s Town Hall`
    }
    var hit = ''
    var self = this
    var all = this.readAll(server)
    Object.keys(all).forEach(k => (all[k].list || []).forEach(o => (o.buildings || []).forEach(b => {
      if (!hit && self.overlaps(box, b.box)) hit = `overlap: the box overlaps the ${(self.type(b.type) || { title: b.type }).title} of ${o.name}`
    })))
    if (!hit && typeof TtlSite !== 'undefined') hit = TtlSite.overlapIn(all, box, -1, null) // CL2: open construction sites
    return hit
  },

  matches(id, match) {
    for (var i = 0; i < match.length; i++) {
      var m = String(match[i])
      if (m.charAt(0) === '*' ? id.length >= m.length - 1 && id.substring(id.length - (m.length - 1)) === m.substring(1) : id === m) return true
    }
    return false
  },

  // Checks the counted blocks against the type's needs: '' or "needs <what> (n of m)".
  needsRefusal(t, counts, topSolid, height) {
    var self = this
    var ids = Object.keys(counts)
    var out = ''
    ;(t.needs || []).forEach(nd => {
      if (out) return
      var n = 0
      ids.forEach(id => { if (self.matches(id, nd.match || [])) n += counts[id] })
      n = Math.floor(n / self.num(nd.per, 1))
      if (n < self.num(nd.min, 1)) out = `needs: ${t.title} needs ${nd.what} (${n} of ${nd.min})`
    })
    if (!out && t.height && (height < Number(t.height) || !topSolid)) out = `needs: a ${t.title} needs a tower ${t.height} blocks high (a solid block in its top layer)`
    return out
  },

  // A type's `entities` needs (GD-T4: a training yard's armour stands): '' or "needs <what> (n of m)".
  entityRefusal(server, t, box) {
    var out = ''
    ;(t.entities || []).forEach(nd => {
      if (out) return
      var n = TtlCmd.run(server, `execute in ${TtlLife.OVERWORLD} if entity @e[type=${nd.type},x=${box[0]},y=${box[1]},z=${box[2]},dx=${box[3] - box[0]},dy=${box[4] - box[1]},dz=${box[5] - box[2]}]`)
      if (n < Number(nd.min || 1)) out = `needs: ${t.title} needs ${nd.what} (${n} of ${nd.min})`
    })
    return out
  },

  // Validates now, scans over ticks, then registers (or refuses) and calls done(ok, text). Returns 'scanning'.
  register(server, player, typeId, rawBox, done) {
    var t = this.type(typeId)
    if (!t) throw `type: no building type ${typeId} (${this.types().map(x => x.id).join(', ')})`
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var at = this.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var box = this.normBox(rawBox.map(v => Math.floor(Number(v))))
    var why = this.boxRefusal(server, at.nat, at.s, t, box)
    if (why) throw why
    var level = server.getLevel(TtlLife.OVERWORLD)
    var counts = {}
    var budget = this.num((this.conf().scan || {}).budget_ms, 20)
    var x = box[0]
    var self = this
    var key = at.nat.key
    var sn = at.s.n
    var who = String(player.username)
    var topSolid = false
    var finish = () => {
      var height = box[4] - box[1] + 1
      var refusal = self.needsRefusal(t, counts, topSolid, height)
      var all = self.readAll(server)
      var r = self.rec(all, key)
      var s = null
      r.list.forEach(o => { if (o.n === sn) s = o })
      if (!refusal && s) refusal = self.boxRefusal(server, at.nat, s, t, box)
      if (!refusal && t.entities) refusal = self.entityRefusal(server, t, box) // GD-T4: armour stands are entities, not blocks
      if (!s) refusal = 'none: the settlement is gone'
      r.last = { type: t.id, ok: !refusal, why: refusal, at: Date.now() }
      if (!refusal) {
        s.buildings.push({ b: (s.buildings.length ? Math.max.apply(null, s.buildings.map(b => Number(b.b))) : 0) + 1, type: t.id, box: box, at: Date.now(), by: who })
        self.log(s, `${t.title} registered by ${who}`)
      }
      self.saveAll(server, all)
      self.scans = Math.max(0, self.scans - 1)
      console.info(`[ttl] settle: ${who} ${refusal ? 'could not register' : 'registered'} a ${t.id} in ${s ? s.name : '?'}${refusal ? `: ${refusal}` : ''}`)
      if (done) done(!refusal, refusal || `${t.title} registered in ${s.name}.`)
    }
    this.scans++
    var step = () => {
      var t0 = Date.now()
      try {
        while (x <= box[3] && Date.now() - t0 < budget) {
          for (var y = box[1]; y <= box[4]; y++) {
            for (var z = box[2]; z <= box[5]; z++) {
              var id = String(level.getBlock(x, y, z).id)
              if (id === 'minecraft:air' || id === 'minecraft:cave_air') continue
              counts[id] = (counts[id] || 0) + 1
              if (y === box[4]) topSolid = true
            }
          }
          x++
        }
      } catch (e) {
        console.error(`[ttl] settle: scan failed: ${e}`)
        x = box[3] + 1
      }
      if (x <= box[3]) server.scheduleInTicks(1, step)
      else finish()
    }
    step()
    return 'scanning'
  },

  unregister(server, player, ref) {
    var nat = TtlNations.requireOwner(server, player)
    var all = this.readAll(server)
    var r = this.rec(all, nat.key)
    var found = null
    r.list.forEach(s => (s.buildings || []).forEach(b => { if (!found && (String(b.b) === String(ref) || String(b.type) === String(ref))) found = { s: s, b: b } }))
    if (!found) throw `no building ${ref} in ${nat.rec.name}`
    found.s.buildings = found.s.buildings.filter(b => b !== found.b)
    this.log(found.s, `${found.b.type} unregistered by ${player.username}`)
    this.saveAll(server, all)
    return found.b
  },

  // ---- happiness and value ---------------------------------------------------------------------------------------------

  happiness(server, key, s) {
    var h = this.conf().happiness || {}
    var parts = { base: this.num(h.base, 50), amenity: 0, guard: 0, road: 0, war: 0, food: 0, feast: 0, safety: 0, variety: 0, petition: 0 }
    var self = this
    var amen = 0
    var guard = false
    ;(s.buildings || []).forEach(b => {
      var t = self.type(b.type)
      if (t && t.amenity) amen++
      if (t && t.guard) guard = true
    })
    parts.amenity = Math.min(this.num(h.amenity_cap, 20), amen * this.num(h.amenity, 5))
    if (guard) parts.guard = this.num(h.guard, 10)
    try {
      if (typeof TtlRoadCharter !== 'undefined') {
        var g = TtlRoadCharter.graph(server)
        var lr = TtlRoadCharter.num(TtlRoadCharter.static().link_radius, 160)
        var n = Object.keys(g.roads).filter(rid => TtlRoadCharter.nearest(g.roads[rid].pts, [s.at[0], s.at[2]]) <= lr).length
        parts.road = Math.min(this.num(h.road_cap, 15), n * this.num(h.road, 5))
      }
    } catch (e) {
      console.warn(`[ttl] settle: road links unreadable: ${e}`)
    }
    try {
      var rec = TtlNations.all(server)[key]
      if (rec && (rec.wars || []).some(w => TtlNations.atWar(server, key, w.with))) parts.war = this.num(h.war, -10)
    } catch (e) {
      console.warn(`[ttl] settle: war state unreadable: ${e}`)
    }
    if (typeof TtlWorkers !== 'undefined') parts.food = TtlWorkers.foodHappiness(s) // CL3: the last day's meals (unfed, meal quality)
    if (typeof TtlFeast !== 'undefined') parts.feast = TtlFeast.happiness(s) // GD-T11: + happiness for happiness_days after a feast
    if (typeof TtlDefence !== 'undefined') parts.safety = TtlDefence.happiness(server, key, s) // CL4: a garrison, the last raid held or lost
    if (typeof TtlStudies !== 'undefined') { parts.variety = TtlStudies.varietyHappiness(s); parts.petition = TtlStudies.petitionHappiness(s) } // CL5: food diversity, answered petitions
    var total = parts.base + parts.amenity + parts.guard + parts.road + parts.war + parts.food + parts.feast + parts.safety + parts.variety + parts.petition
    return { value: Math.max(0, Math.min(100, Math.round(total))), parts: parts }
  },

  // The `settle` step of world_day: every settlement's happiness; settlements of nations that are gone are dropped.
  daily(server) {
    var all = this.readAll(server)
    var nations = TtlNations.all(server)
    var self = this
    Object.keys(all).forEach(key => {
      if (!nations[key]) {
        delete all[key]
        return
      }
      ;(all[key].list || []).forEach(s => {
        var h = self.happiness(server, key, s)
        s.happiness = h.value
        s.hparts = h.parts
      })
    })
    this.saveAll(server, all)
  },

  valueOf(server, key) {
    var per = this.num(this.sc().value_per_infra, 0.1)
    var total = 0
    this.of(server, key).forEach(s => { total += Number(s.infra || 0) * per })
    return Math.round(total)
  },

  // ---- display ---------------------------------------------------------------------------------------------------------

  lines(server, key) {
    var self = this
    var list = this.of(server, key)
    if (!list.length) return ['  settlements: none (place a Build Desk in your claims; the owner founds one there: /ttl settle found <name>)']
    var out = []
    list.forEach(s => {
      var counts = {}
      ;(s.buildings || []).forEach(b => { counts[b.type] = (counts[b.type] || 0) + 1 })
      var bl = Object.keys(counts).map(k => `${(self.type(k) || { title: k }).title}${counts[k] > 1 ? ` x${counts[k]}` : ''}`)
      out.push(`  ${s.name}${s.capital ? ' (capital)' : ''} · ${self.tierOf(s)} · infra ${s.infra} · slots ${s.buildings.length}/${self.slots(s)} · happiness ${s.happiness}`)
      out.push(`    buildings: ${bl.join(', ') || 'none'} · next 50 infra ${TtlEcon.text(self.stepCost(s.infra))}`)
      if (typeof TtlSite !== 'undefined') TtlSite.open(s).forEach(x => out.push(`    site #${x.n}: ${x.tpl} ${TtlSite.progress(x)}%${x.stall ? ` (stalled: ${x.stall})` : ''}`)) // CL2
    })
    return out
  },

  menu(server, player) {
    var n = TtlNations.of(server, player)
    var at = null
    try {
      at = this.deskAt(server, player)
    } catch (e) {
      at = null
    }
    var s = at ? at.s : null
    var items = [{ slot: 4, item: 'minecraft:lectern', name: s ? `${s.name} (${this.tierOf(s)})` : 'Build Desk', color: '#1D71B8',
      lore: s ? [`Infrastructure ${s.infra} · slots ${s.buildings.length}/${this.slots(s)}`, `Happiness ${s.happiness}`] : [n ? `${n.rec.name}: no settlement here yet` : 'You are in no nation'] }]
    if (!s) items.push({ slot: 20, item: 'minecraft:oak_door', name: 'Found a settlement', color: '#FDC300', lore: ['The owner: /ttl settle found <name>', `Costs ${TtlEcon.text(TtlEcon.amount(this.sc().found_cost || { gold: 5 }))} from the treasury`] })
    else {
      items.push({ slot: 20, item: 'minecraft:bricks', name: `Buy ${this.num((this.conf().infra || {}).step, 50)} infrastructure`, color: '#FDC300', lore: [`Costs ${TtlEcon.text(this.stepCost(s.infra))} from the treasury`, 'The owner only'], command: 'ttl settle infra 1' })
      items.push({ slot: 22, item: 'minecraft:anvil', name: 'Register a building', color: '#009FE3', lore: ['/ttl settle register <type> <x1 y1 z1> <x2 y2 z2>', '/ttl settle types: what each type needs'] })
      items.push({ slot: 24, item: 'minecraft:writable_book', name: 'Settlement report', color: '#FFFFFF', lore: [], command: 'ttl settle' })
      if (typeof TtlWorkers !== 'undefined') items.push({ slot: 13, item: 'minecraft:iron_hoe', name: 'Workers and the Needs board', color: '#009FE3', lore: ['/ttl settle worker assign|hire <building> ...', 'What each worker lacks'], command: 'ttl settle needs' }) // CL3
      if (typeof TtlDefence !== 'undefined') items.push({ slot: 15, item: 'minecraft:shield', name: 'Defence', color: '#009FE3', lore: ['Guards, raids, ground and raid weight', '/ttl settle guard assign <id>'], command: 'ttl settle defence' }) // CL4
      if (typeof TtlStudies !== 'undefined') { items.push({ slot: 11, item: 'minecraft:bookshelf', name: 'Studies', color: '#009FE3', lore: ['Research-lite at a Library', '/ttl settle study start <id>'], command: 'ttl settle study' }); items.push({ slot: 9, item: 'minecraft:paper', name: 'Petitions', color: '#009FE3', lore: ['What the residents ask for', '/ttl settle petition take <n>'], command: 'ttl settle petition' }); items.push({ slot: 17, item: 'minecraft:saddle', name: 'Coaches', color: '#009FE3', lore: ['Ride along a road to a settlement', '/ttl settle coach <settlement>'], command: 'ttl settle coach' }) } // CL5
      items.push({ slot: 26, item: 'minecraft:scaffolding', name: 'Construction sites', color: '#009FE3', lore: ['/ttl settle templates: what can be built', '/ttl settle site start <template> <x> <y> <z>'], command: 'ttl settle site' }) // CL2
    }
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Build Desk', rows: 3, items: items })}`)
  }
}

TtlDay.step(20, 'settle', (server, day) => TtlSettle.daily(server))

BlockEvents.placed(event => {
  try {
    if (String(event.block.id) !== TtlSettle.DESK) return
    var p = event.player
    if (!p || !p.isPlayer()) return
    try {
      TtlSettle.addDesk(event.level.getServer(), p, event.block.x, event.block.y, event.block.z)
      p.tell(Text.gray('Build Desk set up. Right-click it for your settlement.'))
    } catch (why) {
      p.tell(Text.red(String(why)))
      event.cancel()
    }
  } catch (e) {
    console.error(`[ttl] settle: desk placement failed: ${e}`)
  }
})

BlockEvents.broken(event => {
  try {
    if (String(event.block.id) !== TtlSettle.DESK) return
    TtlSettle.removeDesk(event.level.getServer(), event.block.x, event.block.y, event.block.z)
  } catch (e) {
    console.error(`[ttl] settle: desk removal failed: ${e}`)
  }
})

BlockEvents.rightClicked(event => {
  try {
    if (String(event.block.id) !== TtlSettle.DESK || String(event.hand) !== 'MAIN_HAND') return
    var p = event.player
    if (!p || p.isShiftKeyDown()) return
    TtlSettle.menu(event.level.getServer(), p)
    event.cancel()
  } catch (e) {
    console.error(`[ttl] settle: desk menu failed: ${e}`)
  }
})

ServerEvents.recipes(event => {
  var missing = [TtlSettle.DESK, 'minecraft:lectern', 'minecraft:paper'].filter(id => !Item.exists(id))
  if (missing.length > 0) {
    console.warn(`[ttl] settle: Build Desk recipe not added, unknown items: ${missing.join(', ')}`)
    return
  }
  event.shapeless(TtlSettle.DESK, ['minecraft:lectern', 'minecraft:paper', 'minecraft:paper']).id('ttl:build_desk')
})
