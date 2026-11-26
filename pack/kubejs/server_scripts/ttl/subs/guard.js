// priority: 62
// Downed, not dead; the owner's PvP rule; the domain rule (GD-B2, world/build/GRAND_DESIGN.md §3.4, §3.7 X2 X10 X11, G1;
// data design/data/battle.toml [fate], subs.toml [stance] [orders]).
// DOWNED (Wave 0 probe `downed`: beforeHurt sees the final damage and can cancel a killing blow): a blow that would kill an
// awake subordinate is cancelled, it is stowed with smoke (its NBT kept, as GD-B1's stow) and the fate table decides:
//   safe       arenas, sparring, the dojo          fallen 0%    else injured 1 h
//   normal     wild mobs, camps, raids, jobs       fallen 0%    else injured 24 h
//   dangerous  war hours against the enemy nation, a ttl.boss, an active calamity ([fate] calamity_events)
//                                                  fallen 20%   else injured 72 h
// Injured: loyalty [resolve] loyalty.injured; fallen: TtlSub.fall (the office empties, squadmates lose loyalty). The battle
// engine (battle/battle.js) rolls the same table with its seeded draws.
// OWNER RULE (X11, A5): a player's blow on a subordinate lands only when PvP is allowed between that player and the owner
// (TtlPvp when it exists, else the legion's scope: arenas, wars, PvP quests); never while the owner is offline. A
// subordinate's blow on a player is its owner's blow under the same rule (the legion's mayHurt pattern).
// SWEEP every [orders] sweep_ticks: an awake subordinate set Aggressive (by us or by Tensura's own cycling) inside a domain
// is set to Protect (X10); Guard stance units keep Protect and walk back when farther than [stance] guard_radius from the
// owner; Skirmish units under [stance] skirmish_leave of their health follow and go passive.
// API: TtlSubGuard.pvp(server, a, b) -> {ok, why} · context(server, e, attacker) -> safe|normal|dangerous · fate(ctx, u) ->
//      {fallen, hours} · downed(server, e, ctx, why) · sweep(server) · test hook ttl.subs.testfate ('fallen' | 'injured' | '').
const TtlSubGuard = {
  TESTFATE: 'ttl.subs.testfate',
  busy: {},

  fateConf() {
    return (TtlData.battle || {}).fate || {}
  },

  fate(ctx, u) {
    var f = this.fateConf()[String(ctx)] || this.fateConf().normal || { fallen: 0, hours: 24 }
    var fallen = Number(f.fallen || 0) > 0 && Number(u) < Number(f.fallen)
    return { fallen: fallen, hours: Number(f.hours || 24), ctx: String(ctx) }
  },

  // May a's subordinates hurt b (and b hurt a's subordinates)? Both are players.
  pvp(server, a, b) {
    if (!a || !b) return { ok: false, why: 'away' }
    if (TtlSub.uid(a) === TtlSub.uid(b)) return { ok: true, why: 'own' }
    try {
      if (typeof TtlPvp !== 'undefined' && typeof TtlPvp.allowed === 'function') {
        var v = TtlPvp.allowed(server, a, b)
        var ok = v && typeof v === 'object' ? !!v.ok : !!v
        return { ok: ok, why: ok ? 'pvp rules' : `pvp rules: ${v && v.why ? v.why : 'refused'}` }
      }
      if (typeof TtlLegion !== 'undefined') return TtlLegion.pvp(server, a, b)
    } catch (e) {
      console.error(`[ttl] subs: PvP check failed: ${e}`)
    }
    return { ok: false, why: 'no PvP' }
  },

  ownerOf(server, e) {
    var f = TtlSub.find(server, TtlSub.sidOf(e))
    return f ? { uuid: f.owner, entry: f.entry, player: TtlSub.online(server, f.owner) } : null
  },

  calamity(server) {
    try {
      if (typeof TtlEvents === 'undefined') return false
      return (this.fateConf().calamity_events || []).some(id => TtlEvents.isActive(server, String(id)))
    } catch (e) {
      return false
    }
  },

  // The fate context of a killing blow on subordinate e by attacker (may be null).
  context(server, e, attacker) {
    if (typeof TtlDojo !== 'undefined' && TtlDojo.sparring(e)) return 'safe' // GD-T4: a dojo bout
    try {
      if (typeof TtlLegion !== 'undefined' && TtlLegion.inArena(server, e)) return 'safe'
    } catch (err) {
      // no arena data
    }
    if (attacker) {
      try {
        if (attacker.getTags && attacker.getTags().contains('ttl.boss')) return 'dangerous'
        if (attacker.isPlayer && attacker.isPlayer() && typeof TtlNations !== 'undefined') {
          var o = this.ownerOf(server, e)
          var mine = o && o.player ? TtlNations.of(server, o.player) : null
          var theirs = TtlNations.of(server, attacker)
          if (mine && theirs && TtlNations.atWar(server, mine.key, theirs.key)) return 'dangerous'
        }
      } catch (err) {
        console.warn(`[ttl] subs: fate context unread: ${err}`)
      }
    }
    if (this.calamity(server)) return 'dangerous'
    return 'normal'
  },

  testFate(server) {
    return String(server.persistentData.getString(this.TESTFATE) || '')
  },

  // The killing blow is cancelled: stow with smoke, then the fate. Returns the fate or null.
  downed(server, e, ctx, why) {
    var id = TtlSub.sidOf(e)
    if (!id || this.busy[id]) return null
    var f = TtlSub.find(server, id)
    if (!f || f.entry.st !== 'awake') return null
    this.busy[id] = true
    try {
      var hp = Number(e.getHealth())
      var r = TtlSub.stow(server, f.owner, id, { force: true, why: `downed (${why || ctx})` })
      if (!r.ok) {
        console.warn(`[ttl] subs: #${id} could not be stowed when downed (${r.why}): it is left at 1 health`)
        try {
          e.setHealth(1)
        } catch (err) {
          // nothing more to do
        }
        return null
      }
      var test = this.testFate(server)
      var fate = this.fate(ctx, test === 'injured' ? 2 : Math.random())
      if (test === 'fallen') fate.fallen = true // test hook: the death roll, whatever the context
      return TtlSub.afterDown(server, f.owner, id, fate, `${why || ctx}`, hp)
    } finally {
      delete this.busy[id]
    }
  },

  // The sweep: domain rule, Guard and Skirmish.
  sweep(server) {
    var st = TtlSub.part('stance')
    var gr = TtlSub.num(st.guard_radius, 6)
    var leave = TtlSub.num(st.skirmish_leave, 0.35)
    var self = this
    TtlSub.owners(server).forEach(o => {
      var p = TtlSub.online(server, o)
      if (!p) return
      TtlSub.list(server, o).forEach(x => {
        if (x.st !== 'awake') return
        var e = TtlSub.loadedEntity(server, x)
        if (!e) return
        var s = TtlSubOrders.state(e)
        if (s.beh === 2 && TtlSubOrders.domainAt(server, e)) {
          TtlSubOrders.call(server, e, 'setProtect', '{Behaviour:3}')
          console.info(`[ttl] subs: #${x.id} ${x.tname} held to protect (domain)`)
          return
        }
        if (x.stance === 'guard') {
          if (s.beh !== 3) TtlSubOrders.call(server, e, 'setProtect', '{Behaviour:3}')
          var far = String(e.level.dimension) === String(p.level.dimension) && (Math.abs(e.x - p.x) > gr || Math.abs(e.z - p.z) > gr)
          if (far && !s.sit && s.cmd !== 1) {
            try {
              e.getNavigation().moveTo(p.x, p.y, p.z, 1.2)
            } catch (err) {
              // the follow order brings it back in time
            }
          }
        } else if (x.stance === 'skirmish' && s.beh !== 1) {
          var max = Number(e.getMaxHealth())
          if (max > 0 && Number(e.getHealth()) / max < leave) {
            TtlSubOrders.call(server, e, 'setFollow', '{OwnerCommand:0,Sitting:0b}')
            TtlSubOrders.call(server, e, 'setPassive', '{Behaviour:1}')
            console.info(`[ttl] subs: #${x.id} ${x.tname} leaves the fight (skirmish)`)
          }
        }
      })
    })
    return self
  }
}

