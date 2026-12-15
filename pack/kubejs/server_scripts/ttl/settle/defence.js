// priority: 53
// Defence, raids, war damage and neutral sites (CL4, world/build/ECONOMY_POLITICS_DESIGN.md §6.4.4, COLONY_LITE.md CL4,
// world/build/GRAND_DESIGN.md §2.2 Garrison, §2.6 `guard:<settlement>`, §3.6, GR5; knobs design/data/settle.toml [raid]
// [[war_site]], battle.toml [hybrid] and the raid [[force]] rows). Blocks are never touched: raids are for people, treasuries
// and infrastructure (SOCIETY §2.4).
//   Guards   `/ttl settle guard assign <id>` (a member, for their own roster entry, at a Build Desk of the settlement): the post
//            guard:<n> (GR3: one post; refused while fallen, away, injured, unsustained, holding an office or another post, or
//            within the post cooldown); an awake one is stowed: the garrison is a record (GR1). `clear` frees the post.
//   Raid     the director event `settle_raid` (events.toml) -> TtlDefence.pick: one settlement by its raid WEIGHT
//            ([raid] weights[tier] x TtlDensity.raid (GD-T10) x every factor registered with TtlDefence.weight (GD-T12b's
//            raid_weight)) among CANDIDATES: [raid] enabled, the nation not Rebuilding, the settlement older than grace_days,
//            not raided within cooldown_hours, no raid open there, a garrison, and a member online who is not a test bot
//            (GR5). TtlDefence.start runs [raid] forces[tier] against the strongest guard roster (one soul's guards: the hybrid
//            layer fights one soul's garrison) through GD-B4 (TtlHybrid.start at 2 blocks south of the Town Hall, place = the
//            settlement's name, ground = [hybrid] garrison_ground + [raid] ground[type] per registered building type, horn =
//            [hybrid] horn_seconds + the Thought Link's raid warning). A force with an Easy NPC unit (or a camp) is fought by
//            the numbers at once (TtlHybrid `nolive`): Wave 6a spars showed Easy NPC enemies landing few blows on Tensura mobs,
//            so their live fight would not match the horn's odds (GR4).
//   Result   the poll reads the hybrid record. Held: happiness + happiness_won for happiness_days. Lost: happiness +
//            happiness_lost and infra - infra_damage_pct % (TtlDefence.damage; buildings above the new slot count stand IDLE:
//            x0 output through TtlWorkers.mult until infra is bought back). A `raid` ledger line for every member (urgent when
//            lost). Kind `challenge` (GD-T7b's challengers): injuries only, no infra, no happiness. Listeners:
//            TtlDefence.listen(fn(server, raid, held)).
//   War      TtlDefence.damage(server, key, n, pct, why) for SO-W2's fallen banners (nations/banners.js); nothing while the
//            nation is Rebuilding (TtlWar.rebuilding).
//   Sites    settle.toml [[war_site]]: neutral landmarks that change hands only through a war banner (SO-W2). The holder's
//            capital Warehouse receives the site's output every world_day (the `defence` step, order 23, x the away factor).
//   Duty     the GD-T13c duty `garrison`: a settlement with fewer guards than [raid] guards[tier] (re-registered here).
// API: TtlDefence.start(server, key, n, opts {force, kind, auto, still, horn, ev, check (the raid rules), anyone}) -> {ok, id, mode, why, text} ·
//      candidates(server, opts) · pick(server, opts) · weightOf(server, key, s) · weight(fn(server, key, s) -> factor) ·
//      garrisonOf(server, key, s) · guardsOf(server, key, s) · groundOf(s) · damage(server, key, n, pct, why) · idle(s, b) ·
//      happiness(server, key, s) · holder(server, siteId) · setHolder(server, siteId, key, why) · siteNear(dim, x, z) ·
//      listen(fn) · poll(server) · daily(server) · lines(server, key)
// Server persistentData `ttl.defence` (JSON {seq, open: [{id, key, n, fight, kind, force, t0, owner, ev}], hist: [{id, key,
//   n, name, kind, force, fight, result, held, infra, t0, t}] ([raid] log_size), sites: {siteId: {holder, since, by}}, bots
//   (test hook: test bots count as members for the director)}), `ttl.defence.loop` (the poll's stamp). Inside `ttl.settle`:
//   settlement fields raidAt (ms of the last raid), rbuf {v, until} (the raid's happiness), founded (CL1).
const TtlDefence = {
  KEY: 'ttl.defence',
  LOOP: 'ttl.defence.loop',
  D: 86400000,
  H: 3600000,
  weights: [],
  listeners: [],

  conf() {
    return (TtlData.settle || {}).raid || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  sites() {
    return (TtlData.settle || {}).war_site || []
  },

  site(id) {
    var out = null
    this.sites().forEach(x => { if (String(x.id) === String(id)) out = x })
    return out
  },

  // ---- storage ----------------------------------------------------------------------------------------------------------

  load(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      var v = raw ? JSON.parse(raw) : {}
      if (!Array.isArray(v.open)) v.open = []
      if (!Array.isArray(v.hist)) v.hist = []
      if (!v.sites || typeof v.sites !== 'object') v.sites = {}
      v.seq = Number(v.seq || 0)
      return v
    } catch (e) {
      console.error(`[ttl] defence: records unreadable, starting over: ${e}`)
      return { seq: 0, open: [], hist: [], sites: {} }
    }
  },

  save(server, v) {
    var max = this.num(this.conf().log_size, 30)
    if (v.hist.length > max) v.hist = v.hist.slice(-max)
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  // The settlement n of nation key inside a fresh read: {all, s} (s null when gone).
  find(server, key, n) {
    var all = TtlSettle.readAll(server)
    var s = null
    TtlSettle.rec(all, key).list.forEach(x => { if (Number(x.n) === Number(n)) s = x })
    return { all: all, s: s }
  },

  // ---- guards -----------------------------------------------------------------------------------------------------------

  post(s) {
    return `guard:${s.n}`
  },

  // Every roster entry of the nation's members posted to the settlement (not fallen): [{owner, x}].
  guardsOf(server, key, s) {
    var post = this.post(s)
    var out = []
    TtlNations.membersOf(key).forEach(u => {
      TtlSub.list(server, String(u)).forEach(x => {
        if (String(x.post) === post && x.st !== 'fallen') out.push({ owner: String(u), x: x })
      })
    })
    return out
  },

  // The strongest one-soul garrison of the settlement: {owner, ids, cp, n} or null (the guards who can fight now).
  garrisonOf(server, key, s) {
    var now = Date.now()
    var by = {}
    this.guardsOf(server, key, s).forEach(g => {
      var x = g.x
      if (!TtlBattle.eligible(x, now) || (x.pair && x.pair.as === 'rider')) return
      var r = by[g.owner] || (by[g.owner] = { owner: g.owner, ids: [], cp: 0 })
      r.ids.push(Number(x.id))
      r.cp += Number(TtlSub.cpOf(x) || 0)
    })
    var best = null
    Object.keys(by).forEach(u => { if (!best || by[u].cp > best.cp) best = by[u] })
    if (best) best.n = best.ids.length
    return best
  },

  assign(server, player, sref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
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
    var mine = this.post(at.s)
    if (post === mine) throw `post: ${x.tname} already guards ${at.s.name}`
    if (post.indexOf('office:') === 0) throw `post: ${x.tname} holds an office: relieve it first`
    if (['retinue', 'rest', 'none', ''].indexOf(post) < 0) throw `post: ${x.tname} holds a post (${post})`
    var cd = TtlSub.num(TtlSub.part('orders').post_cooldown_minutes, 10) * 60000
    if (!TtlSub.fast(server) && x.postAt && Date.now() - Number(x.postAt) < cd) throw `post: ${x.tname} only just changed its post: wait ${Math.ceil((cd - (Date.now() - Number(x.postAt))) / 60000)} min`
    if (x.st === 'awake') {
      var st = TtlSub.stow(server, uuid, x.id, { force: true, why: 'goes on guard' })
      if (!st.ok) throw `stow: ${x.tname} cannot be stowed (${st.why})`
      rec = TtlSub.record(server, uuid)
      x = TtlSub.entry(rec, sid)
    }
    x.post = mine
    x.postAt = Date.now()
    TtlSub.save(server, uuid, rec)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'post') // chapter 26
    var f = this.find(server, at.nat.key, at.s.n)
    if (f.s) {
      TtlSettle.log(f.s, `${x.tname} stands guard (${player.username})`)
      TtlSettle.saveAll(server, f.all)
    }
    console.info(`[ttl] defence: #${x.id} ${x.tname} of ${player.username} guards ${at.s.name} (${at.nat.rec.name})`)
    return { x: x, s: at.s }
  },

  clear(server, player, sref) {
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, TtlWorkers.idOf(server, uuid, sref))
    if (!x) throw 'sub: no such subordinate on your roster'
    if (String(x.post || '').indexOf('guard:') !== 0) throw `post: ${x.tname} stands no guard`
    if (x.st === 'awake' && x.garrison) throw `fight: ${x.tname} is fighting at its post`
    x.post = 'retinue'
    x.postAt = Date.now()
    TtlSub.save(server, uuid, rec)
    console.info(`[ttl] defence: #${x.id} ${x.tname} of ${player.username} leaves its guard post`)
    return x
  },

  // ---- weight, ground, candidates -------------------------------------------------------------------------------------

  // GD-T12b (and later packages): fn(server, key, s) -> a factor on the settlement's raid weight (1 = none).
  weight(fn) {
    if (typeof fn === 'function') this.weights.push(fn)
  },

  weightOf(server, key, s) {
    var w = this.num((this.conf().weights || {})[TtlSettle.tierOf(s)], 1)
    if (typeof TtlDensity !== 'undefined') w *= TtlDensity.raid(s, server) // GD-T10
    this.weights.forEach(fn => {
      try {
        var f = Number(fn(server, key, s))
        if (isFinite(f) && f >= 0) w *= f
      } catch (e) {
        console.error(`[ttl] defence: a raid weight factor failed: ${e}`)
      }
    })
    return Math.round(w * 10000) / 10000
  },

  groundOf(s) {
    var g = TtlHybrid.k('garrison_ground', 1.1)
    var add = this.conf().ground || {}
    var seen = {}
    ;(s.buildings || []).forEach(b => {
      if (seen[b.type] || add[b.type] === undefined) return
      seen[b.type] = true
      g += Number(add[b.type])
    })
    return Math.round(g * 100) / 100
  },

  isBot(name) {
    try {
      return typeof TtlDiscord !== 'undefined' && TtlDiscord.isBot ? !!TtlDiscord.isBot(String(name)) : false
    } catch (e) {
      return false
    }
  },

  // A member of the nation online (and not a test bot unless the `bots` hook is on).
  manned(server, key, v) {
    var self = this
    var bots = !!(v || this.load(server)).bots
    return TtlNations.membersOf(key).some(u => {
      var p = TtlSub.online(server, String(u))
      return !!p && (bots || !self.isBot(p.username))
    })
  },

  // Why a settlement cannot be raided now ('' = it can). opts.anyone: skip the member-online rule (ops).
  refusal(server, key, s, v, opts) {
    var c = this.conf()
    opts = opts || {}
    if (c.enabled === false && !opts.force) return 'off: settlement raids are switched off'
    try {
      if (typeof TtlWar !== 'undefined' && TtlWar.rebuilding(server, key)) return 'rebuilding: the nation is rebuilding after a war'
    } catch (e) {
      // no war ledger
    }
    var now = Date.now()
    if (now - Number(s.founded || 0) < this.num(c.grace_days, 7) * this.D) return `grace: ${s.name} is younger than ${this.num(c.grace_days, 7)} days`
    if (s.raidAt && now - Number(s.raidAt) < this.num(c.cooldown_hours, 48) * this.H) return `cooldown: ${s.name} was raided less than ${this.num(c.cooldown_hours, 48)} h ago`
    if (v.open.some(r => r.key === key && Number(r.n) === Number(s.n))) return `open: a raid on ${s.name} is under way`
    if (!this.garrisonOf(server, key, s)) return `garrison: ${s.name} keeps no garrison`
    if (!opts.anyone && !this.manned(server, key, v)) return 'nobody: no member of the nation is online (GR5)'
    if (!TtlBattle.force(this.forceFor(s))) return `force: no raid force for a ${TtlSettle.tierOf(s)}`
    return ''
  },

  forceFor(s) {
    return String((this.conf().forces || {})[TtlSettle.tierOf(s)] || '')
  },

  candidates(server, opts) {
    var v = this.load(server)
    var all = TtlSettle.readAll(server)
    var nations = TtlNations.all(server)
    var self = this
    var out = []
    Object.keys(all).forEach(key => {
      if (!nations[key]) return
      ;(all[key].list || []).forEach(s => {
        if (self.refusal(server, key, s, v, opts)) return
        out.push({ key: key, s: s, w: self.weightOf(server, key, s) })
      })
    })
    return out
  },

  // One candidate by weight (r in [0, 1) for tests), or null.
  pick(server, opts, r) {
    var list = this.candidates(server, opts).filter(c => c.w > 0)
    if (!list.length) return null
    var total = list.reduce((a, c) => a + c.w, 0)
    var roll = (r === undefined || r === null ? Math.random() : Number(r)) * total
    for (var i = 0; i < list.length; i++) {
      roll -= list[i].w
      if (roll < 0) return list[i]
    }
    return list[list.length - 1]
  },

  // ---- the raid ---------------------------------------------------------------------------------------------------------

  npcForce(f0) {
    return !!f0 && (!!f0.nolive || !!f0.camp || (f0.units || []).some(u => !!u.npc)) // GD-T12b: `nolive` rows (an uncalibrated type)
  },

  start(server, key, n, opts) {
    opts = opts || {}
    var f = this.find(server, key, n)
    var s = f.s
    if (!s) return { ok: false, why: 'none', text: 'No such settlement.' }
    var v = this.load(server)
    if (opts.check) {
      var why = this.refusal(server, key, s, v, { anyone: !!opts.anyone })
      if (why) return { ok: false, why: why.split(':')[0], text: why }
    }
    if (v.open.some(r => r.key === key && Number(r.n) === Number(s.n))) return { ok: false, why: 'open', text: `A fight at ${s.name} is under way.` }
    var gar = this.garrisonOf(server, key, s)
    if (!gar) return { ok: false, why: 'garrison', text: `${s.name} keeps no garrison.` }
    var forceId = String(opts.force || this.forceFor(s))
    var f0 = TtlBattle.force(forceId)
    if (!f0) return { ok: false, why: 'force', text: `No force ${forceId}.` }
    var horn = opts.horn !== undefined ? Number(opts.horn) : TtlHybrid.k('horn_seconds', 180)
    if (opts.horn === undefined && typeof TtlLink !== 'undefined') try { horn += Number(TtlLink.raidWarning(server, key)) } catch (e) { /* no Link */ }
    if (opts.horn === undefined && typeof TtlStudies !== 'undefined') try { horn += Number(TtlStudies.raidWarning(server, key)) } catch (e) { console.error(`[ttl] defence: study warning failed: ${e}`) } // CL5: Watch fires, Signal horns, Road scouts
    var r = TtlHybrid.start(server, {
      owner: gar.owner, nation: key, force: forceId, name: TtlNations.nameOfId(server, gar.owner),
      at: { dim: String(s.dim || TtlLife.OVERWORLD), x: Number(s.at[0]), y: Number(s.at[1]), z: Number(s.at[2]) + 2 },
      place: s.name, ground: this.groundOf(s), ids: gar.ids, horn: horn, auto: !!opts.auto, still: !!opts.still,
      nolive: this.npcForce(f0)
    })
    if (!r.ok) return r
    v = this.load(server)
    v.seq += 1
    var raid = { id: v.seq, key: key, n: Number(s.n), fight: Number(r.id), kind: String(opts.kind || 'raid'), force: forceId, t0: Date.now(), owner: gar.owner, ev: opts.ev || '' }
    v.open.push(raid)
    this.save(server, v)
    console.info(`[ttl] defence: ${raid.kind} #${raid.id} on ${s.name} (${TtlNations.nameOfKey(server, key)}): ${f0.title} vs ${TtlNations.nameOfId(server, gar.owner)}'s garrison (${gar.n}, ground ${this.groundOf(s)}), hybrid #${r.id} mode ${r.mode}`)
    // The fight may already be over (auto at once): settle it now.
    this.poll(server)
    return { ok: true, id: raid.id, fight: r.id, mode: r.mode, s: s, force: f0 }
  },

  held(result) {
    return /win$|^won$/.test(String(result || ''))
  },

  poll(server) {
    var v = this.load(server)
    if (!v.open.length) return
    var self = this
    var done = []
    v.open.forEach(raid => {
      var fight = TtlHybrid.fight(server, raid.fight)
      if (!fight) done.push({ raid: raid, result: 'lost track' })
      else if (fight.state === 'done') done.push({ raid: raid, result: String(fight.result) })
    })
    if (!done.length) return
    v.open = v.open.filter(r => !done.some(d => d.raid.id === r.id))
    this.save(server, v)
    done.forEach(d => {
      try {
        self.finish(server, d.raid, d.result)
      } catch (e) {
        console.error(`[ttl] defence: raid #${d.raid.id} not settled: ${e}`)
      }
    })
  },

  finish(server, raid, result) {
    var c = this.conf()
    var f = this.find(server, raid.key, raid.n)
    var s = f.s
    var fought = !/^no fight|^lost track/.test(result)
    var held = fought && this.held(result)
    var name = s ? s.name : `settlement ${raid.n}`
    var infra = 0
    var now = Date.now()
    if (s && fought && raid.kind === 'raid') {
      s.raidAt = now
      s.rbuf = { v: held ? this.num(c.happiness_won, 5) : this.num(c.happiness_lost, -10), until: now + this.num(c.happiness_days, 7) * this.D }
      TtlSettle.log(s, held ? `Raiders beaten off (${raid.force})` : `Raided (${raid.force})`)
      TtlSettle.saveAll(server, f.all)
      if (!held) infra = this.damage(server, raid.key, raid.n, this.num(c.infra_damage_pct, 10), `raid #${raid.id}`)
    } else if (s && fought) {
      TtlSettle.log(s, `${raid.kind === 'challenge' ? 'Challengers' : 'Attackers'} ${held ? 'beaten' : 'won'} (${raid.force})`)
      TtlSettle.saveAll(server, f.all)
    }
    var v = this.load(server)
    v.hist.push({ id: raid.id, key: raid.key, n: raid.n, name: name, kind: raid.kind, force: raid.force, fight: raid.fight, result: result, held: held, infra: infra, t0: raid.t0, t: now, ev: raid.ev })
    this.save(server, v)
    var f0 = TtlBattle.force(raid.force) || { title: raid.force }
    var what = !fought ? `${f0.title}: no fight (${result})` : held ? `the garrison beat off ${f0.title}` : `${f0.title} broke through${infra ? `: ${infra} infrastructure lost` : ''}`
    console.info(`[ttl] defence: ${raid.kind} #${raid.id} at ${name} -> ${fought ? (held ? 'held' : 'lost') : 'no fight'} (${result})${infra ? `, infra -${infra}` : ''}`)
    if (fought) {
      try {
        TtlNations.tell(server, raid.key, `${name}: ${what}.`)
      } catch (e) {
        // no online member
      }
      try {
        if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, raid.key, 'raid', { place: name, what: what }, { urgent: !held, key: `raid:${raid.key}:${raid.n}` })
      } catch (e) {
        console.error(`[ttl] defence: ledger line failed: ${e}`)
      }
    }
    var self = this
    this.listeners.forEach(fn => {
      try {
        fn(server, raid, held, fought)
      } catch (e) {
        console.error(`[ttl] defence: a raid listener failed: ${e}`)
      }
    })
    return held
  },

  listen(fn) {
    if (typeof fn === 'function') this.listeners.push(fn)
  },

  // Infrastructure damage (a lost raid; SO-W2's fallen banner): pct % of the settlement's infra, floored, never below 0.
  // Nothing while the nation is Rebuilding. Returns the infra removed.
  damage(server, key, n, pct, why) {
    try {
      if (typeof TtlWar !== 'undefined' && TtlWar.rebuilding(server, key)) {
        console.info(`[ttl] defence: ${why}: no infra damage, ${TtlNations.nameOfKey(server, key)} is rebuilding`)
        return 0
      }
    } catch (e) {
      // no war ledger
    }
    var f = this.find(server, key, n)
    if (!f.s) return 0
    var loss = Math.floor(Number(f.s.infra || 0) * Number(pct) / 100)
    if (loss <= 0) return 0
    var slots0 = TtlSettle.slots(f.s)
    f.s.infra = Math.max(0, Number(f.s.infra || 0) - loss)
    var slots1 = TtlSettle.slots(f.s)
    TtlSettle.log(f.s, `War damage: infrastructure -${loss} (${why})${slots1 < slots0 ? `, ${slots0 - slots1} slot${slots0 - slots1 === 1 ? '' : 's'} lost` : ''}`)
    TtlSettle.saveAll(server, f.all)
    console.info(`[ttl] defence: ${f.s.name} loses ${loss} infra (${why}): now ${f.s.infra}, ${TtlSettle.tierOf(f.s)}, ${slots1} slots, ${this.idleCount(f.s)} idle`)
    try {
      TtlNations.value(server, key)
    } catch (e) {
      // value refreshed on the next nation tick
    }
    return loss
  },

  // A building above the slot count stands idle (the newest first) until infra is bought back.
  idle(s, b) {
    var slots = TtlSettle.slots(s)
    var list = s.buildings || []
    if (list.length <= slots) return false
    var i = list.indexOf(b)
    if (i < 0) list.forEach((x, j) => { if (i < 0 && Number(x.b) === Number(b.b)) i = j })
    return i >= slots
  },

  idleCount(s) {
    return Math.max(0, (s.buildings || []).length - TtlSettle.slots(s))
  },

  // settle.js +line: the safety part of happiness (a garrison, the last raid's buffer).
  happiness(server, key, s) {
    var out = 0
    try {
      if (this.guardsOf(server, key, s).length) out += this.num(this.conf().garrison_happiness, 5)
    } catch (e) {
      // no roster data
    }
    if (s.rbuf && Number(s.rbuf.until) > Date.now()) out += Number(s.rbuf.v || 0)
    return out
  },

  // ---- neutral sites (SO-W2's banners move them) ------------------------------------------------------------------------

  holder(server, siteId) {
    var h = this.load(server).sites[String(siteId)]
    return h && h.holder ? String(h.holder) : ''
  },

  setHolder(server, siteId, key, why) {
    var v = this.load(server)
    var before = v.sites[String(siteId)] ? v.sites[String(siteId)].holder : ''
    if (key) v.sites[String(siteId)] = { holder: String(key), since: Date.now(), by: String(why || '') }
    else delete v.sites[String(siteId)]
    this.save(server, v)
    var site = this.site(siteId) || { title: siteId }
    if (String(before || '') !== String(key || '')) {
      console.info(`[ttl] defence: ${site.title} ${key ? `is held by ${TtlNations.nameOfKey(server, key)}` : 'is free'} (${why || 'set'})`)
      if (key && typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', `${TtlNations.nameOfKey(server, key)} holds ${site.title}.`) } catch (e) { console.warn(`[ttl] defence: news failed: ${e}`) }
    }
  },

  sitesOf(server, key) {
    var v = this.load(server)
    return this.sites().filter(x => v.sites[String(x.id)] && String(v.sites[String(x.id)].holder) === String(key))
  },

  siteNear(dim, x, z) {
    if (String(dim || 'minecraft:overworld') !== 'minecraft:overworld') return null
    var out = null
    this.sites().forEach(st => {
      if (!out && Math.sqrt(Math.pow(Number(st.x) - x, 2) + Math.pow(Number(st.z) - z, 2)) <= Number(st.radius || 32)) out = st
    })
    return out
  },

  // The `defence` step of world_day: sites deliver into their holder's Warehouse; holders that are gone free their sites.
  daily(server) {
    var v = this.load(server)
    var nations = TtlNations.all(server)
    var self = this
    var changed = false
    Object.keys(v.sites).forEach(id => {
      var h = v.sites[id]
      if (!h || !nations[h.holder]) {
        delete v.sites[id]
        changed = true
        return
      }
      var st = self.site(id)
      if (!st) return
      var away = 1
      try {
        if (typeof TtlAway !== 'undefined') away = Number(TtlAway.factor(server, h.holder))
      } catch (e) {
        away = 1
      }
      if (!TtlWorkers.hasWarehouse(server, h.holder)) {
        console.info(`[ttl] defence: ${st.title} delivers nothing to ${nations[h.holder].name}: no Warehouse`)
        return
      }
      var got = []
      Object.keys(st.output || {}).forEach(item => {
        var want = Math.floor(Number(st.output[item]) * away)
        if (want <= 0) return
        var put = TtlWorkers.put(server, h.holder, item, want)
        if (put > 0) got.push(`${put} ${item}`)
      })
      if (got.length) console.info(`[ttl] defence: ${st.title} delivers ${got.join(', ')} to ${nations[h.holder].name}`)
    })
    // Open raids whose fight is gone (a wipe, a crash) are settled as "lost track".
    if (changed) this.save(server, v)
    this.poll(server)
  },

  lines(server, key) {
    var self = this
    var out = []
    var v = this.load(server)
    TtlSettle.of(server, key).forEach(s => {
      var gar = self.garrisonOf(server, key, s)
      var guards = self.guardsOf(server, key, s)
      var need = self.num((self.conf().guards || {})[TtlSettle.tierOf(s)], 1)
      var why = self.refusal(server, key, s, v, { anyone: true })
      out.push(`  ${s.name}: ${guards.length} of ${need} guards${gar ? ` (fighting garrison ${gar.n}, CP ${Math.round(gar.cp)})` : ''} · ground x${self.groundOf(s)} · raid weight ${self.weightOf(server, key, s)}${why ? ` · not raided now: ${why.replace(/^[a-z]+: /, '')}` : ''}`)
      if (self.idleCount(s)) out.push(`    ${self.idleCount(s)} building${self.idleCount(s) === 1 ? '' : 's'} idle: buy infrastructure back to reopen ${self.idleCount(s) === 1 ? 'it' : 'them'}`)
      var last = v.hist.filter(h => h.key === key && Number(h.n) === Number(s.n)).slice(-1)[0]
      if (last) out.push(`    last ${last.kind}: ${last.held ? 'held' : 'lost'} against ${(TtlBattle.force(last.force) || { title: last.force }).title}${last.infra ? ` (-${last.infra} infra)` : ''}, ${Math.max(0, Math.floor((Date.now() - Number(last.t)) / self.H))} h ago`)
    })
    this.sitesOf(server, key).forEach(st => out.push(`  holds ${st.title}: ${Object.keys(st.output || {}).map(i => `${st.output[i]} ${i}`).join(', ')} a day to the capital's Warehouse`))
    return out.length ? out : ['  no settlements']
  }
}

