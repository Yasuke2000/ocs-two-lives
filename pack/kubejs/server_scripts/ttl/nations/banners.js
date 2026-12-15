// priority: 52
// War banners and a shared enemy (SO-W2 + SO-W4: world/build/SOCIETY_RESEARCH.md W2/W4, world/build/GRAND_DESIGN.md §3.6 row
// "War banner", §6 G5, ECONOMY §6.4.4; knobs design/data/nations.toml [banner] [alliance], battle.toml [hybrid]
// banner_radius / garrison_live, nations.toml [war] score.raid_objective, settle.toml [raid] infra_damage_pct and [[war_site]]).
// OBJECTIVES THAT ARE NOT BLOCKS: a banner is a record with a marker (an invulnerable armour stand carrying a banner, tag
// ttl.banner.<id>); nothing is placed or broken.
//   Plant    `/ttl nation banner plant [<enemy nation>]` (a member of a nation at ACTIVE war, Life 2): where the member stands,
//            inside one of the nation's own settlements (TtlSettle.settlementAt) or within a neutral site's radius
//            (TtlDefence.siteNear); one standing banner per site; at most per_war banners per war.
//   Garrison `/ttl nation banner guard <banner> <id>` (a member, their own roster entry: the post banner:<id>, stowed: a record,
//            GR1); `unguard <id>`.
//   Tick     every tick_seconds IN WAR HOURS (TtlPvp.inWarHours): ENEMY = an online Life 2 member of the war's other nation
//            within [hybrid] banner_radius of the banner. An enemy near rouses the garrison (TtlHybrid.summonEntry at the
//            banner, up to [hybrid] garrison_live, Aggressive; the fast poll sets each on the nearest enemy; the downed rule and
//            the war-hour PvP rules hold); calm_seconds with no enemy near stows it again. A tick with no enemy near: the holder
//            scores `points` (TtlWar.score, "banner"); a banner at a site held by another nation (or nobody) takes the site
//            after capture_ticks such ticks (TtlDefence.setHolder). An enemy near with no garrison unit standing and no member
//            of the holder's side near advances the capture; after capture_ticks the banner FALLS: the enemy scores [war]
//            score.raid_objective; in a settlement TtlDefence.damage takes [raid] infra_damage_pct of its infra (not while
//            Rebuilding); at a site the enemy becomes the holder. G5: a nation with no member online loses at most
//            offline_losses_per_day banners a day (the capture waits at its last step). The banners of a war that is over come
//            down at the next tick.
//   Alliance (SO-W4, TtlAlliance) while a boss of [alliance] events roams (events/calamity.js +line polls it), every member who
//            hit it (TtlBoss rec.hit, rec.dmg) or stood near it for near_polls boss polls counts for their nation; when it is
//            gone, the nations that took part (at least min_nations, plus the Forest Mandate's wardens when `wardens`) earn
//            the joint title, online members the stage ttl.title.<id>, each taking part the Notice heat `calamity_kill`.
// API: TtlBanners.plant(server, player, enemyName, at) · guard(server, player, ref, sref) · unguard(server, player, sref) ·
//      remove(server, player, ref) · tick(server) · fast(server) · of(server, key) · lines(server, key) ·
//      TtlAlliance.poll(server) · tally(server, bossKey, uuids, title) · close(server, bossKey) · titlesOf(server, key)
// Server persistentData `ttl.banners` (JSON {seq, list: [{id, nation, war, enemy, by, at {dim, x, y, z}, site, settle, placed,
//   state (standing|fallen|down), roused, lastEnemy, cap, held (calm ticks), pts, t (last tick), why}], loss: {key: {day, n}},
//   last (ms of the last tick)}), `ttl.banners.loop`; `ttl.alliance` (JSON {open: {bossKey: {title, t0, part: {key: [uuid]}}},
//   hist: [{title, at, nations, wardens}], titles: {key: [{id, title, at, boss}]}}).
const TtlBanners = {
  KEY: 'ttl.banners',
  LOOP: 'ttl.banners.loop',
  TAG: 'ttl.banner',
  D: 86400000,

  conf() {
    return (TtlData.nations || {}).banner || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  k(name, d) {
    return this.num(this.conf()[name], d)
  },

  radius() {
    return TtlHybrid.k('banner_radius', 48)
  },

  load(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      var v = raw ? JSON.parse(raw) : {}
      if (!Array.isArray(v.list)) v.list = []
      if (!v.loss || typeof v.loss !== 'object') v.loss = {}
      v.seq = Number(v.seq || 0)
      return v
    } catch (e) {
      console.error(`[ttl] banners: records unreadable, starting over: ${e}`)
      return { seq: 0, list: [], loss: {} }
    }
  },

  save(server, v) {
    // Fallen and lowered banners: the last 20 are kept.
    var standing = v.list.filter(b => b.state === 'standing')
    var gone = v.list.filter(b => b.state !== 'standing').slice(-20)
    v.list = gone.concat(standing).sort((a, b) => a.id - b.id)
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  ref(v, ref) {
    var r = String(ref || 'last')
    var list = v.list
    if (r === 'last') return list.length ? list[list.length - 1] : null
    var out = null
    list.forEach(b => { if (Number(b.id) === Number(r)) out = b })
    return out
  },

  of(server, key) {
    return this.load(server).list.filter(b => b.state === 'standing' && b.nation === String(key))
  },

  // The active wars of a nation: [{id, enemy}].
  wars(server, key) {
    if (typeof TtlWar === 'undefined') return []
    var v = TtlWar.read(server)
    TtlWar.sync(server, v)
    return v.list.filter(w => w.state === 'active' && (w.a === key || w.b === key)).map(w => ({ id: Number(w.id), enemy: w.a === key ? w.b : w.a }))
  },

  warActive(server, b) {
    return this.wars(server, b.nation).some(w => Number(w.id) === Number(b.war))
  },

  name(server, key) {
    return TtlNations.nameOfKey(server, key)
  },

  post(b) {
    return `banner:${b.id}`
  },

  // ---- the marker -------------------------------------------------------------------------------------------------------

  mtag(b) {
    return `${this.TAG}.${b.id}`
  },

  marker(server, b) {
    var label = JSON.stringify(`${this.name(server, b.nation)}'s war banner`)
    TtlCmd.run(server, `execute in ${b.at.dim} run summon minecraft:armor_stand ${b.at.x + 0.5} ${b.at.y} ${b.at.z + 0.5} {Tags:["${this.TAG}","${this.mtag(b)}"],Invulnerable:1b,NoGravity:1b,PersistenceRequired:1b,CustomNameVisible:1b,CustomName:'${label}',ArmorItems:[{},{},{},{id:"minecraft:white_banner",count:1}]}`)
  },

  unmark(server, b) {
    TtlCmd.run(server, `kill @e[type=minecraft:armor_stand,tag=${this.mtag(b)}]`)
  },

  // ---- plant, guard, remove ---------------------------------------------------------------------------------------------

  // at (ops/tests): {dim, x, y, z, site, settle} skips the place rule.
  plant(server, player, enemyName, at) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: war banners are for souls in their second life'
    var nat = TtlNations.require(server, player)
    var wars = this.wars(server, nat.key)
    if (!wars.length) throw `war: ${nat.rec.name} is at no active war`
    var war = wars[0]
    if (enemyName) {
      var other = TtlNations.byName(server, String(enemyName))
      war = other ? wars.filter(w => w.enemy === other.key)[0] : null
      if (!war) throw `war: no active war with ${enemyName}`
    }
    var v = this.load(server)
    var mine = v.list.filter(b => b.state === 'standing' && b.nation === nat.key && Number(b.war) === war.id)
    if (mine.length >= this.k('per_war', 2)) throw `limit: ${nat.rec.name} keeps ${this.k('per_war', 2)} banners standing in this war`
    var pos = at || { dim: TtlLife.dimensionOf(player), x: Math.floor(player.getX()), y: Math.floor(player.getY()), z: Math.floor(player.getZ()) }
    var site = at ? (at.site || '') : ''
    var settleN = at ? Number(at.settle || 0) : 0
    if (!at) {
      var s = String(pos.dim) === TtlLife.OVERWORLD ? TtlSettle.settlementAt(server, nat.key, pos.x, pos.z) : null
      var st = typeof TtlDefence !== 'undefined' ? TtlDefence.siteNear(pos.dim, pos.x, pos.z) : null
      if (s) settleN = Number(s.n)
      else if (st) site = String(st.id)
      else throw 'place: plant a war banner inside one of your settlements or at a neutral site (/ttl nation banner sites)'
    }
    if (site && v.list.some(b => b.state === 'standing' && b.site === site)) throw `taken: a banner already stands at ${(TtlDefence.site(site) || { title: site }).title}`
    v.seq += 1
    var b = { id: v.seq, nation: nat.key, war: war.id, enemy: war.enemy, by: TtlLife.uuid(player), at: { dim: String(pos.dim), x: Number(pos.x), y: Number(pos.y), z: Number(pos.z) },
      site: site, settle: settleN, placed: Date.now(), state: 'standing', roused: false, lastEnemy: 0, cap: 0, held: 0, pts: 0, t: 0, why: '' }
    v.list.push(b)
    this.save(server, v)
    this.marker(server, b)
    var sname = settleN && typeof TtlDefence !== 'undefined' ? (TtlDefence.find(server, nat.key, settleN).s || {}).name : ''
    var where = site ? (TtlDefence.site(site) || { title: site }).title : settleN ? (sname || `settlement ${settleN}`) : `${b.at.x} ${b.at.y} ${b.at.z}`
    console.info(`[ttl] banners: #${b.id} ${nat.rec.name} plants a war banner at ${where} (war #${war.id} with ${this.name(server, war.enemy)})`)
    try {
      TtlNations.tell(server, nat.key, `${player.username} plants a war banner at ${where}.`)
      TtlNations.tell(server, war.enemy, `${nat.rec.name} plants a war banner at ${where}.`)
    } catch (e) {
      // nobody online
    }
    return b
  },

  guard(server, player, ref, sref) {
    var v = this.load(server)
    var b = this.ref(v, ref)
    if (!b || b.state !== 'standing') throw `banner: no standing banner ${ref}`
    var nat = TtlNations.require(server, player)
    if (nat.key !== b.nation) throw 'banner: that banner is not your nation\'s'
    var uuid = TtlSub.uid(player)
    var sid = TtlWorkers.idOf(server, uuid, sref)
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
      var st = TtlSub.stow(server, uuid, x.id, { force: true, why: 'guards a war banner' })
      if (!st.ok) throw `stow: ${x.tname} cannot be stowed (${st.why})`
      rec = TtlSub.record(server, uuid)
      x = TtlSub.entry(rec, sid)
    }
    x.post = this.post(b)
    x.postAt = Date.now()
    TtlSub.save(server, uuid, rec)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'post') // chapter 26
    console.info(`[ttl] banners: #${x.id} ${x.tname} of ${player.username} guards banner #${b.id}`)
    return { x: x, b: b }
  },

  unguard(server, player, sref) {
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, TtlWorkers.idOf(server, uuid, sref))
    if (!x) throw 'sub: no such subordinate on your roster'
    if (String(x.post || '').indexOf('banner:') !== 0) throw `post: ${x.tname} guards no banner`
    if (x.st === 'awake') {
      var e = this.entityOf(server, x)
      TtlHybrid.stowEntry(server, uuid, x.id, e, 'leaves its banner')
      rec = TtlSub.record(server, uuid)
      x = TtlSub.entry(rec, x.id)
    }
    x.post = 'retinue'
    x.postAt = Date.now()
    delete x.bannerFight
    TtlSub.save(server, uuid, rec)
    return x
  },

  remove(server, player, ref) {
    var v = this.load(server)
    var b = this.ref(v, ref)
    if (!b || b.state !== 'standing') throw `banner: no standing banner ${ref}`
    var nat = TtlNations.require(server, player)
    if (nat.key !== b.nation) throw 'banner: that banner is not your nation\'s'
    this.lower(server, b.id, `lowered by ${player.username}`)
    return b
  },

  // ---- the garrison -----------------------------------------------------------------------------------------------------

  guards(server, b) {
    var post = this.post(b)
    var out = []
    TtlNations.membersOf(b.nation).forEach(u => {
      TtlSub.list(server, String(u)).forEach(x => { if (String(x.post) === post && x.st !== 'fallen') out.push({ owner: String(u), x: x }) })
    })
    return out
  },

  entityOf(server, x) {
    var e = null
    var lvl = server.getLevel(String(x.dim || TtlLife.OVERWORLD))
    if (!lvl) return null
    lvl.getEntities().forEach(c => { if (!e && c.getTags().contains(`ttl.sid.${x.id}`)) e = c })
    return e
  },

  standing(server, b) {
    var out = []
    var lvl = server.getLevel(b.at.dim)
    if (!lvl) return out
    var tag = `${this.TAG}.g.${b.id}`
    lvl.getEntities().forEach(e => { if (e.isAlive() && e.getTags().contains(tag)) out.push(e) })
    return out
  },

  rouse(server, b) {
    var cap = Math.min(TtlHybrid.k('garrison_live', 6), TtlSub.num(TtlSub.part('caps').garrison_live, 6))
    var sp = TtlHybrid.k('spawn_spread', 3)
    var n = 0
    var self = this
    this.guards(server, b).forEach(g => {
      if (n >= cap || !TtlBattle.eligible(g.x, Date.now())) return
      var pos = { dim: b.at.dim, x: b.at.x + ((n % 3) - 1) * sp + 0.5, y: Math.floor(b.at.y), z: b.at.z - 2 - Math.floor(n / 3) * 2 + 0.5 }
      var e = TtlHybrid.summonEntry(server, g.owner, g.x.id, pos, [self.TAG, `${self.TAG}.g.${b.id}`], false, { bannerFight: b.id })
      if (!e) return
      if (typeof TtlSubOrders !== 'undefined') try { TtlSubOrders.call(server, e, 'setAggressive', '{Behaviour:2}') } catch (err) { /* it fights back anyway */ }
      n++
    })
    console.info(`[ttl] banners: #${b.id} garrison roused: ${n} unit${n === 1 ? '' : 's'} at ${b.at.x} ${b.at.y} ${b.at.z}`)
    return n
  },

  stowGarrison(server, b, why) {
    var self = this
    this.guards(server, b).forEach(g => {
      if (g.x.st !== 'awake' || Number(g.x.bannerFight) !== Number(b.id)) return
      var e = self.entityOf(server, g.x)
      TtlHybrid.stowEntry(server, g.owner, g.x.id, e, `banner #${b.id}: ${why}`)
      var rec = TtlSub.record(server, g.owner)
      var x = TtlSub.entry(rec, g.x.id)
      if (x && x.bannerFight) {
        delete x.bannerFight
        TtlSub.save(server, g.owner, rec)
      }
    })
    // Strays with the banner's tag (an entry removed meanwhile).
    this.standing(server, b).forEach(e => { if (!TtlSub.sidOf(e)) e.discard() })
  },

  // ---- the tick ---------------------------------------------------------------------------------------------------------

  // Online Life 2 members of a nation within the banner radius: [player].
  near(server, b, key) {
    var r = this.radius()
    var out = []
    TtlNations.membersOf(key).forEach(u => {
      var p = TtlSub.online(server, String(u))
      if (!p || TtlLife.phase(p) !== 'life2' || TtlLife.dimensionOf(p) !== b.at.dim) return
      var d = Math.sqrt(Math.pow(p.getX() - b.at.x, 2) + Math.pow(p.getY() - b.at.y, 2) + Math.pow(p.getZ() - b.at.z, 2))
      if (d <= r) out.push(p)
    })
    return out
  },

  online(server, key) {
    return TtlNations.membersOf(key).some(u => !!TtlSub.online(server, String(u)))
  },

  lower(server, id, why) {
    var v = this.load(server)
    var b = this.ref(v, id)
    if (!b || b.state !== 'standing') return
    b.state = 'down'
    b.why = String(why)
    this.save(server, v)
    this.stowGarrison(server, b, why)
    this.unmark(server, b)
    // Its guards go back to the retinue.
    this.guards(server, b).forEach(g => {
      var rec = TtlSub.record(server, g.owner)
      var x = TtlSub.entry(rec, g.x.id)
      if (x && String(x.post) === `banner:${b.id}`) {
        x.post = 'retinue'
        TtlSub.save(server, g.owner, rec)
      }
    })
    console.info(`[ttl] banners: #${b.id} comes down (${why})`)
  },

  today() {
    return Math.floor(Date.now() / this.D)
  },

  fall(server, b, by) {
    var v = this.load(server)
    var x = this.ref(v, b.id)
    if (!x || x.state !== 'standing') return
    x.state = 'fallen'
    x.why = `taken by ${by}`
    var l = v.loss[b.nation] || { day: 0, n: 0 }
    if (l.day !== this.today()) l = { day: this.today(), n: 0 }
    l.n += 1
    v.loss[b.nation] = l
    this.save(server, v)
    this.stowGarrison(server, b, 'the banner fell')
    this.unmark(server, b)
    this.guards(server, b).forEach(g => {
      var rec = TtlSub.record(server, g.owner)
      var e = TtlSub.entry(rec, g.x.id)
      if (e && String(e.post) === `banner:${b.id}`) {
        e.post = 'retinue'
        TtlSub.save(server, g.owner, rec)
      }
    })
    var pts = TtlWar.num((TtlWar.conf().score || {}).raid_objective, 5)
    TtlWar.score(server, b.enemy, b.nation, pts, `${by} took ${this.name(server, b.nation)}'s banner #${b.id}`)
    var where = b.site ? (TtlDefence.site(b.site) || { title: b.site }).title : b.settle ? `settlement ${b.settle}` : `${b.at.x} ${b.at.z}`
    var infra = 0
    if (b.settle && typeof TtlDefence !== 'undefined') {
      var s = TtlDefence.find(server, b.nation, b.settle).s
      if (s) where = s.name
      infra = TtlDefence.damage(server, b.nation, b.settle, TtlDefence.num(TtlDefence.conf().infra_damage_pct, 10), `war banner #${b.id}`)
    }
    if (b.site && typeof TtlDefence !== 'undefined') TtlDefence.setHolder(server, b.site, b.enemy, `banner #${b.id} taken`)
    var line = `${this.name(server, b.enemy)} takes ${this.name(server, b.nation)}'s war banner at ${where}${infra ? ` (${infra} infrastructure lost)` : ''}.`
    console.info(`[ttl] banners: #${b.id} falls: ${line}`)
    try {
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', line)
    } catch (e) {
      console.warn(`[ttl] banners: news failed: ${e}`)
    }
    try {
      TtlAway.noteNation(server, b.nation, 'war', { what: line }, { urgent: true, key: `banner:${b.id}` })
    } catch (e) {
      console.error(`[ttl] banners: ledger line failed: ${e}`)
    }
  },

  tickOne(server, b, warHours) {
    if (!this.warActive(server, b)) {
      this.lower(server, b.id, 'the war is over')
      return
    }
    if (!warHours) return
    var enemies = this.near(server, b, b.enemy)
    var friends = this.near(server, b, b.nation)
    var now = Date.now()
    var v = this.load(server)
    var x = this.ref(v, b.id)
    x.t = now
    if (enemies.length) {
      x.lastEnemy = now
      x.held = 0
      var roused = x.roused
      this.save(server, v)
      if (!roused) {
        this.rouse(server, b)
        v = this.load(server)
        x = this.ref(v, b.id)
        x.roused = true
      }
      var up = this.standing(server, b).length
      if (!up && !friends.length) {
        var limit = this.k('offline_losses_per_day', 1)
        var l = v.loss[b.nation] || { day: 0, n: 0 }
        var capped = !this.online(server, b.nation) && l.day === this.today() && l.n >= limit
        var need = this.k('capture_ticks', 3)
        x.cap = capped ? Math.min(Number(x.cap || 0) + 1, need - 1) : Number(x.cap || 0) + 1
        this.save(server, v)
        console.info(`[ttl] banners: #${b.id} contested by ${enemies[0].username}: capture ${x.cap}/${need}${capped ? ' (G5: no more losses today while nobody is online)' : ''}`)
        if (x.cap >= need) this.fall(server, x, enemies[0].username)
        return
      }
      x.cap = 0
      this.save(server, v)
      return
    }
    // No enemy near: the holder scores; a site changes hands after capture_ticks calm ticks.
    x.cap = 0
    x.held = Number(x.held || 0) + 1
    var pts = this.k('points', 1)
    x.pts = Number(x.pts || 0) + pts
    this.save(server, v)
    TtlWar.score(server, b.nation, b.enemy, pts, `banner #${b.id} held`)
    if (b.site && typeof TtlDefence !== 'undefined' && TtlDefence.holder(server, b.site) !== b.nation && x.held >= this.k('capture_ticks', 3)) {
      TtlDefence.setHolder(server, b.site, b.nation, `banner #${b.id} held`)
    }
  },

  tick(server) {
    var warHours = typeof TtlPvp === 'undefined' || TtlPvp.inWarHours(server)
    var self = this
    var v = this.load(server)
    v.last = Date.now()
    this.save(server, v)
    v.list.filter(b => b.state === 'standing').forEach(b => {
      try {
        self.tickOne(server, b, warHours)
      } catch (e) {
        console.error(`[ttl] banners: #${b.id} tick failed: ${e}`)
      }
    })
  },

  // The fast poll: a roused garrison is set on the nearest enemy; calm_seconds without one stows it.
  fast(server) {
    var self = this
    var v = this.load(server)
    v.list.filter(b => b.state === 'standing' && b.roused).forEach(b => {
      try {
        var enemies = self.near(server, b, b.enemy)
        var ents = self.standing(server, b)
        if (enemies.length) {
          ents.forEach(e => {
            try {
              var t = e.getTarget ? e.getTarget() : null
              if (t && t.isAlive() && enemies.some(p => String(p.uuid) === String(t.uuid))) return
              var best = null
              var bd = Infinity
              enemies.forEach(p => {
                var d = Math.pow(p.getX() - e.getX(), 2) + Math.pow(p.getZ() - e.getZ(), 2)
                if (d < bd) {
                  bd = d
                  best = p
                }
              })
              if (best) e.setTarget(best)
            } catch (err) {
              // an entity that takes no target
            }
          })
          return
        }
        if (Date.now() - Number(b.lastEnemy || 0) >= self.k('calm_seconds', 30) * 1000) self.calm(server, b.id)
      } catch (e) {
        console.error(`[ttl] banners: #${b.id} poll failed: ${e}`)
      }
    })
  },

  calm(server, id) {
    var v = this.load(server)
    var b = this.ref(v, id)
    if (!b) return
    b.roused = false
    this.save(server, v)
    this.stowGarrison(server, b, 'calm')
    console.info(`[ttl] banners: #${b.id} garrison stands down (no enemy near)`)
  },

  lines(server, key) {
    var self = this
    var out = this.of(server, key).map(b => {
      var where = b.site ? (TtlDefence.site(b.site) || { title: b.site }).title : b.settle ? ((TtlDefence.find(server, key, b.settle).s || {}).name || `settlement ${b.settle}`) : `${b.at.x} ${b.at.y} ${b.at.z}`
      return `  #${b.id} at ${where} (war with ${self.name(server, b.enemy)}): ${self.guards(server, b).length} guards${b.roused ? ', roused' : ''} · ${b.pts} points${b.cap ? ` · contested ${b.cap}/${self.k('capture_ticks', 3)}` : ''}`
    })
    return out.length ? out : ['  no war banners standing']
  }
}

