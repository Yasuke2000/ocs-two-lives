// priority: 49
// The watchers act (GD-T12b, world/build/GRAND_DESIGN.md §4b.1 "Envoys", "Ways down", "Never griefy"; data
// design/data/notice.toml [events] [[envoy]] [challenge] [survey] [desk] [council] [levers] [tribute], [[pact]] in
// notice/pacts.js; commands in notice/commands.js). GD-T12a (notice/notice.js) scores a nation and sets its tier and the
// watchers' stances; this file makes the watchers ACT on the `wave = 6` rule rows.
//   Reactions  ENVOYS (director event `notice_envoy`, every [events] hours: a nation with a member online who is no test bot,
//              tier 2+, due by the `envoys` rule: one per 14 days at tier 2, per 7 at 3, two per 7 at 4-5) and CHALLENGERS
//              (`notice_challenge`: the `challenge` rule's parties a week, counting GD-T7b's weekly rogue party). Each one is an
//              event in TtlNotice's queue r.ev (GD-T12a): NG3 lets one OPEN per 3 days and two a week (cooldown_days,
//              week_max), the rest wait `queued` and expire after queue_days; the notice_events step and the poll open the
//              oldest queued one as soon as the limits allow. NG2: tiers 0-1 and nations under grace_days get none
//              ("beneath notice").
//   Envoys     [[envoy]] rows: observer (dwargon), clerk (guild), pact (any warm watcher, notice/pacts.js), tribute (cold west,
//              never below the [tribute] floor nor in an upkeep debuff, NG4), examiner (church), fealty (lords). An open envoy
//              is a real Easy NPC (npcs.toml kind notice_envoy_<watcher>, tags ttl.npc, ttl.notice.envoy, ttl.notice.e.<id>) at
//              the capital's Town Hall for stay_days while any member is online; its choice waits answer_days in
//              `/ttl notice envoy` (the menu; also a right-click on the envoy) and `/ttl notice answer <choice>` (the owner).
//              Unanswered: `ignore` applies when a member who is no test bot was seen meanwhile, else it lapses at no cost (GR5).
//              Every button names its result (NG7). Effects (data): heat (± through TtlNoticeEvents.cool), shift (a watcher's
//              stance ± for shift_days, TtlNotice.shiftStance), meals (the capital's Granary), gold (the treasury, a sink),
//              mission (SO-M1: TtlEnvoy.mission), file_days (the Might number joins the guild file: intel/intel.js), survey_extra,
//              pact, tribute (a weekly coffer transfer into pay_into for `weeks`), counter (the Envoy office's check, §3.5
//              example 3), tariff / church_tariff (steps for tariff_days: market/politics.js stepFns), force (a CL4 fight within
//              force_days: falmuth_patrol as a raid, temple_sortie and majin_envoy as challenges; Easy NPC forces and
//              `nolive` rows go by the numbers), win / lose (after the force), renown, rep, loyalty, title.
//   Forces     queued in r.ev (kind `force`); the poll starts one through TtlDefence.start once its rules allow (a member who
//              is no test bot online, a garrison, CL4's grace and cooldown for raids, NG1); not started within force_days: it
//              lapses. TtlDefence.listen settles win / lose.
//   Levers     `/ttl notice credit` (Youm, ep. 17): within credit_hours of a calamity_kill, credit_cost from the treasury (a
//              sink): that event's heat halved, once. A feast while an envoy waits (events/feast.js +line, the envoy is a guest):
//              heat feast_heat, that watcher +1 step for feast_shift_days, once per feast_every_days per watcher; it also HOSTS a
//              waiting examiner. Ten guild requests by members in a week (quests/requests.js +line): guild +1 step.
//   Rules      raid_weight (settle/defence.js +line), survey_jobs (rolled weekly here; `/ttl req board survey`, a request for
//              souls of OTHER nations at a point 48-96 blocks outside every claim, NG8; the nation hears "adventurers were seen
//              at your border"), guild_desk (`/ttl notice desk open|post`: one guild board in a settlement, public duties for
//              other souls, escrowed from the treasury plus a desk fee, a sink; `/ttl req board desk`), sanction / summons /
//              the hearing (arena/council.js through TtlCouncil.listen and table), examiner's double dark heat (TtlNotice.heatFns).
//              hero_eye (tier 5, a cold Church, milestone first_true_hero): the envoy `champion` demands a champion duel,
//              fought by the capital's garrison through CL4 like the fealty duel (force church_champion); won: heat -10 and the
//              Church +1 step for 30 days; lost or refused: the Church's tariff doubled for 14 days (backlog 12/2026).
// API: TtlNoticeEvents.offer(server, key, kind, opts) · open(server, key, id) · answer(server, player, choice, ref) ·
//      envoyRefusal(server, key, def) · candidates(server, key) · cool(server, key, n, why) · credit(server, player) ·
//      feast(server, key) · guests(server, key) · queueForce(server, key, spec) · daily(server) · poll(server) · lines(server, key)
// Storage: TtlNotice's record (server `ttl.notice`): ev [{id, w, kind, at, due, state (queued|open|done|lapsed|expired), env (1 =
//   an envoy), op (ms opened), until (answer deadline), stay (the NPC stays until), seen, per, weeks, choice, src, force, fk,
//   parent, win, lose, raid, by}], tribute {per, weeks, paid, next, ev, into}, file (ms: guild file with the Might number),
//   svx (ms: +1 survey job a week), tsteps [{m: markets|'church', d, until}], fl {watcher: ms of the last feast lever}, gq {week,
//   n, done}, sv {week, list: [{rid, x, z, dim, state, by, name}]}, desk {n, posts: [{rid, duty, what, bounty, fee, day, state,
//   by, name}]}, hear (month of the last hearing), chalWk {week, n} (challenge renown); server `ttl.notice.loop` (poll stamp),
//   `ttl.notice.hold` (test hook: the poll waits). Player `ttl.notice.survey` (JSON {rid, key, x, z, dim, at}).
const TtlNoticeEvents = {
  LOOP: 'ttl.notice.loop',
  HOLD: 'ttl.notice.hold',
  PSV: 'ttl.notice.survey',
  TAG: 'ttl.notice.envoy',
  D: 86400000,
  H: 3600000,
  lastClick: {},

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.notice) || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  envoys() {
    return this.conf().envoy || []
  },

  envoyDef(id) {
    var out = null
    this.envoys().forEach(e => { if (String(e.id) === String(id)) out = e })
    return out
  },

  nations(server) {
    return TtlNations.all(server)
  },

  name(server, key) {
    return TtlNotice.nameOf(server, key)
  },

  wTitle(w) {
    return (TtlNotice.watcher(w) || { title: String(w) }).title
  },

  // ---- the record --------------------------------------------------------------------------------------------------------

  edit(server, key, fn) {
    var all = TtlNotice.read(server)
    var r = TtlNotice.rec(all, key)
    var out = fn(r, all)
    TtlNotice.recompute(server, key, r)
    TtlNotice.save(server, all)
    return out
  },

  evOf(r, id) {
    var out = null
    ;(r.ev || []).forEach(e => { if (String(e.id) === String(id)) out = e })
    return out
  },

  find(server, key, id) {
    return this.evOf(TtlNotice.view(server, key), id)
  },

  patch(server, key, id, p) {
    return this.edit(server, key, r => {
      var e = this.evOf(r, id)
      if (e) Object.keys(p).forEach(k => { e[k] = p[k] })
      return e
    })
  },

  newId(key) {
    this.seq = (this.seq || 0) + 1
    return `${String(key).replace(/[^A-Za-z0-9]/g, '').substring(0, 8)}-${Date.now()}-${this.seq}`
  },

  // A heat change that is not a [[heat]] kind (an answer, a lever): r.h +n, clamped; the score moves now.
  cool(server, key, n, why) {
    n = Math.round(Number(n) || 0)
    if (!n || !key || !this.nations(server)[String(key)]) return 0
    var max = TtlNotice.num(TtlNotice.part('score').heat_max, 30)
    return this.edit(server, key, r => {
      var before = r.h
      r.h = Math.max(0, Math.min(max, r.h + n))
      r.heat.push({ t: Date.now(), k: String(why || 'answer'), n: r.h - before, dark: 0 })
      r.heat = r.heat.slice(-TtlNotice.num(TtlNotice.part('limits').history, 20))
      console.info(`[ttl] notice: ${this.name(server, key)} heat ${r.h - before >= 0 ? '+' : ''}${r.h - before} (${why}): heat ${r.h}`)
      return r.h - before
    })
  },

  // ---- NG3: one reaction per cooldown_days, week_max a week ------------------------------------------------------------

  isReaction(e) {
    return !!e && e.kind !== 'force' && !!e.op
  },

  reactInfo(r) {
    var now = Date.now()
    var last = 0
    var week = 0
    ;(r.ev || []).forEach(e => {
      if (!this.isReaction(e)) return
      last = Math.max(last, Number(e.op))
      if (now - Number(e.op) < 7 * this.D) week++
    })
    return { last: last, week: week }
  },

  limitWhy(r) {
    var lim = TtlNotice.part('limits')
    var info = this.reactInfo(r)
    var cd = this.num(lim.cooldown_days, 3) * this.D
    if (info.last && Date.now() - info.last < cd) return `cooldown: a reaction came less than ${this.num(lim.cooldown_days, 3)} days ago`
    if (info.week >= this.num(lim.week_max, 2)) return `week: ${this.num(lim.week_max, 2)} reactions this week already`
    return ''
  },

  // NG2: tiers 0-1 and young nations.
  beneath(server, key) {
    var r = TtlNotice.view(server, key)
    var t = Number(r.tier || 0)
    if (t < 2) return `beneath notice: ${this.name(server, key)} is ${TtlNotice.tierName(t)} (tier ${t}); watchers act from tier 2`
    if (TtlNotice.ageDays(server, key, r) < TtlNotice.num(TtlNotice.part('tiers').grace_days, 14)) return `beneath notice: ${this.name(server, key)} is younger than ${TtlNotice.num(TtlNotice.part('tiers').grace_days, 14)} days`
    return ''
  },

  // ---- envoys ------------------------------------------------------------------------------------------------------------

  treasury(server, key) {
    var rec = this.nations(server)[String(key)]
    return rec ? Number(rec.treasury || 0) : 0
  },

  debuffed(server, key) {
    var rec = this.nations(server)[String(key)]
    return !!rec && Number(rec.debuff || 0) > 0
  },

  // The tribute a week: min(treasury_pct of the treasury, gold_per_tier x tier), never below the floor (NG4). 0 = none.
  tributeAmount(server, key) {
    var tb = this.part('tribute')
    var tre = this.treasury(server, key)
    var floor = TtlEcon.amount(tb.floor || { gold: 2 })
    var per = Math.min(Math.floor(tre * this.num(tb.treasury_pct, 0.05)), TtlEcon.amount({ gold: this.num(tb.gold_per_tier, 5) }) * TtlNotice.tier(server, key))
    per = Math.min(per, Math.max(0, tre - floor))
    return Math.max(0, per)
  },

  tributeActive(r) {
    return !!(r.tribute && Number(r.tribute.paid || 0) < Number(r.tribute.weeks || 0))
  },

  // The watcher whose pact a `pact` envoy would offer ('' = none can).
  pactWatcher(server, key) {
    var out = ''
    TtlNotice.WATCHERS.forEach(w => { if (!out && typeof TtlPacts !== 'undefined' && !TtlPacts.can(server, key, w)) out = w })
    return out
  },

  // Why an envoy of this row may not come now ('' = it may). opts.nolimit: ignore its every_days (ops).
  envoyRefusal(server, key, def, opts) {
    opts = opts || {}
    if (!def) return 'none: no such envoy'
    var r = TtlNotice.view(server, key)
    var tier = Number(r.tier || 0)
    var why = this.beneath(server, key)
    if (why) return why
    if (tier < this.num(def.tier, 2)) return `tier: the ${def.id} envoy comes from tier ${def.tier}`
    var w = String(def.watcher)
    if (w === 'warm') {
      w = this.pactWatcher(server, key)
      if (!w) return 'pact: no warm watcher may offer a court pact now'
    } else {
      var st = TtlNotice.stanceName(TtlNotice.stance(server, key, w))
      if (def.stances && def.stances.map(String).indexOf(st) < 0) return `stance: ${w} is ${st} (the ${def.id} envoy needs ${def.stances.join(' or ')})`
      if (def.rule) {
        var v = TtlNotice.rule(server, key, String(def.rule), w)
        if (v === null || !(Number(v) > 0)) return `rule: ${def.rule} is not in force`
      }
    }
    if (def.block_pact && typeof TtlPacts !== 'undefined' && TtlPacts.flag(server, key, String(def.block_pact))) return `pact: a court pact keeps the ${def.id} envoy away`
    if ((r.ev || []).some(e => e.env && e.kind === def.id && (e.state === 'queued' || e.state === 'open'))) return `waiting: a ${def.id} envoy waits already`
    if (!opts.nolimit) {
      var every = this.everyDays(server, key, def, w)
      var last = 0
      ;(r.ev || []).forEach(e => { if (e.env && e.kind === def.id && e.op && (def.id !== 'pact' || e.w === w)) last = Math.max(last, Number(e.op)) })
      if (last && Date.now() - last < every * this.D) return `soon: the ${def.id} envoy came less than ${every} days ago`
    }
    if (def.id === 'tribute') {
      var tb = this.part('tribute')
      if (tb.enabled === false) return 'off: tribute is switched off'
      if (this.tributeActive(r)) return 'paying: a tribute runs already'
      if (this.debuffed(server, key)) return 'debuff: no tribute while the upkeep debuff holds (NG4)'
      if (this.treasury(server, key) <= TtlEcon.amount(tb.floor || { gold: 2 }) || this.tributeAmount(server, key) <= 0) return `floor: the treasury is at the tribute floor of ${TtlEcon.text(TtlEcon.amount(tb.floor || { gold: 2 }))} (NG4)`
    }
    return ''
  },

  everyDays(server, key, def, w) {
    if (def.every_rule) {
      var v = TtlNotice.rule(server, key, String(def.every_rule), w)
      if (v !== null && Number(v) > 0) return Number(v)
    }
    return this.num(def.every_days, 14)
  },

  // Envoys that may come now, most pressing first.
  candidates(server, key) {
    var self = this
    return this.envoys().filter(d => !self.envoyRefusal(server, key, d)).sort((a, b) => self.num(a.priority, 9) - self.num(b.priority, 9))
  },

  // A new reaction event: opened at once when NG3 allows, else queued. kind = an [[envoy]] id or `challenge`.
  // Returns {ok, state, ev, why}.
  offer(server, key, kind, opts) {
    opts = opts || {}
    key = String(key)
    var def = this.envoyDef(kind)
    var w = ''
    if (def) {
      var why = this.envoyRefusal(server, key, def, opts)
      if (why) return { ok: false, why: why }
      w = String(def.watcher) === 'warm' ? this.pactWatcher(server, key) : String(def.watcher)
    } else if (kind === 'challenge') {
      var bw = this.beneath(server, key)
      if (bw) return { ok: false, why: bw }
      w = 'guild'
    } else return { ok: false, why: `none: no envoy ${kind}` }
    var id = this.newId(key)
    var ev = this.edit(server, key, r => {
      var e = { id: id, w: w, kind: String(kind), at: Date.now(), due: Date.now(), state: 'queued', src: 'notice' }
      if (def) e.env = 1
      if (opts.force) e.force = String(opts.force)
      r.ev.push(e)
      r.ev = r.ev.slice(-40)
      return e
    })
    var lim = this.limitWhy(TtlNotice.view(server, key))
    if (lim && !opts.now) {
      console.info(`[ttl] notice: ${kind} for ${this.name(server, key)} queued (${lim})`)
      return { ok: true, state: 'queued', ev: ev, why: lim }
    }
    var opened = this.open(server, key, id)
    var after = this.find(server, key, id) || ev
    return { ok: true, state: opened ? opened.state : String(after.state), ev: opened || after }
  },

  // Opens a queued reaction now: an envoy waits for its answer; a challenge waits for the poll.
  open(server, key, id) {
    var e0 = this.find(server, key, id)
    if (!e0 || e0.state !== 'queued') return null
    var def = this.envoyDef(e0.kind)
    var now = Date.now()
    var lim = TtlNotice.part('limits')
    var p = { state: 'open', op: now }
    if (def) {
      p.until = now + this.num(lim.answer_days, 7) * this.D
      p.stay = now + this.num(this.part('events').stay_days, 3) * this.D
      if (def.id === 'tribute') {
        p.per = this.tributeAmount(server, key)
        p.weeks = this.num(this.part('tribute').weeks, 4)
        if (p.per <= 0) {
          this.patch(server, key, id, { state: 'lapsed', why: 'floor' })
          return null
        }
      }
      if (def.id === 'pact' && !e0.w) p.w = this.pactWatcher(server, key)
    } else if (e0.kind === 'challenge') {
      p.until = now + this.num(this.part('challenge').lapse_days, 7) * this.D
      p.force = e0.force || this.challengeForce(server, key)
    }
    var e = this.patch(server, key, id, p)
    var name = this.name(server, key)
    if (def) {
      var what = this.asks(server, key, def, e)
      console.info(`[ttl] notice: ${def.id} envoy (${e.w}) opens for ${name}: ${what}`)
      try {
        TtlNations.tell(server, key, `${def.title} waits at your Town Hall: ${what}. The owner answers with /ttl notice envoy (${this.num(lim.answer_days, 7)} days).`)
        TtlAway.noteNation(server, key, 'notice', { place: name, what: `${def.title} waits at your Town Hall: ${what} (${this.num(lim.answer_days, 7)} days left)` }, { urgent: true, key: `notice:envoy:${key}:${id}` })
      } catch (err) {
        console.warn(`[ttl] notice: announcing the envoy failed: ${err}`)
      }
      try {
        this.ensureNpc(server, key, e)
      } catch (err) {
        console.warn(`[ttl] notice: envoy NPC not placed now: ${err}`)
      }
    } else {
      console.info(`[ttl] notice: a guild challenge (${e.force}) opens against ${name}`)
      try {
        TtlNations.tell(server, key, `The Free Guild sends challengers (${(TtlBattle.force(e.force) || { title: e.force }).title}) to test ${name}'s garrison.`)
      } catch (err) {
        // nobody online
      }
    }
    return e
  },

  asks(server, key, def, e) {
    return String(def.asks || def.title).replace(/\{per\}/g, TtlEcon.text(Number(e.per || 0))).replace(/\{weeks\}/g, String(e.weeks || this.num(this.part('tribute').weeks, 4)))
      .replace(/\{court\}/g, this.wTitle(e.w)).replace(/\{pact\}/g, ((typeof TtlPacts !== 'undefined' && TtlPacts.def(e.w)) || {}).text || '')
  },

  // The open envoy event of a nation (ref = an id, or the first one waiting).
  waitingEnvoy(server, key, ref) {
    var list = (TtlNotice.view(server, key).ev || []).filter(e => e.env && e.state === 'open')
    if (ref) return list.filter(e => String(e.id) === String(ref) || String(e.kind) === String(ref))[0] || null
    return list[0] || null
  },

  // ---- answers -----------------------------------------------------------------------------------------------------------

  choiceDef(def, choice) {
    var c = def ? def[String(choice)] : null
    return c && typeof c === 'object' ? c : null
  },

  choices(def) {
    return (def && def.choices) || []
  },

  // The owner answers an open envoy. Returns the result text.
  answer(server, player, choice, ref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: envoys come to souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var e = this.waitingEnvoy(server, nat.key, ref)
    if (!e) throw 'none: no envoy waits for your answer'
    e = JSON.parse(JSON.stringify(e))
    var def = this.envoyDef(e.kind)
    if (this.choices(def).indexOf(String(choice)) < 0) throw `choice: answer ${this.choices(def).join(', ')}`
    var c = this.choiceDef(def, choice) || {}
    if (c.only && TtlNotice.stanceName(TtlNotice.stance(server, nat.key, e.w)) !== String(c.only)) throw `choice: ${choice} only while ${e.w} is ${c.only}`
    if (c.counter && !TtlNotice.envoyCounts(server, nat.key)) throw 'office: a counter-offer needs your Envoy office filled'
    this.precheck(server, nat.key, e, c)
    return this.resolve(server, nat.key, e, String(choice), player.username)
  },

  // Costs that must be payable before an answer goes through (throws).
  precheck(server, key, e, c) {
    if (c.gold && this.treasury(server, key) < TtlEcon.amount({ gold: Number(c.gold) })) throw `funds: that answer costs ${TtlEcon.text(TtlEcon.amount({ gold: Number(c.gold) }))} from the treasury`
    if (c.pact) {
      var why = typeof TtlPacts !== 'undefined' ? TtlPacts.can(server, key, e.w) : 'pacts: not loaded'
      if (why) throw why
      var g = TtlPacts.gift(e.w)
      if (this.treasury(server, key) < g.bronze) throw `funds: the gift for ${this.wTitle(e.w)} costs ${TtlEcon.text(g.bronze)} from the treasury`
    }
    if (c.tribute && this.treasury(server, key) - Number(e.per || 0) < TtlEcon.amount(this.part('tribute').floor || { gold: 2 })) throw 'funds: paying would take the treasury under the tribute floor'
    if (c.meals) {
      var cap = this.capital(server, key)
      if (!cap) throw 'meals: no settlement to feed the envoy from'
    }
  },

  // Applies a choice and closes the envoy event (also the ignore of an unanswered one).
  resolve(server, key, e, choice, by) {
    var def = this.envoyDef(e.kind) || {}
    var c = this.choiceDef(def, choice) || {}
    var name = this.name(server, key)
    var res = this.apply(server, key, e, c, def, choice)
    this.patch(server, key, e.id, { state: 'done', choice: choice, by: String(by || ''), t: Date.now() })
    this.removeNpc(server, e.id)
    var line = `${def.title || e.kind}: ${choice}${res.length ? ` (${res.join('; ')})` : ''}`
    console.info(`[ttl] notice: ${name} answered the ${e.kind} envoy: ${choice} by ${by || 'nobody'}${res.length ? ` -> ${res.join('; ')}` : ''}`)
    try {
      TtlNations.tell(server, key, line)
      TtlAway.noteNation(server, key, 'notice', { place: name, what: line }, { key: `notice:envoy:${key}:${e.id}` })
    } catch (err) {
      console.warn(`[ttl] notice: answer line failed: ${err}`)
    }
    if (c.mission || choice === String(def.mission_choice || '')) this.mission(server, key, e.w)
    return line
  },

  // The effects of a choice (data). Returns the result phrases.
  apply(server, key, e, c, def, choice) {
    var out = []
    var self = this
    var now = Date.now()
    if (c.counter) {
      var p = this.counterP(server, key)
      var forced = TtlBattle.testDraws(server)
      var u = (forced || TtlBattle.draws(server, `notice:${e.id}`, 1))[0]
      var won = u < p
      console.info(`[ttl] notice: counter-offer of ${this.name(server, key)}: p ${Math.round(p * 1000) / 1000}, draw ${Math.round(u * 1000) / 1000}${forced ? ' (test)' : ''} -> ${won ? 'halved' : 'a week more'}`)
      if (won) e.per = Math.max(1, Math.floor(Number(e.per || 0) / 2))
      else e.weeks = Number(e.weeks || 4) + 1
      out.push(won ? 'the counter-offer halves it' : 'the counter-offer fails: a week more')
    }
    if (c.gold) {
      var g = TtlEcon.amount({ gold: Number(c.gold) })
      var all = this.nations(server)
      all[key].treasury = Math.max(0, Number(all[key].treasury || 0) - g)
      TtlNations.save(server, all)
      TtlEcon.note(server, 'sink', g, `notice:${e.kind}`)
      out.push(`${TtlEcon.text(g)} from the treasury`)
    }
    if (c.meals) {
      var cap = this.capital(server, key)
      try {
        TtlFeast.takeMeals(server, key, cap.n, Number(c.meals))
        out.push(`${c.meals} meals`)
      } catch (err) {
        throw `meals: ${String(err).replace(/^meals: /, '')}`
      }
    }
    if (c.tribute) {
      var per = Number(e.per || this.tributeAmount(server, key))
      var weeks = Number(e.weeks || this.num(this.part('tribute').weeks, 4))
      this.edit(server, key, r => {
        r.tribute = { per: per, weeks: weeks, paid: 0, next: now, ev: e.id, into: String(this.part('tribute').pay_into || 'marris') }
      })
      var paid = this.tributeWeek(server, key, true)
      out.push(`${TtlEcon.text(per)} a week for ${weeks} weeks into the ${TtlMarket.title(String(this.part('tribute').pay_into || 'marris'))} coffer${paid ? ' (the first paid)' : ''}`)
      if (c.shift) {
        TtlNotice.shiftStance(server, key, e.w, Number(c.shift), weeks * 7)
        out.push(`${e.w} +${c.shift} step while you pay`)
      }
    } else if (c.shift) {
      TtlNotice.shiftStance(server, key, String(c.shift_watcher || e.w), Number(c.shift), this.num(c.shift_days, 14))
      out.push(`${c.shift_watcher || e.w} ${Number(c.shift) > 0 ? '+' : ''}${c.shift} step for ${this.num(c.shift_days, 14)} days`)
    }
    if (c.heat) {
      var d = this.cool(server, key, Number(c.heat), `${e.kind}:${choice}`)
      out.push(`heat ${d >= 0 ? '+' : ''}${d}`)
    }
    if (c.file_days) {
      this.edit(server, key, r => { r.file = now + Number(c.file_days) * this.D })
      out.push('your Might joins the guild\'s file')
    }
    if (c.survey_extra) {
      this.edit(server, key, r => { r.svx = now + this.num(c.survey_days, 14) * this.D })
      out.push(`+${c.survey_extra} survey job a week for ${this.num(c.survey_days, 14)} days`)
    }
    if (c.pact && typeof TtlPacts !== 'undefined') {
      var gift = TtlPacts.gift(e.w)
      var all2 = this.nations(server)
      all2[key].treasury = Math.max(0, Number(all2[key].treasury || 0) - gift.bronze)
      TtlNations.save(server, all2)
      TtlEcon.note(server, 'sink', gift.bronze, `notice:pact:${e.w}`)
      if (gift.market) {
        try {
          var st = TtlMarket.read(server)
          st.coffer[gift.market] = Number(st.coffer[gift.market] || 0) + Math.floor(gift.bronze * Number(TtlShop.set().coffer_pct || 0))
          TtlMarket.write(server, st)
          TtlMarket.sold(server, gift.market, gift.bronze)
        } catch (err) {
          console.error(`[ttl] notice: the pact gift's coffer share failed: ${err}`)
        }
      }
      TtlPacts.grant(server, key, e.w, `${e.kind} envoy`)
      out.push(`a court pact with ${this.wTitle(e.w)} (gift ${TtlEcon.text(gift.bronze)})`)
    }
    if (c.tariff || c.church_tariff) out.push(this.tariffEffect(server, key, c))
    if (c.force) {
      var fe = this.queueForce(server, key, { force: String(c.force), fk: String(c.force_kind || 'raid'), w: e.w, parent: e.id, win: c.win || null, lose: c.lose || null })
      out.push(`${(TtlBattle.force(String(c.force)) || { title: c.force }).title} within ${this.num(this.part('events').force_days, 7)} days`)
      if (fe && fe.state === 'open') out.push('it marches now')
    }
    out = out.concat(this.applyPlain(server, key, c, e))
    return out
  },

  // An answer's or a fight's tariff steps (tariff: the west's markets; church_tariff: the Church's) for tariff_days days.
  tariffEffect(server, key, c) {
    var now = Date.now()
    var days = this.num(c.tariff_days, 14)
    this.edit(server, key, r => {
      r.tsteps = (r.tsteps || []).filter(t => Number(t.until) > now)
      if (c.tariff) r.tsteps.push({ m: (TtlNotice.rowsFor('tariff_step', 'west')[0] || {}).markets || [], d: Number(c.tariff), until: now + days * this.D })
      if (c.church_tariff) r.tsteps.push({ m: 'church', d: Number(c.church_tariff), until: now + days * this.D })
    })
    return c.tariff ? `tariffs at Blumund and Marris +${c.tariff} step for ${days} days` : `the Church's tariff doubled for ${days} days`
  },

  // renown, rep, loyalty, title: the effects a fight's win / lose share with the answers.
  applyPlain(server, key, c, e) {
    var out = []
    var rec = this.nations(server)[String(key)]
    if (!rec) return out
    var owner = rec.owner ? TtlSub.online(server, String(rec.owner)) : null
    if (c.renown) {
      if (owner) TtlRep.addRenown(server, owner, Number(c.renown), `notice:${e.kind}`)
      else this.pendRenown(server, String(rec.owner), Number(c.renown))
      out.push(`renown ${Number(c.renown) > 0 ? '+' : ''}${c.renown}`)
    }
    if (c.rep && typeof TtlEnvoy !== 'undefined') {
      Object.keys(c.rep).forEach(f => TtlEnvoy.repTo(server, String(rec.owner), String(f), Number(c.rep[f]), `notice:${e.kind}`))
      out.push(Object.keys(c.rep).map(f => `${f} ${Number(c.rep[f]) > 0 ? '+' : ''}${c.rep[f]}`).join(', '))
    }
    if (c.loyalty) {
      var n = 0
      TtlNations.membersOf(key).forEach(u => {
        var r = TtlSub.record(server, String(u))
        var changed = false
        ;(r.list || []).forEach(x => {
          if (x.st === 'fallen') return
          x.loy = Math.max(0, Math.min(100, Number(x.loy || 0) + Number(c.loyalty)))
          changed = true
          n++
        })
        if (changed) TtlSub.save(server, String(u), r)
      })
      out.push(`loyalty ${c.loyalty} on ${n} subordinates`)
    }
    if (c.title && owner) {
      try {
        owner.stages.add(`ttl.title.${String(c.title_id || 'notice_envoy')}`)
      } catch (err) {
        console.warn(`[ttl] notice: title stage failed: ${err}`)
      }
      out.push(`title "${c.title}"`)
    }
    return out
  },

  // Renown for an offline owner waits in the away purse's place: the next login (player persistentData is not reachable).
  pendRenown(server, uuid, n) {
    console.info(`[ttl] notice: renown ${n} for ${uuid} is skipped: the owner is offline`)
  },

  // §3.5 example 3 with the Envoy office holder: p = clamp(base + per_lvl x (lvl - tier) + office + loyalty x (loy - 50)/50).
  counterP(server, key) {
    var ev = this.part('events')
    var h = null
    try {
      h = TtlOffice.holder(server, key, 'envoy')
    } catch (e) {
      h = null
    }
    var x = h && h.entry ? h.entry : { lvl: 1, loy: 50 }
    var p = this.num(ev.check_base, 0.5) + this.num(ev.check_per_lvl, 0.06) * (Number(x.lvl || 1) - TtlNotice.tier(server, key)) + this.num(ev.check_office, 0.1) +
      this.num(ev.check_loyalty, 0.05) * (Number(x.loy || 50) - 50) / 50
    return Math.max(0.05, Math.min(0.95, p))
  },

  // SO-M1: an envoy received counts as a mission success with the watcher's first faction.
  mission(server, key, w) {
    var def = TtlNotice.watcher(w)
    var f = def && def.factions && def.factions.length ? String(def.factions[0]) : ''
    try {
      if (typeof TtlEnvoy !== 'undefined' && TtlEnvoy.mission) TtlEnvoy.mission(server, key, f, `the ${w} envoy received`)
    } catch (e) {
      console.error(`[ttl] notice: the mission count failed: ${e}`)
    }
  },

  // ---- tribute -----------------------------------------------------------------------------------------------------------

  // One week's payment when due (force: now). Skipped (not owed) at the floor or in an upkeep debuff (NG4). Returns the bronze.
  tributeWeek(server, key, force) {
    var r = TtlNotice.view(server, key)
    if (!this.tributeActive(r)) return 0
    var t = r.tribute
    if (!force && Date.now() < Number(t.next || 0)) return 0
    var floor = TtlEcon.amount(this.part('tribute').floor || { gold: 2 })
    var all = this.nations(server)
    var tre = Number(all[key].treasury || 0)
    var name = this.name(server, key)
    var pay = 0
    if (this.debuffed(server, key)) console.info(`[ttl] notice: ${name}'s tribute week skipped: upkeep debuff (NG4)`)
    else if (tre - Number(t.per) < floor) console.info(`[ttl] notice: ${name}'s tribute week skipped: the treasury floor (NG4)`)
    else {
      pay = Number(t.per)
      all[key].treasury = tre - pay
      TtlNations.save(server, all)
      var st = TtlMarket.read(server)
      st.coffer[String(t.into)] = Number(st.coffer[String(t.into)] || 0) + pay
      TtlMarket.write(server, st)
      console.info(`[ttl] notice: ${name} pays tribute ${pay} bronze into the ${t.into} coffer (week ${Number(t.paid || 0) + 1} of ${t.weeks})`)
    }
    this.edit(server, key, rr => {
      rr.tribute.paid = Number(rr.tribute.paid || 0) + 1
      rr.tribute.next = Math.max(Date.now(), Number(rr.tribute.next || 0)) + 7 * this.D
      if (pay) rr.tribute.sum = Number(rr.tribute.sum || 0) + pay
    })
    return pay
  },

  // ---- forces ------------------------------------------------------------------------------------------------------------

  capital(server, key) {
    var list = TtlSettle.of(server, key)
    return list.filter(s => s.capital)[0] || list[0] || null
  },

  // A CL4 fight named in an answer (spec {force, fk raid|challenge, w, parent, win, lose}); started by the poll.
  queueForce(server, key, spec) {
    var id = this.newId(key)
    var now = Date.now()
    var e = this.edit(server, key, r => {
      var x = { id: id, w: String(spec.w || ''), kind: 'force', force: String(spec.force), fk: String(spec.fk || 'raid'), parent: String(spec.parent || ''), at: now, due: now,
        until: now + this.num(this.part('events').force_days, 7) * this.D, state: 'queued', src: 'notice', win: spec.win || null, lose: spec.lose || null }
      r.ev.push(x)
      r.ev = r.ev.slice(-40)
      return x
    })
    console.info(`[ttl] notice: ${spec.force} queued against ${this.name(server, key)} (${spec.fk})`)
    return e
  },

  // The poll's try at one queued force or open challenge. Returns the TtlDefence.start result or a refusal.
  runForce(server, key, e, opts) {
    opts = opts || {}
    if (typeof TtlDefence === 'undefined') return { ok: false, why: 'defence' }
    var s = this.capital(server, key)
    if (!s) return { ok: false, why: 'settlement' }
    var fk = e.kind === 'challenge' ? 'challenge' : String(e.fk || 'raid')
    if (!opts.anyone && !TtlDefence.manned(server, key)) return { ok: false, why: 'nobody' }
    var res = TtlDefence.start(server, key, s.n, { force: String(e.force), kind: fk, ev: String(e.id), check: fk === 'raid', anyone: !!opts.anyone, auto: !!opts.auto })
    if (!res.ok) return res
    var now = this.find(server, key, e.id)
    if (now && (now.state === 'queued' || now.state === 'open') && !now.raid) this.patch(server, key, e.id, { state: 'open', raid: res.id })
    return res
  },

  // TtlDefence listener: a fight of ours is over.
  onRaid(server, raid, held, fought) {
    if (!raid.ev) return
    var key = String(raid.key)
    var e = this.find(server, key, raid.ev)
    if (!e) return
    if (!fought) {
      this.patch(server, key, e.id, { state: e.kind === 'challenge' ? 'open' : 'queued', raid: 0 })
      return
    }
    this.patch(server, key, e.id, { state: 'done', held: held ? 1 : 0, raid: raid.id, t: Date.now() })
    var out = []
    if (e.kind === 'challenge' && held) out = this.challengeWon(server, key, e)
    var c = held ? e.win : e.lose
    if (c) {
      if (c.shift) {
        TtlNotice.shiftStance(server, key, e.w, Number(c.shift), this.num(c.shift_days, 14))
        out.push(`${e.w} +${c.shift} step for ${this.num(c.shift_days, 14)} days`)
      }
      if (c.heat) out.push(`heat ${this.cool(server, key, Number(c.heat), `${e.force}:${held ? 'won' : 'lost'}`)}`)
      if (c.tariff || c.church_tariff) out.push(this.tariffEffect(server, key, c)) // hero_eye: a lost champion duel
      out = out.concat(this.applyPlain(server, key, c, e))
    }
    console.info(`[ttl] notice: ${e.force} against ${this.name(server, key)} ${held ? 'beaten' : 'won'}${out.length ? `: ${out.join('; ')}` : ''}`)
    if (out.length) {
      try {
        TtlAway.noteNation(server, key, 'notice', { place: this.name(server, key), what: `${(TtlBattle.force(e.force) || { title: e.force }).title} ${held ? 'beaten' : 'prevailed'}: ${out.join('; ')}` }, { key: `notice:force:${key}:${e.id}` })
      } catch (err) {
        console.warn(`[ttl] notice: force line failed: ${err}`)
      }
    }
  },

  // ---- challengers -------------------------------------------------------------------------------------------------------

  // The force for a guild challenge: guild_challengers_t<tier>; cold from tier 4: one row larger (§4b.1).
  challengeForce(server, key) {
    var c = this.part('challenge')
    var forces = c.forces || []
    var tier = TtlNotice.tier(server, key)
    var i = Math.max(0, tier - 3)
    if (tier >= 4 && TtlNotice.stance(server, key, 'guild') < 0) i += 1
    return String(forces[Math.min(forces.length - 1, i)] || 'rogue_party')
  },

  // Challenges a week the rule asks for (0 = none; a guild pact: none) and how many came this week (GD-T7b's count too).
  challengeDue(server, key) {
    var v = Number(TtlNotice.rule(server, key, 'challenge', 'guild') || 0)
    if (typeof TtlPacts !== 'undefined' && TtlPacts.flag(server, key, 'no_challenge')) v = 0
    var r = TtlNotice.view(server, key)
    var now = Date.now()
    var n = (r.ev || []).filter(e => e.kind === 'challenge' && now - Number(e.at) < 7 * this.D && e.state !== 'expired').length
    return { want: v, have: n }
  },

  challengeWon(server, key, e) {
    var out = []
    var c = this.part('challenge')
    var rec = this.nations(server)[key]
    var owner = rec && rec.owner ? TtlSub.online(server, String(rec.owner)) : null
    var wk = TtlEcon.weekKey()
    var give = 0
    this.edit(server, key, r => {
      if (!r.chalWk || r.chalWk.week !== wk) r.chalWk = { week: wk, n: 0 }
      give = Math.min(this.num(c.win_renown, 1), Math.max(0, this.num(c.win_renown_week, 2) - Number(r.chalWk.n || 0)))
      if (give > 0 && owner) r.chalWk.n = Number(r.chalWk.n || 0) + give
    })
    if (give > 0 && owner) {
      TtlRep.addRenown(server, owner, give, 'guild challengers beaten')
      out.push(`renown +${give}`)
    }
    // The archetypes' loot, rolled once per unit, to the owner when online (enemies.toml [[archetype.loot]]).
    var f0 = TtlBattle.force(String(e.force))
    if (owner && f0 && c.loot !== false) {
      var got = []
      ;(f0.units || []).forEach(u => {
        if (!u.npc) return
        var a = ((TtlData.enemies || {}).archetype || []).filter(x => String(x.id) === String(u.npc))[0]
        if (!a) return
        for (var i = 0; i < Number(u.n || 1); i++) {
          ;(a.loot || []).forEach(l => {
            if (Math.random() >= Number(l.chance || 0)) return
            var n = Number(l.min || 1) + Math.floor(Math.random() * (Number(l.max || l.min || 1) - Number(l.min || 1) + 1))
            if (n > 0) {
              server.runCommandSilent(`give ${owner.username} ${l.item} ${n}`)
              got.push(`${n} ${String(l.item).replace(/^.*:/, '')}`)
            }
          })
        }
      })
      if (got.length) out.push(`loot: ${got.join(', ')}`)
    }
    return out
  },

  // ---- director ----------------------------------------------------------------------------------------------------------

  // Nations with a member online (test bots only for a manual fire or the defence `bots` hook), highest tier first.
  onlineNations(server, manual) {
    var nations = this.nations(server)
    var bots = !!TtlDefence.load(server).bots
    return Object.keys(nations).filter(k => {
      return TtlNations.membersOf(k).some(u => {
        var p = TtlSub.online(server, String(u))
        return !!p && (manual || bots || !TtlDefence.isBot(p.username))
      })
    }).sort((a, b) => TtlNotice.tier(server, b) - TtlNotice.tier(server, a))
  },

  // Is an envoy due for this nation (the `envoys` rule: v a week)?
  envoyDue(server, key) {
    var v = Number(TtlNotice.rule(server, key, 'envoys') || 0)
    if (!(v > 0)) return false
    var r = TtlNotice.view(server, key)
    var last = 0
    ;(r.ev || []).forEach(e => { if (e.env) last = Math.max(last, Number(e.at || 0)) })
    return !last || Date.now() - last >= (7 / v) * this.D
  },

  // The director's pick: {key, def} or {why}.
  pickEnvoy(server, manual) {
    var keys = this.onlineNations(server, manual)
    if (!keys.length) return { why: 'no nation with a member online' }
    var why = ''
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i]
      var bw = this.beneath(server, k)
      if (bw) {
        why = why || bw
        continue
      }
      if (!manual && !this.envoyDue(server, k)) {
        why = why || `${this.name(server, k)}: no envoy due yet`
        continue
      }
      var list = this.candidates(server, k)
      if (!list.length) {
        why = why || `${this.name(server, k)}: no envoy may come now`
        continue
      }
      return { key: k, def: list[0] }
    }
    return { why: why || 'no nation for an envoy' }
  },

  pickChallenge(server, manual) {
    var keys = this.onlineNations(server, manual)
    var why = ''
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i]
      var bw = this.beneath(server, k)
      if (bw) {
        why = why || bw
        continue
      }
      var d = this.challengeDue(server, k)
      if (d.have >= d.want) {
        why = why || `${this.name(server, k)}: no challenge due (${d.have} of ${d.want} this week)`
        continue
      }
      if (!TtlSettle.of(server, k).length) continue
      return { key: k }
    }
    return { why: why || 'no nation for a challenge' }
  },

  audience(server, key) {
    var names = []
    TtlNations.membersOf(key).forEach(u => {
      var p = TtlSub.online(server, String(u))
      if (p) names.push(String(p.username))
    })
    return names
  },

  // ---- levers ------------------------------------------------------------------------------------------------------------

  // `/ttl notice credit`: Youm takes the credit for the latest calamity_kill within credit_hours (owner; credit_cost, a sink).
  credit(server, player) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: the credit is for souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var lv = this.part('levers')
    var r = TtlNotice.view(server, nat.key)
    var cut = Date.now() - this.num(lv.credit_hours, 48) * this.H
    var idx = -1
    ;(r.heat || []).forEach((h, i) => { if (h.k === 'calamity_kill' && Number(h.t) >= cut && !h.cr && Number(h.n) > 0) idx = i })
    if (idx < 0) throw `none: no calamity kill of ${nat.rec.name} in the last ${this.num(lv.credit_hours, 48)} hours waits for a champion`
    var cost = TtlEcon.amount(lv.credit_cost || { gold: 2 })
    if (this.treasury(server, nat.key) < cost) throw `funds: a champion's credit costs ${TtlEcon.text(cost)} from the treasury`
    var all = this.nations(server)
    all[nat.key].treasury = Number(all[nat.key].treasury || 0) - cost
    TtlNations.save(server, all)
    TtlEcon.note(server, 'sink', cost, 'notice:credit')
    var cut2 = 0
    this.edit(server, nat.key, rr => {
      var h = rr.heat[idx]
      cut2 = Math.min(rr.h, Math.round(Number(h.n) / 2))
      h.cr = 1
      rr.h = Math.max(0, rr.h - cut2)
      rr.heat.push({ t: Date.now(), k: 'credit', n: -cut2, dark: 0 })
    })
    console.info(`[ttl] notice: ${nat.rec.name} lets a champion take the credit: heat -${cut2} (${cost} bronze)`)
    var line = `A champion takes the credit for ${nat.rec.name}'s great kill: heat -${cut2}.`
    TtlNations.tell(server, nat.key, line)
    return line
  },

  // events/feast.js +line: envoys waiting at the hall are guests (meals counted by the caller).
  guests(server, key) {
    return (TtlNotice.view(server, key).ev || []).filter(e => e.env && e.state === 'open').length
  },

  // events/feast.js +line (after a feast or festival started): host the waiting envoys. Returns the phrases.
  feast(server, key) {
    var lv = this.part('levers')
    var out = []
    var self = this
    var now = Date.now()
    ;(TtlNotice.view(server, key).ev || []).filter(e => e.env && e.state === 'open').map(e => JSON.parse(JSON.stringify(e))).forEach(e => {
      var r = TtlNotice.view(server, key)
      var last = Number((r.fl || {})[e.w] || 0)
      if (!last || now - last >= self.num(lv.feast_every_days, 14) * self.D) {
        var d = self.cool(server, key, self.num(lv.feast_heat, -5), `feast:${e.w}`)
        TtlNotice.shiftStance(server, key, e.w, 1, self.num(lv.feast_shift_days, 14))
        self.edit(server, key, rr => {
          rr.fl = rr.fl || {}
          rr.fl[e.w] = now
        })
        out.push(`${self.wTitle(e.w)} feasted: heat ${d}, ${e.w} +1 step`)
      }
      var def = self.envoyDef(e.kind) || {}
      var host = (def.choices || []).filter(ch => (self.choiceDef(def, ch) || {}).feast)[0]
      if (host) {
        // The feast is the host's answer (its meals and gold are the feast's own).
        var c = JSON.parse(JSON.stringify(self.choiceDef(def, host)))
        delete c.meals
        delete c.gold
        delete c.heat
        var res = self.apply(server, key, e, c, def, host)
        self.patch(server, key, e.id, { state: 'done', choice: `${host} (feast)`, by: 'feast', t: now })
        self.removeNpc(server, e.id)
        out.push(`${def.title} hosted at the feast${res.length ? `: ${res.join('; ')}` : ''}`)
      }
    })
    if (out.length) {
      console.info(`[ttl] notice: ${this.name(server, key)}'s feast hosts envoys: ${out.join(' | ')}`)
      try {
        TtlAway.noteNation(server, key, 'notice', { place: this.name(server, key), what: out.join('; ') }, { key: `notice:feast:${key}` })
      } catch (err) {
        console.warn(`[ttl] notice: feast line failed: ${err}`)
      }
    }
    return out
  },

  // quests/requests.js +line: a member finished a guild request; guild_requests in a week warm the guild for a while.
  guildDone(server, player) {
    var key = TtlNotice.natKeyOf(server, player)
    if (!key) return
    var lv = this.part('levers')
    var wk = TtlEcon.weekKey()
    var warm = false
    this.edit(server, key, r => {
      if (!r.gq || r.gq.week !== wk) r.gq = { week: wk, n: 0, done: 0 }
      r.gq.n = Number(r.gq.n || 0) + 1
      if (!r.gq.done && r.gq.n >= this.num(lv.guild_requests, 10)) {
        r.gq.done = 1
        warm = true
      }
    })
    if (warm) {
      TtlNotice.shiftStance(server, key, 'guild', 1, this.num(lv.guild_requests_days, 7))
      console.info(`[ttl] notice: ${this.name(server, key)}'s members finished ${this.num(lv.guild_requests, 10)} guild requests this week: guild +1 step`)
      try {
        TtlNations.tell(server, key, 'The Free Guild takes note of your members\' work: the guild warms to your nation for a week.')
      } catch (e) {
        // nobody online
      }
    }
  },

  // market/politics.js stepFns: an envoy answer's tariff steps (a refused tribute; the Church after an ignored examiner).
  tariffSteps(server, market, key) {
    var r = TtlNotice.view(server, key)
    var now = Date.now()
    var d = 0
    ;(r.tsteps || []).forEach(t => {
      if (Number(t.until) <= now) return
      if (t.m === 'church') {
        var church = String(market.faction || '') === 'holy_church'
        try {
          church = church || TtlPolitics.churchMarket(server, market)
        } catch (e) {
          // keep the faction test
        }
        if (church) d += Number(t.d)
      } else if ((t.m || []).map(String).indexOf(String(market.id)) >= 0) d += Number(t.d)
    })
    return d
  },

  // ---- survey jobs (survey_jobs; T13 source `survey`, quests/requests.js) ------------------------------------------------

  // The bounding box of the nation's claims (blocks), or of its capital's point: [x0, z0, x1, z1].
  claimBox(server, key) {
    var box = null
    try {
      var team = TtlNations.teamByKey(key)
      ;(team ? TtlNationClaims.keys(team) : []).forEach(k => {
        var m = /\|(-?\d+),(-?\d+)$/.exec(String(k))
        if (!m || String(k).indexOf('minecraft:overworld') !== 0) return
        var x0 = Number(m[1]) * 16
        var z0 = Number(m[2]) * 16
        if (!box) box = [x0, z0, x0 + 15, z0 + 15]
        else box = [Math.min(box[0], x0), Math.min(box[1], z0), Math.max(box[2], x0 + 15), Math.max(box[3], z0 + 15)]
      })
    } catch (e) {
      console.warn(`[ttl] notice: claims of ${key} unread: ${e}`)
    }
    if (!box) {
      var s = this.capital(server, key)
      if (s) box = [Number(s.at[0]), Number(s.at[2]), Number(s.at[0]), Number(s.at[2])]
    }
    return box
  },

  // A point min..max blocks outside the claims box, in nobody's claim (NG8). null when none was found.
  surveyPoint(server, key) {
    var sv = this.part('survey')
    var box = this.claimBox(server, key)
    if (!box) return null
    for (var i = 0; i < 12; i++) {
      var d = this.num(sv.min, 48) + Math.random() * (this.num(sv.max, 96) - this.num(sv.min, 48))
      var side = Math.floor(Math.random() * 4)
      var t = Math.random()
      var x = side === 0 ? box[0] - d : side === 1 ? box[2] + d : box[0] + t * (box[2] - box[0])
      var z = side === 2 ? box[1] - d : side === 3 ? box[3] + d : box[1] + t * (box[3] - box[1])
      x = Math.floor(x)
      z = Math.floor(z)
      var claimed = ''
      try {
        claimed = TtlNationClaims.teamAt(server, 'minecraft:overworld', x, z)
      } catch (e) {
        claimed = ''
      }
      if (!claimed) return { x: x, z: z, dim: 'minecraft:overworld' }
    }
    return null
  },

  // Survey jobs a week for the nation now (the rule, a guild pact's cap, a declined clerk's +1).
  surveyWant(server, key) {
    var v = Number(TtlNotice.rule(server, key, 'survey_jobs', 'guild') || 0)
    if (typeof TtlPacts !== 'undefined') TtlPacts.effect(server, key, 'survey').forEach(m => { v = Math.min(v, Number(m)) })
    var r = TtlNotice.view(server, key)
    if (v > 0 && Number(r.svx || 0) > Date.now()) v += 1
    return v
  },

  // The weekly roll (the notice_events step on a new economy week; force for ops).
  surveyRoll(server, key, force) {
    var wk = TtlEcon.weekKey()
    var r = TtlNotice.view(server, key)
    if (!force && r.sv && r.sv.week === wk) return 0
    var want = this.surveyWant(server, key)
    var list = []
    for (var i = 0; i < want; i++) {
      var pt = this.surveyPoint(server, key)
      if (pt) list.push({ rid: `sv${String(key).replace(/[^A-Za-z0-9]/g, '').substring(0, 6)}${Date.now() % 100000}${i}`, x: pt.x, z: pt.z, dim: pt.dim, state: 'open' })
    }
    this.edit(server, key, rr => { rr.sv = { week: wk, list: list } })
    if (list.length) console.info(`[ttl] notice: ${list.length} survey job(s) posted near ${this.name(server, key)}`)
    return list.length
  },

  surveyRows(server) {
    var all = TtlNotice.peek(server)
    var wk = TtlEcon.weekKey()
    var out = []
    var nations = this.nations(server)
    Object.keys(all).forEach(k => {
      var sv = all[k].sv
      if (!nations[k] || !sv || sv.week !== wk) return
      ;(sv.list || []).forEach(x => out.push({ key: k, row: x }))
    })
    return out
  },

  psv(player) {
    try {
      var v = JSON.parse(String(TtlStore.getRaw(player.persistentData, this.PSV) || '{}'))
      return v && v.rid ? v : null
    } catch (e) {
      return null
    }
  },

  surveyLines(server, player) {
    var mine = player ? TtlNotice.natKeyOf(server, player) : ''
    var held = player ? this.psv(player) : null
    var rows = this.surveyRows(server).filter(x => x.key !== mine && x.row.state === 'open')
    var out = [`Guild survey jobs (${rows.length}): visit the point, then /ttl req turnin survey. Pay ${TtlEcon.text(TtlEcon.amount(this.part('survey').pay || { silver: 3 }))} from the ${TtlMarket.title(String(this.part('survey').market || 'blumund'))} coffer.`]
    rows.forEach(x => out.push(`  ${x.row.rid}: near ${this.name(server, x.key)}, at ${x.row.x} ${x.row.z} (/ttl req take survey ${x.row.rid})`))
    if (held) out.push(`  you hold ${held.rid}: go to ${held.x} ${held.z}`)
    return out
  },

  surveyTake(server, player, rid) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: survey jobs are for souls in their second life'
    if (this.psv(player)) throw 'held: you hold a survey job already'
    var mine = TtlNotice.natKeyOf(server, player)
    var hit = this.surveyRows(server).filter(x => x.row.rid === String(rid))[0]
    if (!hit || hit.row.state !== 'open') throw `none: no open survey job ${rid}`
    if (hit.key === mine) throw 'own: the guild does not send you to survey your own nation'
    this.edit(server, hit.key, r => {
      ;((r.sv || {}).list || []).forEach(x => {
        if (x.rid !== String(rid)) return
        x.state = 'taken'
        x.by = String(TtlLife.uuid(player))
        x.name = String(player.username)
      })
    })
    TtlStore.putJSON(player.persistentData, this.PSV, { rid: String(rid), key: hit.key, x: hit.row.x, z: hit.row.z, dim: hit.row.dim, at: Date.now() })
    console.info(`[ttl] notice: ${player.username} takes survey job ${rid} near ${this.name(server, hit.key)}`)
    return hit
  },

  surveyTurnin(server, player) {
    var h = this.psv(player)
    if (!h) throw 'none: you hold no survey job'
    var r = this.num(this.part('survey').radius, 8)
    if (TtlLife.dimensionOf(player) !== String(h.dim) || Math.abs(player.getX() - h.x) > r || Math.abs(player.getZ() - h.z) > r) throw `far: the survey point is at ${h.x} ${h.z}`
    var sv = this.part('survey')
    var p = TtlReq.pread(player)
    var mid = String(sv.market || 'blumund')
    var cap = TtlReq.capped(p, 'survey', mid, TtlEcon.amount(sv.pay || { silver: 3 }), false)
    var paid = cap.coins > 0 ? TtlReq.payOut(server, player, TtlLife.uuid(player), mid, cap.coins, 'req:survey') : 0
    if (paid > 0) p.paid.coins = Number(p.paid.coins || 0) + paid
    TtlReq.markBook(player, p, 'guild', 'daily')
    TtlReq.pwrite(player, p)
    player.persistentData.remove(this.PSV)
    if (this.nations(server)[h.key]) {
      this.edit(server, h.key, rr => { ;((rr.sv || {}).list || []).forEach(x => { if (x.rid === h.rid) x.state = 'done' }) })
      try {
        TtlAway.noteNation(server, h.key, 'notice', { place: this.name(server, h.key), what: 'adventurers were seen at your border' }, { key: `notice:survey:${h.key}` })
      } catch (e) {
        console.warn(`[ttl] notice: survey line failed: ${e}`)
      }
    }
    console.info(`[ttl] notice: ${player.username} surveyed near ${h.key} (${h.rid}), paid ${paid}`)
    return paid
  },

  // ---- the guild desk: public duties (guild_desk) ------------------------------------------------------------------------

  // Duties a day the desk may post (0 = no desk): the rule; a guild pact gives the warm column at any stance.
  deskMax(server, key) {
    var v = Number(TtlNotice.rule(server, key, 'guild_desk', 'guild') || 0)
    if (!v && typeof TtlPacts !== 'undefined' && TtlPacts.flag(server, key, 'desk_any')) {
      var row = TtlNotice.rowsFor('guild_desk', 'guild')[0]
      var t = TtlNotice.tier(server, key)
      if (row && t >= Number(row.tier) && row.warm) v = Number(row.warm[Math.min(row.warm.length - 1, t - Number(row.tier))] || 0)
    }
    return v
  },

  deskOpen(server, player) {
    var nat = TtlNations.requireOwner(server, player)
    if (!(this.deskMax(server, nat.key) > 0)) throw 'rule: the Free Guild opens a board only for a nation it is warm to (tier 2+) or bound by pact'
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this Build Desk stands in no settlement'
    this.edit(server, nat.key, r => {
      r.desk = r.desk && typeof r.desk === 'object' ? r.desk : { posts: [] }
      r.desk.n = Number(at.s.n)
      r.desk.posts = r.desk.posts || []
    })
    console.info(`[ttl] notice: ${nat.rec.name} registers a guild board in ${at.s.name}`)
    return at.s
  },

  deskPost(server, player, ref, bronze) {
    var nat = TtlNations.requireOwner(server, player)
    var r = TtlNotice.view(server, nat.key)
    if (!r.desk || r.desk.n === undefined) throw 'desk: register a guild board first (/ttl notice desk open at a Build Desk)'
    var max = this.deskMax(server, nat.key)
    if (!(max > 0)) throw 'rule: the guild board is closed to you now'
    var day = TtlDay.index(Date.now())
    var today = (r.desk.posts || []).filter(x => Number(x.day) === day).length
    if (today >= max) throw `max: the board takes ${max} public dut${max === 1 ? 'y' : 'ies'} a day`
    var rows = TtlDuties.rowsOf(server, nat.key).filter(x => x.state === 'open')
    var row = rows.filter((x, i) => String(i + 1) === String(ref) || String(x.rid) === String(ref) || String(x.duty) === String(ref))[0]
    if (!row) throw `duty: no open duty ${ref} (/ttl nation duties)`
    if ((r.desk.posts || []).some(x => x.duty === row.rid && x.state !== 'done' && x.state !== 'void')) throw 'posted: that duty is on the board already'
    var bounty = Math.max(1, Math.floor(Number(bronze)))
    var fee = Math.ceil(bounty * this.num(this.part('desk').fee_pct, 0.1))
    if (this.treasury(server, nat.key) < bounty + fee) throw `funds: ${TtlEcon.text(bounty)} escrow plus ${TtlEcon.text(fee)} desk fee from the treasury`
    var all = this.nations(server)
    all[nat.key].treasury = Number(all[nat.key].treasury || 0) - bounty - fee
    TtlNations.save(server, all)
    TtlEcon.note(server, 'sink', fee, 'notice:desk')
    var post = { rid: `dk${Date.now() % 1000000}`, duty: String(row.rid), what: String(row.what || row.duty), bounty: bounty, fee: fee, day: day, state: 'open' }
    this.edit(server, nat.key, rr => { rr.desk.posts = (rr.desk.posts || []).concat([post]).slice(-20) })
    console.info(`[ttl] notice: ${nat.rec.name} posts duty ${row.rid} on its guild board for ${bounty} bronze (+${fee} fee)`)
    return post
  },

  deskRows(server) {
    var all = TtlNotice.peek(server)
    var out = []
    var nations = this.nations(server)
    Object.keys(all).forEach(k => {
      if (!nations[k] || !all[k].desk) return
      ;(all[k].desk.posts || []).forEach(x => out.push({ key: k, post: x }))
    })
    return out
  },

  deskLines(server, player) {
    var mine = player ? TtlNotice.natKeyOf(server, player) : ''
    var rows = this.deskRows(server).filter(x => x.key !== mine && x.post.state === 'open')
    var out = [`Public duties on the guild boards (${rows.length}): fix the shortage, then /ttl req turnin desk.`]
    rows.forEach(x => out.push(`  ${x.post.rid}: ${this.name(server, x.key)}: ${x.post.what} · ${TtlEcon.text(x.post.bounty)} (/ttl req take desk ${x.post.rid})`))
    return out
  },

  deskTake(server, player, rid) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: public duties are for souls in their second life'
    var mine = TtlNotice.natKeyOf(server, player)
    var hit = this.deskRows(server).filter(x => x.post.rid === String(rid))[0]
    if (!hit || hit.post.state !== 'open') throw `none: no open public duty ${rid}`
    if (hit.key === mine) throw 'own: your own nation\'s duties are on /ttl nation duties'
    this.edit(server, hit.key, r => {
      ;(r.desk.posts || []).forEach(x => {
        if (x.rid !== String(rid)) return
        x.state = 'taken'
        x.by = String(TtlLife.uuid(player))
        x.name = String(player.username)
      })
    })
    return hit
  },

  // Every public duty the player holds whose shortage is gone pays its escrow (a treasury transfer). Returns the bronze.
  deskTurnin(server, player) {
    var uuid = String(TtlLife.uuid(player))
    var self = this
    var paid = 0
    this.deskRows(server).filter(x => x.post.state === 'taken' && x.post.by === uuid).forEach(x => {
      var row = TtlDuties.rowsOf(server, x.key).filter(d => d.rid === x.post.duty)[0]
      if (row && !TtlDuties.isDone(server, x.key, row)) return
      TtlEcon.pay(server, player, Number(x.post.bounty), 'notice:desk')
      TtlEcon.note(server, 'faucet', -Number(x.post.bounty), 'notice:desk')
      paid += Number(x.post.bounty)
      self.edit(server, x.key, r => { ;(r.desk.posts || []).forEach(p => { if (p.rid === x.post.rid) p.state = 'done' }) })
      console.info(`[ttl] notice: ${player.username} completed public duty ${x.post.rid} of ${self.name(server, x.key)}: ${x.post.bounty} bronze`)
    })
    if (!paid) throw 'none: no public duty of yours is done yet'
    return paid
  },

  // Posts older than their day + 1 that nobody finished: the escrow goes back (the fee stays spent).
  deskExpire(server, key) {
    var day = TtlDay.index(Date.now())
    var back = 0
    this.edit(server, key, r => {
      if (!r.desk) return
      ;(r.desk.posts || []).forEach(p => {
        if ((p.state === 'open' || p.state === 'taken') && Number(p.day) + 1 < day) {
          p.state = 'void'
          back += Number(p.bounty || 0)
        }
      })
    })
    if (back > 0) {
      var all = this.nations(server)
      all[key].treasury = Number(all[key].treasury || 0) + back
      TtlNations.save(server, all)
    }
  },

  // ---- the council (sanction, summons, the hearing) ----------------------------------------------------------------------

  // A session opens: the automatic trade_sanction against the cold tier 4+ nation with the most dark heat this month.
  councilOpened(server) {
    var cc = this.part('council')
    if (cc.sanction === false) return
    var best = null
    var month = new Date().toISOString().substring(0, 7)
    var all = TtlNotice.peek(server)
    var self = this
    Object.keys(this.nations(server)).forEach(k => {
      if (!(Number(TtlNotice.rule(server, k, 'sanction', 'west')) > 0) || TtlNotice.stance(server, k, 'west') >= 0) return
      var dark = ((all[k] || {}).heat || []).filter(h => h.dark && new Date(Number(h.t)).toISOString().substring(0, 7) === month).reduce((m, h) => m + Number(h.n || 0), 0)
      if (dark > 0 && (!best || dark > best.dark)) best = { key: k, dark: dark }
    })
    if (!best) return
    try {
      var m = TtlCouncil.table(server, { type: String(cc.sanction_motion || 'trade_sanction'), target: self.name(server, best.key), by: 'council', byName: 'the western nations' })
      console.info(`[ttl] notice: the council tables an automatic ${m.type} against ${self.name(server, best.key)} (dark heat ${best.dark} this month)`)
    } catch (e) {
      console.info(`[ttl] notice: no automatic sanction tabled: ${e}`)
    }
  },

  // A motion closed: summoned owners (summons) who cast no vote take heat.
  councilClosed(server, motion) {
    var cc = this.part('council')
    var self = this
    Object.keys(this.nations(server)).forEach(k => {
      if (!(Number(TtlNotice.rule(server, k, 'summons')) > 0)) return
      var owner = String(self.nations(server)[k].owner || '')
      if (!owner || (motion.votes || {})[owner]) return
      self.cool(server, k, self.num(cc.summons_heat, 5), 'summons')
    })
  },

  // `/ttl notice hearing <type> [target]`: a warm owner's own motion, once a month (sanction rule warm column).
  hearing(server, player, type, target) {
    var nat = TtlNations.requireOwner(server, player)
    if (!(Number(TtlNotice.rule(server, nat.key, 'sanction', 'west')) > 0) || TtlNotice.stance(server, nat.key, 'west') < 1) throw 'rule: a hearing is granted to a warm nation of tier 4+'
    var month = new Date().toISOString().substring(0, 7)
    if (TtlNotice.view(server, nat.key).hear === month) throw 'month: one hearing a month'
    var m = TtlCouncil.table(server, { type: String(type), target: target, by: TtlLife.uuid(player), byName: String(player.username) })
    this.edit(server, nat.key, r => { r.hear = month })
    return m
  },

  // ---- the envoy NPC -----------------------------------------------------------------------------------------------------

  evTag(id) {
    return `ttl.notice.e.${String(id).replace(/[^A-Za-z0-9_.-]/g, '')}`
  },

  npcPos(s) {
    var off = this.part('events').npc_offset || [3, 0, 0]
    return { dim: String(s.dim || 'minecraft:overworld'), x: Number(s.at[0]) + Number(off[0]) + 0.5, y: Number(s.at[1]) + Number(off[1]), z: Number(s.at[2]) + Number(off[2]) + 0.5 }
  },

  // Envoys of event id (in dim, else in every level).
  npcsOf(server, id, dim) {
    var out = []
    var tag = this.evTag(id)
    var levels = []
    if (dim && server.getLevel(dim)) levels.push(server.getLevel(dim))
    else server.getAllLevels().forEach(l => levels.push(l))
    levels.forEach(level => {
      level.getEntities().forEach(e => { if (e.getTags().contains(tag)) out.push(e) })
    })
    return out
  },

  removeNpc(server, id) {
    var self = this
    this.npcsOf(server, id).forEach(e => {
      try {
        if (typeof TtlGuildNpc !== 'undefined') TtlGuildNpc.remove(server, e)
        else e.discard()
      } catch (err) {
        console.warn(`[ttl] notice: removing envoy ${id} failed: ${err}`)
      }
    })
  },

  // Spawns the envoy of an open event when it should stand (stay not over, a member online, the hall loaded). True when one stands.
  ensureNpc(server, key, e) {
    if (!e || !e.env || e.state !== 'open') return false
    var s = this.capital(server, key)
    if (!s || !s.at) return false
    var found = this.npcsOf(server, e.id, String(s.dim || 'minecraft:overworld'))
    var stand = Date.now() < Number(e.stay || 0) && this.audience(server, key).length > 0
    if (!stand) {
      if (found.length) this.removeNpc(server, e.id)
      return false
    }
    if (found.length) return true
    var pos = this.npcPos(s)
    if (typeof TtlGuildNpc !== 'undefined' && !TtlGuildNpc.isLoaded(server, pos)) return false
    var preset = `easy_npc:preset/${String((TtlData.npcs || {}).settings ? TtlData.npcs.settings.cast_prefix : 'ttl_cast_')}notice_envoy_${e.w}.npc.snbt`
    var r = TtlCmd.run(server, `execute in ${pos.dim} run easy_npc preset import_new custom ${preset} ${pos.x} ${pos.y} ${pos.z}`)
    if (!(r > 0)) {
      console.error(`[ttl] notice: importing ${preset} failed (result ${r})`)
      return false
    }
    var best = null
    var bestD = 4
    server.getLevel(pos.dim).getEntities().forEach(x => {
      if (!String(x.type).startsWith('easy_npc:')) return
      var tags = x.getTags().toArray()
      for (var i = 0; i < tags.length; i++) {
        if (String(tags[i]).startsWith('ttl.')) return
      }
      var d = Math.pow(x.getX() - pos.x, 2) + Math.pow(x.getY() - pos.y, 2) + Math.pow(x.getZ() - pos.z, 2)
      if (d < bestD) {
        best = x
        bestD = d
      }
    })
    if (!best) {
      console.error(`[ttl] notice: ${preset} imported but no untagged Easy NPC stands at ${pos.x} ${pos.y} ${pos.z}`)
      return false
    }
    best.addTag('ttl.npc')
    best.addTag(this.TAG)
    best.addTag(this.evTag(e.id))
    console.info(`[ttl] notice: the ${e.kind} envoy of ${e.w} stands at ${this.name(server, key)}'s Town Hall`)
    return true
  },

  // A right-click on an envoy (ItemEvents.entityInteracted below): the answer menu for the owner, a line for others.
  onClick(player, entity, hand) {
    if (!entity.getTags().contains(this.TAG)) return false
    if (String(hand) !== 'MAIN_HAND') return true
    var now = Date.now()
    var id = String(player.username)
    if (this.lastClick[id] && now - this.lastClick[id] < 500) return true
    this.lastClick[id] = now
    try {
      this.menu(player.getServer(), player)
    } catch (e) {
      player.tell(Text.gray(String(e).replace(/^[a-z0-9]+: /, '')))
    }
    return true
  },

  menu(server, player) {
    var nat = TtlNations.require(server, player)
    var e = this.waitingEnvoy(server, nat.key, null)
    if (!e) throw 'none: no envoy waits at your Town Hall'
    var def = this.envoyDef(e.kind) || {}
    var left = Math.max(0, Math.ceil((Number(e.until) - Date.now()) / this.D))
    var items = [{ slot: 4, item: 'minecraft:paper', name: def.title || e.kind, color: '#FDC300', lore: [this.asks(server, nat.key, def, e), `${left} days to answer; unanswered: ${def.unanswered || 'ignore'}`] }]
    var slot = 19
    var self = this
    this.choices(def).forEach(ch => {
      var c = self.choiceDef(def, ch) || {}
      items.push({ slot: slot, item: c.icon || 'minecraft:oak_sign', name: String((def.labels || {})[ch] || ch), color: '#FFFFFF', lore: [String((def.results || {})[ch] || ''), 'Click: answer (the owner)'], command: `ttl notice answer ${ch} ${e.id}` })
      slot += 2
    })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: def.title || 'An envoy', rows: 4, items: items })}`)
    return 1
  },

  // ---- step and poll -----------------------------------------------------------------------------------------------------

  // Opens the oldest queued reaction when NG3 allows; expires queued ones past queue_days; settles unanswered envoys and lapsed
  // forces and challenges. Returns what changed.
  tend(server, key) {
    var r = TtlNotice.view(server, key)
    var now = Date.now()
    var lim = TtlNotice.part('limits')
    var self = this
    var name = this.name(server, key)
    ;(r.ev || []).filter(e => e.src === 'notice').forEach(e => {
      if (e.state === 'queued' && e.kind !== 'force' && now - Number(e.at) > self.num(lim.queue_days, 14) * self.D) {
        self.patch(server, key, e.id, { state: 'expired' })
        console.info(`[ttl] notice: queued ${e.kind} for ${name} expired`)
      } else if (e.state === 'open' && e.env && now > Number(e.until || 0)) {
        if (e.seen) self.resolve(server, key, JSON.parse(JSON.stringify(e)), String((self.envoyDef(e.kind) || {}).unanswered || 'ignore'), '')
        else {
          self.patch(server, key, e.id, { state: 'lapsed' })
          self.removeNpc(server, e.id)
          console.info(`[ttl] notice: the ${e.kind} envoy to ${name} lapsed (nobody was seen)`)
        }
      } else if ((e.kind === 'force' && (e.state === 'queued' || (e.state === 'open' && !e.raid))) || (e.kind === 'challenge' && e.state === 'open' && !e.raid)) {
        if (now > Number(e.until || 0)) {
          self.patch(server, key, e.id, { state: 'lapsed' })
          console.info(`[ttl] notice: ${e.force || e.kind} against ${name} lapsed (it could not be met in time)`)
        }
      }
    })
    r = TtlNotice.view(server, key)
    if (!this.limitWhy(r)) {
      var next = (r.ev || []).filter(e => e.src === 'notice' && e.state === 'queued' && e.kind !== 'force').sort((a, b) => Number(a.at) - Number(b.at))[0]
      if (next) {
        var bw = this.beneath(server, key)
        if (!bw) this.open(server, key, next.id)
      }
    }
  },

  daily(server) {
    var nations = this.nations(server)
    var self = this
    Object.keys(nations).forEach(key => {
      try {
        self.tend(server, key)
        self.tributeWeek(server, key, false)
        self.surveyRoll(server, key, false) // from tier 1 (the rule); NG2 spares tiers 0-1 envoys, demands and fights, not surveys
        self.deskExpire(server, key)
        self.edit(server, key, r => {
          r.tsteps = (r.tsteps || []).filter(t => Number(t.until) > Date.now())
        })
      } catch (e) {
        console.error(`[ttl] notice: the events day of ${key} failed: ${e}`)
      }
    })
    if (typeof TtlPacts !== 'undefined') TtlPacts.daily(server)
  },

  // Every poll_ticks: who was seen, envoy NPCs, queued forces and open challenges, the NG3 queue.
  poll(server) {
    var all = TtlNotice.peek(server)
    var nations = this.nations(server)
    var self = this
    Object.keys(all).forEach(key => {
      if (!nations[key]) return
      try {
        var r = all[key]
        var live = (r.ev || []).filter(e => e.src === 'notice' && (e.state === 'open' || e.state === 'queued'))
        if (!live.length) return
        var manned = TtlDefence.manned(server, key)
        live.forEach(e => {
          if (e.env && e.state === 'open') {
            if (manned && !e.seen) self.patch(server, key, e.id, { seen: 1 })
            self.ensureNpc(server, key, e)
          } else if (manned && ((e.kind === 'force' && e.state === 'queued') || (e.kind === 'challenge' && e.state === 'open' && !e.raid))) {
            var res = self.runForce(server, key, e, {})
            if (!res.ok && res.why !== 'nobody') console.info(`[ttl] notice: ${e.force || e.kind} against ${self.name(server, key)} waits: ${res.why}`)
          }
        })
        self.tend(server, key)
      } catch (e) {
        console.error(`[ttl] notice: poll of ${key} failed: ${e}`)
      }
    })
  },

  lines(server, key) {
    var r = TtlNotice.view(server, key)
    var out = []
    var self = this
    var now = Date.now()
    ;(r.ev || []).filter(e => e.src === 'notice' && (e.state === 'open' || e.state === 'queued')).forEach(e => {
      var def = self.envoyDef(e.kind)
      if (def && e.state === 'open') out.push(`  WAITING: ${def.title}: ${self.asks(server, key, def, e)} · ${Math.max(0, Math.ceil((Number(e.until) - now) / self.D))} days to answer (/ttl notice envoy)`)
      else if (def) out.push(`  queued: ${def.title} (NG3: one reaction per ${self.num(TtlNotice.part('limits').cooldown_days, 3)} days)`)
      else if (e.kind === 'force') out.push(`  ${(TtlBattle.force(e.force) || { title: e.force }).title} comes within ${Math.max(0, Math.ceil((Number(e.until) - now) / self.D))} days (it needs a member online)`)
      else if (e.kind === 'challenge') out.push(`  guild challengers: ${(TtlBattle.force(e.force || '') || { title: 'a party' }).title} ${e.state === 'open' ? 'wait to meet your garrison' : 'are queued'}`)
    })
    if (this.tributeActive(r)) out.push(`  tribute: ${TtlEcon.text(Number(r.tribute.per))} a week into the ${TtlMarket.title(String(r.tribute.into))} coffer, ${r.tribute.paid} of ${r.tribute.weeks} weeks`)
    if (typeof TtlPacts !== 'undefined') out = out.concat(TtlPacts.lines(server, key))
    ;(r.tsteps || []).filter(t => Number(t.until) > now).forEach(t => out.push(`  ${t.m === 'church' ? 'the Church\'s tariff' : 'western tariffs'} +${t.d} step for ${Math.ceil((Number(t.until) - now) / self.D)} more days`))
    return out
  }
}

TtlDay.step(67, 'notice_events', (server, day) => TtlNoticeEvents.daily(server))

// CL4: our fights settle here (patrols, sorties, the duel, guild challengers).
if (typeof TtlDefence !== 'undefined') TtlDefence.listen((server, raid, held, fought) => TtlNoticeEvents.onRaid(server, raid, held, fought))

// GD-T12a hook: while an examiner stays, every dark heat event counts double.
TtlNotice.heatFns = TtlNotice.heatFns || []
TtlNotice.heatFns.push((server, key, kind, def) => {
  if (!def.dark) return 1
  var now = Date.now()
  var there = (TtlNotice.view(server, key).ev || []).some(e => e.env && e.state === 'open' && Number(e.stay || 0) > now && !!(TtlNoticeEvents.envoyDef(e.kind) || {}).double_dark)
  return there ? 2 : 1
})

// EP5 hook: an answer's tariff steps.
if (typeof TtlPolitics !== 'undefined') TtlPolitics.stepFns.push((server, player, market, nationKey) => TtlNoticeEvents.tariffSteps(server, market, nationKey))

// SO-P3 (arena/council.js listen): the automatic sanction when a session opens, the summons when a motion closes.
if (typeof TtlCouncil !== 'undefined') {
  TtlCouncil.listen((server, ev) => {
    if (ev.type === 'opened') TtlNoticeEvents.councilOpened(server)
    else if (ev.type === 'closed') TtlNoticeEvents.councilClosed(server, ev.motion)
  })
}

// The director's envoys and challengers (events.toml notice_envoy, notice_challenge). A manual fire (ops) counts test bots and
// skips the envoy cadence, never NG2 or NG3: "beneath notice" refuses, a reaction inside the cooldown queues.
try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'notice_envoy',
      canStart(server) {
        var p = TtlNoticeEvents.pickEnvoy(server, false)
        return p.key ? null : p.why
      },
      start(server, ctx) {
        var p = TtlNoticeEvents.pickEnvoy(server, !!ctx.manual)
        if (!p.key) throw p.why
        var res = TtlNoticeEvents.offer(server, p.key, String(p.def.id), {})
        if (!res.ok) throw res.why
        var open = res.state === 'open'
        return { region: TtlNoticeEvents.name(server, p.key), envoy: p.def.title, state: res.state, kind: String(p.def.id), audience: open ? TtlNoticeEvents.audience(server, p.key) : [] }
      }
    })
    TtlEvents.register({
      id: 'notice_challenge',
      canStart(server) {
        var p = TtlNoticeEvents.pickChallenge(server, false)
        return p.key ? null : p.why
      },
      start(server, ctx) {
        var p = TtlNoticeEvents.pickChallenge(server, !!ctx.manual)
        if (!p.key) throw p.why
        var res = TtlNoticeEvents.offer(server, p.key, 'challenge', {})
        if (!res.ok) throw res.why
        return { region: TtlNoticeEvents.name(server, p.key), state: res.state, audience: res.state === 'open' ? TtlNoticeEvents.audience(server, p.key) : [] }
      }
    })
  }
} catch (e) {
  console.error(`[ttl] notice: director registration failed: ${e}`)
}

// The right-click on an envoy. event.cancel() leaves the handler by throwing (KubeJS EventExit): it stays outside the try.
ItemEvents.entityInteracted(event => {
  var handled = false
  try {
    if (event.target && event.entity && event.target.getTags().contains(TtlNoticeEvents.TAG)) handled = TtlNoticeEvents.onClick(event.entity, event.target, String(event.hand))
  } catch (err) {
    console.error(`[ttl] notice: envoy click failed: ${err}`)
  }
  if (handled) event.cancel()
})

// The poll starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlNoticeEvents.started = false
ServerEvents.tick(event => {
  if (TtlNoticeEvents.started) return
  TtlNoticeEvents.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlNoticeEvents.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlNoticeEvents.LOOP)) === stamp
  var loop = () => server.scheduleInTicks(TtlNoticeEvents.num(TtlNoticeEvents.part('events').poll_ticks, 200), () => {
    if (!alive()) return
    try {
      if (!server.persistentData.getBoolean(TtlNoticeEvents.HOLD)) TtlNoticeEvents.poll(server)
    } catch (e) {
      console.error(`[ttl] notice: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})
