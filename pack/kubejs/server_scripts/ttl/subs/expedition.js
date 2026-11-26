// priority: 57
// Expeditions (SO-S2, world/build/GRAND_DESIGN.md §2.2, §2.6, §3.5, §3.7 X4/X5, §5.1; SOCIETY_RESEARCH S2,
// ECONOMY_POLITICS_DESIGN §5.10; data design/data/expedition.toml [limits] [[job]]). SUBORDINATES ACT FOR YOU.
// The board lists the [[job]] rows that can run now (an escort needs a caravan on the road, a trade run two road-linked
// markets). `/ttl exped send <job> <id,...>` dispatches: the subordinates are stowed (the sheet is frozen: X5), the supplies
// are charged (battle.toml [resolve] supply_per_unit_hour x units x hours, a sink; refused when they cannot be paid), they
// become `away` with the post `expedition:<job>` (an office holder may take a job of its own office and keeps the office)
// and a TtlDay timer of the job's hours (x subs.toml [pair] exped_time when a Goblin Rider pair goes) is started. ONE SET OF
// NUMBERS: a fight job (hunt, patrol, escort) is a TtlBattle plan against its [[force]] made at dispatch, its preview is
// the % shown, and the timer resolves that same plan (TtlBattle.fight: seeded draws, losses, downs, the fate table, xp);
// any other job (scout, trade_run, envoy, gather, request) is the check of §3.5 example 3 (battle/formula.js expedition:
// level against the job's lvl, +ex_office for the holder of the job's office, loyalty) rolled from the same seeded draws.
// When the timer finishes (whoever is online, or `ttl day timer finish <id>`): the subordinates come back to `rest`
// (stowed), a win or a passed check pays the job from a MARKET COFFER (never more than it holds, A7) into the owner's purse
// (TtlAway.purse, a faucet when claimed) with an `exped` ledger line; a failed check injures (the fate table: normal 24 h,
// a job marked dangerous may kill: 20%, "may die" in the preview). Survivors of a finished job get [limits] xp.
// Rules: one job per subordinate; [limits] open_nation open jobs per nation (+open_envoy with an Envoy in office,
// +open_general with a General; open_solo for a soul without a nation) (D10); the same job by the same subordinate within
// repeat_hours pays repeat_mult (X4, D9); a dangerous job is refused below dangerous_min_loyalty; the 10-minute post cooldown
// of §2.6 (subs.toml [orders] post_cooldown_minutes). Bosses are never jobs (X14: a boss force is refused by TtlBattle).
// Kind effects: envoy = reputation with its faction for the owner (TtlEnvoy.repTo: now, or at the next login) and the
// nation's envoy standing for Recognition (SO-P2, nations/recognition.js); scout = the camp's stock in the line; trade_run =
// pay = trade_rate x the haul contract's profit between its markets (market/caravan.js), P +1 at both; escort = a caravan on
// the road, x (1 + the pair's escort_bonus); request = GD-T13b standing orders (subs/standing.js), not on the board.
// Hooks (Wave 4b and later): TtlExped.kind(id, {fight, available(server, job), finish(server, job, res)}) adds a job kind
// (tribes, dojo, mandate patrols; available() may set extra.force, the force then fought: GD-T6); TtlExped.listen(fn(server,
// job, res)) hears every finished job. A job with rec.recalled (GD-T5 subs/link.js) comes back without a result or pay.
// API: board(server, player) · preview(server, player, jobId, ids) -> {ok, p, text} · dispatch(server, player, jobId, ids)
//      · dispatchFor(server, uuid, entries, job, opts) (standing orders) · finish(server, n) · open(server, key) · capOf(server,
//      key) · keyOf(server, uuid)
// Server persistentData `ttl.exped` (JSON {seq, jobs: {n: {n, key, owner, oname, job, kind, title, ids, names, fight, p,
//   plan, ctx, at, dur, tid, cost, mult, market, pay, extra}}, hist: {sid: {jobId: ms}}}); timers `exped.<owner>.<job>[.n]`
//   (kind `exped`) in ttl.day.timers.
const TtlExped = {
  KEY: 'ttl.exped',
  H: 3600000,
  kinds: {},
  listeners: [],

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.expedition) || {}
  },

  lim() {
    return this.conf().limits || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  jobs() {
    return this.conf().job || []
  },

  job(id) {
    var out = null
    this.jobs().forEach(j => { if (String(j.id) === String(id)) out = j })
    return out
  },

  kind(id, impl) {
    this.kinds[String(id)] = impl
  },

  listen(fn) {
    this.listeners.push(fn)
  },

  isFight(job) {
    var k = this.kinds[String(job.kind)]
    if (k && k.fight !== undefined) return !!k.fight
    return !!job.force
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] exped: state unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.jobs || typeof v.jobs !== 'object') v.jobs = {}
    if (!v.hist || typeof v.hist !== 'object') v.hist = {}
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  // The open-job key of a soul: its nation's key, or u:<uuid> for a soul without one.
  keyOf(server, uuid) {
    var k = typeof TtlAway !== 'undefined' ? TtlAway.nationOf(server, uuid) : null
    return k ? String(k) : `u:${uuid}`
  },

  open(server, key) {
    var v = this.read(server)
    return Object.keys(v.jobs).map(n => v.jobs[n]).filter(j => j.key === String(key))
  },

  // D10: open jobs a nation may have (+1 with an Envoy, +1 with a General); a solo soul open_solo.
  capOf(server, key) {
    var l = this.lim()
    if (String(key).indexOf('u:') === 0) return this.num(l.open_solo, 2)
    var n = this.num(l.open_nation, 3)
    if (typeof TtlOffice !== 'undefined') {
      try {
        var env = TtlOffice.holder(server, key, 'envoy')
        if (env && env.counts) n += this.num(l.open_envoy, 1)
        var gen = TtlOffice.holder(server, key, 'general')
        if (gen && gen.counts) n += this.num(l.open_general, 1)
      } catch (e) {
        console.warn(`[ttl] exped: office caps unread: ${e}`)
      }
    }
    return n
  },

  // ---- availability ---------------------------------------------------------------------------------------------------

  // '' when the job can run now, else why not. Fills job-specific targets into `extra`.
  available(server, job, extra) {
    extra = extra || {}
    var k = this.kinds[String(job.kind)]
    if (k && k.available) return String(k.available(server, job, extra) || '')
    if (job.kind === 'request') return 'only by standing order'
    if (job.kind === 'escort') {
      if (typeof TtlCaravan === 'undefined') return 'no caravans'
      var cv = TtlCaravan.onRoad(server)
      if (!cv.length) return 'no caravan is on the road'
      var c = cv[0]
      extra.caravan = c.id
      extra.market = c.to
      extra.place = `the ${TtlMarket.title(c.from)}-${TtlMarket.title(c.to)} caravan`
      return ''
    }
    if (job.kind === 'trade_run') {
      if (typeof TtlRoadCharter === 'undefined') return 'no road graph'
      var d = TtlRoadCharter.reach(server, `m:${job.from}`)
      if (d[`m:${job.to}`] === undefined) return `${TtlMarket.title(job.from)} and ${TtlMarket.title(job.to)} are not joined by road`
      extra.market = String(job.to)
      return ''
    }
    if (job.force && typeof TtlBattle !== 'undefined') {
      var f = TtlBattle.force(job.force)
      if (!f) return `no force ${job.force}`
      if (f.boss) return 'not fought by the numbers'
    }
    return ''
  },

  board(server, player) {
    var self = this
    return this.jobs().filter(j => j.kind !== 'request' && j.board !== false).map(j => {
      var why = self.available(server, j, {})
      return { job: j, why: why }
    })
  },

  // ---- the plan -------------------------------------------------------------------------------------------------------

  ctxOf(job) {
    return job.dangerous ? 'dangerous' : String(job.context || 'normal')
  },

  // Does this entry hold the office the job asks for (the Envoy on an envoy job: §3.5 example 3)?
  officeMatch(entry, job) {
    return !!job.office && String(entry.post || '') === `office:${job.office}`
  },

  // Why this entry cannot go on this job, or ''.
  unitRefusal(server, entry, job) {
    if (!entry) return 'No such subordinate on your roster.'
    var name = entry.tname || `#${entry.id}`
    if (entry.st === 'fallen') return `${name} has fallen.`
    if (entry.unsustained) return `${name} is unsustained: no name slot carries it.`
    if (entry.st === 'away') return `${name} is already away on a job.`
    if (entry.st === 'injured' && Number(entry.until) > Date.now()) return `${name} is still healing.`
    if (entry.pair && entry.pair.as === 'rider') return `${name} rides with its mount: send the mount.`
    var post = String(entry.post || 'retinue')
    // A subordinate on a standing order (post expedition:request) works only its order (GR3: one post).
    var free = ['retinue', 'rest', 'none', ''].indexOf(post) >= 0 || (post === 'expedition:request' ? job.kind === 'request' : post.indexOf('expedition:') === 0)
    if (!free && !this.officeMatch(entry, job)) return `${name} holds a post (${post}).`
    if (job.dangerous && Number(entry.loy) < this.num(this.lim().dangerous_min_loyalty, 25)) return `${name} refuses a dangerous job: its loyalty (${entry.loy}) is below ${this.num(this.lim().dangerous_min_loyalty, 25)}.`
    return ''
  },

  hoursOf(job, entries, extra) {
    var h = this.num(job.hours, 4)
    if (extra && extra.hours) h = Number(extra.hours)
    var mult = typeof TtlPair !== 'undefined' ? TtlPair.timeMult(entries) : 1
    return Math.round(h * mult * 100) / 100
  },

  // {ok, text, p, plan, ctx, hours, cost} for these entries of one owner (nothing is committed).
  plan(server, uuid, job, entries, extra) {
    var ctx = this.ctxOf(job)
    if (this.isFight(job) && job.kind !== 'request' && !job.dangerous) {
      var ff = TtlBattle.force((extra && extra.force) || job.force)
      if (ff && ff.context) ctx = String(ff.context)
    }
    var hours = this.hoursOf(job, entries, extra)
    var units = entries.length
    var res = TtlBattle.res()
    var cost = job.kind === 'request' ? 0 : Math.round(this.num(res.supply_per_unit_hour, 2) * units * this.num(job.hours, 4))
    if (this.isFight(job)) {
      var bp = TtlBattle.planFor(server, uuid, String((extra && extra.force) || job.force), { ids: entries.map(x => Number(x.id)), supply: 'paid', away: true }) // GD-T6: a kind may pick the force at dispatch
      if (!bp.ok) return { ok: false, text: bp.text }
      bp.ctx = ctx
      return { ok: true, fight: true, p: bp.p, plan: bp, ctx: ctx, hours: hours, cost: cost, text: this.previewText(bp.p, hours, cost, ctx, TtlBattle.downRange(bp)) }
    }
    var x = entries[0]
    var u = TtlSub.unitSheet(x)
    var p = TtlBattleFormula.expedition({ lvl: u.lvl, jobLvl: this.num(job.lvl, 1), office: this.officeMatch(x, job), loy: u.loy }, TtlSub.cfg())
    return { ok: true, fight: false, p: p, plan: null, ctx: ctx, hours: hours, cost: cost, text: this.previewText(p, hours, cost, ctx, null) }
  },

  previewText(p, hours, cost, ctx, downs) {
    var bronze = cost > 0 ? `${TtlEcon.text(cost)} supplies` : 'no supplies'
    return `${Math.round(Number(p) * 100)}% · ${hours} h · ${downs ? `${downs[0]} to ${downs[1]} down · ` : ''}${bronze} · ${ctx === 'dangerous' ? 'dangerous: may die' : ctx}`
  },

  // ---- dispatch -------------------------------------------------------------------------------------------------------

  entriesOf(server, uuid, ids) {
    var rec = TtlSub.record(server, uuid)
    return ids.map(id => TtlSub.entry(rec, id))
  },

  // The common checks of a dispatch: {job, entries, extra} or a thrown reason.
  check(server, uuid, jobId, ids) {
    var job = this.job(jobId)
    if (!job) throw `No job ${jobId} (/ttl exped board).`
    if (job.kind === 'request') throw 'Requests are worked by standing order (/ttl sub standing).'
    var extra = {}
    var why = this.available(server, job, extra)
    if (why) throw `${job.title}: ${why}.`
    if (!ids.length) throw 'Name the subordinates to send (/ttl sub list).'
    var max = this.isFight(job) ? this.num(this.lim().max_units, 6) : 1
    if (ids.length > max) throw this.isFight(job) ? `At most ${max} subordinates on one job.` : `${job.title} is a job for one subordinate.`
    var entries = this.entriesOf(server, uuid, ids)
    var self = this
    entries.forEach(x => {
      var w = self.unitRefusal(server, x, job)
      if (w) throw w
    })
    if (!TtlSub.fast(server)) {
      var cd = this.num(TtlSub.part('orders').post_cooldown_minutes, 10) * 60000
      entries.forEach(x => {
        if (x.postAt && Date.now() - Number(x.postAt) < cd && !self.officeMatch(x, job)) throw `${x.tname} only just changed its post: wait ${Math.ceil((cd - (Date.now() - Number(x.postAt))) / 60000)} min.`
      })
    }
    var key = this.keyOf(server, uuid)
    var cap = this.capOf(server, key)
    if (this.open(server, key).length >= cap) throw `${key.indexOf('u:') === 0 ? 'You have' : 'Your nation has'} ${cap} jobs on the road already.`
    return { job: job, entries: entries, extra: extra, key: key }
  },

  preview(server, player, jobId, ids) {
    var uuid = TtlSub.uid(player)
    var c = this.check(server, uuid, jobId, ids)
    var pl = this.plan(server, uuid, c.job, c.entries, c.extra)
    if (!pl.ok) throw pl.text
    return pl
  },

  dispatch(server, player, jobId, ids) {
    if (TtlLife.phase(player) !== 'life2') throw 'Only a soul in its second life sends subordinates out.'
    var uuid = TtlSub.uid(player)
    var c = this.check(server, uuid, jobId, ids)
    var self = this
    // They march out: the awake ones are stowed (their sheet frozen into the record, X5).
    c.entries.forEach(x => {
      if (x.st !== 'awake') return
      var r = TtlSub.stow(server, uuid, x.id, { force: true, why: 'sent on a job' })
      if (!r.ok) throw `${x.tname} cannot be called in (${TtlSub.why(r.why)}).`
    })
    var entries = this.entriesOf(server, uuid, ids)
    var pl = this.plan(server, uuid, c.job, entries, c.extra)
    if (!pl.ok) throw pl.text
    if (pl.cost > 0) {
      if (!TtlEcon.canPay(player, pl.cost)) throw `The supplies cost ${TtlEcon.text(pl.cost)}.`
      if (!TtlEcon.charge(server, player, pl.cost, 'exped:supplies')) throw `The supplies cost ${TtlEcon.text(pl.cost)}.`
    }
    var j = this.start(server, uuid, String(player.username), c.job, entries, pl, c.extra, c.key)
    player.tell(Text.gold(`${j.names} set out: ${c.job.title} (${pl.text}). Back in ${pl.hours} h.`))
    return j
  },

  // Standing orders (subs/standing.js): a job of kind `request` for one subordinate, no supplies, the row in `extra`.
  dispatchFor(server, uuid, oname, entry, job, extra) {
    var w = this.unitRefusal(server, entry, job)
    if (w) throw w
    var key = this.keyOf(server, uuid)
    if (this.open(server, key).length >= this.capOf(server, key)) throw 'the open jobs are full'
    var pl = extra.force ? this.plan(server, uuid, { id: job.id, kind: job.kind, force: extra.force, hours: extra.hours, dangerous: false }, [entry], extra)
      : this.plan(server, uuid, job, [entry], extra)
    if (!pl.ok) throw pl.text
    pl.cost = 0
    return this.start(server, uuid, oname, job, [entry], pl, extra, key)
  },

  start(server, uuid, oname, job, entries, pl, extra, key) {
    var v = this.read(server)
    var now = Date.now()
    var mult = 1
    var hold = this.num(this.lim().repeat_hours, 24) * this.H
    // X4: the same job by the same subordinate within repeat_hours (standing orders halve by their own rule, Q9).
    if (job.kind !== 'request') entries.forEach(x => {
      var h = v.hist[String(x.id)] || {}
      if (h[String(job.id)] && now - Number(h[String(job.id)]) < hold) mult = this.num(this.lim().repeat_mult, 0.5)
    })
    v.seq += 1
    var n = v.seq
    var tid = `exped.${oname}.${job.id}`
    var timers = TtlDay.timers(server)
    if (timers[tid]) tid = `${tid}.${n}`
    var dur = Math.round(pl.hours * this.H)
    var names = entries.map(x => (typeof TtlPair !== 'undefined' && x.pair && x.pair.as === 'mount' ? TtlPair.name(x) : x.tname)).join(', ')
    var rec = {
      n: n, key: String(key), owner: String(uuid), oname: String(oname), job: String(job.id), kind: String(job.kind), title: String(job.title || job.id),
      ids: entries.map(x => Number(x.id)), names: names, fight: !!pl.fight, p: pl.p, plan: pl.plan, ctx: pl.ctx, at: now, dur: dur, tid: tid,
      cost: pl.cost, mult: mult, market: String(extra.market || job.market || ''), extra: extra
    }
    v.jobs[String(n)] = rec
    this.write(server, v)
    var srec = TtlSub.record(server, uuid)
    var self = this
    rec.ids.forEach(id => {
      var x = TtlSub.entry(srec, id)
      if (!x) return
      x.st = 'away'
      if (!self.officeMatch(x, job)) {
        x.post = `expedition:${job.kind === 'request' ? 'request' : job.id}`
        x.postAt = now
      }
    })
    TtlSub.save(server, uuid, srec)
    TtlDay.timer(server, tid, now, dur, 'exped', { n: n })
    console.info(`[ttl] exped: ${oname} sent ${names} on ${job.id} (#${n}, p ${Math.round(pl.p * 1000) / 1000}, ${pl.hours} h, supplies ${pl.cost}${mult < 1 ? `, repeat x${mult}` : ''}), timer ${tid}`)
    return rec
  },

  // ---- the result -----------------------------------------------------------------------------------------------------

  draws(server, n, k) {
    var forced = TtlBattle.testDraws(server)
    return { d: forced || TtlBattle.draws(server, `exped:${n}`, k), forced: !!forced }
  },

  addXp(x, xp) {
    var cap = x.rite ? TtlSub.num(TtlSub.part('level').max, 10) : TtlSub.num(TtlSub.part('level').cap_without_rite, 5) // GD-T11: the rite lifts the cap
    x.xp = Number(x.xp || 0) + Number(xp)
    while (x.lvl < cap && x.xp >= TtlBattle.xpNext(x.lvl)) {
      x.xp -= TtlBattle.xpNext(x.lvl)
      x.lvl++
      console.info(`[ttl] exped: #${x.id} ${x.tname} reached level ${x.lvl}`)
    }
  },

  // The job's pay (bronze, before the coffer): the row's pay, a trade run's share of the haul profit, an escort's caravan
  // pay with the pair bonus; x the repeat multiplier.
  payOf(server, job, rec, entries) {
    var bronze = job.pay ? TtlEcon.amount(job.pay) : 0
    if (job.kind === 'trade_run' && typeof TtlCaravan !== 'undefined') {
      try {
        bronze = Math.round(this.num(this.conf().trade_rate, 0.5) * TtlCaravan.haulQuote(server, job.from, job.to).profit)
      } catch (e) {
        console.warn(`[ttl] exped: trade run quote failed, the row's pay stands: ${e}`)
      }
    }
    if (job.kind === 'escort' && typeof TtlPair !== 'undefined') bronze = Math.round(bronze * (1 + TtlPair.escortBonus(entries)))
    if (rec.extra && rec.extra.pay !== undefined) bronze = Number(rec.extra.pay)
    return Math.floor(bronze * Number(rec.mult || 1))
  },

  // The timer `exped` handler.
  finish(server, n) {
    var v = this.read(server)
    var rec = v.jobs[String(n)]
    if (!rec) {
      console.warn(`[ttl] exped: job #${n} is not open`)
      return null
    }
    delete v.jobs[String(n)]
    var now = Date.now()
    rec.ids.forEach(id => {
      v.hist[String(id)] = v.hist[String(id)] || {}
      v.hist[String(id)][String(rec.job)] = now
    })
    this.write(server, v)
    var job = this.job(rec.job) || { id: rec.job, kind: rec.kind, title: rec.title }
    var uuid = rec.owner
    // Back to rest, stowed (an office holder keeps its office).
    var srec = TtlSub.record(server, uuid)
    var entries = []
    rec.ids.forEach(id => {
      var x = TtlSub.entry(srec, id)
      if (!x) return
      if (x.st === 'away') x.st = x.nbt || x.fake ? 'stowed' : 'fallen'
      if (String(x.post || '').indexOf('expedition:') === 0) x.post = rec.kind === 'request' ? 'expedition:request' : 'rest' // a standing order keeps its post
      entries.push(x)
    })
    TtlSub.save(server, uuid, srec)
    var res = { ok: false, win: false, paid: 0, what: '', battle: 0, downs: 0, fallen: 0 }
    try {
      if (rec.recalled) res.what = 'was recalled: no reward' // GD-T5 (subs/link.js): back early, nothing resolved
      else if (rec.fight && rec.plan) this.resolveFight(server, rec, job, res)
      else this.resolveCheck(server, rec, job, res)
    } catch (e) {
      console.error(`[ttl] exped: resolving #${n} failed: ${e}`)
      res.what = 'came back without word'
    }
    if (res.ok) {
      var k = this.kinds[String(rec.kind)]
      try {
        if (k && k.finish) k.finish(server, rec, res)
        else this.effects(server, rec, job, res)
      } catch (e) {
        console.error(`[ttl] exped: the effects of #${n} failed: ${e}`)
      }
      var bronze = this.payOf(server, job, rec, entries)
      if (bronze > 0 && rec.market && typeof TtlMarket !== 'undefined') {
        res.paid = TtlMarket.cofferPay(server, rec.market, bronze)
        if (res.paid > 0) TtlAway.purse(server, uuid, res.paid, rec.kind === 'request' ? `req:${(rec.extra || {}).src || 'request'}` : `exped:${rec.kind}`)
        if (res.paid < bronze) res.what += res.paid > 0 ? ` (the ${TtlMarket.title(rec.market)} coffer paid only ${TtlEcon.text(res.paid)})` : ` (the ${TtlMarket.title(rec.market)} coffer is empty)`
      }
      // The finished job's xp and the count, for those still standing.
      var xp = this.num(this.lim().xp, 8)
      var s2 = TtlSub.record(server, uuid)
      var self = this
      rec.ids.forEach(id => {
        var x = TtlSub.entry(s2, id)
        if (!x || x.st === 'fallen' || x.st === 'injured') return
        x.stats = x.stats || {}
        x.stats.jobs = Number(x.stats.jobs || 0) + 1
        self.addXp(x, xp)
      })
      TtlSub.save(server, uuid, s2)
    }
    var key = rec.kind === 'request' ? `req:${(rec.extra || {}).src || 'request'}` : `exped:${rec.job}`
    try {
      TtlAway.note(server, uuid, 'exped', { name: rec.names, place: rec.extra && rec.extra.place ? rec.extra.place : rec.title, what: res.what }, { coins: res.paid, key: key })
    } catch (e) {
      console.error(`[ttl] exped: ledger line failed: ${e}`)
    }
    this.listeners.forEach(fn => {
      try {
        fn(server, rec, res)
      } catch (e) {
        console.error(`[ttl] exped: a listener failed on #${n}: ${e}`)
      }
    })
    console.info(`[ttl] exped: #${n} ${rec.job} of ${rec.oname} finished: ${res.ok ? 'done' : 'failed'}, ${res.paid} bronze${rec.mult < 1 ? ` (repeat x${rec.mult})` : ''}: ${res.what}`)
    return res
  },

  resolveFight(server, rec, job, res) {
    var r = TtlBattle.fight(server, rec.owner, rec.plan, { name: rec.oname, why: `expedition ${rec.job}` })
    res.battle = r.id
    res.win = !!r.out.win
    res.ok = res.win
    res.downs = r.out.units.filter(u => u.down).length
    res.fallen = r.out.units.filter(u => u.down && u.fate && u.fate.fallen).length
    res.what = `${res.win ? 'won' : 'lost'} against ${rec.plan.title} (${Math.round(rec.p * 100)}%)${res.downs ? `, ${res.downs} down` : ''}${res.fallen ? `, ${res.fallen} fallen` : ''}`
  },

  resolveCheck(server, rec, job, res) {
    var dr = this.draws(server, rec.n, 3)
    var u1 = Number(dr.d[0])
    res.ok = u1 < Number(rec.p)
    console.info(`[ttl] exped: #${rec.n} check p ${Math.round(rec.p * 1000) / 1000}, draw ${Math.round(u1 * 1000) / 1000}${dr.forced ? ' (test)' : ''} -> ${res.ok ? 'passed' : 'failed'}`)
    if (res.ok) {
      res.what = 'done'
      return
    }
    // A failed job: injured by the fate table (a dangerous one may kill).
    var fc = ((TtlData.battle || {}).fate || {})[rec.ctx] || { fallen: 0, hours: 24 }
    var self = this
    rec.ids.forEach(id => {
      var fate = { fallen: Number(fc.fallen || 0) > 0 && Number(dr.d[1]) < Number(fc.fallen), hours: Number(fc.hours || 24), ctx: rec.ctx }
      TtlSub.afterDown(server, rec.owner, id, fate, `expedition ${rec.job}`, 0)
      if (fate.fallen) res.fallen++
      else res.downs++
    })
    res.what = res.fallen ? 'failed and did not come back' : `failed: injured ${Number(fc.hours || 24)} h`
  },

  // The built-in kinds' effects on success.
  effects(server, rec, job, res) {
    if (rec.kind === 'envoy' && job.faction) {
      var n = this.num(job.rep, 2)
      if (typeof TtlEnvoy !== 'undefined') TtlEnvoy.repTo(server, rec.owner, String(job.faction), n, `envoy expedition ${job.id}`)
      if (typeof TtlRecognition !== 'undefined' && rec.key.indexOf('u:') !== 0) TtlRecognition.envoyStanding(server, rec.key, String(job.faction), 'expedition')
      res.what = `was received (+${n} ${job.faction})`
    } else if (rec.kind === 'scout' && job.target) {
      var f = TtlBattle.force(job.target)
      var st = f ? TtlBattle.stockOf(server, f) : null
      res.what = st ? `${f.title}: ${st.stock} of ${st.full}${st.routed ? ', routed' : ''}` : 'found nothing'
    } else if (rec.kind === 'trade_run') {
      ;[job.from, job.to].forEach(m => {
        try {
          var stp = TtlMarket.read(server)
          TtlMarket.setP(server, m, TtlMarket.pOf(stp, TtlMarket.market(m)) + this.num(this.conf().trade_p, 1), 'exped:trade_run')
        } catch (e) {
          console.error(`[ttl] exped: trade run prosperity failed: ${e}`)
        }
      })
      res.what = 'delivered the goods'
    } else if (rec.kind === 'request' && typeof TtlStanding !== 'undefined') {
      TtlStanding.done(server, rec, res)
    } else if (!res.what || res.what === 'done') res.what = rec.kind === 'gather' ? 'came back laden' : 'done'
  },

  // ---- read-outs ------------------------------------------------------------------------------------------------------

  statusLines(server, player) {
    var uuid = TtlSub.uid(player)
    var key = this.keyOf(server, uuid)
    var open = this.open(server, key)
    var out = [`Expeditions: ${open.length} of ${this.capOf(server, key)} on the road`]
    open.forEach(j => {
      var left = Math.max(0, Math.ceil((j.at + j.dur - Date.now()) / 60000))
      out.push(`#${j.n} ${j.names} · ${j.title} · ${Math.round(j.p * 100)}% · back in ${left >= 60 ? `${Math.floor(left / 60)} h ${left % 60} min` : `${left} min`}${j.owner === uuid ? '' : ` (${j.oname})`}`)
    })
    return out
  },

  boardLines(server, player) {
    var out = ['Expedition board (/ttl exped preview <job> <id> · /ttl exped send <job> <id,...>):']
    this.board(server, player).forEach(b => {
      var j = b.job
      var pay = j.kind === 'trade_run' ? 'a share of the haul' : j.pay ? TtlEcon.text(TtlEcon.amount(j.pay)) : j.kind === 'envoy' ? `+${j.rep || 2} ${j.faction}` : 'word'
      out.push(`${j.id}: ${j.title} · ${j.kind} · ${j.hours} h · ${pay}${j.dangerous ? ' · dangerous' : ''}${b.why ? ` · closed: ${b.why}` : ''}`)
    })
    return out
  },

  // The board as a chest screen for one subordinate (the roster card's "Send on a job").
  menu(server, player, sid) {
    var uuid = TtlSub.uid(player)
    var x = TtlSub.entry(TtlSub.record(server, uuid), sid)
    if (!x) throw 'No such subordinate.'
    var items = [{ slot: 4, item: 'minecraft:map', name: `Send ${x.tname} on a job`, color: '#FDC300', lore: [`CP ${TtlSub.cpOf(x)} · level ${x.lvl} · loyalty ${x.loy}`] }]
    var slot = 9
    var self = this
    this.board(server, player).forEach(b => {
      if (slot > 44) return
      var j = b.job
      var lore = [`${j.kind} · ${j.hours} h${j.dangerous ? ' · dangerous' : ''}`]
      var cmd = null
      if (b.why) lore.push(`Closed: ${b.why}`)
      else {
        try {
          lore.push(self.preview(server, player, j.id, [Number(sid)]).text)
          cmd = `ttl exped send ${j.id} ${sid}`
        } catch (e) {
          lore.push(String(e))
        }
      }
      var it = { slot: slot++, item: self.icon(j.kind), name: String(j.title), color: cmd ? '#FFFFFF' : '#777777', lore: lore }
      if (cmd) it.command = cmd
      items.push(it)
    })
    items.push({ slot: 49, item: 'minecraft:arrow', name: 'Back', color: '#FFFFFF', lore: [], command: `ttl sub card ${sid}` })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Expedition board', rows: 6, items: items })}`)
    return 1
  },

  icon(kind) {
    var t = { scout: 'minecraft:spyglass', hunt: 'minecraft:bow', trade_run: 'minecraft:chest', envoy: 'minecraft:writable_book', escort: 'minecraft:shield', gather: 'minecraft:wheat', patrol: 'minecraft:iron_sword' }
    return t[String(kind)] || 'minecraft:compass'
  }
}

