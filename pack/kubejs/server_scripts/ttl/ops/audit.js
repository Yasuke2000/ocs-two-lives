// priority: 1
// The audit (GD-Q1, world/build/GRAND_DESIGN.md §5.3 Wave 7 and §5.4 tier 5, the wave gate): one ops command that says
// whether the server's state is sound. Every part prints one line, "audit <part>: ok · ..." or "ttl: audit <part> FAIL · ..."
// (the test runner counts "ttl: " lines as failures), and logs the same line as `[ttl] audit: ...` (info, never an error).
//   subs      the roster (server ttl.subs): records, awake records per soul against its retinue ([caps] retinue, the General
//             office's), awake records server-wide against [caps] server_awake, awake records of souls offline longer than
//             [stow] offline_minutes + 2 (auto-stow missed), and in the loaded world: ttl.sub entities with no awake record
//             (orphans) and ttl.sid.<id> tags on more than one entity (duplicates).
//   entities  loaded entities with a ttl tag, per kind against its cap: subordinates (ttl.sub, [caps] server_awake), the legion
//             (ttl.legion, necro.toml [legion] server_cap), enemies (ttl.enemy, enemies.toml [settings] max_total), hybrid
//             fight units (ttl.hybrid: none without an open fight, at most (garrison_live + 12) per open fight), envoys
//             (ttl.notice.envoy, at most one per nation), specialists (ttl.specialist, at most the masters on record); the
//             other ttl-tagged entities are counted for the record.
//   econ      the faucet/sink counters (server ttl.econ.mint, economy/sinks.js): sinks >= 80% of faucets (TARGET), staff
//             tools (`/ttl econ give|take`, reason `staff`) left out of both sides; since the mark when one is set (`/ttl
//             audit mark`), else the current economy week. Lists the biggest reasons on each side.
//   keys      every server persistentData key `ttl.*` and every online soul's player keys `ttl.*`, counted the way they are
//             saved: every NBT string actually stored (a plain value, each TtlStore chunk, the strings inside containers such
//             as ttl.subs) at most TtlStore.LIMIT bytes of modified UTF-8 (writeUTF's hard limit is 65,535: a longer string
//             is saved EMPTY), else FAIL. Reports each key's logical size (what a reader gets), the chunked keys with their
//             chunk counts and the largest; a logical value over TtlStore.CAP (1 MB) is a growth warning (still ok).
//   errors    logs/latest.log since the mark (else since the server started): no `[ttl]` line at ERROR level, no other
//             KubeJS script error and no "[net.minecraft.Util/]: Failed to write NBT String" (data loss on save). Shows the
//             first ones.
//   notice    the World's Notice records (server ttl.notice, notice/notice.js; GRAND_DESIGN §5.1 GD-Q1): every nation's tier
//             within 0 .. the server's max tier (5 only after tier5_milestone), its heat not negative, at most one open or
//             queued envoy of a kind, no queued reaction older than [limits] queue_days + 1 day and no open envoy more than a
//             day past its answer deadline (the step or the poll missed it). Records of nations that no longer exist are
//             counted (ok: the next step forgets them).
//   req       the Standing Requests (quests/requests.js): the boards were rolled within 2 world days (when any market has
//             orders), every board market is a market.toml market, no market coffer below 0, and for every online soul: city
//             orders held within [limits] held.city, paid city orders today within paid_per_day.city + the unpaid ones (never
//             more paid than the cap) and coins this week within weekly_coin_cap.
// `/ttl audit` runs them all and returns 0 when one fails. `/ttl audit mark` stores the window start (econ counters, the log
// line) in server persistentData `ttl.audit.mark`; `/ttl audit mark clear` drops it. Nothing else is written.
const TtlAudit = {
  MARK: 'ttl.audit.mark',
  TARGET: 0.8,
  PARTS: ['subs', 'entities', 'econ', 'keys', 'errors', 'notice', 'req'],

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  mark(server) {
    try {
      var raw = TtlStore.getRaw(server.persistentData, this.MARK)
      return raw ? JSON.parse(raw) : null
    } catch (e) {
      return null
    }
  },

  setMark(server) {
    var d = TtlEcon.load(server)
    TtlEcon.save(server, d)
    var m = { at: Date.now(), week: d.week, faucet: Number(d.faucet), sink: Number(d.sink), by: d.by || {}, line: this.logLines(server).n }
    TtlStore.putJSON(server.persistentData, this.MARK, m)
    return m
  },

  clearMark(server) {
    server.persistentData.remove(this.MARK)
  },

  // ---- helpers -----------------------------------------------------------------------------------------------------------

  levels(server) {
    var out = []
    var it = server.getAllLevels().iterator()
    while (it.hasNext()) out.push(it.next())
    return out
  },

  tagsOf(e) {
    var out = []
    try {
      var it = e.getTags().iterator()
      while (it.hasNext()) out.push(String(it.next()))
    } catch (err) {
      // no tags
    }
    return out
  },

  // Every loaded entity with a ttl tag: [{tags, type, dim}].
  tagged(server) {
    var out = []
    var self = this
    this.levels(server).forEach(level => {
      var dim = String(level.dimension)
      level.getEntities().forEach(e => {
        var tags = self.tagsOf(e)
        if (tags.some(t => t.indexOf('ttl') === 0)) out.push({ tags: tags, type: String(e.type), dim: dim, at: [Math.floor(e.getX()), Math.floor(e.getY()), Math.floor(e.getZ())] })
      })
    })
    return out
  },

  kb(n) {
    return `${Math.round(Number(n) / 102.4) / 10} kB`
  },

  line(part, ok, text) {
    return { part: part, ok: !!ok, text: `${ok ? '' : 'ttl: '}audit ${part}${ok ? ': ok' : ' FAIL'} · ${text}` }
  },

  // ---- subs --------------------------------------------------------------------------------------------------------------

  subs(server, tagged) {
    var c = (TtlData.subs || {}).caps || {}
    var stow = (TtlData.subs || {}).stow || {}
    var cap = this.num(c.server_awake, 40)
    var base = this.num(c.retinue, 4)
    var owners = TtlSub.owners(server)
    var records = 0
    var awake = 0
    var over = []
    var stale = []
    var awakeIds = {}
    var self = this
    var offMin = this.num(stow.offline_minutes, 5) + 2
    owners.forEach(o => {
      var list = TtlSub.list(server, o)
      records += list.length
      var n = TtlSub.awakeOf(server, o)
      awake += n
      list.forEach(x => { if (x.st === 'awake') awakeIds[String(x.id)] = o })
      var p = TtlSub.online(server, o)
      var ret = p ? TtlSub.retinueOf(server, p) : Math.max(base, self.num(c.retinue_general, 6))
      if (n > ret) over.push(`${TtlNations.nameOfId(server, o)} ${n}/${ret}`)
      if (!p && n > 0) {
        var seen = Number(TtlSub.seenOff[o] || 0)
        if (seen && Date.now() - seen > offMin * 60000) stale.push(`${TtlNations.nameOfId(server, o)} ${n}`)
      }
    })
    var ents = tagged.filter(x => x.tags.indexOf(TtlSub.TAG) >= 0)
    var sidCount = {}
    var orphans = 0
    var seen = []
    ents.forEach(x => {
      var sid = x.tags.filter(t => t.indexOf('ttl.sid.') === 0)[0]
      var id = sid ? sid.substring(8) : ''
      if (id) sidCount[id] = (sidCount[id] || 0) + 1
      if (!id || !awakeIds[id]) {
        orphans++
        if (seen.length < 3) seen.push(`${x.type} #${id || '?'} at ${x.at.join(' ')} (${x.dim}; ${x.tags.filter(t => t.indexOf('ttl') === 0).join(',')})`)
      }
    })
    var dups = Object.keys(sidCount).filter(id => sidCount[id] > 1)
    var ok = awake <= cap && !over.length && !stale.length && !orphans && !dups.length
    var text = `${records} records of ${owners.length} souls, ${awake} awake (cap ${cap}), ${ents.length} loaded entities, orphans ${orphans}, duplicates ${dups.length}` +
      `${seen.length ? ` (${seen.join('; ')})` : ''}${over.length ? `, over the retinue: ${over.join(', ')}` : ''}${stale.length ? `, awake while offline: ${stale.join(', ')}` : ''}${dups.length ? ` (ids ${dups.join(', ')})` : ''}`
    return this.line('subs', ok, text)
  },

  // ---- entities ----------------------------------------------------------------------------------------------------------

  entities(server, tagged) {
    var count = tag => tagged.filter(x => x.tags.indexOf(tag) >= 0).length
    var subsCap = this.num(((TtlData.subs || {}).caps || {}).server_awake, 40)
    var legionCap = this.num(((TtlData.necro || {}).legion || {}).server_cap, 60)
    var enemyCap = this.num(((TtlData.enemies || {}).settings || {}).max_total, 24)
    var openFights = 0
    try {
      openFights = TtlHybrid.load(server).list.filter(f => f.state === 'open').length
    } catch (e) {
      openFights = 0
    }
    var live = this.num(((TtlData.battle || {}).hybrid || {}).garrison_live, this.num(((TtlData.subs || {}).caps || {}).garrison_live, 6))
    var nations = Object.keys(TtlNations.all(server)).length
    var masters = 0
    try {
      var all = TtlSettle.readAll(server)
      Object.keys(all).forEach(k => (all[k].list || []).forEach(s => { masters += (s.specialists || []).filter(sp => sp.st !== 'gone').length }))
    } catch (e) {
      masters = 0
    }
    var rows = [
      { id: 'subordinates', tag: 'ttl.sub', cap: subsCap },
      { id: 'legion', tag: 'ttl.legion', cap: legionCap },
      { id: 'enemies', tag: 'ttl.enemy', cap: enemyCap },
      { id: 'hybrid', tag: 'ttl.hybrid', cap: openFights * (live + 12) },
      { id: 'envoys', tag: 'ttl.notice.envoy', cap: nations },
      { id: 'specialists', tag: 'ttl.specialist', cap: masters }
    ]
    var bad = []
    var parts = rows.map(r => {
      var n = count(r.tag)
      if (n > r.cap) bad.push(`${r.id} ${n} > ${r.cap}`)
      return `${r.id} ${n}/${r.cap}`
    })
    var known = rows.map(r => r.tag)
    var other = {}
    tagged.forEach(x => {
      if (x.tags.some(t => known.indexOf(t) >= 0)) return
      var t = x.tags.filter(t => t.indexOf('ttl') === 0).sort()[0]
      var k = String(t).split('.').slice(0, 2).join('.')
      other[k] = (other[k] || 0) + 1
    })
    var others = Object.keys(other).sort((a, b) => other[b] - other[a]).slice(0, 6).map(k => `${k} ${other[k]}`)
    var text = `${tagged.length} ttl-tagged loaded entities · ${parts.join(', ')}${others.length ? ` · other: ${others.join(', ')}` : ''}${bad.length ? ` · over: ${bad.join(', ')}` : ''}`
    return this.line('entities', !bad.length, text)
  },

  // ---- econ --------------------------------------------------------------------------------------------------------------

  econ(server) {
    var d = TtlEcon.load(server)
    var m = this.mark(server)
    var since = 'this week'
    var by = {}
    var f = Number(d.faucet)
    var s = Number(d.sink)
    Object.keys(d.by || {}).forEach(k => { by[k] = Number(d.by[k]) })
    var rolled = false
    if (m && m.week === d.week) {
      f -= Number(m.faucet || 0)
      s -= Number(m.sink || 0)
      Object.keys(m.by || {}).forEach(k => { by[k] = Number(by[k] || 0) - Number(m.by[k]) })
      since = `since the mark (${Math.round((Date.now() - Number(m.at)) / 60000)} min)`
    } else if (m) {
      rolled = true
      since = `this week (the economy week rolled since the mark of ${m.week})`
    }
    var staffF = Number(by['faucet:staff'] || 0)
    var staffS = Number(by['sink:staff'] || 0)
    f -= staffF
    s -= staffS
    var ratio = f > 0 ? s / f : 1
    var ok = f <= 0 || s >= this.TARGET * f
    var top = kind => Object.keys(by).filter(k => k.indexOf(kind + ':') === 0 && k !== `${kind}:staff` && by[k] !== 0)
      .sort((a, b) => Math.abs(by[b]) - Math.abs(by[a])).slice(0, 5).map(k => `${k.substring(kind.length + 1)} ${by[k]}`)
    var text = `${since}: faucets ${f} bronze, sinks ${s} bronze, sinks ${f > 0 ? Math.round(ratio * 100) : 100}% of faucets (target >= ${Math.round(this.TARGET * 100)}%)` +
      ` · staff left out: +${staffF} / -${staffS} · faucets: ${top('faucet').join(', ') || 'none'} · sinks: ${top('sink').join(', ') || 'none'}${rolled ? ' · (week rolled)' : ''}`
    return this.line('econ', ok, text)
  },

  // ---- keys --------------------------------------------------------------------------------------------------------------

  // Rows of a CompoundTag's ttl.* keys: {key, bytes (logical: the value a reader gets), chunks (TtlStore chunks; 1 for a
  // plain string, 0 for other tags), compound (a container such as ttl.subs: its children are rows too, key/child)}.
  // Every NBT string stored on the way (plain values, TtlStore chunks, strings inside containers) lands in `strings` as
  // {key, bytes}: those are what writeUTF has to fit.
  sizes(tag, prefix, where, strings, depth) {
    var out = []
    var self = this
    var it = tag.getAllKeys().iterator()
    var keys = []
    while (it.hasNext()) keys.push(String(it.next()))
    keys.forEach(k => {
      if (prefix && k.indexOf(prefix) !== 0) return
      var name = `${where}${k}`
      var type = Number(tag.getTagType(k))
      if (type === 8) {
        var b = TtlStore.bytes(tag.getString(k))
        strings.push({ key: name, bytes: b })
        out.push({ key: name, bytes: b, chunks: 1 })
      } else if (type === 10 && TtlStore.isChunked(tag, k)) {
        var info = TtlStore.info(tag, k)
        var c = tag.getCompound(k)
        for (var i = 0; i < info.chunks; i++) strings.push({ key: `${name}#${i}`, bytes: TtlStore.bytes(c.getString(`c${i}`)) })
        out.push({ key: name, bytes: info.bytes, chunks: info.chunks })
      } else if (type === 10 && depth < 4) {
        var sub = self.sizes(tag.getCompound(k), '', `${name}/`, strings, depth + 1)
        var total = 0
        sub.forEach(r => {
          if (!r.compound) total += r.bytes
          r.sub = true
          out.push(r)
        })
        out.push({ key: name, bytes: total, chunks: 0, compound: true })
      } else {
        out.push({ key: name, bytes: TtlStore.bytes(String(tag.get(k))), chunks: 0 })
      }
    })
    return out
  },

  keys(server) {
    var strings = []
    var rows = this.sizes(server.persistentData, 'ttl.', '', strings, 0)
    var self = this
    server.getPlayerList().getPlayers().forEach(p => {
      try {
        self.sizes(p.persistentData, 'ttl.', `${p.username}:`, strings, 0).forEach(r => rows.push(r))
      } catch (e) {
        console.warn(`[ttl] audit: player keys of ${p.username} unreadable: ${e}`)
      }
    })
    var limit = TtlStore.LIMIT
    var over = strings.filter(s => s.bytes > limit)
    var top = rows.filter(r => !r.sub)
    var total = 0
    top.forEach(r => { if (!r.compound) total += r.bytes })
    var values = rows.filter(r => !r.compound)
    var chunked = values.filter(r => r.chunks > 1)
    var growth = values.filter(r => r.bytes > TtlStore.CAP)
    var biggest = 0
    strings.forEach(s => { if (s.bytes > biggest) biggest = s.bytes })
    var largest = values.slice().sort((a, b) => b.bytes - a.bytes).slice(0, 5)
      .map(r => `${r.key} ${self.kb(r.bytes)}${r.chunks > 1 ? ` (${r.chunks} chunks)` : ''}`)
    if (growth.length) console.warn(`[ttl] audit: keys over ${this.kb(TtlStore.CAP)} (growth): ${growth.map(r => `${r.key} ${self.kb(r.bytes)}`).join(', ')}`)
    var text = `${top.length} keys (${this.kb(total)} in all), ${strings.length} stored strings, each at most ${this.kb(limit)} (largest ${this.kb(biggest)})` +
      ` · chunked: ${chunked.length ? chunked.map(r => `${r.key} ${r.chunks}`).join(', ') : 'none'} · largest: ${largest.join(', ')}` +
      `${growth.length ? ` · growth warning (over ${this.kb(TtlStore.CAP)}): ${growth.map(r => `${r.key} ${self.kb(r.bytes)}`).join(', ')}` : ''}` +
      `${over.length ? ` · over: ${over.map(s => `${s.key} ${self.kb(s.bytes)}`).join(', ')}` : ''}`
    return this.line('keys', !over.length, text)
  },

  // ---- errors ------------------------------------------------------------------------------------------------------------

  // {n, ttl: [lines], script: [lines], nbt: [lines]} of logs/latest.log from line `from` on (counted only when from >= 0).
  // nbt: Minecraft's "[net.minecraft.Util/]: Failed to write NBT String" (a string over 65,535 bytes, saved EMPTY: data loss).
  logLines(server, from) {
    var out = { n: 0, ttl: [], script: [], nbt: [] }
    var it = null
    try {
      var FU = Java.loadClass('org.apache.commons.io.FileUtils')
      var f = server.getServerDirectory().resolve('logs/latest.log').toFile()
      it = FU.lineIterator(f, 'UTF-8')
      var start = from === undefined ? -1 : Number(from)
      while (it.hasNext()) {
        var l = String(it.nextLine())
        out.n++
        if (start < 0 || out.n <= start) continue
        if (l.indexOf('/ERROR]') < 0) continue
        if (l.indexOf('[ttl]') >= 0) out.ttl.push(l)
        else if (l.indexOf('[KubeJS Server/]') >= 0) out.script.push(l)
        else if (l.indexOf('Failed to write NBT String') >= 0) out.nbt.push(l)
      }
    } catch (e) {
      out.err = String(e)
    } finally {
      try {
        if (it) it.close()
      } catch (e2) {
        // closed
      }
    }
    return out
  },

  errors(server) {
    var m = this.mark(server)
    var from = m ? Number(m.line || 0) : 0
    var r = this.logLines(server, from)
    if (r.err) return this.line('errors', false, `logs/latest.log unreadable: ${r.err}`)
    if (m && r.n < from) {
      from = 0
      r = this.logLines(server, 0)
    }
    var cut = l => l.replace(/^\[[^\]]*\] \[[^\]]*\] \[[^\]]*\]: /, '').slice(0, 160)
    var show = r.nbt.slice(0, 1).concat(r.ttl).concat(r.script).slice(0, 3).map(cut)
    var text = `${m ? `since the mark (line ${from})` : 'since the server started'}, ${r.n - from} log lines: ${r.ttl.length} [ttl] errors, ${r.script.length} other KubeJS errors, ` +
      `${r.nbt.length} NBT strings too long to save${show.length ? ` · first: ${show.join(' | ')}` : ''}`
    return this.line('errors', !r.ttl.length && !r.script.length && !r.nbt.length, text)
  },

  // ---- notice (GD-T12a/b) ----------------------------------------------------------------------------------------------

  notice(server) {
    if (typeof TtlNotice === 'undefined') return this.line('notice', true, 'the World\'s Notice is not loaded')
    var all = TtlNotice.peek(server)
    var nations = TtlNotice.nations(server)
    var max = TtlNotice.maxTier(server)
    var lim = TtlNotice.part('limits') || {}
    var qdays = this.num(lim.queue_days, 14) + 1
    var now = Date.now()
    var D = 86400000
    var bad = []
    var n = 0
    var orphans = 0
    var envoys = 0
    var queued = 0
    Object.keys(all).forEach(key => {
      var r = all[key] || {}
      if (!nations[key]) {
        orphans++
        return
      }
      n++
      var name = TtlNotice.nameOf(server, key)
      var t = Number(r.tier || 0)
      if (!(t >= 0 && t <= max)) bad.push(`${name} tier ${t} (max ${max})`)
      if (Number(r.h || 0) < 0) bad.push(`${name} heat ${r.h}`)
      var live = {}
      ;(r.ev || []).forEach(e => {
        if (e.state === 'queued') {
          queued++
          if (now - Number(e.at || now) > qdays * D) bad.push(`${name} ${e.kind} queued ${Math.floor((now - Number(e.at)) / D)} days`)
        }
        if (e.env && (e.state === 'queued' || e.state === 'open')) {
          envoys++
          live[e.kind] = (live[e.kind] || 0) + 1
          if (e.state === 'open' && e.until && now - Number(e.until) > D) bad.push(`${name} ${e.kind} envoy ${Math.floor((now - Number(e.until)) / D)} days past its answer`)
        }
      })
      Object.keys(live).forEach(k => { if (live[k] > 1) bad.push(`${name} ${live[k]} ${k} envoys`) })
    })
    var text = `${n} nation records, ${envoys} envoys waiting, ${queued} queued reactions, max tier ${max}${orphans ? `, ${orphans} records of gone nations` : ''}${bad.length ? ` · ${bad.slice(0, 5).join('; ')}` : ''}`
    return this.line('notice', !bad.length, text)
  },

  // ---- req (GD-T13a) -----------------------------------------------------------------------------------------------------

  req(server) {
    if (typeof TtlReq === 'undefined') return this.line('req', true, 'Standing Requests are not loaded')
    var bad = []
    var b = TtlReq.board(server)
    var markets = ((TtlData.market || {}).market || []).map(m => String(m.id))
    var city = b.city || {}
    var withRows = Object.keys(city).filter(m => (city[m].daily || []).some(x => x) || city[m].drive)
    Object.keys(city).forEach(m => { if (markets.indexOf(String(m)) < 0) bad.push(`board market ${m} is not in market.toml`) })
    var day = TtlReq.day()
    if (withRows.length && !(Number(b.day) >= day - 2)) bad.push(`boards last rolled on day ${b.day} (today ${day})`)
    var coffers = typeof TtlMarket !== 'undefined' ? TtlMarket.read(server).coffer || {} : {}
    Object.keys(coffers).forEach(m => { if (Number(coffers[m]) < 0) bad.push(`${m} coffer ${coffers[m]}`) })
    var souls = 0
    server.getPlayerList().getPlayers().forEach(p => {
      var c = TtlReq.caps(p)
      souls++
      if (c.held > c.heldMax) bad.push(`${p.username} holds ${c.held} city orders (max ${c.heldMax})`)
      if (c.coins > c.coinCap) bad.push(`${p.username} earned ${c.coins} bronze this week (cap ${c.coinCap})`)
      if (c.paidToday > c.paidMax) bad.push(`${p.username} was paid ${c.paidToday} city orders today (max ${c.paidMax})`)
    })
    var rows = withRows.reduce((s2, m) => s2 + (city[m].daily || []).filter(x => x).length, 0)
    var text = `boards of day ${b.day}: ${withRows.length} markets, ${rows} daily orders; ${souls} online souls within their caps${bad.length ? ` · ${bad.slice(0, 5).join('; ')}` : ''}`
    return this.line('req', !bad.length, text)
  },

  // ---- all ---------------------------------------------------------------------------------------------------------------

  run(server, parts) {
    var tagged = null
    var self = this
    var getTagged = () => {
      if (!tagged) tagged = self.tagged(server)
      return tagged
    }
    return parts.map(p => {
      try {
        if (p === 'subs') return self.subs(server, getTagged())
        if (p === 'entities') return self.entities(server, getTagged())
        if (p === 'econ') return self.econ(server)
        if (p === 'keys') return self.keys(server)
        if (p === 'errors') return self.errors(server)
        if (p === 'notice') return self.notice(server)
        if (p === 'req') return self.req(server)
        return self.line(p, false, `no audit part ${p} (${self.PARTS.join(', ')})`)
      } catch (e) {
        return self.line(p, false, `the audit itself failed: ${e}`)
      }
    })
  }
}

