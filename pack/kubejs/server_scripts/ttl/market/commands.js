// priority: 60
// Shop commands (EP1; the engine is market/shop.js, data design/data/shops.toml + market.toml).
// Players (Life 2):  /ttl shop open <shop>            the shop screen (within reach of its keeper)
//                    /ttl shop wants <shop> · sell <shop> <want>   sell to the city (EP2 market.js: paid from the coffer)
//                    /ttl shop buy <shop> <good> [arg]  what a click in the screen runs; every check is redone server-side
//                                                     (arg: a service good's argument, e.g. the nation of an intel report)
// Ops:               /ttl shop list                   shops, markets, goods count, coffers
//                    /ttl shop restock                today's stock and demand reset (what world_day's `shops` step does)
//                    /ttl shop reset <player>         the soul's weekly counts
//                    /ttl shop test <player> keeper <shop> | nokeeper   test hook: a stand-in keeper (invisible marker armor
//                                                     stand tagged ttl.shop.<shop> + ttl.shop.testkeeper) at the player / removed
//                    /ttl shop expect <player> <what>   open <shop> <yes|no> · price <shop>:<good> <bronze> ·
//                                                     refused <shop>:<good> <yes|no> · stock <shop>:<good> <n> · bought <good> <n> ·
//                                                     items ok
// Every expect answers "ttl: ..." when the value is wrong.
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] shop: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var str = (ctx, name) => String(Arguments.STRING.getResult(ctx, name))
  var server = ctx => ctx.source.getServer()
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var ops = src => src.hasPermission(2)
  var playerArg = () => Commands.argument('target', Arguments.PLAYER.create(event))
  var strArg = name => Commands.argument(name, Arguments.STRING.create(event))

  // The shopkeepers' "Browse wares" button runs this with its output suppressed (Easy NPC): a refusal must still reach the
  // player (TtlCmd.refuse).
  var open = ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      TtlShop.open(server(ctx), p, str(ctx, 'shop'))
    } catch (e) {
      if (typeof e !== 'string') throw e
      console.info(`[ttl] shop: command refused: ${e}`)
      TtlCmd.refuse(ctx, e)
      return 0
    }
    return 1
  }

  // A refused purchase is told to the player in red (not "ttl: ..."): a player's own click is not a script failure.
  var buy = ctx => {
    var p = ctx.source.getPlayerOrException()
    var shop = str(ctx, 'shop')
    var arg = ''
    try {
      arg = str(ctx, 'arg')
    } catch (e) {
      arg = '' // no argument given
    }
    var r = TtlShop.buy(server(ctx), p, shop, str(ctx, 'good'), arg)
    if (!r.ok) {
      p.tell(Text.red(r.error))
      console.info(`[ttl] shop: ${p.username} refused ${shop}:${str(ctx, 'good')}: ${r.error}`)
      return 0
    }
    p.tell(Text.green(`Bought for ${TtlEcon.text(r.price)}.`))
    try {
      TtlShop.open(server(ctx), p, shop)
    } catch (e) {
      // the menu does not reopen (out of reach now): the purchase stands
    }
    return 1
  }

  var pair = s => {
    var i = String(s).indexOf(':')
    if (i < 0) throw `expected <shop>:<good>, got ${s}`
    return [s.substring(0, i), s.substring(i + 1)]
  }

  var expect = ctx => {
    var s = server(ctx)
    var p = who(ctx)
    var parts = String(Arguments.GREEDY_STRING.getResult(ctx, 'what')).trim().split(/\s+/)
    var want = parts[parts.length - 1]
    var got
    if (parts[0] === 'open') {
      var shop = TtlShop.shop(parts[1])
      got = !TtlShop.shopRefusal(s, p, shop) && TtlShop.near(s, p, parts[1]) ? 'yes' : 'no'
    } else if (parts[0] === 'price') {
      var a = pair(parts[1])
      got = String(TtlShop.price(s, p, a[0], a[1], parts.length > 3 ? parts[2] : undefined)) // price <shop>:<good> [arg] <n>
    } else if (parts[0] === 'refused') {
      var b = pair(parts[1])
      got = TtlShop.refusal(s, p, b[0], b[1]) ? 'yes' : 'no'
    } else if (parts[0] === 'stock') {
      var c = pair(parts[1])
      got = String(TtlShop.stockLeft(s, TtlShop.shop(c[0]), TtlShop.good(c[1])))
    } else if (parts[0] === 'bought') {
      got = String(Number(TtlShop.pread(p).bought[parts[1]] || 0))
    } else if (parts[0] === 'items') {
      var bad = TtlShop.unknownItems()
      got = bad.length ? bad.join(',') : 'ok'
    } else {
      throw 'shop expect: open <shop> <yes|no> | price <shop>:<good> [arg] <n> | refused <shop>:<good> <yes|no> | stock <shop>:<good> <n> | bought <good> <n> | items ok'
    }
    if (got !== want) throw `shop ${p.username}: expected ${parts.slice(0, -1).join(' ')} = ${want}, got ${got}`
    say(ctx, `shop ${p.username}: ${parts.join(' ')} as expected`)
    return 1
  }

  var keeper = ctx => {
    var p = who(ctx)
    var shopId = str(ctx, 'shop')
    TtlShop.shop(shopId)
    var tags = JSON.stringify([`ttl.shop.${shopId}`, 'ttl.shop.testkeeper'])
    var n = TtlCmd.run(server(ctx), `execute as ${p.username} at @s run summon minecraft:armor_stand ~ ~ ~ {Invisible:1b,Marker:1b,NoGravity:1b,Invulnerable:1b,Tags:${tags}}`)
    if (!(n > 0)) throw `could not summon a test keeper at ${p.username}`
    say(ctx, `shop: test keeper for ${shopId} at ${p.username}`)
    return 1
  }

  var list = ctx => {
    var st = TtlShop.sread(server(ctx))
    ;(TtlData.shops.shop || []).forEach(sh => say(ctx, `${sh.id}: ${sh.title} (${sh.market}), ${sh.goods.length} goods`))
    say(ctx, `coffers: ${Object.keys(st.coffer).map(m => `${m} ${st.coffer[m]}`).join(', ') || 'empty'}`)
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('shop')
      .then(Commands.literal('open').then(strArg('shop').executes(logged(open))))
      .then(Commands.literal('buy').then(strArg('shop').then(strArg('good').executes(logged(buy)).then(strArg('arg').executes(logged(buy))))))
      .then(Commands.literal('wants').then(strArg('shop').executes(logged(ctx => {
        var p = ctx.source.getPlayerOrException()
        try {
          TtlMarket.wantsMenu(server(ctx), p, str(ctx, 'shop'))
        } catch (e) {
          p.tell(Text.red(String(e)))
          return 0
        }
        return 1
      }))))
      .then(Commands.literal('sell').then(strArg('shop').then(strArg('want').executes(logged(ctx => {
        var p = ctx.source.getPlayerOrException()
        var r = TtlMarket.sell(server(ctx), p, str(ctx, 'shop'), str(ctx, 'want'))
        if (!r.ok) {
          p.tell(Text.red(r.error))
          console.info(`[ttl] market: ${p.username} could not sell ${str(ctx, 'want')} at ${str(ctx, 'shop')}: ${r.error}`)
          return 0
        }
        p.tell(Text.green(`The city pays you ${TtlEcon.text(r.paid)}.`))
        try {
          TtlMarket.wantsMenu(server(ctx), p, str(ctx, 'shop'))
        } catch (e) {
          // out of reach now: the sale stands
        }
        return 1
      })))))
      .then(Commands.literal('list').requires(ops).executes(logged(list)))
      .then(Commands.literal('restock').requires(ops).executes(logged(ctx => {
        TtlShop.restock(server(ctx))

        say(ctx, 'shop: stock refilled, demand halved')
        return 1
      })))
      .then(Commands.literal('reset').requires(ops).then(playerArg().executes(logged(ctx => {
        who(ctx).persistentData.remove(TtlShop.PKEY)
        say(ctx, `shop: weekly counts of ${who(ctx).username} reset`)
        return 1
      }))))
      .then(Commands.literal('test').requires(ops).then(playerArg()
        .then(Commands.literal('keeper').then(strArg('shop').executes(logged(keeper))))
        .then(Commands.literal('nokeeper').executes(logged(ctx => {
          TtlCmd.run(server(ctx), 'kill @e[tag=ttl.shop.testkeeper]')
          say(ctx, 'shop: test keepers removed')
          return 1
        })))))
      .then(Commands.literal('expect').requires(ops).then(playerArg()
        .then(Commands.argument('what', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})
