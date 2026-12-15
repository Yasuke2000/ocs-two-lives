// priority: 62
// Living markets (EP2, ECONOMY_POLITICS_DESIGN §5; data design/data/market.toml [prosperity] [wants] [coffer] [city_bounty]
// [[event]]). Every market (not a roving one: Laplace's stall never moves) keeps a prosperity P of 0-200. Market Day
// (the `shops` step of world_day, order 50 = the market_day slot; also the director event `market_day`, fireable alone)
// recomputes it:
//   P drifts back toward `base` by revert_pct, then + trade_k x ln(1 + bronze spent in its shops / 100) (TtlShop.buy calls
//   TtlMarket.sold) + safety (guild kills in the market's faction region and enemy-camp kills there: + safety_step per
//   safety_per kills, at most safety_cap; economy/guild.js + world/enemies.js +lines) + merit (Public Works merit placed in
//   the region: + 1 per merit_per, at most merit_cap; economy/merit.js +line) + wants filled (+ want_filled each) + the
//   p_per_day of its active market events; clamped to 0-200.
// P drives price (shop.js: x (1 + 0.4 x (100 - P) / 100)), today's stock (base x (0.5 + P / 200)) and the tiers whose
// `prosperity` gate it passes. Bands: Desperate < 50, Struggling < 85, Steady < 115, Thriving < 150, Golden.
// The closed loop (§5.4): coffer_pct of every purchase goes into the market's coffer (shop.js). Each Market Day a market
// posts [wants] per_day wants (goods of its `imports` and of its active events) at want_mult x base, each with a daily cap;
// a soul hands them in at a shopkeeper ("Sell to the city", `/ttl shop wants <shop>`, `/ttl shop sell <shop> <want>`) and is
// paid FROM THE COFFER, never more than it holds (a faucet). A market below [city_bounty] below posts one region-locked
// city bounty (an economy.toml bounty with funded_by = <market>) on the guild board; its pay is booked against the coffer
// (economy/guild.js +line). A coffer over [coffer] cap burns the excess. So a city never pays out more than was spent there.
// Market events ([[event]] famine, monster_wave, market_fair, harvest): a price multiplier per category or good, a P change
// per day, days; started by their triggers on Market Day (famine: a roll on Struggling markets; monster_wave: while
// calamity_rising or blood_moon is active; market_fair: the first Market Day of a month at the best Thriving market) or by
// staff (`/ttl market event <id> [market]`).
// The gazette gets a market section (TtlMarket.gazetteLines), the rumour mill market facts (TtlMarket.rumourFacts), Laplace
// the best want (TtlMarket.bestWant), `/ttl econ` a markets line (TtlMarket.econLine).
//
// Server persistentData `ttl.market` (shared with shop.js; EP2 adds) JSON {p: {market: P}, spent: {market: bronze since the
//   last Market Day}, safety: {faction: kills}, merit: {faction: merit}, filled: {market: n}, wants: {market: [{id, good,
//   price, cap, left}]}, events: {market: [{id, until}]}, city: {bountyId: market}, paid: {market: bronze out this week},
//   inflow: {market: bronze in this week}, wk, lastDay, month}; `ttl.market.log` ring (60) [{t, m, p0, p, why}].
const TtlMarket = {
  LOG: 'ttl.market.log',
  D: 86400000,

  conf() {
    return TtlData.market || {}
  },

  pc() {
    return this.conf().prosperity || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  markets() {
    return (this.conf().market || []).filter(m => !m.roving)
  },

  // SO-S1 hook for EP6 (nation markets, Wave 5): the share of a nation-market sale its coffer keeps, the Steward's
  // `nation_coffer` while that office counts, else `dflt` (EP6's own knob).
  nationCofferShare(server, nationKey, dflt) {
    if (typeof TtlOffice === 'undefined') return dflt
    try {
      return Number(TtlOffice.effect(server, nationKey, 'nation_coffer', dflt))
    } catch (e) {
      console.error(`[ttl] market: office coffer share failed: ${e}`)
      return dflt
    }
  },

  market(id) {
    return TtlShop.market(id)
  },

  read(server) {
    var st = TtlShop.sread(server)
    ;['p', 'spent', 'safety', 'merit', 'filled', 'wants', 'events', 'city', 'paid', 'inflow', 'lvol', 'nation'].forEach(k => { if (!st[k] || typeof st[k] !== 'object') st[k] = {} })
    var wk = TtlEcon.weekKey()
    if (st.wk !== wk) {
      st.wk = wk
      st.paid = {}
      st.inflow = {}
    }
    this.pcache = st.p
    return st
  },

  pcache: {},

  write(server, st) {
    this.pcache = st.p || {}
    TtlShop.swrite(server, st)
  },

  // ---- prosperity ----------------------------------------------------------------------------------------------------

  pOf(st, market) {
    var v = st.p[String(market.id)]
    return v === undefined ? this.num(market.base, 100) : Number(v)
  },

  band(p) {
    var b = this.pc().bands || {}
    if (p < this.num(b.desperate, 50)) return 'Desperate'
    if (p < this.num(b.struggling, 85)) return 'Struggling'
    if (p < this.num(b.steady, 115)) return 'Steady'
    if (p < this.num(b.thriving, 150)) return 'Thriving'
    return 'Golden'
  },

  setP(server, id, p, why) {
    var st = this.read(server)
    var m = this.market(id)
    var p0 = this.pOf(st, m)
    st.p[m.id] = Math.max(0, Math.min(200, Math.round(Number(p) * 10) / 10))
    this.write(server, st)
    this.log(server, m.id, p0, st.p[m.id], why)
    return st.p[m.id]
  },

  log(server, m, p0, p, why) {
    var ring = []
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.LOG)
      ring = raw ? JSON.parse(raw) : []
    } catch (e) {
      ring = []
    }
    ring.push({ t: Date.now(), m: m, p0: p0, p: p, why: why })
    TtlStore.putJSON(server.persistentData, this.LOG, ring.slice(-60))
  },

  // ---- drivers (other packages call these) ---------------------------------------------------------------------------

  // TtlShop.buy: bronze spent in a market's shops (trade driver; also counted as coffer inflow for the econ line).
  sold(server, marketId, bronze) {
    var m = this.market(marketId)
    if (m.roving) return
    var st = this.read(server)
    st.spent[m.id] = Number(st.spent[m.id] || 0) + Number(bronze)
    st.inflow[m.id] = Number(st.inflow[m.id] || 0) + Math.floor(Number(bronze) * Number(TtlShop.set().coffer_pct || 0))
    this.write(server, st)
  },

  // guild.js / enemies.js: kills that made a faction's region safer.
  safety(server, faction, n) {
    if (!faction) return
    var st = this.read(server)
    st.safety[faction] = Number(st.safety[faction] || 0) + Number(n || 1)
    this.write(server, st)
  },

  // merit.js: Public Works merit placed in a faction's region.
  merit(server, faction, n) {
    if (!faction) return
    var st = this.read(server)
    st.merit[faction] = Number(st.merit[faction] || 0) + Number(n || 0)
    this.write(server, st)
  },

  // EP5 (market/lightman.js): a player shop's trade near a canon market (its graph node within [politics.shops]
  // domain_radius) counts for that market's P on Market Day. Returns the market id or ''.
  shopVolume(server, dim, x, z, bronze) {
    if (String(dim) !== TtlLife.OVERWORLD || typeof TtlRoadCharter === 'undefined') return ''
    var nodes = TtlRoadCharter.static().nodes || {}
    var r = this.num((((this.conf().politics || {}).shops) || {}).domain_radius, 96)
    var hit = ''
    var best = r + 1
    this.markets().forEach(m => {
      var nd = nodes[String(m.id)]
      if (!nd) return
      var d = Math.sqrt(Math.pow(Number(nd[0]) - x, 2) + Math.pow(Number(nd[1]) - z, 2))
      if (d <= r && d < best) {
        best = d
        hit = String(m.id)
      }
    })
    if (!hit) return ''
    var st = this.read(server)
    st.lvol[hit] = Number(st.lvol[hit] || 0) + Math.floor(Number(bronze))
    this.write(server, st)
    return hit
  },

  // ---- events --------------------------------------------------------------------------------------------------------

  eventDef(id) {
    var out = null
    ;(this.conf().event || []).forEach(e => { if (String(e.id) === String(id)) out = e })
    return out
  },

  activeEvents(st, marketId) {
    var now = Date.now()
    return (st.events[String(marketId)] || []).filter(e => Number(e.until) > now)
  },

  startEvent(server, id, marketId, days) {
    var def = this.eventDef(id)
    if (!def) throw `no market event ${id} (market.toml [[event]])`
    var st = this.read(server)
    var ids = marketId ? [this.market(marketId).id] : (def.markets && def.markets.length ? def.markets.map(String) : this.markets().map(m => String(m.id)))
    var until = Date.now() + this.num(days, this.num(def.days, 3)) * this.D
    ids.forEach(mid => {
      var list = this.activeEvents(st, mid).filter(e => e.id !== def.id)
      list.push({ id: String(def.id), until: until })
      st.events[mid] = list
    })
    this.write(server, st)
    console.info(`[ttl] market: event ${def.id} at ${ids.join(', ')} until ${new Date(until).toISOString()}`)
    if (def.news && typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', String(def.news).replace('{market}', ids.map(m => this.title(m)).join(', ')))
    return ids
  },

  endEvent(server, id, marketId) {
    var st = this.read(server)
    Object.keys(st.events).forEach(mid => {
      if (marketId && mid !== String(marketId)) return
      st.events[mid] = (st.events[mid] || []).filter(e => e.id !== String(id))
    })
    this.write(server, st)
  },

  // TtlShop.eventFn: the product of the active events' multipliers for the good (by good id, else by category).
  eventMult(server, market, good) {
    var st = this.read(server)
    var mult = 1
    var self = this
    this.activeEvents(st, market.id).forEach(e => {
      var def = self.eventDef(e.id)
      if (!def) return
      var m = def.mult || {}
      if (m[good.id] !== undefined) mult *= Number(m[good.id])
      else if (m[good.category] !== undefined) mult *= Number(m[good.category])
      else if (m.all !== undefined) mult *= Number(m.all)
    })
    return mult
  },

  // ---- wants (sell to the city) --------------------------------------------------------------------------------------

  wantGoods(st, market) {
    var self = this
    var cats = (market.imports || []).map(String)
    var extra = []
    this.activeEvents(st, market.id).forEach(e => ((self.eventDef(e.id) || {}).wants || []).forEach(g => extra.push(String(g))))
    if (typeof TtlPolitics !== 'undefined' && this.srv) try { if (TtlPolitics.warActive(this.srv)) TtlPolitics.warGoods().forEach(c => { if (cats.indexOf(c) < 0) cats.push(c) }) } catch (e) { console.error(`[ttl] market: war wants failed: ${e}`) } // EP5: war demand
    var goods = (TtlShop.conf().good || []).filter(g => !g.kind && (cats.indexOf(String(g.category)) >= 0 || extra.indexOf(String(g.id)) >= 0) && Number(g.tier) <= this.num((this.conf().wants || {}).max_tier, 2))
    return { goods: goods, extra: extra }
  },

  srv: null,

  rollWants(server, st, market) {
    this.srv = server
    var w = this.conf().wants || {}
    var pool = this.wantGoods(st, market)
    var list = pool.goods.slice()
    var out = []
    var n = this.num(w.per_day, 3)
    var lo = this.num(w.min_mult, 1.2)
    var hi = this.num(w.max_mult, 2.0)
    var p = this.pOf(st, market)
    while (out.length < n && list.length) {
      var g = list.splice(Math.floor(Math.random() * list.length), 1)[0]
      // Scarcer when the market struggles; event goods (a famine's grain) pay the most.
      var mult = lo + (hi - lo) * Math.max(0, Math.min(1, (115 - p) / 115))
      if (pool.extra.indexOf(String(g.id)) >= 0) mult = hi
      var price = Math.max(1, Math.round(TtlEcon.amount(g.base) * mult))
      out.push({ id: `w${out.length + 1}`, good: String(g.id), price: price, cap: this.num(w.cap, 8), left: this.num(w.cap, 8) })
    }
    st.wants[market.id] = out
  },

  // The wants a shop's keeper takes (its market's), with a reason when none.
  wantsOf(server, shopId) {
    var shop = TtlShop.shop(shopId)
    return (this.read(server).wants[String(shop.market)] || [])
  },

  // Hand in one unit (the good's count of its item) of a want: paid from the coffer. Returns {ok, error, paid}.
  sell(server, player, shopId, wantId) {
    var shop = TtlShop.shop(shopId)
    if (!shop.buys) return { ok: false, error: `${shop.title} buys nothing.` }
    var r = TtlShop.shopRefusal(server, player, shop)
    if (r) return { ok: false, error: r }
    if (!TtlShop.near(server, player, shopId)) return { ok: false, error: `You must stand by the ${shop.title} to sell.` }
    var st = this.read(server)
    var mid = String(shop.market)
    var want = null
    ;(st.wants[mid] || []).forEach(w => { if (w.id === String(wantId)) want = w })
    if (!want) return { ok: false, error: 'The city does not want that today.' }
    if (Number(want.left) <= 0) return { ok: false, error: 'The city has enough of that for today.' }
    var coffer = Number(st.coffer[mid] || 0)
    if (coffer < Number(want.price)) return { ok: false, error: 'The city coffer is empty: come back after the next Market Day.' }
    var good = TtlShop.good(want.good)
    var count = Number(good.count || 1)
    var name = String(player.username)
    if (TtlCmd.run(server, `clear ${name} ${good.item} 0`) < count) return { ok: false, error: `You need ${count}x ${TtlShop.itemName(good)}.` }
    if (!(TtlCmd.run(server, `clear ${name} ${good.item} ${count}`) >= count)) return { ok: false, error: 'The goods could not be taken.' }
    st = this.read(server)
    st.wants[mid].forEach(w => { if (w.id === want.id) w.left = Number(w.left) - 1 })
    st.coffer[mid] = Number(st.coffer[mid] || 0) - Number(want.price)
    st.paid[mid] = Number(st.paid[mid] || 0) + Number(want.price)
    st.filled[mid] = Number(st.filled[mid] || 0) + 1
    this.write(server, st)
    TtlEcon.pay(server, player, Number(want.price), `want:${mid}:${good.id}`)
    if (typeof TtlObjectives !== 'undefined') TtlObjectives.countPlayer(server, player, 'wants', 1) // SO-M3
    console.info(`[ttl] market: ${name} sold ${good.id} to ${mid} for ${want.price} bronze (coffer ${st.coffer[mid]})`)
    if (typeof TtlBook !== 'undefined') TtlBook.mark(player, 'trade', 'want') // chapter 25
    return { ok: true, paid: Number(want.price) }
  },

  wantsMenu(server, player, shopId) {
    var shop = TtlShop.shop(shopId)
    if (!shop.buys) throw `${shop.title} buys nothing.`
    var r = TtlShop.shopRefusal(server, player, shop)
    if (r) throw r
    if (!TtlShop.near(server, player, shopId)) throw `You must stand by the ${shop.title} to sell.`
    var st = this.read(server)
    var mid = String(shop.market)
    var coffer = Number(st.coffer[mid] || 0)
    var items = [{ slot: 4, item: 'minecraft:gold_ingot', name: `The ${this.title(mid)} coffer`, color: '#FDC300', lore: [`Holds ${TtlEcon.text(coffer) || 'nothing'}`, 'The city pays only from what was spent here.'] }]
    var slot = 9
    ;(st.wants[mid] || []).forEach(w => {
      var good = TtlShop.good(w.good)
      var why = Number(w.left) <= 0 ? 'Enough for today' : coffer < Number(w.price) ? 'The coffer is empty' : ''
      var e = { slot: slot++, item: String(good.item), name: TtlShop.itemName(good), color: why ? '#777777' : '#2ECC71', lore: [`Pays ${TtlEcon.text(w.price)}`, `${w.left} of ${w.cap} still wanted today`] }
      if (why) e.lore.push(why)
      else e.command = `ttl shop sell ${shop.id} ${w.id}`
      items.push(e)
    })
    if (slot === 9) items.push({ slot: 22, item: 'minecraft:barrier', name: 'The city wants nothing today', color: '#777777', lore: [] })
    items.push({ slot: 49, item: 'minecraft:arrow', name: 'Back to the wares', color: '#FFFFFF', lore: [], command: `ttl shop open ${shop.id}` })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: `${shop.title}: sell to the city`, rows: 6, items: items })}`)
    return items.length
  },

  // ---- city bounties -------------------------------------------------------------------------------------------------

  postCityBounties(server, st) {
    if (typeof TtlGuild === 'undefined') return
    var below = this.num((this.conf().city_bounty || {}).below, 85)
    var self = this
    st.city = {}
    this.markets().forEach(m => {
      if (self.pOf(st, m) >= below) return
      var pool = TtlGuild.bounties().filter(b => String(b.funded_by || '') === String(m.id))
      if (!pool.length) return
      var b = pool[Math.floor(Math.random() * pool.length)]
      try {
        TtlGuild.post(server, String(b.id))
        st.city[String(b.id)] = String(m.id)
        console.info(`[ttl] market: ${m.id} posts the city bounty ${b.id}`)
      } catch (e) {
        console.warn(`[ttl] market: city bounty ${b.id} not posted: ${e}`)
      }
    })
  },

  // economy/guild.js complete (+line): a city bounty's pay is booked against its market's coffer (never below 0).
  cityPaid(server, bountyId, bronze) {
    var st = this.read(server)
    var b = TtlGuild.find(bountyId)
    var mid = b && b.funded_by ? String(b.funded_by) : st.city[String(bountyId)]
    if (!mid) return 0
    var take = Math.min(Number(st.coffer[mid] || 0), Number(bronze))
    st.coffer[mid] = Number(st.coffer[mid] || 0) - take
    st.paid[mid] = Number(st.paid[mid] || 0) + take
    this.write(server, st)
    console.info(`[ttl] market: city bounty ${bountyId} paid ${take} of ${bronze} bronze from the ${mid} coffer`)
    return take
  },

  // GD-T13a (quests/requests.js): a city order is paid out of the coffer, never more than it holds. Returns what was taken.
  cofferPay(server, marketId, bronze) {
    var st = this.read(server)
    var mid = String(this.market(marketId).id)
    var take = Math.max(0, Math.min(Number(st.coffer[mid] || 0), Math.floor(Number(bronze))))
    st.coffer[mid] = Number(st.coffer[mid] || 0) - take
    st.paid[mid] = Number(st.paid[mid] || 0) + take
    this.write(server, st)
    return take
  },

  // ---- Market Day ----------------------------------------------------------------------------------------------------

  title(id) {
    try {
      var m = TtlShop.find((TtlData.market || {}).market, id) // EP7: a market's own `title` (Sainte-Malukshure, Dwarf Village)
      if (m && m.title) return String(m.title)
      return TtlShop.cap(String(id))
    } catch (e) {
      return String(id)
    }
  },

  autoEvents(server, st) {
    var self = this
    var now = new Date()
    // monster_wave while a calamity or a blood moon is active, in every market.
    var wave = ['calamity_rising', 'blood_moon'].some(id => {
      try {
        return TtlEvents.isActive(server, id)
      } catch (e) {
        return false
      }
    })
    if (wave && this.eventDef('monster_wave')) this.markets().forEach(m => { if (!self.activeEvents(st, m.id).some(e => e.id === 'monster_wave')) self.queue.push(['monster_wave', m.id]) })
    // famine: a roll on Struggling markets.
    var fam = this.eventDef('famine')
    if (fam) this.markets().forEach(m => {
      var b = self.band(self.pOf(st, m))
      if ((b === 'Struggling' || b === 'Desperate') && Math.random() < self.num(fam.chance, 0.1) && !self.activeEvents(st, m.id).some(e => e.id === 'famine')) self.queue.push(['famine', m.id])
    })
    // market_fair: the first Market Day of a month, at the best Thriving market.
    var month = `${now.getUTCFullYear()}-${now.getUTCMonth() + 1}`
    if (this.eventDef('market_fair') && st.month !== month) {
      st.month = month
      var best = null
      this.markets().forEach(m => {
        var p = self.pOf(st, m)
        if (p >= self.num((self.pc().bands || {}).steady, 115) && (!best || p > best.p)) best = { id: m.id, p: p }
      })
      if (best) this.queue.push(['market_fair', best.id])
    }
  },

  queue: [],

  marketDay(server, why) {
    var st = this.read(server)
    var pc = this.pc()
    var self = this
    var day = TtlDay.index(Date.now())
    var changes = []
    this.markets().forEach(m => {
      var mid = String(m.id)
      var base = self.num(m.base, 100)
      var p0 = self.pOf(st, m)
      var p = p0 + (base - p0) * self.num(pc.revert_pct, 0.1)
      p += self.num(pc.trade_k, 3) * Math.log(1 + Number(st.spent[mid] || 0) / 100)
      var fac = String(m.faction || '')
      if (fac) {
        p += Math.min(self.num(pc.safety_cap, 5), Math.floor(Number(st.safety[fac] || 0) / self.num(pc.safety_per, 10)) * self.num(pc.safety_step, 0.5))
        p += Math.min(self.num(pc.merit_cap, 4), Math.floor(Number(st.merit[fac] || 0) / self.num(pc.merit_per, 100)))
      }
      p += self.num(pc.want_filled, 1) * Number(st.filled[mid] || 0)
      if (Number(st.lvol[mid] || 0) > 0) p += Math.log(1 + Number(st.lvol[mid]) / self.num((((self.conf().politics || {}).shops) || {}).volume_div, 200)) // EP5: player shops nearby
      self.activeEvents(st, mid).forEach(e => { p += self.num((self.eventDef(e.id) || {}).p_per_day, 0) })
      p = Math.max(0, Math.min(200, Math.round(p * 10) / 10))
      st.p[mid] = p
      st.events[mid] = self.activeEvents(st, mid)
      var cap = TtlEcon.amount((self.conf().coffer || {}).cap || { gold: 50 })
      if (Number(st.coffer[mid] || 0) > cap) {
        console.info(`[ttl] market: ${mid} coffer over the cap, ${Number(st.coffer[mid]) - cap} bronze burned`)
        st.coffer[mid] = cap
      }
      changes.push(`${mid} ${p0}->${p}`)
      self.log(server, mid, p0, p, why || 'market_day')
      if (p >= 150 && p0 < 150) {
        try {
          TtlNews.post(server, 'world_news', `The markets of ${self.title(mid)} overflow.`)
        } catch (e) {
          console.warn(`[ttl] market: golden news failed: ${e}`)
        }
      }
    })
    if (typeof TtlPolitics !== 'undefined') try { TtlPolitics.tithe(server, st) } catch (e) { console.error(`[ttl] market: holy tithe failed: ${e}`) } // EP5: the Church's tithe
    st.spent = {}
    st.lvol = {}
    st.safety = {}
    st.merit = {}
    st.filled = {}
    st.lastDay = day
    this.queue = []
    this.autoEvents(server, st)
    this.write(server, st)
    var q = this.queue.slice()
    this.queue = []
    q.forEach(e => {
      try {
        self.startEvent(server, e[0], e[1])
      } catch (err) {
        console.warn(`[ttl] market: event ${e[0]} at ${e[1]} not started: ${err}`)
      }
    })
    st = this.read(server)
    this.markets().forEach(m => self.rollWants(server, st, m))
    this.postCityBounties(server, st)
    this.write(server, st)
    TtlShop.restock(server)
    try {
      TtlNationMarket.day(server, why).forEach(c => changes.push(c)) // EP6: nation markets
    } catch (e) {
      console.error(`[ttl] market: nation markets failed: ${e}`)
    }
    console.info(`[ttl] market: Market Day (${why}): ${changes.join(', ')}`)
    return changes
  },

  // ---- read-outs -----------------------------------------------------------------------------------------------------

  headerLines(server, market) {
    var st = this.read(server)
    var ev = this.activeEvents(st, market.id).map(e => (this.eventDef(e.id) || {}).label || e.id)
    var out = [`Prosperity ${Math.round(this.pOf(st, market))} (${this.band(this.pOf(st, market))})`]
    if (ev.length) out.push(`Now: ${ev.join(', ')}`)
    return out
  },

  // The best want across markets for Laplace's market rumour: {market, price, item} or null.
  bestWant(server) {
    var st = this.read(server)
    var best = null
    var self = this
    Object.keys(st.wants).forEach(mid => (st.wants[mid] || []).forEach(w => {
      if (Number(w.left) <= 0 || (best && Number(w.price) <= best.n)) return
      var good = TtlShop.good(w.good)
      best = { market: self.title(mid), price: TtlEcon.text(w.price), item: TtlShop.itemName(good), n: Number(w.price) }
    }))
    return best
  },

  // The gazette's market section: top and bottom markets with bands, the biggest want, active events.
  gazetteLines(server) {
    var st = this.read(server)
    var self = this
    var rows = this.markets().map(m => ({ id: m.id, p: self.pOf(st, m) })).sort((a, b) => b.p - a.p)
    if (!rows.length) return []
    var out = ['**Markets**']
    rows.forEach(r => out.push(`- ${self.title(r.id)}: ${self.band(r.p)} (${Math.round(r.p)})`))
    var w = this.bestWant(server)
    if (w) out.push(`Biggest want: ${w.item} in ${w.market}, ${w.price}.`)
    var ev = []
    Object.keys(st.events).forEach(mid => self.activeEvents(st, mid).forEach(e => ev.push(`${(self.eventDef(e.id) || {}).label || e.id} in ${self.title(mid)}`)))
    if (ev.length) out.push(`Now: ${ev.join(', ')}.`)
    return out
  },

  // world/rumours.js facts (+line): market_dear (a Struggling or Desperate market), market_golden, famine.
  rumourFacts(server, add) {
    var st = this.read(server)
    var self = this
    this.markets().forEach(m => {
      var b = self.band(self.pOf(st, m))
      if (b === 'Struggling' || b === 'Desperate') add('market_dear', { market: self.title(m.id) })
      if (b === 'Golden') add('market_golden', { market: self.title(m.id) })
      if (self.activeEvents(st, m.id).some(e => e.id === 'famine')) add('famine', { market: self.title(m.id) })
    })
  },

  // `/ttl econ` (economy/sinks.js report +line): coffers in and out this week.
  econLine(server) {
    var st = this.read(server)
    var inflow = 0
    var paid = 0
    var held = 0
    Object.keys(st.inflow).forEach(k => { inflow += Number(st.inflow[k]) })
    Object.keys(st.paid).forEach(k => { paid += Number(st.paid[k]) })
    Object.keys(st.coffer).forEach(k => { held += Number(st.coffer[k]) })
    return `markets: ${inflow} bronze into coffers this week, ${paid} paid out (wants, city bounties), ${held} held`
  },

  lines(server) {
    var st = this.read(server)
    var self = this
    return this.markets().map(m => {
      var ev = self.activeEvents(st, m.id).map(e => e.id)
      return `${m.id}: P ${self.pOf(st, m)} (${self.band(self.pOf(st, m))}), coffer ${Number(st.coffer[m.id] || 0)}, spent ${Number(st.spent[m.id] || 0)}, wants ${(st.wants[m.id] || []).map(w => `${w.id}=${w.good}@${w.price}x${w.left}`).join(' ') || '-'}${ev.length ? `, events ${ev.join(',')}` : ''}`
    })
  }
}

// ---- Nation markets (EP6, ECONOMY_POLITICS_DESIGN §6.3, §5.6; knobs market.toml [nation_market]) ----------------------
// A nation of rank min_rank+ founds its market at a registered Market Hall (settle.toml market_hall): `/ttl nation market
// found` (the owner, at a Build Desk of the hall's settlement; found_cost from the treasury, a sink). The market is the node
// `n:<nation>` of the road graph (life/road_charter.js +line) at the hall's centre, with its own P (0-200), recomputed on
// Market Day (TtlNationMarket.day, the end of TtlMarket.marketDay): toward base_offset + the settlement's happiness by
// revert_pct, + trade_k x ln(1 + Lightman trade volume in the nation's claims / volume_div) (market/lightman.js), + link_p
// per canon market reached by road (cap link_cap), + war_p at war, + debuff_p[upkeep debuff stage]. Reaching dues_links
// canon markets by road brings a CARAVAN VISIT each Market Day: + visit_p and dues per canon market reached (a faucet booked
// `dues:<nation>`, capped at dues_cap a week): the coffer keeps coffer_pct (the Steward's nation_coffer through
// TtlMarket.nationCofferShare), the treasury gets the rest. The coffer pays trade-pact income (EP5) and an owner may fund it
// from the treasury (`/ttl nation market fund <bronze>`, a transfer). P adds to the nation's value (P / value_div, +
// golden_value when Golden) and scales its upkeep (nations.js +lines). A market whose hall is no longer registered closes.
// Record: `ttl.market` (TtlMarket.read) .nation = {nationKey: {p, coffer, s (settlement n), b (building b), at: [x, z],
//   founded, vol, links, dues, wk, visits, test: [node]}}; its P log rows use the market id `n:<nation>`.
const TtlNationMarket = {
  conf() {
    return TtlMarket.conf().nation_market || {}
  },

  num(v, d) {
    return TtlMarket.num(v, d)
  },

  all(server) {
    return TtlMarket.read(server).nation
  },

  of(server, key) {
    return key ? this.all(server)[String(key)] || null : null
  },

  // The hall a record stands on: {s, b} or null (the building was unregistered or the settlement is gone).
  hallOf(server, key, r) {
    if (r.fixture) return { s: { n: 0, happiness: 50 }, b: null } // the test hook's fixture market (no settlement)
    if (typeof TtlSettle === 'undefined') return null
    var type = String(this.conf().building || 'market_hall')
    var out = null
    TtlSettle.of(server, key).forEach(s => (s.buildings || []).forEach(b => {
      if (!out && String(b.type) === type && Number(s.n) === Number(r.s) && Number(b.b) === Number(r.b)) out = { s: s, b: b }
    }))
    return out
  },

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  // {nationKey: [x, z]} of every nation market (life/road_charter.js graph +line).
  nodes(server) {
    var all = this.all(server)
    var out = {}
    Object.keys(all).forEach(k => { if (Array.isArray(all[k].at)) out[k] = all[k].at })
    return out
  },

  // Graph nodes this market reaches by road (and the test hook's links).
  reached(server, key) {
    var r = this.of(server, key)
    if (!r) return []
    var out = []
    try {
      if (typeof TtlRoadCharter !== 'undefined') Object.keys(TtlRoadCharter.reach(server, `n:${key}`)).forEach(n => { if (n !== `n:${key}` && (n.indexOf('m:') === 0 || n.indexOf('n:') === 0)) out.push(n) })
    } catch (e) {
      console.warn(`[ttl] market: nation market roads unreadable: ${e}`)
    }
    ;(r.test || []).forEach(n => { if (out.indexOf(String(n)) < 0) out.push(String(n)) })
    return out
  },

  // Canon markets reached by road.
  links(server, key) {
    return this.reached(server, key).filter(n => n.indexOf('m:') === 0).length
  },

  // Two nation markets joined by road (either side's test links count).
  linked(server, a, b) {
    if (!this.of(server, a) || !this.of(server, b)) return false
    return this.reached(server, a).indexOf(`n:${b}`) >= 0 || this.reached(server, b).indexOf(`n:${a}`) >= 0
  },

  cofferShare(server, key) {
    return Number(TtlMarket.nationCofferShare(server, key, this.num(this.conf().coffer_pct, 0.4)))
  },

  found(server, player) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: nation markets are for souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var c = this.conf()
    if (this.of(server, nat.key)) throw `exists: ${nat.rec.name} already has its market`
    if (this.rankIndex(nat.rec.rank) < this.rankIndex(c.min_rank || 'town')) throw `rank: a nation market needs a nation of rank ${c.min_rank || 'town'} (${nat.rec.name} is a ${nat.rec.rank})`
    var at = TtlSettle.deskAt(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var type = String(c.building || 'market_hall')
    var hall = null
    ;(at.s.buildings || []).forEach(b => { if (!hall && String(b.type) === type) hall = b })
    if (!hall) throw `hall: ${at.s.name} has no registered Market Hall (/ttl settle register ${type} <box>)`
    var cost = TtlEcon.amount(c.found_cost || { gold: 20 })
    var all = TtlNations.all(server)
    if (Number(all[nat.key].treasury || 0) < cost) throw `funds: a market charter costs ${TtlEcon.text(cost)} from the treasury`
    all[nat.key].treasury = Number(all[nat.key].treasury || 0) - cost
    TtlNations.save(server, all)
    if (cost > 0) TtlEcon.note(server, 'sink', cost, 'nation_market:found')
    var st = TtlMarket.read(server)
    var box = hall.box
    var p = this.num(c.base_offset, 50) + Number(at.s.happiness || 50)
    st.nation[nat.key] = { p: p, coffer: 0, s: Number(at.s.n), b: Number(hall.b), at: [Math.floor((box[0] + box[3]) / 2), Math.floor((box[2] + box[5]) / 2)], founded: Date.now(), vol: 0, links: 0, dues: 0, wk: TtlEcon.weekKey(), visits: 0, test: [] }
    TtlMarket.write(server, st)
    var line = `${nat.rec.name} opens its market at ${at.s.name}.`
    console.info(`[ttl] market: ${line} (P ${p}, by ${player.username})`)
    TtlNations.tell(server, nat.key, line)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', line) } catch (e) { console.warn(`[ttl] market: news failed: ${e}`) }
    try {
      TtlNations.value(server, nat.key)
    } catch (e) {
      console.error(`[ttl] market: value refresh failed: ${e}`)
    }
    return st.nation[nat.key]
  },

  close(server, player) {
    var nat = TtlNations.requireOwner(server, player)
    var st = TtlMarket.read(server)
    if (!st.nation[nat.key]) throw `none: ${nat.rec.name} has no market`
    delete st.nation[nat.key]
    TtlMarket.write(server, st)
    console.info(`[ttl] market: ${nat.rec.name} closed its market (${player.username})`)
  },

  // The owner moves bronze from the treasury into the market's coffer (a transfer).
  fund(server, player, bronze) {
    var nat = TtlNations.requireOwner(server, player)
    var n = Math.floor(Number(bronze))
    if (!(n > 0)) throw 'amount: fund it with some bronze'
    var st = TtlMarket.read(server)
    var r = st.nation[nat.key]
    if (!r) throw `none: ${nat.rec.name} has no market`
    var all = TtlNations.all(server)
    if (Number(all[nat.key].treasury || 0) < n) throw `funds: the treasury holds ${TtlEcon.text(Number(all[nat.key].treasury || 0)) || 'nothing'}`
    var room = Math.max(0, TtlEcon.amount(this.conf().coffer_cap || { gold: 50 }) - Number(r.coffer || 0))
    n = Math.min(n, room)
    if (n <= 0) throw 'full: the market coffer is at its cap'
    all[nat.key].treasury = Number(all[nat.key].treasury || 0) - n
    TtlNations.save(server, all)
    r.coffer = Number(r.coffer || 0) + n
    TtlMarket.write(server, st)
    return n
  },

  // EP5 trade-pact income: takes up to `want` from the coffer; returns what it took.
  cofferTake(server, key, want) {
    var st = TtlMarket.read(server)
    var r = st.nation[String(key)]
    if (!r) return 0
    var n = Math.max(0, Math.min(Number(r.coffer || 0), Math.floor(Number(want))))
    r.coffer = Number(r.coffer || 0) - n
    TtlMarket.write(server, st)
    return n
  },

  // market/lightman.js: trade at a stall in the nation's claims. True when it has a market.
  volume(server, key, bronze) {
    var st = TtlMarket.read(server)
    var r = st.nation[String(key)]
    if (!r) return false
    r.vol = Number(r.vol || 0) + Math.floor(Number(bronze))
    TtlMarket.write(server, st)
    return true
  },

  atWar(server, key) {
    var rec = TtlNations.all(server)[key]
    return !!rec && (rec.wars || []).some(w => {
      try {
        return TtlNations.atWar(server, key, w.with)
      } catch (e) {
        return false
      }
    })
  },

  // Market Day for every nation market: P, the caravan visit and its dues. Returns ["n:<key> p0->p"].
  day(server, why) {
    var c = this.conf()
    var st = TtlMarket.read(server)
    var nations = TtlNations.all(server)
    var self = this
    var out = []
    var wk = TtlEcon.weekKey()
    var notes = []
    Object.keys(st.nation).forEach(key => {
      var r = st.nation[key]
      if (!nations[key]) {
        delete st.nation[key]
        return
      }
      var hall = self.hallOf(server, key, r)
      if (!hall) {
        delete st.nation[key]
        notes.push([key, 'its Market Hall is no longer registered: the nation market is closed'])
        console.info(`[ttl] market: the nation market of ${nations[key].name} closed (no Market Hall)`)
        return
      }
      if (r.wk !== wk) {
        r.wk = wk
        r.dues = 0
      }
      var p0 = Number(r.p)
      var base = self.num(c.base_offset, 50) + Number(hall.s.happiness || 50)
      var p = p0 + (base - p0) * self.num(c.revert_pct, 0.1)
      p += self.num(c.trade_k, 3) * Math.log(1 + Number(r.vol || 0) / self.num(c.volume_div, 200))
      var links = self.links(server, key)
      p += Math.min(self.num(c.link_cap, 12), links * self.num(c.link_p, 3))
      if (self.atWar(server, key)) p += self.num(c.war_p, -2)
      var dp = c.debuff_p || [0, -2, -4]
      p += self.num(dp[Math.max(0, Math.min(dp.length - 1, Number(nations[key].debuff || 0)))], 0)
      if (links >= self.num(c.dues_links, 2)) {
        p += self.num(c.visit_p, 2)
        var dues = Math.max(0, Math.min(links * TtlEcon.amount(c.dues || { bronze: 20 }), TtlEcon.amount(c.dues_cap || { gold: 5 }) - Number(r.dues || 0)))
        if (dues > 0) {
          var keep = Math.floor(dues * self.cofferShare(server, key))
          var room = Math.max(0, TtlEcon.amount(c.coffer_cap || { gold: 50 }) - Number(r.coffer || 0))
          keep = Math.min(keep, room)
          r.coffer = Number(r.coffer || 0) + keep
          r.dues = Number(r.dues || 0) + dues
          var nall = TtlNations.all(server)
          nall[key].treasury = Number(nall[key].treasury || 0) + (dues - keep)
          TtlNations.save(server, nall)
          TtlEcon.note(server, 'faucet', dues, `dues:${key}`)
          notes.push([key, `a caravan stopped at the market: ${TtlEcon.text(dues)} in trade dues (${TtlEcon.text(keep) || 'nothing'} to the market coffer)`])
          console.info(`[ttl] market: a caravan visits the nation market of ${nations[key].name}: ${dues} bronze dues (${keep} to its coffer)`)
        }
        r.visits = Number(r.visits || 0) + 1
      }
      p = Math.max(0, Math.min(200, Math.round(p * 10) / 10))
      r.p = p
      r.vol = 0
      r.links = links
      out.push(`n:${key} ${p0}->${p}`)
      TtlMarket.log(server, `n:${key}`, p0, p, why || 'market_day')
    })
    TtlMarket.write(server, st)
    notes.forEach(n => {
      try {
        if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, n[0], 'market', { place: (nations[n[0]] || {}).name || n[0], what: n[1] }, { key: `nmarket:${TtlDay.index(Date.now())}` })
      } catch (e) {
        console.error(`[ttl] market: nation market ledger line failed: ${e}`)
      }
    })
    return out
  },

  // nations.js valueParts +line: P / value_div (+ golden_value when Golden).
  valueOf(server, key) {
    var r = this.of(server, key)
    if (!r) return 0
    var c = this.conf()
    return Math.round(Number(r.p) / this.num(c.value_div, 10) + (TtlMarket.band(Number(r.p)) === 'Golden' ? this.num(c.golden_value, 5) : 0))
  },

  // nations.js upkeep +line: upkeep x (1 - upkeep_k x (P - 100) / 100), clamped.
  upkeepMult(server, key) {
    var r = this.of(server, key)
    if (!r) return 1
    var c = this.conf()
    var m = 1 - this.num(c.upkeep_k, 0.2) * (Number(r.p) - 100) / 100
    return Math.round(Math.max(this.num(c.upkeep_min, 0.8), Math.min(this.num(c.upkeep_max, 1.1), m)) * 1000) / 1000
  },

  lines(server, key) {
    var r = this.of(server, key)
    if (!r) return ['  market: none (a town with a registered Market Hall: the owner opens one with /ttl nation market found)']
    return [`  market: P ${Math.round(Number(r.p))} (${TtlMarket.band(Number(r.p))}) · coffer ${TtlEcon.text(Number(r.coffer || 0)) || '0 bronze'} · road links to ${r.links || 0} canon market${Number(r.links) === 1 ? '' : 's'} · dues this week ${TtlEcon.text(Number(r.dues || 0)) || 'none'} · upkeep x${this.upkeepMult(server, key)}`]
  }
}

