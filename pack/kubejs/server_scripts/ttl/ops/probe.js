// Wave 0 (GD-V0, world/build/GRAND_DESIGN.md §5.2): the API probe. Each probe asks one question of Tensura, KubeJS or a
// neighbouring mod on the live server and records the answer; a negative answer is a RESULT (it says which fallback of
// §5.2 / ECONOMY_POLITICS_DESIGN §8.4 the later waves must use), not an error. Ops only.
//   /ttl probe setup            a glass-walled platform at x 0, y 150, z -3000 (open sea, far from every build; refused
//                               unless the volume is air), forceloaded; the bot TtlBotProbe (spawn it first) made a
//                               creative Life 2 soul and moved onto it
//   /ttl probe <name>           start the probe, or print its result: "probe <name> running" while it runs, then
//                               "probe <name> ok verdict=<pass|partial|fail|not_run> fallback=<yes|no>" (ok = it ran to a
//                               verdict). A result is reused for 2 minutes, so `@expect` can poll it; `fresh` reruns it
//   /ttl probe <name> fresh     rerun even when a recent result exists
//   /ttl probe show <name>      the stored result as JSON (evidence included)
//   /ttl probe list             every probe and its last verdict
//   /ttl probe cleanup          discard every entity tagged ttl.probe, remove the platform blocks and the forceload
//   /ttl probe magicule         the T10 survey: mean getMaxMagicule() of the 5x5 chunks around every TtlAnchors entry
// Results: <server>/local/ttl-probe/probe_tensura.json and magicule_survey.json (KubeJS JsonIO), copied by hand to
// world/build/receipts/ (`cp <server>/local/ttl-probe/*.json world/build/receipts/`). Test: tests/ingame/probe_tensura.rcon.
// Entities a probe summons carry the tags `ttl.probe`, `ttl.probe.<probe>`, `ttl.probe.<probe>.<key>` and are discarded
// when the probe ends (also on a timeout). Architectury listeners (naming, sleep) are registered when a probe first needs
// them and do nothing unless that script load's probe is listening (KubeJS `global` is read-only in server scripts, so a
// /reload cannot reach the old listener: it stays registered but inert until the restart).
const TtlProbeState = { s: null }
const TtlProbe = {
  BOT: 'TtlBotProbe',
  DIM: 'minecraft:overworld',
  X: 0,
  Y: 150,
  Z: -3000,
  R: 10,
  FILE: 'local/ttl-probe/probe_tensura.json',
  SURVEY: 'local/ttl-probe/magicule_survey.json',
  CACHE_MS: 120000,
  TIMEOUT_TICKS: 2400,

  // src = where the row is specified; q = the question; fb = the fallback when the answer is not a clean yes.
  META: {
    naming: { src: 'GD §5.2', q: 'Does a KubeJS listener on NAMING_EVENT fire, and does interruptFalse veto?', fb: 'Poll enlisting; over-cap names become "unsustained"' },
    owner: { src: 'GD §5.2', q: 'getPermanentOwner, getName, getEP on a named goblin, orc, lizardman, direwolf; a temporary owner is not counted', fb: 'Blocker for GD-B1' },
    stow: { src: 'GD §5.2 + ECONOMY §8.4 #10', q: 'Stow and rouse keep name, owner, EP, EvoState, gear and inventory for the four kinds', fb: 'Kinds that fail are denied' },
    order: { src: 'GD §5.2', q: 'SubordinateHelper.set* from KubeJS; the three OwnerCommand ints', fb: 'NBT fallback' },
    sheet: { src: 'GD §5.2', q: 'getAttributeValue includes main-hand weapon damage for Tensura humanoids and Easy NPCs', fb: "Add the weapon's modifier by hand" },
    downed: { src: 'GD §5.2', q: 'beforeHurt can cancel a killing blow; raw or final damage', fb: 'Use the death event and re-summon from NBT' },
    ride: { src: 'GD §5.2', q: 'A goblin as passenger of a direwolf keeps fighting', fb: 'Stat-only pairs (T3)' },
    sleep: { src: 'GD §5.2', q: 'ENTER_SLEEP_MODE_EVENT and getSleepModeTime', fb: 'Skip the regency line' },
    chunk: { src: 'GD §5.2', q: 'getChunkFrom(...).getMaxMagicule() at 5 anchors', fb: 'T10 uses biome ids instead' },
    dwarf: { src: 'GD §5.2', q: 'A summoned tensura:dwarf with a set profession keeps Home/JobSite and its trades', fb: 'Statue with a menu (T8)' },
    ability: { src: 'GD §5.2', q: 'getAbilityFrom(e) lists thought communication', fb: 'Office-only Link (T5)' },
    bettersubs: { src: 'GD §5.2', q: 'If Better Subordinates (M2) is added: its skill grants touch entities only, never the player registry', fb: 'M2 stays out' },
    guild_jar: { src: 'ECONOMY §8.4 #1', q: 'The TenSura Guild jar boots with our pack', fb: 'EP0 runs the boot test when the jar is added (§9 #2: ask the author, manual download as the fallback); until then no Laplace entity' },
    dwarf_click: { src: 'ECONOMY §8.4 #2', q: "With all dwarf tasks disabled, Tensura dwarves keep their own right-click", fb: 'Rerun in EP0 with the jar and the 47 dwarf_tasks overrides (L5); if the click is lost, L6 --all overrides' },
    spawn_cancel: { src: 'ECONOMY §8.4 #3', q: 'EntityEvents.spawned cancel (for Yuuki)', fb: 'e.entity.discard() one tick later (L3)' },
    statue: { src: 'ECONOMY §8.4 #4', q: "A statue with a dummy owner cannot be named or tamed by Tensura's own menus", fb: 'Laplace as an Easy NPC statue (no Tensura entity)' },
    menu: { src: 'ECONOMY §8.4 #5', q: 'The /ttlmenu lore length and 54 slots are enough', fb: 'Paging (planned)' },
    scroll: { src: 'ECONOMY §8.4 #6', q: "The Iron's scroll component shape", fb: "Shops give scrolls through Iron's own API instead of a component string" },
    trade_event: { src: 'ECONOMY §8.4 #7', q: "NativeEvents.onEvent on Lightman's TradeEvent inner classes", fb: 'Poll trader data (no live P/embargo hooks) until a listener works' },
    place_event: { src: 'ECONOMY §8.4 #8', q: 'Effortless Building placements fire BlockEvent.EntityPlaceEvent', fb: 'No building helper ships until the check passes (§9 #4: Effortless, or Building Wands with the same check)' },
    road_profile: { src: 'ECONOMY §8.4 #9', q: 'The online road profile is fast enough under BUDGET_MS 25 per tick on 1,200 blocks', fb: 'Split the quote over ticks (works-style), chunks loaded first' },
    box_scan: { src: 'ECONOMY §8.4 #11', q: 'A box scan for "register your own building" (32x32x24) fits the per-tick budget when split over ticks', fb: 'Smaller boxes or a longer scan' },
    magicule: { src: 'GD §4 T10', q: 'Survey of every anchor: bands Thin/Normal/Rich/Saturated from the quartiles', fb: 'T10 uses biome ids instead' }
  },

  st() {
    if (!TtlProbeState.s) TtlProbeState.s = {}
    var s = TtlProbeState.s
    var defs = { runs: {}, results: null, listeners: {}, listen: {}, hurt: [], armHurt: false, armSpawn: false, spawnCancelled: 0, trade: { reg: {}, fired: 0 } }
    Object.keys(defs).forEach(k => {
      if (s[k] === undefined) s[k] = defs[k]
    })
    if (!s.results) s.results = this.load()
    return s
  },

  load() {
    try {
      var raw = JsonIO.readString(this.FILE)
      var o = raw ? JSON.parse(String(raw)) : null
      return o && o.probes ? o.probes : {}
    } catch (e) {
      return {}
    }
  },

  write(path, obj) {
    try {
      JsonIO.write(path, JsonIO.parseRaw(JSON.stringify(obj, null, 1)))
      return ''
    } catch (e) {
      return String(e)
    }
  },

  save(server) {
    var s = this.st()
    var out = {
      what: 'Wave 0 API probe (GD-V0): one entry per probe of GRAND_DESIGN §5.2 and ECONOMY_POLITICS_DESIGN §8.4 #1-#11',
      server: 'local test server, Tensura 2.0.1.5, KubeJS 2101.7.2 / Rhino 2101.2.7',
      written: new Date().toISOString(),
      verdicts: 'pass = yes; partial = yes with a stated limit; fail = no, the fallback applies; not_run = the mod is not in the pack, the fallback applies until it is',
      probes: s.results
    }
    var err = this.write(this.FILE, out)
    if (err) console.warn(`[ttl] probe: results not written to ${this.FILE}: ${err}`)
  },

  // ---- helpers ------------------------------------------------------------------------------------------------------

  cls(name) {
    try {
      return Java.loadClass(name)
    } catch (e) {
      return null
    }
  },

  loaded(id) {
    try {
      return !!Platform.isLoaded(id)
    } catch (e) {
      try {
        return !!Java.loadClass('net.neoforged.fml.ModList').get().isLoaded(id)
      } catch (e2) {
        return false
      }
    }
  },

  storages() {
    return this.cls('io.github.manasmods.tensura.storage.TensuraStorages')
  },

  ex(e) {
    var api = this.storages()
    return api ? api.getExistenceFrom(e) : null
  },

  uid(p) {
    return TtlLife.uuid(p)
  },

  str(v) {
    return v === null || v === undefined ? '' : String(v)
  },

  num(v) {
    var n = Number(v)
    return isFinite(n) ? Math.round(n * 1000) / 1000 : null
  },

  bot(server) {
    return server.getPlayerList().getPlayerByName(this.BOT)
  },

  level(server) {
    return server.getLevel(this.DIM)
  },

  areaEntities(server) {
    var level = this.level(server)
    var out = []
    var AABB = this.cls('net.minecraft.world.phys.AABB')
    var r = this.R + 24
    var list = AABB ? level.getEntitiesWithin(new AABB(this.X - r, this.Y - 40, this.Z - r, this.X + r, this.Y + 40, this.Z + r)) : level.getEntities()
    list.forEach(e => out.push(e))
    return out
  },

  tagged(server, tag) {
    var found = null
    this.areaEntities(server).forEach(e => {
      if (!found && e.getTags().contains(tag)) found = e
    })
    return found
  },

  nbtOf(e) {
    return e.getNbt()
  },

  // The entity's NBT without its place in the world (necro/legion.js sleepNbt): what a rouse summons again.
  sleepNbt(e) {
    var tag = e.getNbt()
    ;['UUID', 'Pos', 'Motion', 'Rotation', 'FallDistance', 'Fire', 'OnGround', 'Air', 'PortalCooldown', 'Brain', 'leash', 'Leash', 'Passengers', 'HurtTime', 'DeathTime', 'HurtByTimestamp', 'AngryAt', 'AngerTime', 'WanderPosX', 'WanderPosY', 'WanderPosZ'].forEach(k => {
      try {
        tag.remove(k)
      } catch (err) {
        // missing keys are fine
      }
    })
    return String(tag)
  },

  keysOf(tag) {
    var out = []
    try {
      tag.getAllKeys().forEach(k => out.push(String(k)))
    } catch (e) {
      // none
    }
    return out.sort()
  },

  attack(e) {
    var A = this.cls('net.minecraft.world.entity.ai.attributes.Attributes')
    try {
      return this.num(e.getAttributeValue(A.ATTACK_DAMAGE))
    } catch (err) {
      return 'no attribute: ' + String(err).substring(0, 120)
    }
  },

  // Architectury listener (NAMING_EVENT, ENTER_SLEEP_MODE_EVENT) from Rhino. Strategies in order: register the script
  // function itself (Rhino may adapt it to the event's interface), construct the interface from the function, construct
  // it from {method: fn}. Returns {ok, strategy, tries: [..]}; ok means register() accepted it, not that it fires.
  register(evtName, iface, method, handler, skip) {
    var s = this.st()
    var have = s.listeners[evtName]
    if (have && have.ok && !skip) return have
    var TEE = this.cls('io.github.manasmods.tensura.event.TensuraEntityEvents')
    var I = this.cls(`io.github.manasmods.tensura.event.TensuraEntityEvents$${iface}`)
    var res = { ok: false, strategy: '', tries: (have && have.tries) || [] }
    if (!TEE || !I) {
      res.tries.push('classes not reachable')
      s.listeners[evtName] = res
      return res
    }
    var evt = TEE[evtName]
    var ways = [
      ['register(fn)', () => handler],
      ['new Iface(fn)', () => new I(handler)],
      ['new Iface({' + method + ': fn})', () => { var o = {}; o[method] = handler; return new I(o) }]
    ]
    for (var i = 0; i < ways.length; i++) {
      if (skip && skip.indexOf(ways[i][0]) >= 0) continue
      try {
        var obj = ways[i][1]()
        evt.register(obj)
        res.ok = true
        res.strategy = ways[i][0]
        res.obj = obj
        res.tries.push(ways[i][0] + ': registered')
        break
      } catch (e) {
        res.tries.push(ways[i][0] + ': ' + String(e).substring(0, 160))
      }
    }
    s.listeners[evtName] = res
    return res
  },

  unregister(evtName) {
    var s = this.st()
    var have = s.listeners[evtName]
    if (!have || !have.ok) return 'none'
    try {
      var evt = this.cls('io.github.manasmods.tensura.event.TensuraEntityEvents')[evtName]
      evt.unregister(have.obj)
      var still = !!evt.isRegistered(have.obj)
      have.ok = false
      return still ? 'unregister() left it registered (an adapter proxy per call); it stays inert' : 'unregistered'
    } catch (e) {
      have.ok = false
      return 'unregister threw: ' + String(e).substring(0, 120)
    }
  },

  // Close the bot's open menu. Rhino does not find ServerPlayer.closeContainer() by that name here, so try the
  // alternatives and say which one worked.
  closeMenu(p) {
    var ways = [['closeContainer', () => p.closeContainer()], ['doCloseContainer', () => p.doCloseContainer()], ['closeMenu', () => p.closeMenu()], ['containerMenu = inventoryMenu', () => { p.containerMenu = p.inventoryMenu }]]
    for (var i = 0; i < ways.length; i++) {
      try {
        ways[i][1]()
        if (String(p.containerMenu) === String(p.inventoryMenu)) return ways[i][0]
      } catch (e) {
        // next way
      }
    }
    return 'none: ' + String(p.containerMenu)
  },

  // ---- the run engine -----------------------------------------------------------------------------------------------

  ctx(server, name) {
    var self = this
    var ctx = {
      server: server,
      name: name,
      ev: {},
      over: false,
      n: 0,
      after(ticks, fn) {
        server.scheduleInTicks(ticks, () => {
          if (ctx.over) return
          try {
            fn()
          } catch (e) {
            ctx.error(e)
          }
        })
      },
      // Poll fn every `every` ticks until it returns true or `max` ticks passed, then call then().
      poll(every, max, fn, then) {
        var waited = 0
        var step = () => {
          var done = false
          try {
            done = !!fn()
          } catch (e) {
            ctx.error(e)
            return
          }
          waited += every
          if (done || waited >= max) then(done)
          else ctx.after(every, step)
        }
        ctx.after(every, step)
      },
      sel(k) {
        return `@e[tag=ttl.probe.${name}.${k},limit=1]`
      },
      tags(k) {
        return `"ttl.probe","ttl.probe.${name}","ttl.probe.${name}.${k}"`
      },
      cmd(c) {
        return TtlCmd.attempt(server, c)
      },
      // Summon <type> on the platform at (dx, dz) from its centre; returns the entity or throws.
      summon(k, type, dx, dz, nbt) {
        var extra = nbt ? ',' + nbt : ''
        var r = TtlCmd.attempt(server, `execute in ${self.DIM} run summon ${type} ${self.X + dx + 0.5} ${self.Y} ${self.Z + dz + 0.5} {Tags:[${ctx.tags(k)}],PersistenceRequired:1b${extra}}`)
        var e = self.tagged(server, `ttl.probe.${name}.${k}`)
        if (!e) throw `summon ${type} (${k}) gave no entity: ${r.error || 'result ' + r.result}`
        return e
      },
      ent(k) {
        return self.tagged(server, `ttl.probe.${name}.${k}`)
      },
      own(k, tname) {
        if (tname) ctx.cmd(`tensura edit owner ${ctx.sel(k)} name set ${tname}`)
        return ctx.cmd(`tensura edit owner ${ctx.sel(k)} permanent set ${self.BOT}`)
      },
      done(verdict, note) {
        if (ctx.over) return
        ctx.over = true
        self.finish(server, name, verdict, ctx.ev, note || '')
      },
      error(e) {
        if (ctx.over) return
        ctx.over = true
        ctx.ev.exception = String(e).substring(0, 300)
        self.finish(server, name, 'error', ctx.ev, 'the probe itself broke: a bug in probe.js, not an answer')
      }
    }
    return ctx
  },

  start(server, name, fresh) {
    var s = this.st()
    var run = s.runs[name]
    if (run && run.state === 'running') return
    var res = s.results[name]
    if (!fresh && res && res.at && Date.now() - res.at < this.CACHE_MS) return
    var fn = this.probes[name]
    var ctx = this.ctx(server, name)
    s.runs[name] = { state: 'running', started: Date.now() }
    console.info(`[ttl] probe ${name}: started`)
    server.scheduleInTicks(this.TIMEOUT_TICKS, () => {
      if (!ctx.over) {
        ctx.over = true
        this.finish(server, name, 'error', ctx.ev, `timed out after ${this.TIMEOUT_TICKS} ticks`)
      }
    })
    try {
      fn.call(this, ctx)
    } catch (e) {
      ctx.error(e)
    }
  },

  finish(server, name, verdict, ev, note) {
    var s = this.st()
    var meta = this.META[name] || {}
    var removed = this.discardProbe(server, name)
    s.runs[name] = { state: 'done' }
    s.results[name] = {
      verdict: verdict,
      at: Date.now(),
      when: new Date().toISOString(),
      source: meta.src || '',
      question: meta.q || '',
      fallback_applies: verdict !== 'pass' && verdict !== 'error',
      fallback: verdict === 'pass' ? null : (meta.fb || null),
      note: note,
      evidence: ev,
      test_entities_removed: removed
    }
    this.save(server)
    var word = { pass: 'pass', partial: 'partial (see note)', fail: 'negative, fallback applies', not_run: 'not run, fallback applies' }[verdict]
    if (verdict === 'error') console.warn(`[ttl] probe ${name}: did not reach a verdict (${String(ev.exception || note).substring(0, 160)})`)
    else console.info(`[ttl] probe ${name}: ${word}`)
  },

  discardProbe(server, name) {
    var n = 0
    var tag = `ttl.probe.${name}`
    this.areaEntities(server).forEach(e => {
      if (e.getTags().contains(tag)) {
        try {
          if (e.isPassenger()) e.stopRiding()
        } catch (err) {
          // not riding
        }
        e.discard()
        n++
      }
    })
    return n
  },

  report(src, name) {
    var s = this.st()
    var run = s.runs[name]
    if (run && run.state === 'running') {
      src.sendSystemMessage(Text.yellow(`probe ${name} running`))
      return 1
    }
    var r = s.results[name]
    if (!r) {
      src.sendSystemMessage(Text.red(`ttl: probe ${name} has no result yet`))
      return 0
    }
    if (r.verdict === 'error') {
      src.sendSystemMessage(Text.red(`ttl: probe ${name} broke: ${String((r.evidence && r.evidence.exception) || r.note).substring(0, 200)}`))
      return 0
    }
    var col = r.verdict === 'pass' ? Text.green : Text.gold
    src.sendSystemMessage(col(`probe ${name} ok verdict=${r.verdict} fallback=${r.fallback_applies ? 'yes' : 'no'}`))
    return 1
  },

  // ---- setup / cleanup ----------------------------------------------------------------------------------------------

  box() {
    return { x0: this.X - this.R - 1, x1: this.X + this.R + 1, y0: this.Y - 1, y1: this.Y + 4, z0: this.Z - this.R - 1, z1: this.Z + this.R + 1 }
  },

  setup(server) {
    var b = this.box()
    var level = this.level(server)
    TtlCmd.run(server, `execute in ${this.DIM} run forceload add ${b.x0} ${b.z0} ${b.x1} ${b.z1}`)
    var floor = String(level.getBlock(this.X, b.y0, this.Z).id)
    var ours = floor === 'minecraft:smooth_stone'
    if (!ours) {
      var bad = 0
      for (var x = b.x0; x <= b.x1; x++) for (var y = b.y0; y <= b.y1; y++) for (var z = b.z0; z <= b.z1; z++) {
        if (String(level.getBlock(x, y, z).id) !== 'minecraft:air') bad++
      }
      if (bad > 0) throw `the test volume ${b.x0} ${b.y0} ${b.z0} .. ${b.x1} ${b.y1} ${b.z1} is not empty (${bad} non-air blocks): refused`
      TtlCmd.run(server, `execute in ${this.DIM} run fill ${b.x0} ${b.y0} ${b.z0} ${b.x1} ${b.y0} ${b.z1} minecraft:smooth_stone`)
      TtlCmd.run(server, `execute in ${this.DIM} run fill ${b.x0} ${b.y0 + 1} ${b.z0} ${b.x1} ${b.y0 + 3} ${b.z1} minecraft:glass hollow`)
      TtlCmd.run(server, `execute in ${this.DIM} run fill ${b.x0 + 1} ${b.y0 + 1} ${b.z0 + 1} ${b.x1 - 1} ${b.y0 + 3} ${b.z1 - 1} minecraft:air`)
    }
    this.step = 'entities'
    var others = 0
    this.areaEntities(server).forEach(e => {
      if (!e.isPlayer() && !e.getTags().contains('ttl.probe')) others++
    })
    this.step = 'bot'
    var p = this.bot(server)
    if (!p) throw `${this.BOT} is not online (ttlbot spawn ${this.BOT} first)`
    this.step = 'stages'
    ;['ttl.life1', 'ttl.corridor'].forEach(st => p.stages.remove(st))
    p.stages.add('ttl.life2')
    this.step = 'gamemode'
    TtlCmd.run(server, `gamemode creative ${this.BOT}`)
    this.step = 'tp'
    TtlCmd.run(server, `execute in ${this.DIM} run tp ${this.BOT} ${this.X + 0.5} ${this.Y} ${this.Z - this.R + 1.5}`)
    return { platform: ours ? 'already placed' : 'placed', foreign_entities: others }
  },

  cleanup(server) {
    var b = this.box()
    var n = 0
    Object.keys(this.META).forEach(k => {
      n += this.discardProbe(server, k)
    })
    this.areaEntities(server).forEach(e => {
      if (e.getTags().contains('ttl.probe')) {
        e.discard()
        n++
      }
    })
    // Drops and orbs inside the platform box only (open sea at y 150: nothing else can be there).
    TtlCmd.run(server, `execute in ${this.DIM} run kill @e[type=minecraft:item,x=${b.x0},y=${b.y0},z=${b.z0},dx=${b.x1 - b.x0},dy=6,dz=${b.z1 - b.z0}]`)
    TtlCmd.run(server, `execute in ${this.DIM} run kill @e[type=minecraft:experience_orb,x=${b.x0},y=${b.y0},z=${b.z0},dx=${b.x1 - b.x0},dy=6,dz=${b.z1 - b.z0}]`)
    TtlCmd.run(server, `execute in ${this.DIM} run fill ${b.x0} ${b.y0} ${b.z0} ${b.x1} ${b.y1} ${b.z1} minecraft:air replace minecraft:glass`)
    TtlCmd.run(server, `execute in ${this.DIM} run fill ${b.x0} ${b.y0} ${b.z0} ${b.x1} ${b.y1} ${b.z1} minecraft:air replace minecraft:smooth_stone`)
    var left = 0
    var level = this.level(server)
    for (var x = b.x0; x <= b.x1; x++) for (var y = b.y0; y <= b.y1; y++) for (var z = b.z0; z <= b.z1; z++) {
      if (String(level.getBlock(x, y, z).id) !== 'minecraft:air') left++
    }
    TtlCmd.run(server, `execute in ${this.DIM} run forceload remove ${b.x0} ${b.z0} ${b.x1} ${b.z1}`)
    return { removed: n, blocks_left: left }
  },

  // ---- the probes ---------------------------------------------------------------------------------------------------

  probes: {
    naming(ctx) {
      var self = TtlProbe
      var s = self.st()
      var RNP = self.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket')
      var NT = self.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket$NamingType')
      var ER = self.cls('dev.architectury.event.EventResult')
      var bot = self.bot(ctx.server)
      if (!RNP || !NT || !ER || !bot) throw 'naming classes or the bot missing'
      s.listen.naming = { on: true, veto: false, calls: [] }
      var handler = (sub, owner, ep, cost, type, nm) => {
        var L = TtlProbeState.s && TtlProbeState.s.listen.naming
        if (!L || !L.on) return ER.pass()
        var row = { name: '' }
        try {
          row = { name: String(nm.get()), type: String(type.get()), ep_gain: Number(ep.get()), cost: Number(cost.get()), owner: owner ? String(owner.getGameProfile().getName()) : null, veto: !!L.veto }
        } catch (e) {
          row.read = String(e).substring(0, 100)
        }
        L.calls.push(row)
        return L.veto ? ER.interruptFalse() : ER.pass()
      }
      var nameIt = (e, who, nm) => {
        try {
          RNP.name(e, who, NT.LOW, nm)
          return 'returned'
        } catch (err) {
          return 'threw: ' + String(err).substring(0, 160)
        }
      }
      var tname = e => self.str(self.ex(e).getName())
      var tried = []
      var working = ''
      var skip = []
      for (var i = 0; i < 3 && !working; i++) {
        var reg = self.register('NAMING_EVENT', 'NamingEvent', 'name', handler, i === 0 ? null : skip)
        if (!reg.ok) break
        var before = s.listen.naming.calls.length
        var g = ctx.summon('a' + i, 'tensura:goblin', -4 + i * 2, -4)
        var call = nameIt(g, bot, 'ProbeAlpha' + i)
        var got = tname(g)
        var fired = s.listen.naming.calls.length > before
        tried.push({ strategy: reg.strategy, call: call, name_after: got, listener_fired: fired })
        if (fired) working = reg.strategy
        else {
          skip.push(reg.strategy)
          tried[tried.length - 1].unregister = self.unregister('NAMING_EVENT')
        }
      }
      ctx.ev.registration = (s.listeners.NAMING_EVENT || {}).tries || []
      ctx.ev.attempts = tried
      if (!working) {
        // Was the naming itself refused (so nothing could fire)? Name once with no listener path in question.
        var gc = ctx.summon('ctl', 'tensura:goblin', 4, -4)
        ctx.ev.control_naming = { call: nameIt(gc, bot, 'ProbeControl'), name_after: tname(gc) }
        s.listen.naming.on = false
        return ctx.done('fail', 'no strategy made the listener fire; naming itself ' + (ctx.ev.control_naming.name_after ? 'works' : 'was refused too'))
      }
      s.listen.naming.veto = true
      var gb = ctx.summon('veto', 'tensura:goblin', 4, -4)
      var before2 = s.listen.naming.calls.length
      var callB = nameIt(gb, bot, 'ProbeBeta')
      var nameB = tname(gb)
      ctx.ev.veto = { call: callB, listener_fired: s.listen.naming.calls.length > before2, name_after: nameB, permanent_owner_after: self.str(self.ex(gb).getPermanentOwner()) }
      ctx.ev.calls = s.listen.naming.calls
      ctx.ev.working_strategy = working
      s.listen.naming = { on: false, veto: false, calls: [] }
      ctx.ev.listener_left = 'stays registered for this script load (a reload cannot reach it), inert while no probe listens'
      var vetoed = ctx.ev.veto.listener_fired && !nameB
      ctx.done(vetoed ? 'pass' : 'partial', vetoed ? '' : 'the listener fires but interruptFalse did not stop the naming')
    },

    owner(ctx) {
      var self = TtlProbe
      var bot = self.bot(ctx.server)
      var want = self.uid(bot)
      var kinds = ['goblin', 'orc', 'lizardman', 'direwolf']
      var rows = {}
      kinds.forEach((k, i) => {
        ctx.summon(k, `tensura:${k}`, -6 + i * 4, 0)
      })
      ctx.summon('temp', 'tensura:goblin', 0, 5)
      ctx.after(5, () => {
        var ok = true
        kinds.forEach(k => {
          var nm = 'Probe' + k.charAt(0).toUpperCase() + k.substring(1)
          var r = ctx.own(k, nm)
          var e = ctx.ent(k)
          var x = self.ex(e)
          var row = { permanent_set: r.result > 0 ? 'ok' : r.error, name: self.str(x.getName()), owner: self.str(x.getPermanentOwner()), owner_is_bot: self.str(x.getPermanentOwner()) === want, ep: self.num(x.getEP()), magicule: self.num(x.getMagicule()), aura: self.num(x.getAura()) }
          row.ok = row.name === nm && row.owner_is_bot && row.ep > 0
          if (!row.ok) ok = false
          rows[k] = row
        })
        var rt = ctx.cmd(`tensura edit owner ${ctx.sel('temp')} temporary set ${self.BOT}`)
        var t = ctx.ent('temp')
        var xt = self.ex(t)
        var helperOwner = ''
        try {
          helperOwner = self.str(self.cls('io.github.manasmods.tensura.util.SubordinateHelper').getSubordinateOwnerUUID(t))
        } catch (e) {
          helperOwner = 'threw: ' + String(e).substring(0, 100)
        }
        rows.temporary = { temporary_set: rt.result > 0 ? 'ok' : rt.error, permanent: self.str(xt.getPermanentOwner()), temporary: self.str(xt.getTemporaryOwner()), subordinate_helper_owner: helperOwner }
        var tempOk = !rows.temporary.permanent && rows.temporary.temporary === want
        rows.temporary.ok = tempOk
        ctx.ev.bot_uuid = want
        ctx.ev.kinds = rows
        ctx.done(ok && tempOk ? 'pass' : 'fail', tempOk ? '' : 'a temporary owner could not be told apart from a permanent one')
      })
    },

    stow(ctx) {
      var self = TtlProbe
      var bot = self.bot(ctx.server)
      var want = self.uid(bot)
      var ES = self.cls('net.minecraft.world.entity.EquipmentSlot')
      var kinds = ['goblin', 'orc', 'lizardman', 'direwolf']
      // `fake`: a control goblin geared with `item replace` only (Tensura humanoids keep such gear as "fake" slots).
      var all = kinds.concat(['fake'])
      var typeOf = k => (k === 'fake' ? 'tensura:goblin' : `tensura:${k}`)
      var snap = (e) => {
        var x = self.ex(e)
        var t = e.getNbt()
        return {
          name: self.str(x.getName()),
          owner: self.str(x.getPermanentOwner()),
          ep: self.num(x.getEP()),
          evo: t.contains('EvoState') ? String(t.get('EvoState')) : '(none)',
          mainhand: String(e.getMainHandItem().id),
          chest: String(e.getItemBySlot(ES.CHEST).id),
          items: t.contains('Items') ? String(t.get('Items')).substring(0, 400) : '(no Items key)',
          max_health: self.num(e.getMaxHealth()),
          keys: self.keysOf(t)
        }
      }
      // Gear the way a player's inventory screen does: a Tensura humanoid's own container (Items), then
      // updateContainerEquipment(); a mount (no such container) through `item replace`.
      var gear = (k) => {
        var e = ctx.ent(k)
        var inv = null
        try {
          inv = k === 'fake' || !e.getSlotId ? null : e.inventory
        } catch (err) {
          inv = null
        }
        if (inv) {
          inv.setItem(e.getSlotId(ES.MAINHAND), Item.of('minecraft:iron_sword'))
          inv.setItem(e.getSlotId(ES.CHEST), Item.of('minecraft:iron_chestplate'))
          e.updateContainerEquipment()
          return 'humanoid container (Items) + updateContainerEquipment'
        }
        ctx.cmd(`item replace entity ${ctx.sel(k)} weapon.mainhand with minecraft:iron_sword`)
        ctx.cmd(`item replace entity ${ctx.sel(k)} armor.chest with minecraft:iron_chestplate`)
        return 'item replace'
      }
      all.forEach((k, i) => ctx.summon(k, typeOf(k), -8 + i * 4, 0))
      ctx.after(5, () => {
        ctx.ev.gear_method = {}
        all.forEach(k => {
          ctx.own(k, 'Stow' + k.charAt(0).toUpperCase() + k.substring(1))
          ctx.ev.gear_method[k] = gear(k)
        })
        ctx.after(4, () => {
          var before = {}
          var nbt = {}
          all.forEach(k => {
            var e = ctx.ent(k)
            before[k] = snap(e)
            nbt[k] = self.sleepNbt(e)
            e.discard()
          })
          ctx.after(2, () => {
            all.forEach((k, i) => {
              ctx.cmd(`execute in ${self.DIM} run summon ${typeOf(k)} ${self.X - 8 + i * 4 + 0.5} ${self.Y} ${self.Z + 4.5} ${nbt[k]}`)
            })
            ctx.after(6, () => {
              var res = {}
              var good = []
              all.forEach(k => {
                var e = ctx.ent(k)
                if (!e) {
                  res[k] = { ok: false, why: 'no entity after the rouse summon' }
                  return
                }
                var a = before[k]
                var b = snap(e)
                var row = {
                  name: [a.name, b.name], owner_is_bot: [a.owner === want, b.owner === want], ep: [a.ep, b.ep], evo: [a.evo, b.evo],
                  mainhand: [a.mainhand, b.mainhand], chest: [a.chest, b.chest], max_health: [a.max_health, b.max_health],
                  items_before: a.items, nbt_keys_lost: a.keys.filter(x => b.keys.indexOf(x) < 0)
                }
                row.identity_kept = a.name !== '' && a.name === b.name && a.owner === b.owner && a.owner === want && Math.abs(a.ep - b.ep) <= Math.max(1, a.ep * 0.01) && a.evo === b.evo
                row.gear_kept = a.mainhand === 'minecraft:iron_sword' && a.mainhand === b.mainhand && a.chest === b.chest && a.items === b.items
                row.ok = row.identity_kept && row.gear_kept
                if (row.ok && k !== 'fake') good.push(k)
                res[k] = row
              })
              ctx.ev.kinds = res
              ctx.ev.kept = good
              ctx.ev.fake_gear_control = res.fake ? { gear_kept: res.fake.gear_kept, mainhand_after: res.fake.mainhand[1] } : null
              ctx.ev.method = 'necro/legion.js sleepNbt (UUID, Pos, Brain, ... removed), discard, summon <type> with that NBT'
              var idAll = kinds.every(k => res[k] && res[k].identity_kept)
              ctx.done(good.length === kinds.length ? 'pass' : (idAll || good.length > 0 ? 'partial' : 'fail'),
                (good.length === kinds.length ? '' : 'not kept: ' + kinds.filter(k => good.indexOf(k) < 0).join(', ') + '. ') +
                (res.fake && !res.fake.gear_kept ? 'Gear set with `item replace` on a Tensura humanoid is a "fake" slot and does not survive the NBT round trip; gear in its own container (Items, what the inventory screen fills) does.' : ''))
            })
          })
        })
      })
    },

    order(ctx) {
      var self = TtlProbe
      var SH = self.cls('io.github.manasmods.tensura.util.SubordinateHelper')
      if (!SH) throw 'SubordinateHelper not reachable'
      ctx.summon('g', 'tensura:goblin', 0, 0)
      ctx.after(3, () => {
        ctx.own('g', 'ProbeOrders')
        var g = ctx.ent('g')
        var read = () => {
          var t = g.getNbt()
          return {
            OwnerCommand: t.contains('OwnerCommand') ? Number(t.getInt('OwnerCommand')) : null,
            Behaviour: t.contains('Behaviour') ? Number(t.getInt('Behaviour')) : null,
            Sitting: t.contains('Sitting') ? !!t.getBoolean('Sitting') : null,
            orderedToStay: !!SH.isOrderedToStay(g)
          }
        }
        var out = { start: read() }
        var calls = ['setStay', 'setFollow', 'setWander', 'setNeutral', 'setPassive', 'setAggressive', 'setProtect']
        var errs = 0
        calls.forEach(c => {
          try {
            SH[c](g)
            out[c] = read()
          } catch (e) {
            out[c] = 'threw: ' + String(e).substring(0, 120)
            errs++
          }
        })
        var key = r => (typeof r === 'object' ? `${r.OwnerCommand}/${r.orderedToStay}` : 'x')
        var cmds = [key(out.setStay), key(out.setFollow), key(out.setWander)]
        var beh = ['setNeutral', 'setPassive', 'setAggressive', 'setProtect'].map(c => (typeof out[c] === 'object' ? out[c].Behaviour : null))
        var distinct = arr => arr.every(v => v !== null && v !== 'x') && arr.filter((v, i) => arr.indexOf(v) === i).length === arr.length
        var ints = [out.setStay, out.setFollow, out.setWander].map(r => (typeof r === 'object' ? r.OwnerCommand : null))
        ctx.ev.values = out
        ctx.ev.order_state = { stay: cmds[0], follow: cmds[1], wander: cmds[2], format: 'OwnerCommand/isOrderedToSit' }
        ctx.ev.behaviour_ints = { neutral: beh[0], passive: beh[1], aggressive: beh[2], protect: beh[3] }
        ctx.ev.three_owner_command_ints = distinct(ints)
        var ok = errs === 0 && distinct(cmds) && distinct(beh)
        ctx.done(ok ? 'pass' : (errs === 0 ? 'partial' : 'fail'), ok && !distinct(ints) ? 'the helpers work from KubeJS; the three orders are not three OwnerCommand ints: OwnerCommand is 0 follow / 1 wander, stay is the sit flag (ISubordinate.isOrderedToSit, SubordinateHelper.isOrderedToStay)' : (ok ? '' : 'orders not distinguishable'))
      })
    },

    sheet(ctx) {
      var self = TtlProbe
      var types = [['goblin', 'tensura:goblin'], ['orc', 'tensura:orc'], ['npc', 'easy_npc:humanoid']]
      var have = []
      types.forEach((t, i) => {
        try {
          ctx.summon(t[0], t[1], -4 + i * 4, 0)
          have.push(t)
        } catch (e) {
          ctx.ev['summon_' + t[0]] = String(e).substring(0, 160)
        }
      })
      ctx.after(3, () => {
        var before = {}
        have.forEach(t => {
          before[t[0]] = self.attack(ctx.ent(t[0]))
          ctx.cmd(`item replace entity ${ctx.sel(t[0])} weapon.mainhand with minecraft:iron_sword`)
        })
        ctx.after(4, () => {
          var rows = {}
          var tensuraOk = true
          var npcOk = false
          have.forEach(t => {
            var e = ctx.ent(t[0])
            var after = self.attack(e)
            var d = typeof before[t[0]] === 'number' && typeof after === 'number' ? self.num(after - before[t[0]]) : null
            rows[t[0]] = { type: t[1], before: before[t[0]], after: after, delta: d, held: String(e.getMainHandItem().id), sword_counted: d !== null && Math.abs(d - 5) < 0.01 }
            if (t[0] === 'npc') npcOk = rows.npc.sword_counted
            else if (!rows[t[0]].sword_counted) tensuraOk = false
          })
          ctx.ev.attack_damage = rows
          ctx.ev.expected_delta = 5
          ctx.done(tensuraOk && npcOk ? 'pass' : (tensuraOk || npcOk ? 'partial' : 'fail'), tensuraOk && npcOk ? '' : 'add the weapon modifier by hand for: ' + Object.keys(rows).filter(k => !rows[k].sword_counted).join(', '))
        })
      })
    },

    downed(ctx) {
      var self = TtlProbe
      var s = self.st()
      ctx.summon('g', 'tensura:goblin', 0, 0)
      ctx.after(2, () => {
        ctx.cmd(`item replace entity ${ctx.sel('g')} armor.chest with minecraft:iron_chestplate`)
        ctx.cmd(`item replace entity ${ctx.sel('g')} armor.head with minecraft:iron_helmet`)
      })
      ctx.after(6, () => {
        var g = ctx.ent('g')
        s.hurt = []
        s.armHurt = true
        var h0 = self.num(g.getHealth())
        ctx.ev.max_health = self.num(g.getMaxHealth())
        ctx.ev.armour = self.num(g.getArmorValue())
        ctx.cmd(`damage ${ctx.sel('g')} 4 minecraft:mob_attack`)
        ctx.after(2, () => {
          var h1 = self.num(g.getHealth())
          var first = s.hurt.filter(r => r.probe === 'downed')[0] || null
          ctx.ev.blow_4 = { health_before: h0, health_after: h1, event_damage: first ? first.dmg : null }
          var applied = h0 - h1
          ctx.ev.damage_seen = !first ? 'event not seen' : (applied > 4 - 0.01 ? 'armour did not reduce this blow: undecided' : (Math.abs(first.dmg - applied) < 0.05 ? 'final (after armour)' : (Math.abs(first.dmg - 4) < 0.01 ? 'raw (before armour)' : 'neither: ' + first.dmg)))
          s.hurt = []
          ctx.cmd(`damage ${ctx.sel('g')} 1000 minecraft:mob_attack`)
          ctx.after(3, () => {
            var e = ctx.ent('g')
            var rec = s.hurt.filter(r => r.probe === 'downed')
            s.armHurt = false
            ctx.ev.blow_1000 = { event_damage: rec.length ? rec[0].dmg : null, cancelled_by_probe: rec.length ? rec[0].cancelled : false, alive_after: !!(e && e.isAlive()), health_after: e ? self.num(e.getHealth()) : null }
            ctx.done(ctx.ev.blow_1000.alive_after && ctx.ev.blow_1000.cancelled_by_probe ? 'pass' : 'fail', '')
          })
        })
      })
    },

    ride(ctx) {
      var self = TtlProbe
      var s = self.st()
      var SH = self.cls('io.github.manasmods.tensura.util.SubordinateHelper')
      ctx.summon('w', 'tensura:direwolf', 0, 0)
      ctx.summon('g', 'tensura:goblin', 0, 0)
      ctx.summon('h', 'minecraft:husk', 2, 0, 'NoAI:1b,attributes:[{id:"minecraft:generic.max_health",base:500d}],Health:500f')
      ctx.after(3, () => {
        ctx.own('w', 'ProbeMount')
        ctx.own('g', 'ProbeRider')
        var w = ctx.ent('w')
        var g = ctx.ent('g')
        var h = ctx.ent('h')
        try {
          SH.setPassive(w)
          SH.setStay(w)
          SH.setAggressive(g)
        } catch (e) {
          ctx.ev.orders = String(e).substring(0, 120)
        }
        var r = ctx.cmd(`ride ${ctx.sel('g')} mount ${ctx.sel('w')}`)
        ctx.ev.mount = r.result > 0 ? 'mounted' : (r.error || 'refused').substring(0, 160)
        ctx.ev.vehicle_is_wolf = !!(g.isPassenger() && g.getVehicle() && g.getVehicle().getTags().contains('ttl.probe.ride.w'))
        s.hurt = []
        s.armHurt = true
        var ticks = 0
        ctx.poll(10, 240, () => {
          ticks += 10
          if (g.isAlive() && h.isAlive()) {
            try {
              g.setTarget(h)
            } catch (e) {
              // target refused: the result says so
            }
          }
          var hits = s.hurt.filter(x => x.probe === 'ride' && x.from === 'g')
          return hits.filter(x => x.from_mounted).length >= 2
        }, () => {
          s.armHurt = false
          var hits = s.hurt.filter(x => x.probe === 'ride')
          ctx.ev.hits_by_goblin_mounted = hits.filter(x => x.from === 'g' && x.from_mounted).length
          ctx.ev.hits_by_goblin_unmounted = hits.filter(x => x.from === 'g' && !x.from_mounted).length
          ctx.ev.hits_by_wolf = hits.filter(x => x.from === 'w').length
          ctx.ev.still_mounted = !!(g.isAlive() && g.isPassenger())
          ctx.ev.husk_health = self.num(h.getHealth())
          ctx.ev.waited_ticks = ticks
          if (ctx.ev.mount !== 'mounted') return ctx.done('fail', 'the direwolf refused the goblin as a passenger')
          ctx.done(ctx.ev.hits_by_goblin_mounted > 0 ? 'pass' : 'fail', ctx.ev.hits_by_goblin_mounted > 0 ? '' : 'the mounted goblin did not land a blow in 12 s')
        })
      })
    },

    sleep(ctx) {
      var self = TtlProbe
      var s = self.st()
      var ER = self.cls('dev.architectury.event.EventResult')
      s.listen.sleep = { on: true, calls: [] }
      var handler = (e, time, drain) => {
        var L = TtlProbeState.s && TtlProbeState.s.listen.sleep
        if (!L || !L.on) return ER.pass()
        try {
          L.calls.push({ tags: String(e.getTags()), time: Number(time.get()), drain: !!drain.get() })
        } catch (err) {
          L.calls.push({ read: String(err).substring(0, 100) })
        }
        return ER.pass()
      }
      var naming = s.listeners.NAMING_EVENT
      var reg = self.register('ENTER_SLEEP_MODE_EVENT', 'EnterSleepModeEvent', 'sleep', handler)
      ctx.ev.registration = reg.tries
      ctx.ev.naming_strategy_seen = naming ? naming.strategy : '(naming probe not run)'
      ctx.summon('g', 'tensura:goblin', 0, 0)
      ctx.after(3, () => {
        ctx.own('g', 'ProbeSleeper')
        var g = ctx.ent('g')
        var x = self.ex(g)
        ctx.ev.magicule_before = self.num(x.getMagicule())
        ctx.ev.sleep_time_before = Number(x.getSleepModeTime())
        x.setMagicule(0)
        x.markDirty()
        ctx.poll(5, 200, () => Number(self.ex(g).getSleepModeTime()) > 0 && s.listen.sleep.calls.length > 0, () => {
          var xx = self.ex(g)
          ctx.ev.sleep_time_after = Number(xx.getSleepModeTime())
          ctx.ev.magicule_after = self.num(xx.getMagicule())
          ctx.ev.nbt_sleeping = g.getNbt().contains('Sleeping') ? String(g.getNbt().get('Sleeping')) : '(no key)'
          ctx.ev.listener_calls = s.listen.sleep.calls.filter(c => c.tags && c.tags.indexOf('ttl.probe.sleep') >= 0).length
          s.listen.sleep.on = false
          var timeOk = ctx.ev.sleep_time_after > 0
          var evOk = ctx.ev.listener_calls > 0
          ctx.done(timeOk && evOk ? 'pass' : (timeOk ? 'partial' : 'fail'), timeOk && !evOk ? 'getSleepModeTime is readable but the event cannot be listened to: poll getSleepModeTime (our reading) instead of skipping the regency line' : '')
        })
      })
    },

    chunk(ctx) {
      var self = TtlProbe
      var api = self.storages()
      var level = self.level(ctx.server)
      var ids = ['tempest', 'dwargon', 'blumund', 'sealed_cave', 'lake_siss']
      var rows = {}
      ids.forEach(id => {
        var a = TtlAnchors[id]
        if (!a) return
        rows[id] = self.chunkRow(api, level, a.x, a.z)
      })
      var vals = Object.keys(rows).map(k => rows[k].max).filter(v => typeof v === 'number')
      ctx.ev.anchors = rows
      var distinct = vals.filter((v, i) => vals.indexOf(v) === i).length
      ctx.ev.distinct_values = distinct
      ctx.done(vals.length === ids.length && distinct > 1 ? 'pass' : (vals.length === ids.length ? 'partial' : 'fail'), vals.length === ids.length && distinct <= 1 ? 'readable but the same everywhere: no bands' : '')
    },

    dwarf(ctx) {
      var self = TtlProbe
      var bot = self.bot(ctx.server)
      var hx = self.X - 6
      var hz = self.Z + 6
      var gp = (x, z) => `{dimension:"minecraft:overworld",pos:[I;${x},${self.Y},${z}]}`
      ctx.summon('d', 'tensura:dwarf', -3, 3, `Profession:"minecraft:weaponsmith",MerchantLevel:1,Home:${gp(hx, hz)},JobSite:${gp(hx + 1, hz)}`)
      var snap = (e) => {
        var t = e.getNbt()
        var offers = []
        try {
          e.getOffers().forEach(o => offers.push(String(o.getResult())))
        } catch (err) {
          offers.push('offers threw: ' + String(err).substring(0, 100))
        }
        return {
          profession: t.contains('Profession') ? String(t.getString('Profession')) : '(none)',
          home: t.contains('Home') ? String(t.get('Home')) : '(none)',
          job_site: t.contains('JobSite') ? String(t.get('JobSite')) : '(none)',
          level: t.contains('MerchantLevel') ? Number(t.getInt('MerchantLevel')) : null,
          offers: offers
        }
      }
      ctx.after(5, () => {
        var d = ctx.ent('d')
        var a = snap(d)
        ctx.ev.after_summon = a
        // Right-click as the bot (creative): Tensura's own interaction (ECONOMY §8.4 #2 baseline).
        try {
          var Hand = self.cls('net.minecraft.world.InteractionHand')
          ctx.ev.held_before = String(bot.getMainHandItem().id)
          ctx.cmd(`item replace entity ${self.BOT} weapon.mainhand with minecraft:air`)
          ctx.ev.menu_before = String(bot.containerMenu)
          var r = d.interact(bot, Hand.MAIN_HAND)
          ctx.ev.right_click = { result: String(r), menu: String(bot.containerMenu) }
          ctx.ev.right_click.closed_with = self.closeMenu(bot)
        } catch (e) {
          ctx.ev.right_click = { threw: String(e).substring(0, 160) }
        }
        TtlProbe.st().dwarfClick = ctx.ev.right_click
        var nbt = self.sleepNbt(d)
        d.discard()
        ctx.after(2, () => {
          ctx.cmd(`execute in ${self.DIM} run summon tensura:dwarf ${self.X + 3.5} ${self.Y} ${self.Z + 3.5} ${nbt}`)
          ctx.after(5, () => {
            var b = snap(ctx.ent('d'))
            ctx.ev.after_rouse = b
            ctx.after(300, () => {
              var e = ctx.ent('d')
              var c = e ? snap(e) : null
              ctx.ev.after_15s = c
              var same = (x, y) => x && y && x.profession === y.profession && x.home === y.home && x.job_site === y.job_site && JSON.stringify(x.offers) === JSON.stringify(y.offers)
              var hasAll = a.profession === 'minecraft:weaponsmith' && a.home !== '(none)' && a.job_site !== '(none)' && a.offers.length > 0
              var ok = hasAll && same(a, b) && same(b, c)
              var kept = []
              if (c) {
                if (c.profession === a.profession) kept.push('profession')
                if (c.home === a.home && c.home !== '(none)') kept.push('home')
                if (c.job_site === a.job_site && c.job_site !== '(none)') kept.push('job_site')
                if (c.offers.length > 0 && JSON.stringify(c.offers) === JSON.stringify(a.offers)) kept.push('trades')
              }
              ctx.ev.kept_through_rouse_and_15s = kept
              ctx.done(ok ? 'pass' : (kept.indexOf('profession') >= 0 && kept.indexOf('trades') >= 0 ? 'partial' : 'fail'), ok ? '' : 'lost: ' + ['profession', 'home', 'job_site', 'trades'].filter(k => kept.indexOf(k) < 0).join(', '))
            })
          })
        })
      })
    },

    ability(ctx) {
      var self = TtlProbe
      var api = self.storages()
      var SK = self.cls('io.github.manasmods.manascore.skill.api.SkillAPI')
      ctx.summon('w', 'tensura:direwolf', 0, 0)
      ctx.after(10, () => {
        var w = ctx.ent('w')
        var learned = []
        try {
          SK.getSkillsFrom(w).getLearnedSkills().forEach(i => learned.push(String(i.getSkillId())))
        } catch (e) {
          learned.push('threw: ' + String(e).substring(0, 120))
        }
        var slots = []
        try {
          var ab = api.getAbilityFrom(w)
          ab.getAbilitySlots().forEach(sl => slots.push(String(sl)))
        } catch (e) {
          slots.push('threw: ' + String(e).substring(0, 120))
        }
        ctx.ev.skillapi_learned = learned
        ctx.ev.ability_slots = slots.slice(0, 12)
        ctx.ev.data_says = 'data/tensura/entity_existence/direwolf.json abilities: coercion, thought_communication'
        var inSkills = learned.indexOf('tensura:thought_communication') >= 0
        var inSlots = slots.some(x => x.indexOf('thought_communication') >= 0)
        ctx.ev.found_in = inSkills ? 'SkillAPI.getSkillsFrom(e).getLearnedSkills()' : (inSlots ? 'getAbilityFrom(e) slots' : 'nowhere')
        ctx.done(inSkills || inSlots ? 'pass' : 'fail', inSkills && !inSlots ? 'listed by ManasCore SkillAPI (getAbilityFrom holds presets/slots, not the skill list)' : '')
      })
    },

    bettersubs(ctx) {
      var self = TtlProbe
      var ids = ['bettersubordinates', 'better_subordinates', 'tensura_better_subordinates']
      ctx.ev.mod_ids_checked = ids
      ctx.ev.loaded = ids.filter(i => self.loaded(i))
      ctx.ev.jar = 'not in pack/mods and not on the local server (not added: §5.2 makes the probe conditional on adding it)'
      ctx.done(ctx.ev.loaded.length ? 'partial' : 'not_run', 'Better Subordinates is not installed, so its skill grants were not checked')
    },

    guild_jar(ctx) {
      var self = TtlProbe
      ctx.ev.tensura_guild_loaded = self.loaded('tensura_guild')
      ctx.ev.note = 'the jar is not in pack/mods; adding it is package EP0 (Wave 1, laplace_jar.rcon)'
      ctx.done(ctx.ev.tensura_guild_loaded ? 'pass' : 'not_run', ctx.ev.tensura_guild_loaded ? '' : 'jar absent: the boot was not tested')
    },

    dwarf_click(ctx) {
      var self = TtlProbe
      var bot = self.bot(ctx.server)
      ctx.summon('d', 'tensura:dwarf', 3, -3, 'Profession:"minecraft:weaponsmith",MerchantLevel:1')
      ctx.after(5, () => {
        var d = ctx.ent('d')
        try {
          var Hand = self.cls('net.minecraft.world.InteractionHand')
          ctx.ev.closed_before = self.closeMenu(bot)
          ctx.ev.held_before = String(bot.getMainHandItem().id)
          ctx.cmd(`item replace entity ${self.BOT} weapon.mainhand with minecraft:air`)
          ctx.ev.wants_to_trade = !!d.wantsToTrade()
          ctx.ev.menu_before = String(bot.containerMenu)
          var r = d.interact(bot, Hand.MAIN_HAND)
          ctx.ev.result = String(r)
          ctx.ev.menu = String(bot.containerMenu)
          ctx.ev.offers = Number(d.getOffers().size())
          ctx.ev.closed_with = self.closeMenu(bot)
          ctx.ev.sleeping = !!d.isSleeping()
          ctx.ev.working = !!d.isWorking()
          ctx.ev.day_time = Number(ctx.server.getLevel(self.DIM).getDayTime() % 24000)
          if (!/Merchant/i.test(ctx.ev.menu)) {
            // Tensura's own schedule: DwarfEntity.wantsToTrade() = !isSleeping() && isWorking(), so a dwarf trades only
            // while it is working (its work hours). Set the flag and click again.
            ctx.cmd(`data merge entity ${ctx.sel('d')} {Working:1b}`)
            ctx.ev.retry_wants_to_trade = !!d.wantsToTrade()
            ctx.ev.retry_result = String(d.interact(bot, Hand.MAIN_HAND))
            ctx.ev.retry_menu = String(bot.containerMenu)
            ctx.ev.retry_closed_with = self.closeMenu(bot)
          }
        } catch (e) {
          ctx.ev.threw = String(e).substring(0, 160)
        }
        ctx.ev.tensura_guild_loaded = self.loaded('tensura_guild')
        var merchant = /Merchant/i.test(ctx.ev.menu || '') || /Merchant/i.test(ctx.ev.retry_menu || '')
        // EP0 rerun: with the jar and its dwarf_tasks overridden (required_mod, L5) the dwarf still opens Tensura's trade menu.
        if (ctx.ev.tensura_guild_loaded) return ctx.done(merchant ? 'pass' : 'fail', merchant ? 'with the TenSura Guild jar and the dwarf_tasks overrides (L5) the right-click still opens the trade menu (while the dwarf is working)' : 'with the TenSura Guild jar the right-click no longer opens the trade menu: apply L6 --all overrides')
        ctx.done(merchant ? 'partial' : 'fail', merchant ? 'baseline only: without the TenSura Guild jar there are no dwarf tasks to disable; the right-click opens the trade menu' + (/Merchant/i.test(ctx.ev.menu || '') ? '' : ' once the dwarf is working: Tensura dwarves trade only while working (wantsToTrade = !sleeping && working), so not at night') : 'the right-click did not open a trade menu even without the jar')
      })
    },

    spawn_cancel(ctx) {
      var self = TtlProbe
      var s = self.st()
      s.armSpawn = true
      s.spawnCancelled = 0
      var r = ctx.cmd(`execute in ${self.DIM} run summon tensura:goblin ${self.X + 0.5} ${self.Y} ${self.Z + 0.5} {Tags:["ttl.probe","ttl.probe.spawn_cancel","ttl.probe.nospawn"]}`)
      ctx.after(2, () => {
        s.armSpawn = false
        var left = self.tagged(ctx.server, 'ttl.probe.nospawn')
        ctx.ev.summon_result = r.result
        ctx.ev.summon_error = r.error ? String(r.error).substring(0, 160) : ''
        ctx.ev.cancelled_in_handler = s.spawnCancelled
        ctx.ev.entity_exists_after = !!left
        ctx.ev.stand_in = 'tensura:goblin with a marker tag; tensura_guild:yuuki_kagurazaka needs the jar'
        if (left) left.discard()
        ctx.done(s.spawnCancelled > 0 && !left ? 'pass' : 'fail', '')
      })
    },

    statue(ctx) {
      var self = TtlProbe
      var s = self.st()
      var bot = self.bot(ctx.server)
      var RNP = self.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket')
      var NT = self.cls('io.github.manasmods.tensura.network.c2s.RequestNamingMenuPacket$NamingType')
      var UUID = self.cls('java.util.UUID')
      // EP0 rerun: the real Laplace (the jar is loaded) as TtlLaplace will place him: NoAI, invulnerable, the mod's own
      // SpawnerDormant flag, the vanilla tame Owner of story/cast.js STATUE_NBT; else the goblin stand-in of Wave 0.
      var real = self.loaded('tensura_guild')
      ctx.summon('g', real ? 'tensura_guild:laplace' : 'tensura:goblin', 0, 0, real ? 'NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,SpawnerDormant:1b,Owner:[I;0,0,0,1]' : 'NoAI:1b')
      ctx.after(3, () => {
        var g = ctx.ent('g')
        var dummy = '00000000-0000-4000-8000-00000000c0de'
        var x = self.ex(g)
        x.setPermanentOwner(UUID.fromString(dummy))
        x.markDirty()
        if (s.listen.naming) s.listen.naming.veto = false
        var call = ''
        try {
          RNP.name(g, bot, NT.HIGH, 'ProbeStatue')
          call = 'returned'
        } catch (e) {
          call = 'threw: ' + String(e).substring(0, 120)
        }
        var xa = self.ex(g)
        ctx.ev.naming_call = call
        ctx.ev.name_after = self.str(xa.getName())
        ctx.ev.owner_after = self.str(xa.getPermanentOwner())
        ctx.ev.stand_in = real ? 'none: tensura_guild:laplace itself' : 'tensura:goblin, NoAI, permanent owner = dummy UUID; the Laplace entity needs the TenSura Guild jar'
        ctx.ev.tame_menu = 'not exercised: Tensura taming of an owned entity goes through the same owner check (canName/isSubordinate)'
        var refused = !ctx.ev.name_after && ctx.ev.owner_after === dummy
        if (real) {
          try {
            ctx.ev.entity = String(g.type)
            ctx.ev.no_ai = !!g.isNoAi()
            ctx.ev.invulnerable = !!g.isInvulnerable()
          } catch (e) {
            ctx.ev.read_error = String(e).substring(0, 120)
          }
          return ctx.done(refused ? 'pass' : 'fail', refused ? 'tensura_guild:laplace with the dummy owner refuses Tensura naming (EP0 rerun)' : 'a player could name the Laplace statue: fall back to an Easy NPC statue')
        }
        ctx.done(refused ? 'partial' : 'fail', refused ? 'the dummy-owner refusal holds on a stand-in; rerun on tensura_guild:laplace in EP0' : 'a player could name an entity owned by the dummy UUID')
      })
    },

    menu(ctx) {
      var self = TtlProbe
      var bot = self.bot(ctx.server)
      var line = 'Lore line of eighty characters for the probe: price, stock, rank and reputation.'
      var lore = []
      for (var i = 0; i < 12; i++) lore.push(`${i + 1}. ${line}`)
      var items = []
      for (var k = 0; k < 54; k++) items.push({ slot: k, item: 'minecraft:paper', name: `Entry ${k + 1}`, lore: lore, command: 'ttl probe list' })
      var json = JSON.stringify({ title: 'Probe: 54 slots', rows: 6, items: items })
      var r = ctx.cmd(`ttlmenu ${self.BOT} ${json}`)
      ctx.after(2, () => {
        var menu = bot.containerMenu
        var DC = self.cls('net.minecraft.core.component.DataComponents')
        var lines = null
        var filled = 0
        try {
          for (var j = 0; j < 54; j++) if (!menu.getSlot(j).getItem().isEmpty()) filled++
          var lr = menu.getSlot(53).getItem().get(DC.LORE)
          lines = lr ? Number(lr.lines().size()) : 0
        } catch (e) {
          ctx.ev.read = String(e).substring(0, 160)
        }
        ctx.ev.command_result = r.result
        ctx.ev.command_error = r.error ? String(r.error).substring(0, 160) : ''
        ctx.ev.json_chars = json.length
        ctx.ev.menu = String(menu)
        ctx.ev.container_slots_filled = filled
        ctx.ev.lore_lines_slot_53 = lines
        ctx.ev.limits_known = 'ItemLore holds up to 256 lines; the ttlmenu argument is a greedy string (no length cap from a script); a player-typed command is capped at 256 chars, RCON at its packet size'
        ctx.ev.not_checked = 'a real client rendering 54 x 12-line tooltips (bots have no screen)'
        ctx.ev.closed_with = self.closeMenu(bot)
        ctx.done(filled === 54 && lines === 12 ? 'pass' : 'fail', filled === 54 && lines === 12 ? '' : 'the menu did not hold 54 entries with 12 lore lines')
      })
    },

    scroll(ctx) {
      var self = TtlProbe
      var server = ctx.server
      var ISC = self.cls('io.redspace.ironsspellbooks.api.spells.ISpellContainer')
      var SR = self.cls('io.redspace.ironsspellbooks.api.registry.SpellRegistry')
      var RL = self.cls('net.minecraft.resources.ResourceLocation')
      if (!ISC || !SR || !RL) throw "Iron's classes not reachable"
      var spell = SR.REGISTRY.get(RL.parse('irons_spellbooks:fireball'))
      var stack = Item.of('irons_spellbooks:scroll')
      var c = ISC.createScrollContainer(spell, 3, stack)
      try {
        ISC.set(stack, c)
      } catch (e) {
        ctx.ev.set = String(e).substring(0, 120)
      }
      var saved = stack.save(server.registryAccess())
      var comps = saved.contains('components') ? saved.getCompound('components') : null
      var key = ''
      var snbt = ''
      if (comps) self.keysOf(comps).forEach(k => {
        if (k.indexOf('spell_container') >= 0) {
          key = k
          snbt = String(comps.get(k))
        }
      })
      ctx.ev.saved_item = String(saved).substring(0, 600)
      ctx.ev.component_key = key
      ctx.ev.component_snbt = snbt
      if (!key) return ctx.done('fail', 'no spell_container component on the scroll')
      var bot = self.bot(server)
      ctx.cmd(`clear ${self.BOT} irons_spellbooks:scroll`)
      var r = ctx.cmd(`give ${self.BOT} irons_spellbooks:scroll[${key}=${snbt}] 1`)
      ctx.ev.give_command = `give <player> irons_spellbooks:scroll[${key}=${snbt}] 1`
      ctx.ev.give_result = r.result
      ctx.after(2, () => {
        var found = null
        var inv = bot.getInventory()
        for (var si = 0; si < inv.getContainerSize(); si++) {
          var it = inv.getItem(si)
          if (!found && String(it.id) === 'irons_spellbooks:scroll') found = it
        }
        var back = {}
        try {
          var sc = ISC.get(found)
          var sd = sc.getSpellAtIndex(0)
          back = { spell: String(sd.getSpell().getSpellId()), level: Number(sd.getLevel()), max_spells: Number(sc.getMaxSpellCount()) }
        } catch (e) {
          back = { read: String(e).substring(0, 160) }
        }
        ctx.ev.read_back = back
        ctx.cmd(`clear ${self.BOT} irons_spellbooks:scroll`)
        ctx.done(back.spell === 'irons_spellbooks:fireball' && back.level === 3 ? 'pass' : 'fail', '')
      })
    },

    trade_event(ctx) {
      var self = TtlProbe
      var s = self.st()
      ctx.ev.registration = s.trade.reg
      var Pre = self.cls('io.github.lightman314.lightmanscurrency.api.events.TradeEvent$PreTradeEvent')
      var NF = self.cls('net.neoforged.neoforge.common.NeoForge')
      s.trade.fired = 0
      s.trade.arm = true
      try {
        NF.EVENT_BUS.post(new Pre(null, null))
        ctx.ev.post = 'posted a PreTradeEvent(null, null)'
      } catch (e) {
        ctx.ev.post = 'post threw (another listener on a null trade): ' + String(e).substring(0, 160)
      }
      s.trade.arm = false
      ctx.ev.script_listener_calls = s.trade.fired
      ctx.ev.note_calls = 'exactly 1 call after earlier /reloads = KubeJS drops the old NativeEvents listener on reload (no stacking); more = they stack'
      var regOk = ['pre', 'post', 'cost'].every(k => s.trade.reg[k] === 'ok')
      ctx.done(regOk && s.trade.fired > 0 ? 'pass' : (regOk ? 'partial' : 'fail'), regOk && s.trade.fired === 0 ? 'registered but a posted event did not reach the script' : '')
    },

    place_event(ctx) {
      var self = TtlProbe
      var ids = ['effortlessbuilding', 'effortless', 'buildingwands', 'building_wands']
      ctx.ev.mod_ids_checked = ids
      ctx.ev.loaded = ids.filter(i => self.loaded(i))
      ctx.ev.note = 'neither Effortless Building nor Building Wands is in pack/mods'
      ctx.done(ctx.ev.loaded.length ? 'partial' : 'not_run', 'no building helper installed: the place-event check was not run')
    },

    road_profile(ctx) {
      var self = TtlProbe
      var level = self.level(ctx.server)
      var HT = self.cls('net.minecraft.world.level.levelgen.Heightmap$Types').MOTION_BLOCKING_NO_LEAVES
      var a = TtlAnchors.arrival
      var N = 1200
      var BUDGET = 25
      var hs = []
      var i = 0
      var slices = []
      var t0all = Date.now()
      var smooth = arr => {
        var out = arr.slice()
        for (var k = 1; k < out.length; k++) out[k] = Math.min(out[k], out[k - 1] + 0.5)
        for (var m = out.length - 2; m >= 0; m--) out[m] = Math.min(out[m], out[m + 1] + 0.5)
        for (var q = 1; q < out.length; q++) out[q] = Math.max(out[q], out[q - 1] - 0.5)
        for (var w = out.length - 2; w >= 0; w--) out[w] = Math.max(out[w], out[w + 1] - 0.5)
        return out
      }
      // Level.getHeight answers the minimum build height for a chunk that is not loaded (it never loads one): count how
      // many of the 1,200 columns a naive quote would read wrong right now.
      var minY = Number(level.getMinBuildHeight())
      var naive = 0
      for (var c0 = 0; c0 < N; c0++) if (Number(level.getHeight(HT, a.x + c0, a.z)) <= minY) naive++
      var lastChunk = null
      var step = () => {
        var t0 = Date.now()
        while (i < N && Date.now() - t0 < BUDGET) {
          var cx = (a.x + i) >> 4
          if (cx !== lastChunk) {
            level.getChunk(cx, a.z >> 4)
            lastChunk = cx
          }
          hs.push(Number(level.getHeight(HT, a.x + i, a.z)))
          i++
        }
        slices.push(Date.now() - t0)
        if (i < N) return ctx.after(1, step)
        ctx.ev.naive_getHeight_unloaded_columns = naive
        ctx.ev.naive_note = 'getHeight on an unloaded chunk returns the minimum build height (' + minY + ') without loading it: the quote must load chunks first'
        var ts = Date.now()
        smooth(hs)
        var smoothMs = Date.now() - ts
        // Warm: the same 1,200 columns again, chunks now loaded, in one go.
        var tw = Date.now()
        var warm = []
        for (var j = 0; j < N; j++) warm.push(Number(level.getHeight(HT, a.x + j, a.z)))
        smooth(warm)
        var warmMs = Date.now() - tw
        ctx.ev.line = `x ${a.x}..${a.x + N - 1}, z ${a.z} (from the arrival anchor east)`
        ctx.ev.cold = { ticks: slices.length, max_slice_ms: Math.max.apply(null, slices), total_ms: slices.reduce((p, c) => p + c, 0), wall_ms: Date.now() - t0all }
        ctx.ev.smoothing_ms = smoothMs
        ctx.ev.warm_single_pass_ms = warmMs
        ctx.ev.height_range = [Math.min.apply(null, hs), Math.max.apply(null, hs)]
        var warmOk = warmMs <= BUDGET
        var coldOk = ctx.ev.cold.max_slice_ms <= BUDGET + 5
        ctx.done(warmOk && coldOk ? 'pass' : (warmOk ? 'partial' : 'fail'), warmOk && !coldOk ? 'loaded chunks fit one tick; cold chunk loads overshoot a slice: load the chunks first (split over ticks)' : '')
      }
      ctx.after(1, step)
    },

    box_scan(ctx) {
      var self = TtlProbe
      var level = self.level(ctx.server)
      var BP = self.cls('net.minecraft.core.BlockPos$MutableBlockPos')
      var HT = self.cls('net.minecraft.world.level.levelgen.Heightmap$Types').MOTION_BLOCKING_NO_LEAVES
      var a = TtlAnchors.arrival
      var x0 = a.x
      var z0 = a.z
      var y0 = Number(level.getHeight(HT, x0 + 16, z0 + 16)) - 12
      var SX = 32
      var SY = 24
      var SZ = 32
      var BUDGET = 5
      var total = SX * SY * SZ
      var pos = new BP(0, 0, 0)
      var n = 0
      var air = 0
      var slices = []
      // Chunks first (a box spans up to 3 x 3 chunks), so the scan measures block reads only.
      for (var cx = x0 >> 4; cx <= (x0 + SX - 1) >> 4; cx++) for (var cz = z0 >> 4; cz <= (z0 + SZ - 1) >> 4; cz++) level.getChunk(cx, cz)
      var step = () => {
        var t0 = Date.now()
        while (n < total && Date.now() - t0 < BUDGET) {
          var dx = n % SX
          var dz = Math.floor(n / SX) % SZ
          var dy = Math.floor(n / (SX * SZ))
          pos.set(x0 + dx, y0 + dy, z0 + dz)
          if (level.getBlockState(pos).isAir()) air++
          n++
        }
        slices.push(Date.now() - t0)
        if (n < total) return ctx.after(1, step)
        ctx.ev.box = `${x0} ${y0} ${z0} + ${SX}x${SY}x${SZ} (${total} blocks) at the arrival anchor`
        ctx.ev.budget_ms_per_tick = BUDGET
        ctx.ev.ticks = slices.length
        ctx.ev.max_slice_ms = Math.max.apply(null, slices)
        ctx.ev.total_ms = slices.reduce((p, c) => p + c, 0)
        ctx.ev.blocks_per_ms = self.num(total / Math.max(1, ctx.ev.total_ms))
        ctx.ev.air = air
        ctx.done(ctx.ev.max_slice_ms <= BUDGET + 3 && slices.length <= 100 ? 'pass' : 'fail', '')
      }
      ctx.after(1, step)
    },

    magicule(ctx) {
      var self = TtlProbe
      var api = self.storages()
      var level = self.level(ctx.server)
      var ids = Object.keys(TtlAnchors).sort()
      var BUDGET = 20
      var rows = []
      var ai = 0
      var ci = 0
      var acc = null
      var slices = []
      var step = () => {
        var t0 = Date.now()
        while (ai < ids.length && Date.now() - t0 < BUDGET) {
          var a = TtlAnchors[ids[ai]]
          if (!acc) acc = { id: ids[ai], kind: a.kind || '', region: a.region || '', title: a.title || '', x: a.x, z: a.z, vals: [] }
          var dx = (ci % 5) - 2
          var dz = Math.floor(ci / 5) - 2
          var r = self.chunkRow(api, level, a.x + dx * 16, a.z + dz * 16)
          if (dx === 0 && dz === 0) {
            acc.center = r
          }
          if (typeof r.max === 'number') acc.vals.push(r.max)
          ci++
          if (ci >= 25) {
            var v = acc.vals
            acc.mean_5x5 = v.length ? self.num(v.reduce((p, c) => p + c, 0) / v.length) : null
            acc.min_5x5 = v.length ? Math.min.apply(null, v) : null
            acc.max_5x5 = v.length ? Math.max.apply(null, v) : null
            acc.chunks_read = v.length
            delete acc.vals
            rows.push(acc)
            acc = null
            ci = 0
            ai++
          }
        }
        slices.push(Date.now() - t0)
        if (ai < ids.length) return ctx.after(1, step)
        var means = rows.map(r => r.mean_5x5).filter(v => typeof v === 'number').sort((p, q) => p - q)
        var quant = f => {
          if (!means.length) return null
          var idx = (means.length - 1) * f
          var lo = Math.floor(idx)
          var hi = Math.ceil(idx)
          return self.num(means[lo] + (means[hi] - means[lo]) * (idx - lo))
        }
        var q = { q1: quant(0.25), q2: quant(0.5), q3: quant(0.75) }
        rows.forEach(r => {
          var m = r.mean_5x5
          r.band = typeof m !== 'number' ? null : m < q.q1 ? 'thin' : m < q.q2 ? 'normal' : m < q.q3 ? 'rich' : 'saturated'
        })
        var survey = {
          what: 'Magicule geography survey (GRAND_DESIGN §4 T10, Wave 0): density = mean ChunkStorage.getMaxMagicule() of the 5x5 chunks around every TtlAnchors entry',
          source: '/ttl probe magicule (pack/kubejs/server_scripts/ttl/ops/probe.js), Tensura 2.0.1.5 chunk storage, area_magicule_config.toml as on the server',
          written: new Date().toISOString(),
          dim: self.DIM,
          anchors_read: rows.length,
          quartiles_of_mean: q,
          bands: { thin: `< ${q.q1}`, normal: `${q.q1} .. < ${q.q2}`, rich: `${q.q2} .. < ${q.q3}`, saturated: `>= ${q.q3}` },
          min_mean: means.length ? means[0] : null,
          max_mean: means.length ? means[means.length - 1] : null,
          ticks: slices.length,
          max_slice_ms: Math.max.apply(null, slices),
          anchors: rows
        }
        var err = self.write(self.SURVEY, survey)
        ctx.ev.anchors_read = rows.length
        ctx.ev.quartiles_of_mean = q
        ctx.ev.range = [survey.min_mean, survey.max_mean]
        ctx.ev.file = err ? 'not written: ' + err : self.SURVEY
        ctx.ev.ticks = slices.length
        var distinct = means.filter((v, i) => means.indexOf(v) === i).length
        ctx.done(rows.length === ids.length && distinct > 3 && !err ? 'pass' : (rows.length === ids.length ? 'partial' : 'fail'), distinct <= 3 ? 'too few distinct densities for four bands' : (err ? 'survey file not written' : ''))
      }
      ctx.after(1, step)
    }
  },

  chunkRow(api, level, x, z) {
    try {
      var ch = level.getChunk(x >> 4, z >> 4)
      var cs = api.getChunkFrom(ch)
      var biome = ''
      try {
        biome = String(level.getBiome(new (this.cls('net.minecraft.core.BlockPos'))(x, 64, z)).unwrapKey().get().location())
      } catch (e) {
        biome = '?'
      }
      return { cx: x >> 4, cz: z >> 4, max: this.num(cs.getMaxMagicule()), base: this.num(cs.getBaseMaxMagicule()), regen: this.num(cs.getRegenerationRate()), biome: biome }
    } catch (e) {
      return { cx: x >> 4, cz: z >> 4, read: String(e).substring(0, 120) }
    }
  }
}