// SO-W4: a shared enemy. See the header.
const TtlAlliance = {
  KEY: 'ttl.alliance',

  conf() {
    return (TtlData.nations || {}).alliance || {}
  },

  load(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      var v = raw ? JSON.parse(raw) : {}
      if (!v.open || typeof v.open !== 'object') v.open = {}
      if (!Array.isArray(v.hist)) v.hist = []
      if (!v.titles || typeof v.titles !== 'object') v.titles = {}
      return v
    } catch (e) {
      console.error(`[ttl] alliance: records unreadable, starting over: ${e}`)
      return { open: {}, hist: [], titles: {} }
    }
  },

  save(server, v) {
    v.hist = v.hist.slice(-20)
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  natOf(server, uuid) {
    return TtlWorkers.natOf(server, String(uuid))
  },

  // Adds contributors (uuids) to the tally of a boss (opened when new).
  tally(server, bossKey, uuids, title) {
    var v = this.load(server)
    var o = v.open[String(bossKey)] || (v.open[String(bossKey)] = { title: String(title || 'a calamity'), t0: Date.now(), part: {} })
    var self = this
    var added = 0
    ;(uuids || []).forEach(u => {
      var k = self.natOf(server, u)
      if (!k) return
      var list = o.part[k] || (o.part[k] = [])
      if (list.indexOf(String(u)) < 0) {
        list.push(String(u))
        added++
      }
    })
    this.save(server, v)
    return added
  },

  // events/calamity.js +line: reads the live calamity bosses (TtlBoss records of an [alliance] event) and closes the tallies
  // of bosses that are gone.
  poll(server) {
    if (typeof TtlBoss === 'undefined') return
    var events = (this.conf().events || []).map(String)
    var need = Number(this.conf().near_polls || 3)
    var active = TtlBoss.load(server)
    var self = this
    var live = {}
    Object.keys(active).forEach(key => {
      var rec = active[key]
      if (!rec || events.indexOf(String(rec.event || '')) < 0) return
      live[key] = true
      var who = []
      Object.keys(rec.hit || {}).forEach(u => who.push(u))
      Object.keys(rec.dmg || {}).forEach(u => { if (Number(rec.dmg[u]) > 0) who.push(u) })
      Object.keys(rec.near || {}).forEach(u => { if (Number(rec.near[u]) >= need) who.push(u) })
      var def = TtlBoss.def(rec.id)
      self.tally(server, key, who, def ? def.title : rec.id)
    })
    var v = this.load(server)
    Object.keys(v.open).forEach(key => { if (!live[key] && key.indexOf('test') !== 0) self.close(server, key) })
  },

  close(server, bossKey) {
    var v = this.load(server)
    var o = v.open[String(bossKey)]
    if (!o) return []
    delete v.open[String(bossKey)]
    this.save(server, v)
    var c = this.conf()
    var nations = TtlNations.all(server)
    var took = Object.keys(o.part).filter(k => nations[k] && o.part[k].length)
    var wardens = []
    if (c.wardens !== false && took.length && typeof TtlMandate !== 'undefined') {
      Object.keys(nations).forEach(k => {
        try {
          if (took.indexOf(k) < 0 && TtlMandate.wardsOf(server, k).length) wardens.push(k)
        } catch (e) {
          // no mandate data
        }
      })
    }
    // Heat for those who took part (GD-T12a calamity_kill).
    took.forEach(k => {
      try {
        if (typeof TtlNotice !== 'undefined') TtlNotice.heat(server, k, 'calamity_kill')
      } catch (e) {
        console.error(`[ttl] alliance: notice heat failed: ${e}`)
      }
    })
    var all = took.concat(wardens)
    var min = Number(c.min_nations || 2)
    v = this.load(server)
    v.hist.push({ title: o.title, at: Date.now(), nations: took, wardens: wardens })
    if (took.length >= min) {
      var id = String(c.id || 'jura_alliance')
      var title = String(c.title || 'Alliance of the Jura')
      all.forEach(k => {
        var list = v.titles[k] || (v.titles[k] = [])
        list.push({ id: id, title: title, at: Date.now(), boss: o.title })
        if (list.length > 10) v.titles[k] = list.slice(-10)
        TtlNations.membersOf(k).forEach(u => {
          var p = TtlSub.online(server, String(u))
          if (!p) return
          p.stages.add(`ttl.title.${id}`)
          var raw = String(p.persistentData.getString('ttl.titles') || '')
          var tl = raw ? raw.split(',') : []
          if (tl.indexOf(id) < 0) tl.push(id)
          p.persistentData.putString('ttl.titles', tl.join(','))
          p.tell(Text.gold(`Title earned: ${title} (against ${o.title}).`))
        })
      })
      var names = all.map(k => nations[k].name)
      var line = `The ${title}: ${names.slice(0, -1).join(', ')}${names.length > 1 ? ' and ' : ''}${names[names.length - 1]} stood together against ${o.title}.`
      console.info(`[ttl] alliance: ${line}`)
      try {
        if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', line)
      } catch (e) {
        console.warn(`[ttl] alliance: news failed: ${e}`)
      }
    } else console.info(`[ttl] alliance: ${o.title} is gone; ${took.length} nation${took.length === 1 ? '' : 's'} took part (the title needs ${min})`)
    this.save(server, v)
    return all
  },

  titlesOf(server, key) {
    return this.load(server).titles[String(key)] || []
  }
}

