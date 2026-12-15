// priority: 65
// The return report (GD-A2, world/build/GRAND_DESIGN.md §2.5): read by the Great Sage's voice 5 s after a Life 2 login when
// the soul was away at least [report] min_away_minutes and has unread lines in the away ledger (world/away.js). It only
// READS the ledger (A3). Groups: Nation, Legion, Realm (ledger lines by away.toml [groups]) and World (the latest rumours of
// world/rumours.js since the soul left, plus `news` lines). Texts: story.toml [report]; numbers: away.toml [report].
//
// Players (Life 2): /ttl report            the chat block now (marks the lines read)
//                   /ttl report menu       the 54-slot screen (/ttlmenu): time away, one icon per line, claim, mark read
//                   /ttl report claim      pays the purse once (TtlAway.claim, a faucet); "nothing to claim" after that
//                   /ttl report read       marks every line read
// Ops:              /ttl report login <player>                 test hook: the login path now (no delay), as a player would see it
//                   /ttl report expect <player> <field> <n>    groups (non-empty groups of the report) · unread · lines
const TtlReport = {
  ICONS: { nation: 'minecraft:white_banner', legion: 'minecraft:iron_sword', realm: 'minecraft:hay_block', world: 'minecraft:map' },
  ORDER: ['nation', 'legion', 'realm', 'world'],

  conf() {
    return (TtlData.away && TtlData.away.report) || {}
  },

  text() {
    return (TtlData.story && TtlData.story.report) || {}
  },

  fill(tpl, vars) {
    return String(tpl || '').replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined ? String(vars[k]) : m))
  },

  awayText(ms) {
    var m = Math.floor(Number(ms) / 60000)
    var d = Math.floor(m / 1440)
    var h = Math.floor((m % 1440) / 60)
    if (d > 0) return `${d} d ${h} h`
    if (h > 0) return `${h} h ${m % 60} min`
    return `${m} min`
  },

  isLife2(player) {
    return TtlLife.phase(player) === 'life2'
  },

  requireLife2(player) {
    if (!this.isLife2(player)) throw 'the report is for souls in their second life'
  },

  // {awayMs, purse, unread, groups: {nation: [{text, urgent, t}], ...}} from the ledger (unread lines only, or all lines of
  // the last [ledger] max_days with `all`).
  build(server, player, all) {
    var rec = TtlAway.rec(TtlAway.load(server), TtlLife.uuid(player))
    var groups = { nation: [], legion: [], realm: [], world: [] }
    rec.lines.filter(l => all || l.u).forEach(l => {
      var g = TtlAway.groupOf(l.k)
      if (groups[g]) groups[g].push({ text: TtlAway.text(l), urgent: !!l.r, t: Number(l.t), kind: l.k })
    })
    var since = Date.now() - Number(rec.awayMs || 0)
    if (typeof TtlRumours !== 'undefined') {
      TtlRumours.recent(server, all ? 0 : since, Number(this.conf().world_lines || 2)).forEach(r => {
        groups.world.push({ text: r.text, urgent: false, t: r.t, kind: 'rumour' })
      })
    }
    Object.keys(groups).forEach(g => groups[g].sort((a, b) => (b.urgent - a.urgent) || (b.t - a.t)))
    return { awayMs: Number(rec.awayMs || 0), purse: Number(rec.purse || 0), unread: rec.lines.filter(l => l.u).length, groups: groups }
  },

  // Groups with at least one line that came from the ledger (rumours alone do not make a report worth showing).
  groupCount(rep) {
    var self = this
    return this.ORDER.filter(g => rep.groups[g].some(i => i.kind !== 'rumour')).length
  },

  tellraw(server, player, parts) {
    server.runCommandSilent(`tellraw ${player.username} ${JSON.stringify(parts)}`)
  },

  // The chat block (§2.5): the Sage's line, one line per group (urgent first, at most per_group items), the buttons.
  chat(server, player, rep) {
    var t = this.text()
    var per = Number(this.conf().per_group || 2)
    var labels = t.groups || {}
    var any = this.groupCount(rep) > 0
    var head = any ? this.fill(t.title, { away: this.awayText(rep.awayMs) }) : this.fill(t.empty, {})
    this.tellraw(server, player, [{ text: '« ', color: 'dark_aqua' }, { text: head, color: 'aqua' }, { text: ' »', color: 'dark_aqua' }])
    var self = this
    this.ORDER.forEach(g => {
      var items = rep.groups[g]
      if (!items.length) return
      var parts = [{ text: ` ${labels[g] || g}   `, color: 'gold' }]
      items.slice(0, per).forEach((i, n) => {
        if (n > 0) parts.push({ text: ' · ', color: 'dark_gray' })
        parts.push({ text: i.text, color: i.urgent ? 'red' : 'gray' })
      })
      if (items.length > per) parts.push({ text: ` (+${items.length - per})`, color: 'dark_gray' })
      self.tellraw(server, player, parts)
    })
    var buttons = [{ text: ' [Open the report]', color: 'green', clickEvent: { action: 'run_command', value: '/ttl report menu' } }]
    if (rep.purse > 0) {
      buttons.push({ text: `   [${this.fill(t.claim_hint, { coins: TtlEcon.text(rep.purse) })}]`, color: 'yellow', clickEvent: { action: 'run_command', value: '/ttl report claim' } })
    }
    this.tellraw(server, player, buttons)
    if (rep.groups.nation.concat(rep.groups.legion, rep.groups.realm).some(i => i.urgent)) {
      server.runCommandSilent(`playsound minecraft:block.bell.use master ${player.username} ~ ~ ~ 1 0.8`)
      server.runCommandSilent(`title ${player.username} actionbar ${JSON.stringify({ text: 'Urgent news waits in your report', color: 'red' })}`)
    }
  },

  // Shows the chat block with the Sage's clip and marks the lines read. Returns the number of groups shown.
  show(server, player) {
    var rep = this.build(server, player, false)
    this.chat(server, player, rep)
    var clip = String(this.text().clip || '')
    if (clip && typeof TtlCorridor !== 'undefined' && TtlCorridor.CLIPS && TtlCorridor.CLIPS[clip] && !TtlDiscord.isBot(player.username)) {
      TtlCorridor.say(server, player.username, clip)
    }
    TtlAway.markRead(server, TtlLife.uuid(player))
    if (this.groupCount(rep) > 0 && typeof TtlBook !== 'undefined') TtlBook.mark(player, 'cmd', 'report') // chapter 26
    console.info(`[ttl] report: shown to ${player.username} (${this.groupCount(rep)} groups, ${rep.unread} lines, purse ${rep.purse})`)
    return this.groupCount(rep)
  },

  // The login path: only for a Life 2 soul away long enough with unread lines. Returns true when shown.
  onLogin(server, player) {
    if (!this.isLife2(player)) return false
    var rep = this.build(server, player, false)
    var min = Number(this.conf().min_away_minutes || 30) * 60000
    if (rep.awayMs < min || rep.unread <= 0) return false
    this.show(server, player)
    return true
  },

  menu(server, player) {
    var rep = this.build(server, player, true)
    var t = this.text()
    var labels = t.groups || {}
    var items = []
    items.push({ slot: 4, item: 'minecraft:clock', name: rep.awayMs > 0 ? `Away ${this.awayText(rep.awayMs)}` : 'The report', color: '#55FFFF',
      lore: [`${rep.unread} unread line${rep.unread === 1 ? '' : 's'}.`, 'Read by the Great Sage.'], command: 'ttl report' })
    if (typeof TtlNotice !== 'undefined') try { var nk = TtlNotice.natKeyOf(server, player); if (nk) items.push({ slot: 6, item: 'minecraft:spyglass', name: `The World's Notice: ${TtlNotice.tierName(TtlNotice.tier(server, nk))}`, color: TtlNotice.tier(server, nk) >= 3 ? '#FF5555' : '#009FE3', lore: TtlNotice.rulesInForce(server, nk).slice(0, 6).reduce((a, t) => a.concat(this.wrap(t)), []).concat(['/ttl notice for the score and watchers']), command: 'ttl notice' }) } catch (e) { console.warn(`[ttl] report: notice icon failed: ${e}`) } // GD-T12a: the tier, the rules in force as lore
    var slot = 9
    var self = this
    this.ORDER.forEach(g => {
      rep.groups[g].forEach(i => {
        if (slot > 44) return
        var when = new Date(i.t).toISOString().replace('T', ' ').slice(0, 16)
        items.push({ slot: slot++, item: self.ICONS[g], name: `${labels[g] || g}`, color: i.urgent ? '#FF5555' : '#FFD966',
          lore: self.wrap(i.text).concat([`${when} UTC`]) })
      })
    })
    items.push({ slot: 46, item: String(TtlEcon.item('gold')), name: rep.purse > 0 ? `Claim ${TtlEcon.text(rep.purse)}` : 'Purse empty', color: '#FFFF55',
      lore: ['Coins your people earned while you were away.'], command: 'ttl report claim' })
    items.push({ slot: 52, item: 'minecraft:writable_book', name: 'Mark read', color: '#FFFFFF', lore: ['Clears the unread marks.'], command: 'ttl report read' })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'Report', rows: 6, items: items })}`)
  },

  wrap(text) {
    var out = []
    var line = ''
    String(text).split(' ').forEach(w => {
      if ((line + ' ' + w).trim().length > 38) {
        out.push(line.trim())
        line = w
      } else {
        line += ' ' + w
      }
    })
    if (line.trim()) out.push(line.trim())
    return out
  },

  claim(server, player) {
    var t = this.text()
    var paid = TtlAway.claim(server, player)
    if (paid <= 0) {
      player.tell(Text.gray(String(t.nothing || 'There is nothing to claim.')))
      return 0
    }
    player.tell(Text.yellow(this.fill(t.claimed, { coins: TtlEcon.text(paid) })))
    return paid
  }
}

PlayerEvents.loggedIn(event => {
  var server = event.server
  var player = event.player
  var name = String(player.username)
  server.scheduleInTicks(Math.max(1, Number(TtlReport.conf().delay_seconds || 5)) * 20, () => {
    try {
      var p = server.getPlayerList().getPlayerByName(name)
      if (p) TtlReport.onLogin(server, p)
    } catch (e) {
      console.error(`[ttl] report: login report for ${name} failed: ${e}`)
    }
  })
})

ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.error(`[ttl] report command failed: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var server = ctx => ctx.source.getServer()
  var me = ctx => ctx.source.getPlayerOrException()
  var who = ctx => Arguments.PLAYER.getResult(ctx, 'target')
  var ops = src => src.hasPermission(2)
  var self = fn => ctx => {
    var p = me(ctx)
    TtlReport.requireLife2(p)
    return fn(server(ctx), p, ctx)
  }

  var expect = ctx => {
    var p = who(ctx)
    var field = String(Arguments.STRING.getResult(ctx, 'field'))
    var want = String(Arguments.INTEGER.getResult(ctx, 'n'))
    var rep = TtlReport.build(server(ctx), p, false)
    var got
    if (field === 'groups') got = String(TtlReport.groupCount(rep))
    else if (field === 'unread') got = String(rep.unread)
    else if (field === 'lines') got = String(TtlReport.ORDER.reduce((n, g) => n + rep.groups[g].filter(i => i.kind !== 'rumour').length, 0))
    else throw `unknown field ${field} (groups | unread | lines)`
    if (got !== want) throw `report ${p.username}: expected ${field} ${want}, got ${got}`
    ctx.source.sendSystemMessage(Text.of(`report ${p.username}: ${field} ${want} as expected`))
    return 1
  }

  event.register(Commands.literal('ttl')
    .then(Commands.literal('report')
      .executes(logged(self((s, p) => { TtlReport.show(s, p); return 1 })))
      .then(Commands.literal('menu').executes(logged(self((s, p) => { TtlReport.menu(s, p); return 1 }))))
      .then(Commands.literal('claim').executes(logged(self((s, p) => (TtlReport.claim(s, p) > 0 ? 1 : 0)))))
      .then(Commands.literal('read').executes(logged(self((s, p) => {
        TtlAway.markRead(s, TtlLife.uuid(p))
        p.tell(Text.gray('Report: every line is marked read.'))
        return 1
      }))))
      .then(Commands.literal('login').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event)).executes(logged(ctx => {
        var shown = TtlReport.onLogin(server(ctx), who(ctx))
        ctx.source.sendSystemMessage(Text.of(`report: login report ${shown ? 'shown' : 'not shown'} to ${who(ctx).username}`))
        return shown ? 1 : 0
      }))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('target', Arguments.PLAYER.create(event))
        .then(Commands.argument('field', Arguments.STRING.create(event)).then(Commands.argument('n', Arguments.INTEGER.create(event)).executes(logged(expect))))))))
})
