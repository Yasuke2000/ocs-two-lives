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
//   keys      every server persistentData key `ttl.*` (a compound's strings counted one by one too) and every online soul's
//             player keys `ttl.*`: each at most 256 kB (LIMIT, UTF-8). Lists the largest.
//   errors    logs/latest.log since the mark (else since the server started): no `[ttl]` line at ERROR level and no other
//             KubeJS script error. Shows the first ones.
// `/ttl audit` runs them all and returns 0 when one fails. `/ttl audit mark` stores the window start (econ counters, the log
// line) in server persistentData `ttl.audit.mark`; `/ttl audit mark clear` drops it. Nothing else is written.
const TtlAudit = {
  MARK: 'ttl.audit.mark',
  LIMIT: 262144,
  TARGET: 0.8,
  PARTS: ['subs', 'entities', 'econ', 'keys', 'errors'],

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  mark(server) {
    try {
      var raw = String(server.persistentData.getString(this.MARK) || '')
      return raw ? JSON.parse(raw) : null
    } catch (e) {
      return null
    }
  },

  setMark(server) {
    var d = TtlEcon.load(server)
    TtlEcon.save(server, d)
    var m = { at: Date.now(), week: d.week, faucet: Number(d.faucet), sink: Number(d.sink), by: d.by || {}, line: this.logLines(server).n }
    server.persistentData.putString(this.MARK, JSON.stringify(m))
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

  bytes(s) {
    var str = String(s)
    var wide = str.replace(/[\x00-\x7f]/g, '').length
    return str.length + wide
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

  // [{key, bytes}] of a CompoundTag's ttl.* keys; a compound's strings are listed one by one as key/sub too.
  sizes(tag, prefix, where) {
    var out = []
    var self = this
    var it = tag.getAllKeys().iterator()
    while (it.hasNext()) {
      var k = String(it.next())
      if (prefix && k.indexOf(prefix) !== 0) continue
      var type = Number(tag.getTagType(k))
      if (type === 8) out.push({ key: `${where}${k}`, bytes: self.bytes(tag.getString(k)) })
      else if (type === 10) {
        var c = tag.getCompound(k)
        var total = 0
        var it2 = c.getAllKeys().iterator()
        while (it2.hasNext()) {
          var k2 = String(it2.next())
          var b = Number(c.getTagType(k2)) === 8 ? self.bytes(c.getString(k2)) : self.bytes(String(c.get(k2)))
          total += b
          out.push({ key: `${where}${k}/${k2}`, bytes: b, sub: true })
        }
        out.push({ key: `${where}${k}`, bytes: total, compound: true })
      } else out.push({ key: `${where}${k}`, bytes: self.bytes(String(tag.get(k))) })
    }
    return out
  },

  keys(server) {
    var rows = this.sizes(server.persistentData, 'ttl.', '')
    var self = this
    server.getPlayerList().getPlayers().forEach(p => {
      try {
        self.sizes(p.persistentData, 'ttl.', `${p.username}:`).forEach(r => rows.push(r))
      } catch (e) {
        console.warn(`[ttl] audit: player keys of ${p.username} unreadable: ${e}`)
      }
    })
    var single = rows.filter(r => !r.compound)
    var over = single.filter(r => r.bytes > this.LIMIT)
    var total = 0
    rows.filter(r => !r.sub).forEach(r => { total += r.bytes })
    var top = rows.filter(r => !r.sub).sort((a, b) => b.bytes - a.bytes).slice(0, 5).map(r => `${r.key} ${self.kb(r.bytes)}${r.compound ? ' (compound)' : ''}`)
    var text = `${rows.filter(r => !r.sub).length} keys (${this.kb(total)} in all), each at most ${this.kb(this.LIMIT)} · largest: ${top.join(', ')}` +
      `${over.length ? ` · over: ${over.map(r => `${r.key} ${self.kb(r.bytes)}`).join(', ')}` : ''}`
    return this.line('keys', !over.length, text)
  },

  // ---- errors ------------------------------------------------------------------------------------------------------------

  // {n, ttl: [lines], script: [lines]} of logs/latest.log from line `from` on (counted only when from >= 0).
  logLines(server, from) {
    var out = { n: 0, ttl: [], script: [] }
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
    var show = r.ttl.concat(r.script).slice(0, 3).map(cut)
    var text = `${m ? `since the mark (line ${from})` : 'since the server started'}, ${r.n - from} log lines: ${r.ttl.length} [ttl] errors, ${r.script.length} other KubeJS errors` +
      `${show.length ? ` · first: ${show.join(' | ')}` : ''}`
    return this.line('errors', !r.ttl.length && !r.script.length, text)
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
        return self.line(p, false, `no audit part ${p} (${self.PARTS.join(', ')})`)
      } catch (e) {
        return self.line(p, false, `the audit itself failed: ${e}`)
      }
    })
  }
}

// Ops: /ttl audit                  every part (subs, entities, econ, keys, errors)
//      /ttl audit <part>           one part: subs | entities | econ | keys | errors
//      /ttl audit mark [clear]     start (or drop) the window the econ and errors parts count from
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
  event.register(Commands.literal('ttl').then(node))
})
