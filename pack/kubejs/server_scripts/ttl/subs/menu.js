// priority: 60
// The roster screen (GD-B1; the engine is subs/subs.js): a /ttlmenu chest screen with one button per subordinate (name,
// kind, CP and rank letter, state, post, level, loyalty); a click opens its card (Call to my side / Send to rest /
// Release), whose buttons run the player's own `/ttl sub rouse|stow|release <id>`; an away subordinate's card has Recall
// (GD-T5 subs/link.js: anywhere with the nation's Thought Link, else only at a Build Desk).
const TtlSubMenu = {
  ICON: { awake: 'minecraft:lime_dye', stowed: 'minecraft:light_blue_dye', away: 'minecraft:yellow_dye', injured: 'minecraft:orange_dye', fallen: 'minecraft:gray_dye' },

  lore(server, x) {
    var cp = TtlSub.cpOf(x)
    return [
      `${x.type.replace(/^.*:/, '')} · ${x.role}`,
      `CP ${cp} (${TtlBattleFormula.rank(cp, TtlSub.cfg())})${x.unsustained ? ' · UNSUSTAINED: no name slot' : ''}`,
      `State: ${x.st}${x.st === 'injured' ? ` until ${new Date(Number(x.until)).toISOString().substring(11, 16)} UTC` : ''} · post ${x.post}`,
      `Level ${x.lvl} · loyalty ${x.loy}`
    ].concat(x.htitle ? [`Honoured: ${x.tname}, ${x.htitle}`] : []).concat(x.rite ? ['Promoted: may grow to level 10'] : []) // GD-T11
      .concat(x.pair ? [x.pair.as === 'mount' ? `Rides with ${x.pair.r ? x.pair.r.name : 'its rider'} (one unit)` : 'In the saddle of its mount'] : []) // GD-T3
  },

  open(server, player) {
    var uuid = TtlSub.uid(player)
    var list = TtlSub.list(server, uuid)
    var items = [{ slot: 4, item: 'minecraft:writable_book', name: 'Your roster', color: '#FDC300',
      lore: [`Names carried: ${TtlSub.used(server, uuid)} of ${TtlSub.slots(server, player)}`, `At your side: ${TtlSub.awakeOf(server, uuid)} of ${TtlSub.num(TtlSub.part('caps').retinue, 4)}`] }]
    var slot = 9
    var self = this
    list.forEach(x => {
      if (slot > 53) return
      items.push({ slot: slot++, item: self.ICON[x.st] || 'minecraft:name_tag', name: x.tname || `#${x.id}`, color: x.unsustained ? '#AAAAAA' : '#FFFFFF', lore: self.lore(server, x), command: `ttl sub card ${x.id}` })
    })
    if (!list.length) items.push({ slot: 22, item: 'minecraft:barrier', name: 'No subordinates yet', color: '#777777', lore: ['Name a monster with Tensura\'s naming screen.'] })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Roster', rows: 6, items: items })}`)
    return list.length
  },

  card(server, player, id) {
    var rec = TtlSub.record(server, TtlSub.uid(player))
    var x = TtlSub.entry(rec, id)
    if (!x) throw 'No such subordinate.'
    var items = [{ slot: 4, item: this.ICON[x.st] || 'minecraft:name_tag', name: x.tname || `#${x.id}`, color: '#FDC300', lore: this.lore(server, x) }]
    if (x.st === 'stowed') items.push({ slot: 20, item: 'minecraft:bell', name: 'Call to my side', color: '#2ECC71', lore: [], command: `ttl sub rouse ${x.id}` })
    if (x.st === 'awake') items.push({ slot: 20, item: 'minecraft:red_bed', name: 'Send to rest', color: '#3498DB', lore: ['Stowed until you call it'], command: `ttl sub stow ${x.id}` })
    if (typeof TtlExped !== 'undefined' && x.st !== 'fallen' && x.st !== 'away') items.push({ slot: 22, item: 'minecraft:map', name: 'Send on a job', color: '#FDC300', lore: ['The expedition board'], command: `ttl exped menu ${x.id}` }) // SO-S2
    if (typeof TtlStanding !== 'undefined' && x.st !== 'fallen') items.push({ slot: 31, item: 'minecraft:paper', name: 'Standing order', color: '#FDC300', lore: ['A request a day, also while you are away'], command: `ttl sub standing ${x.id} menu` }) // GD-T13b
    if (typeof TtlLink !== 'undefined' && x.st === 'away') { // GD-T5: recall from the roster (anywhere with the Link, else at a Build Desk)
      var why = TtlLink.recallRefusal(server, player)
      var jobs = typeof TtlExped !== 'undefined' ? TtlExped.read(server).jobs : {}
      var job = Object.keys(jobs).map(n => jobs[n]).filter(j => j.owner === TtlSub.uid(player) && j.ids.indexOf(Number(x.id)) >= 0)[0] || null
      if (job) items.push(why ? { slot: 22, item: 'minecraft:gray_dye', name: 'Recall', color: '#777777', lore: ['Needs the Thought Link (an Envoy in office)', 'or a Build Desk of your nation'] }
        : { slot: 22, item: 'minecraft:ender_eye', name: 'Recall', color: '#009FE3', lore: ['Back in a quarter of the time left,', 'with nothing to show for it'], command: `ttl link recall ${job.n}` })
    }
    items.push({ slot: 24, item: 'minecraft:lead', name: 'Release', color: '#E74C3C', lore: ['It stays a Tensura subordinate but leaves your roster.', 'The name slot frees after a day.'], command: `ttl sub release ${x.id}` })
    items.push({ slot: 49, item: 'minecraft:arrow', name: 'Back', color: '#FFFFFF', lore: [], command: 'ttl sub' })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: x.tname || 'Subordinate', rows: 6, items: items })}`)
    return 1
  }
}
