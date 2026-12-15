// priority: 59
// Caravans and haul contracts (EP4, world/build/ECONOMY_POLITICS_DESIGN.md §5.5, §5.2 "Caravans", §5.10 S2; data
// design/data/market.toml [caravan] [caravan.haul], roads.toml choices caravan.raid / caravan.escort, events.toml caravan).
// THINGS MOVE ALONG THE ROADS. Built on EP3's road graph (life/road_charter.js: markets, the hub Tempest, static and
// chartered roads).
//   NPC CARAVAN  The director event `caravan` (or `/ttl caravan start <from> <to>`) sends a caravan between two ROAD-LINKED
//                markets: the route is the shortest road path (markets and hubs as nodes, roads as edges), a polyline,
//                walked in [caravan] minutes (45-60). Its position is a function of time (the record is the truth, GR1);
//                the entities exist only while a Life 2 soul is within spawn_radius of it ("spawned in pieces only near
//                souls", like the enemy camps): the caravan master (an Easy NPC preset), a pack animal with the cargo and
//                [caravan] guards guards. They WALK (world/npc_walk.js, [caravan.walk]; until 29/11 the master was teleported
//                along the road every poll and the guards hopped after him): the master pathfinds to a waypoint a few blocks
//                ahead of the record's position on the road polyline, the pack animal and the guards walk to their places
//                behind him; a stuck one hops, and is put in place only as the last resort. A Life 2 soul within escort_radius in at
//                least escort_deciles tenths of the road is an ESCORT. ARRIVAL: P +arrive_p at both markets, the destination's
//                shops restock, every escort is paid escort_pay FROM THE DESTINATION COFFER (never more than it holds) and
//                takes the good route caravan.escort (reputation with the caravan's faction). RAID: a Life 2 soul who kills
//                the master or the pack animal takes the dark route caravan.raid (chaos, the caravan's faction -20, Orc Horde
//                and Outcast +10: TtlRoads.pay), gets the cargo (the cargo table), the guards turn on it, P raid_p at both
//                markets. Killed by anything else: lost on the road (P raid_p, nobody pays a route).
//   HAUL CONTRACT At a keeper of market A, `/ttl caravan haul <B>` buys a sealed trade crate (ttl:trade_crate, or sealed paper
//                until that startup item exists) for [caravan.haul] value: a sink at A (coffer_pct of it into A's coffer, as a
//                purchase). Delivered to a keeper of B within the time limit (minutes_base + minutes_per_100 x road distance;
//                straight line x offroad_mult when no road joins them): B's coffer pays value x (1 + margin + road_margin when
//                road-linked + want_margin when B wants a good of A's specialities), never more than it holds (a faucet),
//                P +p at both. One open crate per soul, per_day a day.
//   Nation markets (EP6) get caravan stops and dues later: TtlCaravan.route() already passes their nodes.
// SO-S2 reads TtlCaravan.onRoad (the expedition job `escort`) and TtlCaravan.haulQuote (the job `trade_run`).
// API: TtlCaravan.start(server, from, to, opts) · onRoad(server) · route(server, from, to) · pos(c, t) · arrive(server, id) ·
//      raid(server, player, id) · lost(server, id) · haulQuote(server, from, to) · haul(server, player, to) · deliver(server,
//      player) · poll(server)
// Server persistentData `ttl.caravans` (JSON {seq, list: {id: {id, from, to, faction, pts: [[x, z]], cum: [d], len, s, d, st:
//   road|arrived|raided|lost, esc: {uuid: [decile]}, names: {uuid: name}, cargo: [{item, n}], test, by}}, hist: [last 20],
//   week: {wk, arrived, raided}}); `ttl.caravan.loop` (loop stamp). Player `ttl.haul` (JSON {day, n, open: {rid, from, to,
//   value, pay, until, item}}). Entity tags ttl.caravan, ttl.caravan.<id>, ttl.caravan.role.master|cargo|guard.
const TtlCaravan = {
  KEY: 'ttl.caravans',
  PKEY: 'ttl.haul',
  TAG: 'ttl.caravan',
  M: 60000,

  conf() {
    return (TtlData.market && TtlData.market.caravan) || {}
  },

  hconf() {
    return this.conf().haul || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  read(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] caravan: state unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.list || typeof v.list !== 'object') v.list = {}
    if (!Array.isArray(v.hist)) v.hist = []
    if (!v.week || v.week.wk !== TtlEcon.weekKey()) v.week = { wk: TtlEcon.weekKey(), arrived: 0, raided: 0 }
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  onRoad(server) {
    var v = this.read(server)
    return Object.keys(v.list).map(k => v.list[k]).filter(c => c.st === 'road' && !c.test)
  },

  title(m) {
    return TtlMarket.title(m)
  },

  // ---- the route ------------------------------------------------------------------------------------------------------

  dist(a, b) {
    var dx = Number(a[0]) - Number(b[0])
    var dz = Number(a[1]) - Number(b[1])
    return Math.sqrt(dx * dx + dz * dz)
  },

  nearestIndex(pts, p) {
    var best = 0
    var bd = 1e18
    for (var i = 0; i < pts.length; i++) {
      var d = this.dist(pts[i], p)
      if (d < bd) {
        bd = d
        best = i
      }
    }
    return best
  },

  // The point of road `a` closest to road `b` (their junction).
  junction(a, b) {
    var best = a[0]
    var bd = 1e18
    for (var i = 0; i < a.length; i++) {
      for (var j = 0; j < b.length; j += 2) {
        var d = this.dist(a[i], b[j])
        if (d < bd) {
          bd = d
          best = a[i]
        }
      }
    }
    return best
  },

  // The shortest road path between two markets: {nodes, pts: [[x, z]], len} or null (no road joins them).
  route(server, from, to) {
    if (typeof TtlRoadCharter === 'undefined') return null
    var g = TtlRoadCharter.graph(server)
    var start = `m:${from}`
    var goal = `m:${to}`
    if (!g.nodes[start] || !g.nodes[goal]) return null
    var dist = {}
    var prev = {}
    dist[start] = 0
    var open = [start]
    while (open.length) {
      open.sort((a, b) => dist[a] - dist[b])
      var cur = open.shift()
      if (cur === goal) break
      ;(g.adj[cur] || []).forEach(nx => {
        var w = g.roads[nx] ? Number(g.roads[nx].len) : 0
        var d = dist[cur] + w
        if (dist[nx] === undefined || d < dist[nx]) {
          dist[nx] = d
          prev[nx] = cur
          open.push(nx)
        }
      })
    }
    if (dist[goal] === undefined) return null
    var nodes = [goal]
    while (nodes[0] !== start) nodes.unshift(prev[nodes[0]])
    var self = this
    var pts = [g.nodes[start]]
    nodes.forEach((n, i) => {
      if (!g.roads[n]) return
      var rp = g.roads[n].pts
      var a = pts[pts.length - 1]
      var nx = nodes[i + 1]
      var b = g.roads[nx] ? self.junction(rp, g.roads[nx].pts) : g.nodes[nx]
      var ia = self.nearestIndex(rp, a)
      var ib = self.nearestIndex(rp, b)
      var step = ia <= ib ? 1 : -1
      for (var k = ia; k !== ib + step; k += step) pts.push(rp[k])
    })
    pts.push(g.nodes[goal])
    return { nodes: nodes, pts: pts, len: Math.round(dist[goal]) }
  },

  cumulate(pts) {
    var cum = [0]
    for (var i = 1; i < pts.length; i++) cum.push(cum[i - 1] + this.dist(pts[i - 1], pts[i]))
    return cum
  },

  // The point at progress t (0-1) and the next point ahead (for facing).
  pos(c, t) {
    var total = c.cum[c.cum.length - 1] || 1
    return this.at(c, Math.max(0, Math.min(1, t)) * total)
  },

  // The point `at` blocks along the road (clamped to its ends) and the next road point ahead.
  at(c, at) {
    var total = c.cum[c.cum.length - 1] || 1
    at = Math.max(0, Math.min(total, at))
    var i = 1
    while (i < c.cum.length - 1 && c.cum[i] < at) i++
    var seg = c.cum[i] - c.cum[i - 1] || 1
    var f = (at - c.cum[i - 1]) / seg
    var a = c.pts[i - 1]
    var b = c.pts[i]
    return { x: Number(a[0]) + (Number(b[0]) - Number(a[0])) * f, z: Number(a[1]) + (Number(b[1]) - Number(a[1])) * f, nx: Number(b[0]), nz: Number(b[1]) }
  },

  // Blocks along the road of the point of the road nearest to (x, z). `hint` (the last answer) keeps the search on the
  // stretch around it, so a road that doubles back does not snap the master onto its other leg.
  along(c, x, z, hint) {
    var best = 0
    var bd = 1e18
    for (var i = 1; i < c.pts.length; i++) {
      var c0 = Number(c.cum[i - 1])
      var c1 = Number(c.cum[i])
      if (hint !== undefined && (c1 < hint - 48 || c0 > hint + 96)) continue
      var ax = Number(c.pts[i - 1][0])
      var az = Number(c.pts[i - 1][1])
      var bx = Number(c.pts[i][0]) - ax
      var bz = Number(c.pts[i][1]) - az
      var l2 = bx * bx + bz * bz
      var f = l2 > 0 ? Math.max(0, Math.min(1, ((x - ax) * bx + (z - az) * bz) / l2)) : 0
      var px = ax + bx * f - x
      var pz = az + bz * f - z
      var d = px * px + pz * pz
      if (d < bd) {
        bd = d
        best = c0 + (c1 - c0) * f
      }
    }
    return bd < 1e18 ? best : (hint || 0)
  },

  progress(c, now) {
    return (Number(now) - Number(c.s)) / Math.max(1, Number(c.d))
  },

  // ---- start, arrive, raid ---------------------------------------------------------------------------------------------

  pairs(server) {
    var out = []
    var ms = TtlMarket.markets().map(m => String(m.id))
    var self = this
    ms.forEach(a => {
      var d = typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.reach(server, `m:${a}`) : {}
      ms.forEach(b => { if (a !== b && d[`m:${b}`] !== undefined) out.push([a, b]) })
    })
    return out
  },

  cargoRoll(server, id) {
    var u = TtlBattle.draws(server, `caravan:${id}`, 8)
    return (this.conf().cargo || []).map((c, i) => {
      var r = c.count || [1, 1]
      return { item: String(c.item), n: Number(r[0]) + Math.floor(Number(u[i % u.length]) * (Number(r[1]) - Number(r[0]) + 1)) }
    }).filter(c => c.n > 0)
  },

  // Starts a caravan. opts: {test: [[x, z], ...] (a test route instead of the road), minutes, by}.
  start(server, from, to, opts) {
    opts = opts || {}
    var a = TtlMarket.market(from)
    var b = TtlMarket.market(to)
    if (a.roving || b.roving || a.id === b.id) throw 'A caravan goes between two markets.'
    var v = this.read(server)
    var road = Object.keys(v.list).map(k => v.list[k]).filter(c => c.st === 'road' && !c.test)
    if (!opts.test && road.length >= this.num(this.conf().max_on_road, 2)) throw `${road.length} caravans are on the road already.`
    if (!opts.test && road.some(c => c.from === a.id && c.to === b.id)) throw `A caravan from ${this.title(a.id)} to ${this.title(b.id)} is on the road already.`
    var r = opts.test ? { nodes: [], pts: opts.test, len: 0 } : this.route(server, a.id, b.id)
    if (!r) throw `No road joins ${this.title(a.id)} and ${this.title(b.id)}.`
    var range = this.conf().minutes || [45, 60]
    v.seq += 1
    var id = `c${v.seq}`
    var u = TtlBattle.draws(server, `caravan:${id}:time`, 1)[0]
    var minutes = opts.minutes ? Number(opts.minutes) : Number(range[0]) + Math.floor(u * (Number(range[1]) - Number(range[0]) + 1))
    var cum = this.cumulate(r.pts)
    var c = { id: id, from: a.id, to: b.id, faction: String(a.faction || ''), pts: r.pts, cum: cum, len: r.len || Math.round(cum[cum.length - 1]), s: Date.now(), d: minutes * this.M,
      st: 'road', esc: {}, names: {}, cargo: this.cargoRoll(server, id), test: !!opts.test, by: String(opts.by || 'director'), nodes: r.nodes }
    v.list[id] = c
    this.write(server, v)
    console.info(`[ttl] caravan: ${id} sets out from ${a.id} for ${b.id} (${c.len} blocks, ${minutes} min${c.test ? ', test route' : ''}, by ${c.by})`)
    return c
  },

  finishRecord(v, c, st) {
    c.st = st
    c.end = Date.now()
    delete v.list[c.id]
    v.hist.push({ id: c.id, from: c.from, to: c.to, st: st, end: c.end, esc: Object.keys(c.esc).length, test: c.test })
    v.hist = v.hist.slice(-20)
    if (!c.test) {
      if (st === 'arrived') v.week.arrived = Number(v.week.arrived || 0) + 1
      else v.week.raided = Number(v.week.raided || 0) + 1
    }
    v.last = { id: c.id, st: st, esc: Object.keys(c.esc).filter(u => c.esc[u].length >= this.num(this.conf().escort_deciles, 3)).length }
  },

  bumpP(server, mid, n, why) {
    try {
      var st = TtlMarket.read(server)
      TtlMarket.setP(server, mid, TtlMarket.pOf(st, TtlMarket.market(mid)) + Number(n), why)
    } catch (e) {
      console.error(`[ttl] caravan: prosperity of ${mid} failed: ${e}`)
    }
  },

  // The destination's shops refill today's stock (the caravan brought it).
  restock(server, mid) {
    try {
      var st = TtlShop.sread(server)
      var shops = (TtlShop.conf().shop || []).filter(s => String(s.market) === String(mid)).map(s => String(s.id))
      Object.keys(st.sold || {}).forEach(k => { if (shops.indexOf(k.split(':')[0]) >= 0) delete st.sold[k] })
      TtlShop.swrite(server, st)
    } catch (e) {
      console.error(`[ttl] caravan: restock of ${mid} failed: ${e}`)
    }
  },

  arrive(server, id) {
    var v = this.read(server)
    var c = v.list[String(id)]
    if (!c || c.st !== 'road') return null
    var need = this.num(this.conf().escort_deciles, 3)
    var self = this
    this.bumpP(server, c.from, this.num(this.conf().arrive_p, 4), `caravan ${c.id} arrived`)
    this.bumpP(server, c.to, this.num(this.conf().arrive_p, 4), `caravan ${c.id} arrived`)
    this.restock(server, c.to)
    var pay = TtlEcon.amount(this.conf().escort_pay || { bronze: 25 })
    var paid = []
    Object.keys(c.esc).forEach(uuid => {
      if ((c.esc[uuid] || []).length < need) return
      var n = TtlMarket.cofferPay(server, c.to, pay)
      var p = TtlSub.online(server, uuid)
      if (p) {
        if (n > 0) TtlEcon.pay(server, p, n, `caravan:escort:${c.to}`)
        try {
          if (typeof TtlRoads !== 'undefined') TtlRoads.pay(server, p, { id: 'caravan.escort', road: 'good', faction: c.faction || null, reason: `escorted caravan ${c.id}` })
        } catch (e) {
          console.error(`[ttl] caravan: escort route failed: ${e}`)
        }
        p.tell(Text.green(`The caravan reached ${self.title(c.to)}. ${n > 0 ? `The city pays you ${TtlEcon.text(n)} for the escort.` : 'The city coffer is empty.'}`))
      } else if (n > 0) {
        TtlAway.purse(server, uuid, n, `caravan:escort:${c.to}`)
        try {
          TtlAway.note(server, uuid, 'market', { place: self.title(c.to), what: 'the caravan you escorted arrived' }, { coins: n, key: `caravan:${c.id}` })
        } catch (e) {
          console.error(`[ttl] caravan: ledger line failed: ${e}`)
        }
      }
      paid.push(`${c.names[uuid] || uuid} ${n}`)
    })
    this.finishRecord(v, c, 'arrived')
    this.write(server, v)
    this.despawn(server, c.id)
    console.info(`[ttl] caravan: ${c.id} arrived at ${c.to} (P +${this.num(this.conf().arrive_p, 4)} at ${c.from} and ${c.to}); escorts paid: ${paid.join(', ') || 'none'}`)
    return c
  },

  // A soul killed the master or the pack animal: the dark route, the cargo, the guards turn on it.
  raid(server, player, id) {
    var v = this.read(server)
    var c = v.list[String(id)]
    if (!c || c.st !== 'road') return null
    var rp = this.num(this.conf().raid_p, -6)
    this.bumpP(server, c.from, rp, `caravan ${c.id} raided`)
    this.bumpP(server, c.to, rp, `caravan ${c.id} raided`)
    var res = null
    try {
      if (typeof TtlRoads !== 'undefined') res = TtlRoads.pay(server, player, { id: 'caravan.raid', road: 'dark', faction: c.faction || null, reason: `raided caravan ${c.id}` })
    } catch (e) {
      console.error(`[ttl] caravan: raid route failed: ${e}`)
    }
    c.cargo.forEach(it => TtlCmd.run(server, `give ${player.username} ${it.item} ${it.n}`))
    var tag = `${this.TAG}.${c.id}`
    try {
      server.getLevel('minecraft:overworld').getEntities().forEach(e => {
        if (!e.getTags().contains(tag) || !e.getTags().contains(`${this.TAG}.role.guard`)) return
        try {
          e.setTarget(player)
        } catch (err) {
          // a guard without a target slot
        }
      })
    } catch (e) {
      console.warn(`[ttl] caravan: guards could not turn: ${e}`)
    }
    c.raider = String(player.username)
    if (typeof TtlNotice !== 'undefined') try { var rn = TtlNations.of(server, player); if (rn) TtlNotice.heat(server, rn.key, 'caravan_raided') } catch (e) { console.error(`[ttl] caravan: notice heat failed: ${e}`) } // GD-T12b: caravan_raided (dark)
    this.finishRecord(v, c, 'raided')
    this.write(server, v)
    // The master and the cargo are gone at once; the guards fight on for guard_linger_seconds.
    this.despawn(server, c.id, ['master', 'cargo'])
    var self = this
    server.scheduleInTicks(this.num(this.conf().guard_linger_seconds, 60) * 20, () => self.despawn(server, c.id))
    console.info(`[ttl] caravan: ${c.id} (${c.from} -> ${c.to}) raided by ${player.username} (P ${rp} at both; rep ${res ? JSON.stringify(res.rep) : '-'})`)
    player.tell(Text.red(`You raided the ${this.title(c.from)} caravan. Its guards turn on you.`))
    return c
  },

  lost(server, id) {
    var v = this.read(server)
    var c = v.list[String(id)]
    if (!c || c.st !== 'road') return null
    var rp = this.num(this.conf().raid_p, -6)
    this.bumpP(server, c.from, rp, `caravan ${c.id} lost`)
    this.bumpP(server, c.to, rp, `caravan ${c.id} lost`)
    this.finishRecord(v, c, 'lost')
    this.write(server, v)
    this.despawn(server, c.id)
    console.info(`[ttl] caravan: ${c.id} (${c.from} -> ${c.to}) lost on the road`)
    return c
  },

  // ---- entities ---------------------------------------------------------------------------------------------------------

  count(server, id, role) {
    return TtlCmd.run(server, `execute if entity @e[tag=${this.TAG}.${id}${role ? `,tag=${this.TAG}.role.${role}` : ''}]`)
  },

  despawn(server, id, roles) {
    var tag = `${this.TAG}.${id}`
    var self = this
    try {
      server.getLevel('minecraft:overworld').getEntities().forEach(e => {
        if (!e.getTags().contains(tag)) return
        if (roles && !roles.some(r => e.getTags().contains(`${self.TAG}.role.${r}`))) return
        if (String(e.type).indexOf('easy_npc:') === 0 && typeof TtlSideNpc !== 'undefined') TtlSideNpc.remove(server, e)
        else e.discard()
      })
    } catch (e) {
      console.error(`[ttl] caravan: despawning ${id} failed: ${e}`)
    }
  },

  spawn(server, c, p) {
    var tags = [this.TAG, `${this.TAG}.${c.id}`]
    var x = Math.floor(p.x) + 0.5
    var z = Math.floor(p.z) + 0.5
    // The ground: the probe's floor on a test route, else the heightmap (read through a marker).
    var pos = { dim: 'minecraft:overworld', x: x, y: this.num(this.conf().test_y, 150), z: z }
    if (!c.test) {
      // Ask the heightmap for y through a marker: summon at y 0, then tp it over motion_blocking_no_leaves.
      TtlCmd.run(server, `execute in minecraft:overworld run summon minecraft:marker ${x} 0 ${z} {Tags:["ttl.caravan.probe"]}`)
      TtlCmd.run(server, `execute in minecraft:overworld positioned ${x} 0 ${z} positioned over motion_blocking_no_leaves run tp @e[tag=ttl.caravan.probe,limit=1] ~ ~ ~`)
      var mk = null
      server.getLevel('minecraft:overworld').getEntities().forEach(e => { if (!mk && e.getTags().contains('ttl.caravan.probe')) mk = e })
      pos.y = mk ? Math.floor(mk.y) : 100
      TtlCmd.run(server, 'kill @e[tag=ttl.caravan.probe]')
    }
    var walk = this.walking()
    var m = TtlSideNpc.spawn(server, pos, String(this.conf().master_preset || 'ttl_client_caravan_master'), tags.concat([`${this.TAG}.role.master`]))
    if (m) {
      TtlCmd.run(server, `data merge entity ${m.uuid} {NoAI:${walk ? 0 : 1}b,PersistenceRequired:1b}`)
      if (walk) TtlWalk.prepare(server, m)
    }
    var n = this.num(this.conf().guards, 2)
    for (var i = 0; i < n; i++) {
      var gp = { dim: pos.dim, x: x + (i % 2 ? 2 : -2), y: pos.y, z: z + 1 }
      var g = TtlSideNpc.spawn(server, gp, String(this.conf().guard_preset || 'ttl_adv_dwarf_axe'), tags.concat([`${this.TAG}.role.guard`]))
      if (g) {
        TtlCmd.run(server, `data merge entity ${g.uuid} {PersistenceRequired:1b}`)
        // The guard preset is the town adventurer's: its stroll and back-to-home objectives would pull it to where it spawned.
        if (walk) TtlWalk.prepare(server, g)
      }
    }
    var pack = String(this.conf().pack || 'minecraft:mule')
    var ctags = tags.concat([`${this.TAG}.role.cargo`])
    TtlCmd.run(server, `execute in minecraft:overworld run summon ${pack} ${x} ${pos.y} ${z - 2} {Tags:${JSON.stringify(ctags)},NoAI:${walk ? 0 : 1}b,PersistenceRequired:1b,ChestedHorse:1b,Tame:1b,CustomName:'${JSON.stringify({ text: `${this.title(c.from)} caravan` })}'}`)
    this.ws[c.id] = { s: this.progress(c, Date.now()) * (c.cum[c.cum.length - 1] || 1) }
    console.info(`[ttl] caravan: ${c.id} spawned near a soul at ${Math.floor(x)} ${pos.y} ${Math.floor(z)} (master ${m ? 'yes' : 'no'})`)
  },

  // ---- walking (world/npc_walk.js) --------------------------------------------------------------------------------------

  // In memory: caravan id -> {s} (the master's last place along the road, the projection's hint).
  ws: {},

  wconf() {
    return this.conf().walk || {}
  },

  walking() {
    return this.wconf().enabled !== false && typeof TtlWalk !== 'undefined'
  },

  // The caravan's entities: {master, cargo: [], guard: []}.
  members(server, c) {
    var tag = `${this.TAG}.${c.id}`
    var out = { master: null, cargo: [], guard: [] }
    var self = this
    server.getLevel('minecraft:overworld').getEntities().forEach(e => {
      if (!e.isAlive() || !e.getTags().contains(tag)) return
      if (e.getTags().contains(`${self.TAG}.role.master`)) out.master = e
      else if (e.getTags().contains(`${self.TAG}.role.cargo`)) out.cargo.push(e)
      else if (e.getTags().contains(`${self.TAG}.role.guard`)) out.guard.push(e)
    })
    return out
  },

  groundY(server, c, x, z, dflt) {
    return c.test ? this.num(this.conf().test_y, 150) : TtlWalk.ground(server, 'minecraft:overworld', x, z, dflt)
  },

  fighting(e) {
    try {
      var t = e.getTarget()
      return !!t && t.isAlive()
    } catch (x) {
      return false
    }
  },

  // One walking step of a caravan near a soul: the master to a waypoint just ahead of the record's place on the road (never
  // more than `step` blocks along the road from where he is, so every path stays short), the pack animal and the guards to
  // their places behind him. A master `catchup` blocks behind the record (or a follower that far from him) is put in place
  // at once: the last resort, like a stuck one (TtlWalk.go).
  walk(server, c, t) {
    var w = this.wconf()
    var mem = this.members(server, c)
    var m = mem.master
    if (!m) return
    var total = c.cum[c.cum.length - 1] || 1
    var sched = Math.max(0, Math.min(1, t)) * total
    var ws = this.ws[c.id] || (this.ws[c.id] = { s: sched })
    var sm = this.along(c, m.getX(), m.getZ(), ws.s)
    ws.s = sm
    var lag = sched - sm
    var catchup = this.num(w.catchup, 48)
    if (lag > catchup) {
      var back = this.at(c, sched)
      var by = this.groundY(server, c, back.x, back.z, m.getY())
      m.teleportTo(back.x, by, back.z)
      TtlWalk.noteTeleport(m)
      ws.s = sched
      sm = sched
      console.info(`[ttl] caravan: ${c.id} master was ${Math.round(lag)} blocks behind the road record, put back on it (last resort)`)
    } else if (!this.fighting(m)) {
      var goal = Math.min(sched + this.num(w.lead, 6), sm + this.num(w.step, 12), total)
      if (goal <= sm + 0.5) {
        TtlWalk.stop(m)
      } else {
        var g = this.at(c, goal)
        var speed = lag > 8 ? this.num(w.fast, 4.8) : lag > 2 ? this.num(w.speed, 3.2) : this.num(w.slow, 2.2)
        TtlWalk.go(server, m, g.x, this.groundY(server, c, g.x, g.z, m.getY()), g.z, speed, { teleport: true })
      }
    }
    // Places behind the master: the pack animal right behind, the guards in pairs left and right further back.
    var here = this.at(c, sm)
    var prev = this.at(c, sm - 3)
    var dx = here.x - prev.x
    var dz = here.z - prev.z
    var dl = Math.sqrt(dx * dx + dz * dz)
    if (dl < 0.01) {
      var nx = this.at(c, sm + 3)
      dx = nx.x - here.x
      dz = nx.z - here.z
      dl = Math.sqrt(dx * dx + dz * dz) || 1
    }
    dx /= dl
    dz /= dl
    var mx = m.getX()
    var mz = m.getZ()
    var self = this
    var follow = (e, back, side) => {
      var px = mx - dx * back - dz * side
      var pz = mz - dz * back + dx * side
      var ex = e.getX() - mx
      var ez = e.getZ() - mz
      var far = Math.sqrt(ex * ex + ez * ez)
      if (self.fighting(e) && far < 24) return
      var py = self.groundY(server, c, px, pz, m.getY())
      if (far > catchup) {
        e.teleportTo(px, py, pz)
        TtlWalk.noteTeleport(e)
        console.info(`[ttl] caravan: ${c.id} ${e.type} was ${Math.round(far)} blocks from its master, put back with him (last resort)`)
        return
      }
      var sp = far > 8 ? self.num(w.fast, 4.8) : far > 4 ? self.num(w.speed, 3.2) + 1 : self.num(w.speed, 3.2)
      TtlWalk.go(server, e, px, py, pz, sp, { teleport: true, arrive: 1.2 })
    }
    mem.cargo.forEach(e => follow(e, 2.5, 0))
    mem.guard.forEach((e, i) => follow(e, 3 + 2 * Math.floor(i / 2), i % 2 ? 2 : -2))
  },

  // Moves the caravan's entities to its place on the road; the guards follow when they fall behind. The old way (walk.enabled
  // = false): teleports every poll.
  move(server, c, p) {
    var tag = `${this.TAG}.${c.id}`
    var x = Math.floor(p.x * 10) / 10
    var z = Math.floor(p.z * 10) / 10
    var face = `facing ${Math.floor(p.nx)} ~ ${Math.floor(p.nz)}`
    if (c.test) TtlCmd.run(server, `execute in minecraft:overworld run tp @e[tag=${tag},tag=${this.TAG}.role.master] ${x} ${this.num(this.conf().test_y, 150)} ${z} ${face}`)
    else TtlCmd.run(server, `execute in minecraft:overworld positioned ${x} 0 ${z} positioned over motion_blocking_no_leaves run tp @e[tag=${tag},tag=${this.TAG}.role.master] ~ ~ ~ ${face}`)
    TtlCmd.run(server, `execute as @e[tag=${tag},tag=${this.TAG}.role.master,limit=1] at @s run tp @e[tag=${tag},tag=${this.TAG}.role.cargo] ^ ^ ^-2`)
    TtlCmd.run(server, `execute as @e[tag=${tag},tag=${this.TAG}.role.guard] at @s unless entity @e[tag=${tag},tag=${this.TAG}.role.master,distance=..10] run tp @s @e[tag=${tag},tag=${this.TAG}.role.master,limit=1]`)
  },

  souls(server, p, r) {
    var out = []
    server.getPlayerList().getPlayers().forEach(pl => {
      if (String(pl.level.dimension) !== 'minecraft:overworld' || TtlLife.phase(pl) !== 'life2') return
      if (pl.isSpectator && pl.isSpectator()) return
      if (Math.abs(pl.x - p.x) <= r && Math.abs(pl.z - p.z) <= r) out.push(pl)
    })
    return out
  },

  // One pass: arrivals, entities near souls, escorts.
  poll(server) {
    var v = this.read(server)
    var now = Date.now()
    var self = this
    var due = []
    var changed = false
    Object.keys(v.list).forEach(id => {
      var c = v.list[id]
      if (c.st !== 'road') return
      var t = self.progress(c, now)
      if (t >= 1) {
        due.push(id)
        return
      }
      var p = self.pos(c, t)
      var sr = self.num(self.conf().spawn_radius, 64)
      var near = self.souls(server, p, sr)
      var have = self.count(server, c.id, '') > 0
      if (near.length) {
        if (!have) self.spawn(server, c, p)
        if (self.walking()) {
          try {
            self.walk(server, c, t)
          } catch (e) {
            console.error(`[ttl] caravan: ${c.id} walking failed: ${e}`)
          }
        } else self.move(server, c, p)
        var dec = Math.floor(Math.max(0, Math.min(0.999, t)) * 10)
        self.souls(server, p, self.num(self.conf().escort_radius, 32)).forEach(pl => {
          var u = TtlLife.uuid(pl)
          c.esc[u] = c.esc[u] || []
          if (c.esc[u].indexOf(dec) < 0) {
            c.esc[u].push(dec)
            changed = true
          }
          c.names[u] = String(pl.username)
        })
      } else if (have && !self.souls(server, p, sr + 32).length) {
        // No soul within reach: the entities go and the caravan travels on as a record (simulated, never walked unseen).
        self.despawn(server, c.id)
        delete self.ws[c.id]
      }
    })
    if (changed) this.write(server, v)
    due.forEach(id => self.arrive(server, id))
  },

  // At (re)load: entities of caravans no longer on the road are removed (a stale chunk copy, a restart mid-raid).
  reconcile(server) {
    var v = this.read(server)
    var self = this
    var gone = 0
    try {
      server.getLevel('minecraft:overworld').getEntities().forEach(e => {
        if (!e.getTags().contains(self.TAG)) return
        var arr = e.getTags().toArray()
        var cid = null
        for (var i = 0; i < arr.length; i++) {
          var t = String(arr[i])
          if (/^ttl\.caravan\.c\d+$/.test(t)) cid = t.substring(12)
        }
        if (cid && v.list[cid] && v.list[cid].st === 'road') return
        if (String(e.type).indexOf('easy_npc:') === 0 && typeof TtlSideNpc !== 'undefined') TtlSideNpc.remove(server, e)
        else e.discard()
        gone++
      })
    } catch (e) {
      console.error(`[ttl] caravan: reconcile failed: ${e}`)
    }
    if (gone) console.info(`[ttl] caravan: ${gone} stray caravan entities removed`)
  },

  // ---- haul contracts ---------------------------------------------------------------------------------------------------

  anchor(mid) {
    var m = TtlMarket.market(mid)
    var a = typeof TtlAnchors !== 'undefined' && m && m.anchor ? TtlAnchors[String(m.anchor)] : null
    return a ? [Number(a.x), Number(a.z)] : null
  },

  // {linked, dist, value, margin, pay, profit, minutes, want} for a crate from A to B.
  haulQuote(server, from, to) {
    var h = this.hconf()
    var a = TtlMarket.market(from)
    var b = TtlMarket.market(to)
    var d = typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.reach(server, `m:${a.id}`) : {}
    var linked = d[`m:${b.id}`] !== undefined
    var pa = this.anchor(a.id)
    var pb = this.anchor(b.id)
    var dist = linked ? Number(d[`m:${b.id}`]) : pa && pb ? this.dist(pa, pb) * this.num(h.offroad_mult, 1.5) : 0
    var specs = (a.specialities || []).map(String)
    var st = TtlMarket.read(server)
    var want = (st.wants[b.id] || []).some(w => {
      if (Number(w.left) <= 0) return false
      try {
        return specs.indexOf(String(TtlShop.good(w.good).category)) >= 0
      } catch (e) {
        return false
      }
    })
    var value = TtlEcon.amount(h.value || { bronze: 60 })
    var margin = this.num(h.margin, 0.15) + (linked ? this.num(h.road_margin, 0.1) : 0) + (want ? this.num(h.want_margin, 0.15) : 0)
    var pay = Math.round(value * (1 + margin))
    return { linked: linked, dist: Math.round(dist), value: value, margin: Math.round(margin * 100) / 100, pay: pay, profit: pay - value, want: want,
      minutes: Math.round(this.num(h.minutes_base, 20) + this.num(h.minutes_per_100, 2) * dist / 100) }
  },

  pread(player) {
    var p = {}
    try {
      var raw = TtlStore.getRaw(player.persistentData, this.PKEY)
      p = raw ? JSON.parse(raw) : {}
    } catch (e) {
      p = {}
    }
    if (!p || typeof p !== 'object') p = {}
    var day = TtlDay.index(Date.now())
    if (p.day !== day) {
      p.day = day
      p.n = 0
    }
    return p
  },

  pwrite(player, p) {
    TtlStore.putJSON(player.persistentData, this.PKEY, p)
  },

  crateItem() {
    try {
      if (Item.exists('ttl:trade_crate')) return 'ttl:trade_crate'
    } catch (e) {
      // no registry read: the paper stands in
    }
    return 'minecraft:paper'
  },

  cratePredicate(o) {
    return `${o.item}[minecraft:custom_data={ttl_haul:"${o.rid}"}]`
  },

  haul(server, player, to) {
    if (TtlLife.phase(player) !== 'life2') throw 'Haul contracts are for souls in their second life.'
    var from = TtlReq.nearMarket(server, player, null)
    if (!from) throw 'Buy a trade crate at a market\'s keeper.'
    var b = TtlMarket.markets().filter(m => String(m.id) === String(to).toLowerCase())[0]
    if (!b) throw `No market ${to} (${TtlMarket.markets().map(m => m.id).join(', ')}).`
    if (String(b.id) === from) throw 'A crate goes to another market.'
    var p = this.pread(player)
    var h = this.hconf()
    if (p.open) {
      if (Date.now() <= Number(p.open.until)) throw `You carry a crate for ${this.title(p.open.to)} already.`
      this.lapse(server, player, p)
    }
    if (Number(p.n) >= this.num(h.per_day, 2)) throw `${this.num(h.per_day, 2)} crates a day.`
    var q = this.haulQuote(server, from, b.id)
    if (!(q.dist > 0)) throw `${this.title(b.id)} cannot be reached from here.`
    var coffer = Number(TtlMarket.read(server).coffer[String(b.id)] || 0)
    if (coffer < q.pay) throw `The ${this.title(b.id)} coffer could not pay for the crate (${TtlEcon.text(q.pay)}).`
    if (!TtlEcon.canPay(player, q.value)) throw `A trade crate costs ${TtlEcon.text(q.value)}.`
    if (!TtlEcon.charge(server, player, q.value, `haul:crate:${from}`)) throw `A trade crate costs ${TtlEcon.text(q.value)}.`
    // As a purchase at A: its coffer keeps its share, the trade counts for its prosperity.
    try {
      var st = TtlMarket.read(server)
      st.coffer[from] = Number(st.coffer[from] || 0) + Math.floor(q.value * Number(TtlShop.set().coffer_pct || 0))
      TtlMarket.write(server, st)
      TtlMarket.sold(server, from, q.value)
    } catch (e) {
      console.error(`[ttl] caravan: crate coffer share failed: ${e}`)
    }
    var item = this.crateItem()
    var rid = `h${Date.now() % 100000000}_${player.username}`
    var o = { rid: rid, from: from, to: String(b.id), value: q.value, pay: q.pay, until: Date.now() + q.minutes * this.M, item: item }
    var name = TtlSide.snbtText({ text: `Trade crate for ${this.title(b.id)}`, italic: false, color: 'gold' })
    var lore = TtlSide.snbtText({ text: `Sealed at ${this.title(from)}. Deliver to a keeper of ${this.title(b.id)} within ${q.minutes} minutes.`, italic: true, color: 'gray' })
    TtlCmd.run(server, `give ${player.username} ${item}[minecraft:custom_name=${name},minecraft:lore=[${lore}],minecraft:custom_data={ttl_haul:"${rid}"}] 1`)
    p.open = o
    p.n = Number(p.n || 0) + 1
    this.pwrite(player, p)
    console.info(`[ttl] caravan: ${player.username} bought a crate ${rid} ${from} -> ${b.id} for ${q.value} (pays ${q.pay}, margin ${q.margin}, ${q.linked ? 'road' : 'off-road'} ${q.dist} blocks, ${q.minutes} min)`)
    player.tell(Text.gold(`A sealed crate for ${this.title(b.id)}: deliver it within ${q.minutes} minutes for ${TtlEcon.text(q.pay)}${q.linked ? ' (road-linked)' : ''}.`))
    return o
  },

  lapse(server, player, p) {
    if (!p.open) return
    TtlCmd.run(server, `clear ${player.username} ${this.cratePredicate(p.open)} 64`)
    player.tell(Text.gray(`Your crate for ${this.title(p.open.to)} lapsed.`))
    console.info(`[ttl] caravan: ${player.username}'s crate ${p.open.rid} lapsed`)
    delete p.open
    this.pwrite(player, p)
  },

  deliver(server, player) {
    var p = this.pread(player)
    var o = p.open
    if (!o) throw 'You carry no trade crate.'
    if (Date.now() > Number(o.until)) {
      this.lapse(server, player, p)
      throw 'Too late: the crate\'s seal has lapsed.'
    }
    var here = TtlReq.nearMarket(server, player, null)
    if (here !== o.to) throw `Deliver the crate to a keeper of ${this.title(o.to)}.`
    if (!(Number(TtlCmd.run(server, `clear ${player.username} ${this.cratePredicate(o)} 0`)) >= 1)) throw 'You do not carry the crate.'
    TtlCmd.run(server, `clear ${player.username} ${this.cratePredicate(o)} 1`)
    var n = TtlMarket.cofferPay(server, o.to, o.pay)
    if (n > 0) TtlEcon.pay(server, player, n, `haul:${o.from}-${o.to}`)
    var hp = this.num(this.hconf().p, 1)
    this.bumpP(server, o.from, hp, 'haul contract')
    this.bumpP(server, o.to, hp, 'haul contract')
    delete p.open
    this.pwrite(player, p)
    console.info(`[ttl] caravan: ${player.username} delivered crate ${o.rid} ${o.from} -> ${o.to}: paid ${n} of ${o.pay}`)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'trade', 'haul') // chapter 25
    if (typeof TtlObjectives !== 'undefined') TtlObjectives.countPlayer(server, player, 'haul', 1) // SO-M3
    player.tell(Text.green(`Crate delivered. ${n > 0 ? `${this.title(o.to)} pays ${TtlEcon.text(n)}.` : 'The city coffer is empty.'}`))
    return n
  },

  lines(server, player) {
    var v = this.read(server)
    var now = Date.now()
    var self = this
    var out = []
    var road = Object.keys(v.list).map(k => v.list[k]).filter(c => c.st === 'road')
    out.push(`Caravans on the road: ${road.length}`)
    road.forEach(c => out.push(`${c.id}: ${self.title(c.from)} -> ${self.title(c.to)}, ${Math.round(Math.max(0, Math.min(1, self.progress(c, now))) * 100)}% of ${c.len} blocks${c.test ? ' (test)' : ''}`))
    if (player) {
      var o = this.pread(player).open
      if (o) out.push(`Your crate: ${self.title(o.from)} -> ${self.title(o.to)}, ${TtlEcon.text(o.pay)}, ${Math.max(0, Math.ceil((Number(o.until) - now) / 60000))} min left`)
    }
    return out
  }
}