TtlWorkers.mult((server, key, s, b, job) => (TtlDefence.idle(s, b) ? 0 : 1))
// GD-T12b: the Notice's raid_weight (x1.0 / 1.1 / 1.25 / 1.5 from tier 2, the guild's stance +-0.1).
if (typeof TtlNotice !== 'undefined') TtlDefence.weight((server, key, s) => TtlNotice.rule(server, key, 'raid_weight') || 1)
TtlDay.step(23, 'defence', (server, day) => TtlDefence.daily(server))

// GD-T13c: the duty `garrison` (nations/duties.js registered an empty trigger until CL4).
TtlDuties.trigger('garrison', {
  open(server, key) {
    var need = TtlDefence.conf().guards || {}
    return TtlSettle.of(server, key).filter(s => TtlDefence.guardsOf(server, key, s).length < TtlDefence.num(need[TtlSettle.tierOf(s)], 1))
      .map(s => ({ ref: String(s.n), what: `${s.name}: ${TtlDefence.guardsOf(server, key, s).length} of ${TtlDefence.num(need[TtlSettle.tierOf(s)], 1)} guards` }))
  },
  done(server, key, row) {
    var s = TtlDefence.find(server, key, row.ref).s
    return !s || TtlDefence.guardsOf(server, key, s).length >= TtlDefence.num((TtlDefence.conf().guards || {})[TtlSettle.tierOf(s)], 1)
  }
})

