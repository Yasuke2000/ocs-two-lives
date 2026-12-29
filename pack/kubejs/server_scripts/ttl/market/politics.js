// priority: 61
// Market politics (EP5, world/build/ECONOMY_POLITICS_DESIGN.md §5.6, §5.10 E1; knobs design/data/market.toml [politics.*]).
// POLITICS WITH TEETH: what a soul's nation is and does changes what it pays and where it may trade.
//   Tariff      at canon markets, for members of a player nation only (solo souls pay none): [politics.tariff] base x a
//               relation step (`steps`: favoured 0 · Friendly+ 0.5 · neutral 1 · Unfriendly or worse 2) read from the nation
//               OWNER's standing with the market's faction (the recognition snapshot `repSnap` while the owner is offline).
//               FAVOURED: the faction is the nation's home faction and the owner is favoured_band (Honored) or better, or
//               the nation is the vassal of a nation favoured there. The Envoy office moves one step toward favoured; a
//               council trade_sanction multiplies it (TtlCouncil.effect 'tariff'); later rules (GD-T12a's tariff_step) add
//               steps through TtlPolitics.stepFns (notice/notice.js registers tariff_step and the western embargo, GD-T12a).
//               [politics.neutral] factions (Dwargon) always charge base x 1, nothing
//               else. market/shop.js +line: price x (1 + tariff) x war demand.
//   War demand  while any war between player nations is active: [politics.war] categories x mult at every market, and
//               they join every market's wants (market/market.js +line).
//   Church      [politics.church] markets refuse souls with the Church's Sense > 0 (TtlNecro.sense) and charge monster
//               races x monster_mult tariff below Friendly; the holy tithe leaves tithe_markets' coffers on Market Day
//               while the tide is light (market/market.js +line, a sink).
//   Embargo     a member of a nation at active war with another nation is refused at that nation's stalls (Lightman
//               traders in its claims: TtlPolitics.tradeRefusal, read by market/lightman.js on PreTradeEvent).
//   Trade pact  (SOCIETY E1) a `trade` treaty needs both nation markets joined by road (TtlPolitics.tradeGate,
//               nations/treaties.js +line); the world_day step `politics` (order 58) pays, on the first run of an ISO
//               week, each nation pact_k x ln(1 + volume / volume_div), volume = its members' trade at the other nation's
//               stalls last week (market/lightman.js), FROM THE OTHER NATION'S MARKET COFFER, at most pact_cap; nothing
//               while the two are at war.
//   Nation tax  Lightman's Tax Collector only by a nation's owner inside its own claims (TtlPolitics.taxRefusal,
//               market/lightman.js BlockEvents.placed); its rate cap is Lightman's own [taxes] maxTaxRate.
// Hooks: TtlPolitics.stepFns.push(fn(server, player, market, nationKey) -> steps (+ worse, - better))
//        TtlPolitics.refusalFns.push(fn(server, player, market) -> reason | null)   (GD-T12a: western embargo)
// API: tariff(server, player, market) -> fraction · priceMult(server, player, market, good) · shopRefusal(server, player,
//      market) · warActive(server) · warGoods() · tradeRefusal(server, buyerUuid, dim, x, z) · taxRefusal(server, player, x,
//      z) · tradeGate(server, a, b) · pactDay(server, force) · tithe(server, st) · lines(server, player)
// Server persistentData `ttl.politics` (JSON {pact: {"<a>><b>": bronze this week}, wk, paid: [{wk, a, b, n}], church: [market]
//   (test override of [politics.church] markets)}).
const TtlPolitics = {
  KEY: 'ttl.politics',
  stepFns: [],
  refusalFns: [],
  testMonster: {},

  conf() {
    return (TtlData.market && TtlData.market.politics) || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  read(server) {
    var v = {}
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.KEY)
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] politics: state unreadable, starting empty: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.pact || typeof v.pact !== 'object') v.pact = {}
    if (!Array.isArray(v.paid)) v.paid = []
    if (!Array.isArray(v.church)) v.church = []
    return v
  },

  write(server, v) {
    v.paid = v.paid.slice(-20)
    TtlStore.putJSON(server.persistentData, this.KEY, v)
  },

  // ---- standing ------------------------------------------------------------------------------------------------------

  nation(server, player) {
    try {
      return typeof TtlNations !== 'undefined' ? TtlNations.of(server, player) : null
    } catch (e) {
      return null
    }
  },

  // The nation owner's band rank with a faction: live while online, else the recognition snapshot, else neutral (2).
  ownerRank(server, rec, faction) {
    if (!rec || !rec.owner || !faction) return 2
    var p = TtlSub.online(server, rec.owner)
    if (p) {
      try {
        return TtlRep.rank(TtlRep.band(p, faction))
      } catch (e) {
        console.warn(`[ttl] politics: owner band unreadable: ${e}`)
      }
    }
    var snap = rec.repSnap && rec.repSnap.f ? rec.repSnap.f[String(faction)] : undefined
    return snap === undefined ? 2 : Number(snap)
  },

  // Favoured trade: the faction is the nation's home faction and its owner is favoured_band or better; a vassal shares
  // its overlord's favour (a vassal treaty: a = the vassal, b = the overlord).
  favoured(server, key, faction, depth) {
    if (!key || !faction) return false
    var all = TtlNations.all(server)
    var rec = all[String(key)]
    if (!rec) return false
    var need = TtlRep.rank(String(this.part('tariff').favoured_band || 'honored'))
    if (String(rec.home || '') === String(faction) && this.ownerRank(server, rec, faction) >= need) return true
    if ((depth || 0) > 2 || typeof TtlTreaty === 'undefined') return false
    var self = this
    return TtlTreaty.of(server, key).some(t => t.type === 'vassal' && t.a === String(key) && self.favoured(server, t.b, faction, (depth || 0) + 1))
  },

  neutral(market) {
    return (this.part('neutral').factions || []).map(String).indexOf(String(market.faction || '')) >= 0
  },

  churchMarket(server, market) {
    var list = (this.part('church').markets || []).map(String).concat(this.read(server).church)
    return list.indexOf(String(market.id)) >= 0
  },

  monster(player) {
    if (this.testMonster[TtlLife.uuid(player)]) return true // `ttl politics test monster <player> on` (EP7 shops.rcon)
    if (typeof TtlNecro === 'undefined') return false
    var race = String(TtlNecro.race(player) || '').replace(/^.*:/, '')
    return !!race && (this.part('church').monster_races || []).map(String).indexOf(race) >= 0
  },

  // {step, why: [..], nation} of the relation ladder for this soul at this market; step -1 = no tariff (solo, roving).
  relation(server, player, market) {
    if (!market || market.roving) return { step: -1, why: ['no tariff here'] }
    var n = this.nation(server, player)
    if (!n) return { step: -1, why: ['no nation: no tariff'] }
    var steps = this.part('tariff').steps || [0, 0.5, 1, 2]
    var fac = String(market.faction || '')
    if (this.neutral(market)) return { step: 2, why: ['neutral market: the base tariff'], nation: n.key }
    var why = []
    var step = 2
    if (fac) {
      var r = this.ownerRank(server, n.rec, fac)
      step = r >= 3 ? 1 : r === 2 ? 2 : 3
      why.push(`owner ${TtlShop.BANDS[Math.max(0, Math.min(5, r))]}`)
      if (this.favoured(server, n.key, fac, 0)) {
        step = 0
        why.push('favoured trade')
      }
    } else why.push('no faction: neutral')
    if (step > 0 && typeof TtlOffice !== 'undefined') {
      try {
        if (Number(TtlOffice.effect(server, n.key, 'band', 0)) > 0) {
          step -= 1
          why.push('the Envoy')
        }
      } catch (e) {
        console.warn(`[ttl] politics: envoy office unreadable: ${e}`)
      }
    }
    var self = this
    this.stepFns.forEach(fn => {
      try {
        var d = Number(fn(server, player, market, n.key)) || 0
        if (d) {
          step += d
          why.push(`rule ${d > 0 ? '+' : ''}${d}`)
        }
      } catch (e) {
        console.error(`[ttl] politics: a tariff step hook failed: ${e}`)
      }
    })
    step = Math.max(0, Math.min(steps.length - 1, step))
    return { step: step, why: why, nation: n.key }
  },

  // The tariff (a fraction of the price) this soul pays at a canon market.
  tariff(server, player, market) {
    var rel = this.relation(server, player, market)
    if (rel.step < 0) return 0
    var t = this.part('tariff')
    var steps = t.steps || [0, 0.5, 1, 2]
    var out = this.num(t.base, 0.05) * Number(steps[rel.step])
    if (this.neutral(market)) return this.num(t.base, 0.05)
    if (typeof TtlCouncil !== 'undefined' && rel.nation) {
      try {
        out *= Number(TtlCouncil.effect(server, rel.nation, 'tariff', 1)) // SO-P3: a council trade_sanction, a world law
      } catch (e) {
        console.error(`[ttl] politics: council tariff failed: ${e}`)
      }
    }
    if (this.churchMarket(server, market) && this.monster(player)) {
      var band = 2
      try {
        band = TtlRep.rank(TtlRep.band(player, String(this.part('church').faction || 'holy_church')))
      } catch (e) {
        band = 2
      }
      if (band < 3) out *= this.num(this.part('church').monster_mult, 1.5)
    }
    return Math.round(out * 10000) / 10000
  },

  // ---- war demand ----------------------------------------------------------------------------------------------------

  warActive(server) {
    if (typeof TtlNations === 'undefined') return false
    var all = TtlNations.all(server)
    return Object.keys(all).some(k => (all[k].wars || []).some(w => {
      try {
        return TtlNations.atWar(server, k, w.with)
      } catch (e) {
        return false
      }
    }))
  },

  warGoods() {
    return (this.part('war').categories || []).map(String)
  },

  // market/shop.js price (+line): x (1 + tariff) x war demand.
  priceMult(server, player, market, good) {
    var m = 1 + this.tariff(server, player, market)
    if (!market.roving && this.warGoods().indexOf(String(good.category)) >= 0 && this.warActive(server)) m *= this.num(this.part('war').mult, 1.25)
    return m
  },

  // ---- refusals ------------------------------------------------------------------------------------------------------

  // market/shop.js shopRefusal (+line): the Church's markets and later rules (GD-T12a).
  shopRefusal(server, player, market) {
    if (!market || market.roving) return null
    if (this.churchMarket(server, market) && typeof TtlNecro !== 'undefined') {
      try {
        if (Number(TtlNecro.sense(player) || 0) > 0) return 'The Church will not serve one it senses darkness in.'
      } catch (e) {
        console.warn(`[ttl] politics: sense unreadable: ${e}`)
      }
    }
    // EP7: market.toml `refuse_monsters` ("always" or a band: refused while the soul's band with the market's faction is
    // that band or worse) for souls of a monster race (Marris: the Falmuth seed; Lubelius: at Unfriendly).
    var rm = String(market.refuse_monsters || '')
    if (rm && this.monster(player)) {
      var fac = String(market.faction || '')
      var shut = rm === 'always' || !fac || TtlRep.rank(TtlRep.band(player, fac)) <= TtlRep.rank(rm)
      if (shut) return rm === 'always' ? 'The clerks here serve no monster.' : `They serve no monster at ${TtlRep.band(player, fac)} standing.`
    }
    // market.toml `min_band`: a market that opens only at this band with its faction (the Seam Market Court).
    var mb = String(market.min_band || '')
    if (mb && market.faction && TtlRep.rank(TtlRep.band(player, String(market.faction))) < TtlRep.rank(mb)) {
      return 'They look through you. This market serves friends only, and nobody here knows you yet.'
    }
    for (var i = 0; i < this.refusalFns.length; i++) {
      try {
        var r = this.refusalFns[i](server, player, market)
        if (r) return String(r)
      } catch (e) {
        console.error(`[ttl] politics: a refusal hook failed: ${e}`)
      }
    }
    return null
  },

  // The nation whose claims hold x z in the overworld ('' when none).
  landOf(server, dim, x, z) {
    if (String(dim) !== TtlLife.OVERWORLD) return ''
    try {
      return String(TtlNationClaims.teamAt(server, TtlLife.OVERWORLD, Math.floor(x), Math.floor(z)) || '')
    } catch (e) {
      return ''
    }
  },

  natKeyOf(server, uuid) {
    var all = TtlNations.all(server)
    var keys = Object.keys(all)
    for (var i = 0; i < keys.length; i++) {
      try {
        if (TtlNations.membersOf(keys[i]).map(String).indexOf(String(uuid)) >= 0) return keys[i]
      } catch (e) {
        // no party data
      }
    }
    return ''
  },

  // The embargo (market/lightman.js PreTradeEvent): a stall in the claims of a nation at active war with the buyer's.
  tradeRefusal(server, buyerUuid, dim, x, z) {
    if (this.part('embargo').enabled === false) return null
    var land = this.landOf(server, dim, x, z)
    if (!land) return null
    var mine = this.natKeyOf(server, buyerUuid)
    if (!mine || mine === land) return null
    if (TtlNations.atWar(server, mine, land)) return `Embargo: ${(TtlNations.all(server)[land] || {}).name || 'this nation'} is at war with your nation.`
    return null
  },

  // The nation tax (market/lightman.js BlockEvents.placed): a Tax Collector only by an owner inside its own claims.
  taxRefusal(server, player, x, z) {
    var n = this.nation(server, player)
    if (!n) return 'nonation: only a nation\'s owner may set up a Tax Collector'
    if (String(n.team.getOwner()) !== TtlLife.uuid(player)) return 'notowner: only the owner of the nation may set up a Tax Collector'
    if (this.landOf(server, TtlLife.dimensionOf(player), x, z) !== n.key) return `claims: a Tax Collector stands in ${n.rec.name}'s own claims`
    return null
  },

  // ---- trade pacts (SOCIETY E1) ----------------------------------------------------------------------------------------

  // nations/treaties.js +line: a trade pact needs both nation markets and a road between them.
  tradeGate(server, a, b) {
    var all = TtlNations.all(server)
    var bad = [a, b].filter(k => !TtlNationMarket.of(server, k))
    if (bad.length) throw `A trade pact needs a nation market on both sides (${bad.map(k => (all[k] || {}).name || k).join(', ')} ${bad.length === 1 ? 'has' : 'have'} none: /ttl nation market found).`
    if (!TtlNationMarket.linked(server, a, b)) throw `A trade pact needs the two nation markets joined by road (${(all[a] || {}).name} and ${(all[b] || {}).name} are not).`
  },

  // market/lightman.js PostTradeEvent: a member of `buyer` traded `bronze` at a stall of `land`.
  pactVolume(server, buyer, land, bronze) {
    if (!buyer || !land || buyer === land || typeof TtlTreaty === 'undefined' || !TtlTreaty.has(server, buyer, land, 'trade')) return false
    var v = this.read(server)
    var k = `${buyer}>${land}`
    v.pact[k] = Number(v.pact[k] || 0) + Number(bronze)
    this.write(server, v)
    return true
  },

  pactIncome(volume) {
    var c = this.part('pact')
    var n = Math.floor(this.num(c.pact_k, 20) * Math.log(1 + Number(volume) / this.num(c.volume_div, 100)))
    return Math.max(0, Math.min(TtlEcon.amount(c.pact_cap || { gold: 5 }), n))
  },

  // The world_day step `politics`: on the first run of an ISO week (or forced) every trade pact pays last week's income.
  pactDay(server, force) {
    var v = this.read(server)
    var wk = TtlEcon.weekKey()
    if (!force && v.wk === wk) return 0
    var prev = v.pact
    v.pact = {}
    v.wk = wk
    var paid = 0
    var self = this
    var seen = {}
    var all = TtlNations.all(server)
    ;(typeof TtlTreaty !== 'undefined' ? TtlTreaty.state(server).list : []).filter(t => t.type === 'trade').forEach(t => {
      var id = `${t.a}|${t.b}`
      if (seen[id]) return
      seen[id] = 1
      if (TtlNations.atWar(server, t.a, t.b)) {
        console.info(`[ttl] politics: trade pact ${t.a}-${t.b} pays nothing (at war)`)
        return
      }
      if (typeof TtlCovert !== 'undefined' && (TtlCovert.disrupted(server, t.a) || TtlCovert.disrupted(server, t.b))) {
        console.info(`[ttl] politics: trade pact ${t.a}-${t.b} pays nothing (disrupted, SO-I4)`)
        return
      }
      ;[[t.a, t.b], [t.b, t.a]].forEach(pr => {
        var me = pr[0]
        var other = pr[1]
        var want = self.pactIncome(Number(prev[`${me}>${other}`] || 0))
        if (want <= 0) return
        var got = TtlNationMarket.cofferTake(server, other, want)
        if (got <= 0) return
        var nall = TtlNations.all(server)
        if (!nall[me]) return
        nall[me].treasury = Number(nall[me].treasury || 0) + got
        TtlNations.save(server, nall)
        paid += got
        v.paid.push({ wk: wk, a: me, b: other, n: got })
        console.info(`[ttl] politics: trade pact: ${(all[me] || {}).name} earns ${got} bronze from ${(all[other] || {}).name}'s market coffer`)
        try {
          if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, me, 'pact', { what: `the trade pact with ${(all[other] || {}).name} paid ${TtlEcon.text(got)} into the treasury` }, { key: `pact:${wk}:${other}` })
        } catch (e) {
          console.error(`[ttl] politics: pact ledger line failed: ${e}`)
        }
      })
    })
    this.write(server, v)
    return paid
  },

  // ---- the holy tithe (market/market.js marketDay +line, before the day's spending is reset) ---------------------------

  tithe(server, st) {
    var c = this.part('church')
    var tide = ''
    try {
      tide = typeof TtlChronicle !== 'undefined' ? String(TtlChronicle.tide(server) || '') : ''
    } catch (e) {
      tide = ''
    }
    if (tide !== 'light') return 0
    var out = 0
    var self = this
    ;(c.tithe_markets || []).map(String).forEach(mid => {
      var n = Math.min(Number(st.coffer[mid] || 0), Math.floor(Number(st.spent[mid] || 0) * self.num(c.tithe_pct, 0.05)))
      if (n <= 0) return
      st.coffer[mid] = Number(st.coffer[mid] || 0) - n
      out += n
    })
    if (out > 0) console.info(`[ttl] politics: the holy tithe takes ${out} bronze from the western coffers`)
    return out
  },

  // ---- read-outs -----------------------------------------------------------------------------------------------------

  lines(server, player) {
    var out = []
    var self = this
    var n = this.nation(server, player)
    out.push(n ? `Market politics for ${n.rec.name}:` : 'Market politics: you belong to no nation, so you pay no tariffs.')
    TtlMarket.markets().forEach(m => {
      var rel = self.relation(server, player, m)
      if (rel.step < 0) return
      out.push(`  ${TtlMarket.title(m.id)}: tariff ${Math.round(self.tariff(server, player, m) * 1000) / 10}% (${rel.why.join(', ')})`)
    })
    if (n && typeof TtlNotice !== 'undefined') try { TtlMarket.markets().forEach(m => { if (TtlNotice.embargo(server, n.key, m.id)) out.push(`  ${TtlMarket.title(m.id)}: EMBARGO after a dark deed (the World's Notice, /ttl notice).`) }) } catch (e) { console.warn(`[ttl] politics: notice lines failed: ${e}`) } // GD-T12a
    if (this.warActive(server)) out.push(`  War demand: ${this.warGoods().join(', ')} x${this.num(this.part('war').mult, 1.25)} at every market.`)
    if (n && typeof TtlTreaty !== 'undefined') {
      var v = this.read(server)
      TtlTreaty.of(server, n.key).filter(t => t.type === 'trade').forEach(t => {
        var other = t.a === n.key ? t.b : t.a
        out.push(`  Trade pact with ${(TtlNations.all(server)[other] || {}).name || other}: ${TtlEcon.text(Number(v.pact[`${n.key}>${other}`] || 0)) || 'nothing'} traded at their stalls this week.`)
      })
    }
    return out
  }
}