TtlDay.onTimer('exped', (server, t) => TtlExped.finish(server, Number((t.p || {}).n)))

// Players: /ttl exped                          your jobs on the road (status) · board · preview <job> <id,...> · send <job> <id,...>
//          /ttl exped menu <id>               the board as a screen for one subordinate
// Ops:     /ttl exped test <player> finish <last|n> · hist clear · reset (the soul's open jobs and history go; its away
//                       subordinates come back) · draw <u1> [u2]
//          /ttl exped expect <player> open <n> | preview <job> <ids> <pct> | trysend <job> <ids> <ok|refused> | timer <job> yes|no
//                       | last p <pct> | last hours <h> | ledger <key> <n> | hist <job> <id> yes|no
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] exped: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      if (TtlLife.phase(p) !== 'life2') throw 'Only a soul in its second life sends subordinates out.'
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] exped: ${p.username} refused: ${e}`)
      return 0
    }
  }
  // "3", "3,4", "first", "@2": roster ids of the soul.
  var idsOf = (s, p, text) => {
    var list = TtlSub.list(s, TtlSub.uid(p))
    return String(text).split(',').filter(t => t).map(t => {
      if (t === 'first') return list.length ? Number(list[0].id) : 0
      if (t === 'last') return list.length ? Number(list[list.length - 1].id) : 0
      if (t.indexOf('@') === 0) return list.length >= Number(t.substring(1)) ? Number(list[Number(t.substring(1)) - 1].id) : 0
      return Number(t)
    })
  }

  var test = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var uuid = TtlSub.uid(p)
    var v = TtlExped.read(s)
    var mine = Object.keys(v.jobs).map(n => v.jobs[n]).filter(j => j.owner === uuid)
    if (a[0] === 'finish') {
      var j = a[1] === 'last' ? mine[mine.length - 1] : v.jobs[String(a[1])]
      if (!j) throw `${p.username} has no open job ${a[1]}`
      if (!TtlDay.finish(s, j.tid, 'test')) TtlExped.finish(s, j.n)
    } else if (a[0] === 'hist') {
      TtlSub.list(s, uuid).forEach(x => delete v.hist[String(x.id)])
      TtlExped.write(s, v)
    } else if (a[0] === 'reset') {
      mine.forEach(j => {
        TtlDay.cancel(s, j.tid)
        delete v.jobs[String(j.n)]
      })
      TtlSub.list(s, uuid).forEach(x => delete v.hist[String(x.id)])
      TtlExped.write(s, v)
      var rec = TtlSub.record(s, uuid)
      rec.list.forEach(x => {
        if (x.st === 'away') x.st = x.nbt || x.fake ? 'stowed' : 'fallen'
        if (String(x.post || '').indexOf('expedition:') === 0) x.post = 'retinue'
      })
      TtlSub.save(s, uuid, rec)
    } else throw 'exped test <player> finish <last|n> | hist clear | reset'
    say(ctx, `exped ${p.username}: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var a = words(ctx)
    var uuid = TtlSub.uid(p)
    var want = a[a.length - 1]
    var got
    var ok = null
    var v = TtlExped.read(s)
    var mine = Object.keys(v.jobs).map(n => v.jobs[n]).filter(j => j.owner === uuid)
    if (a[0] === 'open') got = String(mine.length)
    else if (a[0] === 'preview') {
      try {
        got = String(Math.round(TtlExped.preview(s, p, a[1], idsOf(s, p, a[2])).p * 100))
      } catch (e) {
        got = 'refused'
        console.info(`[ttl] exped: preview refused: ${e}`)
      }
    } else if (a[0] === 'trysend') {
      try {
        TtlExped.dispatch(s, p, a[1], idsOf(s, p, a[2]))
        got = 'ok'
      } catch (e) {
        got = 'refused'
        console.info(`[ttl] exped: dispatch refused: ${e}`)
      }
    } else if (a[0] === 'timer') {
      var t = TtlDay.timers(s)
      got = Object.keys(t).some(id => t[id].k === 'exped' && id.indexOf(`exped.${p.username}.${a[1]}`) === 0) ? 'yes' : 'no'
    } else if (a[0] === 'last' && (a[1] === 'p' || a[1] === 'hours')) {
      var lj = mine[mine.length - 1]
      if (!lj) throw `${p.username} has no open job`
      got = a[1] === 'p' ? String(Math.round(lj.p * 100)) : String(Math.round(lj.dur / 36000) / 100)
    } else if (a[0] === 'ledger') {
      var r = TtlAway.load(s)[uuid] || { lines: [] }
      got = String((r.lines || []).filter(l => l.k === 'exped' && l.key === a[1]).reduce((sum, l) => sum + (l.x || 1), 0))
    } else if (a[0] === 'hist') {
      var ids = idsOf(s, p, a[2])
      got = ids.some(id => (v.hist[String(id)] || {})[a[1]]) ? 'yes' : 'no'
    } else throw 'exped expect <player> open <n> | preview <job> <ids> <pct|refused> | trysend <job> <ids> <ok|refused> | timer <job> yes|no | last p <pct> | last hours <h> | ledger <key> <n> | hist <job> <ids> yes|no'
    if (ok === null) ok = got === want
    if (!ok) throw `exped ${p.username}: expected ${a.join(' ')}, got ${got}`
    say(ctx, `exped ${p.username}: ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('exped')
    .executes(own((ctx, p) => {
      TtlExped.statusLines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('status').executes(own((ctx, p) => {
      TtlExped.statusLines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('board').executes(own((ctx, p) => {
      TtlExped.boardLines(server(ctx), p).forEach(l => p.tell(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('menu').then(Commands.argument('id', Arguments.INTEGER.create(event)).executes(own((ctx, p) => TtlExped.menu(server(ctx), p, Arguments.INTEGER.getResult(ctx, 'id'))))))
    .then(Commands.literal('preview').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      var pl = TtlExped.preview(server(ctx), p, w[0], idsOf(server(ctx), p, w[1] || ''))
      p.tell(Text.aqua(`${(TtlExped.job(w[0]) || {}).title || w[0]}: ${pl.text}`))
      return 1
    }))))
    .then(Commands.literal('send').then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(own((ctx, p) => {
      var w = words(ctx)
      TtlExped.dispatch(server(ctx), p, w[0], idsOf(server(ctx), p, w[1] || ''))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test)))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
