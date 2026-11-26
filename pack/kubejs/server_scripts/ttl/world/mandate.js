// priority: 55
// The Forest Mandate (GD-T6, world/build/GRAND_DESIGN.md §4 T6, §2.2 "Wardenship"; data design/data/mandate.toml ->
// TtlData.mandate; commands in world/commands.js; the shrine NPC is the npcs.toml kind `dryad_warden`). Wardenships are ours:
// the dryads keep the forest (N6), Treyni herself is not at the shrine (owner decision 26/11/2026).
//   Regions   the Jura (canon letter J) cut into [[region]] rows around anchors: a column belongs to the nearest region
//             anchor within its radius. Each region keeps a THREAT 0-100.
//   Daily     the `mandate` step of world_day (order 30): + per_day, + dark_tide while the tide is dark, + camp_full per
//             enemies.toml camp of the region at full stock, + calamity while calamity_rising or blood_moon is active,
//             + famine while a famine runs at the region's market, + patrol_won per won patrol since the last day (negative),
//             - 1 per guild_kills guild kills counted there (economy/guild.js +line), + camp_cleared per camp that fell or
//             was routed since the last day, + sworn_tribe per sworn tribe whose chief stands there; clamped 0-100. Then
//             the band's effects: Overrun starts [effects] overrun_event at the region's market (a market.toml event; it
//             ends when the region drops below Overrun) and lowers every nation's attitude with the region's tribes; Calm feeds the market safety driver (EP2) and counts
//             the calm streak (SO-M3 objective `ward`).
//   Wardens   a nation of rank [ward] min_rank or more asks the dryad warden (`/ttl mandate ask <region>`, the owner, within
//             ask_radius of the warden or the shrine) for one region (more by [ward] max). Duty: patrols_week won patrols
//             a week (expedition jobs of kind `mandate`, subs/expedition.js; the force is the region's band at dispatch,
//             battle.toml mandate_t<band>). On the first world_day of a new economy week: duty met -> rep with rep_faction
//             for every member (TtlEnvoy.repTo: also offline), the stipend from the region market's coffer into the
//             treasury (never more than it holds, A7), the title; not met -> the wardenship lapses and nothing else. A held
//             ward adds [ward] value to the nation's value (nations.js +line).
// API: TtlMandate.regions() · region(id) · regionAt(x, z) · read(server) · save(server, v) · threat(server, id) · band(t)
//      · bandName(t) · daily(server) · patrolWon(server, id, key) · kills(server, x, z, n) · ask(server, player, id)
//      · grant(server, key, id, by) · release(server, player, id) · weekly(server, force) · wardsOf(server, key)
//      · valueOf(server, key) · raidMult(server, x, z) (a hook: x2 in an Overrun region; caravans roll no raids yet)
//      · onClick(player, entity, hand) (story/cast.js +line) · menu(server, player) · lines(server, player)
// Server persistentData `ttl.mandate` (JSON {regions: {id: {threat, warden, since, wk, patrols, calm, won, kills, camps:
//   {campId: stock}, last: {day, parts}, wave (1 while its Overrun event runs)}}, shrine: {uuid: 1} (test hook: at the
//   shrine), isolate (test hook: only the day, patrols and guild kills move the threat)}).
const TtlMandate = {
  KEY: 'ttl.mandate',
  TAG: 'ttl.npc.dryad_warden',
  lastClick: {},

  conf() {
    return TtlData.mandate || {}
  },

  part(name) {
    return this.conf()[name] || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  regions() {
    return this.conf().region || []
  },

  region(id) {
    var out = null
    this.regions().forEach(r => { if (String(r.id) === String(id)) out = r })
    return out
  },

  anchorOf(r) {
    var a = typeof TtlAnchors !== 'undefined' ? TtlAnchors[String(r.anchor)] : null
    return a ? { x: Number(a.x), z: Number(a.z) } : null
  },

  // The region id of an overworld column, or ''.
  regionAt(x, z) {
    try {
      if (typeof TtlWorld !== 'undefined' && TtlWorld.grid()) {
        var letter = String(TtlWorld.ownerAt(x, z) || '')
        if (letter && letter !== 'J') return ''
      }
    } catch (e) {
      // no map: the anchors alone decide
    }
    var best = ''
    var bd = 0
    var self = this
    this.regions().forEach(r => {
      var a = self.anchorOf(r)
      if (!a) return
      var d = Math.sqrt((a.x - x) * (a.x - x) + (a.z - z) * (a.z - z))
      if (d <= self.num(r.radius, 500) && (!best || d < bd)) {
        best = String(r.id)
        bd = d
      }
    })
    return best
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  read(server) {
    var v = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      v = raw ? JSON.parse(raw) : {}
    } catch (e) {
      console.error(`[ttl] mandate: state unreadable, starting over: ${e}`)
      v = {}
    }
    if (!v || typeof v !== 'object') v = {}
    if (!v.regions || typeof v.regions !== 'object') v.regions = {}
    if (!v.shrine || typeof v.shrine !== 'object') v.shrine = {}
    var start = this.num(this.part('threat').start, 20)
    this.regions().forEach(r => {
      var id = String(r.id)
      var x = v.regions[id]
      if (!x || typeof x !== 'object') x = v.regions[id] = { threat: start }
      x.threat = this.num(x.threat, start)
      x.warden = String(x.warden || '')
      x.patrols = this.num(x.patrols, 0)
      x.calm = this.num(x.calm, 0)
      x.won = this.num(x.won, 0)
      x.kills = this.num(x.kills, 0)
      if (!x.camps || typeof x.camps !== 'object') x.camps = {}
    })
    return v
  },

  save(server, v) {
    server.persistentData.putString(this.KEY, JSON.stringify(v))
  },

  threat(server, id) {
    var x = this.read(server).regions[String(id)]
    return x ? Number(x.threat) : 0
  },

  band(t) {
    var b = this.part('threat').bands || [25, 50, 75]
    var i = 0
    while (i < b.length && Number(t) >= Number(b[i])) i++
    return i
  },

  bandName(t) {
    var n = this.part('threat').band_names || ['Calm', 'Restless', 'Dangerous', 'Overrun']
    return String(n[this.band(t)] || this.band(t))
  },

  clamp(t) {
    return Math.max(0, Math.min(100, Math.round(Number(t))))
  },

  title(id) {
    var r = this.region(id)
    return r ? String(r.title || id) : String(id)
  },

  nationName(server, key) {
    var rec = key ? TtlNations.all(server)[key] : null
    return rec ? String(rec.name) : ''
  },

  // ---- the daily step ------------------------------------------------------------------------------------------------

  eventActive(server, id) {
    try {
      return typeof TtlEvents !== 'undefined' && TtlEvents.isActive(server, id)
    } catch (e) {
      return false
    }
  },

  famineAt(server, market) {
    try {
      if (typeof TtlMarket === 'undefined' || !market) return false
      return TtlMarket.activeEvents(TtlMarket.read(server), String(market)).some(e => e.id === 'famine')
    } catch (e) {
      return false
    }
  },

  // Camps of the region: [{id, full, stock, routed}] from world/enemies.js.
  campsOf(server, id) {
    if (typeof TtlEnemies === 'undefined') return []
    var out = []
    var self = this
    try {
      var st = TtlEnemies.state(server)
      TtlEnemies.camps().forEach(c => {
        if (c.x === undefined || c.z === undefined || self.regionAt(Number(c.x), Number(c.z)) !== String(id)) return
        var s = st[c.id] || {}
        out.push({ id: String(c.id), stock: Number(s.stock || 0), full: Number(s.stock || 0) >= Number(c.count || 0), routed: Number(s.routed || 0) > Date.now() })
      })
    } catch (e) {
      console.warn(`[ttl] mandate: camps unreadable: ${e}`)
    }
    return out
  },

  // Tribes sworn to a nation whose chief stands in the region (GD-T2).
  swornTribes(server, id) {
    if (typeof TtlTribes === 'undefined') return []
    var out = []
    var self = this
    try {
      var all = TtlTribes.read(server)
      TtlTribes.defs().forEach(d => {
        var rec = (all.tribes || {})[String(d.id)] || {}
        var pos = TtlTribes.spot(server, d, all)
        if (rec.sworn && pos && self.regionAt(Number(pos.x), Number(pos.z)) === String(id)) out.push(String(d.id))
      })
    } catch (e) {
      console.warn(`[ttl] mandate: tribes unreadable: ${e}`)
    }
    return out
  },

  // The parts of one region's daily change (and the camp memory updated in place).
  parts(server, id, x, iso) {
    var t = this.part('threat')
    var r = this.region(id)
    var p = { day: this.num(t.per_day, 1), tide: 0, camps: 0, calamity: 0, famine: 0, patrols: 0, kills: 0, cleared: 0, tribes: 0 }
    var per = Math.max(1, this.num(t.guild_kills, 10))
    p.patrols = Number(x.won || 0) * this.num(t.patrol_won, -6)
    p.kills = -Math.floor(Number(x.kills || 0) / per)
    if (iso) return p // the test hook: only the inputs a test drives (the day, patrols, guild kills)
    try {
      if (typeof TtlChronicle !== 'undefined' && TtlChronicle.tide(server) === 'dark') p.tide = this.num(t.dark_tide, 1)
    } catch (e) {
      p.tide = 0
    }
    var self = this
    this.campsOf(server, id).forEach(c => {
      if (c.full && !c.routed) p.camps += self.num(t.camp_full, 1)
      var before = x.camps[c.id]
      if (before !== undefined && Number(before) > 0 && (c.stock <= 0 || c.routed)) p.cleared += self.num(t.camp_cleared, -3)
      x.camps[c.id] = c.routed ? 0 : c.stock
    })
    if (this.eventActive(server, 'calamity_rising') || this.eventActive(server, 'blood_moon')) p.calamity = this.num(t.calamity, 10)
    if (r && this.famineAt(server, r.market)) p.famine = this.num(t.famine, 3)
    p.tribes = this.swornTribes(server, id).length * this.num(t.sworn_tribe, -1)
    return p
  },

  daily(server) {
    var v = this.read(server)
    var self = this
    var day = TtlDay.index(Date.now())
    var per = Math.max(1, this.num(this.part('threat').guild_kills, 10))
    this.regions().forEach(r => {
      var id = String(r.id)
      var x = v.regions[id]
      try {
        var p = self.parts(server, id, x, !!v.isolate)
        var sum = 0
        Object.keys(p).forEach(k => { sum += Number(p[k]) })
        var t0 = x.threat
        x.threat = self.clamp(t0 + sum)
        x.won = 0
        x.kills = Number(x.kills || 0) % per
        x.last = { day: day, parts: p }
        x.calm = self.band(x.threat) === 0 ? Number(x.calm || 0) + 1 : 0
        console.info(`[ttl] mandate: ${id} threat ${t0} -> ${x.threat} (${self.bandName(x.threat)}; ${Object.keys(p).filter(k => p[k]).map(k => `${k} ${p[k] > 0 ? '+' : ''}${p[k]}`).join(', ') || 'no change'})`)
      } catch (e) {
        console.error(`[ttl] mandate: the day of ${id} failed: ${e}`)
      }
    })
    this.save(server, v)
    this.regions().forEach(r => {
      try {
        self.effects(server, String(r.id))
      } catch (e) {
        console.error(`[ttl] mandate: effects of ${r.id} failed: ${e}`)
      }
    })
    this.weekly(server, false)
  },

  // The band's effects for one region (daily, and at once when a threat is set by staff or a test).
  effects(server, id) {
    var v = this.read(server)
    var x = v.regions[String(id)]
    var r = this.region(id)
    if (!x || !r) return ''
    var e = this.part('effects')
    var band = this.band(x.threat)
    if (band >= 3) {
      var ev = String(e.overrun_event || '')
      if (ev && r.market && typeof TtlMarket !== 'undefined' && TtlMarket.eventDef(ev)) {
        var on = TtlMarket.activeEvents(TtlMarket.read(server), String(r.market)).some(a => a.id === ev)
        if (!on) {
          TtlMarket.startEvent(server, ev, String(r.market), 1)
          console.info(`[ttl] mandate: ${id} is Overrun: ${ev} at ${r.market}`)
        }
        if (!x.wave) {
          x.wave = 1
          this.save(server, v)
        }
      }
      var att = this.num(e.tribe_attitude, -1)
      if (att && typeof TtlTribes !== 'undefined') {
        try {
          var all = TtlTribes.read(server)
          var self = this
          var hit = 0
          TtlTribes.defs().forEach(d => {
            var pos = TtlTribes.spot(server, d, all)
            if (!pos || self.regionAt(Number(pos.x), Number(pos.z)) !== String(id)) return
            var rec = TtlTribes.rec(all, String(d.id))
            Object.keys(rec.att || {}).forEach(k => { rec.att[k] = TtlTribes.clampAtt(Number(rec.att[k]) + att) })
            hit++
          })
          if (hit) TtlTribes.save(server, all)
        } catch (err) {
          console.warn(`[ttl] mandate: tribe attitude failed: ${err}`)
        }
      }
      return 'overrun'
    }
    // The region's own wave ends when it is no longer Overrun (unless another Overrun region shares the market).
    if (x.wave && typeof TtlMarket !== 'undefined') {
      x.wave = 0
      this.save(server, v)
      var self2 = this
      var shared = this.regions().some(o => String(o.id) !== String(id) && String(o.market) === String(r.market) && self2.band(v.regions[String(o.id)].threat) >= 3)
      if (!shared && e.overrun_event) {
        TtlMarket.endEvent(server, String(e.overrun_event), String(r.market))
        console.info(`[ttl] mandate: ${id} is no longer Overrun: ${e.overrun_event} at ${r.market} ends`)
      }
    }
    if (band === 0 && r.faction && typeof TtlMarket !== 'undefined') {
      var n = this.num(e.calm_safety, 1)
      if (n) TtlMarket.safety(server, String(r.faction), n)
      return 'calm'
    }
    return ''
  },

  // ---- inputs from other packages ------------------------------------------------------------------------------------

  // A won patrol (the expedition kind below, or a live encounter later): threat down at the next day, the warden's duty.
  patrolWon(server, id, key) {
    var v = this.read(server)
    var x = v.regions[String(id)]
    if (!x) return false
    x.won = Number(x.won || 0) + 1
    var duty = !!key && x.warden === String(key)
    if (duty) x.patrols = Number(x.patrols || 0) + 1
    this.save(server, v)
    console.info(`[ttl] mandate: a patrol won in ${id}${duty ? ` (warden ${this.nationName(server, key)}: ${x.patrols} this week)` : ''}`)
    return duty
  },

  // economy/guild.js +line: guild kills where a soul hunts.
  kills(server, x, z, n) {
    var id = this.regionAt(Math.floor(Number(x)), Math.floor(Number(z)))
    if (!id || !(Number(n) > 0)) return ''
    var v = this.read(server)
    v.regions[id].kills = Number(v.regions[id].kills || 0) + Number(n)
    this.save(server, v)
    return id
  },

  // ---- wardenships ---------------------------------------------------------------------------------------------------

  wardsOf(server, key) {
    var v = this.read(server)
    return Object.keys(v.regions).filter(id => v.regions[id].warden === String(key))
  },

  maxWards(rank) {
    return this.num((this.part('ward').max || {})[String(rank)], 0)
  },

  rankIndex(id) {
    return TtlNations.ranks().map(r => String(r.id)).indexOf(String(id))
  },

  // Is the player at the shrine: within ask_radius of the dryad warden's spot, else of the shrine's anchor (or the test hook)?
  atShrine(server, player) {
    var v = this.read(server)
    if (v.shrine[String(TtlLife.uuid(player))]) return true
    var r = this.num(this.part('ward').ask_radius, 16)
    var pos = null
    try {
      if (typeof TtlOwnSpots !== 'undefined') pos = TtlOwnSpots.npc(server, 'dryad_warden')
    } catch (e) {
      pos = null
    }
    if (!pos && typeof TtlAnchors !== 'undefined' && TtlAnchors.treyni_shrine) pos = { x: TtlAnchors.treyni_shrine.x, z: TtlAnchors.treyni_shrine.z }
    if (!pos || String(player.level.dimension) !== 'minecraft:overworld') return false
    var dx = player.x - Number(pos.x)
    var dz = player.z - Number(pos.z)
    return dx * dx + dz * dz <= r * r
  },

  ask(server, player, id) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: the dryads hear only souls in their second life'
    var nat = TtlNations.requireOwner(server, player)
    var r = this.region(id)
    if (!r) throw `region: no region ${id} (${this.regions().map(x => x.id).join(', ')})`
    var w = this.part('ward')
    if (this.rankIndex(nat.rec.rank) < this.rankIndex(w.min_rank || 'village')) throw `rank: the dryads give wardenships to nations of rank ${w.min_rank || 'village'} or more`
    if (!this.atShrine(server, player)) throw 'shrine: ask the dryad warden at Treyni\'s shrine'
    var v = this.read(server)
    var x = v.regions[String(r.id)]
    if (x.warden === nat.key) throw `held: ${nat.rec.name} already keeps ${this.title(r.id)}`
    if (x.warden) throw `taken: ${this.nationName(server, x.warden) || 'another nation'} keeps ${this.title(r.id)}`
    var held = this.wardsOf(server, nat.key).length
    if (held >= this.maxWards(nat.rec.rank)) throw `max: a ${nat.rec.rank} keeps at most ${this.maxWards(nat.rec.rank)} ward${this.maxWards(nat.rec.rank) === 1 ? '' : 's'}`
    return this.grant(server, nat.key, String(r.id), player.username)
  },

  grant(server, key, id, by) {
    var v = this.read(server)
    var x = v.regions[String(id)]
    if (!x) throw `region: no region ${id}`
    x.warden = String(key)
    x.since = Date.now()
    x.wk = TtlEcon.weekKey()
    x.patrols = 0
    this.save(server, v)
    var name = this.nationName(server, key)
    var line = `${name} keeps ${this.title(id)} for the dryads: ${this.num(this.part('ward').patrols_week, 2)} won patrols a week.`
    console.info(`[ttl] mandate: ${name} granted the ward of ${id} (${by || 'ops'})`)
    try {
      TtlNations.tell(server, key, line)
      if (typeof TtlNews !== 'undefined') TtlNews.post(server, 'world_news', `${name} is named warden of ${this.title(id)}.`)
    } catch (e) {
      console.warn(`[ttl] mandate: announcing the ward failed: ${e}`)
    }
    try {
      TtlNations.value(server, key)
    } catch (e) {
      console.warn(`[ttl] mandate: value refresh failed: ${e}`)
    }
    return x
  },

  release(server, player, id) {
    var nat = TtlNations.requireOwner(server, player)
    var v = this.read(server)
    var x = v.regions[String(id)]
    if (!x || x.warden !== nat.key) throw `none: ${nat.rec.name} keeps no ward of ${id}`
    x.warden = ''
    this.save(server, v)
    console.info(`[ttl] mandate: ${nat.rec.name} gave up the ward of ${id}`)
    return true
  },

  wardTitle(id) {
    return String(this.part('ward').title || 'Warden of {region}').replace('{region}', this.title(id))
  },

  // The weekly duty check: on the first world_day of a new economy week (force: now, the test hook).
  weekly(server, force) {
    var v = this.read(server)
    var wk = TtlEcon.weekKey()
    var w = this.part('ward')
    var need = this.num(w.patrols_week, 2)
    var self = this
    var done = []
    Object.keys(v.regions).forEach(id => {
      var x = v.regions[id]
      if (!x.warden) return
      if (!force && x.wk === wk) return
      var key = x.warden
      if (!TtlNations.all(server)[key]) {
        x.warden = ''
        return
      }
      if (Number(x.patrols || 0) >= need) done.push({ id: id, key: key })
      else {
        x.warden = ''
        done.push({ id: id, key: key, lapsed: true, n: Number(x.patrols || 0) })
      }
      x.patrols = 0
      x.wk = wk
    })
    this.save(server, v)
    done.forEach(d => {
      try {
        if (d.lapsed) self.lapse(server, d.key, d.id, d.n)
        else self.reward(server, d.key, d.id)
      } catch (e) {
        console.error(`[ttl] mandate: the week of ${d.id} failed: ${e}`)
      }
    })
    return done
  },

  reward(server, key, id) {
    var w = this.part('ward')
    var r = this.region(id)
    var name = this.nationName(server, key)
    var rep = this.num(w.rep, 2)
    var self = this
    TtlNations.membersOf(key).map(String).forEach(u => {
      try {
        if (rep && typeof TtlEnvoy !== 'undefined') TtlEnvoy.repTo(server, u, String(w.rep_faction || 'tempest'), rep, `ward of ${id}`)
        var p = TtlSub.online(server, u)
        if (p) {
          p.stages.add('ttl.title.warden')
          var raw = String(p.persistentData.getString('ttl.titles') || '')
          var list = raw ? raw.split(',') : []
          var t = self.wardTitle(id)
          if (list.indexOf(t) < 0) {
            list.push(t)
            p.persistentData.putString('ttl.titles', list.join(','))
          }
        }
      } catch (e) {
        console.warn(`[ttl] mandate: reward for ${u} failed: ${e}`)
      }
    })
    var paid = 0
    var want = TtlEcon.amount(w.stipend || { silver: 30 })
    if (want > 0 && r && r.market && typeof TtlMarket !== 'undefined') {
      paid = TtlMarket.cofferPay(server, String(r.market), want)
      if (paid > 0) {
        var all = TtlNations.all(server)
        all[key].treasury = Number(all[key].treasury || 0) + paid
        TtlNations.save(server, all)
      }
    }
    console.info(`[ttl] mandate: ${name} kept the ward of ${id}: +${rep} ${w.rep_faction || 'tempest'}, stipend ${paid} bronze`)
    try {
      TtlAway.noteNation(server, key, 'threat', { place: this.title(id), what: `the ward was kept: +${rep} ${w.rep_faction || 'tempest'}${paid ? `, a stipend of ${TtlEcon.text(paid)}` : ''}` }, { key: `ward:${id}` })
    } catch (e) {
      console.warn(`[ttl] mandate: ledger line failed: ${e}`)
    }
    return paid
  },

  lapse(server, key, id, n) {
    var name = this.nationName(server, key)
    console.info(`[ttl] mandate: the ward of ${id} lapsed for ${name} (${n} won patrols)`)
    try {
      TtlAway.noteNation(server, key, 'threat', { place: this.title(id), what: `the wardenship lapsed (${n} of ${this.num(this.part('ward').patrols_week, 2)} won patrols)` }, { key: `ward:${id}` })
      TtlNations.value(server, key)
    } catch (e) {
      console.warn(`[ttl] mandate: lapse note failed: ${e}`)
    }
  },

  valueOf(server, key) {
    return this.wardsOf(server, key).length * this.num(this.part('ward').value, 5)
  },

  raidMult(server, x, z) {
    var id = this.regionAt(x, z)
    return id && this.band(this.threat(server, id)) >= 3 ? 2 : 1
  },

  // ---- the shrine ----------------------------------------------------------------------------------------------------

  onClick(player, entity, hand) {
    if (!entity.getTags().contains(this.TAG)) return false
    try {
      if (player.isCrouching() && TtlData.npcs.settings.sneak_bypass === true) return false
    } catch (e) {
      // not a player that can crouch
    }
    if (String(hand) !== 'MAIN_HAND') return true
    var now = Date.now()
    var id = String(player.username)
    if (this.lastClick[id] && now - this.lastClick[id] < 500) return true
    this.lastClick[id] = now
    try {
      this.menu(player.getServer(), player)
    } catch (e) {
      player.tell(Text.red(String(e).replace(/^[a-z0-9]+: /, '')))
    }
    return true
  },

  menu(server, player) {
    var v = this.read(server)
    var nat = null
    try {
      nat = TtlNations.of(server, player)
    } catch (e) {
      nat = null
    }
    var items = [{ slot: 4, item: 'minecraft:oak_sapling', name: 'The dryad warden', color: '#2E8B57',
      lore: ['"The forest is restless. Keep a part of it for us,', 'and the trees will remember your name."', `Duty: ${this.num(this.part('ward').patrols_week, 2)} won patrols a week`] }]
    var slot = 19
    var self = this
    this.regions().forEach(r => {
      var x = v.regions[String(r.id)]
      var lore = [`Threat ${x.threat} (${self.bandName(x.threat)})`, x.warden ? `Warden: ${self.nationName(server, x.warden)}` : 'No warden']
      var it = { slot: slot, item: ['minecraft:lime_dye', 'minecraft:yellow_dye', 'minecraft:orange_dye', 'minecraft:red_dye'][self.band(x.threat)] || 'minecraft:map', name: self.title(r.id), color: '#FFFFFF', lore: lore }
      if (nat && !x.warden) {
        it.command = `ttl mandate ask ${r.id}`
        lore.push('Click: ask for this ward (the owner)')
      }
      items.push(it)
      slot += 2
    })
    server.runCommandSilent(`ttlmenu ${player.username} ${JSON.stringify({ title: 'The Forest Mandate', rows: 4, items: items })}`)
    return 1
  },

  lines(server, player) {
    var v = this.read(server)
    var self = this
    var key = ''
    try {
      var n = player ? TtlNations.of(server, player) : null
      key = n ? n.key : ''
    } catch (e) {
      key = ''
    }
    var out = ['The Forest Mandate (the Jura):']
    this.regions().forEach(r => {
      var x = v.regions[String(r.id)]
      var mine = key && x.warden === key
      out.push(`  ${self.title(r.id)}: threat ${x.threat} (${self.bandName(x.threat)})${x.warden ? ` · warden ${self.nationName(server, x.warden)}${mine ? ` (${x.patrols}/${self.num(self.part('ward').patrols_week, 2)} patrols this week)` : ''}` : ''}${x.calm ? ` · calm ${x.calm} d` : ''}`)
    })
    return out
  }
}

