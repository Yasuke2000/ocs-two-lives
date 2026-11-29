// priority: 100
// Shared Two Lives helpers. Server scripts share one scope (KubeJS forbids writing to `global` there).
// Inside functions these scripts use `var`: Rhino throws "redeclaration of var" on block-scoped const/let.
// The life is tracked with stages (ttl.life1 / ttl.corridor / ttl.life2) because stages survive
// Life 2 deaths; offers live in persistentData.
const TtlLife = {
  MORTAL: 'ttl:mortal_realm',
  // Life 1's own Nether and End; the ttl-portals mod links their portals to the Mortal Realm only.
  MORTAL_DIMS: ['ttl:mortal_realm', 'ttl:mortal_nether', 'ttl:mortal_end'],
  CORRIDOR: 'ttl:spirit_corridor',
  OVERWORLD: 'minecraft:overworld',
  // Phase 0 offer pool (reincarnationRaces from Tensura's config). Karma v1 tiers replace it (karma/karma.js);
  // it stays as the fallback when karma fails.
  RACES: ['human', 'elf', 'dwarf', 'merfolk', 'beastfolk', 'harpy', 'goblin', 'lizardman', 'orc', 'wight', 'ghoul'],

  // The player's UUID as a string. Rhino can't see Entity.getUUID()/getStringUUID() on players here, so this goes
  // through KubeJS's own `uuid` property, then the game profile.
  uuid(player) {
    try {
      if (player.uuid) return String(player.uuid)
    } catch (e) {
      // fall through
    }
    return String(player.getGameProfile().getId())
  },

  phase(player) {
    if (player.stages.has('ttl.life2')) return 'life2'
    if (player.stages.has('ttl.corridor')) return 'corridor'
    if (player.stages.has('ttl.life1')) return 'life1'
    return null
  },

  // Life 1 is always Human. Setting it skips Tensura's one-option race menu (`tensura reset race` would
  // reopen that menu, which also keeps the player invulnerable until it is closed).
  makeHuman(server, player) {
    server.runCommandSilent(`quietly tensura edit race ${player.username} set tensura:human`)
  },

  isMortal(dimension) {
    return this.MORTAL_DIMS.indexOf(String(dimension)) >= 0
  },

  dimensionOf(player) {
    return String(player.level.dimension)
  },

  // Wayfarer's Rest (mortal_spawn.js), facing the shrine; spread around 0 0 until it has been placed.
  toMortal(server, player) {
    var spawn = String(server.persistentData.getString('ttl.mortal.spawn'))
    if (spawn) server.runCommandSilent(`execute in ${this.MORTAL} run tp ${player.username} ${spawn} 180 0`)
    else server.runCommandSilent(`execute in ${this.MORTAL} run spreadplayers 0 0 0 48 false ${player.username}`)
  },

  toCorridor(server, player) {
    server.runCommandSilent(`execute in ${this.CORRIDOR} run tp ${player.username} 0.5 65 0.5 0 0`)
  },

  // Life 2 begins on the safe rim of the Jura forest (life/arrival.js, design/data/arrival.toml), far from Tempest's
  // magicule-soaked core. Without a configured arrival: Tempest's green, facing its signpost (life/tempest.js stores
  // that point); before Tempest is placed, spread around the world spawn instead.
  toOverworld(server, player) {
    try {
      if (typeof TtlArrival !== 'undefined' && TtlArrival.send(server, player)) return
    } catch (e) {
      console.error(`[ttl] arrival teleport failed for ${player.username}, using Tempest's green: ${e}`)
    }
    // Tempest's arrival: the placer's record, or on an own world the registered spot (life/own_spots.js).
    var arrival = typeof TtlOwnSpots !== 'undefined' ? TtlOwnSpots.arrivalText(server) : String(server.persistentData.getString('ttl.tempest.arrival'))
    if (arrival) {
      server.runCommandSilent(`execute in ${this.OVERWORLD} run tp ${player.username} ${arrival} 180 0`)
      return
    }
    var x = 0
    var z = 0
    try {
      var worldSpawn = server.overworld().getSharedSpawnPos()
      x = worldSpawn.getX()
      z = worldSpawn.getZ()
    } catch (e) {
      console.warn(`[ttl] world spawn unreadable, using 0 0: ${e}`)
    }
    server.runCommandSilent(`execute in ${this.OVERWORLD} run spreadplayers ${x} ${z} 0 32 false ${player.username}`)
  },

  // Slime stays in every offer (master plan §3); two more are drawn from the pool. Read by TtlCorridor.
  rollOffers(player) {
    // Karma v1: the Life 1 tier decides the pool and how many races are offered.
    if (player) {
      try {
        return TtlKarma.offers(player)
      } catch (e) {
        console.error(`[ttl] karma offers failed for ${player.username}, using the Phase 0 pool: ${e}`)
      }
    }
    var pool = this.RACES.slice()
    var offers = ['slime']
    while (offers.length < 3 && pool.length > 0) {
      offers.push(pool.splice(Math.floor(Math.random() * pool.length), 1)[0])
    }
    return offers
  }
}