// Every blow on a probe entity while a probe listens (downed, ride): the damage the event reports, and for `downed` a
// killing blow is cancelled. Inert unless the probe state's armHurt.
EntityEvents.beforeHurt(event => {
  var cancel = false
  var s = TtlProbeState.s
  if (!s || !s.armHurt) return
  try {
    var e = event.entity
    var tags = e.getTags()
    if (tags.contains('ttl.probe')) {
      var probe = tags.contains('ttl.probe.downed') ? 'downed' : (tags.contains('ttl.probe.ride') ? 'ride' : '')
      var a = event.source.actual
      var from = ''
      var mounted = false
      if (a && a.getTags) {
        var at = a.getTags()
        if (at.contains('ttl.probe.ride.g')) from = 'g'
        else if (at.contains('ttl.probe.ride.w')) from = 'w'
        mounted = !!a.isPassenger()
      }
      var dmg = Number(event.damage)
      var hp = Number(e.getHealth())
      cancel = probe === 'downed' && dmg >= hp
      s.hurt.push({ probe: probe, dmg: dmg, health: hp, from: from, from_mounted: mounted, cancelled: cancel })
    }
  } catch (err) {
    console.warn(`[ttl] probe: hurt hook could not read the blow: ${err}`)
  }
  // event.cancel() exits by throwing (KubeJS EventExit): never inside the try above.
  if (cancel) event.cancel()
})

