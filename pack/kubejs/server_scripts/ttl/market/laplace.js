// priority: 60
// Laplace visits (EP1b, ECONOMY_POLITICS_DESIGN §3.3 + §4.6; data design/data/shops.toml [laplace], [[laplace.stop]], the
// [[shop]] `laplace`). The TenSura Guild jar is in the pack for this entity only (EP0, compat/tensura_guild.js refuses any
// `tensura_guild:laplace` without our tag). He is a masked travelling jester-merchant: at most one visit at a time, the next
// one [laplace] interval_hours after the last ended (jittered) and only while a Life 2 soul (not a test bot) is online. He
// turns up at a weighted [[laplace.stop]] (never one of the last `avoid_last` stops, never inside a domain), stands there as
// a tame NoAI invulnerable statue (story/cast.js STATUE_NBT, plus SpawnerDormant, the mod's own NoAI flag) tagged
// ttl.npc, ttl.laplace, ttl.laplace.v<visit>, ttl.shop.laplace (right-click opens his shop through TtlShop.onClick) and
// leaves after visit_minutes or max_customers souls, whichever comes first. rumour_minutes after he arrives one vague line
// goes to #rumours and to Life 2 souls in that region ("a masked jester near the Blumund road": a region, never
// coordinates). His goods: rumours (service goods, kind "rumour": the wild, hidden places, markets, the road ahead),
// rare_slots rare goods rolled per visit from the shop's rare.pool at rare.mult x base (tier gates apply; 1 of each per
// soul per visit), intel reports (SO-I1, intel/intel.js) and one shady errand per soul per visit (a sealed case to carry,
// sidequests.toml quest `laplace_errand`, the grey route roads.toml `laplace.errand`; paid from his coffer, so his purse
// is what souls spent with him). Each purchase: Outcast + per_purchase_rep; once a week per soul: weekly_rep (Holy Church).
// He calls himself only "Laplace, a humble travelling jester" and never fights (story.toml [[npc]] laplace).
//
// API: TtlLaplace.visit(server) -> the open visit or null · begin(server, stopId, pos) · finish(server, why)
// Server persistentData `ttl.laplace` (JSON {seq, next, last: [stop ids], visit: {v, stop, at, until, dim, x, z, y,
//   rares: [good ids], cust: [uuid], bought: {uuid: {good: n}}, errands: {uuid: key}, told, seen}, wk: {uuid: week}}).
// Entity tags: ttl.laplace, ttl.laplace.v<n> (the visit; a Laplace of an older visit is refused when its chunk loads).
const TtlLaplace = {
  KEY: 'ttl.laplace',
  TAG: 'ttl.laplace',
  ENTITY: 'tensura_guild:laplace',
  H: 3600000,

  conf() {
    return (TtlData.shops && TtlData.shops.laplace) || {}
  },

  stops() {
    return this.conf().stop || []
  },

  stop(id) {
    var out = null
    this.stops().forEach(s => { if (String(s.id) === String(id)) out = s })
    return out
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.warn(`[ttl] laplace: state unreadable, starting over (${e})`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!Array.isArray(v.last)) v.last = []
    if (!v.wk || typeof v.wk !== 'object') v.wk = {}
    v.seq = Number(v.seq || 0)
    v.next = Number(v.next || 0)
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  visit(server) {
    var v = this.read(server).visit
    return v && v.stop ? v : null
  },

  uid(player) {
    return TtlLife.uuid(player)
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  // ---- choosing a stop -----------------------------------------------------------------------------------------------

  milestone(server, id) {
    if (!id) return true
    try {
      return typeof TtlChronicle !== 'undefined' && !!TtlChronicle.milestone && !!TtlChronicle.milestone(server, String(id))
    } catch (e) {
      return false
    }
  },

  // Weighted pick; never one of the last `avoid_last` stops, never a stop whose milestone is not reached, never inside a
  // domain square (TtlDomains), so no Laplace stands in Tempest, Dwargon, Lubelius or a chapel.
  pick(server) {
    var st = this.read(server)
    var avoid = st.last.slice(-this.num(this.conf().avoid_last, 2))
    var self = this
    var pool = this.stops().filter(s => avoid.indexOf(String(s.id)) < 0 && self.milestone(server, s.min_milestone) && !self.inDomain(server, s))
    if (!pool.length) pool = this.stops().filter(s => !self.inDomain(server, s))
    if (!pool.length) return null
    var weight = s => self.num(s.weight, 1) * (s.after_milestone && self.milestone(server, s.after_milestone) ? self.num(s.after_mult, 1) : 1)
    var total = pool.reduce((a, s) => a + weight(s), 0)
    var r = Math.random() * total
    for (var i = 0; i < pool.length; i++) {
      r -= weight(pool[i])
      if (r <= 0) return pool[i]
    }
    return pool[pool.length - 1]
  },

  inDomain(server, s) {
    try {
      return typeof TtlDomains !== 'undefined' && !!TtlDomains.of(server, String(s.dim || 'minecraft:overworld'), Number(s.x), Number(s.z))
    } catch (e) {
      return false
    }
  },

  // ---- the visit -----------------------------------------------------------------------------------------------------

  // Opens a visit at a stop (id) or, for tests, at pos {dim, x, y, z, region}. Returns the visit.
  begin(server, stopId, pos) {
    var st = this.read(server)
    if (st.visit && st.visit.stop) this.finish(server, 'replaced')
    st = this.read(server)
    var stop = pos ? null : stopId ? this.stop(stopId) : this.pick(server)
    if (!pos && !stop) throw stopId ? `no Laplace stop ${stopId}` : 'no Laplace stop is free'
    var c = this.conf()
    st.seq += 1
    var now = Date.now()
    var visit = {
      v: st.seq, stop: pos ? 'test' : String(stop.id), at: now, until: now + this.num(c.visit_minutes, 180) * 60000,
      dim: pos ? String(pos.dim) : String(stop.dim || 'minecraft:overworld'), x: pos ? Number(pos.x) : Number(stop.x),
      z: pos ? Number(pos.z) : Number(stop.z), y: pos ? Number(pos.y) : null, region: pos ? String(pos.region || 'the forest') : String(stop.region || 'the road'),
      rares: this.rollRares(), cust: [], bought: {}, errands: {}, told: 0, seen: 0
    }
    st.visit = visit
    st.last = st.last.concat([visit.stop]).slice(-6)
    this.write(server, st)
    console.info(`[ttl] laplace: visit ${visit.v} begins at ${visit.stop} (${visit.dim} ${Math.floor(visit.x)} ${Math.floor(visit.z)}), rares ${visit.rares.join(',')}`)
    this.ensureEntity(server)
    return visit
  },

  // Ends the open visit: smoke, the statue goes, the next visit is scheduled.
  finish(server, why) {
    var st = this.read(server)
    var visit = st.visit
    if (!visit || !visit.stop) return false
    TtlCmd.run(server, `execute as @e[tag=${this.TAG}] at @s run particle minecraft:large_smoke ~ ~1 ~ 0.4 0.8 0.4 0.02 40 force`)
    TtlCmd.run(server, `kill @e[tag=${this.TAG}]`)
    var iv = this.conf().interval_hours || [36, 60]
    var lo = this.num(iv[0], 36)
    var hi = Math.max(lo, this.num(iv[1], 60))
    st.next = Date.now() + Math.round((lo + Math.random() * (hi - lo)) * this.H)
    delete st.visit
    this.write(server, st)
    console.info(`[ttl] laplace: visit ${visit.v} at ${visit.stop} ends (${why}), ${visit.cust.length} customer(s); next not before ${new Date(st.next).toISOString()}`)
    return true
  },

  rollRares() {
    var shop = TtlShop.find(TtlShop.conf().shop, 'laplace')
    var pool = ((shop && shop.rare && shop.rare.pool) || []).map(String).slice()
    var n = Math.min(pool.length, this.num(shop && shop.rare && shop.rare.slots, 3))
    var out = []
    while (out.length < n && pool.length) out.push(pool.splice(Math.floor(Math.random() * pool.length), 1)[0])
    return out
  },

  entityCount(server) {
    return TtlCmd.run(server, `execute if entity @e[tag=${this.TAG}]`)
  },

  loaded(server, visit) {
    return TtlCmd.run(server, `execute in ${visit.dim} if loaded ${Math.floor(visit.x)} 64 ${Math.floor(visit.z)}`) > 0
  },

  nbt(visit) {
    var c = this.conf()
    var name = JSON.stringify({ color: String(c.name_color || '#C77DFF'), text: String(c.name || 'Laplace') })
    var tags = ['ttl.npc', this.TAG, `${this.TAG}.v${visit.v}`, 'ttl.shop.laplace']
    return `{${TtlCast.STATUE_NBT},SpawnerDormant:1b,Rotation:[${Math.floor(Math.random() * 360)}f,0f],CustomName:'${name}',Tags:${JSON.stringify(tags)}}`
  },

  // Summons the statue when the stop's chunk is loaded and none stands (two polls in a row with the chunk loaded, so a
  // persisted Laplace whose entities load a tick after the chunk is seen first). True when one stands.
  ensureEntity(server) {
    var st = this.read(server)
    var visit = st.visit
    if (!visit || !visit.stop) return false
    if (this.entityCount(server) > 0) return true
    if (!this.loaded(server, visit)) {
      if (visit.seen) {
        visit.seen = 0
        this.write(server, st)
      }
      return false
    }
    if (visit.y === null && visit.seen < 1) {
      visit.seen = 1
      this.write(server, st)
      return false
    }
    var at = visit.y === null
      ? `positioned ${Math.floor(visit.x) + 0.5} 0 ${Math.floor(visit.z) + 0.5} positioned over motion_blocking_no_leaves`
      : `positioned ${Number(visit.x)} ${Number(visit.y)} ${Number(visit.z)}`
    var ok = TtlCmd.run(server, `execute in ${visit.dim} ${at} run summon ${this.ENTITY} ~ ~ ~ ${this.nbt(visit)}`) > 0
    if (!ok) console.error(`[ttl] laplace: summoning him at ${visit.stop} failed; is tensura_guild loaded and the chunk loaded?`)
    else console.info(`[ttl] laplace: he stands at ${visit.stop}`)
    return ok
  },

  // A Laplace entity of an older visit (or with no visit open): compat/tensura_guild.js refuses it when it loads.
  stale(server, entity) {
    var visit = this.visit(server)
    if (!visit) return true
    try {
      return !entity.getTags().contains(`${this.TAG}.v${visit.v}`)
    } catch (e) {
      return false
    }
  },

  // ---- the director poll ---------------------------------------------------------------------------------------------

  humansOnline(server) {
    var n = 0
    server.getPlayerList().getPlayers().forEach(p => {
      if (!TtlDiscord.isBot(String(p.username)) && TtlLife.phase(p) === 'life2') n++
    })
    return n
  },

  poll(server) {
    var st = this.read(server)
    var now = Date.now()
    if (st.visit && st.visit.stop) {
      if (now >= Number(st.visit.until)) return this.finish(server, 'expired')
      this.ensureEntity(server)
      if (!st.visit.told && now - Number(st.visit.at) >= this.num(this.conf().rumour_minutes, 10) * 60000) this.rumour(server)
      return
    }
    if (this.conf().enabled === false || now < st.next || this.humansOnline(server) < 1) return
    try {
      this.begin(server, null, null)
    } catch (e) {
      console.warn(`[ttl] laplace: no visit now: ${e}`)
      st = this.read(server)
      st.next = now + this.H
      this.write(server, st)
    }
  },

  // The sighting: one vague line to #rumours and the Life 2 souls in that region (never coordinates).
  rumour(server) {
    var st = this.read(server)
    if (!st.visit) return
    var text = String(this.conf().sighting || 'Travellers speak of a masked jester near {region}.').replace('{region}', st.visit.region)
    st.visit.told = Date.now()
    this.write(server, st)
    if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'rumours', `*${text}*`)
    var r = this.num(this.conf().sighting_radius, 600)
    var visit = st.visit
    server.getPlayerList().getPlayers().forEach(p => {
      try {
        if (TtlLife.phase(p) !== 'life2' || String(p.level.dimension) !== visit.dim) return
        if (Math.abs(p.x - visit.x) > r || Math.abs(p.z - visit.z) > r) return
        p.tell(Text.lightPurple(`The Voice of the World: ${text}`))
      } catch (e) {
        // a player mid-teleport: no line
      }
    })
  },

  // ---- shop hooks ----------------------------------------------------------------------------------------------------

  bought(visit, uuid, goodId) {
    return Number(((visit.bought || {})[uuid] || {})[goodId] || 0)
  },

  refusal(server, player, shop, good) {
    var visit = this.visit(server)
    if (!visit) return 'Laplace is not here.'
    var uid = this.uid(player)
    if (visit.cust.indexOf(uid) < 0 && visit.cust.length >= this.num(this.conf().max_customers, 6)) return 'Laplace is packing up.'
    if (TtlShop.rareMult(shop, good) !== 1 && this.bought(visit, uid, good.id) >= 1) return 'One of those per customer, friend.'
    return null
  },

  after(server, player, shop, good, price) {
    var st = this.read(server)
    var visit = st.visit
    if (!visit) return
    var uid = this.uid(player)
    if (visit.cust.indexOf(uid) < 0) visit.cust.push(uid)
    if (!visit.bought[uid]) visit.bought[uid] = {}
    visit.bought[uid][good.id] = Number(visit.bought[uid][good.id] || 0) + 1
    var week = TtlEcon.weekKey()
    var weekly = st.wk[uid] !== week
    if (weekly) st.wk[uid] = week
    this.write(server, st)
    var c = this.conf()
    Object.keys(c.per_purchase_rep || {}).forEach(f => TtlRep.add(server, player, f, Number(c.per_purchase_rep[f]), 'laplace'))
    if (weekly) Object.keys(c.weekly_rep || {}).forEach(f => TtlRep.add(server, player, f, Number(c.weekly_rep[f]), 'laplace'))
    if (visit.cust.length >= this.num(c.max_customers, 6)) {
      player.tell(Text.lightPurple('Laplace bows low. "My last customer of the day! Do come again."'))
      server.scheduleInTicks(40, () => this.finish(server, 'customers'))
    }
  },

  buttons(server, player, shop) {
    var visit = this.visit(server)
    if (!visit) return []
    var taken = !!(visit.errands || {})[this.uid(player)]
    return [{ slot: 49, item: 'minecraft:chest', name: 'A shady errand', color: taken ? '#777777' : '#C77DFF',
      lore: taken ? ['You already carry his case.'] : ['"Carry a sealed case for me. Do not open it."', 'Paid from his purse on delivery.'],
      command: taken ? undefined : 'ttl laplace errand' }]
  },

  // ---- rumours (service goods, kind = "rumour") ----------------------------------------------------------------------

  regionName(letter) {
    try {
      return TtlRumours.regionName(letter) || 'the wilds'
    } catch (e) {
      return 'the wilds'
    }
  },

  rumourText(server, player, topic) {
    var lines = this.conf().rumours || {}
    var fill = (key, vars) => String(lines[key] || key).replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined ? String(vars[k]) : ''))
    if (topic === 'wild') {
      var roaming = []
      try {
        roaming = TtlBoss.instances(server).filter(r => r.wild)
      } catch (e) {
        roaming = []
      }
      if (roaming.length) {
        var b = roaming[0]
        var letter = typeof TtlWorld !== 'undefined' ? TtlWorld.ownerAt(Number(b.x), Number(b.z)) : ''
        return fill('wild_roaming', { region: this.regionName(letter) })
      }
      var defs = []
      try {
        defs = TtlWild.defs()
      } catch (e) {
        defs = []
      }
      if (!defs.length) return fill('wild_quiet', {})
      var d = defs[Math.floor(Math.random() * defs.length)]
      return fill('wild_haunt', { region: this.regionName(String((d.wild.regions || [''])[0])) })
    }
    if (topic === 'places') {
      var best = null
      var bestD = 1e12
      TtlSidePlaces.all().forEach(p => {
        if (p.discover !== true || player.stages.has(`ttl.quest.side.seen.${p.id}`)) return
        var pos = TtlSidePlaces.resolve(server, p, null, true)
        if (!pos) return
        var dd = Math.abs(pos.x - player.x) + Math.abs(pos.z - player.z)
        if (dd < bestD) {
          bestD = dd
          best = { title: p.title, dir: this.dir(pos.x - player.x, pos.z - player.z) }
        }
      })
      return best ? fill('places', best) : fill('places_none', {})
    }
    if (topic === 'market') {
      var w = typeof TtlMarket !== 'undefined' ? TtlMarket.bestWant(server) : null
      return w ? fill('market', w) : fill('market_none', {})
    }
    if (topic === 'road') {
      var next = TtlEvents.read(server, 'ttl.events.next', {})
      var soon = null
      Object.keys(next).forEach(id => {
        var def = TtlEvents.get(id)
        if (!def || id === 'world_day' || Number(next[id]) <= Date.now()) return
        if (!soon || Number(next[id]) < soon.t) soon = { t: Number(next[id]), label: TtlEvents.label(def) }
      })
      if (!soon) return fill('road_none', {})
      var days = Math.max(1, Math.ceil((soon.t - Date.now()) / 86400000))
      return fill('road', { event: soon.label, when: days <= 1 ? 'before tomorrow is out' : `within ${days} days` })
    }
    throw `unknown rumour topic ${topic}`
  },

  dir(dx, dz) {
    if (Math.abs(dx) > Math.abs(dz)) return dx > 0 ? 'east' : 'west'
    return dz > 0 ? 'south' : 'north'
  },

  // ---- the shady errand ----------------------------------------------------------------------------------------------

  errand(server, player) {
    var st = this.read(server)
    var visit = st.visit
    if (!visit) throw 'Laplace is not here.'
    if (!TtlShop.near(server, player, 'laplace')) throw 'You must stand by Laplace.'
    var uid = this.uid(player)
    if (visit.errands[uid]) throw 'You already carry his case.'
    // Only places that stand in this world (a build not placed, e.g. a hand-built town on the own world, cannot take a delivery).
    var dests = (this.conf().errand_to || []).map(String).filter(d => d !== visit.stop && !!TtlSidePlaces.resolve(server, d, null, true))
    if (!dests.length) throw 'He has no errand today.'
    var to = dests[Math.floor(Math.random() * dests.length)]
    var key = `laplace_errand_${visit.v}`
    var r = TtlSide.start(server, player, 'laplace_errand', { to: to, key: key, stage: false })
    if (!r.ok) throw r.error || 'He thinks better of it.'
    visit.errands[uid] = r.key || key
    this.write(server, st)
    player.tell(Text.lightPurple(`Laplace presses a sealed case into your hands. "To ${TtlSidePlaces.title(to)}, and do not peek."`))
    return r.key || key
  },

  // The errand's pay: the grey route of roads.toml laplace.errand, then coins from his coffer (what souls spent with him).
  errandDone(server, player, rec) {
    var c = this.conf()
    try {
      TtlRoads.pay(server, player, { system: 'laplace', id: 'laplace.errand', road: 'grey' })
    } catch (e) {
      console.warn(`[ttl] laplace: errand route not paid: ${e}`)
    }
    var want = TtlEcon.amount(c.errand_pay || { bronze: 40 })
    var st = TtlShop.sread(server)
    var have = Number(st.coffer.laplace || 0)
    var pay = Math.min(want, have)
    if (pay > 0) {
      st.coffer.laplace = have - pay
      TtlShop.swrite(server, st)
      TtlEcon.pay(server, player, pay, 'laplace:errand')
    }
    player.tell(Text.lightPurple(pay > 0 ? `A pouch of ${TtlEcon.text(pay)} waits where the case was due. Laplace keeps his word.` : 'The case is delivered. No pouch waits: his purse is empty.'))
    console.info(`[ttl] laplace: ${player.username} delivered the case (${rec.key}), paid ${pay} from his coffer`)
  }
}