// A command with its result. `server.runCommandSilent` returns nothing in KubeJS 2101 (in game 18/11/2026), so code
// that needs the result (a success check, a count, a gamerule value) runs it through the dispatcher: the result of
// the command (booleans 1/0), 0 when it fails or does not parse. The output is suppressed.
const TtlCmd = {
  run(server, cmd) {
    return this.attempt(server, cmd).result
  },

  // {result, error}: the error is the command's own message when it failed ("That position is not loaded", ...).
  attempt(server, cmd) {
    try {
      var src = server.createCommandSourceStack().withSuppressedOutput()
      return { result: Number(server.getCommands().getDispatcher()['execute(java.lang.String,java.lang.Object)'](String(cmd), src)), error: '' }
    } catch (e) {
      return { result: 0, error: String(e) }
    }
  },

  // A player-facing command's answer. An Easy NPC dialog button runs the player's command with its output suppressed
  // (Easy NPC 7.19 CommandExecutor: withSuppressedOutput unless the action has Debug:1b), so `ctx.source.sendSystemMessage`
  // shows the player nothing (29/11/2026: the guild board, bounty answers, side-job offers looked dead). A silent source
  // that is a player gets the line straight away; everything else (typed, RCON, `execute as`) answers as before.
  // Test bots also keep their last lines in `heard` (`/ttl guild npc heard`, tests/ingame/npc_dialogs.rcon).
  heard: {},

  // Only for player-facing commands: a silent player source is also an FTB command reward or `ttl as`, so a staff line sent
  // through here would reach that player.
  reply(ctx, text) {
    var src = ctx.source
    var p = this.silentPlayer(ctx)
    if (!p) {
      src.sendSystemMessage(text)
      return
    }
    p.tell(text)
    this.hear(p, String(text.getString()))
  },

  // Keeps a line a test bot was shown (the last 40); real players keep nothing.
  hear(player, line) {
    var name = String(player.username)
    if (name.indexOf('TtlBot') !== 0) return
    var list = this.heard[name] || (this.heard[name] = [])
    list.push(String(line))
    if (list.length > 40) list.splice(0, list.length - 40)
  },

  // The refusal of a player-facing command: red and plain for a player behind a dialog button (reply), else the
  // "ttl: <text>" line the tests count.
  // `internal` (a script error, not a refusal): the player reads a plain apology, the details stay in the log and on RCON.
  refuse(ctx, text, internal) {
    if (this.silentPlayer(ctx)) this.reply(ctx, Text.red(internal ? 'Something went wrong there. Tell an admin.' : String(text)))
    else ctx.source.sendSystemMessage(Text.red(`ttl: ${text}`))
  },

  // The player of a silent command source (an Easy NPC button), else null. Says once in the log when the check itself fails
  // (then every answer above would vanish again).
  silentPlayer(ctx) {
    try {
      return ctx.source.isSilent() ? ctx.source.getPlayer() : null
    } catch (e) {
      if (!this.warnedSilent) console.error(`[ttl] TtlCmd: cannot tell a silent command source (${e}): dialog answers may not reach players`)
      this.warnedSilent = true
      return null
    }
  },

  // The same as `player` typed it. `execute as <p> run ...` is no substitute for player-only commands: Brigadier checks
  // `requires` while parsing, against the ORIGINAL source (RCON, the server), so FTB Teams' `party create|invite|join|
  // leave` (requires: a player with / without a party) never parse that way. Returns {result, error}.
  runAs(player, cmd) {
    try {
      var src = player.createCommandSourceStack().withSuppressedOutput()
      var server = player.getServer()
      return { result: Number(server.getCommands().getDispatcher()['execute(java.lang.String,java.lang.Object)'](String(cmd), src)), error: '' }
    } catch (e) {
      return { result: 0, error: String(e) }
    }
  }
}
