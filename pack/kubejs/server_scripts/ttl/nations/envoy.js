// priority: 61
// Envoy missions (SO-M1, SOCIETY_RESEARCH M1, ECONOMY_POLITICS_DESIGN §5.10 M1; data design/data/nations.toml [envoy]
// [[envoy.court]]). DIPLOMACY IS A JOURNEY. A member of a nation carries a sealed letter and a gift to a canon court
// (Gazel's throne in Dwargon, the Blumund court, the Lizardmen's chief):
//   `/ttl nation envoy send <court>`  the gift is bought at the court's market (court.gift: a sink, counted as a purchase
//                                     there: the coffer's share, the trade for its prosperity); the letter (sealed paper)
//                                     must reach the court within [envoy] hours. One envoy on the road per nation; a court
//                                     receives a nation's envoy once per cooldown_days.
//   `/ttl nation envoy present`       by a keeper of the court's market (or within court.radius of court.anchor): a Hostile
//                                     soul is not received (the letter stays); Unfriendly or worse fails ("rep too low");
//                                     else p = clamp(base + per_band x (band - neutral) + office (the nation's Envoy office
//                                     counts), 0.05, 0.95), one seeded draw (no reroll). SUCCESS: every member +court.rep with
//                                     the court's faction (TtlEnvoy.repTo: at once, or at the member's next login), the
//                                     nation's envoy standing with that faction for SO-P2 Recognition (recognition.js), the
//                                     nation's FAVOURED TRADE at the court's market for favoured_days (members one band
//                                     better there, market/shop.js +line), a #world-news line. FAILURE: an insult rumour
//                                     (#rumours, no names), the letter is spent.
// The expedition job `envoy` (subs/expedition.js) is the subordinate's version; it gives reputation and standing, not
// favoured trade.
// API: TtlEnvoy.send(server, player, court) · present(server, player) · repTo(server, uuid, faction, n, why) ·
//      favoured(server, player, marketId) -> 0|1 · court(id) · lines(server, key) · mission(server, key, faction, why) (GD-T12b:
//      a watcher's envoy received at home counts as a success; court gifts also seal GD-T12b's court pacts, notice/pacts.js)
// Server persistentData `ttl.envoy` (JSON {seq, open: {nationKey: {id, court, by, name, at, until, rid, item}}, last:
//   {nationKey: {court: ms}}, pend: {uuid: [{f, n, why}]}, log: [{t, key, court, ok, p, u}]}); nation record field
//   `favoured` {market: until ms}.
const TtlEnvoy = {
  KEY: 'ttl.envoy',
  D: 86400000,
  H: 3600000,

  conf() {
    return (TtlData.nations && TtlData.nations.envoy) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  courts() {
    return this.conf().court || []
  },

  court(id) {
    var out = null
    this.courts().forEach(c => { if (String(c.id) === String(id)) out = c })
    return out
  },

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] envoy: state unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    ;['open', 'last', 'pend'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    if (!Array.isArray(v.log)) v.log = []
    v.seq = Number(v.seq || 0)
    return v
  },

  write(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  // ---- reputation for souls who may be offline -----------------------------------------------------------------------

  repTo(server, uuid, faction, n, why) {
    if (!faction || !n || typeof TtlRep === 'undefined') return 0
    var p = TtlSub.online(server, uuid)
    if (p) {
      try {
        TtlRep.add(server, p, String(faction), Number(n), String(why || 'envoy'))
      } catch (e) {
        console.error(`[ttl] envoy: reputation for ${p.username} failed: ${e}`)
      }
      return n
    }
    var v = this.read(server)
    v.pend[String(uuid)] = (v.pend[String(uuid)] || []).concat([{ f: String(faction), n: Number(n), why: String(why || 'envoy') }]).slice(-20)
    this.write(server, v)
    return n
  },

  // Stored reputation is applied at the next login (a stored result, nothing computed: GR2).
  applyPending(server, player) {
    var v = this.read(server)
    var u = TtlLife.uuid(player)
    var list = v.pend[u]
    if (!list || !list.length) return 0
    delete v.pend[u]
    this.write(server, v)
    list.forEach(x => {
      try {
        TtlRep.add(server, player, x.f, x.n, x.why)
      } catch (e) {
        console.error(`[ttl] envoy: pending reputation for ${player.username} failed: ${e}`)
      }
    })
    return list.length
  },

  // ---- the mission -----------------------------------------------------------------------------------------------------

  letterPredicate(o) {
    return `minecraft:paper[minecraft:custom_data={ttl_envoy:"${o.rid}"}]`
  },

  nearCourt(server, player, c) {
    if (c.market) return TtlReq.nearMarket(server, player, null) === String(c.market)
    var a = typeof TtlAnchors !== 'undefined' && c.anchor ? TtlAnchors[String(c.anchor)] : null
    if (!a) return false
    var r = this.num(c.radius, 48)
    return String(player.level.dimension) === 'minecraft:overworld' && Math.abs(player.x - Number(a.x)) <= r && Math.abs(player.z - Number(a.z)) <= r
  },

  send(server, player, courtId) {
    if (TtlLife.phase(player) !== 'life2') throw 'Envoys are sent by souls in their second life.'
    var n = TtlNations.require(server, player)
    var c = this.court(courtId)
    if (!c) throw `No court ${courtId} (${this.courts().map(x => x.id).join(', ')}).`
    var v = this.read(server)
    var open = v.open[n.key]
    if (open && Date.now() <= Number(open.until)) throw `${n.rec.name} has an envoy on the road to ${this.court(open.court) ? this.court(open.court).title : open.court} already.`
    if (open) delete v.open[n.key]
    var last = (v.last[n.key] || {})[c.id]
    var cd = this.num(this.conf().cooldown_days, 7) * this.D
    if (last && Date.now() - Number(last) < cd) throw `${c.title} received your envoy only lately: again in ${Math.ceil((cd - (Date.now() - Number(last))) / this.D)} days.`
    var gift = TtlEcon.amount(c.gift || { silver: 5 })
    if (!TtlEcon.canPay(player, gift)) throw `A fitting gift for ${c.title} costs ${TtlEcon.text(gift)}.`
    if (!TtlEcon.charge(server, player, gift, `envoy:gift:${c.id}`)) throw `A fitting gift for ${c.title} costs ${TtlEcon.text(gift)}.`
    if (c.market) {
      // The gift is bought at the court's own market (§5.10): its coffer keeps its share, the trade counts.
      try {
        var st = TtlMarket.read(server)
        st.coffer[String(c.market)] = Number(st.coffer[String(c.market)] || 0) + Math.floor(gift * Number(TtlShop.set().coffer_pct || 0))
        TtlMarket.write(server, st)
        TtlMarket.sold(server, String(c.market), gift)
      } catch (e) {
        console.error(`[ttl] envoy: the gift's coffer share failed: ${e}`)
      }
    }
    v.seq += 1
    var o = { id: v.seq, court: String(c.id), by: TtlLife.uuid(player), name: String(player.username), at: Date.now(), until: Date.now() + this.num(this.conf().hours, 48) * this.H, rid: `e${v.seq}_${n.key}`.replace(/[^A-Za-z0-9_]/g, '') }
    v.open[n.key] = o
    this.write(server, v)
    var name = TtlSide.snbtText({ text: `Sealed letter of ${n.rec.name}`, italic: false, color: 'gold' })
    var lore = TtlSide.snbtText({ text: `For ${c.title}. Present it there (/ttl nation envoy present).`, italic: true, color: 'gray' })
    TtlCmd.run(server, `give ${player.username} minecraft:paper[minecraft:custom_name=${name},minecraft:lore=[${lore}],minecraft:custom_data={ttl_envoy:"${o.rid}"}] 1`)
    console.info(`[ttl] envoy: ${player.username} of ${n.rec.name} sets out for ${c.id} (gift ${gift} bronze)`)
    player.tell(Text.gold(`You carry ${n.rec.name}'s letter and a gift to ${c.title}. Present it within ${this.num(this.conf().hours, 48)} hours.`))
    return o
  },

  // The chance at a court, or a refusal: {ok, why, p, band}.
  odds(server, player, key, c) {
    var band = TtlRep.band(player, String(c.faction))
    var rank = TtlRep.rank(band)
    if (rank <= 0) return { ok: false, why: 'hostile', band: band, p: 0 }
    if (rank <= 1) return { ok: true, why: 'rep too low', band: band, p: 0 }
    var office = false
    try {
      var h = typeof TtlOffice !== 'undefined' ? TtlOffice.holder(server, key, 'envoy') : null
      office = !!(h && h.counts)
    } catch (e) {
      office = false
    }
    var cf = this.conf()
    var p = this.num(cf.base, 0.5) + this.num(cf.per_band, 0.15) * (rank - 2) + (office ? this.num(cf.office, 0.15) : 0)
    return { ok: true, why: '', band: band, p: Math.max(0.05, Math.min(0.95, p)), office: office }
  },

  present(server, player) {
    var n = TtlNations.require(server, player)
    var v = this.read(server)
    var o = v.open[n.key]
    if (!o) throw `${n.rec.name} has no envoy on the road.`
    var c = this.court(o.court)
    if (Date.now() > Number(o.until)) {
      delete v.open[n.key]
      this.write(server, v)
      TtlCmd.run(server, `clear ${player.username} ${this.letterPredicate(o)} 64`)
      throw 'Too late: the letter\'s seal has lapsed.'
    }
    if (!this.nearCourt(server, player, c)) throw `Present the letter at ${c.title}.`
    if (!(Number(TtlCmd.run(server, `clear ${player.username} ${this.letterPredicate(o)} 0`)) >= 1)) throw 'You do not carry the letter.'
    var od = this.odds(server, player, n.key, c)
    if (!od.ok) throw `${c.title} will not receive you (${TtlRep.title(c.faction)}: ${od.band}).`
    TtlCmd.run(server, `clear ${player.username} ${this.letterPredicate(o)} 1`)
    var forced = TtlBattle.testDraws(server)
    var u = (forced || TtlBattle.draws(server, `envoy:${o.rid}`, 1))[0]
    var won = !od.why && u < od.p
    delete v.open[n.key]
    v.last[n.key] = v.last[n.key] || {}
    v.last[n.key][c.id] = Date.now()
    v.log.push({ t: Date.now(), key: n.key, court: c.id, ok: won, p: Math.round(od.p * 1000) / 1000, u: Math.round(u * 1000) / 1000 })
    v.log = v.log.slice(-40)
    this.write(server, v)
    if (won) this.received(server, n.key, c)
    else this.refused(server, n.key, c, od.why || 'the court was not moved')
    console.info(`[ttl] envoy: ${player.username} of ${n.rec.name} at ${c.id}: ${od.band}, p ${Math.round(od.p * 1000) / 1000}${od.office ? ' (Envoy office)' : ''}, draw ${Math.round(u * 1000) / 1000}${forced ? ' (test)' : ''} -> ${won ? 'received' : `refused (${od.why || 'the draw'})`}`)
    player.tell((won ? Text.gold : Text.red)(won ? `${c.title} receives the envoy of ${n.rec.name}.` : `${c.title} sends your envoy away${od.why ? `: ${od.why}` : ''}.`))
    return won
  },

  received(server, key, c) {
    var all = TtlNations.all(server)
    var rec = all[key]
    var rep = this.num(c.rep, this.num(this.conf().rep, 3))
    var self = this
    TtlNations.membersOf(key).forEach(u => self.repTo(server, String(u), String(c.faction), rep, `envoy to ${c.id}`))
    if (c.market) {
      all = TtlNations.all(server)
      rec = all[key]
      rec.favoured = rec.favoured && typeof rec.favoured === 'object' ? rec.favoured : {}
      rec.favoured[String(c.market)] = Date.now() + this.num(this.conf().favoured_days, 7) * this.D
      TtlNations.save(server, all)
    }
    if (typeof TtlRecognition !== 'undefined') TtlRecognition.envoyStanding(server, key, String(c.faction), 'envoy')
    if (typeof TtlObjectives !== 'undefined') TtlObjectives.count(server, key, 'envoy', 1) // SO-M3
    var line = `The envoy of ${rec.name} is received at ${c.title}.`
    TtlNations.tell(server, key, line)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] envoy: news failed: ${e}`) }
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'treaty', { what: `${line} (+${rep} ${TtlRep.title(c.faction)})` }, {}) } catch (e) { console.error(`[ttl] envoy: ledger line failed: ${e}`) }
  },

  refused(server, key, c, why) {
    var text = String(this.conf().insult || 'They say an envoy was sent away from {court} in disgrace.').replace('{court}', c.title)
    try {
      var ring = TtlRumours.ring(server).concat([{ t: Date.now(), id: 'envoy_insult', text: text }])
      server.persistentData.putString(TtlRumours.KEY, JSON.stringify(ring.slice(-Math.max(5, Number(TtlRumours.conf().ring || 40)))))
      console.info(`[ttl] rumour envoy_insult: ${text}`)
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'rumours', `*${text}*`)
    } catch (e) {
      console.warn(`[ttl] envoy: the insult rumour failed: ${e}`)
    }
    var all = TtlNations.all(server)
    TtlNations.tell(server, key, `Your envoy was turned away from ${c.title} (${why}).`)
    if (typeof TtlAway !== 'undefined') try { TtlAway.noteNation(server, key, 'treaty', { what: `the envoy of ${all[key].name} was turned away from ${c.title}` }, {}) } catch (e) { console.error(`[ttl] envoy: ledger line failed: ${e}`) }
  },

  // GD-T12b (notice/events.js): an envoy of a watcher RECEIVED at home counts as one mission success with `faction`: the
  // nation's envoy standing for SO-P2 Recognition and the SO-M3 objective `envoy` (no journey, so no favoured trade or rep).
  mission(server, key, faction, why) {
    if (faction && typeof TtlRecognition !== 'undefined') TtlRecognition.envoyStanding(server, key, String(faction), 'envoy')
    if (typeof TtlObjectives !== 'undefined') TtlObjectives.count(server, key, 'envoy', 1)
    console.info(`[ttl] envoy: ${TtlNations.nameOfKey(server, key)} counts a mission with ${faction || '-'} (${why || 'received an envoy'})`)
  },

  // market/shop.js +line: one band better at a market where the soul's nation enjoys favoured trade.
  favoured(server, player, marketId) {
    try {
      var n = TtlNations.of(server, player)
      var f = n && n.rec.favoured ? n.rec.favoured[String(marketId)] : 0
      return f && Number(f) > Date.now() ? 1 : 0
    } catch (e) {
      return 0
    }
  },

  lines(server, key) {
    var v = this.read(server)
    var o = v.open[key]
    var rec = TtlNations.all(server)[key] || {}
    var out = []
    if (o) out.push(`  envoy on the road: ${(this.court(o.court) || {}).title || o.court}, ${Math.max(0, Math.ceil((Number(o.until) - Date.now()) / this.H))} h left`)
    var fav = Object.keys(rec.favoured || {}).filter(m => Number(rec.favoured[m]) > Date.now())
    if (fav.length) out.push(`  favoured trade: ${fav.map(m => TtlMarket.title(m)).join(', ')}`)
    return out
  }
}

PlayerEvents.loggedIn(event => {
  try {
    TtlEnvoy.applyPending(event.server, event.player)
  } catch (e) {
    console.error(`[ttl] envoy: pending reputation at login failed: ${e}`)
  }
})