// The director's raid (events.toml settle_raid): only nations with a member online who is not a test bot (GR5).
try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'settle_raid',
      canStart(server) {
        return TtlDefence.pick(server, {}) ? null : 'no settlement to raid'
      },
      start(server, ctx) {
        var c = TtlDefence.pick(server, {})
        if (!c) return false
        var r = TtlDefence.start(server, c.key, c.s.n, { kind: 'raid', check: true })
        if (!r.ok) {
          console.info(`[ttl] defence: the director's raid on ${c.s.name} did not start: ${r.why} (${r.text})`)
          return false
        }
        var names = []
        server.getPlayerList().getPlayers().forEach(m => {
          try {
            var n = TtlNations.of(server, m)
            if (n && String(n.key) === String(c.key)) names.push(String(m.username))
          } catch (e) {
            // not in a nation
          }
        })
        return { settlement: c.s.name, force: r.force.title, audience: names }
      }
    })
  }
} catch (e) {
  console.error(`[ttl] defence: director registration failed: ${e}`)
}

// The result poll starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlDefence.started = false
ServerEvents.tick(event => {
  if (TtlDefence.started) return
  TtlDefence.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlDefence.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlDefence.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(40, () => {
    if (!alive()) return
    try {
      TtlDefence.poll(server)
    } catch (e) {
      console.error(`[ttl] defence: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})

// Players (Life 2): /ttl settle defence                 guards, garrison, ground, raid weight, idle buildings, the last raid, sites held
//                   /ttl settle guard assign <id>       a member, at a Build Desk of the settlement: post a subordinate as a guard
//                   /ttl settle guard clear <id>        back to the retinue
// Ops: /ttl settle defence test <player> age <days> | raid [force <id>] [kind <k>] [horn <s>] [still] [auto] | cooldown off |
//        fakebuilding <type> | site <id> hold|free | bots on|off | wipe
//      /ttl settle defence expect <player> weight <x> | guards <n> | garrison <n> | ground <x> | tryguard <id> ok|<reason> |
//        tryraid ok|<reason> | lastraid held|lost|none | lastinfra <n> | open <n> | idle <n> | candidate yes|no | duty <n> |
//        site <id> <nation name|none> | why <reason|none>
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
      console.info(`[ttl] defence: command refused: ${e}`)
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
      console.info(`[ttl] defence: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])
  var first = (s, p) => {
    var n = TtlNations.require(s, p)
    var all = TtlSettle.readAll(s)
    var st = TtlSettle.rec(all, n.key).list[0]
    if (!st) throw 'no settlement'
    return { all: all, s: st, key: n.key, n: n }
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var k = a[1]
    if (k === 'bots') {
      var vb = TtlDefence.load(s)
      vb.bots = a[2] === 'on'
      TtlDefence.save(s, vb)
    } else if (k === 'wipe') {
      var n0 = TtlNations.of(s, p)
      var vw = TtlDefence.load(s)
      if (n0) {
        vw.open = vw.open.filter(r => r.key !== n0.key)
        vw.hist = vw.hist.filter(r => r.key !== n0.key)
        Object.keys(vw.sites).forEach(id => { if (vw.sites[id].holder === n0.key) delete vw.sites[id] })
      }
      vw.bots = false
      TtlDefence.save(s, vw)
    } else if (k === 'site') {
      var n1 = TtlNations.require(s, p)
      if (!TtlDefence.site(a[2])) throw `no war site ${a[2]}`
      TtlDefence.setHolder(s, a[2], a[3] === 'hold' ? n1.key : '', 'test')
    } else {
      var f = first(s, p)
      if (k === 'age') f.s.founded = Date.now() - Number(a[2]) * TtlDefence.D
      else if (k === 'cooldown') delete f.s.raidAt
      else if (k === 'fakebuilding') {
        f.s.sseq = Number(f.s.sseq || 0)
        var bn = (f.s.buildings || []).reduce((m, b) => Math.max(m, Number(b.b || 0)), 0) + 1
        f.s.buildings.push({ b: bn, type: String(a[2]), box: [0, 0, 0, 0, 0, 0], at: Date.now(), by: 'test' })
      } else if (k === 'raid') {
        var o = { kind: 'raid' }
        for (var i = 2; i < a.length; i++) {
          if (a[i] === 'force') o.force = a[++i]
          else if (a[i] === 'kind') o.kind = a[++i]
          else if (a[i] === 'horn') o.horn = Number(a[++i])
          else if (a[i] === 'still') o.still = true
          else if (a[i] === 'auto') o.auto = true
        }
        var r = TtlDefence.start(s, f.key, f.s.n, o)
        if (!r.ok) throw `raid refused: ${r.why} (${r.text})`
        say(ctx, `defence: raid #${r.id} (hybrid #${r.fight}) started in mode ${r.mode}`)
        return 1
      } else throw 'settle defence test <player> age <days> | raid [force <id>] [kind <k>] [horn <s>] [still] [auto] | cooldown off | fakebuilding <type> | site <id> hold|free | bots on|off | wipe'
      TtlSettle.saveAll(s, f.all)
    }
    say(ctx, `defence: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var got
    var k = a[1]
    if (k === 'tryguard') {
      try {
        TtlDefence.assign(s, p, a[2])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] defence: refused: ${e}`)
        got = reason(e)
      }
    } else if (k === 'site') {
      var h = TtlDefence.holder(s, a[2])
      got = h ? TtlNations.nameOfKey(s, h) : 'none'
    } else {
      var f = first(s, p)
      var v = TtlDefence.load(s)
      var last = v.hist.filter(r => r.key === f.key).slice(-1)[0]
      if (k === 'weight') got = String(TtlDefence.weightOf(s, f.key, f.s))
      else if (k === 'guards') got = String(TtlDefence.guardsOf(s, f.key, f.s).length)
      else if (k === 'garrison') {
        var g = TtlDefence.garrisonOf(s, f.key, f.s)
        got = String(g ? g.n : 0)
      } else if (k === 'ground') got = String(TtlDefence.groundOf(f.s))
      else if (k === 'tryraid') {
        var r = TtlDefence.start(s, f.key, f.s.n, { kind: 'raid', horn: 5, check: true, anyone: true })
        got = r.ok ? 'ok' : String(r.why)
      } else if (k === 'why') {
        var w = TtlDefence.refusal(s, f.key, f.s, v, {})
        got = w ? w.split(':')[0] : 'none'
      } else if (k === 'lastraid') got = !last ? 'none' : !/^no fight|^lost track/.test(last.result) ? (last.held ? 'held' : 'lost') : 'nofight'
      else if (k === 'lastkind') got = last ? String(last.kind) : 'none'
      else if (k === 'lastinfra') got = String(last ? last.infra : 0)
      else if (k === 'open') got = String(v.open.filter(r => r.key === f.key).length)
      else if (k === 'idle') got = String(TtlDefence.idleCount(f.s))
      else if (k === 'candidate') got = TtlDefence.candidates(s, {}).some(c => c.key === f.key && Number(c.s.n) === Number(f.s.n)) ? 'yes' : 'no'
      else if (k === 'duty') got = String(TtlDuties.triggers && TtlDuties.triggers.garrison ? TtlDuties.triggers.garrison.open(s, f.key).length : -1)
      else throw 'settle defence expect <player> weight|guards|garrison|ground <v> | tryguard <id> | tryraid | why | lastraid | lastkind | lastinfra | open | idle | candidate | duty <v> | site <id> <nation|none>'
    }
    if (got !== want) throw `defence ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `defence ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('settle')
    .then(Commands.literal('defence')
      .executes(own((ctx, p) => {
        var s = server(ctx)
        var n = TtlNations.require(s, p)
        p.tell(Text.gold(`Defence of ${n.rec.name}:`))
        TtlDefence.lines(s, n.key).forEach(l => p.tell(Text.of(l)))
        return 1
      }))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))
    .then(Commands.literal('guard')
      .then(Commands.literal('assign').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlDefence.assign(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
        p.tell(Text.green(`${r.x.tname} stands guard at ${r.s.name}.`))
        return 1
      }))))
      .then(Commands.literal('clear').then(Commands.argument('id', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var x = TtlDefence.clear(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'id')))
        p.tell(Text.gray(`${x.tname} leaves its guard post.`))
        return 1
      })))))))
})
