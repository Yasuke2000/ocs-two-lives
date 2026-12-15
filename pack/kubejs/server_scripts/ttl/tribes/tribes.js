// priority: 58
// Tribes of the Jura (GD-T2, world/build/GRAND_DESIGN.md §4 T2; data design/data/tribes.toml -> TtlData.tribes, the chief
// kinds in npcs.toml, the greetings in story.toml, the spots in design/data/own/spots.toml role `tribe`).
// A tribe is a RECORD (GR1). Its chief is a tame NoAI statue of the tribe's own Tensura entity (tags ttl.npc, ttl.tribe.<id>,
// ttl.tribe.chief, ttl.tribe.chief.<id>), kept by the loop below at the tribe's own-world spot (TtlOwnSpots.tribe) while the
// tribe's gate is open (world.toml milestone through TtlChronicle; a test hook can open, close or place a tribe). A tribe
// without a spot is dormant: nothing is ever built for a tribe.
// Right-click the chief (story/cast.js +line -> TtlTribes.onClick): the greeting, then the menu:
//   gift      the food in your main hand: + points (the kind's table), at most max_per_gift, halved per earlier gift of the
//             same nation that day, x famine_mult while a market has a famine; a sworn nation's gift also feeds the tribe
//   duel      one subordinate against the champion: p = the battle formula on the two CPs, one seeded draw; safe context
//             (the loser is injured [fate] safe hours); a win is + [duel] win; once a day per tribe and nation
//   protect   the owner, at attitude >= protect_at with free housing >= housing_min: the tribe swears (or the offer is kept for
//             the weekly re-decision when it is sworn elsewhere)
//   contract  the owner of the sworn nation: food (weekly into the larder), guards (TtlTribes.guards for GD-B4), scouts
//             (intel at the shops x scout_mult, market/shop.js +line)
// The `tribes` step of world_day (order 25): per sworn tribe unfed + 1 (leaves at unfed_days), petition counter (every
// every_days runs 1 or 2 petitioners to the capital's Town Hall), week counter (food delivery, re-decision); expired
// petitioners go home. Petitioners (tags ttl.petitioner, ttl.tribe.<id>, ttl.pet.<n>; NoAI, invulnerable while they wait)
// are named with `/ttl tribe name` (Tensura's own naming through TtlNaming.nameAs: a name slot, the Name Ledger enlists it)
// or settled as residents (`/ttl tribe settle`: a housing bed each).
// The Boastful Envoy: director event tribe_envoy (events.toml) or the test hook; answered with `/ttl tribe envoy accept|refuse`.
// API: TtlTribes.defs() · def(id) · read(server) · gift(server, player, id) · duel(server, player, id, subRef) · protect(server,
//      player, id) · contract(server, player, id, kind) · daily(server) · nameOf(server, player, ref, name, type) ·
//      settleOf(server, player, ref) · freeHousing(server, key) · guards(server, key) -> [{type, n, tribe}] ·
//      intelMult(server, player) · swornTo(server, key) -> [tribe ids] · attitude(server, id, key)
// Server persistentData `ttl.tribes` (JSON {seq, tribes: {id: {att: {key: n}, sworn, swornAt, unfed, petRuns, weekRuns,
//   contract, gifts: {day, by: {key: n}}, duels: {key: day}, offers: {key: ms}, larder: {item: n}, residents: {key: n},
//   named: n, left: {key: ms}}}, pets: [{n, tribe, key, type, at, until, dim, x, y, z, spawned}], envoy: {tribe, key, player,
//   until} | null, gates: {id: open|closed}, testAt: {id: {dim, x, y, z}}}).
const TtlTribes = {
  KEY: 'ttl.tribes',
  TAG: 'ttl.tribe.',
  CHIEF: 'ttl.tribe.chief',
  PET: 'ttl.petitioner',
  DIM: 'minecraft:overworld',
  lastClick: {},

  conf() {
    return TtlData.tribes || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  defs() {
    return this.conf().tribe || []
  },

  def(id) {
    var out = null
    this.defs().forEach(t => { if (String(t.id) === String(id)) out = t })
    return out
  },

  need(id) {
    var d = this.def(id)
    if (!d) throw `No tribe ${id}.`
    return d
  },

  // ---- storage --------------------------------------------------------------------------------------------------------

  read(server) {
    var all = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      all = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] tribes: records unreadable, starting over: ${e}`)
      all = {}
    }
    if (!all || typeof all !== 'object') all = {}
    if (!all.tribes || typeof all.tribes !== 'object') all.tribes = {}
    if (!Array.isArray(all.pets)) all.pets = []
    if (!all.gates || typeof all.gates !== 'object') all.gates = {}
    if (!all.testAt || typeof all.testAt !== 'object') all.testAt = {}
    all.seq = Number(all.seq || 0)
    return all
  },

  save(server, all) {
    TtlStore.putJSON(server.persistentData, this.KEY, all)
  },

  rec(all, id) {
    var r = all.tribes[String(id)]
    if (!r || typeof r !== 'object') r = all.tribes[String(id)] = {}
    ;['att', 'duels', 'offers', 'larder', 'residents', 'left'].forEach(k => { if (!r[k] || typeof r[k] !== 'object') r[k] = {} })
    if (!r.gifts || typeof r.gifts !== 'object') r.gifts = { day: -1, by: {} }
    r.sworn = String(r.sworn || '')
    r.contract = String(r.contract || '')
    ;['unfed', 'petRuns', 'weekRuns', 'named', 'swornAt'].forEach(k => { r[k] = Number(r[k] || 0) })
    return r
  },

  day() {
    return typeof TtlDay !== 'undefined' ? TtlDay.index(Date.now()) : Math.floor(Date.now() / 86400000)
  },

  // ---- who deals ------------------------------------------------------------------------------------------------------

  // {key, name, nation} of a soul: its nation's key, or soul:<uuid> for a soul without one.
  who(server, player) {
    var n = null
    try {
      n = TtlNations.of(server, player)
    } catch (e) {
      n = null
    }
    if (n) return { key: String(n.key), name: String(n.rec.name), nation: n }
    return { key: `soul:${TtlLife.uuid(player)}`, name: String(player.username), nation: null }
  },

  keyName(server, key) {
    if (String(key).indexOf('soul:') === 0) return 'a lone soul'
    try {
      var rec = TtlNations.all(server)[String(key)]
      return rec ? String(rec.name) : String(key)
    } catch (e) {
      return String(key)
    }
  },

  clampAtt(v) {
    var t = this.part('tribes')
    return Math.max(this.num(t.attitude_min, -100), Math.min(this.num(t.attitude_max, 100), Math.round(Number(v))))
  },

  attitude(server, id, key) {
    return Number(this.rec(this.read(server), id).att[String(key)] || 0)
  },

  // ---- gates, spots, entities -------------------------------------------------------------------------------------------

  open(server, d, all) {
    var g = (all || this.read(server)).gates[String(d.id)]
    if (g === 'open') return true
    if (g === 'closed') return false
    if (d.test) return false
    var m = String(d.milestone || '')
    if (!m) return true
    try {
      return typeof TtlChronicle !== 'undefined' && TtlChronicle.reached(server, m)
    } catch (e) {
      console.warn(`[ttl] tribes: milestone ${m} unread: ${e}`)
      return false
    }
  },

  // Where the chief stands: the test position, else the own-world spot; null = dormant.
  spot(server, d, all) {
    var t = (all || this.read(server)).testAt[String(d.id)]
    if (t) return { dim: String(t.dim || this.DIM), x: Number(t.x), y: Number(t.y), z: Number(t.z), yaw: 0 }
    if (d.test || typeof TtlOwnSpots === 'undefined') return null
    return TtlOwnSpots.tribe(server, String(d.id))
  },

  active(server, d, all) {
    return this.open(server, d, all) && !!this.spot(server, d, all)
  },

  ents(server, dim, tag) {
    var out = []
    var level = server.getLevel(String(dim || this.DIM))
    if (!level) return out
    level.getEntities().forEach(e => {
      if (e.isAlive() && e.getTags().contains(tag)) out.push(e)
    })
    return out
  },

  loaded(server, pos) {
    return TtlCmd.run(server, `execute in ${pos.dim} if loaded ${Math.floor(pos.x)} ${Math.floor(pos.y)} ${Math.floor(pos.z)}`) > 0
  },

  chiefKind(d) {
    var out = null
    ;((TtlData.npcs || {}).kind || []).forEach(k => { if (String(k.id) === String(d.chief)) out = k })
    return out || { name: 'Chief', name_color: '#FFFFFF', talk: '' }
  },

  summonChief(server, d, pos) {
    var k = this.chiefKind(d)
    var name = JSON.stringify({ color: String(k.name_color || '#FFFFFF'), text: String(k.name || 'Chief') })
    var tags = ['ttl.npc', this.TAG + d.id, this.CHIEF, `${this.CHIEF}.${d.id}`]
    var base = 'NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,Owner:[I;0,0,0,1],CustomNameVisible:1b'
    var cmd = `execute in ${pos.dim} run summon ${d.type} ${pos.x} ${pos.y} ${pos.z} {${base},Rotation:[${Number(pos.yaw || 0)}f,0f],CustomName:'${name}',Tags:${JSON.stringify(tags)}}`
    if (!(TtlCmd.run(server, cmd) > 0)) {
      console.error(`[ttl] tribes: the chief of ${d.id} could not be summoned at ${pos.dim} ${pos.x} ${pos.y} ${pos.z}`)
      return false
    }
    console.info(`[ttl] tribes: the chief of ${d.id} stands at ${Math.floor(pos.x)} ${Math.floor(pos.y)} ${Math.floor(pos.z)}`)
    return true
  },

  chiefOf(server, d, all) {
    var pos = this.spot(server, d, all)
    var list = this.ents(server, pos ? pos.dim : this.DIM, `${this.CHIEF}.${d.id}`)
    return list.length ? list[0] : null
  },

  near(server, player, d, all) {
    var e = this.chiefOf(server, d, all)
    if (!e || String(e.level.dimension) !== String(player.level.dimension)) return false
    var r = this.num(this.part('tribes').reach, 6)
    return Math.abs(e.x - player.x) <= r && Math.abs(e.z - player.z) <= r && Math.abs(e.y - player.y) <= r
  },

  // The common checks of a dealing at the chief: the tribe exists, is open and placed, the soul is in Life 2 and near.
  atChief(server, player, id, all) {
    var d = this.need(id)
    if (TtlLife.phase(player) !== 'life2') throw 'Only a soul in its second life deals with the tribes.'
    if (!this.open(server, d, all)) throw `${d.title} do not treat with outsiders yet.`
    if (!this.spot(server, d, all)) throw `${d.title} cannot be found in this world.`
    if (!this.near(server, player, d, all)) throw `Go to the chief of ${d.title} first.`
    return d
  },

  // ---- gifts ----------------------------------------------------------------------------------------------------------

  famine(server) {
    try {
      if (typeof TtlMarket === 'undefined') return false
      var st = TtlMarket.read(server)
      var now = Date.now()
      return Object.keys(st.events || {}).some(m => (st.events[m] || []).some(e => String(e.id) === 'famine' && Number(e.until) > now))
    } catch (e) {
      return false
    }
  },

  repFor(server, player, d, gain, why) {
    if (!d.faction || gain <= 0 || typeof TtlRep === 'undefined') return 0
    var t = this.part('tribes')
    var n = Math.min(this.num(t.rep_cap, 3), Math.floor(gain / this.num(t.rep_per_attitude, 5)))
    if (n > 0) try { TtlRep.add(server, player, String(d.faction), n, why) } catch (e) { console.warn(`[ttl] tribes: reputation failed: ${e}`) }
    return n
  },

  gift(server, player, id) {
    var all = this.read(server)
    var d = this.atChief(server, player, id, all)
    var g = this.part('gift')
    var table = g[String(d.kind)] || {}
    var stack = player.getMainHandItem()
    var item = stack && !stack.isEmpty() ? String(stack.getId()) : ''
    var pts = this.num(table[item], 0)
    if (!item) throw `Hold the food you bring in your hand.`
    if (pts <= 0) throw `${d.title} have no use for that.`
    var n = Math.min(Number(stack.getCount()), this.num(g.max_items, 16))
    var who = this.who(server, player)
    var r = this.rec(all, d.id)
    var today = this.day()
    if (Number(r.gifts.day) !== today) r.gifts = { day: today, by: {} }
    var k = Number(r.gifts.by[who.key] || 0)
    var raw = Math.min(pts * n, this.num(g.max_per_gift, 20))
    var mult = this.famine(server) ? this.num(g.famine_mult, 2) : 1
    var gain = Math.floor(raw * Math.pow(0.5, k) * mult)
    if (gain < 1) throw `${d.title} have eaten their fill today.`
    stack.shrink(n)
    r.gifts.by[who.key] = k + 1
    var before = Number(r.att[who.key] || 0)
    r.att[who.key] = this.clampAtt(before + gain)
    var fed = r.sworn === who.key
    if (fed) r.unfed = 0
    this.save(server, all)
    var rep = this.repFor(server, player, d, r.att[who.key] - before, `tribe gift ${d.id}`)
    console.info(`[ttl] tribes: ${player.username} gave ${n} ${item} to ${d.id}: attitude of ${who.key} ${before} -> ${r.att[who.key]} (gift ${k + 1} today${mult > 1 ? ', famine' : ''})${fed ? ', fed' : ''}${rep ? `, reputation +${rep}` : ''}`)
    player.tell(Text.green(`${d.title} accept your gift. Attitude ${r.att[who.key]}${fed ? ' (fed)' : ''}.`))
    return r.att[who.key]
  },

  // ---- duels ----------------------------------------------------------------------------------------------------------

  // The champion's full sheet (formula.sheet: cp, and the fighter fields of the duel).
  championSheet(server, d) {
    var du = this.part('duel')
    var sh = TtlBattle.typeSheet(server, String(d.type))
    if (!sh) throw `no sheet for ${d.type}`
    return TtlBattleFormula.sheet({ hp: sh.hp, atk: sh.atk, arm: sh.arm, ep: sh.ep, role: sh.role, lvl: this.num(du.champion_lvl, 3), loy: this.num(du.champion_loy, 60) }, TtlSub.cfg())
  },

  championCp(server, d) {
    return this.championSheet(server, d).cp
  },

  subRef(server, player, ref) {
    var list = TtlSub.list(server, TtlSub.uid(player))
    if (ref === undefined || ref === '' || ref === 'first') return list.length ? list[0] : null
    if (ref === 'last') return list.length ? list[list.length - 1] : null
    var out = null
    list.forEach(x => { if (Number(x.id) === Number(ref)) out = x })
    return out
  },

  // One subordinate against the tribe's champion (safe context). {win, p, cpA, cpB, u}.
  bout(server, player, d, ref, why) {
    var x = this.subRef(server, player, ref)
    if (!x) throw 'Choose one of your subordinates for the duel.'
    if (!TtlBattle.eligible(x, Date.now()) || (x.pair && x.pair.as === 'rider')) throw `${x.tname} cannot fight now.`
    var cfg = TtlSub.cfg()
    var cpA = TtlSub.cpOf(x)
    var champ = this.championSheet(server, d)
    var cpB = champ.cp
    var p = TtlBattleFormula.battle([TtlBattle.unitOf(x)], [TtlBattleFormula.fighter(champ)], {}, {}, cfg).p // formula v2: the duel of the two sheets
    var forced = TtlBattle.testDraws(server)
    var u = forced ? Number(forced[0]) : TtlBattle.draws(server, `tribe:${d.id}:${TtlSub.uid(player)}:${why}:${Date.now()}`, 1)[0]
    var win = u < p
    var uuid = TtlSub.uid(player)
    if (!win) {
      if (x.st === 'awake') TtlSub.stow(server, uuid, x.id, { force: true, why: `lost a duel with ${d.id}` })
      var safe = ((TtlData.battle || {}).fate || {}).safe || { hours: 1 }
      TtlSub.afterDown(server, uuid, x.id, { fallen: false, hours: Number(safe.hours || 1), ctx: 'safe' }, `a duel with the champion of ${d.id}`, 0)
    }
    console.info(`[ttl] tribes: ${player.username}'s #${x.id} ${x.tname} (CP ${cpA}) vs the champion of ${d.id} (CP ${cpB}): p ${Math.round(p * 1000) / 1000}, draw ${Math.round(u * 1000) / 1000}${forced ? ' (test)' : ''} -> ${win ? 'win' : 'loss'} (${why})`)
    return { win: win, p: p, cpA: cpA, cpB: cpB, u: u, name: String(x.tname) }
  },

  duel(server, player, id, ref) {
    var all = this.read(server)
    var d = this.atChief(server, player, id, all)
    var who = this.who(server, player)
    var r = this.rec(all, d.id)
    var today = this.day()
    if (Number(r.duels[who.key]) === today) throw `${d.title} have already measured your strength today.`
    var b = this.bout(server, player, d, ref, 'duel')
    all = this.read(server)
    r = this.rec(all, d.id)
    r.duels[who.key] = today
    var before = Number(r.att[who.key] || 0)
    if (b.win) r.att[who.key] = this.clampAtt(before + this.num(this.part('duel').win, 15))
    this.save(server, all)
    if (b.win) this.repFor(server, player, d, r.att[who.key] - before, `tribe duel ${d.id}`)
    player.tell((b.win ? Text.gold : Text.red)(`${b.name} ${b.win ? 'beats' : 'loses to'} the champion of ${d.title} (${Math.round(b.p * 100)}%). Attitude ${r.att[who.key]}.`))
    return b
  },

  // ---- protection, contracts ------------------------------------------------------------------------------------------

  // Beds of the nation's registered buildings (settle.toml housing) minus the residents it shelters.
  housing(server, key) {
    if (typeof TtlSettle === 'undefined') return 0
    var beds = 0
    TtlSettle.of(server, String(key)).forEach(s => (s.buildings || []).forEach(b => {
      var t = TtlSettle.type(b.type)
      if (t) beds += TtlSettle.num(t.housing, 0)
    }))
    return beds
  },

  residentsOf(server, key, all) {
    var n = 0
    var a = all || this.read(server)
    Object.keys(a.tribes).forEach(id => { n += Number(((a.tribes[id] || {}).residents || {})[String(key)] || 0) })
    return n
  },

  freeHousing(server, key, all) {
    var spec = typeof TtlSpecialists !== 'undefined' ? TtlSpecialists.count(server, key) : 0 // GD-T8: a master takes a bed too
    return this.housing(server, key) - this.residentsOf(server, key, all) - spec
  },

  protect(server, player, id) {
    var all = this.read(server)
    var d = this.atChief(server, player, id, all)
    var n = TtlNations.requireOwner(server, player)
    var key = String(n.key)
    var t = this.part('tribes')
    var r = this.rec(all, d.id)
    var att = Number(r.att[key] || 0)
    if (r.sworn === key) throw `${d.title} are already sworn to ${n.rec.name}.`
    if (att < this.num(t.protect_at, 50)) throw `${d.title} do not trust you enough yet (attitude ${att} of ${this.num(t.protect_at, 50)}).`
    var free = this.freeHousing(server, key, all)
    if (free < this.num(t.housing_min, 2)) throw `housing: ${n.rec.name} has no room for them (free beds ${free} of ${this.num(t.housing_min, 2)}).`
    r.offers[key] = Date.now()
    if (r.sworn) {
      this.save(server, all)
      player.tell(Text.yellow(`${d.title} are sworn to ${this.keyName(server, r.sworn)}. They will weigh your offer at the end of the week.`))
      console.info(`[ttl] tribes: ${n.rec.name} offered protection to ${d.id} (sworn to ${r.sworn}): kept for the re-decision`)
      return 'offered'
    }
    this.swear(server, all, d, key, 'protection')
    this.save(server, all)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'tribe') // chapter 26
    return 'sworn'
  },

  swear(server, all, d, key, why) {
    var r = this.rec(all, d.id)
    r.sworn = String(key)
    r.swornAt = Date.now()
    r.unfed = 0
    r.petRuns = 0
    r.weekRuns = 0
    r.contract = ''
    r.larder = {}
    var name = this.keyName(server, key)
    console.info(`[ttl] tribes: ${d.id} swore to ${name} (${why})`)
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'tribe', { name: d.title, what: `swore to ${name}` }, { key: `tribe:${d.id}` }) } catch (e) { console.error(`[ttl] tribes: away note failed: ${e}`) }
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', `${d.title.charAt(0).toUpperCase()}${d.title.substring(1)} swear to **${name}**.`) } catch (e) { console.warn(`[ttl] tribes: news failed: ${e}`) }
  },

  leave(server, all, d, why) {
    var r = this.rec(all, d.id)
    var key = r.sworn
    if (!key) return
    r.att[key] = this.clampAtt(Number(r.att[key] || 0) + this.num(this.part('tribes').leave_attitude, -30))
    r.left[key] = Date.now()
    r.sworn = ''
    r.contract = ''
    r.larder = {}
    r.unfed = 0
    r.petRuns = 0
    r.weekRuns = 0
    console.info(`[ttl] tribes: ${d.id} left ${this.keyName(server, key)} (${why})`)
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'tribe', { name: d.title, what: `left you (${why})` }, { key: `tribe:${d.id}`, urgent: true }) } catch (e) { console.error(`[ttl] tribes: away note failed: ${e}`) }
  },

  contract(server, player, id, kind) {
    var all = this.read(server)
    var d = this.need(id)
    var n = TtlNations.requireOwner(server, player)
    var r = this.rec(all, d.id)
    if (r.sworn !== String(n.key)) throw `${d.title} are not sworn to ${n.rec.name}.`
    var kinds = (this.part('contract').kinds || []).map(String)
    if (kind !== 'none' && kinds.indexOf(String(kind)) < 0) throw `A contract is one of ${kinds.join(', ')} (or none).`
    r.contract = kind === 'none' ? '' : String(kind)
    this.save(server, all)
    console.info(`[ttl] tribes: ${n.rec.name} set the contract of ${d.id} to ${r.contract || 'none'}`)
    player.tell(Text.green(`${d.title}: ${r.contract ? `standing contract ${r.contract}` : 'no contract'}.`))
    return r.contract
  },

  swornTo(server, key) {
    var all = this.read(server)
    return Object.keys(all.tribes).filter(id => String(all.tribes[id].sworn || '') === String(key))
  },

  // GD-B4 hook: the extra garrison units a nation's guard contracts give: [{type, n, tribe}].
  guards(server, key) {
    var all = this.read(server)
    var n = this.num(this.part('contract').guards, 1)
    var self = this
    return Object.keys(all.tribes).filter(id => String(all.tribes[id].sworn || '') === String(key) && all.tribes[id].contract === 'guards').map(id => {
      var d = self.def(id)
      return d ? { type: String(d.type), n: n, tribe: String(id) } : null
    }).filter(x => x)
  },

  // market/shop.js +line: intel reports for a soul whose nation has a scouts contract.
  intelMult(server, player) {
    try {
      var n = TtlNations.of(server, player)
      if (!n) return 1
      var all = this.read(server)
      var has = Object.keys(all.tribes).some(id => String(all.tribes[id].sworn || '') === String(n.key) && all.tribes[id].contract === 'scouts')
      return has ? this.num(this.part('contract').scout_mult, 0.9) : 1
    } catch (e) {
      return 1
    }
  },

  larder(server, player) {
    var n = TtlNations.require(server, player)
    var all = this.read(server)
    var given = 0
    var self = this
    Object.keys(all.tribes).forEach(id => {
      var r = self.rec(all, id)
      if (r.sworn !== String(n.key)) return
      Object.keys(r.larder).forEach(item => {
        var c = Number(r.larder[item] || 0)
        if (c > 0) {
          player.give(Item.of(item, c))
          given += c
        }
      })
      r.larder = {}
    })
    this.save(server, all)
    if (!given) throw 'The larder is empty.'
    console.info(`[ttl] tribes: ${player.username} took ${given} items from ${n.rec.name}'s larder`)
    player.tell(Text.green(`You take ${given} items from the tribes' larder.`))
    return given
  },

  // ---- petitioners ----------------------------------------------------------------------------------------------------

  hall(server, key) {
    if (typeof TtlSettle === 'undefined') return null
    var list = TtlSettle.of(server, String(key))
    if (!list.length) return null
    var s = list.filter(x => x.capital)[0] || list[0]
    return { dim: String(s.dim || this.DIM), x: Number(s.at[0]), y: Number(s.at[1]), z: Number(s.at[2]), name: String(s.name) }
  },

  addPetitioners(server, all, d, key, count, why) {
    var h = this.hall(server, key)
    if (!h) {
      console.info(`[ttl] tribes: ${d.id} sends no petitioner to ${this.keyName(server, key)}: no Town Hall`)
      return 0
    }
    var hours = this.num(this.part('petition').hours, 48)
    for (var i = 0; i < count; i++) {
      all.seq = Number(all.seq || 0) + 1
      var off = all.pets.filter(p => p.key === String(key)).length
      all.pets.push({ n: all.seq, tribe: String(d.id), key: String(key), type: String(d.type), at: Date.now(), until: Date.now() + hours * 3600000,
        dim: h.dim, x: h.x + 1.5 + (off % 3), y: h.y, z: h.z + 1.5 + Math.floor(off / 3), spawned: false })
      console.info(`[ttl] tribes: ${d.id} sends petitioner #${all.seq} to ${h.name} (${why})`)
    }
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'tribe', { name: d.title, what: `${count} petitioner${count > 1 ? 's wait' : ' waits'} at ${h.name}` }, { key: `tribe:${d.id}:pet` }) } catch (e) { console.error(`[ttl] tribes: away note failed: ${e}`) }
    return count
  },

  petEntity(server, pet) {
    var l = this.ents(server, pet.dim, `ttl.pet.${pet.n}`)
    return l.length ? l[0] : null
  },

  summonPet(server, pet) {
    var tags = [this.PET, this.TAG + pet.tribe, `ttl.pet.${pet.n}`]
    var d = this.def(pet.tribe)
    var name = JSON.stringify({ color: '#BBBBBB', text: `Petitioner of ${d ? d.title : pet.tribe}` })
    var cmd = `execute in ${pet.dim} run summon ${pet.type} ${pet.x} ${pet.y} ${pet.z} {NoAI:1b,Invulnerable:1b,PersistenceRequired:1b,CustomName:'${name}',Tags:${JSON.stringify(tags)}}`
    return TtlCmd.run(server, cmd) > 0
  },

  // A petitioner that now carries a name: it becomes an ordinary creature again (the Name Ledger enlisted it).
  release(server, e) {
    ;[this.PET].forEach(t => e.removeTag(t))
    try {
      TtlCmd.run(server, `data merge entity ${e.uuid} {NoAI:0b,Invulnerable:0b}`)
      TtlCmd.run(server, `data remove entity ${e.uuid} CustomName`)
    } catch (err) {
      console.warn(`[ttl] tribes: petitioner release failed: ${err}`)
    }
  },

  petRef(server, player, ref, all) {
    var who = this.who(server, player)
    var mine = all.pets.filter(p => p.key === who.key)
    if (!mine.length) throw 'No petitioner waits for your nation.'
    if (ref === undefined || ref === '' || ref === 'first') return mine[0]
    if (ref === 'last') return mine[mine.length - 1]
    var out = mine.filter(p => Number(p.n) === Number(String(ref).replace(/^#/, '')))[0]
    if (!out) throw `No petitioner #${ref} waits for your nation.`
    return out
  },

  nameOf(server, player, ref, name, type) {
    var all = this.read(server)
    var pet = this.petRef(server, player, ref, all)
    var e = this.petEntity(server, pet)
    if (!e) throw 'That petitioner is not here (go to your Town Hall).'
    if (Math.abs(e.x - player.x) > 8 || Math.abs(e.z - player.z) > 8) throw 'Stand by the petitioner to name it.'
    var kind = String(type || 'low').toLowerCase()
    if (['low', 'medium', 'high'].indexOf(kind) < 0) throw 'The naming is low, medium or high.'
    if (typeof TtlNaming === 'undefined') throw 'naming is not available'
    TtlNaming.nameAs(server, player, e, kind, String(name))
    if (!TtlSub.tname(e)) throw `The name did not take hold (a name slot, a reserved or a used name).`
    this.release(server, e)
    all = this.read(server)
    all.pets = all.pets.filter(p => Number(p.n) !== Number(pet.n))
    var r = this.rec(all, pet.tribe)
    r.named = Number(r.named || 0) + 1
    this.save(server, all)
    console.info(`[ttl] tribes: ${player.username} named petitioner #${pet.n} of ${pet.tribe} "${name}" (${kind})`)
    return String(name)
  },

  settleOf(server, player, ref) {
    var all = this.read(server)
    var pet = this.petRef(server, player, ref, all)
    if (this.freeHousing(server, pet.key, all) < 1) throw 'housing: no free bed for a resident.'
    var e = this.petEntity(server, pet)
    if (e) e.discard()
    all.pets = all.pets.filter(p => Number(p.n) !== Number(pet.n))
    var r = this.rec(all, pet.tribe)
    r.residents[pet.key] = Number(r.residents[pet.key] || 0) + 1
    this.save(server, all)
    console.info(`[ttl] tribes: ${player.username} settled petitioner #${pet.n} of ${pet.tribe} as a resident of ${pet.key} (${r.residents[pet.key]} from this tribe)`)
    player.tell(Text.green(`The petitioner settles among your people.`))
    return r.residents[pet.key]
  },

  // ---- the day --------------------------------------------------------------------------------------------------------

  daily(server) {
    var all = this.read(server)
    var t = this.part('tribes')
    var pe = this.part('petition')
    var nations = {}
    try {
      nations = TtlNations.all(server)
    } catch (e) {
      nations = {}
    }
    var self = this
    this.defs().forEach(d => {
      var r = self.rec(all, d.id)
      if (!r.sworn) return
      if (!nations[r.sworn]) {
        console.info(`[ttl] tribes: ${d.id} is free again: ${r.sworn} is gone`)
        r.sworn = ''
        r.contract = ''
        return
      }
      r.unfed++
      if (r.unfed >= self.num(t.unfed_days, 14)) {
        self.leave(server, all, d, `unfed for ${r.unfed} days`)
        return
      }
      r.petRuns++
      if (r.petRuns >= self.num(pe.every_days, 7)) {
        r.petRuns = 0
        var att = Number(r.att[r.sworn] || 0)
        self.addPetitioners(server, all, d, r.sworn, att >= self.num(pe.two_at, 80) ? 2 : 1, 'weekly')
      }
      r.weekRuns++
      if (r.weekRuns >= self.num(t.week_days, 7)) {
        r.weekRuns = 0
        self.week(server, all, d)
      }
    })
    var now = Date.now()
    all.pets = all.pets.filter(p => {
      if (Number(p.until) > now) return true
      self.petGone(server, p, 'went home unanswered')
      return false
    })
    this.save(server, all)
  },

  petGone(server, p, why) {
    var e = this.petEntity(server, p)
    if (e) e.discard()
    console.info(`[ttl] tribes: petitioner #${p.n} of ${p.tribe} ${why}`)
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, p.key, 'tribe', { name: (this.def(p.tribe) || { title: p.tribe }).title, what: `a petitioner ${why}` }, { key: `tribe:${p.tribe}:gone` }) } catch (e2) { console.error(`[ttl] tribes: away note failed: ${e2}`) }
  },

  // Weekly: the food contract fills the larder; the tribe re-decides whom it follows.
  week(server, all, d) {
    var r = this.rec(all, d.id)
    var c = this.part('contract')
    if (r.contract === 'food') {
      var tab = (c.food_by_kind || {})[String(d.kind)] || c.food_items || {}
      var max = this.num(c.larder_max, 64)
      Object.keys(tab).forEach(item => { r.larder[item] = Math.min(max, Number(r.larder[item] || 0) + Number(tab[item])) })
      console.info(`[ttl] tribes: ${d.id} brought food to ${r.sworn}'s larder`)
    }
    var t = this.part('tribes')
    var mine = Number(r.att[r.sworn] || 0)
    if (mine < this.num(t.protect_at, 50)) {
      this.leave(server, all, d, 'its trust is gone')
      return
    }
    var best = null
    var self = this
    Object.keys(r.offers).forEach(k => {
      if (k === r.sworn) return
      var a = Number(r.att[k] || 0)
      if (a >= mine + self.num(t.court_margin, 10) && a >= self.num(t.protect_at, 50) && self.freeHousing(server, k, all) >= self.num(t.housing_min, 2) && (!best || a > best.a)) best = { k: k, a: a }
    })
    if (best) {
      var old = r.sworn
      this.leave(server, all, d, `courted away by ${this.keyName(server, best.k)}`)
      r.att[old] = mine // being courted away is not the old nation's fault
      this.swear(server, all, d, best.k, `courted from ${this.keyName(server, old)}`)
    }
  },

  // ---- the envoy ------------------------------------------------------------------------------------------------------

  isBot(name) {
    return typeof TtlDiscord !== 'undefined' && TtlDiscord.isBot ? !!TtlDiscord.isBot(String(name)) : false
  },

  envoyPick(server) {
    var out = null
    var all = this.read(server)
    var self = this
    server.getPlayerList().getPlayers().forEach(p => {
      if (out || self.isBot(p.username) || TtlLife.phase(p) !== 'life2') return
      var who = self.who(server, p)
      if (!who.nation || !self.hall(server, who.key)) return
      var ds = self.defs().filter(d => self.active(server, d, all) && self.rec(all, d.id).sworn !== who.key)
      if (ds.length) out = { p: p, d: ds[Math.floor(Math.random() * ds.length)], who: who }
    })
    return out
  },

  envoyOpen(server, player, id) {
    var all = this.read(server)
    var d = this.need(id)
    var who = this.who(server, player)
    if (!who.nation || !this.hall(server, who.key)) throw 'The envoy comes only to a nation with a Town Hall.'
    var r = this.rec(all, d.id)
    if (r.sworn === who.key) throw `${d.title} are already sworn to you.`
    all.envoy = { tribe: String(d.id), key: who.key, player: String(player.username), until: Date.now() + this.num(this.part('envoy').answer_minutes, 10) * 60000 }
    this.save(server, all)
    console.info(`[ttl] tribes: the envoy of ${d.id} demands fealty of ${who.name} (${player.username})`)
    return all.envoy
  },

  envoyAnswer(server, player, accept, ref) {
    var all = this.read(server)
    var env = all.envoy
    var who = this.who(server, player)
    if (!env || env.key !== who.key) throw 'No envoy waits for an answer from you.'
    var d = this.need(env.tribe)
    var ev = this.part('envoy')
    var out
    if (accept) {
      var b = this.bout(server, player, d, ref, 'envoy')
      all = this.read(server)
      var r = this.rec(all, d.id)
      if (b.win) {
        r.att[who.key] = this.clampAtt(Number(r.att[who.key] || 0) + this.num(ev.win, 25))
        this.addPetitioners(server, all, d, who.key, 1, 'the envoy was beaten')
      } else {
        var uuid = TtlSub.uid(player)
        var rec = TtlSub.record(server, uuid)
        rec.list.forEach(x => { if (x.st !== 'fallen') x.loy = TtlSub.clampLoy(Number(x.loy) + this.num(ev.lose_loyalty, -3)) })
        TtlSub.save(server, uuid, rec)
      }
      out = b.win ? 'won' : 'lost'
    } else {
      var r2 = this.rec(all, d.id)
      r2.att[who.key] = this.clampAtt(Number(r2.att[who.key] || 0) + this.num(ev.refuse, -10))
      out = 'refused'
    }
    all.envoy = null
    this.save(server, all)
    console.info(`[ttl] tribes: ${player.username} answered the envoy of ${d.id}: ${out}`)
    player.tell(Text.gold(`The envoy of ${d.title}: ${out}.`))
    return out
  },

  // ---- the loop -------------------------------------------------------------------------------------------------------

  loop(server) {
    var all = this.read(server)
    var self = this
    var dirty = false
    this.defs().forEach(d => {
      var pos = self.spot(server, d, all)
      var want = pos && self.open(server, d, all)
      var dim = pos ? pos.dim : self.DIM
      var have = self.ents(server, dim, `${self.CHIEF}.${d.id}`)
      if (!want) {
        have.forEach(e => e.discard())
        return
      }
      if (!self.loaded(server, pos)) return
      if (have.length > 1) have.slice(1).forEach(e => e.discard())
      if (!have.length) self.summonChief(server, d, pos)
      else if (Math.abs(have[0].x - pos.x) > 2 || Math.abs(have[0].z - pos.z) > 2) {
        have[0].discard()
        self.summonChief(server, d, pos)
      }
    })
    var now = Date.now()
    all.pets.forEach(p => {
      if (!self.loaded(server, p)) return
      var e = self.petEntity(server, p)
      if (!p.spawned) {
        if (!e && self.summonPet(server, p)) {
          p.spawned = true
          dirty = true
        } else if (e) {
          p.spawned = true
          dirty = true
        }
        return
      }
      if (e && TtlSub.tname(e)) {
        self.release(server, e)
        p.gone = 'named'
        dirty = true
      } else if (!e) {
        p.gone = 'vanished'
        dirty = true
      }
    })
    if (dirty) {
      all.pets.filter(p => p.gone).forEach(p => {
        console.info(`[ttl] tribes: petitioner #${p.n} of ${p.tribe} ${p.gone}`)
        if (p.gone === 'named') self.rec(all, p.tribe).named++
      })
      all.pets = all.pets.filter(p => !p.gone)
    }
    if (all.envoy && Number(all.envoy.until) <= now) {
      var d = this.def(all.envoy.tribe)
      if (d) {
        var r = this.rec(all, d.id)
        r.att[all.envoy.key] = this.clampAtt(Number(r.att[all.envoy.key] || 0) + this.num(this.part('envoy').refuse, -10))
        console.info(`[ttl] tribes: the envoy of ${d.id} left unanswered by ${all.envoy.key}: refused`)
      }
      all.envoy = null
      dirty = true
    }
    if (dirty) this.save(server, all)
  },

  // ---- the chief's menu -----------------------------------------------------------------------------------------------

  tribeOf(entity) {
    var arr = entity.getTags().toArray()
    var id = ''
    var chief = false
    for (var i = 0; i < arr.length; i++) {
      var t = String(arr[i])
      if (t === this.CHIEF) chief = true
      else if (t.indexOf(`${this.CHIEF}.`) === 0) id = t.substring(this.CHIEF.length + 1)
    }
    return chief ? id : ''
  },

  // story/cast.js +line: a right-click on a chief opens its menu. true when handled.
  onClick(player, entity, hand) {
    var id = this.tribeOf(entity)
    if (!id) return false
    if (String(hand) !== 'MAIN_HAND') return true
    var now = Date.now()
    var k = String(player.username)
    if (now - Number(this.lastClick[k] || 0) < 500) return true
    this.lastClick[k] = now
    try {
      this.menu(player.getServer(), player, id, true)
    } catch (e) {
      player.tell(Text.red(String(e)))
    }
    return true
  },

  greeting(player, d) {
    try {
      if (typeof TtlStory === 'undefined') return ''
      var npc = TtlStory.npcDef(String(this.chiefKind(d).talk || ''))
      var t = npc ? TtlStory.pick(player, npc) : null
      return t ? String(t.text) : ''
    } catch (e) {
      return ''
    }
  },

  menu(server, player, id, greet) {
    var all = this.read(server)
    var d = this.need(id)
    if (!this.open(server, d, all)) throw `${d.title} do not treat with outsiders yet.`
    var who = this.who(server, player)
    var r = this.rec(all, d.id)
    var att = Number(r.att[who.key] || 0)
    var t = this.part('tribes')
    if (greet) {
      var g = this.greeting(player, d)
      if (g) player.tell(Text.gray(g))
    }
    var k = this.chiefKind(d)
    var lore = [`Attitude toward ${who.name}: ${att}`, r.sworn ? `Sworn to ${this.keyName(server, r.sworn)}${r.contract ? ` · contract: ${r.contract}` : ''}` : 'Sworn to nobody']
    var items = [{ slot: 4, item: 'minecraft:bell', name: `${k.name}: ${d.title}`, color: '#FDC300', lore: lore }]
    items.push({ slot: 19, item: 'minecraft:bread', name: 'Gift the food in your hand', color: '#2ECC71', lore: ['Attitude rises; the second gift of a day counts half'], command: `ttl tribe gift ${d.id}` })
    items.push({ slot: 21, item: 'minecraft:iron_sword', name: 'Duel the champion', color: '#E74C3C', lore: ['Your first subordinate: /ttl tribe duel <tribe> <id>', 'A safe bout: the loser rests an hour'], command: `ttl tribe duel ${d.id} first` })
    items.push({ slot: 23, item: 'minecraft:white_banner', name: 'Offer protection', color: '#1D71B8', lore: [`The nation owner, at attitude ${this.num(t.protect_at, 50)}`, `Needs ${this.num(t.housing_min, 2)} free beds in your settlements`], command: `ttl tribe protect ${d.id}` })
    if (r.sworn && r.sworn === who.key) {
      ;['food', 'guards', 'scouts'].forEach((c, i) => items.push({ slot: 37 + i * 2, item: c === 'food' ? 'minecraft:cooked_beef' : c === 'guards' ? 'minecraft:shield' : 'minecraft:spyglass',
        name: `Contract: ${c}`, color: r.contract === c ? '#FDC300' : '#FFFFFF', lore: [r.contract === c ? 'Current contract' : 'The owner sets it'], command: `ttl tribe contract ${d.id} ${c}` }))
    }
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: d.title.substring(0, 32), rows: 6, items: items })}`)
    return 1
  },

  lines(server, player) {
    var all = this.read(server)
    var who = this.who(server, player)
    var self = this
    var out = []
    this.defs().forEach(d => {
      if (!self.active(server, d, all)) return
      var r = self.rec(all, d.id)
      out.push(`${d.title} (${d.kind}): attitude ${Number(r.att[who.key] || 0)}${r.sworn ? ` · sworn to ${self.keyName(server, r.sworn)}${r.contract ? `, contract ${r.contract}` : ''}${r.sworn === who.key ? `, unfed ${r.unfed} of ${self.num(self.part('tribes').unfed_days, 14)} days` : ''}` : ''}`)
    })
    all.pets.filter(p => p.key === who.key).forEach(p => out.push(`petitioner #${p.n} of ${(self.def(p.tribe) || { title: p.tribe }).title} waits until ${new Date(Number(p.until)).toISOString().substring(0, 16)} UTC`))
    return out
  }
}

