// priority: 0
// Road Charter (EP3, world/build/ECONOMY_POLITICS_DESIGN.md §6.1-6.2; knobs design/data/market.toml [graph] [road_charter]
// [road_charter.surface] [road_charter.bridge]; the static graph generated/market_graph.js by tools/market_graph.py).
// THE ROAD BUILDS ITSELF. A nation member places Survey Stakes (`ttl:survey_stake`, startup_scripts/ttl/blocks.js; recipe
// below) at most max_stake_gap apart, from a start to an end; BlockEvents.placed records them in order per nation.
// `/ttl road charter quote` builds the line from the stakes, refuses a line through a canon domain (no nation rules a canon
// throne yet, WP-W16), another nation's claims (unless allied), a placed build / landmark / keepout box (TtlWorks.kept),
// within anchor_clear of a build, settlement or landmark anchor (the hand-built towns of the own world are not placed
// boxes) or within spawn_clear of Tempest; each end must lie in the nation's or an ally's claims, within market_end of a
// market or hub, or within end_radius of a road. It samples the surface (a chunk load per chunk, synchronous: quotes are
// rare and at most max_length long), smooths the profile to max_grade and prices land and bridge blocks. `/ttl road
// charter confirm` (the owner; rank min_rank+; one charter building per nation; cooldown_days) pays from the TREASURY (a
// sink; the Builder office: TtlOffice.effect(..., 'charter') x0.9) and queues the works job kind `charter` (life/works.js
// +line): TtlTradeRoads' own column, bridge and lantern code lays it one 48-block stretch at a time under chunk tickets,
// stakes go as the crew passes, x1.25 faster with a Builder (`charter_speed`). Laid: the road joins the graph, the owner
// gets merit_per_block merit (economy.toml [merit] weekly cap), every member online +1 reputation with each faction
// whose region it crosses, a #world-news line, a `site` ledger line for the members. Crews are "hired dwarven road crews"
// until the chronicle reached act3_reached, "Geld's road corps" after.
// The graph: markets, hubs (Tempest) and test nodes link to roads within link_radius; roads join at junctions (static ones
// from market_graph.js, chartered ones by the same rule at runtime). links(id) = other markets reachable,
// connectivity(id) = sum of 1 / (1 + road distance / 2000).
// API: TtlRoadCharter.quote(server, player) · confirm(server, player) · graph(server) · reach(server, node) ·
//      links(server, node) · connectivity(server, node) · laidRoads(server) · works handler (all/key/forget/work/describe)
// Server persistentData `ttl.roadcharter` (JSON {seq, roads: {id: {nation, name, by, at, pts, profile, bridges, len, land,
//   bridge, cost, ends, stakes, state: building|laid, done}}, last: {nationKey: ms}}), `ttl.roadcharter.stakes.<nation>`
//   (JSON [{x, y, z, b, at, by}]), `ttl.roadcharter.testnodes` (JSON {id: [x, z]}), works progress `ttl.troad.charter_<id>.*`.
const TtlRoadCharter = {
  KEY: 'ttl.roadcharter',
  STAKES: 'ttl.roadcharter.stakes.',
  TESTNODES: 'ttl.roadcharter.testnodes',
  STAKE: 'ttl:survey_stake',
  VERSION: 1,

  conf() {
    return (TtlData.market && TtlData.market.road_charter) || {}
  },

  gconf() {
    return (TtlData.market && TtlData.market.graph) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  static() {
    return typeof TtlMarketGraph !== 'undefined' ? TtlMarketGraph : { roads: {}, joins: [], links: {}, nodes: {}, hubs: {}, hub_links: {}, link_radius: 160, junction: 24, step: 8 }
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  readJson(server, key, empty) {
    try {
      var raw = String(server.persistentData.getString(key) || '')
      var v = raw ? JSON.parse(raw) : empty
      return v && typeof v === 'object' ? v : empty
    } catch (e) {
      console.error(`[ttl] charter: ${key} unreadable, starting empty: ${e}`)
      return empty
    }
  },

  read(server) {
    var v = this.readJson(server, this.KEY, {})
    if (!v.roads || typeof v.roads !== 'object') v.roads = {}
    if (!v.last || typeof v.last !== 'object') v.last = {}
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  stakes(server, key) {
    var v = this.readJson(server, this.STAKES + key, [])
    return Array.isArray(v) ? v : []
  },

  saveStakes(server, key, list) {
    server.persistentData.putString(this.STAKES + key, JSON.stringify(list))
  },

  testNodes(server) {
    return this.readJson(server, this.TESTNODES, {})
  },

  // ---- stakes ----------------------------------------------------------------------------------------------------------

  // A stake placed (or registered by a test hook): the member's nation, Life 2, the overworld, within max_stake_gap of the
  // last stake. Throws the refusal.
  addStake(server, player, x, y, z, block) {
    if (TtlLife.phase(player) !== 'life2') throw 'Survey Stakes are for souls in their second life.'
    if (TtlLife.dimensionOf(player) !== TtlLife.OVERWORLD) throw 'Roads are chartered in the Tensura overworld only.'
    var n = TtlNations.require(server, player)
    var list = this.stakes(server, n.key)
    var gap = this.num(this.conf().max_stake_gap, 48)
    if (list.length) {
      var last = list[list.length - 1]
      var d = Math.sqrt((last.x - x) * (last.x - x) + (last.z - z) * (last.z - z))
      if (d > gap) throw `A stake must stand within ${gap} blocks of the last one (${Math.round(d)}).`
      if (d < 1) throw 'There already is a stake here.'
    }
    list.push({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z), b: block || '', at: Date.now(), by: String(player.username) })
    this.saveStakes(server, n.key, list)
    console.info(`[ttl] charter: ${player.username} staked ${Math.floor(x)} ${Math.floor(y)} ${Math.floor(z)} for ${n.rec.name} (#${list.length})`)
    return list.length
  },

  removeStakeAt(server, x, y, z) {
    var all = TtlNations.all(server)
    var self = this
    Object.keys(all).forEach(k => {
      var list = self.stakes(server, k)
      var keep = list.filter(s => !(s.x === x && s.y === y && s.z === z))
      if (keep.length !== list.length) self.saveStakes(server, k, keep)
    })
  },

  clearStakes(server, key) {
    server.persistentData.remove(this.STAKES + key)
  },

  // ---- geometry --------------------------------------------------------------------------------------------------------

  points(list) {
    return list.map(s => [s.x, s.z])
  },

  arc(points) {
    var L = 0
    for (var i = 0; i + 1 < points.length; i++) L += Math.sqrt(Math.pow(points[i + 1][0] - points[i][0], 2) + Math.pow(points[i + 1][1] - points[i][1], 2))
    return L
  },

  dist(a, b) {
    return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]))
  },

  nearest(pts, p) {
    var best = 1e12
    for (var i = 0; i < pts.length; i++) {
      var d = this.dist(pts[i], p)
      if (d < best) best = d
    }
    return best
  },

  // Columns of the arc samples (one per block of arc), as TtlTradeRoads.arcSamples walks the line.
  columns(points) {
    return TtlTradeRoads.arcSamples(points).map(s => [Math.floor(s[0] + 0.5), Math.floor(s[1] + 0.5)])
  },

  // ---- the graph -------------------------------------------------------------------------------------------------------

  laidRoads(server) {
    var v = this.read(server)
    var out = {}
    Object.keys(v.roads).forEach(id => {
      if (v.roads[id].state === 'laid') out[id] = v.roads[id]
    })
    return out
  },

  // {nodes: {node: [x, z]}, roads: {rid: {len, pts}}, adj: {node: [node]}}; nodes m:<market>, h:<hub>, t:<test>, r:<road>.
  graph(server) {
    var st = this.static()
    var lr = this.num(st.link_radius, 160)
    var jn = this.num(st.junction, 24) + this.num(st.step, 8) / 2
    var nodes = {}
    var roads = {}
    var adj = {}
    var edge = (a, b) => {
      if (!adj[a]) adj[a] = []
      if (!adj[b]) adj[b] = []
      if (adj[a].indexOf(b) < 0) adj[a].push(b)
      if (adj[b].indexOf(a) < 0) adj[b].push(a)
    }
    Object.keys(st.roads).forEach(id => { roads[`r:${id}`] = { len: Number(st.roads[id].len), pts: st.roads[id].pts, half: Number(st.roads[id].half || 2) } })
    st.joins.forEach(j => edge(`r:${j[0]}`, `r:${j[1]}`))
    Object.keys(st.nodes).forEach(m => {
      nodes[`m:${m}`] = st.nodes[m]
      ;(st.links[m] || []).forEach(r => edge(`m:${m}`, `r:${r}`))
    })
    Object.keys(st.hubs || {}).forEach(h => {
      nodes[`h:${h}`] = st.hubs[h]
      ;((st.hub_links || {})[h] || []).forEach(r => edge(`h:${h}`, `r:${r}`))
    })
    var tn = this.testNodes(server)
    var self = this
    Object.keys(tn).forEach(t => {
      nodes[`t:${t}`] = tn[t]
      Object.keys(roads).forEach(r => { if (self.nearest(roads[r].pts, tn[t]) <= lr) edge(`t:${t}`, r) })
    })
    if (typeof TtlNationMarket !== 'undefined') try { var nm = TtlNationMarket.nodes(server); Object.keys(nm).forEach(k => { nodes[`n:${k}`] = nm[k]; Object.keys(roads).forEach(r => { if (self.nearest(roads[r].pts, nm[k]) <= lr) edge(`n:${k}`, r) }) }) } catch (e) { console.error(`[ttl] road charter: nation market nodes failed: ${e}`) } // EP6: nation markets are nodes
    var laid = this.laidRoads(server)
    Object.keys(laid).forEach(id => {
      var c = laid[id]
      var rid = `r:charter_${id}`
      var pts = c.pts
      var ends = [pts[0], pts[pts.length - 1]]
      Object.keys(roads).forEach(r => {
        var o = roads[r].pts
        var oe = [o[0], o[o.length - 1]]
        if (ends.some(e => self.nearest(o, e) <= jn) || oe.some(e => self.nearest(pts, e) <= jn)) edge(rid, r)
      })
      roads[rid] = { len: Number(c.len), pts: pts, half: self.num(self.conf().half, 2) }
      Object.keys(nodes).forEach(nd => { if (self.nearest(pts, nodes[nd]) <= lr) edge(nd, rid) })
    })
    Object.keys(nodes).forEach(nd => { if (!adj[nd]) adj[nd] = [] })
    return { nodes: nodes, roads: roads, adj: adj }
  },

  // {node: road distance} of every node reachable from `start` (Dijkstra; a road costs its length to pass).
  reach(server, start, g) {
    g = g || this.graph(server)
    var dist = {}
    dist[start] = 0
    var open = [start]
    while (open.length) {
      open.sort((a, b) => dist[a] - dist[b])
      var cur = open.shift()
      ;(g.adj[cur] || []).forEach(nx => {
        var w = g.roads[nx] ? g.roads[nx].len : 0
        var d = dist[cur] + w
        if (dist[nx] === undefined || d < dist[nx]) {
          dist[nx] = d
          open.push(nx)
        }
      })
    }
    return dist
  },

  // Other markets and test nodes reachable by road from `node` ("m:blumund", "t:a").
  reachable(server, node) {
    var d = this.reach(server, node)
    return Object.keys(d).filter(n => n !== node && (n.indexOf('m:') === 0 || n.indexOf('t:') === 0 || n.indexOf('n:') === 0)).map(n => ({ node: n, dist: d[n] }))
  },

  links(server, node) {
    return this.reachable(server, node).length
  },

  connectivity(server, node) {
    var c = 0
    this.reachable(server, node).forEach(r => { c += 1 / (1 + r.dist / 2000) })
    return Math.round(c * 100) / 100
  },

  // ---- the quote -------------------------------------------------------------------------------------------------------

  rankIndex(id) {
    var ids = TtlNations.ranks().map(r => String(r.id))
    return ids.indexOf(String(id))
  },

  // What an end stake stands on: 'claim', 'ally <name>', 'market <id>', 'hub <id>', 'node <id>', 'road <id>', or null.
  endKind(server, nat, p, g) {
    var c = this.conf()
    try {
      var team = TtlNationClaims.teamAt(server, TtlLife.OVERWORLD, p[0], p[1])
      if (team && team === nat.key) return 'claim'
      if (team && TtlNations.allied(server, nat.key, team)) return `ally ${TtlNations.nameOfKey(server, team)}`
    } catch (e) {
      console.warn(`[ttl] charter: claim read failed: ${e}`)
    }
    var me = this.num(c.market_end, 160)
    var nodes = Object.keys(g.nodes)
    for (var i = 0; i < nodes.length; i++) {
      if (this.dist(g.nodes[nodes[i]], p) <= me) {
        var kind = nodes[i].charAt(0) === 'm' ? 'market' : nodes[i].charAt(0) === 'h' ? 'hub' : 'node'
        return `${kind} ${nodes[i].substring(2)}`
      }
    }
    var er = this.num(c.end_radius, 16) + this.num(this.static().step, 8) / 2
    var rs = Object.keys(g.roads)
    for (var k = 0; k < rs.length; k++) {
      if (this.nearest(g.roads[rs[k]].pts, p) <= er) return `road ${rs[k].substring(2)}`
    }
    return null
  },

  // The first column that may not be paved, as a refusal text, or ''.
  pathRefusal(server, nat, cols) {
    var c = this.conf()
    var half = this.num(c.half, 2)
    var kept = []
    try {
      kept = TtlWorks.kept(server, true)
    } catch (e) {
      console.warn(`[ttl] charter: kept boxes unavailable: ${e}`)
    }
    var clear = this.num(c.anchor_clear, 40)
    var anchors = []
    try {
      if (typeof TtlAnchors !== 'undefined') Object.keys(TtlAnchors).forEach(id => {
        var a = TtlAnchors[id]
        if (a && (a.kind === 'build' || a.kind === 'settlement' || a.kind === 'landmark')) anchors.push({ id: id, x: Number(a.x), z: Number(a.z), title: String(a.title || id) })
      })
    } catch (e) {
      console.warn(`[ttl] charter: anchors unavailable: ${e}`)
    }
    var tempest = typeof TtlAnchors !== 'undefined' && TtlAnchors.tempest ? [Number(TtlAnchors.tempest.x), Number(TtlAnchors.tempest.z)] : [0, 0]
    var spawn = this.num(c.spawn_clear, 160)
    var claimSeen = {}
    for (var i = 0; i < cols.length; i++) {
      var x = cols[i][0]
      var z = cols[i][1]
      var dom = null
      try {
        if (typeof TtlDomains !== 'undefined') dom = TtlDomains.of(server, TtlLife.OVERWORLD, x, z)
      } catch (e) {
        dom = null
      }
      if (dom) return `domain: the line crosses ${dom.title} at ${x} ${z} (canon domains are not ours to pave)`
      if (this.dist(tempest, [x, z]) < spawn) return `tempest: the line comes within ${spawn} blocks of Tempest at ${x} ${z}`
      var ck = `${x >> 4},${z >> 4}`
      if (claimSeen[ck] === undefined) {
        var team = ''
        try {
          team = TtlNationClaims.teamAt(server, TtlLife.OVERWORLD, x, z)
        } catch (e) {
          team = ''
        }
        claimSeen[ck] = team && team !== nat.key && !TtlNations.allied(server, nat.key, team) ? team : ''
      }
      if (claimSeen[ck]) return `claims: the line crosses land claimed by ${TtlNations.nameOfKey(server, claimSeen[ck])} at ${x} ${z}`
      if (TtlWorks.inBox(kept, x, z, half + 1)) return `kept: the line crosses a protected build or landmark at ${x} ${z}`
      for (var a = 0; a < anchors.length; a++) {
        if (this.dist([anchors[a].x, anchors[a].z], [x, z]) < clear) return `town: the line comes within ${clear} blocks of ${anchors[a].title} at ${x} ${z}`
      }
    }
    return ''
  },

  // Surface heights along the columns (loads their chunks): {profile, bridges: [[i0, i1]], land, bridge}.
  survey(server, cols) {
    var level = server.getLevel(TtlLife.OVERWORLD)
    var loaded = {}
    cols.forEach(cz => {
      var k = `${cz[0] >> 4},${cz[1] >> 4}`
      if (loaded[k]) return
      loaded[k] = true
      level.getChunk(cz[0] >> 4, cz[1] >> 4)
    })
    var hm = TtlWorks.heightmaps(server)
    if (!hm) throw 'the surface cannot be read (heightmaps unavailable)'
    var raw = []
    var wet = []
    cols.forEach(cz => {
      var g = hm.ground(cz[0], cz[1])
      var w = !!hm.wet(cz[0], cz[1])
      if (g === null) throw `no ground at ${cz[0]} ${cz[1]}`
      wet.push(w)
      raw.push(w ? g + 1 : g - 1)
    })
    var grade = this.num(this.conf().max_grade, 0.5)
    var p = raw.slice()
    for (var i = 1; i < p.length; i++) p[i] = Math.max(p[i - 1] - grade, Math.min(p[i - 1] + grade, p[i]))
    for (var j = p.length - 2; j >= 0; j--) p[j] = Math.max(p[j + 1] - grade, Math.min(p[j + 1] + grade, p[j]))
    var profile = p.map((y, k) => (wet[k] ? Math.max(Math.round(y), raw[k]) : Math.round(y)))
    var bridges = []
    var start = -1
    for (var b = 0; b <= wet.length; b++) {
      if (b < wet.length && wet[b]) {
        if (start < 0) start = b
      } else if (start >= 0) {
        bridges.push([start, b - 1])
        start = -1
      }
    }
    var nb = wet.filter(w => w).length
    return { profile: profile, bridges: bridges, land: wet.length - nb, bridge: nb }
  },

  // The quote of the player's nation's stakes. Throws a refusal (first word = reason key for the tests).
  quote(server, player) {
    var c = this.conf()
    var nat = TtlNations.require(server, player)
    var list = this.stakes(server, nat.key)
    if (list.length < 2) throw `stakes: place at least two Survey Stakes first (${list.length} placed)`
    var pts = this.points(list)
    var gap = this.num(c.max_stake_gap, 48)
    for (var i = 0; i + 1 < pts.length; i++) {
      if (this.dist(pts[i], pts[i + 1]) > gap) throw `gap: stakes ${i + 1} and ${i + 2} are more than ${gap} blocks apart`
    }
    var len = Math.round(this.arc(pts))
    if (len > this.num(c.max_length, 1200)) throw `length: a charter is at most ${c.max_length} blocks (${len})`
    var g = this.graph(server)
    var ea = this.endKind(server, nat, pts[0], g)
    var eb = this.endKind(server, nat, pts[pts.length - 1], g)
    if (!ea || !eb) throw `ends: each end must lie in your (or an ally's) claims, by a market or within ${c.end_radius} blocks of a road (${ea ? 'the last' : 'the first'} stake does not)`
    var cols = this.columns(pts)
    var why = this.pathRefusal(server, nat, cols)
    if (why) throw why
    var sv = this.survey(server, cols)
    var mult = 1
    if (typeof TtlOffice !== 'undefined') try { mult = Number(TtlOffice.effect(server, nat.key, 'charter', 1)) } catch (e) { console.error(`[ttl] charter: office charter failed: ${e}`) } // SO-S1: the Builder
    var cost = Math.round((sv.land * TtlEcon.amount(c.per_block) + sv.bridge * TtlEcon.amount(c.per_bridge_block)) * mult)
    var merit = Math.floor(len * this.num(c.merit_per_block, 0.5))
    return { nat: nat, pts: pts, stakes: list, cols: cols, len: len, land: sv.land, bridge: sv.bridge, profile: sv.profile, bridges: sv.bridges,
      cost: cost, mult: mult, merit: merit, ends: [ea, eb] }
  },

  quoteLines(q) {
    return [`Road Charter of ${q.nat.rec.name}: ${q.len} blocks from ${q.ends[0]} to ${q.ends[1]}, ${q.stakes.length} stakes`,
      `  ${q.land} land blocks, ${q.bridge} bridge blocks, ${q.bridges.length} bridge${q.bridges.length === 1 ? '' : 's'}`,
      `  cost ${TtlEcon.text(q.cost) || '0 bronze'} from the treasury${q.mult !== 1 ? ` (the Builder: x${q.mult})` : ''}; ${q.merit} merit when it is laid`,
      '  the owner confirms with /ttl road charter confirm']
  },

  // The owner pays and the crew starts. Returns the charter id.
  confirm(server, player) {
    var c = this.conf()
    var nat = TtlNations.requireOwner(server, player)
    if (this.rankIndex(nat.rec.rank) < this.rankIndex(c.min_rank)) throw `rank: a Road Charter needs a nation of rank ${c.min_rank} or higher`
    var v = this.read(server)
    var busy = Object.keys(v.roads).filter(id => v.roads[id].nation === nat.key && v.roads[id].state !== 'laid')
    if (busy.length) throw `busy: the crew is still laying charter ${busy[0]}`
    var cd = this.num(c.cooldown_days, 3) * 86400000
    var last = Number(v.last[nat.key] || 0)
    if (last && Date.now() - last < cd) throw `cooldown: the next charter can be signed in ${Math.ceil((cd - (Date.now() - last)) / 3600000)} h`
    var q = this.quote(server, player)
    var all = TtlNations.all(server)
    var rec = all[nat.key]
    if (Number(rec.treasury || 0) < q.cost) throw `funds: the charter costs ${TtlEcon.text(q.cost)}; the treasury holds ${TtlEcon.text(Number(rec.treasury || 0)) || '0 bronze'}`
    rec.treasury = Number(rec.treasury || 0) - q.cost
    TtlNations.save(server, all)
    if (q.cost > 0) TtlEcon.note(server, 'sink', q.cost, `charter:road`)
    v = this.read(server)
    v.seq += 1
    var id = `c${v.seq}`
    v.roads[id] = { nation: nat.key, name: String(rec.name), by: String(player.username), byId: TtlLife.uuid(player), at: Date.now(), pts: q.pts,
      profile: q.profile, bridges: q.bridges, len: q.len, land: q.land, bridge: q.bridge, cost: q.cost, ends: q.ends,
      stakes: q.stakes.map(s => [s.x, s.y, s.z, s.b]), state: 'building', merit: q.merit }
    v.last[nat.key] = Date.now()
    this.write(server, v)
    this.clearStakes(server, nat.key)
    console.info(`[ttl] charter: ${rec.name} chartered road ${id}: ${q.len} blocks, ${q.cost} bronze (by ${player.username})`)
    TtlNations.tell(server, nat.key, `The charter is signed: ${this.crew(server)} start on the road (${q.len} blocks).`)
    TtlWorks.enqueue(server, 'charter', id, false)
    return id
  },

  crew(server) {
    try {
      if (typeof TtlChronicle !== 'undefined' && TtlChronicle.reached(server, 'act3_reached')) return "Geld's road corps"
    } catch (e) {
      // no chronicle: the early crews
    }
    return 'hired dwarven road crews'
  },

  // ---- the works handler (life/works.js kind `charter`) -----------------------------------------------------------------

  all() {
    var s = this.serverRef
    if (!s) return {}
    var v = this.read(s)
    var out = {}
    var self = this
    Object.keys(v.roads).forEach(id => { out[id] = { version: self.VERSION } })
    return out
  },

  key(id, k) {
    return `ttl.troad.charter_${id}.${k}`
  },

  forget(server, id) {
    var self = this
    ;['version', 'pversion', 'piece', 'counts'].forEach(k => server.persistentData.remove(self.key(id, k)))
  },

  // The road as TtlTradeRoads reads one.
  road(c) {
    var conf = this.conf()
    return { points: c.pts, half: this.num(conf.half, 2), profile: c.profile, bridges: c.bridges, surface: conf.surface || { 'minecraft:dirt_path': 1 },
      stone: conf.surface || { 'minecraft:dirt_path': 1 }, stone_from: [], bridge: conf.bridge || { deck: 'minecraft:spruce_planks', railing: 'minecraft:spruce_fence', pillar: 'minecraft:spruce_log' },
      lantern_every: this.num(conf.lantern_every, 16), version: this.VERSION, length: c.len, title: `charter road ${c.name}` }
  },

  work(server, id, force, done) {
    var v = this.read(server)
    var c = v.roads[id]
    var data = server.persistentData
    if (!c || (!force && data.getInt(this.key(id, 'version')) === this.VERSION)) {
      done()
      return
    }
    if (force) this.forget(server, id)
    TtlWorks.begin(server, this, id, this.VERSION)
    var r = this.road(c)
    var pieces = TtlTradeRoads.pieces(r)
    var kept = []
    try {
      kept = TtlWorks.kept(server, true)
    } catch (e) {
      kept = []
    }
    var counts = TtlWorks.ints(data.getString(this.key(id, 'counts'))) || [0, 0, 0, 0]
    var self = this
    var start = data.getInt(this.key(id, 'piece'))
    var speed = 1
    if (typeof TtlOffice !== 'undefined') try { speed = Math.max(0.1, Number(TtlOffice.effect(server, c.nation, 'charter_speed', 1))) } catch (e) { console.error(`[ttl] charter: office speed failed: ${e}`) } // SO-S1: the Builder
    var gap = Math.max(1, Math.round(this.num(this.conf().gap_ticks, 20) / speed))
    console.info(`[ttl] charter: road ${id} of ${c.name}: laying ${c.len} blocks in ${pieces.length} stretches${start ? ` (resuming at ${start})` : ''}`)
    var next = i => {
      if (i >= pieces.length) {
        data.putInt(self.key(id, 'version'), self.VERSION)
        console.info(`[ttl] charter: road ${id} laid: ${counts[0]} columns, ${counts[1]} bridge columns, ${counts[2]} lanterns, ${counts[3]} kept clear`)
        try {
          self.finish(server, id)
        } catch (e) {
          console.error(`[ttl] charter: finishing road ${id} failed: ${e}`)
        }
        done()
        return
      }
      var pc = pieces[i]
      TtlWorks.withArea(server, pc.area, `charter road ${id} stretch ${i + 1}/${pieces.length}`, (hm, release) => {
        var fns = []
        pc.cols.forEach(cc => fns.push(() => {
          var what = TtlTradeRoads.lay(server, hm, r, kept, cc[0], cc[1], cc[2])
          counts[what === 'road' ? 0 : what === 'bridge' ? 1 : 3]++
        }))
        pc.posts.forEach(l => fns.push(() => {
          if (TtlTradeRoads.post(server, hm, kept, l[0], l[1])) counts[2]++
        }))
        TtlWorks.budgeted(server, fns, () => {
          self.pullStakes(server, c, pc.area)
          release()
          data.putInt(self.key(id, 'piece'), i + 1)
          data.putString(self.key(id, 'counts'), counts.join(' '))
          server.scheduleInTicks(gap, () => next(i + 1))
        })
      }, why => {
        console.error(`[ttl] charter: road ${id} stretch ${i + 1}/${pieces.length} waits: ${why}; the next boot or /ttl works run charter ${id} resumes it`)
        done()
      })
    }
    next(start)
  },

  // Stakes the crew passed go (only the block a stake left, never anything else).
  pullStakes(server, c, area) {
    var level = server.getLevel(TtlLife.OVERWORLD)
    ;(c.stakes || []).forEach(s => {
      if (s[0] < area.x0 - 2 || s[0] > area.x1 + 2 || s[2] < area.z0 - 2 || s[2] > area.z1 + 2) return
      var b = String(s[3] || '')
      if (!b) return
      try {
        if (String(level.getBlock(s[0], s[1], s[2]).id) === b) TtlWorks.run(server, `setblock ${s[0]} ${s[1]} ${s[2]} minecraft:air`)
      } catch (e) {
        // an unloaded stake stays
      }
    })
  },

  // Laid: the graph, merit, reputation, news, the ledger.
  finish(server, id) {
    var v = this.read(server)
    var c = v.roads[id]
    if (!c || c.state === 'laid') return
    c.state = 'laid'
    c.done = Date.now()
    this.write(server, v)
    var owner = TtlSub.online(server, String(c.byId || ''))
    if (owner) {
      try {
        var m = TtlMerit.read(owner)
        var room = Math.max(0, Number(TtlMerit.conf().weekly_cap) - Number(m.week || 0))
        var gain = Math.min(Number(c.merit || 0), room)
        if (gain > 0) {
          m.total += gain
          m.week += gain
          TtlMerit.write(owner, m)
          TtlMerit.checkBuilder(owner, m)
          owner.tell(Text.gold(`Road Charter: the road is open. +${gain} merit.`))
        }
      } catch (e) {
        console.error(`[ttl] charter: merit failed: ${e}`)
      }
    }
    var factions = {}
    try {
      if (typeof TtlRep !== 'undefined') this.columns(c.pts).forEach((cz, i) => {
        if (i % 16) return
        var f = TtlRep.factionAt(cz[0], cz[1])
        if (f) factions[String(f.id)] = true
      })
    } catch (e) {
      console.warn(`[ttl] charter: regions crossed unreadable: ${e}`)
    }
    var self = this
    TtlNations.membersOf(c.nation).forEach(u => {
      var p = TtlSub.online(server, String(u))
      if (!p) return
      Object.keys(factions).forEach(f => {
        try {
          TtlRep.add(server, p, f, 1, `road charter ${id}`)
        } catch (e) {
          console.error(`[ttl] charter: reputation failed: ${e}`)
        }
      })
    })
    var line = `The ${c.name} road from ${this.endTitle(c.ends[0])} to ${this.endTitle(c.ends[1])} is open (${c.len} blocks, laid by ${this.crew(server)}).`
    console.info(`[ttl] charter: ${line}`)
    TtlNations.tell(server, c.nation, line)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] charter: news failed: ${e}`) }
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, c.nation, 'site', { place: c.name, what: `the charter road ${id} is open (${c.len} blocks)` }, { key: `charter:${id}` }) } catch (e) { console.error(`[ttl] charter: away note failed: ${e}`) }
    try { if (typeof TtlChronicle !== 'undefined') TtlChronicle.note(server, 'road', null, { name: String(c.name), len: c.len }) } catch (e) { console.error(`[ttl] charter: chronicle note failed: ${e}`) }
    return self
  },

  endTitle(kind) {
    var k = String(kind || '')
    var bits = k.split(' ')
    if (bits[0] === 'market' || bits[0] === 'hub') return TtlShop.cap(bits.slice(1).join(' '))
    if (bits[0] === 'claim') return 'its own land'
    if (bits[0] === 'ally') return `the land of ${bits.slice(1).join(' ')}`
    if (bits[0] === 'road') return `the ${bits.slice(1).join(' ').replace(/_/g, ' ')}`
    return bits.slice(1).join(' ') || k
  },

  describe(server, id) {
    var v = this.read(server)
    var c = v.roads[id]
    if (!c) return `charter ${id}: unknown`
    var data = server.persistentData
    var cnt = TtlWorks.ints(data.getString(this.key(id, 'counts'))) || [0, 0, 0, 0]
    var laid = data.getInt(this.key(id, 'version')) === this.VERSION
    return `charter ${id}: ${c.name}, ${c.len} blocks ${c.pts[0][0]} ${c.pts[0][1]} -> ${c.pts[c.pts.length - 1][0]} ${c.pts[c.pts.length - 1][1]}, ` +
      (laid ? `laid (${cnt[0]} columns, ${cnt[1]} bridge, ${cnt[2]} lanterns, ${cnt[3]} kept clear)` : `building, stretch ${data.getInt(this.key(id, 'piece'))}`)
  },

  // A charter id, or `@<player>` / `last.<player>`: the newest charter of that player's nation (the tests do not know the
  // sequence; `last.<player>` where Brigadier wants a plain word).
  resolveId(server, ref) {
    var r = String(ref)
    if (r.indexOf('last.') === 0) r = `@${r.substring(5)}`
    if (r.charAt(0) !== '@') return r
    var p = server.getPlayerList().getPlayerByName(r.substring(1))
    if (!p) throw `no player ${r.substring(1)} online`
    var n = TtlNations.require(server, p)
    var v = this.read(server)
    var best = ''
    var at = -1
    Object.keys(v.roads).forEach(id => {
      if (v.roads[id].nation === n.key && Number(v.roads[id].at) > at) {
        at = Number(v.roads[id].at)
        best = id
      }
    })
    return best || 'none'
  },

  statusLines(server, player) {
    var nat = TtlNations.require(server, player)
    var out = [`Road Charter of ${nat.rec.name}: ${this.stakes(server, nat.key).length} stakes placed`]
    var v = this.read(server)
    var self = this
    Object.keys(v.roads).filter(id => v.roads[id].nation === nat.key).forEach(id => out.push(`  ${self.describe(server, id)}`))
    return out
  },

  // Charters still building (after a restart; the own world's works runner schedules nothing by itself).
  resume(server) {
    var v = this.read(server)
    var self = this
    Object.keys(v.roads).forEach(id => {
      if (v.roads[id].state !== 'laid' && server.persistentData.getInt(self.key(id, 'version')) !== self.VERSION) TtlWorks.enqueue(server, 'charter', id, false)
    })
  }
}

// The works runner reads `all()` without a server: the first tick keeps one, and resumes charters a restart cut short.
TtlRoadCharter.started = false
ServerEvents.tick(event => {
  if (TtlRoadCharter.started) return
  TtlRoadCharter.started = true
  TtlRoadCharter.serverRef = event.server
  event.server.scheduleInTicks(200, () => {
    try {
      TtlRoadCharter.resume(event.server)
    } catch (e) {
      console.error(`[ttl] charter: resume failed: ${e}`)
    }
  })
})

BlockEvents.placed(event => {
  try {
    if (String(event.block.id) !== TtlRoadCharter.STAKE) return
    var p = event.player
    if (!p || !p.isPlayer()) return
    var server = event.level.getServer()
    TtlRoadCharter.serverRef = server
    try {
      var n = TtlRoadCharter.addStake(server, p, event.block.x, event.block.y, event.block.z, TtlRoadCharter.STAKE)
      p.tell(Text.gray(`Survey Stake #${n} placed. /ttl road charter quote when the line is done.`))
    } catch (why) {
      p.tell(Text.red(String(why)))
      event.cancel()
    }
  } catch (e) {
    console.error(`[ttl] charter: stake placement failed: ${e}`)
  }
})

