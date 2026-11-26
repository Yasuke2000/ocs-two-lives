// The own world: a map of our own, whose builds are made live through the build bridge (tools/forge), so the placers
// of the Lerfing-era builds (Tempest, Dwargon, the landmarks, the canon builds and the works runner: forests, trade
// roads, world fixes) and Gazel's keeper stay off there. The flag lives in the world (persistentData ttl.world.own), so a
// copied world carries it, and a world that never had it (staging) places as before. Set it before the first start of an
// own world (tools/world/own_world_flag.py writes it into kubejs_persistent_data.nbt), else the placers have already run.
// Ops: /ttl world own (status) · /ttl world own on|off (from the next start).
const TtlOwnWorld = {
  KEY: 'ttl.world.own',

  on(server) {
    return server.persistentData.getBoolean(this.KEY)
  },

  // true when `what` must not be placed in this world; says so once in the log.
  skip(server, what) {
    if (!this.on(server)) return false
    console.info(`[ttl] own world: ${what} not placed (${this.KEY})`)
    return true
  }
}

ServerEvents.commandRegistry(event => {
  var { commands: Commands } = event
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var set = (ctx, on) => {
    ctx.source.getServer().persistentData.putBoolean(TtlOwnWorld.KEY, on)
    say(ctx, `own world ${on ? 'on' : 'off'}: the Lerfing-era placers ${on ? 'stay off' : 'run again'} from the next start`)
    return 1
  }
  // op level on `own`, not on `world`: /ttl world where is a player command (world/commands.js), and a requirement on the
  // shared `world` node would make the whole tree op-only when this file registers first.
  event.register(Commands.literal('ttl')
    .then(Commands.literal('world')
      .then(Commands.literal('own')
        .requires(src => src.hasPermission(2))
        .executes(ctx => {
          say(ctx, `own world: ${TtlOwnWorld.on(ctx.source.getServer()) ? 'on (Lerfing-era placers off)' : 'off'}`)
          return 1
        })
        .then(Commands.literal('on').executes(ctx => set(ctx, true)))
        .then(Commands.literal('off').executes(ctx => set(ctx, false))))))
})
