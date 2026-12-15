// priority: 64
// The roster core (GD-B1, world/build/GRAND_DESIGN.md §3.1-3.2, §3.7; data design/data/subs.toml + battle.toml [cp]).
// RECORDS ARE TRUTH, ENTITIES ARE VIEWS (GR1). A subordinate is an entity with a Tensura name and a permanent owner who is
// a Life 2 soul, of a subs.toml kind (any other named type enlists as beast_role; daemons, spirits and the megalodon are
// denied, G13; the legion's undead keep their own roster). It enlists through the Name Ledger (subs/naming.js, Tensura's
// NAMING_EVENT), the poll (every [stow] poll_ticks: named, owned entities within enlist_radius of their online owner) or
// `/ttl sub enlist`. Enlisting tags the entity ttl.sub, ttl.sub.o.<owner>, ttl.sid.<id>, makes it persistent and writes a
// record: the base sheet (max health, attack with the held weapon, armour, speed from the entity; EP from Tensura), level,
// loyalty (seeded by the naming type), post, state. CP = battle/formula.js over that sheet (GR4: the same numbers the live
// fight has). Name slots: base + nation rank + renown (subs.toml [caps]); over the cap a subordinate is enlisted
// UNSUSTAINED (no post, CP 0) until a slot frees (the Name Ledger vetoes the naming itself where it can).
// States: awake (an entity) · stowed (its NBT in the record) · away (a job, later) · injured (until) · fallen. GD-B2 adds the
// downed rule (subs/guard.js -> afterDown: injured or fallen by battle.toml [fate]), the modifiers (subs/stance.js: applied
// at enlist and rouse, stripped at stow so the stored sheet is the base sheet) and fall() (offices empty, squadmates mourn).
// Stow/rouse (the legion's routine): NBT saved before the entity is discarded (UUID, Pos, Brain, anger and wander keys
// stripped); rouse summons it at the owner. Refused: within combat_lock_seconds of damage, within cooldown_seconds of the
// last stow or rouse, while an entity tagged ttl.sid.<id> exists (X1), inside a domain that is not the owner's, within
// foreign_player_radius of a non-allied player (X6), over the retinue / area cap; over the server cap it is queued.
// Auto-stow: owner offline offline_minutes, or no soul within idle_radius for idle_minutes. A copy of an entity whose record
// is not awake, or a second entity with an awake record's id, is discarded when it loads ("[ttl] subs: duplicate", X1).
// Release: the record goes, the entity stays an ordinary Tensura subordinate, the slot frees after release_hours.
//
// API: TtlSub.enlist(server, ownerPlayer, entity, naming) -> {ok, id, why, unsustained} · stow(server, owner, id, opts) ·
//      rouse(server, player, id, opts) · release(server, player, id) · list(server, uuid) · cpOf(entryOrLegionEntry) ·
//      forceOf(server, uuid, filter) -> [{id, name, cp, src}] · slots(server, player) · namedOfNation(server, key)
//      · fall(server, ownerUuid, id, why) · afterDown(server, ownerUuid, id, fate, why) · retinueOf(server, player) (GD-B2, SO-S1)
// Server persistentData `ttl.subs` (compound {ownerUuid: JSON {list: [entry], released: [ms]}}), `ttl.subs.seq` (int),
// `ttl.subs.queue` (JSON [{o, id, at}]), `ttl.subs.loop`, test hooks `ttl.subs.testfast` (no cooldown or combat lock),
// `ttl.subs.testslots` ({uuid: n}). entry = {id, e, type, kind, role, tname, naming, named, evo, lvl, xp, loy, post, st,
// until, sheet {hp, atk, arm, spd, ep, at}, hpNow, stance, squad, honours, dim, x, y, z, nbt, moved, unsustained, stats}.
const TtlSub = {
  KEY: 'ttl.subs',
  SEQ: 'ttl.subs.seq',
  QUEUE: 'ttl.subs.queue',
  TAG: 'ttl.sub',
  STRIP: ['UUID', 'Pos', 'Motion', 'Rotation', 'FallDistance', 'Fire', 'OnGround', 'Air', 'PortalCooldown', 'Brain', 'leash', 'Leash',
    'Passengers', 'HurtTime', 'DeathTime', 'HurtByTimestamp', 'AngryAt', 'AngerTime', 'WanderPosX', 'WanderPosY', 'WanderPosZ'],
  hurtAt: {},
  rousing: 0,
  pairRousing: false,
  seenOff: {},
  idleSince: {},

  conf() {
    return TtlData.subs || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  uid(player) {
    return TtlLife.uuid(player)
  },

  juuid(text) {
    return Java.loadClass('java.util.UUID').fromString(String(text))
  },

  // ---- records -------------------------------------------------------------------------------------------------------

  record(server, uuid) {
    var raw = ''
    try {
      raw = TtlStore.getRaw(server.persistentData.getCompound(this.KEY), String(uuid))
    } catch (e) {
      raw = ''
    }
    var r = {}
    try {
      r = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] subs: record of ${uuid} unreadable, starting over: ${e}`)
    }
    if (!Array.isArray(r.list)) r.list = []
    if (!Array.isArray(r.released)) r.released = []
    return r
  },

  save(server, uuid, r) {
    var data = server.persistentData
    var c = data.getCompound(this.KEY)
    TtlStore.putJSON(c, String(uuid), r)
    data.put(this.KEY, c)
  },

  owners(server) {
    var out = []
    var it = server.persistentData.getCompound(this.KEY).getAllKeys().iterator()
    while (it.hasNext()) out.push(String(it.next()))
    return out
  },

  list(server, uuid) {
    return this.record(server, uuid).list
  },

  entry(rec, id) {
    for (var i = 0; i < rec.list.length; i++) if (Number(rec.list[i].id) === Number(id)) return rec.list[i]
    return null
  },

  // The owner and entry of a subordinate id (ids are unique server-wide).
  find(server, id) {
    var owners = this.owners(server)
    for (var i = 0; i < owners.length; i++) {
      var e = this.entry(this.record(server, owners[i]), id)
      if (e) return { owner: owners[i], entry: e }
    }
    return null
  },

  nextId(server) {
    var n = Number(server.persistentData.getInt(this.SEQ) || 0) + 1
    server.persistentData.putInt(this.SEQ, n)
    return n
  },

  // ---- Tensura existence ---------------------------------------------------------------------------------------------

  existence(e) {
    if (this.storages === undefined) {
      try {
        this.storages = Java.loadClass('io.github.manasmods.tensura.storage.TensuraStorages')
      } catch (err) {
        console.warn(`[ttl] subs: TensuraStorages not reachable, names and owners are not read: ${err}`)
        this.storages = null
      }
    }
    try {
      return this.storages ? this.storages.getExistenceFrom(e) : null
    } catch (err) {
      return null
    }
  },

  tname(e) {
    var x = this.existence(e)
    try {
      var n = x ? x.getName() : null
      return n ? String(n) : ''
    } catch (err) {
      return ''
    }
  },

  powner(e) {
    var x = this.existence(e)
    try {
      var o = x ? x.getPermanentOwner() : null
      return o ? String(o) : ''
    } catch (err) {
      return ''
    }
  },

  ep(e) {
    var x = this.existence(e)
    try {
      return x ? Number(x.getEP()) : 0
    } catch (err) {
      return 0
    }
  },

  evo(e) {
    try {
      return String(e.getNbt().get('EvoState') || '0')
    } catch (err) {
      return '0'
    }
  },

  // ---- kinds and slots -----------------------------------------------------------------------------------------------

  kindOf(type) {
    type = String(type)
    if ((this.part('deny').types || []).map(String).indexOf(type) >= 0) return null
    var out = null
    ;(this.conf().kind || []).forEach(k => { if (String(k.type) === type) out = k })
    if (out) return out
    if (type.indexOf('tensura:') !== 0) return null
    return { type: type, role: String(this.conf().beast_role || 'beast') }
  },

  slots(server, player) {
    var test = this.testSlots(server)[this.uid(player)]
    if (test !== undefined) return Number(test)
    var c = this.part('caps')
    var n = this.num(c.base_slots, 3)
    try {
      var nat = TtlNations.of(server, player)
      if (nat) n += this.num((c.rank_slots || {})[String(nat.rec.rank)], 0)
    } catch (e) {
      console.warn(`[ttl] subs: nation rank for slots unread: ${e}`)
    }
    try {
      n += Math.min(this.num(c.renown_slots_max, 3), Math.floor(Number(TtlRep.renown(server, player)) / this.num(c.renown_per_slot, 50)))
    } catch (e) {
      console.warn(`[ttl] subs: renown for slots unread: ${e}`)
    }
    return n
  },

  // Slots in use: every entry that is not fallen and not unsustained, plus releases younger than release_hours.
  used(server, uuid) {
    var rec = this.record(server, uuid)
    var hold = this.num(this.part('caps').release_hours, 24) * 3600000
    var now = Date.now()
    return rec.list.filter(x => x.st !== 'fallen' && !x.unsustained).length + rec.released.filter(t => now - Number(t) < hold).length
  },

  testSlots(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, 'ttl.subs.testslots')
      return raw ? JSON.parse(raw) : {}
    } catch (e) {
      return {}
    }
  },

  fast(server) {
    return !!server.persistentData.getBoolean('ttl.subs.testfast')
  },

  // ---- the sheet and CP ----------------------------------------------------------------------------------------------

  sel(id) {
    return `@e[tag=ttl.sid.${id},limit=1]`
  },

  attr(server, id, name) {
    return TtlCmd.run(server, `attribute ${this.sel(id)} ${name} get 1000`) / 1000
  },

  // The base sheet: attributes read from the entity (GD-B2's ttl:* modifiers are not on it yet), EP from Tensura.
  readSheet(server, e, id) {
    return {
      hp: this.attr(server, id, 'minecraft:generic.max_health'),
      atk: this.attr(server, id, 'minecraft:generic.attack_damage'),
      arm: this.attr(server, id, 'minecraft:generic.armor'),
      spd: this.attr(server, id, 'minecraft:generic.movement_speed'),
      ep: this.ep(e),
      at: Date.now()
    }
  },

  cfg() {
    return TtlBattleFormula.cfgOf((TtlData.battle || {}).cp)
  },

  // The unit sheet of a roster entry: its base sheet, level, loyalty and role; a pair's mount carries the pair's sheet and a
  // rider none (GD-T3 subs/pair.js: TtlPair.sheet, one unit).
  unitSheet(x) {
    if (x.pair && x.pair.as === 'mount' && typeof TtlPair !== 'undefined') {
      try {
        var ps = TtlPair.sheet(x)
        if (ps) return ps
      } catch (e) {
        console.warn(`[ttl] subs: pair sheet of #${x.id} unread: ${e}`)
      }
    }
    return { hp: x.sheet.hp, atk: x.sheet.atk, arm: x.sheet.arm, ep: x.sheet.ep, lvl: x.lvl, loy: x.loy, role: x.role, hpNow: x.hpNow }
  },

  // CP of a roster entry, or of a legion entry (necro/legion.js: subs.toml [legion] sheet per kind). A rider counts 0: its
  // strength is in its mount's pair (GD-T3).
  cpOf(x) {
    if (!x) return 0
    if (x.sheet) {
      if (x.unsustained || x.st === 'fallen') return 0
      if (x.pair && x.pair.as === 'rider') return 0
      return TtlBattleFormula.cp(this.unitSheet(x), this.cfg())
    }
    if (x.st === 'fallen') return 0
    var leg = this.part('legion')
    var s = x.knight ? leg.knight : leg[String(x.kind)] || leg.skeleton
    return s ? TtlBattleFormula.cp({ hp: s.hp, atk: s.atk, arm: s.arm, ep: s.ep, role: 'infantry' }, this.cfg()) : 0
  },

  // Living subordinates and legionnaires of a soul together (musters, battles). filter(x) -> bool on {src, entry}.
  forceOf(server, uuid, filter) {
    var out = []
    var self = this
    this.list(server, uuid).forEach(x => {
      if (x.st === 'fallen' || x.unsustained) return
      if (x.pair && x.pair.as === 'rider') return // GD-T3: one unit with its mount
      var item = { src: 'sub', id: x.id, name: x.tname, cp: self.cpOf(x), entry: x }
      if (!filter || filter(item)) out.push(item)
    })
    try {
      if (typeof TtlLegion !== 'undefined') TtlLegion.record(server, uuid).list.forEach(x => {
        if (x.st === 'fallen') return
        var item = { src: 'legion', id: x.id, name: x.tname || x.label || '', cp: self.cpOf(x), entry: x }
        if (!filter || filter(item)) out.push(item)
      })
    } catch (e) {
      console.warn(`[ttl] subs: legion adapter failed: ${e}`)
    }
    return out
  },

  // The intel report's line (SO-I1): names given by the nation's members.
  namedOfNation(server, key) {
    var self = this
    var n = 0
    TtlNations.membersOf(key).forEach(u => { n += self.list(server, String(u)).filter(x => x.st !== 'fallen').length })
    return `${n} named subordinate${n === 1 ? '' : 's'}`
  },

  // ---- enlisting -----------------------------------------------------------------------------------------------------

  sidOf(e) {
    try {
      var arr = e.getTags().toArray()
      for (var i = 0; i < arr.length; i++) {
        var t = String(arr[i])
        if (t.indexOf('ttl.sid.') === 0) return Number(t.substring(8))
      }
    } catch (err) {
      // no tags
    }
    return 0
  },

  // Why this entity cannot enlist for this owner, or ''.
  enlistRefusal(server, owner, e) {
    if (TtlLife.phase(owner) !== 'life2') return 'life2'
    if (e.isPlayer && e.isPlayer()) return 'player'
    var tags = e.getTags()
    if (tags.contains('ttl.legion') || tags.contains('ttl.npc') || tags.contains('ttl.probe')) return 'not a subordinate'
    if (this.sidOf(e)) return 'enlisted'
    if (!this.kindOf(String(e.type))) return 'kind'
    if (!this.tname(e)) return 'unnamed'
    if (this.powner(e) !== this.uid(owner)) return 'owner'
    return ''
  },

  enlist(server, owner, e, naming) {
    var why = this.enlistRefusal(server, owner, e)
    if (why) return { ok: false, why: why }
    var uuid = this.uid(owner)
    var kind = this.kindOf(String(e.type))
    var id = this.nextId(server)
    var unsustained = this.used(server, uuid) >= this.slots(server, owner)
    var tags = [this.TAG, `ttl.sub.o.${uuid}`, `ttl.sid.${id}`]
    tags.forEach(t => e.addTag(t))
    TtlCmd.run(server, `data merge entity ${this.sel(id)} {PersistenceRequired:1b}`)
    var start = this.part('loyalty').start || {}
    var nt = String(naming || '').toLowerCase()
    var entry = {
      id: id, e: String(e.uuid), type: String(e.type), kind: String(kind.type), role: String(kind.role || 'beast'), tname: this.tname(e),
      naming: nt, named: Date.now(), evo: this.evo(e), lvl: 1, xp: 0, loy: this.num(start[nt || 'unknown'], 50),
      post: unsustained ? 'none' : 'retinue', st: 'awake', until: 0, sheet: this.readSheet(server, e, id), hpNow: Number(e.getHealth()),
      stance: String(this.part('stance').default || 'line'), squad: 'a', honours: [], dim: String(e.level.dimension), x: Math.floor(e.x), y: Math.floor(e.y), z: Math.floor(e.z),
      nbt: '', moved: 0, unsustained: unsustained, stats: { wins: 0, losses: 0, jobs: 0, downs: 0 }
    }
    if (typeof TtlFeast !== 'undefined') try { entry.loy = this.clampLoy(entry.loy + TtlFeast.namingBonus(server, uuid, e)) } catch (err) { console.error(`[ttl] subs: feast bonus failed: ${err}`) } // GD-T11: a petitioner named at a feast
    var rec = this.record(server, uuid)
    rec.list.push(entry)
    this.save(server, uuid, rec)
    if (typeof TtlSubStance !== 'undefined') try { TtlSubStance.apply(server, entry, e); e.addTag('ttl.sq.a') } catch (err) { console.error(`[ttl] subs: modifiers of #${id} failed: ${err}`) } // GD-B2
    if (typeof TtlNaming !== 'undefined' && entry.tname) {
      // Names are unique per server (GD-T1): a name found by the poll goes into the ledger too.
      var led = TtlNaming.ledger(server)
      var low = entry.tname.toLowerCase()
      if (!led[low]) led[low] = { owner: uuid, sid: id, at: Date.now(), type: nt }
      else if (led[low].owner === uuid && !led[low].sid) led[low].sid = id
      TtlNaming.saveLedger(server, led)
    }
    console.info(`[ttl] subs: ${owner.username} enlisted #${id} ${entry.tname} (${entry.type}, ${naming || 'found'}), CP ${this.cpOf(entry)}${unsustained ? ', UNSUSTAINED (no slot)' : ''}`)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(owner, 'cmd', 'named') // chapter 26
    owner.tell(unsustained
      ? Text.yellow(`${entry.tname} follows you, but your soul cannot carry another name (${this.used(server, uuid)}/${this.slots(server, owner)}): unsustained until a slot frees.`)
      : Text.aqua(`${entry.tname} joins your roster (CP ${this.cpOf(entry)}, ${TtlBattleFormula.rank(this.cpOf(entry), this.cfg())}). /ttl sub`))
    return { ok: true, id: id, unsustained: unsustained, entry: entry }
  },

  // ---- stow and rouse ------------------------------------------------------------------------------------------------

  // The loaded entity of an entry: by its id tag (ServerLevel.getEntity(UUID) is not reachable from Rhino here), the
  // entry's dimension first.
  loadedEntity(server, entry) {
    var tag = `ttl.sid.${entry.id}`
    var found = null
    var dims = [String(entry.dim || 'minecraft:overworld')]
    var scan = level => {
      if (!level || found) return
      level.getEntities().forEach(e => {
        if (!found && e.getTags().contains(tag) && e.isAlive()) found = e
      })
    }
    scan(server.getLevel(dims[0]))
    if (!found) server.getAllLevels().forEach(l => { if (String(l.dimension) !== dims[0]) scan(l) })
    return found
  },

  countTagged(server, id) {
    return TtlCmd.run(server, `execute if entity @e[tag=ttl.sid.${id}]`)
  },

  locked(server, entry) {
    if (this.fast(server)) return ''
    var now = Date.now()
    var lock = this.num(this.part('stow').combat_lock_seconds, 10) * 1000
    if (now - Number(this.hurtAt[String(entry.id)] || 0) < lock) return 'combat'
    if (now - Number(entry.moved || 0) < this.num(this.part('stow').cooldown_seconds, 60) * 1000) return 'cooldown'
    return ''
  },

  stripNbt(e) {
    var tag = e.getNbt()
    this.STRIP.forEach(k => {
      try {
        tag.remove(k)
      } catch (err) {
        // missing keys are fine
      }
    })
    return String(tag)
  },

  // Stows one subordinate: {ok, why}. opts.force skips the combat lock and the cooldown (auto-stow, release).
  stow(server, ownerUuid, id, opts) {
    opts = opts || {}
    var rec = this.record(server, ownerUuid)
    var entry = this.entry(rec, id)
    if (!entry) return { ok: false, why: 'none' }
    if (entry.st !== 'awake') return { ok: false, why: 'not awake' }
    // GD-T3: a rider is stowed with its mount (the pair goes together), unless its mount is the one stowing it.
    if (entry.pair && entry.pair.as === 'rider' && !opts.withMount) {
      var mt = this.entry(rec, entry.pair.with)
      if (mt && mt.st === 'awake') return this.stow(server, ownerUuid, mt.id, opts)
    }
    var why = opts.force ? '' : this.locked(server, entry)
    if (why) return { ok: false, why: why }
    var e = this.loadedEntity(server, entry)
    if (!e) return { ok: false, why: 'not loaded' }
    entry.hpNow = Number(e.getHealth())
    if (typeof TtlSubStance !== 'undefined') try { entry.sheet = TtlSubStance.baseSheet(server, e, entry) } catch (err) { console.error(`[ttl] subs: sheet of #${id} at stow failed: ${err}`) } // GD-B2: base sheet, no ttl:* modifier in the NBT
    entry.nbt = this.stripNbt(e)
    entry.tname = this.tname(e) || entry.tname
    entry.evo = this.evo(e)
    entry.st = 'stowed'
    entry.moved = Date.now()
    entry.dim = String(e.level.dimension)
    entry.x = Math.floor(e.x)
    entry.y = Math.floor(e.y)
    entry.z = Math.floor(e.z)
    this.save(server, ownerUuid, rec)
    try {
      TtlCmd.run(server, `execute in ${entry.dim} run particle minecraft:poof ${e.x} ${e.y + 0.8} ${e.z} 0.3 0.5 0.3 0.02 12 force`)
    } catch (err) {
      // smoke is cosmetic
    }
    e.discard()
    console.info(`[ttl] subs: #${id} ${entry.tname} stowed${opts.why ? ` (${opts.why})` : ''}`)
    if (typeof TtlPair !== 'undefined' && entry.pair && entry.pair.as === 'mount') try { TtlPair.afterStow(server, ownerUuid, entry, opts) } catch (err) { console.error(`[ttl] subs: pair stow of #${id} failed: ${err}`) } // GD-T3
    return { ok: true }
  },

  // Awake subordinates of a soul; a rider in the saddle of its awake mount takes no slot of its own (GD-T3: a pair is one).
  awakeOf(server, uuid) {
    return this.list(server, uuid).filter(x => x.st === 'awake' && !(x.pair && x.pair.as === 'rider')).length
  },

  serverAwake(server) {
    var n = 0
    var self = this
    this.owners(server).forEach(o => { n += self.awakeOf(server, o) })
    return n
  },

  // A non-allied player within the radius (X6): '' or the name.
  foreignNear(server, player) {
    var r = this.num(this.part('stow').foreign_player_radius, 48)
    var mine = null
    try {
      mine = TtlNations.of(server, player)
    } catch (e) {
      mine = null
    }
    var team = null
    try {
      team = TtlNations.partyOf(player)
    } catch (e) {
      team = null
    }
    var out = ''
    var me = String(player.username)
    server.getPlayerList().getPlayers().forEach(p => {
      if (out || String(p.username) === me || String(p.level.dimension) !== String(player.level.dimension)) return
      if (p.isSpectator && p.isSpectator()) return
      if (Math.abs(p.x - player.x) > r || Math.abs(p.z - player.z) > r || Math.abs(p.y - player.y) > r) return
      try {
        var pt = TtlNations.partyOf(p)
        if (team && pt && String(TtlNations.keyOf(pt)) === String(TtlNations.keyOf(team))) return
        var theirs = TtlNations.of(server, p)
        if (mine && theirs && TtlNations.allied(server, mine.key, theirs.key)) return
      } catch (e) {
        // no party data: a stranger
      }
      out = String(p.username)
    })
    return out
  },

  // Why this soul may not rouse this entry here and now, or ''.
  rouseRefusal(server, player, entry) {
    if (TtlLife.phase(player) !== 'life2') return 'life2'
    if (!entry) return 'none'
    if (entry.st === 'fallen') return 'fallen'
    if (entry.st === 'injured' && Number(entry.until) > Date.now()) return 'injured'
    if (entry.st === 'awake') return 'awake'
    if (entry.st === 'away') return 'away'
    if (entry.pair && entry.pair.as === 'rider' && !this.pairRousing) return 'saddle' // GD-T3: called with its mount
    if (!entry.nbt) return 'none'
    if (this.countTagged(server, entry.id) > 0) return 'duplicate'
    var lock = this.locked(server, entry)
    if (lock) return lock
    try {
      var dom = typeof TtlDomains !== 'undefined' ? TtlDomains.canEdit(server, player, String(player.level.dimension), Math.floor(player.x), Math.floor(player.z)) : null
      if (dom && !dom.ok) return 'domain'
    } catch (e) {
      console.warn(`[ttl] subs: domain check failed: ${e}`)
    }
    if (this.foreignNear(server, player)) return 'foreign'
    var c = this.part('caps')
    if (!this.pairRousing && this.awakeOf(server, this.uid(player)) >= this.retinueOf(server, player)) return 'retinue' // a rider rides in its mount's slot (GD-T3)
    var ar = this.num(c.area_radius, 32)
    var near = TtlCmd.run(server, `execute as ${player.username} at @s if entity @e[tag=${this.TAG},distance=..${ar}]`)
    if (near >= this.num(c.area_awake, 12)) return 'area'
    if (this.serverAwake(server) >= this.num(c.server_awake, 40)) return 'full'
    return ''
  },

  why(code) {
    var t = {
      life2: 'Only a soul in its second life commands subordinates.', none: 'No such subordinate is resting.', fallen: 'That one has fallen.',
      injured: 'Still healing.', awake: 'Already at your side.', duplicate: 'It already walks the world.', combat: 'Not in the heat of a fight.',
      cooldown: 'Give it a minute: it only just moved.', domain: 'Not on land that is not yours.', foreign: 'Not with a stranger this close.',
      retinue: 'Your retinue is full.', area: 'Too many subordinates crowd this place.', full: 'The world is crowded: queued.',
      spawn: 'It could not be called here.', 'not awake': 'It is not at your side.', 'not loaded': 'It is too far away to call back.',
      away: 'It is away on a job.', saddle: 'It rides with its mount: call the mount.'
    }
    return t[code] || String(code)
  },

  // Rouses one subordinate at the soul: {ok, why, queued}.
  rouse(server, player, id, opts) {
    opts = opts || {}
    var uuid = this.uid(player)
    var rec = this.record(server, uuid)
    var entry = this.entry(rec, id)
    var why = this.rouseRefusal(server, player, entry)
    if (why === 'full' && !opts.fromQueue) {
      var q = this.queue(server)
      if (!q.some(x => x.o === uuid && Number(x.id) === Number(id))) q.push({ o: uuid, id: Number(id), at: Date.now() })
      this.saveQueue(server, q)
      return { ok: false, why: why, queued: true }
    }
    if (why) return { ok: false, why: why }
    var dim = String(player.level.dimension)
    var x = Math.floor(player.x) + 1.5
    var z = Math.floor(player.z) + 0.5
    var tags = [this.TAG, `ttl.sub.o.${uuid}`, `ttl.sid.${entry.id}`]
    var nbt = this.withTags(entry.nbt, tags)
    this.rousing = Number(entry.id)
    try {
      TtlCmd.run(server, `execute in ${dim} run summon ${entry.type} ${x} ${Math.floor(player.y)} ${z} ${nbt}`)
    } finally {
      this.rousing = 0
    }
    var e = null
    server.getLevel(dim).getEntities().forEach(c => { if (!e && c.getTags().contains(`ttl.sid.${entry.id}`)) e = c })
    if (!e) return { ok: false, why: 'spawn' }
    if (entry.tname && !this.tname(e)) TtlCmd.run(server, `tensura edit owner ${this.sel(entry.id)} name set ${entry.tname}`)
    if (this.powner(e) !== uuid) TtlCmd.run(server, `tensura edit owner ${this.sel(entry.id)} permanent set ${player.username}`)
    rec = this.record(server, uuid)
    entry = this.entry(rec, id)
    if (typeof TtlSubStance !== 'undefined') try { TtlSubStance.apply(server, entry, e); e.addTag(`ttl.sq.${entry.squad || 'a'}`); if (entry.hpNow) e.setHealth(Math.min(Number(entry.hpNow), Number(e.getMaxHealth()))) } catch (err) { console.error(`[ttl] subs: modifiers of #${id} at rouse failed: ${err}`) } // GD-B2
    entry.e = String(e.uuid)
    entry.st = 'awake'
    entry.nbt = ''
    entry.moved = Date.now()
    entry.dim = dim
    entry.x = Math.floor(x)
    entry.y = Math.floor(player.y)
    entry.z = Math.floor(z)
    this.save(server, uuid, rec)
    console.info(`[ttl] subs: #${id} ${entry.tname} roused at ${player.username}`)
    if (typeof TtlPair !== 'undefined' && entry.pair && entry.pair.as === 'mount') try { TtlPair.afterRouse(server, player, entry) } catch (err) { console.error(`[ttl] subs: pair rouse of #${id} failed: ${err}`) } // GD-T3
    return { ok: true }
  },

  // The stored NBT with our tags (the stored copy keeps its own Tags; ours are made sure of).
  withTags(nbt, tags) {
    var s = String(nbt || '{}')
    var m = s.match(/Tags:\[([^\]]*)\]/)
    var have = m ? m[1].split(',').map(t => t.trim().replace(/^"|"$/g, '')).filter(t => t) : []
    tags.forEach(t => { if (have.indexOf(t) < 0) have.push(t) })
    var list = `Tags:[${have.map(t => JSON.stringify(t)).join(',')}]`
    if (m) return s.replace(m[0], list)
    return s.replace(/^\{/, `{${list}${s.length > 2 ? ',' : ''}`)
  },

  release(server, player, id) {
    var uuid = this.uid(player)
    var rec = this.record(server, uuid)
    var entry = this.entry(rec, id)
    if (!entry) throw 'No such subordinate.'
    if (entry.st === 'stowed' && entry.nbt) {
      var r = this.rouse(server, player, id, { fromQueue: true })
      if (!r.ok) throw `Call it to your side first (${this.why(r.why)}).`
      rec = this.record(server, uuid)
      entry = this.entry(rec, id)
    }
    var e = this.loadedEntity(server, entry)
    if (e) [this.TAG, `ttl.sub.o.${uuid}`, `ttl.sid.${id}`].forEach(t => e.removeTag(t))
    if (entry.pair && typeof TtlPair !== 'undefined') try { TtlPair.unpairIn(rec, entry, 'released') } catch (err) { console.error(`[ttl] subs: unpair at a release failed: ${err}`) } // GD-T3
    rec.list = rec.list.filter(x => Number(x.id) !== Number(id))
    if (!entry.unsustained && entry.st !== 'fallen') rec.released.push(Date.now())
    this.save(server, uuid, rec)
    console.info(`[ttl] subs: ${player.username} released #${id} ${entry.tname}`)
    return entry
  },

  // Awake subordinates this soul may have: subs.toml [caps] retinue, or the General office's `retinue` (SO-S1) when one of
  // the soul's own subordinates holds it.
  retinueOf(server, player) {
    var n = this.num(this.part('caps').retinue, 4)
    try {
      if (typeof TtlOffice !== 'undefined') n = Math.max(n, TtlOffice.ownerEffect(server, this.uid(player), 'retinue', 0))
    } catch (e) {
      console.warn(`[ttl] subs: office retinue unread: ${e}`)
    }
    return n
  },

  clampLoy(v) {
    return Math.max(0, Math.min(100, Math.round(Number(v))))
  },

  loyaltyDelta(key) {
    return this.num((((TtlData.battle || {}).resolve || {}).loyalty || {})[key], 0)
  },

  // A subordinate falls (GD-B2: the fate table's death, or a death outside the downed rule). The office it held empties
  // (SO-S1), its squadmates lose loyalty, the owner is told (urgent ledger line). Returns the entry.
  fall(server, ownerUuid, id, why) {
    var rec = this.record(server, ownerUuid)
    var x = this.entry(rec, id)
    if (!x || x.st === 'fallen') return x
    var held = String(x.post || '')
    if (x.pair && typeof TtlPair !== 'undefined') try { TtlPair.unpairIn(rec, x, 'fallen') } catch (e) { console.error(`[ttl] subs: unpair at a fall failed: ${e}`) } // GD-T3
    x.st = 'fallen'
    x.until = 0
    x.post = 'none'
    var mate = this.loyaltyDelta('mate_fell')
    var self = this
    rec.list.forEach(m => {
      if (m.id !== x.id && m.st !== 'fallen' && String(m.squad || 'a') === String(x.squad || 'a')) m.loy = self.clampLoy(Number(m.loy) + mate)
    })
    this.save(server, ownerUuid, rec)
    console.info(`[ttl] subs: #${id} ${x.tname} has fallen (${why || 'death'})`)
    var p = this.online(server, ownerUuid)
    if (p) p.tell(Text.red(`${x.tname} has fallen.`))
    if (typeof TtlAway !== 'undefined') try { TtlAway.note(server, ownerUuid, 'sub', { name: x.tname, what: 'has fallen' }, { urgent: true }) } catch (e) { console.error(`[ttl] subs: away note failed: ${e}`) }
    if (typeof TtlOffice !== 'undefined') try { TtlOffice.onFallen(server, ownerUuid, Number(id), held) } catch (e) { console.error(`[ttl] subs: office check after a fall failed: ${e}`) } // SO-S1
    return x
  },

  // After the downed rule stowed it: injured for fate.hours, or fallen (fate.fallen). Returns the fate.
  afterDown(server, ownerUuid, id, fate, why, hp) {
    var rec = this.record(server, ownerUuid)
    var x = this.entry(rec, id)
    if (!x) return fate
    x.stats = x.stats || {}
    x.stats.downs = Number(x.stats.downs || 0) + 1
    if (fate.fallen) {
      this.save(server, ownerUuid, rec)
      this.fall(server, ownerUuid, id, `downed: ${why}, ${fate.ctx}`)
      return fate
    }
    x.st = 'injured'
    x.until = Date.now() + Number(fate.hours) * 3600000
    x.loy = this.clampLoy(Number(x.loy) + this.loyaltyDelta('injured'))
    this.save(server, ownerUuid, rec)
    console.info(`[ttl] subs: #${id} ${x.tname} downed by ${why} (${fate.ctx}): injured ${fate.hours} h`)
    var p = this.online(server, ownerUuid)
    if (p) p.tell(Text.yellow(`${x.tname} is down, not dead: injured for ${fate.hours} h.`))
    else if (typeof TtlAway !== 'undefined') try { TtlAway.note(server, ownerUuid, 'sub', { name: x.tname, what: `was downed and is injured for ${fate.hours} h` }, {}) } catch (e) { console.error(`[ttl] subs: away note failed: ${e}`) }
    return fate
  },

  // ---- queue, poll, reconcile ----------------------------------------------------------------------------------------

  queue(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.QUEUE)
      var q = raw ? JSON.parse(raw) : []
      return Array.isArray(q) ? q : []
    } catch (e) {
      return []
    }
  },

  saveQueue(server, q) {
    TtlStore.putJSON(server.persistentData, this.QUEUE, q)
  },

  drain(server) {
    var q = this.queue(server)
    if (!q.length) return
    var left = []
    var self = this
    q.forEach(item => {
      var p = null
      try {
        p = server.getPlayerList().getPlayer(self.juuid(item.o))
      } catch (e) {
        p = null
      }
      if (!p || self.serverAwake(server) >= self.num(self.part('caps').server_awake, 40)) {
        if (p) left.push(item)
        return
      }
      var r = self.rouse(server, p, item.id, { fromQueue: true })
      if (!r.ok && r.why === 'full') left.push(item)
    })
    this.saveQueue(server, left)
  },

  online(server, uuid) {
    try {
      return server.getPlayerList().getPlayer(this.juuid(uuid))
    } catch (e) {
      return null
    }
  },

  soulNear(server, e, r) {
    var found = false
    server.getPlayerList().getPlayers().forEach(p => {
      if (found || String(p.level.dimension) !== String(e.level.dimension)) return
      if (Math.abs(p.x - e.x) <= r && Math.abs(p.z - e.z) <= r) found = true
    })
    return found
  },

  // The poll: enlist named owned entities near their owners; keep positions; auto-stow; mark the missing.
  poll(server) {
    var self = this
    var st = this.part('stow')
    var now = Date.now()
    var er = this.num(st.enlist_radius, 32)
    server.getPlayerList().getPlayers().forEach(p => {
      if (TtlLife.phase(p) !== 'life2') return
      try {
        p.level.getEntitiesWithin(p.boundingBox.inflate(er)).forEach(e => {
          if (e.isPlayer() || !e.isLiving() || self.sidOf(e)) return
          if (String(e.type).indexOf('tensura:') !== 0) return
          if (!self.enlistRefusal(server, p, e)) self.enlist(server, p, e, '')
        })
      } catch (err) {
        console.error(`[ttl] subs: enlist poll near ${p.username} failed: ${err}`)
      }
    })
    var offMs = this.num(st.offline_minutes, 5) * 60000
    var idleMs = this.num(st.idle_minutes, 5) * 60000
    var idleR = this.num(st.idle_radius, 96)
    this.owners(server).forEach(o => {
      var rec = self.record(server, o)
      var changed = false
      var on = self.online(server, o)
      if (on) delete self.seenOff[o]
      else if (!self.seenOff[o]) self.seenOff[o] = now
      rec.list.forEach(x => {
        if (x.st === 'injured' && Number(x.until) <= now) {
          x.st = x.nbt || x.fake ? 'stowed' : 'fallen'
          x.hpNow = null // healed: full health at the next rouse (GD-B2)
          changed = true
        }
        if (x.st !== 'awake') return
        var e = self.loadedEntity(server, x)
        if (!e) return
        x.x = Math.floor(e.x)
        x.y = Math.floor(e.y)
        x.z = Math.floor(e.z)
        x.hpNow = Number(e.getHealth())
        changed = true
        var key = `${o}:${x.id}`
        if (self.soulNear(server, e, idleR)) delete self.idleSince[key]
        else if (!self.idleSince[key]) self.idleSince[key] = now
        var why = !on && now - self.seenOff[o] >= offMs ? 'owner offline' : self.idleSince[key] && now - self.idleSince[key] >= idleMs ? 'no soul near' : ''
        if (why) {
          self.save(server, o, rec)
          self.stow(server, o, x.id, { force: true, why: why })
          rec = self.record(server, o)
          changed = false
        }
      })
      if (changed) self.save(server, o, rec)
    })
    this.drain(server)
  },

  // X1: a loaded copy of a subordinate that should not exist is discarded. True when the entity was discarded.
  reconcile(server, e, joining) {
    var id = this.sidOf(e)
    if (!id || this.rousing === id) return false
    var f = this.find(server, id)
    var uuid = String(e.uuid)
    if (!f) return false
    var x = f.entry
    var dup = x.st !== 'awake' || (x.e && x.e !== uuid && this.loadedEntity(server, x))
    if (dup) {
      console.warn(`[ttl] subs: duplicate of #${id} ${x.tname} discarded (record ${x.st})`)
      if (!joining) e.discard()
      return true
    }
    if (x.e !== uuid) {
      var rec = this.record(server, f.owner)
      var en = this.entry(rec, id)
      en.e = uuid
      this.save(server, f.owner, rec)
    }
    return false
  }
}

