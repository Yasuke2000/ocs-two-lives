// priority: 62
// The live command layer (GD-B2, world/build/GRAND_DESIGN.md §3.4; data design/data/subs.toml [orders], [stance]).
// Group orders through Tensura's own subordinate API (SubordinateHelper, Wave 0 probe `order`: the helpers work from
// KubeJS; OwnerCommand is 0 follow / 1 wander, stay is the sit flag; Behaviour 0 neutral, 1 passive, 2 aggressive, 3 protect),
// each call in try/catch with the NBT fallback. Tensura's right-click cycling keeps working next to it.
//   follow     SubordinateHelper.setFollow                      {OwnerCommand:0, Sitting:0b}
//   hold       setStay                                          {Sitting:1b}
//   guard      setWander + setWanderPos (here)                  {OwnerCommand:1, WanderPosX/Y/Z}
//   attack     setAggressive + setTarget (the baton's entity)   {Behaviour:2}
//   protect    setProtect                                       {Behaviour:3}
//   standdown  removeTarget + setPassive                        {Behaviour:1}
//   neutral    setNeutral                                       {Behaviour:0}
// Squads: every subordinate is in squad a or b (record `squad`, entity tag ttl.sq.a|b); orders and stances go to a squad or
// all. Orders reach the soul's awake subordinates within [orders] range.
// "Attack that" is refused on players unless TtlPvp (or the legion's own scope: arenas, wars, PvP quests) allows it between
// the two souls, on entities tagged ttl.npc, and on another soul's subordinate outside the same rule; inside a domain
// (world/domains.js, e.g. Tempest's) Aggressive is forced down to Protect (X10; subs/guard.js keeps it so).
// THE COMMAND BATON ttl:command_baton (startup_scripts/ttl/items.js; recipe below): right-click an entity = attack that;
// right-click a block = guard here; sneak + right-click = the War Table (/ttlmenu: squads A/B/all, the seven orders, the
// four stances, rouse and stow).
// API: TtlSubOrders.give(server, player, order, squad, opts {target, pos}) -> {n, why, order} · squad(server, player, ids, sq)
//      · stance(server, player, squad, stance) · members(server, player, squad) · state(e) -> {cmd, sit, beh} · table(server,
//      player, squad) · baton(server, player, kind, what)
const TtlSubOrders = {
  ORDERS: ['follow', 'hold', 'guard', 'attack', 'protect', 'standdown', 'neutral'],
  BATON: 'ttl:command_baton',
  sh: undefined,
  bp: undefined,
  told: {},

  part() {
    return TtlSub.part('orders')
  },

  helper() {
    if (this.sh === undefined) {
      try {
        this.sh = Java.loadClass('io.github.manasmods.tensura.util.SubordinateHelper')
      } catch (e) {
        console.warn(`[ttl] subs: SubordinateHelper not reachable, orders use NBT: ${e}`)
        this.sh = null
      }
    }
    return this.sh
  },

  blockPos(x, y, z) {
    if (this.bp === undefined) {
      try {
        this.bp = Java.loadClass('net.minecraft.core.BlockPos')
      } catch (e) {
        this.bp = null
      }
    }
    return this.bp ? new this.bp(Math.floor(x), Math.floor(y), Math.floor(z)) : null
  },

  // Tensura's helper, else the NBT fallback. True when the helper ran.
  call(server, e, name, nbt) {
    var sh = this.helper()
    try {
      if (sh) {
        sh[name](e)
        return true
      }
    } catch (err) {
      console.warn(`[ttl] subs: SubordinateHelper.${name} failed, NBT fallback: ${err}`)
    }
    var id = TtlSub.sidOf(e)
    if (id && nbt) TtlCmd.run(server, `data merge entity ${TtlSub.sel(id)} ${nbt}`)
    return false
  },

  state(e) {
    var t = e.getNbt()
    var sit = false
    try {
      var sh = this.helper()
      sit = sh ? !!sh.isOrderedToStay(e) : !!t.getBoolean('Sitting')
    } catch (err) {
      sit = !!t.getBoolean('Sitting')
    }
    return { cmd: Number(t.getInt('OwnerCommand')), sit: sit, beh: Number(t.getInt('Behaviour')) }
  },

  orderName(e) {
    var s = this.state(e)
    return s.sit ? 'hold' : s.cmd === 1 ? 'guard' : 'follow'
  },

  // The soul's awake subordinates of a squad ('a' | 'b' | 'all') within range, loaded: [{entry, e}].
  members(server, player, squad) {
    var uuid = TtlSub.uid(player)
    var r = TtlSub.num(this.part().range, 48)
    var out = []
    TtlSub.list(server, uuid).forEach(x => {
      if (x.st !== 'awake') return
      if (squad && squad !== 'all' && String(x.squad || 'a') !== String(squad)) return
      var e = TtlSub.loadedEntity(server, x)
      if (!e || String(e.level.dimension) !== String(player.level.dimension)) return
      if (Math.abs(e.x - player.x) > r || Math.abs(e.z - player.z) > r) return
      out.push({ entry: x, e: e })
    })
    return out
  },

  domainAt(server, e) {
    try {
      return typeof TtlDomains !== 'undefined' ? TtlDomains.of(server, String(e.level.dimension), Math.floor(e.x), Math.floor(e.z)) : null
    } catch (err) {
      console.warn(`[ttl] subs: domain check failed: ${err}`)
      return null
    }
  },

  // Why `player`'s subordinates may not attack `target`, or ''.
  attackRefusal(server, player, target) {
    if (!target || !target.isLiving || !target.isLiving()) return 'not a creature'
    if (target.isPlayer()) {
      if (TtlSub.uid(target) === TtlSub.uid(player)) return 'yourself'
      var v = typeof TtlSubGuard !== 'undefined' ? TtlSubGuard.pvp(server, player, target) : { ok: false, why: 'no PvP' }
      return v.ok ? '' : `not a soul outside an arena, a war or a quest that allows it (${v.why})`
    }
    var tags = target.getTags()
    if (tags.contains('ttl.npc') || tags.contains('ttl_tempest_resident')) return 'a protected NPC'
    if (tags.contains(TtlSub.TAG)) {
      var f = TtlSub.find(server, TtlSub.sidOf(target))
      if (f && f.owner === TtlSub.uid(player)) return 'your own subordinate'
      var other = f ? TtlSub.online(server, f.owner) : null
      var w = other && typeof TtlSubGuard !== 'undefined' ? TtlSubGuard.pvp(server, player, other) : { ok: false }
      if (!w.ok) return "another soul's subordinate"
    }
    return ''
  },

  one(server, player, m, order, opts) {
    var e = m.e
    var x = m.entry
    if (order === 'follow') this.call(server, e, 'setFollow', '{OwnerCommand:0,Sitting:0b}')
    else if (order === 'hold') this.call(server, e, 'setStay', '{Sitting:1b}')
    else if (order === 'guard') {
      this.call(server, e, 'setWander', '{OwnerCommand:1,Sitting:0b}')
      var pos = opts.pos || { x: player.x, y: player.y, z: player.z }
      var bp = this.blockPos(pos.x, pos.y, pos.z)
      var done = false
      try {
        var sh = this.helper()
        if (sh && bp) {
          sh.setWanderPos(e, bp)
          done = true
        }
      } catch (err) {
        done = false
      }
      if (!done) {
        try {
          if (bp) {
            e.setWanderPos(bp)
            done = true
          }
        } catch (err) {
          done = false
        }
      }
      if (!done) TtlCmd.run(server, `data merge entity ${TtlSub.sel(x.id)} {WanderPosX:${Math.floor(pos.x)},WanderPosY:${Math.floor(pos.y)},WanderPosZ:${Math.floor(pos.z)}}`)
    } else if (order === 'attack') {
      if (this.domainAt(server, e) || (opts.target && this.domainAt(server, opts.target))) {
        this.call(server, e, 'setProtect', '{Behaviour:3}')
        return 'domain'
      }
      this.call(server, e, 'setAggressive', '{Behaviour:2}')
      if (opts.target) {
        var set = false
        try {
          var h = this.helper()
          if (h) {
            h.setTarget(e, opts.target)
            set = true
          }
        } catch (err) {
          set = false
        }
        if (!set) {
          try {
            e.setTarget(opts.target)
          } catch (err) {
            console.warn(`[ttl] subs: #${x.id} could not take its target: ${err}`)
          }
        }
      }
    } else if (order === 'protect') this.call(server, e, 'setProtect', '{Behaviour:3}')
    else if (order === 'standdown') {
      try {
        var hh = this.helper()
        if (hh) hh.removeTarget(e)
        else e.setTarget(null)
      } catch (err) {
        // no target to drop
      }
      this.call(server, e, 'setPassive', '{Behaviour:1}')
    } else if (order === 'neutral') this.call(server, e, 'setNeutral', '{Behaviour:0}')
    return ''
  },

  // One order to a squad: {n, why, order, domain (how many were held to Protect)}. Throws a player-facing refusal.
  give(server, player, order, squad, opts) {
    opts = opts || {}
    order = String(order).toLowerCase()
    if (order === 'stay') order = 'hold'
    if (this.ORDERS.indexOf(order) < 0) throw `No order ${order} (${this.ORDERS.join(', ')}).`
    if (TtlLife.phase(player) !== 'life2') throw 'Only a soul in its second life commands subordinates.'
    if (order === 'attack') {
      if (!opts.target) throw 'Point the baton at what they should attack.'
      var why = this.attackRefusal(server, player, opts.target)
      if (why) throw `They will not attack that: ${why}.`
    }
    var ms = this.members(server, player, squad || 'all')
    if (!ms.length) throw 'None of your subordinates stands near enough to hear you.'
    var held = 0
    var self = this
    ms.forEach(m => { if (self.one(server, player, m, order, opts) === 'domain') held++ })
    console.info(`[ttl] subs: ${player.username} ordered ${order} to ${ms.length} (squad ${squad || 'all'})${held ? `, ${held} held to protect (domain)` : ''}`)
    if (held) player.tell(Text.yellow('This is protected land: they will protect you, not attack.'))
    return { n: ms.length, order: order, domain: held }
  },

  // Squad assignment: entry.squad and the entity tag ttl.sq.a|b.
  squad(server, player, ids, sq) {
    sq = String(sq).toLowerCase()
    if (sq !== 'a' && sq !== 'b') throw 'Squads are a and b.'
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var n = 0
    rec.list.forEach(x => {
      if (ids !== 'all' && ids.indexOf(Number(x.id)) < 0) return
      x.squad = sq
      n++
      var e = x.st === 'awake' ? TtlSub.loadedEntity(server, x) : null
      if (e) {
        e.removeTag(sq === 'a' ? 'ttl.sq.b' : 'ttl.sq.a')
        e.addTag(`ttl.sq.${sq}`)
      }
    })
    TtlSub.save(server, uuid, rec)
    return n
  },

  stance(server, player, squad, stance) {
    var uuid = TtlSub.uid(player)
    var ids = TtlSub.list(server, uuid).filter(x => !squad || squad === 'all' || String(x.squad || 'a') === String(squad)).map(x => Number(x.id))
    if (!ids.length) throw 'No subordinate in that squad.'
    var n = TtlSubStance.setStance(server, uuid, ids, String(stance).toLowerCase())
    if (String(stance) === 'guard') this.members(server, player, squad).forEach(m => TtlSubOrders.call(server, m.e, 'setProtect', '{Behaviour:3}'))
    return n
  },

  // The War Table: a /ttlmenu screen. Buttons run the soul's own /ttl sub commands.
  table(server, player, squad) {
    squad = squad || 'all'
    var items = []
    var sqs = [['a', 'Squad A', 'minecraft:red_banner'], ['b', 'Squad B', 'minecraft:blue_banner'], ['all', 'Everyone', 'minecraft:white_banner']]
    sqs.forEach((s, i) => items.push({ slot: 2 + i * 2, item: s[2], name: s[1], color: s[0] === squad ? '#FDC300' : '#FFFFFF', lore: s[0] === squad ? ['Selected'] : ['Select'], command: `ttl sub table ${s[0]}` }))
    var orders = [['follow', 'Follow', 'minecraft:lead'], ['hold', 'Hold', 'minecraft:shield'], ['guard', 'Guard here', 'minecraft:bell'],
      ['protect', 'Protect me', 'minecraft:totem_of_undying'], ['standdown', 'Stand down', 'minecraft:white_wool'], ['neutral', 'Neutral', 'minecraft:gray_wool']]
    orders.forEach((o, i) => items.push({ slot: 19 + i, item: o[2], name: o[1], color: '#1D71B8', lore: [`Order to ${squad === 'all' ? 'everyone' : 'squad ' + squad.toUpperCase()}`], command: `ttl sub order ${o[0]} ${squad}` }))
    items.push({ slot: 25, item: 'minecraft:iron_sword', name: 'Attack that', color: '#E74C3C', lore: ['Right-click a creature with the baton'] })
    var st = [['line', 'Line', 'minecraft:iron_chestplate', 'The baseline'], ['wedge', 'Wedge', 'minecraft:iron_axe', 'Attack x1.15, armour -2'],
      ['guard', 'Guard', 'minecraft:shield', 'Attack x0.90, armour +4, stays near you'], ['skirmish', 'Skirmish', 'minecraft:feather', 'Attack x0.85, leaves the fight at 35% health']]
    st.forEach((s, i) => items.push({ slot: 37 + i * 2, item: s[2], name: `Stance: ${s[1]}`, color: '#009FE3', lore: [s[3]], command: `ttl sub stance ${s[0]} ${squad}` }))
    items.push({ slot: 47, item: 'minecraft:bell', name: 'Call all to my side', color: '#2ECC71', lore: [], command: 'ttl sub rouse all' })
    items.push({ slot: 51, item: 'minecraft:red_bed', name: 'Send all to rest', color: '#3498DB', lore: [], command: 'ttl sub stow all' })
    items.push({ slot: 49, item: 'minecraft:writable_book', name: 'Roster', color: '#FFFFFF', lore: [], command: 'ttl sub' })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'War Table', rows: 6, items: items })}`)
    return 1
  },

  // The baton's three uses. kind: 'entity' (what = the entity), 'block' (what = {x, y, z}), 'table'.
  baton(server, player, kind, what) {
    if (kind === 'table') return this.table(server, player, 'all')
    if (kind === 'entity') return this.give(server, player, 'attack', 'all', { target: what })
    return this.give(server, player, 'guard', 'all', { pos: { x: what.x + 0.5, y: what.y + 1, z: what.z + 0.5 } })
  },

  holdsBaton(player) {
    try {
      return String(player.getMainHandItem().id) === this.BATON
    } catch (e) {
      return false
    }
  },

  // A refused baton use is told at most once a second (both hands fire the events).
  tell(player, line) {
    var k = String(player.username)
    var now = Date.now()
    if (this.told[k] && now - this.told[k] < 1000) return
    this.told[k] = now
    player.tell(Text.red(line))
  }
}

// The baton on an entity: attack that (sneaking: the War Table).
ItemEvents.entityInteracted(TtlSubOrders.BATON, event => {
  var cancel = false
  try {
    var p = event.player
    if (!p || String(event.hand) !== 'MAIN_HAND') return
    cancel = true
    var server = p.getServer()
    if (p.isShiftKeyDown()) TtlSubOrders.baton(server, p, 'table', null)
    else {
      var r = TtlSubOrders.baton(server, p, 'entity', event.target)
      p.tell(Text.gold(`${r.n} ${r.n === 1 ? 'subordinate attacks' : 'subordinates attack'}${r.domain ? ' (protect, on protected land)' : ''}.`))
    }
  } catch (e) {
    TtlSubOrders.tell(event.player, String(e))
  }
  if (cancel) event.cancel()
})

// The baton on a block: guard here (sneaking: the War Table).
BlockEvents.rightClicked(event => {
  var cancel = false
  try {
    var p = event.player
    if (!p || String(event.hand) !== 'MAIN_HAND' || !TtlSubOrders.holdsBaton(p)) return
    cancel = true
    var server = p.getServer()
    if (p.isShiftKeyDown()) TtlSubOrders.baton(server, p, 'table', null)
    else {
      var b = event.block
      var r = TtlSubOrders.baton(server, p, 'block', { x: b.x, y: b.y, z: b.z })
      p.tell(Text.gold(`${r.n} ${r.n === 1 ? 'subordinate guards' : 'subordinates guard'} this place.`))
    }
  } catch (e) {
    TtlSubOrders.tell(event.player, String(e))
  }
  if (cancel) event.cancel()
})

// The baton in the air while sneaking: the War Table.
ItemEvents.rightClicked(TtlSubOrders.BATON, event => {
  try {
    var p = event.player
    if (!p || String(event.hand) !== 'MAIN_HAND' || !p.isShiftKeyDown()) return
    TtlSubOrders.baton(p.getServer(), p, 'table', null)
  } catch (e) {
    TtlSubOrders.tell(event.player, String(e))
  }
})

// The baton: a stick and a magic crystal (§3.4). Only when both exist (the item comes with a restart).
ServerEvents.recipes(event => {
  var needs = [TtlSubOrders.BATON, 'minecraft:stick', 'tensura:low_quality_magic_crystal']
  var missing = needs.filter(id => !Item.exists(id))
  if (missing.length > 0) {
    console.warn(`[ttl] subs: command baton recipe not added, unknown items: ${missing.join(', ')}`)
    return
  }
  event.shaped(TtlSubOrders.BATON, [' C', 'S '], { C: 'tensura:low_quality_magic_crystal', S: 'minecraft:stick' }).id('ttl:command_baton')
})