TtlDay.step(30, 'mandate', (server, day) => TtlMandate.daily(server))

// Patrols: expedition jobs of kind `mandate` (expedition.toml, `region`), a fight against the region's band at dispatch.
if (typeof TtlExped !== 'undefined') {
  TtlExped.kind('mandate', {
    fight: true,
    available(server, job, extra) {
      var r = TtlMandate.region(job.region)
      if (!r) return `no region ${job.region}`
      var t = TtlMandate.threat(server, r.id)
      extra.region = String(r.id)
      extra.force = `${String(TtlMandate.part('patrol').force_prefix || 'mandate_t')}${TtlMandate.band(t)}`
      extra.place = TtlMandate.title(r.id)
      if (!job.market) extra.market = String(r.market || '')
      return ''
    },
    finish(server, rec, res) {
      var id = String((rec.extra || {}).region || '')
      if (!id) return
      var duty = TtlMandate.patrolWon(server, id, rec.key)
      if (duty) res.what += ' (a warden\'s patrol)'
    }
  })
}

// SO-M3: "keep your ward Calm" (a ward Calm calm_days running).
if (typeof TtlObjectives !== 'undefined') {
  TtlObjectives.type('ward', {
    check(server, key) {
      var v = TtlMandate.read(server)
      var need = TtlMandate.num(TtlMandate.part('ward').calm_days, 7)
      return TtlMandate.wardsOf(server, key).some(id => Number(v.regions[id].calm || 0) >= need) ? 1 : 0
    }
  })
}