// Damage marks the combat lock (taking or dealing).
EntityEvents.afterHurt(event => {
  try {
    var e = event.entity
    var id = TtlSub.sidOf(e)
    if (id) TtlSub.hurtAt[String(id)] = Date.now()
    var src = event.source ? event.source.getEntity() : null
    var sid = src ? TtlSub.sidOf(src) : 0
    if (sid) TtlSub.hurtAt[String(sid)] = Date.now()
  } catch (err) {
    // not a living entity
  }
})

// X1: a copy that should not exist is refused when it loads (the stale chunk copy of a stowed one, a second body).
// event.cancel() leaves by throwing: outside the try.
EntityEvents.spawned(event => {
  var drop = false
  try {
    var e = event.entity
    if (!e.getTags().contains('ttl.sub')) return
    drop = TtlSub.reconcile(e.getServer(), e, true)
  } catch (err) {
    console.error(`[ttl] subs: reconcile failed: ${err}`)
  }
  if (drop) event.cancel()
})

// A subordinate that dies outside the downed rule (subs/guard.js: a /kill, the void) is fallen.
EntityEvents.death(event => {
  try {
    var e = event.entity
    var id = TtlSub.sidOf(e)
    if (!id) return
    var f = TtlSub.find(e.getServer(), id)
    if (!f || f.entry.st !== 'awake' || f.entry.e !== String(e.uuid)) return
    TtlSub.fall(e.getServer(), f.owner, id, 'death')
  } catch (err) {
    console.error(`[ttl] subs: death handling failed: ${err}`)
  }
})

// The poll loop starts on the first tick after a (re)load: a /reload does not fire ServerEvents.loaded, and the stamp
// makes the loop of the older script load stop.
TtlSub.started = false
ServerEvents.tick(event => {
  if (TtlSub.started) return
  TtlSub.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.subs.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.subs.loop')) === stamp
  var loop = () => server.scheduleInTicks(TtlSub.num(TtlSub.part('stow').poll_ticks, 200), () => {
    if (!alive()) return
    try {
      TtlSub.poll(server)
    } catch (e) {
      console.error(`[ttl] subs: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})