// The poll loop starts on the first tick after a (re)load (a /reload does not fire ServerEvents.loaded), with a stamp.
TtlCaravan.started = false
ServerEvents.tick(event => {
  if (TtlCaravan.started) return
  TtlCaravan.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.caravan.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.caravan.loop')) === stamp
  try {
    TtlCaravan.reconcile(server)
  } catch (e) {
    console.error(`[ttl] caravan: reconcile at load failed: ${e}`)
  }
  var loop = () => server.scheduleInTicks(TtlCaravan.num(TtlCaravan.conf().poll_ticks, 40), () => {
    if (!alive()) return
    try {
      TtlCaravan.poll(server)
    } catch (e) {
      console.error(`[ttl] caravan: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

// The master or the pack animal killed: a raid by a Life 2 soul, else lost on the road.
EntityEvents.death(event => {
  try {
    var e = event.entity
    if (!e.getTags().contains(TtlCaravan.TAG)) return
    if (!e.getTags().contains(`${TtlCaravan.TAG}.role.master`) && !e.getTags().contains(`${TtlCaravan.TAG}.role.cargo`)) return
    var cid = null
    e.getTags().toArray().forEach(t => { if (/^ttl\.caravan\.c\d+$/.test(String(t))) cid = String(t).substring(12) })
    if (!cid) return
    var src = event.source ? event.source.getPlayer() : null
    var server = e.getServer()
    if (src && TtlLife.phase(src) === 'life2') TtlCaravan.raid(server, src, cid)
    else TtlCaravan.lost(server, cid)
  } catch (err) {
    console.error(`[ttl] caravan: death handling failed: ${err}`)
  }
})

// The director: a caravan between two road-linked markets, only while a Life 2 soul (not a test bot) is online.
try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'caravan',
      canStart(server) {
        var n = 0
        server.getPlayerList().getPlayers().forEach(p => {
          var bot = typeof TtlDiscord !== 'undefined' && TtlDiscord.isBot ? TtlDiscord.isBot(String(p.username)) : false
          if (!bot && TtlLife.phase(p) === 'life2') n++
        })
        return n > 0 ? null : 'no soul on the roads'
      },
      start(server, ctx) {
        var pairs = TtlCaravan.pairs(server)
        var road = TtlCaravan.onRoad(server)
        pairs = pairs.filter(pr => !road.some(c => c.from === pr[0] && c.to === pr[1]))
        if (!pairs.length || road.length >= TtlCaravan.num(TtlCaravan.conf().max_on_road, 2)) return false
        var pr = pairs[Math.floor(Math.random() * pairs.length)]
        var c = TtlCaravan.start(server, pr[0], pr[1], { by: 'director' })
        return { from: TtlCaravan.title(c.from), to: TtlCaravan.title(c.to), caravan: c.id }
      }
    })
  }
} catch (e) {
  console.error(`[ttl] caravan: director registration failed: ${e}`)
}

// Players: /ttl caravan                       caravans on the road and your crate
//          /ttl caravan haul <market>         buy a sealed trade crate for that market (at a keeper)
//          /ttl caravan deliver               hand the crate to a keeper of its market
// Ops:     /ttl caravan start <from> <to>
//          /ttl caravan test start <from> <to> probe [minutes] | <id|last> at <t> | poll | <id|last> raid <player> |
//                            <id|last> arrive | clear | haulreset <player>
//          /ttl caravan expect <id|last> state <road|arrived|raided|lost> | escorts <n> | entities <n> | count <n> |
//                              haul <player> yes|no | quote <from> <to> <pay>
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
      console.info(`[ttl] caravan: command refused: ${e}`)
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
      console.info(`[ttl] caravan: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var cid = (s, ref) => {
    var v = TtlCaravan.read(s)
    if (ref === 'last') {
      var keys = Object.keys(v.list)
      if (keys.length) return keys.sort((a, b) => Number(a.substring(1)) - Number(b.substring(1)))[keys.length - 1]
      return v.last ? v.last.id : ''
    }
    return String(ref)
  }
  var playerOf = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name}`
    return p
  }
  // The probe platform's test route: x -8..8 at z -3002 (Wave 0 probe cell, the bot at z -3008.5).
  var PROBE = [[-8, -3002], [8, -3002]]

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'start') {
      var c = TtlCaravan.start(s, a[1], a[2], { test: a[3] === 'probe' ? PROBE : null, minutes: a[4] ? Number(a[4]) : 50, by: 'test' })
      say(ctx, `caravan: test ${c.id} started`)
      return 1
    }
    if (a[0] === 'poll') TtlCaravan.poll(s)
    else if (a[0] === 'clear') {
      var v = TtlCaravan.read(s)
      Object.keys(v.list).forEach(k => TtlCaravan.despawn(s, k))
      v.list = {}
      TtlCaravan.write(s, v)
      TtlCaravan.reconcile(s)
    } else if (a[0] === 'haulreset') {
      var hp = playerOf(s, a[1])
      var po = TtlCaravan.pread(hp)
      if (po.open) TtlCmd.run(s, `clear ${hp.username} ${TtlCaravan.cratePredicate(po.open)} 64`)
      TtlStore.putRaw(hp.persistentData, TtlCaravan.PKEY, '')
    } else {
      var id = cid(s, a[0])
      var v2 = TtlCaravan.read(s)
      var c2 = v2.list[id]
      if (!c2) throw `no caravan ${a[0]} on the road`
      if (a[1] === 'at') {
        c2.s = Date.now() - Number(a[2]) * c2.d
        TtlCaravan.write(s, v2)
      } else if (a[1] === 'raid') TtlCaravan.raid(s, playerOf(s, a[2]), id)
      else if (a[1] === 'arrive') TtlCaravan.arrive(s, id)
      else throw 'caravan test start <from> <to> [probe] [minutes] | <id|last> at <t> | poll | <id|last> raid <player> | <id|last> arrive | clear | haulreset <player>'
    }
    say(ctx, `caravan: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var got
    var v = TtlCaravan.read(s)
    if (a[0] === 'count') got = String(Object.keys(v.list).filter(k => v.list[k].st === 'road').length)
    else if (a[0] === 'haul') got = TtlCaravan.pread(playerOf(s, a[1])).open ? 'yes' : 'no'
    else if (a[0] === 'quote') got = String(TtlCaravan.haulQuote(s, a[1], a[2]).pay)
    else {
      var id = cid(s, a[0])
      var c = v.list[id]
      var past = !c && v.last && v.last.id === id ? v.last : null
      if (!c && !past) throw `no caravan ${a[0]}`
      if (a[1] === 'state') got = c ? c.st : past.st
      else if (a[1] === 'escorts') got = String(c ? Object.keys(c.esc).filter(u => c.esc[u].length >= TtlCaravan.num(TtlCaravan.conf().escort_deciles, 3)).length : past.esc)
      else if (a[1] === 'entities') got = String(TtlCmd.run(s, `execute if entity @e[tag=ttl.caravan.${id}]`))
      else throw 'caravan expect <id|last> state|escorts|entities <v> | count <n> | haul <player> yes|no | quote <from> <to> <pay>'
    }
    if (got !== want) throw `caravan: expected ${a.join(' ')}, got ${got}`
    say(ctx, `caravan: ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('caravan')
    .executes(logged(ctx => {
      var p = ctx.source.getPlayer()
      TtlCaravan.lines(server(ctx), p).forEach(l => say(ctx, l))
      return 1
    }))
    .then(Commands.literal('haul').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      TtlCaravan.haul(server(ctx), p, words(ctx)[0])
      return 1
    }))))
    .then(Commands.literal('deliver').executes(own((ctx, p) => TtlCaravan.deliver(server(ctx), p) > 0 ? 1 : 1)))
    .then(Commands.literal('start').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var a = words(ctx)
      var c = TtlCaravan.start(server(ctx), a[0], a[1], { by: 'staff' })
      say(ctx, `caravan ${c.id}: ${c.from} -> ${c.to}, ${c.len} blocks, ${Math.round(c.d / 60000)} min`)
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
