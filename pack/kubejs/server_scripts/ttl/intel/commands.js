// priority: 60
// Intelligence commands (SO-I1 + SO-M4; the engine is intel/intel.js).
// Players (Life 2): /ttl intel                        Fuze's intel menu (within reach of Fuze; Laplace sells his own)
//                   /ttl intel pick <shop> <good>      the nation chooser of a report (what the shop menu's click runs)
//                   /ttl intel token [nation]          spend an Intelligence Token (no nation: a chooser)
// Ops:              /ttl intel test <player> token | reset    give a token · forget today's report and the last one
//                   /ttl intel expect <player> today <n> | tokens <n> | last <nation name> | told <yes|no> | has <word>
//                   (has: a word in the last report, e.g. "treasury", "SECRET"; `none` = no report)
// Every expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] intel: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  // A player's own refused action is told to the player in red, not "ttl: ...".
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e)))
      console.info(`[ttl] intel: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var server = ctx => ctx.source.getServer()
  var ops = src => src.hasPermission(2)
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var str = (ctx, n) => String(Arguments.STRING.getResult(ctx, n))

  var tokenMenu = (s, p) => {
    var all = TtlNations.all(s)
    var mine = TtlNations.of(s, p)
    var items = []
    var slot = 0
    Object.keys(all).forEach(k => {
      if (slot > 44 || (mine && mine.key === k)) return
      items.push({ slot: slot++, item: 'minecraft:white_banner', name: String(all[k].name), color: '#FDC300', lore: ['Spend a token on this nation'], command: `ttl intel token ${k}` })
    })
    if (!items.length) throw 'There is no other nation to spy on.'
    s.runCommandSilent(`ttlmenu ${p.username} ${JSON.stringify({ title: 'Spend a token on…', rows: 6, items: items })}`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var want = parts.slice(1).join(' ')
    var v = TtlIntel.read(p)
    var got
    if (parts[0] === 'today') got = String(v.n || 0)
    else if (parts[0] === 'tokens') got = String(TtlIntel.tokens(s, p))
    else if (parts[0] === 'last') {
      var all = TtlNations.all(s)
      got = v.last && all[v.last.key] ? String(all[v.last.key].name) : 'none'
    } else if (parts[0] === 'told') got = v.last ? (v.last.told ? 'yes' : 'no') : 'none'
    else if (parts[0] === 'has') {
      var text = v.last ? v.last.lines.join('\n') : ''
      got = want === 'none' ? (v.last ? 'a report' : 'none') : text.indexOf(want) >= 0 ? want : `no "${want}" in: ${text.replace(/\n/g, ' | ')}`
    } else throw 'intel expect: today <n> | tokens <n> | last <nation> | told yes|no | has <word>|none'
    if (got !== want) throw `intel ${p.username}: expected ${parts.join(' ')}, got ${got}`
    say(ctx, `intel ${p.username}: ${parts.join(' ')} as expected`)
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('intel')
    .executes(own((ctx, p) => {
      TtlShop.open(server(ctx), p, 'fuze_intel')
      return 1
    }))
    .then(Commands.literal('pick').then(Commands.argument('shop', Arguments.STRING.create(event)).then(Commands.argument('good', Arguments.STRING.create(event))
      .executes(own((ctx, p) => {
        var shop = str(ctx, 'shop')
        var good = str(ctx, 'good')
        var why = TtlShop.refusal(server(ctx), p, shop, good, '')
        if (why) throw why
        if (!TtlShop.near(server(ctx), p, shop)) throw `You must stand by the ${TtlShop.shop(shop).title}.`
        return TtlIntel.pickMenu(server(ctx), p, shop, good)
      })))))
    .then(Commands.literal('token')
      .executes(own((ctx, p) => tokenMenu(server(ctx), p)))
      .then(Commands.argument('nation', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var s = server(ctx)
        var raw = str(ctx, 'nation')
        TtlIntel.useToken(s, p, TtlIntel.keyOf(s, raw))
        return 1
      }))))
    .then(Commands.literal('test').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.literal('token').executes(logged(ctx => {
        if (!TtlIntel.giveToken(server(ctx), who(ctx), 'test hook')) throw 'could not give a token'
        say(ctx, `intel: a token for ${who(ctx).username}`)
        return 1
      })))
      .then(Commands.literal('discover').then(Commands.argument('place', Arguments.STRING.create(event)).executes(logged(ctx => {
        TtlIntel.onDiscover(server(ctx), who(ctx), str(ctx, 'place'))
        say(ctx, `intel: ${who(ctx).username} discovered ${str(ctx, 'place')}`)
        return 1
      }))))
      .then(Commands.literal('reset').executes(logged(ctx => {
        who(ctx).persistentData.remove(TtlIntel.PKEY)
        say(ctx, `intel: ${who(ctx).username} reset`)
        return 1
      })))))
    .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
      .then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