// Ops: /ttl audit                  every part (subs, entities, econ, keys, errors, notice, req)
//      /ttl audit <part>           one part: subs | entities | econ | keys | errors | notice | req
//      /ttl audit mark [clear]     start (or drop) the window the econ and errors parts count from
//      /ttl audit expect <part> ok|fail   test hook: assert one part's verdict without printing its FAIL line
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var ops = src => src.hasPermission(2)
  var report = (ctx, parts) => {
    var server = ctx.source.getServer()
    var t0 = Date.now()
    var lines = TtlAudit.run(server, parts)
    var bad = 0
    lines.forEach(l => {
      if (!l.ok) bad++
      ctx.source.sendSystemMessage(l.ok ? Text.green(l.text) : Text.red(l.text))
      console.info(`[ttl] audit: ${l.text.replace(/^ttl: /, '')}`)
    })
    if (parts.length > 1) {
      var sum = `audit: ${lines.length - bad} of ${lines.length} parts ok (${Date.now() - t0} ms)`
      ctx.source.sendSystemMessage(bad ? Text.red(`ttl: ${sum}`) : Text.green(sum))
    }
    return bad ? 0 : 1
  }
  var node = Commands.literal('audit').requires(ops)
    .executes(ctx => report(ctx, TtlAudit.PARTS))
    .then(Commands.literal('mark')
      .executes(ctx => {
        var m = TtlAudit.setMark(ctx.source.getServer())
        ctx.source.sendSystemMessage(Text.of(`audit: mark set (econ week ${m.week}: faucet ${m.faucet}, sink ${m.sink}; log line ${m.line})`))
        console.info(`[ttl] audit: mark set at log line ${m.line}`)
        return 1
      })
      .then(Commands.literal('clear').executes(ctx => {
        TtlAudit.clearMark(ctx.source.getServer())
        ctx.source.sendSystemMessage(Text.of('audit: mark cleared'))
        return 1
      })))
    .then(Commands.literal('subs').executes(ctx => report(ctx, ['subs'])))
    .then(Commands.literal('entities').executes(ctx => report(ctx, ['entities'])))
    .then(Commands.literal('econ').executes(ctx => report(ctx, ['econ'])))
    .then(Commands.literal('keys').executes(ctx => report(ctx, ['keys'])))
    .then(Commands.literal('errors').executes(ctx => report(ctx, ['errors'])))
    .then(Commands.literal('expect').then(Commands.argument('part', Arguments.STRING.create(event)).then(Commands.argument('want', Arguments.STRING.create(event)).executes(ctx => {
      // test hook: `ttl audit expect <part> ok|fail` (a FAIL that a test provokes on purpose must not print "ttl: ")
      var part = String(Arguments.STRING.getResult(ctx, 'part'))
      var want = String(Arguments.STRING.getResult(ctx, 'want'))
      var l = TtlAudit.run(ctx.source.getServer(), [part])[0]
      var got = l.ok ? 'ok' : 'fail'
      if (got !== want) {
        ctx.source.sendSystemMessage(Text.red(`ttl: audit ${part}: expected ${want}, got ${got} (${l.text.replace(/^ttl: /, '')})`))
        return 0
      }
      ctx.source.sendSystemMessage(Text.green(`audit ${part}: ${got} as expected`))
      return 1
    }))))
    .then(Commands.literal('notice').executes(ctx => report(ctx, ['notice'])))
    .then(Commands.literal('req').executes(ctx => report(ctx, ['req'])))
  event.register(Commands.literal('ttl').then(node))
})