TtlShop.extra.laplace = server => {
  var v = TtlLaplace.visit(server)
  return v ? v.rares || [] : []
}
TtlShop.hooks.laplace = {
  refusal: (server, player, shop, good) => TtlLaplace.refusal(server, player, shop, good),
  after: (server, player, shop, good, price) => TtlLaplace.after(server, player, shop, good, price),
  buttons: (server, player, shop) => TtlLaplace.buttons(server, player, shop)
}
TtlShop.services.rumour = {
  check: (server, player, shop, good) => null,
  deliver: (server, player, shop, good) => {
    var text = TtlLaplace.rumourText(server, player, String(good.topic))
    player.tell(Text.lightPurple(`"${text}"`))
    console.info(`[ttl] laplace: rumour ${good.topic} for ${player.username}: ${text}`)
    return { ok: true }
  }
}

if (typeof TtlSide !== 'undefined') {
  TtlSide.listen('laplace', (server, player, rec, outcome) => {
    if (outcome === 'done' && String(rec.id || rec.key || '').indexOf('laplace_errand') === 0) TtlLaplace.errandDone(server, player, rec)
  })
}

try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'laplace_visit',
      start(server, ctx) {
        var v = TtlLaplace.begin(server, null, null)
        return { audience: [], stop: v.stop }
      },
      poll(server, ctx) {
        TtlLaplace.poll(server)
      }
    })
  }
} catch (e) {
  console.error(`[ttl] laplace: director registration failed: ${e}`)
}

