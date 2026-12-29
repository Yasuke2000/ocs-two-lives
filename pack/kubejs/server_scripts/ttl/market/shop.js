// priority: 66
// The shop engine (EP1, ECONOMY_POLITICS_DESIGN §4; data design/data/shops.toml + market.toml). One engine for every store
// NPC (and Laplace in EP1b). A shop is a /ttlmenu chest screen; every click runs `/ttl shop buy <shop> <good>` as the player,
// which re-checks everything here: Life 2, within [settings] reach of the shop's NPC, the shop open to the soul (not Hostile,
// TtlRep.shopOpen with the world mood), the good's gates, today's stock, the weekly limit, the coins. Then TtlEcon.charge (a
// SINK, why `shop:<market>:<good>`), the item, and the menu reopens with fresh numbers. Chat commands cannot buy remotely.
//
// API: TtlShop.open(server, player, shopId) · TtlShop.buy(server, player, shopId, goodId) → {ok, error, price}
//      TtlShop.price(server, player, shopId, goodId, arg) → bronze (arg: a service good's argument, for its priceMult) · TtlShop.refusal(server, player, shopId, goodId) → reason | null
//      TtlShop.onClick(player, entity, hand) (story/cast.js: an entity tagged ttl.shop.<id> opens its shop)
//      TtlShop.buy(server, player, shopId, goodId, arg): `arg` is a service good's argument (an intel report's nation key)
// Extension points (EP1b Laplace, SO-I1 intel, EP2 markets), set at the top level of a later script:
//      TtlShop.extra[shopId] = fn(server) -> [good ids]          goods offered now on top of [[shop]] goods (Laplace's rares)
//      TtlShop.hooks[shopId] = {refusal(server, player, shop, good) -> reason|null, after(server, player, shop, good, price),
//                               buttons(server, player, shop) -> [menu items]}
//      TtlShop.services[kind] = {check(server, player, shop, good, arg) -> reason|null, deliver(server, player, shop, good,
//                               arg) -> {ok, error}, pick(server, player, shop, good) -> menu command | null}
//        a [[good]] with `kind = "<kind>"` is a service: nothing is given, deliver() runs after the charge (refunded when it
//        fails); pick() makes the menu click open a chooser (intel: which nation) instead of buying at once
//      TtlShop.pFn = fn(market) -> P                               a market's prosperity (EP2 market.js; `base` without it)
//      TtlShop.eventFn = fn(server, market, good) -> multiplier    market events (EP2)
// Player persistentData `ttl.shop` (JSON {week, bought: {good: n}}): weekly limits. Server persistentData `ttl.market` (JSON
// {day, sold: {"<shop>:<good>": n}, demand: {"<market>:<good>": n}, coffer: {market: bronze}}): today's stock and demand
// (reset by the `shops` step of world_day, order 50 = the market_day slot), the coffers (EP2 pays from them).
// Entity tags: ttl.shop.<id> (a shop keeper; an npcs.toml kind with `shop = <id>` counts through its spot tag ttl.npc.<kind>),
// ttl.shop.testkeeper (the test hook's stand-in keeper).
const TtlShop = {
  PKEY: 'ttl.shop',
  SKEY: 'ttl.market',
  TAG: 'ttl.shop.',
  BANDS: ['hostile', 'unfriendly', 'neutral', 'friendly', 'honored', 'exalted'],
  lastClick: {},
  extra: {},
  hooks: {},
  services: {},
  pFn: null,
  eventFn: null,

  conf() {
    return TtlData.shops
  },

  set() {
    return this.conf().settings || {}
  },

  find(list, id) {
    var out = null
    ;(list || []).forEach(x => { if (String(x.id) === String(id)) out = x })
    return out
  },

  shop(id) {
    var s = this.find(this.conf().shop, id)
    if (!s) throw `no shop ${id}`
    return s
  },

  good(id) {
    var g = this.find(this.conf().good, id)
    if (!g) throw `no good ${id}`
    return g
  },

  market(id) {
    var m = this.find((TtlData.market || {}).market, id)
    if (!m) throw `no market ${id}`
    return m
  },

  // The goods a shop offers now: its [[shop]] goods plus the extra goods of TtlShop.extra (Laplace's rares of this visit).
  goodsOf(server, shop) {
    var list = (shop.goods || []).map(String)
    var fn = this.extra[String(shop.id)]
    if (fn && server) {
      try {
        ;(fn(server) || []).forEach(g => { if (list.indexOf(String(g)) < 0) list.push(String(g)) })
      } catch (e) {
        console.error(`[ttl] shop: extra goods of ${shop.id} failed: ${e}`)
      }
    }
    return list
  },

  inShop(shop, goodId, server) {
    if (this.goodsOf(server, shop).indexOf(String(goodId)) < 0) throw `${shop.id} does not sell ${goodId}`
  },

  // A rare good of a shop with a `rare` table (Laplace): priced at rare.mult x base.
  rareMult(shop, good) {
    var r = shop.rare
    if (!r || (r.pool || []).map(String).indexOf(String(good.id)) < 0) return 1
    return Number(r.mult || 1)
  },

  // ---- state ----------------------------------------------------------------------------------------------------------

  sread(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.SKEY)
      v = raw ? JSON.parse(raw) : {}
      v = v && typeof v === 'object' ? v : {}
    } catch (e) {
      v = {}
    }
    ;['sold', 'demand', 'coffer'].forEach(k => { if (!v[k] || typeof v[k] !== 'object') v[k] = {} })
    return v
  },

  swrite(server, v) {
    TtlStore.putJSON(server.persistentData, this.SKEY, v)
  },

  pread(player) {
    var week = TtlEcon.weekKey()
    try {
      var raw = TtlStore.getRaw(player.persistentData, this.PKEY)
      var v = raw ? JSON.parse(raw) : {}
      if (v && v.week === week && v.bought) return v
    } catch (e) {
      // a fresh week
    }
    return { week: week, bought: {} }
  },

  pwrite(player, v) {
    TtlStore.putJSON(player.persistentData, this.PKEY, v)
  },

  // ---- standing -------------------------------------------------------------------------------------------------------

  guildIndex(player) {
    try {
      var ranks = TtlGuild.ranks().map(r => String(r.id))
      return ranks.indexOf(String(TtlGuild.rankOf(TtlGuild.read(player)).id))
    } catch (e) {
      return 0
    }
  },

  guildName(player) {
    try {
      return String(TtlGuild.rankOf(TtlGuild.read(player)).id)
    } catch (e) {
      return 'F'
    }
  },

  rankIndex(id) {
    try {
      return TtlGuild.ranks().map(r => String(r.id)).indexOf(String(id))
    } catch (e) {
      return 0
    }
  },

  // The soul's band in a faction with the world mood shift (the same shift as TtlRep.shopOpen); 'neutral' without a faction.
  band(player, faction, marketId) {
    if (!faction) return 'neutral'
    var i = TtlRep.rank(TtlRep.band(player, faction))
    if (typeof TtlTreaty !== 'undefined' && TtlTreaty.playerOathbreaker(player.getServer(), player)) i -= 1 // SO-P1: oathbreaker
    if (typeof TtlWar !== 'undefined' && TtlWar.playerAggressor(player.getServer(), player)) i -= 1 // SO-P4: a war without a cause
    if (typeof TtlOffice !== 'undefined') try { i += Number(TtlOffice.memberEffect(player.getServer(), player, 'band', 0)) } catch (e) { console.warn(`[ttl] shop: office band failed: ${e}`) } // SO-S1: the Envoy
    if (typeof TtlEnvoy !== 'undefined' && marketId) i += TtlEnvoy.favoured(player.getServer(), player, marketId) // SO-M1: favoured trade at this market
    try {
      if (typeof TtlChronicle !== 'undefined') i += Number(TtlChronicle.mood(faction, player.getServer()) || 0)
    } catch (e) {
      console.warn(`[ttl] shop: world mood failed: ${e}`)
    }
    return this.BANDS[Math.max(0, Math.min(this.BANDS.length - 1, i))]
  },

  prosperity(market) {
    if (this.pFn && !market.roving) {
      try {
        return Number(this.pFn(market))
      } catch (e) {
        console.error(`[ttl] shop: prosperity of ${market.id} failed: ${e}`)
      }
    }
    return Number(market.base || 100)
  },

  // The gate of a good: the tier defaults with the good's own `gate` over them.
  gate(good) {
    var out = {}
    var tier = ((this.conf().tier || {})[String(good.tier)]) || {}
    Object.keys(tier).forEach(k => { out[k] = tier[k] })
    Object.keys(good.gate || {}).forEach(k => { out[k] = good.gate[k] })
    if (good.limit !== undefined) out.limit = good.limit
    return out
  },

  // Why this soul may not buy this good here (gates only: not stock, limit or coins), or null.
  gateRefusal(server, player, shop, good) {
    var market = this.market(shop.market)
    var g = this.gate(good)
    var fac = String(market.faction || '')
    var lacks = []
    var guildOk = !g.guild || this.guildIndex(player) >= this.rankIndex(g.guild)
    var bandOk = !g.band || !fac || this.BANDS.indexOf(this.band(player, fac)) >= this.BANDS.indexOf(String(g.band))
    var facName = fac ? this.factionName(fac) : ''
    if (g.any && fac && g.band) {
      if (!guildOk && !bandOk) lacks.push(`guild rank ${g.guild}${fac ? ` or ${facName} ${this.cap(g.band)}` : ''}`)
    } else {
      if (!guildOk) lacks.push(`guild rank ${g.guild}`)
      if (!bandOk) lacks.push(`${facName} ${this.cap(g.band)}`)
    }
    if (g.renown && Number(TtlRep.renown(server, player)) < Number(g.renown)) lacks.push(`renown ${g.renown}`)
    if (g.prosperity && this.prosperity(market) < Number(g.prosperity)) lacks.push(`a market at prosperity ${g.prosperity}`)
    return lacks.length ? `Needs ${lacks.join(' · ')}` : null
  },

  factionName(id) {
    var f = this.find((TtlData.factions || {}).faction, id)
    return f ? String(f.name || id) : String(id)
  },

  cap(s) {
    s = String(s || '')
    return s.charAt(0).toUpperCase() + s.slice(1)
  },

  // Why this soul cannot use the shop at all, or null.
  shopRefusal(server, player, shop) {
    if (TtlLife.phase(player) !== 'life2') return 'Shops serve souls in their second life.'
    var fac = String(this.market(shop.market).faction || '')
    if (fac && !TtlRep.shopOpen(player, fac)) return `${shop.title} will not serve you (${this.factionName(fac)}: ${this.cap(TtlRep.band(player, fac))}).`
    if (typeof TtlPolitics !== 'undefined') return TtlPolitics.shopRefusal(server, player, this.market(shop.market)) // EP5: the Church, later rules
    return null
  },

  // Every refusal for a purchase, or null: shop, gates, stock, limit (not reach, not coins).
  refusal(server, player, shopId, goodId, arg) {
    var shop = this.shop(shopId)
    this.inShop(shop, goodId, server)
    var good = this.good(goodId)
    var r = this.shopRefusal(server, player, shop) || this.gateRefusal(server, player, shop, good)
    if (r) return r
    if (this.stockLeft(server, shop, good) === 0) return 'Sold out for today.'
    var lim = this.limitLeft(player, good)
    if (lim === 0) return 'Your weekly limit for this is reached.'
    var hook = this.hooks[String(shop.id)]
    if (hook && hook.refusal) {
      r = hook.refusal(server, player, shop, good)
      if (r) return r
    }
    var svc = good.kind ? this.services[String(good.kind)] : null
    if (good.kind && !svc) return 'Not on offer right now.'
    if (svc && svc.check) return svc.check(server, player, shop, good, arg) || null
    return null
  },

  // ---- price, stock, limits -------------------------------------------------------------------------------------------

  spec(market, good) {
    var mset = (TtlData.market && TtlData.market.settings) || {}
    var cat = String(good.category)
    if ((market.specialities || []).map(String).indexOf(cat) >= 0) return Number(mset.spec || 0.8)
    if ((market.imports || []).map(String).indexOf(cat) >= 0) return Number(mset.import || 1.3)
    return 1
  },

  price(server, player, shopId, goodId, arg) {
    var shop = this.shop(shopId)
    var good = this.good(goodId)
    var market = this.market(shop.market)
    var s = this.set()
    var base = TtlEcon.amount(good.base)
    var p = this.prosperity(market)
    var bought = Number(this.sread(server).demand[`${market.id}:${good.id}`] || 0)
    var demand = Math.min(Number(s.demand_cap || 1.5), 1 + Number(s.demand_step || 0.02) * bought)
    var band = Number((s.band || {})[this.band(player, String(market.faction || ''), market.id)] || 1)
    var tariff = 1 // EP5 (§5.6): (1 + the nation's tariff) x war demand (market/politics.js)
    if (typeof TtlPolitics !== 'undefined' && !market.roving) {
      try {
        tariff = Number(TtlPolitics.priceMult(server, player, market, good)) || 1
      } catch (e) {
        console.error(`[ttl] shop: tariff at ${market.id} failed: ${e}`)
      }
    }
    var event = 1 // EP2 market events (§5.8)
    if (this.eventFn && !market.roving) {
      try {
        event = Number(this.eventFn(server, market, good)) || 1
      } catch (e) {
        console.error(`[ttl] shop: market event price of ${market.id} failed: ${e}`)
      }
    }
    var mult = this.spec(market, good) * (1 + (0.4 * (100 - p)) / 100) * demand * band * tariff * event
    if (typeof TtlTribes !== 'undefined' && String(good.kind || '') === 'intel') mult *= TtlTribes.intelMult(server, player) // GD-T2: a tribe's scouts contract
    var svc = good.kind && arg ? this.services[String(good.kind)] : null
    if (svc && svc.priceMult) try { mult *= Number(svc.priceMult(server, player, good, arg)) || 1 } catch (e) { console.error(`[ttl] shop: service price of ${good.id} failed: ${e}`) } // GD-T12a: a report about a watched nation (intel_price)
    var clamp = s.clamp || [0.5, 3.0]
    mult = Math.max(Number(clamp[0]), Math.min(Number(clamp[1]), mult))
    return Math.max(1, Math.round(base * this.rareMult(shop, good) * mult))
  },

  // -1 = unlimited.
  stockLeft(server, shop, good) {
    var max = this.stockMax(server, shop, good)
    if (max <= 0) return -1
    return Math.max(0, max - Number(this.sread(server).sold[`${shop.id}:${good.id}`] || 0))
  },

  // -1 = no weekly limit.
  limitLeft(player, good) {
    var lim = Number(this.gate(good).limit || 0)
    if (lim <= 0) return -1
    return Math.max(0, lim - Number(this.pread(player).bought[good.id] || 0))
  },

  // ---- keepers --------------------------------------------------------------------------------------------------------

  // Today's stock of a good; 0 = unlimited. EP2: base stock x (0.5 + P / 200) once the market moves (§5.3).
  stockMax(server, shop, good) {
    var max = Number(good.stock || 0)
    var market = this.market(shop.market)
    if (max <= 0 || !this.pFn || market.roving) return max
    return Math.max(1, Math.round(max * (0.5 + this.prosperity(market) / 200)))
  },

  // A shop's keepers: its own tag, the spot tag of every npcs.toml kind with that shop, and its [[shop]] `keepers` tags
  // (Fuze's ttl.npc.fuze sells intel without a shop kind of his own).
  keeperTags(shopId) {
    var tags = [this.TAG + shopId]
    ;((this.find(this.conf().shop, shopId) || {}).keepers || []).forEach(t => tags.push(String(t)))
    ;((TtlData.npcs && TtlData.npcs.kind) || []).forEach(k => { if (String(k.shop || '') === String(shopId)) tags.push(`ttl.npc.${k.id}`) })
    return tags
  },

  near(server, player, shopId) {
    var reach = Number(this.set().reach || 8)
    var name = String(player.username)
    return this.keeperTags(shopId).some(t => TtlCmd.run(server, `execute as ${name} at @s if entity @e[tag=${t},distance=..${reach}]`) > 0)
  },

  // ---- buying ---------------------------------------------------------------------------------------------------------

  // The give command for a good (Iron's scrolls carry their spell in irons_spellbooks:spell_container, Wave 0 probe `scroll`).
  giveCmd(player, good) {
    var item = String(good.item)
    if (good.spell) {
      var comp = `{data:[{id:"${good.spell.id}",index:0,level:${Number(good.spell.level)},locked:1b}],maxSpells:1,mustEquip:0b,spellWheel:0b}`
      item += `[irons_spellbooks:spell_container=${comp}]`
    }
    return `give ${player.username} ${item} ${Number(good.count || 1)}`
  },

  buy(server, player, shopId, goodId, arg) {
    var shop = this.shop(shopId)
    this.inShop(shop, goodId, server)
    var good = this.good(goodId)
    var why = this.refusal(server, player, shopId, goodId, arg)
    if (why) return { ok: false, error: why }
    if (!this.near(server, player, shopId)) return { ok: false, error: `You must stand by the ${shop.title} to buy.` }
    var price = this.price(server, player, shopId, goodId, arg)
    if (!TtlEcon.canPay(player, price)) return { ok: false, error: `You cannot pay ${TtlEcon.text(price)}.` }
    if (!TtlEcon.charge(server, player, price, `shop:${shop.market}:${good.id}`)) return { ok: false, error: `You cannot pay ${TtlEcon.text(price)}.` }
    if (good.kind) {
      var out
      try {
        out = this.services[String(good.kind)].deliver(server, player, shop, good, arg) || { ok: true }
      } catch (e) {
        console.error(`[ttl] shop: service ${good.kind} for ${player.username} failed: ${e}`)
        out = { ok: false, error: 'That cannot be done right now.' }
      }
      if (!out.ok) {
        TtlEcon.pay(server, player, price, 'shop:refund')
        return { ok: false, error: `${out.error || 'That cannot be done right now.'} Your coins are returned.` }
      }
    } else if (!(TtlCmd.run(server, this.giveCmd(player, good)) > 0)) {
      console.error(`[ttl] shop: giving ${good.item} to ${player.username} failed, refunding ${price}`)
      TtlEcon.pay(server, player, price, 'shop:refund')
      return { ok: false, error: 'The shopkeeper fumbles the goods. Your coins are returned.' }
    }
    var st = this.sread(server)
    st.sold[`${shop.id}:${good.id}`] = Number(st.sold[`${shop.id}:${good.id}`] || 0) + 1
    st.demand[`${shop.market}:${good.id}`] = Number(st.demand[`${shop.market}:${good.id}`] || 0) + 1
    st.coffer[shop.market] = Number(st.coffer[shop.market] || 0) + Math.floor(price * Number(this.set().coffer_pct || 0))
    this.swrite(server, st)
    var pv = this.pread(player)
    pv.bought[good.id] = Number(pv.bought[good.id] || 0) + 1
    this.pwrite(player, pv)
    console.info(`[ttl] shop: ${player.username} bought ${good.id} at ${shop.id} for ${price} bronze`)
    var hook = this.hooks[String(shop.id)]
    if (hook && hook.after) {
      try {
        hook.after(server, player, shop, good, price)
      } catch (e) {
        console.error(`[ttl] shop: after-purchase hook of ${shop.id} failed: ${e}`)
      }
    }
    var prep = this.market(shop.market).purchase_rep || {} // market.toml: what others think of trading here (the Church, the Seam Market)
    Object.keys(prep).forEach(f => TtlRep.add(server, player, f, Number(prep[f]), `trade at ${shop.market}`))
    if (typeof TtlMarket !== 'undefined') TtlMarket.sold(server, shop.market, price) // EP2: trade moves prosperity
    if (typeof TtlBook !== 'undefined') { // chapter 25 (quests/book.js)
      if (!this.market(shop.market).roving) TtlBook.markets(player, shop.market)
      if (String(good.kind || '') === 'intel') TtlBook.mark(player, 'trade', 'intel')
    }
    return { ok: true, price: price }
  },

  // ---- the screen -----------------------------------------------------------------------------------------------------

  itemName(good) {
    if (good.title) return String(good.title)
    if (good.spell) {
      var sp = String(good.spell.id).replace(/^.*:/, '').split('_').map(w => this.cap(w)).join(' ')
      return `Scroll: ${sp} (Lv ${good.spell.level})`
    }
    var name = ''
    try {
      name = String(Item.of(String(good.item)).getHoverName().getString())
    } catch (e) {
      name = ''
    }
    if (!name) name = String(good.item).replace(/^.*:/, '').split('_').map(w => this.cap(w)).join(' ')
    return Number(good.count || 1) > 1 ? `${good.count}× ${name}` : name
  },

  pBand(p) {
    return p >= 150 ? 'Thriving' : p >= 85 ? 'Steady' : p >= 50 ? 'Struggling' : 'Desperate'
  },

  open(server, player, shopId) {
    var shop = this.shop(shopId)
    var refuse = this.shopRefusal(server, player, shop)
    if (refuse) throw refuse
    if (!this.near(server, player, shopId)) throw `You must stand by the ${shop.title} to trade.`
    var market = this.market(shop.market)
    var fac = String(market.faction || '')
    var items = []
    var self = this
    var header = market.roving ? ['A travelling stall: here today, gone tomorrow'] : [`Market: ${self.cap(market.id)} (${self.pBand(self.prosperity(market))})`]
    if (typeof TtlMarket !== 'undefined' && !market.roving) header = header.concat(TtlMarket.headerLines(server, market))
    items.push({ slot: 4, item: 'minecraft:oak_sign', name: shop.title, color: '#FDC300',
      lore: header.concat([
        `You: guild rank ${self.guildName(player)}${fac ? ` · ${self.factionName(fac)} ${self.cap(self.band(player, fac))}` : ''}`,
        `Your coins: ${TtlEcon.text(TtlEcon.balance(player)) || '0 bronze'}`]) })
    var slot = 9
    self.goodsOf(server, shop).forEach(gid => {
      if (slot > 44) return
      var good = self.good(gid)
      var why = self.refusal(server, player, shop.id, gid)
      var price = self.price(server, player, shop.id, gid)
      var stock = self.stockLeft(server, shop, good)
      var lim = self.limitLeft(player, good)
      var lore = [`Price: ${TtlEcon.text(price)}`, `Tier ${good.tier}${stock >= 0 ? ` · ${stock} left today` : ''}${lim >= 0 ? ` · ${lim} more this week` : ''}`]
      if (why) lore.push(why)
      if (good.text) lore.push(String(good.text))
      var entry = { slot: slot++, item: String(good.item), name: self.itemName(good), color: why ? '#777777' : '#FFFFFF', lore: lore }
      if (Number(good.count || 1) > 1) entry.count = Math.min(64, Number(good.count))
      var svc = good.kind ? self.services[String(good.kind)] : null
      var pick = svc && svc.pick ? svc.pick(server, player, shop, good) : null
      if (pick && !why) entry.command = pick
      else if (!why) entry.command = `ttl shop buy ${shop.id} ${gid}`
      items.push(entry)
    })
    var hook = self.hooks[String(shop.id)]
    if (hook && hook.buttons) {
      try {
        ;(hook.buttons(server, player, shop) || []).forEach(b => items.push(b))
      } catch (e) {
        console.error(`[ttl] shop: buttons of ${shop.id} failed: ${e}`)
      }
    }
    if (typeof TtlMarket !== 'undefined' && shop.buys) items.push({ slot: 50, item: 'minecraft:hopper', name: 'Sell to the city', color: '#2ECC71', lore: ['What this market wants today'], command: `ttl shop wants ${shop.id}` })
    if (typeof TtlReq !== 'undefined' && !market.roving) items.push({ slot: 51, item: 'minecraft:writable_book', name: 'Work for the city', color: '#FDC300', lore: ['City orders paid from the coffer'], command: `ttl req board city ${shop.id}` }) // GD-T13a
    // One tick later: an Easy NPC button ("Browse wares") runs its CLOSE_DIALOG after the command, and that closes whatever
    // screen the player has open by then (Easy NPC 7.19 ActionHandler: serverPlayer.closeContainer()), so a menu opened at
    // once was shut again in the same tick (29/11/2026).
    var menu = `ttlmenu ${player.username} ${JSON.stringify({ title: shop.title, rows: 6, items: items })}`
    server.scheduleInTicks(1, () => server.runCommandSilent(menu))
    return items.length - 1
  },

  // story/cast.js: right-click on an entity tagged ttl.shop.<id> opens that shop (sneak keeps the entity's own click).
  // Returns true when the click was taken.
  onClick(player, entity, hand) {
    var shopId = ''
    var arr = entity.getTags().toArray()
    for (var i = 0; i < arr.length; i++) {
      var t = String(arr[i])
      if (t.indexOf(this.TAG) === 0 && t !== 'ttl.shop.testkeeper') shopId = t.substring(this.TAG.length)
    }
    if (!shopId || !this.find(this.conf().shop, shopId)) return false
    try {
      if (player.isCrouching() && TtlData.npcs.settings.sneak_bypass === true) return false
    } catch (e) {
      // not a player that can crouch
    }
    if (hand !== 'MAIN_HAND') return true
    var key = `${entity.uuid}|${player.username}`
    if (this.lastClick[key] && Date.now() - this.lastClick[key] < 600) return true
    this.lastClick[key] = Date.now()
    try {
      this.open(player.getServer(), player, shopId)
    } catch (e) {
      player.tell(Text.red(String(e)))
    }
    return true
  },

  // The `shops` step of world_day: today's stock refills, demand halves (§4.2 "halves every Market Day").
  daily(server) {
    if (typeof TtlMarket !== 'undefined') return TtlMarket.marketDay(server, 'world_day') // EP2: Market Day owns stock, demand, P
    this.restock(server)
  },

  // Today's stock refills, demand halves (§4.2 "halves every Market Day").
  restock(server) {
    var st = this.sread(server)
    st.sold = {}
    Object.keys(st.demand).forEach(k => {
      st.demand[k] = Math.floor(Number(st.demand[k]) / 2)
      if (st.demand[k] <= 0) delete st.demand[k]
    })
    st.day = TtlDay.index(Date.now())
    this.swrite(server, st)
  },

  // Every good's item resolves in this pack (rule 4); the list of unknown ids.
  unknownItems() {
    var bad = []
    ;(this.conf().good || []).forEach(g => {
      if (g.kind) return // a service good gives no item
      try {

        if (Item.of(String(g.item)).isEmpty()) bad.push(String(g.item))
      } catch (e) {
        bad.push(String(g.item))
      }
    })
    return bad
  }
}

TtlDay.step(50, 'shops', (server, day) => TtlShop.daily(server))

ServerEvents.loaded(event => {
  try {
    var bad = TtlShop.unknownItems()
    if (bad.length) console.error(`[ttl] shop: unknown item ids in shops.toml: ${bad.join(', ')}`)
  } catch (e) {
    console.error(`[ttl] shop: item check failed: ${e}`)
  }
})
