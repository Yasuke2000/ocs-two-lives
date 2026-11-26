// priority: 87
// The Sunday gazette (SO-E2, SOCIETY_RESEARCH E2): once a week, with the Hall of Souls recap (discord.toml [timing]
// recap_weekday/recap_hour, called from discord/hall.js checkRecap), one post on #world-news: per nation the treasury and
// its change since the last gazette, upkeep owed and the unpaid stage, wars, new charters, one line of mint and burn
// (TtlEcon), and the nations on the World's Notice (GD-T12a: tier names only, G14). Nations are named (they are public); souls are not. Discord is a news feed only (ER8).
// Server persistentData `ttl.gazette` (JSON {date, at, nations: {key: {t, v}}}): the last post and the snapshot it compared.
// Ops: /ttl gazette preview (to the log and chat) · /ttl gazette now (post now, a new snapshot)
const TtlGazette = {
  KEY: 'ttl.gazette',

  conf() {
    return (TtlData.discord && TtlData.discord.gazette) || {}
  },

  state(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : {}
      return v && typeof v === 'object' ? v : {}
    } catch (e) {
      return {}
    }
  },

  day(ms) {
    var d = new Date(ms)
    return `${('0' + d.getUTCDate()).slice(-2)}/${('0' + (d.getUTCMonth() + 1)).slice(-2)}`
  },

  coins(n) {
    return TtlEcon.text(Math.abs(Number(n))) || '0 bronze'
  },

  text(server) {
    var st = this.state(server)
    var before = st.nations || {}
    var now = Date.now()
    var from = st.at || now - 7 * 86400000
    var lines = [`## ${this.conf().title || 'The Jura Gazette'} · ${this.day(from)} – ${this.day(now)}`]
    var all = typeof TtlNations !== 'undefined' ? TtlNations.all(server) : {}
    var keys = Object.keys(all).sort((a, b) => Number(all[b].treasury || 0) - Number(all[a].treasury || 0))
    var name = k => `**${String((all[k] && all[k].name) || '?').replace(/([\\*_~|>`])/g, '\\$1')}**`
    var self = this
    if (keys.length) {
      lines.push('**Treasuries**')
      keys.slice(0, Number(this.conf().max_nations || 8)).forEach(k => {
        var r = all[k]
        var t = Number(r.treasury || 0)
        var b = before[k] ? Number(before[k].t) : null
        var delta = b === null ? ' (new)' : t === b ? '' : ` (${t > b ? '+' : '−'}${self.coins(t - b)})`
        var owe = Number(r.owed || 0) > 0 ? ` · owes ${self.coins(r.owed)} upkeep${Number(r.debuff || 0) > 0 ? `, unpaid stage ${r.debuff}` : ''}` : ''
        lines.push(`- ${name(k)} (${r.rank}): ${self.coins(t)}${delta}${owe}`)
      })
    } else {
      lines.push('*No nation holds a charter yet.*')
    }
    var wars = []
    keys.forEach(k => (all[k].wars || []).forEach(w => {
      if (k < String(w.with) || !all[w.with]) wars.push(`${name(k)} – ${all[w.with] ? name(w.with) : '?'}${Number(w.active_at || 0) > now ? ' (declared)' : ''}`)
    }))
    if (wars.length) lines.push(`**At war:** ${wars.join(' · ')}`)
    var fresh = keys.filter(k => Number(all[k].founded || 0) >= from)
    if (fresh.length) lines.push(`**New charters:** ${fresh.map(name).join(', ')}`)
    try {
      var mint = TtlEcon.load(server)
      var pct = mint.faucet > 0 ? Math.round((100 * mint.sink) / mint.faucet) : 100
      lines.push(`**Coin this week:** ${self.coins(mint.faucet)} minted, ${self.coins(mint.sink)} burned (${pct}%)`)
    } catch (e) {
      console.warn(`[ttl] gazette: coin line skipped: ${e}`)
    }
    if (typeof TtlMarket !== 'undefined') try { TtlMarket.gazetteLines(server).forEach(l => lines.push(l)) } catch (e) { console.warn(`[ttl] gazette: market section skipped: ${e}`) } // EP2
    if (typeof TtlNotice !== 'undefined') try { var nt = TtlNotice.gazette(server); if (nt.length) lines.push(`**The World's Notice:** ${nt.map(t => t.replace(/([\\*_~|>`])/g, '\\$1')).join(' · ')}`) } catch (e) { console.warn(`[ttl] gazette: notice line skipped: ${e}`) } // GD-T12a (G14: tier names only)
    return lines.join('\n')
  },

  snapshot(server, date) {
    var all = typeof TtlNations !== 'undefined' ? TtlNations.all(server) : {}
    var nations = {}
    Object.keys(all).forEach(k => { nations[k] = { t: Number(all[k].treasury || 0), v: Number(all[k].value || 0) } })
    server.persistentData.putString(this.KEY, JSON.stringify({ date: String(date), at: Date.now(), nations: nations }))
  },

  post(server, date) {
    TtlNews.post(server, 'world_news', this.text(server))
    this.snapshot(server, date)
    console.info(`[ttl] gazette: posted (${date})`)
  },

  // Once per recap date; waits while tests run (nothing is posted or snapshotted then).
  check(server, date) {
    if (String(this.state(server).date || '') === String(date)) return false
    if (TtlDiscord.muted(server)) return false
    this.post(server, date)
    return true
  }
}

ServerEvents.commandRegistry(event => {
  var { commands: Commands } = event
  var run = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] gazette command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  event.register(Commands.literal('ttl').then(Commands.literal('gazette').requires(src => src.hasPermission(2))
    .then(Commands.literal('preview').executes(run(ctx => {
      var text = TtlGazette.text(ctx.source.getServer())
      console.info(`[ttl] gazette: preview\n${text}`)
      text.split('\n').forEach(l => ctx.source.sendSystemMessage(Text.of(l)))
      return 1
    })))
    .then(Commands.literal('now').executes(run(ctx => {
      TtlGazette.post(ctx.source.getServer(), new Date().toISOString().slice(0, 10))
      ctx.source.sendSystemMessage(Text.of('gazette: posted (see the news log)'))
      return 1
    })))))
})