// One handler for every blow that touches a subordinate (as victim or as attacker). The cancel leaves by throwing (KubeJS
// EventExit): outside the try.
EntityEvents.beforeHurt(event => {
  var cancel = false
  try {
    var victim = event.entity
    var server = victim.getServer()
    var a = event.source ? event.source.actual : null
    var vTag = victim.getTags().contains(TtlSub.TAG)
    // A subordinate strikes a player: its owner's blow.
    if (!vTag && victim.isPlayer() && a && !a.isPlayer() && a.getTags().contains(TtlSub.TAG)) {
      var oa = TtlSubGuard.ownerOf(server, a)
      if (oa) {
        var va = TtlSubGuard.pvp(server, oa.player, victim)
        if (!va.ok) {
          cancel = true
          try {
            a.setTarget(null)
          } catch (err) {
            // the next blow is cancelled as well
          }
        }
      }
    }
    if (vTag && !cancel) {
      var o = TtlSubGuard.ownerOf(server, victim)
      // A player strikes a subordinate (X11): only where PvP holds between him and the owner, never while the owner is offline.
      if (o && a && a.isPlayer() && TtlSub.uid(a) !== o.uuid) {
        var v = o.player ? TtlSubGuard.pvp(server, a, o.player) : { ok: false, why: 'owner away' }
        if (!v.ok) cancel = true
      }
      if (!cancel && o && o.entry.st === 'awake' && Number(event.damage) >= Number(victim.getHealth())) {
        cancel = true
        var ctx = TtlSubGuard.context(server, victim, a)
        server.scheduleInTicks(1, () => {
          try {
            TtlSubGuard.downed(server, victim, ctx, a ? String(a.type) : 'a blow')
          } catch (err) {
            console.error(`[ttl] subs: downed handling failed: ${err}`)
          }
        })
      }
    }
  } catch (e) {
    console.error(`[ttl] subs: blow check failed: ${e}`)
  }
  if (cancel) event.cancel()
})

// The sweep loop starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlSubGuard.started = false
ServerEvents.tick(event => {
  if (TtlSubGuard.started) return
  TtlSubGuard.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.subs.guardloop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.subs.guardloop')) === stamp
  var loop = () => server.scheduleInTicks(TtlSub.num(TtlSub.part('orders').sweep_ticks, 100), () => {
    if (!alive()) return
    try {
      if (!server.persistentData.getBoolean('ttl.subs.sweephold')) TtlSubGuard.sweep(server) // test hook: `ttl sub test <p> sweephold on`
    } catch (e) {
      console.error(`[ttl] subs: guard sweep failed: ${e}`)
    }
    loop()
  })
  loop()
})