// The banner tick and the fast poll start on the first tick after a (re)load with a stamp (a /reload does not fire
// ServerEvents.loaded).
TtlBanners.started = false
ServerEvents.tick(event => {
  if (TtlBanners.started) return
  TtlBanners.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlBanners.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlBanners.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(20, () => {
    if (!alive()) return
    try {
      if (!server.persistentData.getBoolean('ttl.banners.hold')) {
        TtlBanners.fast(server)
        var v = TtlBanners.load(server)
        if (Date.now() - Number(v.last || 0) >= TtlBanners.k('tick_seconds', 60) * 1000 && v.list.some(b => b.state === 'standing')) TtlBanners.tick(server)
      }
    } catch (e) {
      console.error(`[ttl] banners: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

// Players (Life 2): /ttl nation banner                         your nation's standing banners and the neutral sites
//                   /ttl nation banner plant [<enemy nation>]  plant a war banner here (your settlement or a neutral site, an active war)
//                   /ttl nation banner guard <banner> <id>     post a subordinate to a banner's garrison
//                   /ttl nation banner unguard <id>            back to the retinue
//                   /ttl nation banner lower <banner>          take your nation's banner down
// Ops: /ttl nation banner test <player> plant <x> <y> <z> [site <id>] [settle <n>] | guard <banner> <id> | unguard <id> |
//                   tick | calm <banner> | hold on|off | wipe | alliance <player> [<player> ...] | alliance close
//      /ttl nation banner expect <player> <banner|last> state <s> | roused yes|no | garrison <n> | cap <n> | pts <n> | guards <n> |
//                   banners <n> | tryplant ok|<reason> | alliance yes|no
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
      console.info(`[ttl] banners: command refused: ${e}`)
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
      console.info(`[ttl] banners: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'tick') TtlBanners.tick(s)
    else if (a[0] === 'hold') s.persistentData.putBoolean('ttl.banners.hold', a[1] === 'on')
    else if (a[0] === 'calm') TtlBanners.calm(s, a[1] || 'last')
    else if (a[0] === 'wipe') {
      var v = TtlBanners.load(s)
      v.list.filter(b => b.state === 'standing').forEach(b => TtlBanners.lower(s, b.id, 'test wipe'))
      TtlStore.putRaw(s.persistentData, TtlBanners.KEY, '')
      s.persistentData.putBoolean('ttl.banners.hold', false)
    } else if (a[0] === 'alliance') {
      if (a[1] === 'close') TtlAlliance.close(s, 'test')
      else TtlAlliance.tally(s, 'test', a.slice(1).map(n => TtlLife.uuid(who(s, n))), 'the Test Calamity')
    } else {
      var p = who(s, a[0])
      if (a[1] === 'plant') {
        var at = { dim: TtlLife.dimensionOf(p), x: Number(a[2]), y: Number(a[3]), z: Number(a[4]) }
        for (var i = 5; i < a.length; i++) {
          if (a[i] === 'site') at.site = a[++i]
          else if (a[i] === 'settle') at.settle = Number(a[++i])
        }
        var b = TtlBanners.plant(s, p, null, at)
        say(ctx, `banners: #${b.id} planted`)
        return 1
      } else if (a[1] === 'guard') TtlBanners.guard(s, p, a[2], a[3])
      else if (a[1] === 'unguard') TtlBanners.unguard(s, p, a[2])
      else throw 'nation banner test tick | hold on|off | calm <banner> | wipe | alliance <players..>|close | <player> plant <x y z> [site <id>] [settle <n>] | <player> guard <banner> <id> | <player> unguard <id>'
    }
    say(ctx, `banners: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var got
    if (a[1] === 'tryplant') {
      try {
        TtlBanners.plant(s, p, null, null)
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] banners: refused: ${e}`)
        got = reason(e)
      }
    } else if (a[1] === 'banners') {
      var n = TtlNations.require(s, p)
      got = String(TtlBanners.of(s, n.key).length)
    } else if (a[1] === 'alliance') {
      var m = TtlNations.require(s, p)
      got = TtlAlliance.titlesOf(s, m.key).length ? 'yes' : 'no'
    } else {
      var v = TtlBanners.load(s)
      var b = TtlBanners.ref(v, a[1])
      if (!b) throw `no banner ${a[1]}`
      var k = a[2]
      if (k === 'state') got = String(b.state)
      else if (k === 'roused') got = b.roused ? 'yes' : 'no'
      else if (k === 'garrison') got = String(TtlBanners.standing(s, b).length)
      else if (k === 'cap') got = String(b.cap || 0)
      else if (k === 'pts') got = String(b.pts || 0)
      else if (k === 'guards') got = String(TtlBanners.guards(s, b).length)
      else throw 'nation banner expect <player> <banner|last> state|roused|garrison|cap|pts|guards <v> | <player> banners <n> | tryplant <reason> | alliance yes|no'
    }
    if (got !== want) throw `banners ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `banners ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation').then(Commands.literal('banner')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var n = TtlNations.require(s, p)
      p.tell(Text.gold(`War banners of ${n.rec.name}:`))
      TtlBanners.lines(s, n.key).forEach(l => p.tell(Text.of(l)))
      TtlAlliance.titlesOf(s, n.key).slice(-3).forEach(t => p.tell(Text.gray(`  ${t.title} (against ${t.boss})`)))
      return 1
    }))
    .then(Commands.literal('sites').executes(own((ctx, p) => {
      var s = server(ctx)
      p.tell(Text.gold('Neutral sites (a war banner takes them):'))
      TtlDefence.sites().forEach(st => {
        var h = TtlDefence.holder(s, st.id)
        p.tell(Text.of(`  ${st.title} (${st.x} ${st.z}): ${h ? `held by ${TtlNations.nameOfKey(s, h)}` : 'unheld'} · ${Object.keys(st.output || {}).map(i => `${st.output[i]} ${i}`).join(', ')} a day`))
      })
      return 1
    })))
    .then(Commands.literal('plant').executes(own((ctx, p) => {
      var b = TtlBanners.plant(server(ctx), p, null, null)
      p.tell(Text.green(`War banner #${b.id} planted. Post guards: /ttl nation banner guard ${b.id} <id>`))
      return 1
    })).then(Commands.argument('enemy', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var b = TtlBanners.plant(server(ctx), p, String(Arguments.GREEDY_STRING.getResult(ctx, 'enemy')).trim(), null)
      p.tell(Text.green(`War banner #${b.id} planted. Post guards: /ttl nation banner guard ${b.id} <id>`))
      return 1
    }))))
    .then(Commands.literal('guard').then(Commands.argument('banner', Arguments.STRING.create(event)).then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var r = TtlBanners.guard(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'banner')), String(Arguments.STRING.getResult(ctx, 'id')))
      p.tell(Text.green(`${r.x.tname} guards war banner #${r.b.id}.`))
      return 1
    })))))
    .then(Commands.literal('unguard').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var x = TtlBanners.unguard(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
      p.tell(Text.gray(`${x.tname} leaves its banner.`))
      return 1
    }))))
    .then(Commands.literal('lower').then(Commands.argument('banner', Arguments.STRING.create(event)).executes(own((ctx, p) => {
      var b = TtlBanners.remove(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'banner')))
      p.tell(Text.gray(`War banner #${b.id} comes down.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
