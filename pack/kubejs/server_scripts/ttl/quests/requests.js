// priority: 58
// Standing Requests (GD-T13a, world/build/GRAND_DESIGN.md §4b.2; data design/data/requests.toml). ONE cadence, cap and
// payment layer over request SOURCES; nothing it pays is new money.
//   guild   the Free Guild's desk bounties and Fuze's contracts (economy/guild.js, economy.toml [[bounty]]): listed, taken
//           and handed in through TtlReq, their numbers and rules unchanged (their own pay, max_active, points, ranks).
//           guild.js complete calls TtlReq.guildDone (+line): the book stages, and a city cull row it carried.
//   city    shopkeepers' orders: each world_day (step `requests`, order 55, after market_day) every market posts
//           [city] orders_per_day daily orders, drawn by weight from the templates: `supply` (N units of one of today's
//           wants), `parcel` (a sealed parcel to a keeper of another market, straight-line distance until EP4's road
//           graph), `cull` (the market's city bounty while it is below [city_bounty] below: taken and paid through the guild
//           board, economy.toml funded_by); on the first run of an ISO week also one weekly `drive` (one import good, a
//           quota for every soul together). Read at a shopkeeper ("Work for the city", market/shop.js +line) or with
//           `/ttl req board city <market|shop>`. A city order is paid FROM THE MARKET COFFER (TtlMarket.cofferPay, never
//           more than it holds) and booked as a transfer: TtlEcon.pay counts a faucet, the same amount is booked back off
//           the faucet and off the sink (the coffer's share was a sink when it was spent), so T13 adds no faucet (Q2).
//   nation  duties (GD-T13c, Wave 5) and standing orders (GD-T13b, Wave 4) come later through TtlReq.source(id, impl).
//   survey  GD-T12b's guild survey jobs near watched nations; desk: public duties on a nation's guild board (notice/events.js).
// Limits ([limits]): held city 2 (guild: its own max_active 3); 2 PAID city completions a day across all markets (a third
// completes for reputation and prosperity only); a soul's 7th+ paid order in one market in a week pays x0.5 (Q4); a weekly
// coin cap of 15 gold from TtlReq-paid coins (above it reputation only, Q2); +3 reputation per faction per day (Q6); a
// dropped request cannot be taken again that period (Q3); the same request (template + good / destination) is not rolled
// on a board two days running when the pool has another (Q4); a daily may be handed in until 24 h after its day, a weekly
// until 48 h after its week (Q10); goods and parcels are personal (Q11).
// The book (GD-T13d, later): TtlReq sets stages `ttl.quest.req.<src>_day` at the first paid completion of a source that
// day, `..._week` at five dailies of that source in a week or a weekly done, `ttl.quest.req.city_open` at the first city
// order taken. The chapter that reads them is not built yet.
//
// API: TtlReq.source(id, {lines, take, turnin}) (how later sources register) · roll(server, why, force) ·
//      board(server) · cityLines(server, player, marketId) · take(server, player, ref, shopId) · turnin(server, player,
//      shopId) · drop(server, player, rid) · guildDone(server, player, bounty) · caps(player) · statusLines(server, player)
// Server persistentData `ttl.req.board` JSON {day, week, city: {"<market>": {daily: [row], drive: row}}, prev: {"<market>":
//   [key]}}; row = {rid, tpl, kind, key, good, n, unit, pay, dest, bounty, day} (drive: {rid, tpl, kind, good, quota, unit,
//   got, by: {uuid: units}, names: {uuid: name}, week, met}). Player `ttl.req` JSON {taken: {rid: {src, tpl, kind, market,
//   good, n, unit, pay, dest, bounty, day, week, until, at}}, gone: [{rid, day}], paid: {day, city, week, coins, dailies,
//   market: {m: n}}, rep: {day, f: {faction: n}}}. `ttl.req.faucetmark` (test hook).
const TtlReq = {
  BOARD: 'ttl.req.board',
  PKEY: 'ttl.req',
  MARK: 'ttl.req.faucetmark',
  D: 86400000,
  sources: {},

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.requests) || {}
  },

  lim() {
    return this.conf().limits || {}
  },

  city() {
    return this.conf().city || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  // How a source plugs in (guild below; nation duties, radiant boards and T12's survey jobs later).
  source(id, impl) {
    this.sources[String(id)] = impl
  },

  day() {
    return TtlDay.index(Date.now())
  },

  week() {
    return TtlEcon.weekKey()
  },

  template(kind) {
    var out = null
    ;(this.conf().template || []).forEach(t => { if (String(t.kind) === String(kind) && !out) out = t })
    return out
  },

  markets() {
    return TtlMarket.markets()
  },

  title(mid) {
    return TtlMarket.title(mid)
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  read(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.BOARD)
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] req: board unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.city || typeof v.city !== 'object') v.city = {}
    if (!v.prev || typeof v.prev !== 'object') v.prev = {}
    return v
  },

  write(server, v) {
    TtlStore.putJSON(server.persistentData, this.BOARD, v)
  },

  pread(player) {
    var p = {}
    try {
      var raw = TtlStore.getRaw(player.persistentData, this.PKEY)
      p = raw ? JSON.parse(raw) : {}
    } catch (e) {
      p = {}
    }
    if (!p || typeof p !== 'object') p = {}
    if (!p.taken || typeof p.taken !== 'object') p.taken = {}
    if (!Array.isArray(p.gone)) p.gone = []
    if (!p.paid || typeof p.paid !== 'object') p.paid = {}
    if (!p.rep || typeof p.rep !== 'object') p.rep = {}
    var day = this.day()
    var week = this.week()
    if (p.paid.day !== day) {
      p.paid.day = day
      p.paid.city = 0
      p.paid.dayStage = {}
    }
    if (p.paid.week !== week) {
      p.paid.week = week
      p.paid.coins = 0
      p.paid.dailies = {}
      p.paid.market = {}
    }
    if (!p.paid.market) p.paid.market = {}
    if (!p.paid.dailies) p.paid.dailies = {}
    if (!p.paid.dayStage) p.paid.dayStage = {}
    if (p.rep.day !== day) p.rep = { day: day, f: {} }
    return p
  },

  pwrite(player, p) {
    TtlStore.putJSON(player.persistentData, this.PKEY, p)
  },

  // Requests whose grace is over drop out (Q10); the dropped list keeps the current period only (Q3).
  prune(server, player, p) {
    var day = this.day()
    var now = Date.now()
    var g = this.conf().cadence && this.conf().cadence.grace_hours ? this.conf().cadence.grace_hours : {}
    var self = this
    Object.keys(p.taken).forEach(rid => {
      var e = p.taken[rid]
      if (e.src !== 'city') return
      var over = false
      if (e.kind === 'drive') {
        var start = Date.parse(`${e.week}T00:00:00Z`)
        over = isFinite(start) && now > start + 7 * self.D + self.num(g.weekly, 48) * 3600000
      } else {
        over = day > Number(e.day) + Math.ceil(self.num(g.daily, 24) / 24)
      }
      if (e.kind === 'parcel' && now > Number(e.until || 0)) over = true
      if (over) {
        delete p.taken[rid]
        if (e.kind === 'parcel') self.clearParcels(server, player, rid)
        player.tell(Text.gray(`City order lapsed: ${self.describe(e)}.`))
      }
    })
    p.gone = p.gone.filter(x => Number(x.day) >= day - 7)
  },

  // ---- rolling -----------------------------------------------------------------------------------------------------------

  anchor(mid) {
    var m = TtlMarket.market(mid)
    var a = typeof TtlAnchors !== 'undefined' && m && m.anchor ? TtlAnchors[String(m.anchor)] : null
    return a ? { x: Number(a.x), z: Number(a.z) } : null
  },

  distance(a, b) {
    var pa = this.anchor(a)
    var pb = this.anchor(b)
    if (!pa || !pb) return 0
    return Math.round(Math.sqrt((pa.x - pb.x) * (pa.x - pb.x) + (pa.z - pb.z) * (pa.z - pb.z)))
  },

  // The markets a parcel may go to: every other standing market (EP4's road graph narrows this later).
  destinations(mid) {
    return this.markets().map(m => String(m.id)).filter(id => id !== String(mid) && this.anchor(id))
  },

  parcelPay(mid, dest) {
    var c = this.city().parcel || {}
    return TtlEcon.amount(c.base || { bronze: 15 }) + TtlEcon.amount(c.per_100_blocks || { bronze: 1 }) * Math.floor(this.distance(mid, dest) / 100)
  },

  supplyN(cap) {
    var range = this.city().supply_n || [8, 32]
    return Math.max(Number(range[0]), Math.min(Number(range[1]), Math.floor(Number(cap) / this.num(this.city().supply_divisor, 4))))
  },

  // The candidate rows of each daily template for one market today.
  candidates(server, st, m) {
    var mid = String(m.id)
    var self = this
    var out = { supply: [], parcel: [], cull: [] }
    var wants = (st.wants[mid] || []).slice()
    if (!wants.length) {
      var lo = this.num((TtlMarket.conf().wants || {}).min_mult, 1.2)
      TtlMarket.wantGoods(st, m).goods.forEach(g => wants.push({ good: String(g.id), price: Math.max(1, Math.round(TtlEcon.amount(g.base) * lo)), cap: self.num((TtlMarket.conf().wants || {}).cap, 8) }))
    }
    var bonus = this.num(this.city().supply_bonus, 0.1)
    wants.forEach(w => {
      var n = self.supplyN(w.cap)
      out.supply.push({ kind: 'supply', key: `supply:${w.good}`, good: String(w.good), n: n, unit: Number(w.price), pay: Math.round(Number(w.price) * n * (1 + bonus)) })
    })
    this.destinations(mid).forEach(d => out.parcel.push({ kind: 'parcel', key: `parcel:${d}`, dest: d, n: 1, pay: self.parcelPay(mid, d) }))
    Object.keys(st.city || {}).forEach(bid => {
      if (String(st.city[bid]) !== mid) return
      var b = typeof TtlGuild !== 'undefined' ? TtlGuild.find(bid) : null
      if (b) out.cull.push({ kind: 'cull', key: `cull:${bid}`, bounty: String(bid), good: String(b.title), n: 1, pay: TtlEcon.amount(b.reward.coins) })
    })
    return out
  },

  rollDaily(server, st, m, prev, day) {
    var mid = String(m.id)
    var cand = this.candidates(server, st, m)
    var tpls = (this.conf().template || []).filter(t => String(t.cadence) === 'daily' && cand[String(t.kind)] && cand[String(t.kind)].length)
    var n = this.num(this.city().orders_per_day, 2)
    var rows = []
    var used = {}
    var noRepeat = this.num(this.lim().no_repeat_days, 1) > 0
    var guard = 0
    while (rows.length < n && tpls.length && guard++ < 50) {
      var total = 0
      tpls.forEach(t => { total += this.num(t.weight, 1) })
      var r = Math.random() * total
      var t = tpls[tpls.length - 1]
      for (var i = 0; i < tpls.length; i++) {
        r -= this.num(tpls[i].weight, 1)
        if (r < 0) {
          t = tpls[i]
          break
        }
      }
      var pool = cand[String(t.kind)].filter(c => !used[c.key])
      var fresh = noRepeat ? pool.filter(c => prev.indexOf(c.key) < 0) : pool
      var pick = (fresh.length ? fresh : pool)
      if (!pick.length) {
        tpls = tpls.filter(x => x !== t)
        continue
      }
      var c = pick[Math.floor(Math.random() * pick.length)]
      used[c.key] = true
      var row = { rid: `c${day}_${mid}_${rows.length + 1}`, tpl: String(t.id), day: day }
      Object.keys(c).forEach(k => { row[k] = c[k] })
      rows.push(row)
    }
    return rows
  },

  rollDrive(server, st, m, week) {
    var goods = TtlMarket.wantGoods(st, m).goods
    if (!goods.length) return null
    var g = goods[Math.floor(Math.random() * goods.length)]
    var d = this.city().drive || {}
    var q = d.quota || [64, 256]
    var quota = Math.max(1, Math.round((Number(q[0]) + Math.random() * (Number(q[1]) - Number(q[0]))) / 8) * 8)
    var lo = this.num((TtlMarket.conf().wants || {}).min_mult, 1.2)
    var t = this.template('drive')
    return { rid: `d${String(week).replace(/-/g, '')}_${m.id}`, tpl: t ? String(t.id) : 'city_drive', kind: 'drive', good: String(g.id), quota: quota,
      unit: Math.max(1, Math.round(TtlEcon.amount(g.base) * lo)), got: 0, by: {}, names: {}, week: week, met: false }
  },

  // Rolls today's city orders (once per world_day index unless forced) and, in a new ISO week, settles last week's drives
  // and rolls new ones.
  roll(server, why, force) {
    var b = this.read(server)
    var day = this.day()
    var week = this.week()
    var st = TtlMarket.read(server)
    var self = this
    if (force || b.day !== day) {
      this.markets().forEach(m => {
        var mid = String(m.id)
        var old = ((b.city[mid] || {}).daily || []).map(r => String(r.key))
        if (b.day !== day) b.prev[mid] = old
        b.city[mid] = b.city[mid] || {}
        b.city[mid].daily = self.rollDaily(server, st, m, b.prev[mid] || [], day)
      })
      b.day = day
    }
    if (force === 'week' || b.week !== week) {
      this.markets().forEach(m => {
        var mid = String(m.id)
        b.city[mid] = b.city[mid] || {}
        var old = b.city[mid].drive
        if (old && !old.met) {
          try {
            self.settleMissed(server, mid, old)
          } catch (e) {
            console.error(`[ttl] req: settling the ${mid} drive failed: ${e}`)
          }
        }
        b.city[mid].drive = self.rollDrive(server, st, m, week)
      })
      b.week = week
    }
    this.write(server, b)
    console.info(`[ttl] req: boards rolled (${why}): ${this.markets().map(m => `${m.id} ${((b.city[m.id] || {}).daily || []).map(r => r.kind).join('+')}`).join(', ')}`)
    return b
  },

  board(server) {
    var b = this.read(server)
    if (b.day === undefined) b = this.roll(server, 'first look', false)
    return b
  },

  // ---- reading ------------------------------------------------------------------------------------------------------------

  goodName(id) {
    try {
      return TtlShop.itemName(TtlShop.good(id))
    } catch (e) {
      return String(id)
    }
  },

  describe(e) {
    if (e.kind === 'supply') return `${this.title(e.market || '')}: ${e.n}x ${this.goodName(e.good)}`
    if (e.kind === 'parcel') return `a parcel from ${this.title(e.market || '')} to ${this.title(e.dest)}`
    if (e.kind === 'cull') return `${this.title(e.market || '')}: ${e.good}`
    if (e.kind === 'drive') return `the ${this.title(e.market || '')} drive (${this.goodName(e.good)})`
    return String(e.tpl)
  },

  text(row, mid) {
    var t = null
    ;(this.conf().template || []).forEach(x => { if (String(x.id) === String(row.tpl)) t = x })
    var s = t ? String(t.text) : String(row.kind)
    return s.replace('{market}', this.title(mid)).replace('{good}', row.kind === 'cull' ? String(row.good) : this.goodName(row.good))
      .replace('{n}', String(row.kind === 'drive' ? row.quota : row.n)).replace('{dest}', row.dest ? this.title(row.dest) : '')
  },

  rows(server, mid) {
    var c = this.board(server).city[String(mid)] || {}
    var out = (c.daily || []).slice()
    if (c.drive) out.push(c.drive)
    return out
  },

  // Why a soul cannot take this row now, or '' (drives: no hold limit, no coffer check: the pool is paid when it is met).
  why(server, player, p, row, mid) {
    if (p.taken[row.rid]) return 'taken'
    var gone = p.gone.filter(x => x.rid === row.rid)[0]
    if (gone) return gone.done ? 'done' : 'dropped: not again this period'
    if (row.kind === 'drive') return row.met ? 'met' : ''
    var held = Object.keys(p.taken).filter(k => p.taken[k].src === 'city' && p.taken[k].kind !== 'drive').length
    var max = this.num((this.lim().held || {}).city, 2)
    if (held >= max) return `you hold ${max} city orders`
    if (row.kind === 'cull') return ''
    var coffer = Number(TtlMarket.read(server).coffer[String(mid)] || 0)
    if (coffer < Number(row.pay)) return 'the city coffer cannot pay it'
    return ''
  },

  cityLines(server, player, mid) {
    var p = player ? this.pread(player) : null
    var coffer = Number(TtlMarket.read(server).coffer[String(mid)] || 0)
    var out = [`City orders of ${this.title(mid)} (coffer ${TtlEcon.text(coffer) || 'empty'}). /ttl req take <number> [shop]`]
    var self = this
    this.rows(server, mid).forEach((r, i) => {
      var pay = r.kind === 'drive' ? `${TtlEcon.text(r.unit)} a unit if missed, a share of the pool if met · ${r.got}/${r.quota}` : r.kind === 'cull' ? `${TtlEcon.text(r.pay)} (the guild pays)` : TtlEcon.text(r.pay)
      var why = p ? self.why(server, player, p, r, mid) : ''
      out.push(`${i + 1}. [${r.kind === 'drive' ? 'weekly' : 'daily'}] ${self.text(r, mid)} · ${pay}${why ? ` · ${why}` : ''}`)
    })
    if (out.length === 1) out.push('The city posts nothing today.')
    return out
  },

  // The board as a chest menu at a keeper (shop.js "Work for the city").
  menu(server, player, shopId) {
    var shop = TtlShop.shop(shopId)
    var mid = String(shop.market)
    var p = this.pread(player)
    var items = [{ slot: 4, item: 'minecraft:writable_book', name: `Work for ${this.title(mid)}`, color: '#FDC300', lore: [`The coffer holds ${TtlEcon.text(Number(TtlMarket.read(server).coffer[mid] || 0)) || 'nothing'}`, 'Orders pay from the coffer only.'] }]
    var self = this
    this.rows(server, mid).forEach((r, i) => {
      var why = self.why(server, player, p, r, mid)
      var e = { slot: 19 + i, item: r.kind === 'parcel' ? 'minecraft:paper' : r.kind === 'drive' ? 'minecraft:chest' : r.kind === 'cull' ? 'minecraft:iron_sword' : 'minecraft:barrel', name: self.text(r, mid), color: why ? '#777777' : '#2ECC71', lore: [r.kind === 'drive' ? `${r.got}/${r.quota} delivered` : `Pays ${TtlEcon.text(r.pay)}`] }
      if (why) e.lore.push(why)
      else e.command = `ttl req take ${i + 1} ${shop.id}`
      items.push(e)
    })
    items.push({ slot: 40, item: 'minecraft:hopper', name: 'Hand in', color: '#FFFFFF', lore: ['Goods, parcels and drive units'], command: `ttl req turnin ${shop.id}` })
    items.push({ slot: 49, item: 'minecraft:arrow', name: 'Back to the wares', color: '#FFFFFF', lore: [], command: `ttl shop open ${shop.id}` })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: `${shop.title}: work for the city`, rows: 6, items: items })}`)
    return items.length
  },

  // ---- keepers -------------------------------------------------------------------------------------------------------------

  shopsOf(mid) {
    return (TtlShop.conf().shop || []).filter(s => String(s.market) === String(mid)).map(s => String(s.id))
  },

  // The market of the keeper the soul stands by: shopId's (checked), else the first market one of whose keepers is near.
  nearMarket(server, player, shopId) {
    if (shopId) {
      var shop = TtlShop.shop(shopId)
      if (!TtlShop.near(server, player, shop.id)) throw `You must stand by the ${shop.title}.`
      return String(shop.market)
    }
    var ms = this.markets()
    for (var i = 0; i < ms.length; i++) {
      var shops = this.shopsOf(ms[i].id)
      for (var j = 0; j < shops.length; j++) if (TtlShop.near(server, player, shops[j])) return String(ms[i].id)
    }
    return null
  },

  // ---- taking --------------------------------------------------------------------------------------------------------------

  findRow(server, ref, mid) {
    var text = String(ref)
    if (mid && /^\d+$/.test(text)) return { row: this.rows(server, mid)[Number(text) - 1] || null, mid: mid }
    var b = this.board(server)
    var keys = Object.keys(b.city)
    for (var i = 0; i < keys.length; i++) {
      var c = b.city[keys[i]]
      var all = (c.daily || []).concat(c.drive ? [c.drive] : [])
      for (var j = 0; j < all.length; j++) if (String(all[j].rid) === text) return { row: all[j], mid: keys[i] }
    }
    return { row: null, mid: mid }
  },

  stage(player, name) {
    if (!player.stages.has(name)) player.stages.add(name)
  },

  parcelTag(rid, player) {
    return `${rid}:${player.username}`
  },

  parcelPredicate(rid, player) {
    return `minecraft:paper[minecraft:custom_data={ttl_req_parcel:"${this.parcelTag(rid, player)}"}]`
  },

  clearParcels(server, player, rid) {
    TtlCmd.run(server, `clear ${player.username} ${this.parcelPredicate(rid, player)} 64`)
  },

  take(server, player, ref, shopId) {
    if (TtlLife.phase(player) !== 'life2') throw 'City orders are for souls in their second life.'
    var here = this.nearMarket(server, player, shopId)
    var f = this.findRow(server, ref, here)
    var row = f.row
    if (!row) throw `No such city order: ${ref}.`
    if (!here || here !== String(f.mid)) throw `Take it at a keeper of ${this.title(f.mid)}.`
    var mid = String(f.mid)
    var p = this.pread(player)
    this.prune(server, player, p)
    var why = this.why(server, player, p, row, mid)
    if (why) throw `${this.text(row, mid)}: ${why}.`
    if (row.kind === 'cull') {
      if (typeof TtlGuild === 'undefined') throw 'The guild board is not loaded.'
      TtlGuild.take(server, player, row.bounty)
    }
    var now = Date.now()
    var e = { src: 'city', tpl: String(row.tpl), kind: String(row.kind), market: mid, good: row.good || '', n: Number(row.n || 0), unit: Number(row.unit || 0),
      pay: Number(row.pay || 0), dest: row.dest || '', bounty: row.bounty || '', day: Number(row.day || this.day()), week: row.week || this.week(), at: now }
    if (row.kind === 'parcel') {
      e.until = now + this.num((this.city().parcel || {}).hours, 24) * 3600000
      var name = TtlSide.snbtText({ text: `Sealed parcel for ${this.title(row.dest)}`, italic: false, color: 'gold' })
      var lore = TtlSide.snbtText({ text: `City order of ${this.title(mid)}. Hand it to a keeper of ${this.title(row.dest)}.`, italic: true, color: 'gray' })
      TtlCmd.run(server, `give ${player.username} minecraft:paper[minecraft:custom_name=${name},minecraft:lore=[${lore}],minecraft:custom_data={ttl_req_parcel:"${this.parcelTag(row.rid, player)}"}] 1`)
    }
    p.taken[row.rid] = e
    this.pwrite(player, p)
    this.stage(player, 'ttl.quest.req.city_open')
    console.info(`[ttl] req: ${player.username} took ${row.rid} (${row.kind} at ${mid})`)
    player.tell(Text.gold(`City order taken: ${this.text(row, mid)}`))
    return row
  },

  drop(server, player, ref) {
    var p = this.pread(player)
    this.prune(server, player, p)
    var rid = String(ref)
    if (!p.taken[rid]) {
      // a number = the nth request the soul holds
      var keys = Object.keys(p.taken)
      if (/^\d+$/.test(rid) && keys[Number(rid) - 1]) rid = keys[Number(rid) - 1]
    }
    var e = p.taken[rid]
    if (!e) throw `You hold no request ${ref}.`
    if (e.kind === 'cull' && typeof TtlGuild !== 'undefined') {
      try {
        TtlGuild.abandon(server, player, e.bounty)
      } catch (err) {
        // the guild already let it go
      }
    }
    if (e.kind === 'parcel') this.clearParcels(server, player, rid)
    delete p.taken[rid]
    p.gone.push({ rid: rid, day: this.day() })
    this.pwrite(player, p)
    console.info(`[ttl] req: ${player.username} dropped ${rid}`)
    return e
  },

  // ---- handing in and paying --------------------------------------------------------------------------------------------

  repAdd(server, player, p, faction, n) {
    if (!faction || !(n > 0) || typeof TtlRep === 'undefined') return 0
    var cap = this.num(this.lim().rep_per_faction_per_day, 3)
    var had = Number(p.rep.f[faction] || 0)
    var give = Math.max(0, Math.min(n, cap - had))
    if (give <= 0) return 0
    p.rep.f[faction] = had + give
    try {
      TtlRep.add(server, player, faction, give, 'city request')
    } catch (e) {
      console.error(`[ttl] req: reputation failed: ${e}`)
    }
    return give
  },

  // Coins out of a coffer to an online soul as a transfer (no faucet); to the purse when offline (the claim books the faucet,
  // so here the faucet is booked back now and the sink in full).
  payOut(server, player, uuid, mid, bronze, why) {
    var n = TtlMarket.cofferPay(server, mid, bronze)
    if (n <= 0) return 0
    if (player) {
      TtlEcon.pay(server, player, n, why)
      TtlEcon.note(server, 'faucet', -n, why)
    } else {
      TtlAway.purse(server, String(uuid), n, why)
      TtlEcon.note(server, 'faucet', -n, why)
    }
    TtlEcon.note(server, 'sink', -n, why)
    return n
  },

  // Caps on a TtlReq payment: the per-day count (city), the week's market count (x0.5) and the weekly coin cap.
  capped(p, src, mid, value, countDay) {
    var lim = this.lim()
    if (countDay && Number(p.paid.city || 0) >= this.num((lim.paid_per_day || {}).city, 2)) return { coins: 0, why: 'unpaid: the city pays two orders a day' }
    var v = Number(value)
    var mw = Number(p.paid.market[mid] || 0)
    if (countDay && mw >= this.num(lim.market_orders_full_pay, 6)) v = Math.floor(v * this.num(lim.late_order_mult, 0.5))
    var cap = TtlEcon.amount(lim.weekly_coin_cap || { gold: 15 })
    var room = Math.max(0, cap - Number(p.paid.coins || 0))
    if (room <= 0) return { coins: 0, why: 'unpaid: your weekly coin cap from requests is reached' }
    return { coins: Math.min(v, room), why: v > room ? 'part paid: weekly coin cap' : '' }
  },

  markBook(player, p, src, cadence) {
    if (typeof TtlObjectives !== 'undefined') TtlObjectives.countPlayer(player.getServer(), player, 'requests', 1) // SO-M3: a paid request
    var day = this.day()
    if (!p.paid.dayStage[src]) {
      p.paid.dayStage[src] = day
      this.stage(player, `ttl.quest.req.${src}_day`)
    }
    if (cadence === 'weekly') this.stage(player, `ttl.quest.req.${src}_week`)
    else {
      p.paid.dailies[src] = Number(p.paid.dailies[src] || 0) + 1
      if (p.paid.dailies[src] >= 5) this.stage(player, `ttl.quest.req.${src}_week`)
    }
  },

  // A daily city order done: coffer pay under the caps, P + order_p, faction reputation.
  complete(server, player, p, rid, e) {
    var mid = String(e.market)
    var c = this.city()
    var cap = this.capped(p, 'city', mid, e.pay, true)
    var paid = cap.coins > 0 ? this.payOut(server, player, null, mid, cap.coins, `req:city:${mid}`) : 0
    if (paid > 0) {
      p.paid.city = Number(p.paid.city || 0) + 1
      p.paid.market[mid] = Number(p.paid.market[mid] || 0) + 1
      p.paid.coins = Number(p.paid.coins || 0) + paid
      this.markBook(player, p, 'city', 'daily')
    }
    var m = TtlMarket.market(mid)
    try {
      var st = TtlMarket.read(server)
      TtlMarket.setP(server, mid, TtlMarket.pOf(st, m) + this.num(c.order_p, 1), `req:${e.kind}`)
    } catch (err) {
      console.error(`[ttl] req: prosperity failed: ${err}`)
    }
    var rep = this.repAdd(server, player, p, String(m.faction || ''), this.num(c.order_rep, 1))
    delete p.taken[rid]
    p.gone.push({ rid: rid, day: this.day(), done: true })
    var why = paid > 0 ? '' : cap.why || 'unpaid: the city coffer is empty'
    console.info(`[ttl] req: ${player.username} completed ${rid} (${e.kind} at ${mid}): ${paid} bronze${why ? ` (${why})` : ''}, rep +${rep}`)
    player.tell(Text.green(`City order done: ${this.describe(e)}. ${paid > 0 ? `Paid ${TtlEcon.text(paid)} from the city coffer.` : why}`))
    return paid
  },

  // The drive met: a pool of min(pool_pct x coffer, pool_max) split by share, one soul's share counted up to share_cap.
  driveMet(server, mid, drive) {
    var d = this.city().drive || {}
    var coffer = Number(TtlMarket.read(server).coffer[mid] || 0)
    var pool = Math.min(Math.floor(coffer * this.num(d.pool_pct, 0.1)), TtlEcon.amount(d.pool_max || { gold: 5 }))
    var capShare = this.num(d.share_cap, 0.25)
    var total = 0
    Object.keys(drive.by).forEach(u => { total += Number(drive.by[u]) })
    var self = this
    var m = TtlMarket.market(mid)
    Object.keys(drive.by).forEach(u => {
      var share = Math.min(Number(drive.by[u]) / Math.max(1, total), capShare)
      var bronze = Math.floor(pool * share)
      var pl = TtlSub.online(server, u)
      var paid = 0
      if (pl) {
        var p = self.pread(pl)
        var cap = self.capped(p, 'city', mid, bronze, false)
        paid = cap.coins > 0 ? self.payOut(server, pl, u, mid, cap.coins, `req:drive:${mid}`) : 0
        p.paid.coins = Number(p.paid.coins || 0) + paid
        self.repAdd(server, pl, p, String(m.faction || ''), self.num(self.city().order_rep, 1))
        self.markBook(pl, p, 'city', 'weekly')
        delete p.taken[drive.rid]
        self.pwrite(pl, p)
        pl.tell(Text.green(`The ${self.title(mid)} drive is met: your share is ${TtlEcon.text(paid) || 'nothing'}.`))
      } else {
        paid = bronze > 0 ? self.payOut(server, null, u, mid, bronze, `req:drive:${mid}`) : 0
      }
      try {
        TtlAway.note(server, u, 'request', { place: self.title(mid), what: `the ${self.title(mid)} drive was met: your share ${TtlEcon.text(paid) || 'nothing'}` }, { coins: paid, key: drive.rid })
      } catch (err) {
        console.error(`[ttl] req: away note failed: ${err}`)
      }
      console.info(`[ttl] req: drive ${drive.rid}: ${drive.names[u] || u} delivered ${drive.by[u]}/${total}, share ${Math.round(share * 100)}%, paid ${paid}`)
    })
    try {
      var st = TtlMarket.read(server)
      TtlMarket.setP(server, mid, TtlMarket.pOf(st, m) + this.num(d.p, 3), 'req:drive')
    } catch (err) {
      console.error(`[ttl] req: drive prosperity failed: ${err}`)
    }
    console.info(`[ttl] req: the ${mid} drive was met (pool ${pool} bronze, ${Object.keys(drive.by).length} souls)`)
  },

  // A drive missed by Monday: the units are paid at the unit price (coffer-capped), no pool.
  settleMissed(server, mid, drive) {
    var self = this
    Object.keys(drive.by || {}).forEach(u => {
      var bronze = Number(drive.by[u]) * Number(drive.unit)
      var pl = TtlSub.online(server, u)
      var paid = bronze > 0 ? self.payOut(server, pl, u, mid, bronze, `req:drive:${mid}`) : 0
      try {
        TtlAway.note(server, u, 'request', { place: self.title(mid), what: `the ${self.title(mid)} drive was missed: ${drive.by[u]} units paid` }, { coins: paid, key: drive.rid })
      } catch (err) {
        console.error(`[ttl] req: away note failed: ${err}`)
      }
    })
    console.info(`[ttl] req: the ${mid} drive was missed (${drive.got}/${drive.quota})`)
  },

  count(server, player, pred) {
    return Number(TtlCmd.run(server, `clear ${player.username} ${pred} 0`) || 0)
  },

  // Hands in everything this keeper takes. Returns the number of requests done (drive deliveries count as one).
  turnin(server, player, shopId) {
    if (TtlLife.phase(player) !== 'life2') throw 'City orders are for souls in their second life.'
    var here = this.nearMarket(server, player, shopId)
    if (!here) throw 'Hand city orders in at a shopkeeper.'
    var p = this.pread(player)
    this.prune(server, player, p)
    var name = String(player.username)
    var done = 0
    var self = this
    Object.keys(p.taken).forEach(rid => {
      var e = p.taken[rid]
      if (e.src !== 'city') return
      if (e.kind === 'supply' && e.market === here) {
        var good = TtlShop.good(e.good)
        var need = Number(e.n) * Number(good.count || 1)
        if (self.count(server, player, good.item) < need) return
        if (!(TtlCmd.run(server, `clear ${name} ${good.item} ${need}`) >= need)) return
        self.complete(server, player, p, rid, e)
        done++
      } else if (e.kind === 'parcel' && e.dest === here) {
        if (self.count(server, player, self.parcelPredicate(rid, player)) < 1) return
        self.clearParcels(server, player, rid)
        self.complete(server, player, p, rid, e)
        done++
      }
    })
    // Drive units: every unit carried up to what the quota still lacks.
    var b = this.read(server)
    var drive = (b.city[here] || {}).drive
    if (drive && !drive.met) {
      var g = TtlShop.good(drive.good)
      var per = Number(g.count || 1)
      var have = Math.floor(this.count(server, player, g.item) / per)
      var units = Math.min(have, Number(drive.quota) - Number(drive.got))
      if (units > 0 && TtlCmd.run(server, `clear ${name} ${g.item} ${units * per}`) >= units * per) {
        var u = TtlLife.uuid(player)
        drive.by[u] = Number(drive.by[u] || 0) + units
        drive.names[u] = name
        drive.got = Number(drive.got) + units
        if (!p.taken[drive.rid]) p.taken[drive.rid] = { src: 'city', tpl: drive.tpl, kind: 'drive', market: here, good: drive.good, n: 0, unit: drive.unit, pay: 0, day: this.day(), week: drive.week, at: Date.now() }
        p.taken[drive.rid].n = Number(drive.by[u])
        player.tell(Text.green(`${units} for the ${this.title(here)} drive (${drive.got}/${drive.quota}).`))
        console.info(`[ttl] req: ${name} gave ${units} to drive ${drive.rid} (${drive.got}/${drive.quota})`)
        done++
        var met = drive.got >= Number(drive.quota)
        if (met) drive.met = true
        this.write(server, b)
        this.pwrite(player, p)
        if (met) this.driveMet(server, here, drive)
        p = this.pread(player)
      }
    }
    this.pwrite(player, p)
    if (done === 0) throw 'Nothing to hand in here (/ttl req status).'
    return done
  },

  // economy/guild.js complete (+line): book stages for the guild source; a city cull row the soul carried is done (the guild
  // paid it from the coffer: no second pay, the market's prosperity + order_p).
  guildDone(server, player, b) {
    var p = this.pread(player)
    var period = 'daily'
    try {
      var es = TtlGuild.entries(server).filter(x => String(x.b.id) === String(b.id))
      if (es.length) period = es[0].period
    } catch (e) {
      // keep daily
    }
    this.markBook(player, p, 'guild', period === 'weekly' ? 'weekly' : 'daily')
    if (typeof TtlNoticeEvents !== 'undefined') try { TtlNoticeEvents.guildDone(server, player) } catch (e) { console.error(`[ttl] req: notice guild count failed: ${e}`) } // GD-T12b: ten a week warm the guild
    var self = this
    Object.keys(p.taken).forEach(rid => {
      var e = p.taken[rid]
      if (e.src !== 'city' || e.kind !== 'cull' || String(e.bounty) !== String(b.id)) return
      delete p.taken[rid]
      p.gone.push({ rid: rid, day: self.day(), done: true })
      self.markBook(player, p, 'city', 'daily')
      try {
        var st = TtlMarket.read(server)
        var m = TtlMarket.market(e.market)
        TtlMarket.setP(server, m.id, TtlMarket.pOf(st, m) + self.num(self.city().order_p, 1), 'req:cull')
      } catch (err) {
        console.error(`[ttl] req: cull prosperity failed: ${err}`)
      }
      console.info(`[ttl] req: ${player.username} completed ${rid} (cull at ${e.market}, paid by the guild)`)
    })
    this.pwrite(player, p)
    return period
  },

  caps(player) {
    var p = this.pread(player)
    var lim = this.lim()
    var held = Object.keys(p.taken).filter(k => p.taken[k].src === 'city' && p.taken[k].kind !== 'drive').length
    return { held: held, heldMax: this.num((lim.held || {}).city, 2), paidToday: Number(p.paid.city || 0), paidMax: this.num((lim.paid_per_day || {}).city, 2),
      coins: Number(p.paid.coins || 0), coinCap: TtlEcon.amount(lim.weekly_coin_cap || { gold: 15 }) }
  },

  statusLines(server, player) {
    var p = this.pread(player)
    this.prune(server, player, p)
    this.pwrite(player, p)
    var c = this.caps(player)
    var out = [`Requests: city ${c.held}/${c.heldMax} held, ${c.paidToday}/${c.paidMax} paid today, ${TtlEcon.text(c.coins) || '0 bronze'} of ${TtlEcon.text(c.coinCap)} this week`]
    var self = this
    Object.keys(p.taken).forEach((rid, i) => {
      var e = p.taken[rid]
      out.push(`${i + 1}. ${self.describe(e)}${e.kind === 'parcel' ? ` (until ${new Date(Number(e.until)).toISOString().slice(11, 16)} UTC)` : ''}${e.kind === 'drive' ? ` (you gave ${e.n})` : ''} [${rid}]`)
    })
    if (typeof TtlGuild !== 'undefined') {
      try {
        TtlGuild.statusLines(server, player).forEach(l => out.push(l))
      } catch (e) {
        console.warn(`[ttl] req: guild status failed: ${e}`)
      }
    }
    return out
  }
}

// The guild source: its own board, take and hand-in (economy/guild.js), plus the adventure-site rumours on the desk's board
// and their reports at hand-in (sidequests/side.js TtlSide.rumourLines / report; sidequests.toml places with a rumour).
TtlReq.source('guild', {
  lines(server, player, giver) {
    var out = TtlGuild.boardLines(server, player, giver || null)
    if (giver !== 'fuze' && typeof TtlSide !== 'undefined') {
      try {
        TtlSide.rumourLines(server, player, Number(TtlSide.set().rumours_on_board || 3)).forEach(l => out.push(l))
      } catch (e) {
        console.error(`[ttl] req: rumour lines failed: ${e}`)
      }
    }
    return out
  },
  take(server, player, ref, giver) {
    return TtlGuild.take(server, player, ref, giver || null)
  },
  turnin(server, player, giver) {
    var rep = giver !== 'fuze' && typeof TtlSide !== 'undefined' ? TtlSide.report(server, player) : { titles: [], bronze: 0 }
    var told = rep.titles
    if (told.length) player.tell(Text.green(`Free Guild: report filed on ${told.join(', ')} (${TtlEcon.text(rep.bronze)}).`))
    try {
      return TtlGuild.turnin(server, player, giver || null) + told.length
    } catch (e) {
      if (told.length && typeof e === 'string') return told.length
      throw e
    }
  }
})

TtlReq.source('city', {
  lines(server, player, where) {
    return TtlReq.cityLines(server, player, where)
  },
  take(server, player, ref, shopId) {
    return TtlReq.take(server, player, ref, shopId)
  },
  turnin(server, player, shopId) {
    return TtlReq.turnin(server, player, shopId)
  }
})

// GD-T12b (notice/events.js): the guild's SURVEY jobs near watched nations (survey_jobs) and PUBLIC DUTIES on a nation's guild
// board (guild_desk), both for souls of other nations: `/ttl req board|take|turnin survey|desk`.
TtlReq.source('survey', {
  lines(server, player) {
    return TtlNoticeEvents.surveyLines(server, player)
  },
  take(server, player, ref) {
    return TtlNoticeEvents.surveyTake(server, player, ref)
  },
  turnin(server, player) {
    return TtlNoticeEvents.surveyTurnin(server, player)
  }
})

TtlReq.source('desk', {
  lines(server, player) {
    return TtlNoticeEvents.deskLines(server, player)
  },
  take(server, player, ref) {
    return TtlNoticeEvents.deskTake(server, player, ref)
  },
  turnin(server, player) {
    return TtlNoticeEvents.deskTurnin(server, player)
  }
})

TtlDay.step(55, 'requests', (server, day, why) => {
  TtlReq.roll(server, why || 'world_day', false)
})
