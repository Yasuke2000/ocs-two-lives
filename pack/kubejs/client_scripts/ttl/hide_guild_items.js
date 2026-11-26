// EP0 (ECONOMY_POLITICS_DESIGN §3.2 L9): the TenSura Guild jar is in the pack for its Laplace entity only. Its items (spawn
// eggs, Yuuki's spawner, guild task papers, the guild map) have no recipes and are hidden from the recipe viewer (JEI/EMI)
// so nobody hunts for them. Server side, compat/tensura_guild.js refuses Yuuki and any untagged Laplace.
var TTL_GUILD_ITEMS = [
  'tensura_guild:laplace_spawn_egg',
  'tensura_guild:yuuki_kagurazaka_spawn_egg',
  'tensura_guild:yuuki_kagurazaka_spawner',
  'tensura_guild:guild_task',
  'tensura_guild:adventurer_guild_map'
]

RecipeViewerEvents.removeEntriesCompletely('item', event => {
  TTL_GUILD_ITEMS.forEach(id => {
    try {
      event.remove(id)
    } catch (e) {
      console.warn(`[ttl] hide_guild_items: ${id}: ${e}`)
    }
  })
})
