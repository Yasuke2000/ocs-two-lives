// priority: 60
// Construction sites, Colony-lite's "it rises" moment (CL2, world/build/ECONOMY_POLITICS_DESIGN.md §6.4.2,
// world/build/COLONY_LITE.md §3; knobs design/data/settle.toml [site] [[template]]; templates blueprints/civic/*.py ->
// tools/civic_bom.py -> generated/civic.js `TtlCivic`: each template's layers bottom-up and what each layer takes).
//   Start    `/ttl settle site start <template> <x> <y> <z>` (the owner, at a Build Desk of the settlement): the box (north-west-
//            bottom corner at x y z, the door faces south) inside the settlement's claims and radius, a free improvement slot
//            (an open site holds one), the template's tier, no overlap with a building or another site, a clear box ([site]
//            clear), at most [site] max_sites open sites for the settlement's tier, the template's cost from the treasury (a
//            sink). A Site Chest (a vanilla chest) is set beside the box and an oak fence post rises at each outer corner (the
//            scaffold frame; only into air).
//   Upgrade  `/ttl settle site upgrade <building n|type> <template>`: a site for the next level of a registered building of the
//            template's type, on that building's box (no new slot); it builds only what differs from the level below.
//   Stages   A stage takes the materials of the site's next layer group out of the Site Chest (TtlCivic need[i]; a layer whose
//            materials are missing waits: "stalled") and lays it: [site] layers_per_stage layers, x builder_factor while the
//            nation's Builder office counts (SO-S1). Stages are requested every stage_minutes for nations with a member online,
//            day_stages x the away factor (A1) by the `site` step of world_day for nations with nobody online, or by the test
//            hook; they run as TtlWorks jobs of kind `site` (life/works.js) under a chunk ticket, so the chest is read and the
//            blocks are set with the chunks held. A layer paid for is recorded (`owed`) before it is laid, so a restart lays
//            it without charging again.
//   Finish   At 100% the frame goes, the building is registered (way (a): no scan) at the template's level, the members are
//            told (the away ledger's `site` line for those offline) and #world-news hears "<nation> raises a <type> at <place>".
//   Cancel   `/ttl settle site cancel <n>` (the owner): the frame goes, what stands stays, the chest keeps its contents, the slot
//            frees; no refund.
// API: TtlSite.start(server, player, templateId, x, y, z) · upgrade(server, player, ref, templateId) · request(server, key, n,
//      stages) · reserved(s) · overlapIn(all, box, skip) · lines(server, key) · work(server, id, force, done) (TtlWorks kind)
// Record: inside the settlement of `ttl.settle` (settle/settle.js): s.sites = [{n, tpl, building, level, style, box, chest,
//   frame: [[x, y, z]], layer, owed, req, total, started, by, upgrade (building b or 0), stall, stages, done, cancelled,
//   finished}] (the last 3 finished kept for the record); the nation's r.sseq numbers its sites. Test hook: server
//   persistentData `ttl.site.testhold` = 1 stops the live stage loop.
const TtlSite = {
  HOLD: 'ttl.site.testhold',
  LOOP: 'ttl.site.loop',
  FENCE: 'minecraft:oak_fence',
  KEEP_DONE: 3,

  conf() {
    return (TtlData.settle || {}).site || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  templates() {
    return (TtlData.settle || {}).template || []
  },

  tpl(id) {
    var out = null
    this.templates().forEach(t => { if (String(t.id) === String(id)) out = t })
    return out
  },

  civic(t) {
    return t && typeof TtlCivic !== 'undefined' ? (TtlCivic.templates || {})[String(t.blueprint)] || null : null
  },

  tierOfTemplate(t) {
    return String(t.tier || (TtlSettle.type(t.building) || {}).tier || 'hamlet')
  },

  title(t) {
    return String((TtlSettle.type(t.building) || { title: t.building }).title)
  },

  open(s) {
    return (s.sites || []).filter(x => !x.done)
  },

  // Slots an open site holds (an upgrade holds none: its building already has one).
  reserved(s) {
    return this.open(s).filter(x => !x.upgrade).length
  },

  // 'overlap: ...' when the box overlaps an open site of any nation (except site number `skip` of settlement `skipS`), or ''.
  overlapIn(all, box, skip, skipS) {
    var hit = ''
    var self = this
    Object.keys(all).forEach(k => (all[k].list || []).forEach(o => (o.sites || []).forEach(x => {
      if (hit || x.done || (o === skipS && Number(x.n) === Number(skip))) return
      if (TtlSettle.overlaps(box, x.box)) hit = `overlap: the box overlaps the ${(TtlSettle.type(x.building) || { title: x.building }).title} site of ${o.name}`
    })))
    return hit
  },

  id(key, n) {
    return `${key}|${n}`
  },

  // {all, r, s, site} for a nation key and a site number, or null.
  locate(server, key, n) {
    var all = TtlSettle.readAll(server)
    var r = all[key]
    if (!r || !Array.isArray(r.list)) return null
    var out = null
    r.list.forEach(s => (s.sites || []).forEach(x => { if (!out && Number(x.n) === Number(n)) out = { all: all, r: r, s: s, site: x } }))
    return out
  },

  // A site of the player's nation by number or 'last' (the newest), with its settlement.
  ref(server, key, ref) {
    var best = null
    TtlSettle.of(server, key).forEach(s => (s.sites || []).forEach(x => {
      if (String(ref) === 'last' ? !best || Number(x.n) > Number(best.n) : Number(x.n) === Number(ref)) best = x
    }))
    return best
  },

  progress(site) {
    return site.total ? Math.round((100 * Number(site.layer)) / Number(site.total)) : 100
  },

  boxOf(civ, x, y, z) {
    return [x, y, z, x + civ.size[0] - 1, y + civ.size[1] - 1, z + civ.size[2] - 1]
  },

  // ---- checks ----------------------------------------------------------------------------------------------------------

  // Claims, radius, size and overlap of a box (skipB: the building being upgraded), or ''.
  areaRefusal(server, nat, s, box, skipB) {
    var max = ((TtlData.settle || {}).scan || {}).max_size || [32, 24, 32]
    if (box[3] - box[0] + 1 > max[0] || box[4] - box[1] + 1 > max[1] || box[5] - box[2] + 1 > max[2]) return `size: a building box is at most ${max.join(' x ')} blocks`
    for (var cx = box[0] >> 4; cx <= box[3] >> 4; cx++) {
      for (var cz = box[2] >> 4; cz <= box[5] >> 4; cz++) {
        var px = Math.max(box[0], Math.min(box[3], cx * 16 + 8))
        var pz = Math.max(box[2], Math.min(box[5], cz * 16 + 8))
        if (TtlSettle.teamAt(server, px, pz) !== nat.key) return `claims: the box reaches a chunk ${nat.rec.name} has not claimed (${cx * 16} ${cz * 16})`
      }
    }
    var r = TtlSettle.num(TtlSettle.sc().radius, 64)
    var corners = [[box[0], box[2]], [box[3], box[2]], [box[0], box[5]], [box[3], box[5]]]
    for (var i = 0; i < corners.length; i++) {
      if (TtlSettle.dist(s.at[0], s.at[2], corners[i][0], corners[i][1]) > r) return `radius: the box reaches beyond ${r} blocks of ${s.name}'s Town Hall`
    }
    var hit = ''
    var all = TtlSettle.readAll(server)
    Object.keys(all).forEach(k => (all[k].list || []).forEach(o => (o.buildings || []).forEach(b => {
      if (hit || (skipB && o.n === s.n && k === nat.key && Number(b.b) === Number(skipB))) return
      if (TtlSettle.overlaps(box, b.box)) hit = `overlap: the box overlaps the ${(TtlSettle.type(b.type) || { title: b.type }).title} of ${o.name}`
    })))
    return hit || this.overlapIn(all, box, -1, null)
  },

  // The first block in the box (outside `inner`, the old building of an upgrade) a site may not build over, or ''.
  clearRefusal(server, box, inner) {
    var level = server.getLevel(TtlLife.OVERWORLD)
    var clear = this.conf().clear || ['minecraft:air']
    for (var x = box[0]; x <= box[3]; x++) {
      for (var y = box[1]; y <= box[4]; y++) {
        for (var z = box[2]; z <= box[5]; z++) {
          if (inner && x >= inner[0] && x <= inner[3] && y >= inner[1] && y <= inner[4] && z >= inner[2] && z <= inner[5]) continue
          var id = String(level.getBlock(x, y, z).id)
          if (!TtlSettle.matches(id, clear)) return `clear: the box is not clear (${id} at ${x} ${y} ${z})`
        }
      }
    }
    return ''
  },

  // A free place for the Site Chest beside the box: [x, y, z, facing] or null.
  chestSpot(server, nat, box) {
    var level = server.getLevel(TtlLife.OVERWORLD)
    var y = box[1]
    var cands = [[box[0] - 1, y, box[2] + 1, 'west'], [box[3] + 1, y, box[2] + 1, 'east'], [box[0] + 1, y, box[2] - 1, 'north'], [box[0] + 1, y, box[5] + 1, 'south']]
    for (var i = 0; i < cands.length; i++) {
      var c = cands[i]
      if (String(level.getBlock(c[0], c[1], c[2]).id) !== 'minecraft:air') continue
      if (TtlSettle.teamAt(server, c[0], c[2]) !== nat.key) continue
      return c
    }
    return null
  },

  charge(server, nat, t) {
    var cost = TtlEcon.amount(t.cost || {})
    var nall = TtlNations.all(server)
    if (Number(nall[nat.key].treasury || 0) < cost) throw `funds: a ${t.title} site costs ${TtlEcon.text(cost)} from the treasury`
    nall[nat.key].treasury = Number(nall[nat.key].treasury || 0) - cost
    TtlNations.save(server, nall)
    if (cost > 0) TtlEcon.note(server, 'sink', cost, 'settle:site')
    return cost
  },

  // ---- start, upgrade, cancel ------------------------------------------------------------------------------------------

  begin(server, player, t) {
    if (!t) throw `template: no template (${this.templates().map(x => x.id).join(', ')})`
    if (TtlLife.phase(player) !== 'life2') throw 'life2: settlements are for souls in their second life'
    var at = TtlSettle.deskAt(server, player)
    var nat = TtlNations.requireOwner(server, player)
    if (!at.s) throw 'none: this desk stands in no settlement'
    var civ = this.civic(t)
    if (!civ) throw `template: ${t.id} has no blueprint data (run python tools/civic_bom.py)`
    var s = at.s
    var tier = TtlSettle.tierOf(s)
    if (TtlSettle.tierIndex(tier) < TtlSettle.tierIndex(this.tierOfTemplate(t))) throw `tier: a ${t.title} needs a ${this.tierOfTemplate(t)} (${s.name} is a ${tier})`
    if (typeof TtlStudies !== 'undefined') { var gate = TtlStudies.templateRefusal(server, nat.key, t); if (gate) throw gate } // CL5: a template's `study`, level 3
    var max = this.num((this.conf().max_sites || {})[tier], 1)
    if (this.open(s).length >= max) throw `sites: a ${tier} runs ${max} construction site${max === 1 ? '' : 's'} at once`
    return { at: at, nat: nat, s: s, civ: civ }
  },

  start(server, player, tplId, x, y, z) {
    var t = this.tpl(tplId)
    var g = this.begin(server, player, t)
    if (Number(t.level) > 1) throw `upgrade: ${t.title} is a level ${t.level} upgrade (/ttl settle site upgrade <building> ${t.id})`
    var box = this.boxOf(g.civ, Math.floor(Number(x)), Math.floor(Number(y)), Math.floor(Number(z)))
    if (g.s.buildings.length + this.reserved(g.s) >= TtlSettle.slots(g.s)) throw `slots: ${g.s.name} has ${TtlSettle.slots(g.s)} improvement slot${TtlSettle.slots(g.s) === 1 ? '' : 's'}, all used (buy infrastructure)`
    var why = this.areaRefusal(server, g.nat, g.s, box, 0) || this.clearRefusal(server, box, null)
    if (why) throw why
    return this.open_(server, player, t, g, box, 0)
  },

  upgrade(server, player, ref, tplId) {
    var t = this.tpl(tplId)
    var g = this.begin(server, player, t)
    if (Number(t.level) < 2) throw `upgrade: ${t.title} is not an upgrade (level ${t.level})`
    var b = null
    ;(g.s.buildings || []).forEach(x => {
      if (!b && (String(x.b) === String(ref) || String(x.type) === String(ref)) && String(x.type) === String(t.building) && TtlSite.num(x.level, 1) === Number(t.level) - 1) b = x
    })
    if (!b) throw `upgrade: ${g.s.name} has no level ${Number(t.level) - 1} ${this.title(t)} ${ref === t.building ? '' : `(${ref}) `}to raise`
    if (this.open(g.s).some(x => Number(x.upgrade) === Number(b.b))) throw `busy: that ${this.title(t)} is already being raised`
    var box = this.boxOf(g.civ, b.box[0], b.box[1], b.box[2])
    var why = this.areaRefusal(server, g.nat, g.s, box, b.b) || this.clearRefusal(server, box, b.box)
    if (why) throw why
    return this.open_(server, player, t, g, box, b.b)
  },

  // Charges, places the chest and the frame, writes the site.
  open_(server, player, t, g, box, upg) {
    var spot = this.chestSpot(server, g.nat, box)
    if (!spot) throw 'chest: no room for the Site Chest beside the box (air on the west, east, north or south side, in your claims)'
    var cost = this.charge(server, g.nat, t)
    TtlWorks.run(server, `setblock ${spot[0]} ${spot[1]} ${spot[2]} minecraft:chest[facing=${spot[3]}]`)
    var level = server.getLevel(TtlLife.OVERWORLD)
    var frame = []
    ;[[box[0] - 1, box[2] - 1], [box[3] + 1, box[2] - 1], [box[0] - 1, box[5] + 1], [box[3] + 1, box[5] + 1]].forEach(c => {
      for (var y = box[1]; y <= box[4]; y++) {
        if (String(level.getBlock(c[0], y, c[1]).id) !== 'minecraft:air') continue
        if (TtlWorks.run(server, `setblock ${c[0]} ${y} ${c[1]} ${TtlSite.FENCE}`)) frame.push([c[0], y, c[1]])
      }
    })
    var all = TtlSettle.readAll(server)
    var r = TtlSettle.rec(all, g.nat.key)
    var s = null
    r.list.forEach(o => { if (o.n === g.s.n) s = o })
    r.sseq = Number(r.sseq || 0) + 1
    var site = { n: r.sseq, tpl: String(t.id), building: String(t.building), level: Number(t.level), style: String(t.style), box: box,
      chest: [spot[0], spot[1], spot[2]], frame: frame, layer: 0, owed: 0, req: 0, total: g.civ.layers.length, started: Date.now(),
      by: String(player.username), upgrade: Number(upg || 0), stall: '', stages: 0, done: false }
    if (!Array.isArray(s.sites)) s.sites = []
    s.sites.push(site)
    TtlSettle.log(s, `${t.title} site #${site.n} started by ${player.username}`)
    TtlSettle.saveAll(server, all)
    var line = `${s.name}: a ${t.title} site is staked out${upg ? ' on the old building' : ''} (#${site.n}). Fill the Site Chest at ${spot[0]} ${spot[1]} ${spot[2]}: /ttl settle site bom ${site.n}.`
    console.info(`[ttl] site: ${g.nat.rec.name} started ${t.id} #${site.n} in ${s.name} at ${box.join(' ')} for ${cost} bronze (${site.total} layers)`)
    TtlNations.tell(server, g.nat.key, line)
    return site
  },

  // The owner gives a site up.
  cancel(server, player, ref) {
    var nat = TtlNations.requireOwner(server, player)
    var x = this.ref(server, nat.key, ref)
    if (!x || x.done) throw `none: no open site ${ref}`
    var loc = this.locate(server, nat.key, x.n)
    this.clearFrame(server, loc.site)
    loc.site.done = true
    loc.site.cancelled = true
    loc.site.finished = Date.now()
    TtlSettle.log(loc.s, `site #${x.n} (${x.tpl}) given up by ${player.username}`)
    this.prune(loc.s)
    TtlSettle.saveAll(server, loc.all)
    console.info(`[ttl] site: ${nat.rec.name} gave up site #${x.n} (${x.tpl})`)
    return x
  },

  clearFrame(server, site) {
    var level = server.getLevel(TtlLife.OVERWORLD)
    ;(site.frame || []).forEach(p => {
      if (String(level.getBlock(p[0], p[1], p[2]).id) === TtlSite.FENCE) TtlWorks.run(server, `setblock ${p[0]} ${p[1]} ${p[2]} minecraft:air`)
    })
    site.frame = []
  },

  prune(s) {
    var done = (s.sites || []).filter(x => x.done)
    if (done.length <= this.KEEP_DONE) return
    var drop = done.slice(0, done.length - this.KEEP_DONE)
    s.sites = s.sites.filter(x => drop.indexOf(x) < 0)
  },

  // ---- the Site Chest --------------------------------------------------------------------------------------------------

  chestOf(level, site) {
    try {
      var be = level.getBlock(site.chest[0], site.chest[1], site.chest[2]).getEntity()
      return be && be.getContainerSize ? be : null
    } catch (e) {
      return null
    }
  },

  counts(be) {
    var out = {}
    for (var i = 0; i < be.getContainerSize(); i++) {
      var st = be.getItem(i)
      if (!st || st.isEmpty()) continue
      var id = String(st.id)
      out[id] = (out[id] || 0) + Number(st.getCount())
    }
    return out
  },

  missing(have, need) {
    return Object.keys(need).filter(k => Number(have[k] || 0) < Number(need[k])).map(k => `${Number(need[k]) - Number(have[k] || 0)} ${k.replace(/^minecraft:/, '')}`)
  },

  take(be, need) {
    Object.keys(need).forEach(k => {
      var left = Number(need[k])
      for (var i = 0; i < be.getContainerSize() && left > 0; i++) {
        var st = be.getItem(i)
        if (!st || st.isEmpty() || String(st.id) !== k) continue
        var n = Math.min(left, Number(st.getCount()))
        st.shrink(n)
        left -= n
      }
    })
    be.setChanged()
  },

  // ---- stages ----------------------------------------------------------------------------------------------------------

  builder(server, key) {
    try {
      if (typeof TtlOffice === 'undefined') return false
      var h = TtlOffice.holder(server, key, 'builder')
      return !!(h && h.counts)
    } catch (e) {
      console.warn(`[ttl] site: Builder office unread: ${e}`)
      return false
    }
  },

  // Asks for `stages` more stages of a site (n) or of every open site of the nation (n = 0) and queues the works job.
  request(server, key, n, stages) {
    var all = TtlSettle.readAll(server)
    var r = all[key]
    if (!r || !Array.isArray(r.list)) return 0
    var cap = Math.max(this.num(this.conf().day_stages, 12), 1) * 2
    var ids = []
    r.list.forEach(s => (s.sites || []).forEach(x => {
      if (x.done || (n && Number(x.n) !== Number(n))) return
      x.req = Math.min(cap, Number(x.req || 0) + Number(stages))
      ids.push(TtlSite.id(key, x.n))
    }))
    TtlSettle.saveAll(server, all)
    ids.forEach(id => TtlWorks.enqueue(server, 'site', id, false))
    return ids.length
  },

  // TtlWorks handler (life/works.js kinds()): sites resume through their own loop, so nothing is pending at boot.
  all() {
    return {}
  },

  key(id, k) {
    return `ttl.site.${id}.${k}`
  },

  forget(server, id) {
    // a site's progress lives in its record
  },

  describe(server, id) {
    var p = String(id).split('|')
    var loc = this.locate(server, p[0], p[1])
    return loc ? `site ${id}: ${loc.site.tpl} ${this.progress(loc.site)}%${loc.site.stall ? ` (stalled: ${loc.site.stall})` : ''}` : `site ${id}: gone`
  },

  // The works job: with the site's chunks held, pay for the requested stages layer by layer from the chest (recorded as
  // `owed` first), lay the owed layers, finish at 100%.
  work(server, id, force, done) {
    var p = String(id).split('|')
    var key = p[0]
    var n = Number(p[1])
    var loc = this.locate(server, key, n)
    if (!loc || loc.site.done || (!Number(loc.site.req || 0) && !Number(loc.site.owed || 0))) {
      done()
      return
    }
    var b = loc.site.box
    var self = this
    TtlWorks.withArea(server, { x0: b[0] - 1, z0: b[2] - 1, x1: b[3] + 1, z1: b[5] + 1 }, `site ${id}`, (hm, release) => {
      var fin = () => {
        release()
        done()
      }
      try {
        self.pay(server, key, n)
        var l2 = self.locate(server, key, n)
        if (!l2 || !Number(l2.site.owed)) {
          fin()
          return
        }
        var t = self.tpl(l2.site.tpl)
        var civ = self.civic(t)
        var from = Number(l2.site.layer)
        var to = Math.min(Number(l2.site.total), from + Number(l2.site.owed))
        var fns = []
        for (var i = from; i < to; i++) {
          ;(civ.layers[i] || []).forEach(c => fns.push(() => TtlWorks.run(server, `setblock ${b[0] + c[0]} ${b[1] + c[1]} ${b[2] + c[2]} ${c[3]}`)))
        }
        TtlWorks.budgeted(server, fns, () => {
          try {
            var l3 = self.locate(server, key, n)
            if (l3) {
              l3.site.layer = to
              l3.site.owed = 0
              TtlSettle.saveAll(server, l3.all)
              console.info(`[ttl] site: #${n} ${l3.site.tpl} of ${key} laid layers ${from + 1}-${to} of ${l3.site.total} (${self.progress(l3.site)}%)`)
              if (to >= Number(l3.site.total)) self.finish(server, key, n)
            }
          } catch (e) {
            console.error(`[ttl] site: ${id} after laying failed: ${e}`)
          }
          fin()
        })
      } catch (e) {
        console.error(`[ttl] site: ${id} failed: ${e}`)
        fin()
      }
    }, why => {
      console.warn(`[ttl] site: ${id} waits: ${why}`)
      done()
    })
  },

  // Pays for the requested stages: per stage layers_per_stage (x builder_factor) layers, each only when the chest holds its
  // materials. Saves `owed` and `req`.
  pay(server, key, n) {
    var loc = this.locate(server, key, n)
    var site = loc.site
    var t = this.tpl(site.tpl)
    var civ = this.civic(t)
    var level = server.getLevel(TtlLife.OVERWORLD)
    var be = this.chestOf(level, site)
    var req = Number(site.req || 0)
    site.req = 0
    if (!civ) {
      site.stall = 'the template is gone'
      TtlSettle.saveAll(server, loc.all)
      return
    }
    if (!be) {
      if (req > 0 && String(level.getBlock(site.chest[0], site.chest[1], site.chest[2]).id) === 'minecraft:air') TtlWorks.run(server, `setblock ${site.chest[0]} ${site.chest[1]} ${site.chest[2]} minecraft:chest`)
      if (req > 0) site.stall = 'the Site Chest was gone (a new one stands there)'
      TtlSettle.saveAll(server, loc.all)
      return
    }
    var per = this.num(this.conf().layers_per_stage, 1) * (this.builder(server, key) ? this.num(this.conf().builder_factor, 2) : 1)
    for (var st = 0; st < req; st++) {
      var paid = 0
      for (var i = 0; i < per; i++) {
        var idx = Number(site.layer) + Number(site.owed)
        if (idx >= Number(site.total)) break
        var need = civ.need[idx] || {}
        var miss = this.missing(this.counts(be), need)
        if (miss.length) {
          site.stall = `needs ${miss.join(', ')}`
          break
        }
        this.take(be, need)
        site.owed = Number(site.owed) + 1
        site.stall = ''
        paid++
      }
      if (paid) site.stages = Number(site.stages || 0) + 1
      if (site.stall || Number(site.layer) + Number(site.owed) >= Number(site.total)) break
    }
    if (site.stall) console.info(`[ttl] site: #${n} ${site.tpl} of ${key} stalled: ${site.stall}`)
    TtlSettle.saveAll(server, loc.all)
  },

  finish(server, key, n) {
    var loc = this.locate(server, key, n)
    if (!loc || loc.site.done) return
    var site = loc.site
    var s = loc.s
    var t = this.tpl(site.tpl) || { title: site.tpl }
    this.clearFrame(server, site)
    var title = (TtlSettle.type(site.building) || { title: site.building }).title
    if (site.upgrade) {
      ;(s.buildings || []).forEach(b => {
        if (Number(b.b) === Number(site.upgrade)) {
          b.level = Number(site.level)
          b.style = site.style
          b.box = site.box
        }
      })
    } else {
      s.buildings.push({ b: (s.buildings.length ? Math.max.apply(null, s.buildings.map(b => Number(b.b))) : 0) + 1, type: site.building, box: site.box,
        at: Date.now(), by: site.by, level: Number(site.level), style: site.style, site: Number(site.n) })
    }
    site.done = true
    site.finished = Date.now()
    TtlSettle.log(s, `${t.title} finished (site #${site.n})`)
    this.prune(s)
    TtlSettle.saveAll(server, loc.all)
    var nat = TtlNations.all(server)[key]
    var nname = nat ? nat.name : key
    var what = site.upgrade ? `raises its ${title.toLowerCase()} to level ${site.level}` : `raises a ${title.toLowerCase()}`
    console.info(`[ttl] site: ${nname} ${what} at ${s.name} (site #${site.n}, ${t.title})`)
    TtlNations.tell(server, key, `${s.name}: the ${t.title} is finished.`)
    if (typeof TtlNews !== 'undefined') try { TtlNews.post(server, 'world_news', `${nname} ${what} at ${s.name}.`) } catch (e) { console.warn(`[ttl] site: news failed: ${e}`) }
    if (typeof TtlAway !== 'undefined') {
      try {
        TtlNations.membersOf(key).forEach(u => {
          if (TtlSub.online(server, String(u))) return
          TtlAway.note(server, String(u), 'site', { place: s.name, what: `the ${t.title} is finished` }, { key: `site:${key}:${site.n}` })
        })
      } catch (e) {
        console.error(`[ttl] site: away note failed: ${e}`)
      }
    }
  },

  // ---- the loops -------------------------------------------------------------------------------------------------------

  online(server, key) {
    try {
      return TtlNations.membersOf(key).some(u => !!TtlSub.online(server, String(u)))
    } catch (e) {
      return false
    }
  },

  // Every stage_minutes: one stage for every open site of a nation with a member online.
  tick(server) {
    if (Number(server.persistentData.getInt(this.HOLD) || 0) === 1) return
    var all = TtlSettle.readAll(server)
    var self = this
    Object.keys(all).forEach(key => {
      if (!(all[key].list || []).some(s => self.open(s).length)) return
      if (self.online(server, key)) self.request(server, key, 0, 1)
    })
  },

  // The `site` step of world_day: day_stages x the away factor for nations with nobody online (force: this nation anyway).
  daily(server, forceKey) {
    var all = TtlSettle.readAll(server)
    var self = this
    var per = this.num(this.conf().day_stages, 12)
    Object.keys(all).forEach(key => {
      if (forceKey && key !== forceKey) return
      if (!(all[key].list || []).some(s => self.open(s).length)) return
      if (!forceKey && self.online(server, key)) return
      var f = 1
      try {
        if (!forceKey && typeof TtlAway !== 'undefined') f = Number(TtlAway.factor(server, key))
      } catch (e) {
        f = 1
      }
      var k = Math.round(per * f)
      if (k > 0) self.request(server, key, 0, k)
    })
  },

  // A restart or reload: sites with owed layers or requested stages go back into the works queue.
  resume(server) {
    var all = TtlSettle.readAll(server)
    var self = this
    Object.keys(all).forEach(key => (all[key].list || []).forEach(s => self.open(s).forEach(x => {
      if (Number(x.owed || 0) || Number(x.req || 0)) TtlWorks.enqueue(server, 'site', self.id(key, x.n), false)
    })))
  },

  // ---- display ---------------------------------------------------------------------------------------------------------

  // GD-T13c duty `supply_site`: has the Site Chest of a stalled site the materials of its next layer now?
  supplied(server, key, n) {
    var loc = this.locate(server, key, n)
    if (!loc || loc.site.done || loc.site.cancelled) return true
    var site = loc.site
    var civ = this.civic(this.tpl(site.tpl))
    var be = this.chestOf(server.getLevel(TtlLife.OVERWORLD), site)
    if (!civ || !be) return false
    var idx = Number(site.layer) + Number(site.owed || 0)
    return idx >= civ.need.length || this.missing(this.counts(be), civ.need[idx] || {}).length === 0
  },

  lines(server, key) {
    var out = []
    var self = this
    TtlSettle.of(server, key).forEach(s => self.open(s).forEach(x => {
      out.push(`    site #${x.n}: ${(self.tpl(x.tpl) || { title: x.tpl }).title} ${self.progress(x)}%${x.stall ? ` · stalled: ${x.stall}` : ''} · chest ${x.chest.join(' ')}`)
    }))
    return out
  },

  bomLines(server, key, ref) {
    var x = this.ref(server, key, ref)
    if (!x) throw `none: no site ${ref}`
    var t = this.tpl(x.tpl)
    var civ = this.civic(t)
    var left = {}
    for (var i = Number(x.layer) + Number(x.owed || 0); i < civ.need.length; i++) {
      Object.keys(civ.need[i]).forEach(k => { left[k] = (left[k] || 0) + Number(civ.need[i][k]) })
    }
    var fmt = m => Object.keys(m).sort().map(k => `${m[k]} ${k.replace(/^minecraft:/, '')}`).join(', ') || 'nothing'
    var next = civ.need[Number(x.layer) + Number(x.owed || 0)] || {}
    return [`Site #${x.n}: ${t.title} · ${this.progress(x)}% (${x.layer} of ${x.total} layers)${x.stall ? ` · stalled: ${x.stall}` : ''}`,
      `  next layer: ${fmt(next)}`, `  still to bring: ${fmt(left)}`, `  Site Chest at ${x.chest.join(' ')}`]
  },

  // The particle outline of a template's box for [site] preview_seconds.
  preview(server, player, t, x, y, z) {
    var civ = this.civic(t)
    if (!civ) throw `template: no template ${t ? t.id : ''}`
    var b = this.boxOf(civ, Math.floor(Number(x)), Math.floor(Number(y)), Math.floor(Number(z)))
    var n = Math.round(this.num(this.conf().preview_seconds, 30) * 2)
    var name = String(player.username)
    var pts = []
    var edge = (ax, ay, az, bx, by, bz) => {
      var len = Math.max(Math.abs(bx - ax), Math.abs(by - ay), Math.abs(bz - az))
      var step = Math.max(1, Math.floor(len / 16))
      for (var i = 0; i <= len; i += step) pts.push([ax + ((bx - ax) * i) / (len || 1), ay + ((by - ay) * i) / (len || 1), az + ((bz - az) * i) / (len || 1)])
    }
    var x0 = b[0]
    var y0 = b[1]
    var z0 = b[2]
    var x1 = b[3] + 1
    var y1 = b[4] + 1
    var z1 = b[5] + 1
    ;[[x0, y0, z0, x1, y0, z0], [x0, y0, z1, x1, y0, z1], [x0, y1, z0, x1, y1, z0], [x0, y1, z1, x1, y1, z1],
      [x0, y0, z0, x0, y0, z1], [x1, y0, z0, x1, y0, z1], [x0, y1, z0, x0, y1, z1], [x1, y1, z0, x1, y1, z1],
      [x0, y0, z0, x0, y1, z0], [x1, y0, z0, x1, y1, z0], [x0, y0, z1, x0, y1, z1], [x1, y0, z1, x1, y1, z1]].forEach(e => edge(e[0], e[1], e[2], e[3], e[4], e[5]))
    var shown = 0
    var show = () => {
      if (shown++ >= n) return
      pts.forEach(p => TtlCmd.run(server, `execute in ${TtlLife.OVERWORLD} run particle minecraft:happy_villager ${p[0]} ${p[1]} ${p[2]} 0 0 0 0 1 force ${name}`))
      server.scheduleInTicks(10, show)
    }
    show()
    return b
  },

  templateLines() {
    var self = this
    return this.templates().map(t => {
      var civ = self.civic(t)
      var bom = civ ? Object.keys(civ.bom).sort().map(k => `${civ.bom[k]} ${k.replace(/^minecraft:/, '')}`).join(', ') : '?'
      return `${t.id}: ${t.title} · ${self.title(t)} level ${t.level}, ${t.style} · needs a ${self.tierOfTemplate(t)}${t.study ? ` and the study ${t.study}` : ''} · ${TtlEcon.text(TtlEcon.amount(t.cost || {}))} · box ${civ ? civ.size.join('x') : '?'} · ${bom}`
    })
  }
}

TtlDay.step(21, 'site', (server, day) => TtlSite.daily(server, null))

// The stage loop starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlSite.started = false
ServerEvents.tick(event => {
  if (TtlSite.started) return
  TtlSite.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString(TtlSite.LOOP, stamp)
  var alive = () => String(server.persistentData.getString(TtlSite.LOOP)) === stamp
  try {
    TtlSite.resume(server)
  } catch (e) {
    console.error(`[ttl] site: resume failed: ${e}`)
  }
  var loop = () => server.scheduleInTicks(Math.max(1, TtlSite.num(TtlSite.conf().stage_minutes, 5)) * 1200, () => {
    if (!alive()) return
    try {
      TtlSite.tick(server)
    } catch (e) {
      console.error(`[ttl] site: stage loop failed: ${e}`)
    }
    loop()
  })
  loop()
})

// Construction-site commands (CL2). Players (Life 2, nation members):
//   /ttl settle templates                          the templates: building, level, style, tier, cost, box, bill of materials
//   /ttl settle site                               your nation's open sites: progress, what stalls them, the Site Chest
//   /ttl settle site preview <template> <x> <y> <z>   the box's outline for [site] preview_seconds (anyone, anywhere)
//   /ttl settle site start <template> <x> <y> <z>  the owner, at a Build Desk of the settlement
//   /ttl settle site upgrade <building n|type> <template>   the owner, at a desk: the next level of a registered building
//   /ttl settle site bom <n|last>                  what the next layer and the rest of the site still need
//   /ttl settle site cancel <n|last>               the owner gives a site up
// Ops: /ttl settle site test <player> stage [k] [n] | day | hold on|off
//      /ttl settle site expect <player> sites <n> | progress <n|last> <pct> | stalled <n|last> yes|no | chest <n|last> <items> |
//                                       frame <n|last> <posts> | level <type> <lvl> | block <x> <y> <z> <id> |
//                                       trystart <template> <x> <y> <z> ok|<reason> | tryupgrade <ref> <template> ok|<reason>
//      (<reason> = the first word of the refusal: template, life2, desk, none, notowner, tier, sites, slots, size, claims,
//      radius, overlap, clear, chest, funds, upgrade, busy, study)
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] site: command refused: ${e}`)
      ctx.source.sendSystemMessage(Text.red(`ttl: ${e}`))
      return 0
    }
  }
  var own = fn => ctx => {
    var p = ctx.source.getPlayerOrException()
    try {
      return fn(ctx, p)
    } catch (e) {
      p.tell(Text.red(String(e).replace(/^[a-z0-9]+: /, '')))
      console.info(`[ttl] site: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var playerNamed = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0].trim().split(/\s+/)[0])

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = playerNamed(s, a[0])
    if (a[1] === 'hold') {
      s.persistentData.putInt(TtlSite.HOLD, a[2] === 'on' ? 1 : 0)
      say(ctx, `site: live stage loop ${a[2] === 'on' ? 'held' : 'running'}`)
      return 1
    }
    var nat = TtlNations.require(s, p)
    if (a[1] === 'stage') {
      var k = TtlSite.request(s, nat.key, Number(a[3] || 0), Number(a[2] || 1))
      say(ctx, `site: ${Number(a[2] || 1)} stage(s) requested for ${k} site(s) of ${nat.rec.name}`)
    } else if (a[1] === 'day') {
      TtlSite.daily(s, nat.key)
      say(ctx, `site: day stages requested for ${nat.rec.name}`)
    } else throw 'settle site test <player> stage [k] [n] | day | hold on|off'
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = playerNamed(s, a[0])
    var what = a[1]
    var want = a[a.length - 1]
    var got
    if (what === 'trystart' || what === 'tryupgrade') {
      try {
        if (what === 'trystart') TtlSite.start(s, p, a[2], a[3], a[4], a[5])
        else TtlSite.upgrade(s, p, a[2], a[3])
        got = 'ok'
      } catch (e) {
        got = reason(e)
        say(ctx, `site ${what}: ${e}`)
      }
    } else if (what === 'block') {
      got = String(s.getLevel(TtlLife.OVERWORLD).getBlock(Number(a[2]), Number(a[3]), Number(a[4])).id)
    } else {
      var nat = TtlNations.require(s, p)
      if (what === 'sites') {
        got = 0
        TtlSettle.of(s, nat.key).forEach(x => { got += TtlSite.open(x).length })
        got = String(got)
      } else if (what === 'level') {
        var best = 0
        TtlSettle.of(s, nat.key).forEach(x => (x.buildings || []).forEach(b => { if (String(b.type) === a[2]) best = Math.max(best, TtlSite.num(b.level, 1)) }))
        got = String(best)
      } else {
        var site = TtlSite.ref(s, nat.key, a[2])
        if (!site) throw `no site ${a[2]} of ${nat.rec.name}`
        if (what === 'progress') got = String(TtlSite.progress(site))
        else if (what === 'stalled') got = site.stall ? 'yes' : 'no'
        else if (what === 'frame') {
          var level = s.getLevel(TtlLife.OVERWORLD)
          got = 0
          ;(site.frame || []).forEach(q => { if (String(level.getBlock(q[0], q[1], q[2]).id) === TtlSite.FENCE) got++ })
          got = String(got)
        } else if (what === 'chest') {
          var be = TtlSite.chestOf(s.getLevel(TtlLife.OVERWORLD), site)
          if (!be) got = 'gone'
          else {
            var c = TtlSite.counts(be)
            got = String(Object.keys(c).reduce((t, k) => t + c[k], 0))
          }
        } else throw 'settle site expect <player> sites|progress|stalled|chest|frame|level|block|trystart|tryupgrade ...'
        if (site.stall) say(ctx, `site #${site.n}: stalled: ${site.stall}`)
      }
    }
    if (got !== want) throw `site: expected ${a.slice(1).join(' ')}, got ${got}`
    say(ctx, `site: ${a.slice(1).join(' ')} as expected (${got})`)
    return 1
  }

  var tplArg = (ctx, p) => {
    var t = TtlSite.tpl(String(Arguments.STRING.getResult(ctx, 'template')))
    if (!t) throw `template: no template (${TtlSite.templates().map(x => x.id).join(', ')})`
    return t
  }
  var xyz = ctx => ['x', 'y', 'z'].map(k => Number(Arguments.INTEGER.getResult(ctx, k)))
  var withXyz = fn => Commands.argument('template', Arguments.STRING.create(event))
    .then(Commands.argument('x', Arguments.INTEGER.create(event)).then(Commands.argument('y', Arguments.INTEGER.create(event))
      .then(Commands.argument('z', Arguments.INTEGER.create(event)).executes(own(fn)))))

  event.register(Commands.literal('ttl')
    .then(Commands.literal('settle')
      .then(Commands.literal('templates').executes(own((ctx, p) => {
        TtlSite.templateLines().forEach(l => p.tell(Text.of(l)))
        return 1
      })))
      .then(Commands.literal('site')
        .executes(own((ctx, p) => {
          var nat = TtlNations.require(server(ctx), p)
          var l = TtlSite.lines(server(ctx), nat.key)
          if (!l.length) p.tell(Text.gray('No construction site is open. At a Build Desk: /ttl settle templates, /ttl settle site start <template> <x> <y> <z>.'))
          l.forEach(x => p.tell(Text.of(x.trim())))
          return 1
        }))
        .then(Commands.literal('preview').then(withXyz((ctx, p) => {
          var c = xyz(ctx)
          var b = TtlSite.preview(server(ctx), p, tplArg(ctx, p), c[0], c[1], c[2])
          p.tell(Text.gray(`The outline of the box ${b.join(' ')} shows for ${TtlSite.num(TtlSite.conf().preview_seconds, 30)} s.`))
          return 1
        })))
        .then(Commands.literal('start').then(withXyz((ctx, p) => {
          var c = xyz(ctx)
          TtlSite.start(server(ctx), p, tplArg(ctx, p).id, c[0], c[1], c[2])
          return 1
        })))
        .then(Commands.literal('upgrade').then(Commands.argument('building', Arguments.STRING.create(event)).then(Commands.argument('template', Arguments.STRING.create(event))
          .executes(own((ctx, p) => {
            TtlSite.upgrade(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'building')), tplArg(ctx, p).id)
            return 1
          })))))
        .then(Commands.literal('bom').then(Commands.argument('n', Arguments.STRING.create(event)).executes(own((ctx, p) => {
          var nat = TtlNations.require(server(ctx), p)
          TtlSite.bomLines(server(ctx), nat.key, String(Arguments.STRING.getResult(ctx, 'n'))).forEach(l => p.tell(Text.of(l)))
          return 1
        }))))
        .then(Commands.literal('cancel').then(Commands.argument('n', Arguments.STRING.create(event)).executes(own((ctx, p) => {
          var x = TtlSite.cancel(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'n')))
          p.tell(Text.gray(`Site #${x.n} given up: what stands stays, the Site Chest keeps its contents.`))
          return 1
        }))))
        .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
        .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))))
})

// GD-T13c (nations/duties.js): this package owns the duty `supply_site`: an open site stalled for materials, done when its Site
// Chest holds the next layer's materials.
if (typeof TtlDuties !== 'undefined') {
  TtlDuties.trigger('supply_site', {
    open: (server, key) => {
      var out = []
      TtlSettle.of(server, key).forEach(s => TtlSite.open(s).forEach(x => { if (/^needs /.test(String(x.stall || ''))) out.push({ ref: String(x.n), what: `site #${x.n} (${(TtlSite.tpl(x.tpl) || { title: x.tpl }).title}) ${x.stall}` }) }))
      return out
    },
    done: (server, key, row) => TtlSite.supplied(server, key, Number(row.ref))
  })
}