// Players: /ttl nation market                    your nation's market
//          /ttl nation market found | close | fund <bronze>     the owner (found: at a Build Desk of the Market Hall's settlement)
// Ops:     /ttl nation market test <player> link <node> | unlink | p <n> | coffer <n> | volume <bronze> | day | fixture | drop
//          /ttl nation market expect <player> node yes|no | p <n> | p_min <n> | coffer <n> | links <n> | dues <n> | value <n> |
//                                     upkeep <mult> | linked <otherPlayer> yes|no | tryfound ok|<reason>
//          (<node> = m:<market>, or the name of another nation's member for that nation's market)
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
      console.info(`[ttl] market: command refused: ${e}`)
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
      console.info(`[ttl] market: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])
  var keyOf = (s, name) => {
    var n = TtlNations.of(s, who(s, name))
    if (!n) throw `${name} is in no nation`
    return n.key
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var key = keyOf(s, a[0])
    var st = TtlMarket.read(s)
    if (a[1] === 'fixture') { // a market without a hall or a rank check (the politics test: two nation markets on one platform)
      var fp = who(s, a[0])
      st.nation[key] = { p: 100, coffer: 0, s: 0, b: 0, at: [Math.floor(fp.getX()), Math.floor(fp.getZ())], founded: Date.now(), vol: 0, links: 0, dues: 0, wk: TtlEcon.weekKey(), visits: 0, test: [], fixture: 1 }
      TtlMarket.write(s, st)
      say(ctx, `market: nation test fixture done`)
      return 1
    }
    if (a[1] === 'drop') {
      delete st.nation[key]
      TtlMarket.write(s, st)
      say(ctx, `market: nation test drop done`)
      return 1
    }
    var r = st.nation[key]
    if (!r) throw `${a[0]}'s nation has no market`
    if (a[1] === 'link') {
      var node = a[2].indexOf('m:') === 0 ? a[2] : `n:${keyOf(s, a[2])}`
      r.test = (r.test || []).filter(n => n !== node).concat([node])
    } else if (a[1] === 'unlink') r.test = []
    else if (a[1] === 'p') r.p = Number(a[2])
    else if (a[1] === 'coffer') r.coffer = Math.max(0, Math.floor(Number(a[2])))
    else if (a[1] === 'volume') r.vol = Number(r.vol || 0) + Math.floor(Number(a[2]))
    else if (a[1] !== 'day') throw 'nation market test <player> link <node> | unlink | p <n> | coffer <n> | volume <bronze> | day | fixture | drop'
    TtlMarket.write(s, st)
    if (a[1] === 'day') TtlNationMarket.day(s, 'test')
    say(ctx, `market: nation test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var n = TtlNations.of(s, p)
    var key = n ? n.key : ''
    var r = TtlNationMarket.of(s, key)
    var want = a[a.length - 1]
    var got
    var ok = null
    if (a[1] === 'node') {
      var g = typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.graph(s) : { nodes: {} }
      got = r && g.nodes[`n:${key}`] ? 'yes' : 'no'
    } else if (a[1] === 'p') got = String(r ? Math.round(Number(r.p)) : 0)
    else if (a[1] === 'p_min') {
      got = String(r ? Number(r.p) : 0)
      ok = Number(got) >= Number(want)
    } else if (a[1] === 'coffer') got = String(r ? Number(r.coffer || 0) : 0)
    else if (a[1] === 'links') got = String(r ? TtlNationMarket.links(s, key) : 0)
    else if (a[1] === 'dues') got = String(r ? Number(r.dues || 0) : 0)
    else if (a[1] === 'value') got = String(TtlNationMarket.valueOf(s, key))
    else if (a[1] === 'upkeep') {
      var m = TtlNationMarket.upkeepMult(s, key)
      got = String(m)
      ok = Math.abs(m - Number(want)) < 0.001
    } else if (a[1] === 'linked') got = TtlNationMarket.linked(s, key, keyOf(s, a[2])) ? 'yes' : 'no'
    else if (a[1] === 'tryfound') {
      try {
        TtlNationMarket.found(s, p)
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] market: nation market refused: ${e}`)
        got = reason(e)
      }
    } else throw 'nation market expect <player> node|p|p_min|coffer|links|dues|value|upkeep|linked <player>|tryfound <value>'
    if (ok === null) ok = got === want
    if (!ok) throw `nation market ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `nation market ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation').then(Commands.literal('market')
    .executes(own((ctx, p) => {
      var s = server(ctx)
      var n = TtlNations.require(s, p)
      p.tell(Text.gold(`The market of ${n.rec.name}:`))
      TtlNationMarket.lines(s, n.key).forEach(l => p.tell(Text.of(l)))
      return 1
    }))
    .then(Commands.literal('found').executes(own((ctx, p) => {
      var r = TtlNationMarket.found(server(ctx), p)
      p.tell(Text.green(`Your nation market is open (P ${Math.round(r.p)}). Join it to the canon markets by road for caravans and dues.`))
      return 1
    })))
    .then(Commands.literal('close').executes(own((ctx, p) => {
      TtlNationMarket.close(server(ctx), p)
      p.tell(Text.gray('Your nation market is closed.'))
      return 1
    })))
    .then(Commands.literal('fund').then(Commands.argument('bronze', Arguments.INTEGER.create(event)).executes(own((ctx, p) => {
      var n = TtlNationMarket.fund(server(ctx), p, Arguments.INTEGER.getResult(ctx, 'bronze'))
      p.tell(Text.green(`${TtlEcon.text(n)} moved from the treasury into the market coffer.`))
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})

// shop.js reads P without a server at hand: the last P read or written (filled at load, kept by read/write).
TtlShop.pFn = market => (TtlMarket.pcache[String(market.id)] !== undefined ? Number(TtlMarket.pcache[String(market.id)]) : TtlMarket.num(market.base, 100))
TtlMarket.started = false
ServerEvents.tick(event => {
  if (TtlMarket.started) return
  TtlMarket.started = true
  try {
    TtlMarket.read(event.server)
  } catch (e) {
    console.error(`[ttl] market: state unreadable at load: ${e}`)
  }
})
TtlShop.eventFn = (server, market, good) => TtlMarket.eventMult(server, market, good)

try {
  if (typeof TtlEvents !== 'undefined') {
    TtlEvents.register({
      id: 'market_day',
      start(server, ctx) {
        var ch = TtlMarket.marketDay(server, 'fire')
        return { audience: [], markets: ch.length }
      }
    })
  }
} catch (e) {
  console.error(`[ttl] market: director registration failed: ${e}`)
}

// Players: /ttl market                         bands, prices index, wants (Life 2)
// Ops:     /ttl market set <market> prosperity|coffer <n>  ·  /ttl market event <id> [market] | end <id> [market]
//          /ttl market test sold <market> <bronze> | safety <faction> <n> | want <market> <good> <price> | wants <market>
//          /ttl market log
//          /ttl market expect <market> prosperity <n> | prosperity_min <n> | prosperity_max <n> | band <name> | coffer <n> |
//                                       event <id> yes|no | wants <n> | city <bountyId|none> | links <n> (EP3: markets reachable by road)
// Every expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] market: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var server = ctx => ctx.source.getServer()
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)

  var set = ctx => {
    var a = words(ctx)
    var m = TtlMarket.market(a[0])
    if (a[1] === 'prosperity') say(ctx, `market: ${m.id} P = ${TtlMarket.setP(server(ctx), m.id, Number(a[2]), 'staff')}`)
    else if (a[1] === 'coffer') {
      var st = TtlMarket.read(server(ctx))
      st.coffer[m.id] = Math.max(0, Math.floor(Number(a[2])))
      TtlMarket.write(server(ctx), st)
      say(ctx, `market: ${m.id} coffer = ${st.coffer[m.id]}`)
    } else throw 'market set <market> prosperity|coffer <n>'
    return 1
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    if (a[0] === 'sold') TtlMarket.sold(s, a[1], Number(a[2]))
    else if (a[0] === 'safety') TtlMarket.safety(s, a[1], Number(a[2]))
    else if (a[0] === 'want') {
      TtlShop.good(a[2])
      var st = TtlMarket.read(s)
      var m = TtlMarket.market(a[1])
      var list = (st.wants[m.id] || []).filter(w => w.good !== a[2])
      list = list.filter(w => w.id !== 'test')
      list.push({ id: 'test', good: a[2], price: Number(a[3]), cap: 8, left: 8 })
      st.wants[m.id] = list
      TtlMarket.write(s, st)
      say(ctx, `market: want ${list[list.length - 1].id} = ${a[2]} at ${a[3]} in ${m.id}`)
      return 1
    } else if (a[0] === 'wants') {
      var st2 = TtlMarket.read(s)
      TtlMarket.rollWants(s, st2, TtlMarket.market(a[1]))
      TtlMarket.write(s, st2)
    } else throw 'market test sold <market> <bronze> | safety <faction> <n> | want <market> <good> <price> | wants <market>'
    say(ctx, `market: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var st = TtlMarket.read(s)
    var m = TtlMarket.market(a[0])
    var want = a[a.length - 1]
    var p = TtlMarket.pOf(st, m)
    var got
    var ok = null
    if (a[1] === 'prosperity') got = String(Math.round(p))
    else if (a[1] === 'prosperity_min') {
      got = String(p)
      ok = p >= Number(want)
    } else if (a[1] === 'prosperity_max') {
      got = String(p)
      ok = p <= Number(want)
    } else if (a[1] === 'band') got = TtlMarket.band(p)
    else if (a[1] === 'coffer') got = String(Number(st.coffer[m.id] || 0))
    else if (a[1] === 'event') got = TtlMarket.activeEvents(st, m.id).some(e => e.id === a[2]) ? 'yes' : 'no'
    else if (a[1] === 'wants') got = String((st.wants[m.id] || []).length)
    else if (a[1] === 'links') got = String(typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.links(s, `m:${m.id}`) : 0) // EP3: markets reachable by road
    else if (a[1] === 'city') {
      var ids = Object.keys(st.city).filter(k => st.city[k] === String(m.id))
      got = ids.length ? ids[0] : 'none'
    } else throw 'market expect <market> prosperity|prosperity_min|prosperity_max|band|coffer|event <id>|wants|city <value>'
    if (ok === null) ok = got === want
    if (!ok) throw `market ${m.id}: expected ${a.slice(1).join(' ')}, got ${got}`
    say(ctx, `market ${m.id}: ${a.slice(1).join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('market')
    .executes(logged(ctx => {
      var p = ctx.source.getPlayer()
      if (p && TtlLife.phase(p) !== 'life2') throw 'Markets are for souls in their second life.'
      var st = TtlMarket.read(server(ctx))
      TtlMarket.markets().forEach(m => {
        var wants = (st.wants[m.id] || []).filter(w => Number(w.left) > 0).map(w => `${TtlShop.itemName(TtlShop.good(w.good))} ${TtlEcon.text(w.price)}`)
        var ev = TtlMarket.activeEvents(st, m.id).map(e => (TtlMarket.eventDef(e.id) || {}).label || e.id)
        say(ctx, `${TtlMarket.title(m.id)}: ${TtlMarket.band(TtlMarket.pOf(st, m))}${ev.length ? ` · ${ev.join(', ')}` : ''}${wants.length ? ` · wants ${wants.join(', ')}` : ''}`)
      })
      return 1
    }))
    .then(Commands.literal('set').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(set))))
    .then(Commands.literal('event').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(ctx => {
      var a = words(ctx)
      if (a[0] === 'end') {
        TtlMarket.endEvent(server(ctx), a[1], a[2] || null)
        say(ctx, `market: event ${a[1]} ended`)
        return 1
      }
      var ids = TtlMarket.startEvent(server(ctx), a[0], a[1] || null, a[2] ? Number(a[2]) : undefined)
      say(ctx, `market: event ${a[0]} at ${ids.join(', ')}`)
      return 1
    }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('log').requires(ops).executes(logged(ctx => {
      TtlMarket.lines(server(ctx)).forEach(l => say(ctx, l))
      return 1
    })))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