TtlDay.step(25, 'tribes', (server, day) => TtlTribes.daily(server))

// The Boastful Envoy (director event tribe_envoy, events.toml): an online Life 2 soul (not a test bot) whose nation has a Town
// Hall, and an open, placed tribe not sworn to it.
try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'tribe_envoy',
      canStart(server) {
        if (TtlTribes.read(server).envoy) return 'an envoy already waits'
        return TtlTribes.envoyPick(server) ? null : 'no nation for an envoy'
      },
      start(server, ctx) {
        var x = TtlTribes.envoyPick(server)
        if (!x) return false
        TtlTribes.envoyOpen(server, x.p, x.d.id)
        var names = []
        server.getPlayerList().getPlayers().forEach(m => {
          try {
            var n = TtlNations.of(server, m)
            if (n && String(n.key) === x.who.key) names.push(String(m.username))
          } catch (e) {
            // not in a nation
          }
        })
        return { tribe: x.d.title, player: String(x.p.username), audience: names.length ? names : [String(x.p.username)] }
      }
    })
  }
} catch (e) {
  console.error(`[ttl] tribes: director registration failed: ${e}`)
}

// The chief and petitioner loop starts on the first tick after a (re)load with a stamp (a /reload does not fire
// ServerEvents.loaded).
TtlTribes.started = false
ServerEvents.tick(event => {
  if (TtlTribes.started) return
  TtlTribes.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.tribes.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.tribes.loop')) === stamp
  var loop = () => server.scheduleInTicks(TtlTribes.num(TtlTribes.part('tribes').chief_check_ticks, 400), () => {
    if (!alive()) return
    try {
      TtlTribes.loop(server)
    } catch (e) {
      console.error(`[ttl] tribes: loop failed: ${e}`)
    }
    loop()
  })
  server.scheduleInTicks(40, () => {
    if (!alive()) return
    try {
      TtlTribes.loop(server)
    } catch (e) {
      console.error(`[ttl] tribes: loop failed: ${e}`)
    }
    loop()
  })
})