// spawn_cancel: a join of an entity tagged ttl.probe.nospawn is cancelled while the probe listens.
EntityEvents.spawned(event => {
  var s = TtlProbeState.s
  if (!s || !s.armSpawn) return
  var cancel = false
  try {
    cancel = event.entity.getTags().contains('ttl.probe.nospawn')
    if (cancel) s.spawnCancelled++
  } catch (err) {
    cancel = false
  }
  if (cancel) event.cancel()
})

// trade_event: Lightman's TradeEvent inner classes through NativeEvents, registered at load (as a feature would).
;(() => {
  TtlProbe.st()
  var reg = TtlProbeState.s.trade.reg
  ;[['pre', 'PreTradeEvent'], ['post', 'PostTradeEvent'], ['cost', 'TradeCostEvent']].forEach(p => {
    try {
      var c = Java.loadClass(`io.github.lightman314.lightmanscurrency.api.events.TradeEvent$${p[1]}`)
      NativeEvents.onEvent(c, ev => {
        var s = TtlProbeState.s
        if (s && s.trade.arm) s.trade.fired++
      })
      reg[p[0]] = 'ok'
    } catch (e) {
      reg[p[0]] = String(e).substring(0, 160)
    }
  })
})()

ServerEvents.commandRegistry(event => {
  var C = event.commands
  var A = event.arguments
  var names = Object.keys(TtlProbe.META)
  var guard = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      ctx.source.sendSystemMessage(Text.red(`ttl: probe: ${e}`))
      return 0
    }
  }
  var run = (fresh) => guard(ctx => {
    var name = String(A.STRING.getResult(ctx, 'name'))
    if (names.indexOf(name) < 0) throw `unknown probe ${name} (${names.join(', ')}, setup, cleanup, list, show)`
    TtlProbe.start(ctx.source.getServer(), name, fresh)
    return TtlProbe.report(ctx.source, name)
  })
  event.register(C.literal('ttl').then(C.literal('probe').requires(src => src.hasPermission(2))
    .then(C.literal('setup').executes(guard(ctx => {
      var r = null
      TtlProbe.step = 'start'
      try {
        r = TtlProbe.setup(ctx.source.getServer())
      } finally {
        if (!r) console.info(`[ttl] probe setup stopped at step ${TtlProbe.step}`)
      }
      ctx.source.sendSystemMessage(Text.green(`probe setup ok platform=${r.platform} foreign_entities=${r.foreign_entities}`))
      return 1
    })))
    .then(C.literal('cleanup').executes(guard(ctx => {
      var r = TtlProbe.cleanup(ctx.source.getServer())
      ctx.source.sendSystemMessage(Text.green(`probe cleanup ok removed=${r.removed} blocks_left=${r.blocks_left}`))
      return 1
    })))
    .then(C.literal('list').executes(guard(ctx => {
      var s = TtlProbe.st()
      ctx.source.sendSystemMessage(Text.of(names.map(n => `${n}=${s.results[n] ? s.results[n].verdict : '-'}`).join(' ')))
      return 1
    })))
    .then(C.literal('show').then(C.argument('name', A.STRING.create(event)).executes(guard(ctx => {
      var r = TtlProbe.st().results[String(A.STRING.getResult(ctx, 'name'))]
      ctx.source.sendSystemMessage(Text.of(r ? JSON.stringify(r) : 'no result'))
      return 1
    }))))
    .then(C.argument('name', A.STRING.create(event)).executes(run(false))
      .then(C.literal('fresh').executes(run(true))))))
})