// Players: /ttl laplace errand   (the errand button of his menu; within reach of him)
// Ops:     /ttl laplace visit <stop> | here <player> | end | status | reset <player> (the soul's weekly Church mark)
//          /ttl laplace rumour <player> <topic>              the rumour text a soul would get (no purchase)
//          /ttl laplace expect at <stop> | entity ok|none | rares <n> | customers <n> | errand <player> yes|no | natural|yuuki|jar <n>
// Every expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] laplace: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var server = ctx => ctx.source.getServer()
  var ops = src => src.hasPermission(2)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var str = (ctx, n) => String(Arguments.STRING.getResult(ctx, n))

  // Whether the standing statue is right: type, NoAI, invulnerable, the dummy owner, tags, on solid ground.
  var entityOk = s => {
    var visit = TtlLaplace.visit(s)
    if (!visit) return 'no visit'
    var found = null
    s.getAllLevels().forEach(level => level.getEntities().forEach(e => { if (e.getTags().contains(TtlLaplace.TAG)) found = e }))
    if (!found) return 'no entity'
    if (String(found.type) !== TtlLaplace.ENTITY) return `type ${found.type}`
    var nbt = found.getNbt ? found.getNbt() : found.nbt
    if (!nbt.getBoolean('NoAI') && !nbt.getBoolean('SpawnerDormant')) return 'AI on' // the mod resets NoAI; SpawnerDormant is its own flag
    if (!nbt.getBoolean('Invulnerable')) return 'not invulnerable'
    var tags = found.getTags()
    var need = ['ttl.npc', 'ttl.shop.laplace', `${TtlLaplace.TAG}.v${visit.v}`]
    for (var i = 0; i < need.length; i++) if (!tags.contains(need[i])) return `tag ${need[i]} missing`
    var below = found.level.getBlockState(found.blockPosition().below())
    if (below.isAir()) return 'not on solid ground'
    return 'ok'
  }

  var expect = ctx => {
    var s = server(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var want = parts[parts.length - 1]
    var visit = TtlLaplace.visit(s)
    var got
    if (parts[0] === 'at') got = visit ? (visit.stop === parts[1] ? parts[1] : visit.stop) : 'none'
    else if (parts[0] === 'entity') got = want === 'none' ? (TtlLaplace.entityCount(s) > 0 ? 'present' : 'none') : entityOk(s)
    else if (parts[0] === 'rares') got = String(visit ? visit.rares.length : 0)
    else if (parts[0] === 'customers') got = String(visit ? visit.cust.length : 0)
    else if (parts[0] === 'errand') {
      var ep = s.getPlayerList().getPlayerByName(parts[1])
      if (!ep) throw `${parts[1]} is not online`
      got = visit && visit.errands[TtlLaplace.uid(ep)] ? 'yes' : 'no'
    }
    else if (parts[0] === 'natural' || parts[0] === 'yuuki' || parts[0] === 'jar') got = String(TtlGuildJar.count(s, parts[0]))
    else throw 'laplace expect: at <stop> | entity ok|none | rares <n> | customers <n> | errand <player> yes|no | natural|yuuki|jar <n>'
    if (got !== want) throw `laplace: expected ${parts.join(' ')}, got ${got}`
    say(ctx, `laplace: ${parts.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('laplace')
    .then(Commands.literal('errand').executes(logged(ctx => {
      var p = ctx.source.getPlayerOrException()
      try {
        TtlLaplace.errand(server(ctx), p)
      } catch (e) {
        p.tell(Text.red(String(e))) // a player's own refused click is not a script failure
        console.info(`[ttl] laplace: errand refused for ${p.username}: ${e}`)
        return 0
      }
      return 1
    })))
    .then(Commands.literal('visit').requires(ops).then(Commands.argument('stop', Arguments.STRING.create(event)).executes(logged(ctx => {
      var v = TtlLaplace.begin(server(ctx), str(ctx, 'stop'), null)
      say(ctx, `laplace: visit ${v.v} at ${v.stop}`)
      return 1
    }))))
    .then(Commands.literal('here').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event)).executes(logged(ctx => {
      var p = who(ctx)
      var pos = { dim: String(p.level.dimension), x: Math.floor(p.x) + 2.5, y: Math.floor(p.y), z: Math.floor(p.z) + 0.5, region: 'a quiet test field' }
      var v = TtlLaplace.begin(server(ctx), null, pos)
      say(ctx, `laplace: test visit ${v.v} beside ${p.username}`)
      return 1
    }))))
    .then(Commands.literal('reset').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event)).executes(logged(ctx => {
      var st = TtlLaplace.read(server(ctx))
      delete st.wk[TtlLaplace.uid(who(ctx))]
      TtlLaplace.write(server(ctx), st)
      say(ctx, `laplace: weekly mark of ${who(ctx).username} cleared`)
      return 1
    }))))
    .then(Commands.literal('end').requires(ops).executes(logged(ctx => {
      say(ctx, TtlLaplace.finish(server(ctx), 'manual') ? 'laplace: visit ended' : 'laplace: no visit open')
      return 1
    })))
    .then(Commands.literal('status').requires(ops).executes(logged(ctx => {
      var st = TtlLaplace.read(server(ctx))
      var v = st.visit
      say(ctx, v ? `laplace: visit ${v.v} at ${v.stop} until ${new Date(v.until).toISOString()}, rares ${v.rares.join(',')}, ${v.cust.length} customer(s)` : `laplace: away; next not before ${st.next ? new Date(st.next).toISOString() : 'now'}`)
      return 1
    })))
    .then(Commands.literal('rumour').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('topic', Arguments.STRING.create(event)).executes(logged(ctx => {
        say(ctx, `laplace rumour: ${TtlLaplace.rumourText(server(ctx), who(ctx), str(ctx, 'topic'))}`)
        return 1
      })))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
