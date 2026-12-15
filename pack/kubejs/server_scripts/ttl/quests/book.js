// priority: 60
// The side chapters' stages (EP8 + GD-DOC, backlog 12/2026): chapter 25 "Trade and Roads" (design/quests/
// chapter_25_side_trade.toml) and chapter 26 "Command and Stewardship" (chapter_26_side_command.toml) read player stages
// `ttl.quest.trade.<deed>` and `ttl.quest.cmd.<deed>` that the systems set here when the deed happens. A stage is set once
// and stays (the quests are one-off); FTB Quests' stage tasks submit it on their own. The book never pays: the quests'
// rewards are coins and food tokens from gen_quests (ER1).
//   trade: bought (a canon shop), want (sold to a city want), haul (a trade crate delivered), intel (a report bought),
//          market3 (bought in three different markets)
//   cmd:   named (a subordinate on the roster by naming), post (a subordinate given a post: guard, worker, training,
//          instructor, office, banner), spar (a dojo bout won), report (a return report read with news in it), feast (a
//          feast held), tribe (a tribe sworn to your nation)
// API: TtlBook.mark(player, kind, deed) · TtlBook.markUuid(server, uuid, kind, deed) (online souls only; an offline owner
//      gets it the next time the deed happens) · TtlBook.markets(player, marketId) (the market3 count, player
//      persistentData `ttl.book.markets` = "m1,m2,...")
const TtlBook = {
  KINDS: { trade: ['bought', 'want', 'haul', 'intel', 'market3'], cmd: ['named', 'post', 'spar', 'report', 'feast', 'tribe'] },

  mark(player, kind, deed) {
    try {
      if (!player || (this.KINDS[kind] || []).indexOf(deed) < 0) return false
      var st = `ttl.quest.${kind}.${deed}`
      if (player.stages.has(st)) return false
      player.stages.add(st)
      console.info(`[ttl] book: ${player.username} ${st}`)
      return true
    } catch (e) {
      console.error(`[ttl] book: marking ${kind}.${deed} failed: ${e}`)
      return false
    }
  },

  markUuid(server, uuid, kind, deed) {
    try {
      var p = typeof TtlSub !== 'undefined' ? TtlSub.online(server, String(uuid)) : null
      return p ? this.mark(p, kind, deed) : false
    } catch (e) {
      console.error(`[ttl] book: marking ${kind}.${deed} by uuid failed: ${e}`)
      return false
    }
  },

  // A purchase in a canon market: `bought`, and `market3` once three different markets have sold to this soul.
  markets(player, marketId) {
    this.mark(player, 'trade', 'bought')
    try {
      var list = String(player.persistentData.getString('ttl.book.markets') || '').split(',').filter(x => x)
      if (list.indexOf(String(marketId)) < 0) {
        list.push(String(marketId))
        player.persistentData.putString('ttl.book.markets', list.slice(0, 32).join(','))
      }
      if (list.length >= 3) this.mark(player, 'trade', 'market3')
    } catch (e) {
      console.error(`[ttl] book: market count failed: ${e}`)
    }
  }
}
