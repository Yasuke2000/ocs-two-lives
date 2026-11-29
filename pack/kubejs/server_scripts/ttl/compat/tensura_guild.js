// priority: 60
// EP0 (ECONOMY_POLITICS_DESIGN §3.2): the TenSura Guild jar (tensura_guild, CF 1595198) is in the pack ONLY for its Laplace
// entity. Everything else is switched off: its natural Laplace spawn (neoforge:none biome modifier), the Adventurer Guild
// structure (empty biome tag + an unplaceable structure set), its four advancements (never granted, no display), its dwarf
// commissions (each dwarf_tasks file overridden with a required_mod that never loads: tools/gen_guild_overrides.py), its
// items in the recipe viewer (client_scripts/ttl/hide_guild_items.js), L2 Hostility traits (blacklist). This script:
//   L3  Yuuki Kagurazaka may never exist: every spawn or chunk load of `tensura_guild:yuuki_kagurazaka` is cancelled and
//       logged "[ttl] tensura_guild: Yuuki refused at x y z".
//   L1+ a Laplace without the tag `ttl.laplace` (ours, EP1b TtlLaplace) or `ttl.probe` (the Wave 0 probe) is refused the
//       same way, so a stray natural or egg-spawned one never walks the world. One of ours whose visit is over (its chunk
//       was unloaded when the visit ended) is refused too (TtlLaplace.stale).
//   L8  gamerule showTensuraGuildPrefix false (no guild prefix on names) at every server start, when the rule exists.
// The guild board, shop and squads are reachable only through Yuuki's dialogue (L4), so they stay closed while L3 holds.
const TtlGuildJar = {
  loaded() {
    try {
      return Platform.isLoaded('tensura_guild')
    } catch (e) {
      return false
    }
  },

  // Logs the refusal; the caller cancels OUTSIDE any try (event.cancel() throws KubeJS's EventExit to stop the event).
  note(event, what) {
    try {
      var e = event.entity
      console.info(`[ttl] tensura_guild: ${what} refused at ${Math.floor(e.x)} ${Math.floor(e.y)} ${Math.floor(e.z)}`)
    } catch (err) {
      console.info(`[ttl] tensura_guild: ${what} refused`)
    }
  },

  // Loaded entities of a kind: natural = a Laplace without ttl.laplace/ttl.probe, yuuki, jar = 1 when the jar is loaded.
  // (`/ttl laplace expect natural|yuuki|jar <n>`, market/laplace.js.)
  count(server, what) {
    if (what === 'jar') return this.loaded() ? 1 : 0
    var type = what === 'yuuki' ? 'tensura_guild:yuuki_kagurazaka' : 'tensura_guild:laplace'
    var n = 0
    server.getAllLevels().forEach(level => {
      level.getEntities().forEach(e => {
        if (String(e.type) !== type) return
        var t = e.getTags()
        if (what === 'natural' && (t.contains('ttl.laplace') || t.contains('ttl.probe'))) return
        n++
      })
    })
    return n
  }
}

EntityEvents.spawned('tensura_guild:yuuki_kagurazaka', event => {
  TtlGuildJar.note(event, 'Yuuki')
  event.cancel()
})

EntityEvents.spawned('tensura_guild:laplace', event => {
  var keep = false
  try {
    var tags = event.entity.getTags()
    keep = tags.contains('ttl.laplace') || tags.contains('ttl.probe')
    if (keep && tags.contains('ttl.laplace') && typeof TtlLaplace !== 'undefined' && TtlLaplace.stale(event.entity.getServer(), event.entity)) keep = false
  } catch (e) {

    console.warn(`[ttl] tensura_guild: Laplace tag check: ${e}`)
  }
  if (keep) return
  TtlGuildJar.note(event, 'an untagged Laplace')
  event.cancel()
})

ServerEvents.loaded(event => {
  if (!TtlGuildJar.loaded()) return
  try {
    event.server.runCommandSilent('gamerule showTensuraGuildPrefix false')
  } catch (e) {
    console.warn(`[ttl] tensura_guild: gamerule showTensuraGuildPrefix not set: ${e}`)
  }
})

// Ops: /ttl laplace expect natural|yuuki|jar <n> lives in market/laplace.js (with the rest of `/ttl laplace`).