TtlDay.step(58, 'politics', (server, day) => TtlPolitics.pactDay(server, false))

// Players: /ttl politics                        tariffs at the canon markets, war demand, your trade pacts
// Ops:     /ttl politics test church <market> on|off | monster <player> on|off | trade <buyer> <x> <z> <bronze> | home <player> <faction|none> | pact | reset
//          /ttl politics expect <player> tariff <market> <fraction> | trade <x> <z> ok|refused | taxplace <x> <z> ok|<reason> |
//                                   waractive yes|no | pact <otherPlayer> <bronze> | hooks ok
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
      console.info(`[ttl] politics: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var v = TtlPolitics.read(s)
    if (a[0] === 'church') {
      TtlMarket.market(a[1])
      v.church = v.church.filter(m => m !== a[1])
      if (a[2] !== 'off') v.church.push(a[1])
      TtlPolitics.write(s, v)
    } else if (a[0] === 'monster') {
      var mp = who(s, a[1])
      if (a[2] === 'off') delete TtlPolitics.testMonster[TtlLife.uuid(mp)]
      else TtlPolitics.testMonster[TtlLife.uuid(mp)] = true
    } else if (a[0] === 'trade') {
      var p = who(s, a[1])
      TtlLightman.onTrade(s, TtlLife.uuid(p), TtlLife.OVERWORLD, Number(a[2]), Number(a[3]), Number(a[4]), 'test')
    } else if (a[0] === 'home') {
      var hp = who(s, a[1])
      var hn = TtlNations.of(s, hp)
      if (!hn) throw `${a[1]} is in no nation`
      var all = TtlNations.all(s)
      all[hn.key].home = a[2] === 'none' ? '' : String(a[2])
      TtlNations.save(s, all)
    } else if (a[0] === 'pact') say(ctx, `politics: pact income paid ${TtlPolitics.pactDay(s, true)} bronze`)
    else if (a[0] === 'reset') s.persistentData.remove(TtlPolitics.KEY)
    else throw 'politics test church <market> on|off | monster <player> on|off | trade <buyer> <x> <z> <bronze> | home <player> <faction|none> | pact | reset'
    say(ctx, `politics: test ${a.join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var want = a[a.length - 1]
    var got
    var ok = null
    if (a[0] === 'hooks') got = TtlLightman.registered() ? 'ok' : 'missing'
    else if (a[0] === 'waractive') got = TtlPolitics.warActive(s) ? 'yes' : 'no'
    else {
      var p = who(s, a[0])
      if (a[1] === 'tariff') {
        var t = TtlPolitics.tariff(s, p, TtlMarket.market(a[2]))
        got = String(t)
        ok = Math.abs(t - Number(want)) < 0.0001
      } else if (a[1] === 'trade') got = TtlPolitics.tradeRefusal(s, TtlLife.uuid(p), TtlLife.OVERWORLD, Number(a[2]), Number(a[3])) ? 'refused' : 'ok'
      else if (a[1] === 'taxplace') {
        var r = TtlPolitics.taxRefusal(s, p, Number(a[2]), Number(a[3]))
        got = r ? String(r).split(':')[0] : 'ok'
      } else if (a[1] === 'pact') {
        var mine = TtlPolitics.natKeyOf(s, TtlLife.uuid(p))
        var other = TtlPolitics.natKeyOf(s, TtlLife.uuid(who(s, a[2])))
        got = String(Number(TtlPolitics.read(s).pact[`${mine}>${other}`] || 0))
      } else throw 'politics expect <player> tariff <market> <n> | trade <x> <z> ok|refused | taxplace <x> <z> ok|<reason> | pact <player> <n>; politics expect waractive yes|no | hooks ok'
    }
    if (ok === null) ok = got === want
    if (!ok) throw `politics ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `politics ${a.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('politics')
    .executes(logged(ctx => {
      var p = ctx.source.getPlayerOrException()
      if (TtlLife.phase(p) !== 'life2') throw 'Market politics are for souls in their second life.'
      TtlPolitics.lines(server(ctx), p).forEach(l => say(ctx, l))
      return 1
    }))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect))))))
})