BlockEvents.broken(event => {
  try {
    if (String(event.block.id) !== TtlRoadCharter.STAKE) return
    TtlRoadCharter.removeStakeAt(event.level.getServer(), event.block.x, event.block.y, event.block.z)
  } catch (e) {
    console.error(`[ttl] charter: stake removal failed: ${e}`)
  }
})

ServerEvents.recipes(event => {
  var missing = [TtlRoadCharter.STAKE, 'minecraft:stick', 'minecraft:paper'].filter(id => !Item.exists(id))
  if (missing.length > 0) {
    console.warn(`[ttl] charter: survey stake recipe not added, unknown items: ${missing.join(', ')}`)
    return
  }
  event.shaped(`4x ${TtlRoadCharter.STAKE}`, ['P', 'S', 'S'], { P: 'minecraft:paper', S: 'minecraft:stick' }).id('ttl:survey_stake')
})

// Players: /ttl road charter            your nation's stakes and charters
//          /ttl road charter quote      the line, its cost and merit (any member)
//          /ttl road charter confirm    the owner pays from the treasury; the crew starts
//          /ttl road charter clear      forget your nation's stakes (the blocks stay where they are)
// Ops:     /ttl road charter test <player> stake <x> <y> <z> [block] | clear | cooldown off | node <id> <x> <z> | nodes clear |
//                                 finish <id> | forget <id>
//          /ttl road charter expect <player> quote ok|<reason> | tryconfirm ok|<reason> | trystake <x> <y> <z> ok|refused |
//                                 cost <bronze> | length <n> | stakes <n> |
//                                 charter <id> laid|building|none | links <node> <n> | connectivity_min <node> <x> | haste yes|no
//                                 (node: m:<market>, t:<test>, h:<hub>; id: c<n> or @<player> = that nation's newest charter)
//          /ttl works expect charter <id|last.<player>> laid   (the works runner's own record)
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var logged = fn => ctx => {
    try {
      TtlRoadCharter.serverRef = server(ctx)
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] charter: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    TtlRoadCharter.serverRef = server(ctx)
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] charter: ${p.username} refused: ${e}`)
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
    var p = who(s, a[0])
    var v
    if (a[1] === 'stake') TtlRoadCharter.addStake(s, p, Number(a[2]), Number(a[3]), Number(a[4]), a[5] || '')
    else if (a[1] === 'clear') TtlRoadCharter.clearStakes(s, TtlNations.require(s, p).key)
    else if (a[1] === 'cooldown') {
      v = TtlRoadCharter.read(s)
      delete v.last[TtlNations.require(s, p).key]
      TtlRoadCharter.write(s, v)
    } else if (a[1] === 'node') {
      var tn = TtlRoadCharter.testNodes(s)
      tn[a[2]] = [Number(a[3]), Number(a[4])]
      s.persistentData.putString(TtlRoadCharter.TESTNODES, JSON.stringify(tn))
    } else if (a[1] === 'nodes') s.persistentData.remove(TtlRoadCharter.TESTNODES)
    else if (a[1] === 'finish') TtlRoadCharter.finish(s, TtlRoadCharter.resolveId(s, a[2]))
    else if (a[1] === 'forget') {
      var fid = TtlRoadCharter.resolveId(s, a[2])
      v = TtlRoadCharter.read(s)
      delete v.roads[fid]
      if (v.last) delete v.last[TtlNations.require(s, p).key]
      TtlRoadCharter.write(s, v)
      TtlRoadCharter.forget(s, fid)
    } else throw 'road charter test <player> stake <x> <y> <z> [block] | clear | cooldown off | node <id> <x> <z> | nodes clear | finish <id> | forget <id>'
    say(ctx, `charter: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var got
    var ok = null
    var q = null
    var qerr = ''
    var quote = () => {
      try {
        q = TtlRoadCharter.quote(s, p)
      } catch (e) {
        qerr = String(e)
      }
    }
    if (a[1] === 'quote') {
      quote()
      got = q ? 'ok' : qerr.split(':')[0]
      if (!q) console.info(`[ttl] charter: quote refused: ${qerr}`)
    } else if (a[1] === 'cost' || a[1] === 'length') {
      quote()
      if (!q) throw `charter quote refused: ${qerr}`
      got = String(a[1] === 'cost' ? q.cost : q.len)
    } else if (a[1] === 'tryconfirm') {
      try {
        TtlRoadCharter.confirm(s, p)
        got = 'ok'
      } catch (e) {
        got = /only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0]
        console.info(`[ttl] charter: confirm refused: ${e}`)
      }
    } else if (a[1] === 'trystake') {
      try {
        TtlRoadCharter.addStake(s, p, Number(a[2]), Number(a[3]), Number(a[4]), '')
        got = 'ok'
      } catch (e) {
        got = 'refused'
        console.info(`[ttl] charter: stake refused: ${e}`)
      }
    } else if (a[1] === 'stakes') got = String(TtlRoadCharter.stakes(s, TtlNations.require(s, p).key).length)
    else if (a[1] === 'charter') {
      var c = TtlRoadCharter.read(s).roads[TtlRoadCharter.resolveId(s, a[2])]
      got = c ? String(c.state) : 'none'
    } else if (a[1] === 'links') got = String(TtlRoadCharter.links(s, a[2]))
    else if (a[1] === 'connectivity_min') {
      var cv = TtlRoadCharter.connectivity(s, a[2])
      got = String(cv)
      ok = cv >= Number(want)
    } else if (a[1] === 'haste') got = typeof TtlRoadHaste !== 'undefined' && TtlRoadHaste.onRoad(s, p) ? 'yes' : 'no'
    else throw 'road charter expect <player> quote ok|<reason> | cost <n> | length <n> | stakes <n> | charter <id> laid|building|none | links <node> <n> | connectivity_min <node> <x> | haste yes|no'
    if (ok === null) ok = got === want
    if (!ok) throw `charter ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `charter ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('road').then(Commands.literal('charter')
    .executes(own((ctx, p) => {
      TtlRoadCharter.statusLines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('quote').executes(own((ctx, p) => {
      TtlRoadCharter.quoteLines(TtlRoadCharter.quote(server(ctx), p)).forEach(l => p.tell(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('confirm').executes(own((ctx, p) => {
      var id = TtlRoadCharter.confirm(server(ctx), p)
      p.tell(Text.green(`Charter ${id} signed. The road is being laid.`))
      return 1
    })))
    .then(Commands.literal('clear').executes(own((ctx, p) => {
      TtlRoadCharter.clearStakes(server(ctx), TtlNations.require(server(ctx), p).key)
      p.tell(Text.gray('Your nation\'s stakes are forgotten (the stake blocks stay; break them by hand).'))
      return 1
    })))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))

  event.register(Commands.literal('ttl').then(Commands.literal('works').requires(ops).then(Commands.literal('expect').then(Commands.literal('charter')
    .then(Commands.argument('id', Arguments.STRING.create(event)).then(Commands.literal('laid').executes(logged(ctx => {
      var s = server(ctx)
      var id = TtlRoadCharter.resolveId(s, String(Arguments.STRING.getResult(ctx, 'id')))
      if (s.persistentData.getInt(TtlRoadCharter.key(id, 'version')) !== TtlRoadCharter.VERSION) throw `expected charter ${id} laid, it is not (${TtlRoadCharter.describe(s, id)})`
      say(ctx, TtlRoadCharter.describe(s, id))
      return 1
    }))))))))
})
