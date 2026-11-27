// priority: 61
// Intelligence (SO-I1 + SO-M4, SOCIETY_RESEARCH I1/M4, ECONOMY_POLITICS_DESIGN §4.6 + §5.10; knobs design/data/shops.toml
// [intel], tokens sidequests.toml [intel]). Information only (ECONOMY §9 #9): nothing here touches blocks, items, skills or
// a soul's story. Two brokers sell one report per soul per day between them (the daily budget of SOCIETY §2.4 #5):
// Fuze in Blumund's guild hall (the light lane: cheap and normal; [[shop]] fuze_intel, keeper tag ttl.npc.fuze) and Laplace
// (the dark lane, market/laplace.js, the only one with covert). A report is a shop SERVICE good (kind = "intel", safety =
// cheap | normal | covert): the click opens a chooser of nations, then `/ttl shop buy <shop> <good> <nation key>` charges
// (a sink) and TtlIntel.report runs. A report lists the target's treasury band, its debt stage, its last muster, its
// treaties (a secret one only on a good roll: [intel.secret] chance per safety; SO-I3, nations/treaties.js), the days
// since each member was last seen and the name slots in use (GD-T1). The safety sets the chance the target nation is told
// "someone bought intelligence on you" ([intel.told]); never who, unless a cheap report is noticed (then the buyer's name).
// Investigation tokens (SO-M4): the first discovery of a sidequests.toml [intel] token_places place gives an Intelligence
// Token (paper with custom data ttl_intel_token; tradeable); `/ttl intel token <nation>` spends one for a normal report that
// always shows secret treaties and does not use up the day's report.
//
// API: TtlIntel.report(server, buyer, nationKey, safety, opts {token}) -> {lines, told, named, secrets}
//      TtlIntel.refusal(server, player, nationKey, token) -> reason | null · TtlIntel.onDiscover(server, player, placeId)
// Player persistentData `ttl.intel` (JSON {day, n, last: {key, safety, at, lines}, tokens: n (given)}).
const TtlIntel = {
  PKEY: 'ttl.intel',
  TOKEN: 'ttl_intel_token',

  conf() {
    return (TtlData.shops && TtlData.shops.intel) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && isFinite(n) ? n : d
  },

  read(player) {
    var day = TtlDay.index(Date.now())
    var v = {}
    try {
      var raw = String(player.persistentData.getString(this.PKEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (v.day !== day) {
      v.day = day
      v.n = 0
    }
    return v
  },

  write(player, v) {
    player.persistentData.putString(this.PKEY, JSON.stringify(v))
  },

  // A nation key from a key or a (case-insensitive) name; '' when neither.
  keyOf(server, raw) {
    raw = String(raw || '')
    if (!raw) return ''
    if (TtlNations.all(server)[raw]) return raw
    var n = TtlNations.byName(server, raw)
    return n ? String(n.key) : ''
  },

  // ---- refusals ------------------------------------------------------------------------------------------------------

  refusal(server, player, key, token) {
    if (TtlLife.phase(player) !== 'life2') return 'Intelligence is sold to souls in their second life.'
    if (!key) return 'Choose a nation first.'
    var all = TtlNations.all(server)
    if (!all[key]) return 'No such nation.'
    var mine = TtlNations.of(server, player)
    if (mine && mine.key === key) return 'You know your own nation better than any broker.'
    if (!token && this.read(player).n >= this.num(this.conf().per_day, 1)) return 'One report a day: the brokers will not sell you another until tomorrow.'
    return null
  },

  // ---- the report ----------------------------------------------------------------------------------------------------

  band(bronze) {
    var bands = this.conf().treasury_bands || [{ below: 100, name: 'empty' }, { below: 1000, name: 'modest' }, { below: 5000, name: 'comfortable' }, { below: 20000, name: 'rich' }]
    for (var i = 0; i < bands.length; i++) if (bronze < Number(bands[i].below)) return String(bands[i].name)
    return String(this.conf().treasury_top || 'overflowing')
  },

  debtLine(rec) {
    var owed = Number(rec.owed || 0)
    if (Number(rec.debuff || 0) > 0) {
      var d = TtlNations.debuffDef(Number(rec.debuff))
      return `in arrears: ${d ? d.name : 'unpaid upkeep'} (${rec.owedWeeks || 0} weeks unpaid)`
    }
    return owed > 0 ? `owes upkeep (${rec.owedWeeks || 0} week${Number(rec.owedWeeks) === 1 ? '' : 's'})` : 'no debts'
  },

  seenLine(server, key) {
    var away = typeof TtlAway !== 'undefined' ? TtlAway.load(server) : {}
    var now = Date.now()
    var online = {}
    server.getPlayerList().getPlayers().forEach(p => { online[TtlLife.uuid(p)] = true })
    return TtlNations.membersOf(key).map(u => {
      var id = String(u)
      var name = TtlNations.nameOfId(server, u)
      if (online[id]) return `${name} (here now)`
      var seen = Number((away[id] || {}).seen || 0)
      return seen ? `${name} (${Math.floor((now - seen) / 86400000)} d ago)` : `${name} (unknown)`
    })
  },

  treaties(server, key) {
    if (typeof TtlTreaty !== 'undefined') return TtlTreaty.of(server, key)
    var all = TtlNations.all(server)
    return Object.keys(all).filter(k => k !== key && TtlNations.allied(server, key, k)).map(k => ({ type: 'alliance', a: key, b: k, secret: false }))
  },

  report(server, buyer, key, safety, opts) {
    opts = opts || {}
    var c = this.conf()
    var all = TtlNations.all(server)
    var rec = all[key]
    if (!rec) throw 'No such nation.'
    var secretChance = opts.token ? 1 : this.num((c.secret || {})[safety], 0)
    var lines = [`Report on ${rec.name} (${safety}${opts.token ? ', from a token' : ''}):`]
    lines.push(`  treasury: ${this.band(Number(rec.treasury || 0))} · ${this.debtLine(rec)}`)
    var muster = rec.muster ? `${rec.muster.n} under arms (${Math.floor((Date.now() - Number(rec.muster.at)) / 86400000)} d ago)` : 'no muster on record'
    lines.push(`  last muster: ${muster}`)
    var shown = []
    var secrets = 0
    this.treaties(server, key).forEach(t => {
      var other = t.a === key ? t.b : t.a
      var name = all[other] ? all[other].name : 'a vanished nation'
      if (t.secret) {
        if (Math.random() >= secretChance) return
        secrets++
        shown.push(`${t.type} with ${name} (SECRET)`)
      } else shown.push(`${t.type} with ${name}`)
    })
    lines.push(`  treaties: ${shown.join(', ') || 'none known'}`)
    lines.push(`  members: ${this.seenLine(server, key).join(', ')}`)
    if (safety === 'cheap' && typeof TtlNotice !== 'undefined' && TtlNotice.rule(server, key, 'intel_price', 'guild') !== null) try { lines.push(`  guild file: ${TtlNotice.view(server, key).clsName || 'minor'} class · ${TtlNations.rankOf(rec).title} · ${TtlNations.membersOf(key).length} members${Number(TtlNotice.view(server, key).file || 0) > Date.now() && typeof TtlMight !== 'undefined' ? ` · Might ${Math.round(Number((TtlMight.last(server, key) || {}).might || 0))} (the nation cooperated with the guild's clerk)` : ''}`) } catch (e) { console.warn(`[ttl] intel: guild file unread: ${e}`) } // GD-T12a: the cheapest level of a watched nation
    if (typeof TtlSub !== 'undefined') {
      try {
        lines.push(`  names given: ${TtlSub.namedOfNation(server, key)}`)
      } catch (e) {
        console.warn(`[ttl] intel: name slots unread: ${e}`)
      }
    }
    // Was it noticed?
    var told = opts.token ? false : Math.random() < this.num((c.told || {})[safety], 0)
    var named = told && safety === 'cheap'
    if (told) {
      var msg = named ? `${buyer.username} bought intelligence on ${rec.name}.` : `Someone bought intelligence on ${rec.name}.`
      try {
        if (typeof TtlAway !== 'undefined') TtlAway.noteNation(server, key, 'intel', { place: rec.name, who: named ? String(buyer.username) : 'someone' }, { urgent: true })
      } catch (e) {
        console.warn(`[ttl] intel: away note failed: ${e}`)
      }
      TtlNations.tell(server, key, msg)
    }
    var v = this.read(buyer)
    if (!opts.token) v.n = Number(v.n || 0) + 1
    v.last = { key: key, safety: safety, at: Date.now(), lines: lines, told: told ? 1 : 0 }
    this.write(buyer, v)
    lines.forEach(l => buyer.tell(Text.gold(l)))
    console.info(`[ttl] intel: ${buyer.username} bought a ${safety}${opts.token ? ' (token)' : ''} report on ${rec.name}${told ? (named ? ', noticed with the name' : ', noticed') : ''}${secrets ? `, ${secrets} secret treaty shown` : ''}`)
    return { lines: lines, told: told, named: named, secrets: secrets }
  },

  // ---- the chooser ---------------------------------------------------------------------------------------------------

  pickMenu(server, player, shopId, goodId) {
    var all = TtlNations.all(server)
    var mine = TtlNations.of(server, player)
    var items = []
    var slot = 0
    Object.keys(all).forEach(k => {
      if (slot > 44 || (mine && mine.key === k)) return
      items.push({ slot: slot++, item: 'minecraft:white_banner', name: String(all[k].name), color: '#FDC300', lore: ['A report on this nation'], command: `ttl shop buy ${shopId} ${goodId} ${k}` })
    })
    if (!items.length) items.push({ slot: 22, item: 'minecraft:barrier', name: 'No other nation to spy on', color: '#777777', lore: [] })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Which nation?', rows: 6, items: items })}`)
    return items.length
  },

  // ---- tokens (SO-M4) ------------------------------------------------------------------------------------------------

  tokenItem() {
    var lore = JSON.stringify(JSON.stringify({ text: 'Spend it with /ttl intel token <nation>', color: 'gray', italic: false }))
    return `minecraft:paper[custom_data={${this.TOKEN}:1b},item_name='"Intelligence Token"',rarity=uncommon,lore=[${lore}]]`
  },

  tokens(server, player) {
    return Math.max(0, TtlCmd.run(server, `clear ${player.username} minecraft:paper[custom_data~{${this.TOKEN}:1b}] 0`))
  },

  giveToken(server, player, why) {
    var ok = TtlCmd.run(server, `give ${player.username} ${this.tokenItem()} 1`) > 0
    if (ok) {
      var v = this.read(player)
      v.tokens = Number(v.tokens || 0) + 1
      this.write(player, v)
      player.tell(Text.gold('Among the dust you find notes someone was not meant to lose: an Intelligence Token.'))
      console.info(`[ttl] intel: ${player.username} found an intelligence token (${why})`)
    }
    return ok
  },

  // side.js discover (+line): the first discovery of a token place gives a token.
  onDiscover(server, player, placeId) {
    var places = (((TtlData.sidequests || {}).intel || {}).token_places || []).map(String)
    if (places.indexOf(String(placeId)) >= 0) this.giveToken(server, player, `discovered ${placeId}`)
  },

  useToken(server, player, key) {
    var why = this.refusal(server, player, key, true)
    if (why) throw why
    if (this.tokens(server, player) < 1) throw 'You carry no Intelligence Token.'
    if (!(TtlCmd.run(server, `clear ${player.username} minecraft:paper[custom_data~{${this.TOKEN}:1b}] 1`) > 0)) throw 'You carry no Intelligence Token.'
    return this.report(server, player, key, 'normal', { token: true })
  }
}

TtlShop.services.intel = {
  // arg = a nation key (the chooser) or a nation name (typed); without arg only the soul's own limits are checked (menu).
  check: (server, player, shop, good, arg) => (arg ? TtlIntel.refusal(server, player, TtlIntel.keyOf(server, arg), false) : TtlLife.phase(player) !== 'life2' ? 'Intelligence is sold to souls in their second life.' : TtlIntel.read(player).n >= TtlIntel.num(TtlIntel.conf().per_day, 1) ? 'One report a day: the brokers will not sell you another until tomorrow.' : null),
  deliver: (server, player, shop, good, arg) => {
    if (!arg) return { ok: false, error: 'Choose a nation first.' }
    TtlIntel.report(server, player, TtlIntel.keyOf(server, arg), String(good.safety), {})
    return { ok: true }
  },
  pick: (server, player, shop, good) => `ttl intel pick ${shop.id} ${good.id}`,
  // GD-T12a (the Notice, intel_price): a report ABOUT a watched nation costs x0.75 at tier 1 and x0.5 from tier 2.
  priceMult: (server, player, good, arg) => (typeof TtlNotice !== 'undefined' ? Number(TtlNotice.rule(server, TtlIntel.keyOf(server, arg), 'intel_price', 'guild')) || 1 : 1)
}
