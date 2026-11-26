// priority: 88
// News feeds (SO-E2, SOCIETY_RESEARCH E2; ECONOMY_POLITICS_DESIGN ER8 "Discord = integrations only"): one call for every
// later package that wants the world to talk. Discord gets notifications only; nothing here reads Discord or changes game
// state from it.
//
// API:
//   TtlNews.post(server, channel, text)       channel = a discord.toml [channels] key (world_news, rumours, story). Every post
//                                            is logged "[ttl] news <channel>: <text>" and kept in a ring; it reaches Discord
//                                            through sdlink's JDA when the channel id is set, else [news] fallback, and never
//                                            while tests run (TtlDiscord.muted: the test mute or a test bot online)
//   TtlNews.kind(server, kind, vars)          a [news.kinds] template on #world-news ({a} {b} nations, {what} free text)
//   TtlNews.recent(server, channel, n)        the last n posts of a channel (ring), newest last
// Server persistentData `ttl.news.log` (JSON ring [{t, ch, text, sent}]).
// Ops: /ttl news test <kind>  a test post of a [news.kinds] template · /ttl news log [n] · /ttl news expect <channel> <text…>
const TtlNews = {
  KEY: 'ttl.news.log',
  dropped: {},

  conf() {
    return (TtlData.discord && TtlData.discord.news) || {}
  },

  ring(server) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      var v = raw ? JSON.parse(raw) : []
      return Array.isArray(v) ? v : []
    } catch (e) {
      return []
    }
  },

  // A channel key with an id, or the fallback key, or '' (in game only).
  target(channel) {
    var ids = (TtlData.discord && TtlData.discord.channels) || {}
    if (ids[channel]) return channel
    var fb = (this.conf().fallback || {})[channel]
    return fb && ids[fb] ? String(fb) : ''
  },

  send(server, key, text) {
    if (!key) return false
    if (key === 'story') return TtlDiscord.post(server, text)
    var ch = TtlSdlink.channel(key)
    if (!ch) return false
    try {
      ch.sendMessage(String(text)).queue(() => {}, e => TtlSdlink.warn(`news post to ${key}`, e))
      return true
    } catch (e) {
      TtlSdlink.warn(`news post to ${key}`, e)
      return false
    }
  },

  post(server, channel, text) {
    channel = String(channel)
    text = String(text).replace(/\s+$/, '')
    if (text.length > 1900) text = text.substring(0, 1890) + '\n…'
    var why = TtlDiscord.muted(server)
    var key = this.target(channel)
    var sent = false
    if (!why && key) {
      try {
        sent = this.send(server, key, text)
      } catch (e) {
        console.warn(`[ttl] news: post to ${channel} failed: ${e}`)
      }
    }
    var ring = this.ring(server)
    ring.push({ t: Date.now(), ch: channel, text: text, sent: sent ? 1 : 0 })
    server.persistentData.putString(this.KEY, JSON.stringify(ring.slice(-Math.max(5, Number(this.conf().log_size || 50)))))
    var note = sent ? '' : why ? ` (not sent: ${why})` : key ? ' (not sent: Discord not connected)' : ' (in game only: no channel id)'
    console.info(`[ttl] news ${channel}: ${text.split('\n')[0]}${note}`)
    return sent
  },

  fill(tpl, vars) {
    return String(tpl).replace(/\{(\w+)\}/g, (m, k) => (vars && vars[k] !== undefined ? String(vars[k]).replace(/([\\*_~|>`])/g, '\\$1') : ''))
  },

  kind(server, kind, vars) {
    var tpl = (this.conf().kinds || {})[String(kind)]
    if (!tpl) throw `news: unknown kind ${kind} (discord.toml [news.kinds])`
    return this.post(server, 'world_news', this.fill(tpl, vars || {}))
  },

  recent(server, channel, n) {
    return this.ring(server).filter(r => !channel || r.ch === String(channel)).slice(-Math.max(1, Number(n || 5)))
  }
}

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] news command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var server = ctx => ctx.source.getServer()
  var TEST = { a: 'Test Hold', b: 'Test Watch', what: 'a test of the news feed' }

  var test = ctx => {
    var kind = String(Arguments.STRING.getResult(ctx, 'kind'))
    TtlNews.kind(server(ctx), kind, TEST)
    var last = TtlNews.recent(server(ctx), 'world_news', 1)[0]
    say(ctx, `news: ${kind} logged: ${last ? last.text : '?'}`)
    return 1
  }
  var log = ctx => {
    TtlNews.recent(server(ctx), '', 10).forEach(r => say(ctx, `${new Date(r.t).toISOString().slice(5, 16)} ${r.ch}${r.sent ? '' : ' (not sent)'}: ${r.text.split('\n')[0]}`))
    return 1
  }
  // The newest post of <channel> contains <text>.
  var expect = ctx => {
    var ch = String(Arguments.STRING.getResult(ctx, 'channel'))
    var want = String(Arguments.GREEDY_STRING.getResult(ctx, 'text'))
    var last = TtlNews.recent(server(ctx), ch, 1)[0]
    if (!last || last.text.indexOf(want) < 0) throw `news: the last ${ch} post does not contain "${want}" (got: ${last ? last.text.split('\n')[0] : 'nothing'})`
    say(ctx, `news: ${ch} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('news').requires(src => src.hasPermission(2))
    .then(Commands.literal('test').then(Commands.argument('kind', Arguments.STRING.create(event)).executes(logged(test))))
    .then(Commands.literal('log').executes(logged(log)))
    .then(Commands.literal('expect').then(Commands.argument('channel', Arguments.STRING.create(event))
      .then(Commands.argument('text', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
