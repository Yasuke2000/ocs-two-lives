// priority: 60
// Lightman's Currency hooks (EP5, world/build/ECONOMY_POLITICS_DESIGN.md §5.7; knobs market.toml [politics.*],
// [nation_market]). Reached through NativeEvents.onEvent like Tombstone's CaptureSoulEvent (compat/tombstone_bosses.js);
// the Wave 0 probe `trade_event` showed the three TradeEvent inner classes register and fire (receipt probe_tensura.json).
//   PreTradeEvent   the embargo: a buyer whose nation is at active war with the nation whose claims hold the trader gets
//                   addDenial (TtlPolitics.tradeRefusal); a refusal of a later rule (GD-T12a) too.
//   PostTradeEvent  getPricePaid (core value = bronze, MasterCoinList.json) at the trader's position counts as trade volume:
//                   for the nation market of the nation whose claims hold it (TtlNationMarket.volume: its P on Market Day),
//                   for a trade pact between the buyer's nation and that nation (TtlPolitics.pactVolume), and for a canon
//                   market whose graph node lies within [politics.shops] domain_radius (TtlMarket.shopVolume: + ln(1 +
//                   volume / volume_div) to its P on Market Day).
//   Tax Collector   lightmanscurrency:tax_block placed by anyone but a nation's owner, or outside the owner's claims, is
//                   cancelled (TtlPolitics.taxRefusal). The rate cap is Lightman's own config [taxes] maxTaxRate.
//   TradeCostEvent  the festival's market fair (SO-E3, ECONOMY §5.10 E3; backlog 12/2026): a stall inside the claims of a
//                   nation whose festival runs gives TtlFeast.fairPct percent off (settle.toml [feast.festival]
//                   stall_discount 15 = x0.85, giveDiscount). Players still set their own prices; nothing else is changed.
// API: TtlLightman.onTrade(server, buyerUuid, dim, x, z, bronze, why) (the PostTradeEvent body; test hook) · registered()
const TtlLightman = {
  CLS: 'io.github.lightman314.lightmanscurrency.api.events.TradeEvent$',
  reg: {},
  server: null,

  registered() {
    return this.reg.pre === 'ok' && this.reg.post === 'ok' && this.reg.cost === 'ok'
  },

  // {uuid, dim, x, z} of a trade event, or null (no player, a network trader without a place).
  where(ev) {
    // An event without a trade context (the Wave 0 probe `guild_jar` fires one, live log 29/11/2026) throws a
    // NullPointerException here: it has no buyer, so there is nothing to refuse or count.
    try {
      if (!ev.hasPlayerReference()) return null
    } catch (e) {
      return null
    }
    var t = ev.getTrader()
    if (!t || !t.hasWorldPosition()) return null
    var pos = t.getPos()
    var lvl = t.getLevel()
    return { uuid: String(ev.getPlayerReference().id), dim: lvl ? String(lvl.location()) : '', x: Number(pos.getX()), z: Number(pos.getZ()) }
  },

  pre(ev) {
    var s = this.server
    if (!s) return
    var w = this.where(ev)
    if (!w) return
    var why = TtlPolitics.tradeRefusal(s, w.uuid, w.dim, w.x, w.z)
    if (!why) return
    ev.addDenial(Text.of(why))
    console.info(`[ttl] lightman: trade refused for ${w.uuid} at ${w.x} ${w.z}: ${why}`)
  },

  post(ev) {
    var s = this.server
    if (!s) return
    var w = this.where(ev)
    if (!w) return
    var paid = ev.getPricePaid()
    var bronze = paid && !paid.isEmpty() ? Number(paid.getCoreValue()) : 0
    if (bronze > 0) this.onTrade(s, w.uuid, w.dim, w.x, w.z, bronze, 'trade')
  },

  // The discount in percent for a trade at a stall at (dim, x, z) now: the host nation's festival (0 = none).
  costPct(server, dim, x, z) {
    if (typeof TtlFeast === 'undefined') return 0
    return Number(TtlFeast.fairPct(server, TtlPolitics.landOf(server, dim, x, z))) || 0
  },

  cost(ev) {
    var s = this.server
    if (!s) return
    var w = this.where(ev)
    if (!w) return
    var pct = this.costPct(s, w.dim, w.x, w.z)
    if (pct > 0) ev.giveDiscount(pct)
  },

  onTrade(server, uuid, dim, x, z, bronze, why) {
    var n = Math.floor(Number(bronze))
    if (!(n > 0)) return
    var land = TtlPolitics.landOf(server, dim, x, z)
    var out = []
    if (land) {
      if (TtlNationMarket.volume(server, land, n)) out.push(`nation market ${land}`)
      if (TtlPolitics.pactVolume(server, TtlPolitics.natKeyOf(server, uuid), land, n)) out.push('trade pact')
    }
    var m = TtlMarket.shopVolume(server, dim, x, z, n)
    if (m) out.push(`market ${m}`)
    if (out.length) console.info(`[ttl] lightman: ${why} of ${n} bronze at ${Math.floor(x)} ${Math.floor(z)} counted for ${out.join(', ')}`)
  }
}

;[['pre', 'PreTradeEvent'], ['post', 'PostTradeEvent'], ['cost', 'TradeCostEvent']].forEach(p => {
  try {
    var cls = Java.loadClass(TtlLightman.CLS + p[1])
    NativeEvents.onEvent(cls, ev => {
      try {
        if (p[0] === 'pre') TtlLightman.pre(ev)
        else if (p[0] === 'cost') TtlLightman.cost(ev)
        else TtlLightman.post(ev)
      } catch (e) {
        console.error(`[ttl] lightman: ${p[1]} handler failed: ${e}`)
      }
    })
    TtlLightman.reg[p[0]] = 'ok'
  } catch (e) {
    TtlLightman.reg[p[0]] = String(e)
    console.error(`[ttl] lightman: ${p[1]} not registered (no embargo or trade volume from player shops): ${e}`)
  }
})

TtlLightman.started = false
ServerEvents.tick(event => {
  if (TtlLightman.started) return
  TtlLightman.started = true
  TtlLightman.server = event.server
})

BlockEvents.placed(event => {
  try {
    var block = String((TtlPolitics.part('tax') || {}).block || 'lightmanscurrency:tax_block')
    if (String(event.block.id) !== block) return
    var p = event.player
    if (!p || !p.isPlayer()) return
    var why = TtlPolitics.taxRefusal(event.level.getServer(), p, event.block.x, event.block.z)
    if (!why) return
    p.tell(Text.red(String(why).replace(/^[a-z]+: /, '')))
    event.cancel()
  } catch (e) {
    console.error(`[ttl] lightman: tax collector check failed: ${e}`)
  }
})
