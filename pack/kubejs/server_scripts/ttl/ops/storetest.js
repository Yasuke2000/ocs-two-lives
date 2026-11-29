// priority: 1
// Test hooks for TtlStore (store.js): long JSON strings are chunked so a save never drops them (writeUTF's 65,535-byte limit).
// Only keys under `ttl.store.test` are touched. Used by tests/ingame/store.rcon and store_a/store_b.rcon (restart pair).
//   /ttl ops store fill <key> <kb> <seed> [player <name>]   write a generated JSON array of about <kb> kB (modified UTF-8) with
//                                                           non-ASCII text (umlauts, § codes, CJK, an astral symbol)
//   /ttl ops store legacy <key> [player <name>]             write a plain string the old way (tag.putString), as an older
//                                                           script did
//   /ttl ops store clear <key> [player <name>]              remove the key
//   /ttl ops store show <key> [player <name>]               kind, logical bytes, chunks, largest stored string
//   /ttl ops store mark                                     remember the log line ("nbtlog" counts from there)
//   /ttl ops store expect <key> <what> ... [player <name>]  "ttl: ..." on failure:
//        kind plain|chunked|none · equal <kb> <seed> (the value reads back exactly) · legacy (the legacy string reads back)
//        · chunks <n> · minchunks <n> · stale <n> (keys in the chunk compound beyond marker, n, len and c0..c(n-1)) ·
//        maxchunk (every stored string <= TtlStore.LIMIT bytes) · disk equal <kb> <seed> | disk legacy | disk kind <k>
//        (read back from the saved file: world/kubejs_persistent_data.nbt after `save-all flush`, or the player's
//        playerdata/<uuid>.dat after the player left)
//   /ttl ops store nbtlog <n>                               <n> "Failed to write NBT String" lines since `mark` (0 expected)
//   /ttl ops store where                                    the world and playerdata paths the disk checks read
// Server persistentData: ttl.store.test.* (test values), ttl.store.test.mark (int: the log line), ttl.store.test.who (JSON
// {name: uuid}: players filled, for the disk check after they leave).
const TtlStoreTest = {
  PREFIX: 'ttl.store.test',
  MARK: 'ttl.store.test.mark',
  WHO: 'ttl.store.test.who',
  LEGACY: '{"legacy":"Grüße aus Tempest §6Rimuru§r 日本語","n":[1,2,3]}',
  WORDS: ['Grüße', 'Rimuru', '§6Tempest§r', 'Veldora', '日本語', 'Ŝalom', 'naïve', 'Œuvre', 'Δelta', '🜂', 'goblin', 'direwolf',
    'orc', 'lizardman', 'Shuna', 'Benimaru', 'Ranga', 'Gobta'],

  // A deterministic JSON array of about kb kB (modified UTF-8 bytes once stringified).
  gen(kb, seed) {
    var out = []
    var x = (Number(seed) * 7919 + 1) % 2147483647
    var size = 2
    var i = 0
    var target = Number(kb) * 1024
    while (size < target) {
      x = (x * 48271) % 2147483647
      var w = this.WORDS
      var row = { i: i++, t: `${w[x % w.length]} ${w[Math.floor(x / 64) % w.length]} ${w[Math.floor(x / 4096) % w.length]}`, n: (x % 1000) / 8 }
      out.push(row)
      size += TtlStore.bytes(JSON.stringify(row)) + 1
    }
    return out
  },

  // [tag, label] for the trailing "player <name>" words (removed from `a`), else the server's.
  target(server, a) {
    var i = a.indexOf('player')
    if (i < 0) return { tag: server.persistentData, label: 'server', name: null }
    var name = a[i + 1]
    a.splice(i, 2)
    var p = server.getPlayerList().getPlayerByName(String(name))
    return { tag: p ? p.persistentData : null, label: `player ${name}`, name: String(name), player: p }
  },

  checkKey(key) {
    if (String(key || '').indexOf(this.PREFIX) !== 0 || key === this.MARK || key === this.WHO) throw `only keys under ${this.PREFIX} (not .mark, .who)`
  },

  logLines(server) {
    var r = TtlAudit.logLines(server, Number(server.persistentData.getInt(this.MARK) || 0))
    return r
  },

  // The CompoundTag saved on disk: the server's kubejs_persistent_data.nbt or a player's KubeJSPersistentData.
  disk(server, t) {
    var NbtIo = Java.loadClass('net.minecraft.nbt.NbtIo')
    var Acc = Java.loadClass('net.minecraft.nbt.NbtAccounter')
    var LR = Java.loadClass('net.minecraft.world.level.storage.LevelResource')
    // The file from the folder's listing, as an absolute Path: KubeJS turns a string argument into a Path relative to the game
    // folder, so path.resolve('name') loses the world folder (and Rhino finds FileUtils.getFile and NbtIo.readCompressed
    // with an InputStream ambiguous).
    var read = (dir, name) => {
      var file = null
      var list = dir.toAbsolutePath().normalize().toFile().listFiles() || []
      for (var i = 0; i < list.length; i++) if (String(list[i].getName()) === String(name)) file = list[i]
      if (!file) throw `${name} not found in ${dir.toAbsolutePath().normalize()}`
      return NbtIo.readCompressed(file.toPath(), Acc.unlimitedHeap())
    }
    if (!t.name) return read(server.getWorldPath(LR.ROOT), 'kubejs_persistent_data.nbt')
    var who = TtlStore.getJSON(server.persistentData, this.WHO, {})
    var uuid = who[t.name]
    if (!uuid) throw `no uuid on record for ${t.name} (fill it while online first)`
    return read(server.getWorldPath(LR.PLAYER_DATA_DIR), `${uuid}.dat`).getCompound('KubeJSPersistentData')
  },

  // Keys in the chunk compound that do not belong to the current value.
  stale(tag, key) {
    if (!TtlStore.isChunked(tag, key)) return 0
    var c = tag.getCompound(key)
    var n = Number(c.getInt('n'))
    var keep = [TtlStore.MARK, 'n', 'len']
    for (var i = 0; i < n; i++) keep.push(`c${i}`)
    var extra = 0
    var it = c.getAllKeys().iterator()
    while (it.hasNext()) if (keep.indexOf(String(it.next())) < 0) extra++
    return extra
  },

  // null when it holds, else the failure text.
  check(server, tag, key, what, a, label) {
    var info = TtlStore.info(tag, key)
    if (what === 'kind') return info.kind === a[0] ? null : `${label} ${key}: kind ${info.kind}, expected ${a[0]}`
    if (what === 'equal') {
      var want = JSON.stringify(this.gen(a[0], a[1]))
      var got = TtlStore.getRaw(tag, key)
      if (got === want) return null
      var at = 0
      while (at < got.length && got.charAt(at) === want.charAt(at)) at++
      return `${label} ${key}: read ${got.length} chars, expected ${want.length} (first difference at ${at})`
    }
    if (what === 'legacy') return TtlStore.getRaw(tag, key) === this.LEGACY && JSON.parse(TtlStore.getRaw(tag, key)).n.length === 3 ? null
      : `${label} ${key}: the legacy string did not read back (${TtlStore.getRaw(tag, key).slice(0, 60)})`
    if (what === 'chunks') return info.chunks === Number(a[0]) ? null : `${label} ${key}: ${info.chunks} chunks, expected ${a[0]}`
    if (what === 'minchunks') return info.chunks >= Number(a[0]) ? null : `${label} ${key}: ${info.chunks} chunks, expected at least ${a[0]}`
    if (what === 'stale') {
      var s = this.stale(tag, key)
      return s === Number(a[0]) ? null : `${label} ${key}: ${s} stale chunk keys, expected ${a[0]}`
    }
    if (what === 'maxchunk') return info.largest <= TtlStore.LIMIT ? null : `${label} ${key}: a stored string of ${info.largest} bytes (limit ${TtlStore.LIMIT})`
    return `unknown expectation ${what}`
  },

  run(server, words) {
    var a = words.slice()
    var cmd = a.shift()
    if (cmd === 'mark') {
      var n = TtlAudit.logLines(server).n
      server.persistentData.putInt(this.MARK, n)
      return `store: mark at log line ${n}`
    }
    if (cmd === 'nbtlog') {
      var r = this.logLines(server)
      if (r.err) return `ttl: store: log unreadable: ${r.err}`
      return r.nbt.length === Number(a[0] || 0) ? `ok (${r.nbt.length} NBT write failures since the mark)`
        : `ttl: store: ${r.nbt.length} "Failed to write NBT String" lines since the mark, expected ${a[0] || 0}`
    }
    if (cmd === 'where') {
      var LR = Java.loadClass('net.minecraft.world.level.storage.LevelResource')
      return `store: root ${server.getWorldPath(LR.ROOT)} (${LR.ROOT}), players ${server.getWorldPath(LR.PLAYER_DATA_DIR)} (${LR.PLAYER_DATA_DIR}), server dir ${server.getServerDirectory()}`
    }
    var t = this.target(server, a)
    var key = String(a.shift() || '')
    this.checkKey(key)
    if (cmd !== 'expect' && !t.tag) throw `${t.label} is not online`
    if (cmd === 'fill') {
      var v = this.gen(a[0], a[1])
      TtlStore.putJSON(t.tag, key, v)
      if (t.player) {
        var who = TtlStore.getJSON(server.persistentData, this.WHO, {})
        who[t.name] = TtlLife.uuid(t.player)
        TtlStore.putJSON(server.persistentData, this.WHO, who)
      }
      var i = TtlStore.info(t.tag, key)
      return `store: ${t.label} ${key} = ${v.length} rows, ${i.bytes} bytes, ${i.kind}, ${i.chunks} chunk(s), largest ${i.largest}`
    }
    if (cmd === 'legacy') {
      t.tag.putString(key, this.LEGACY)
      return `store: ${t.label} ${key} = legacy plain string`
    }
    if (cmd === 'clear') {
      TtlStore.remove(t.tag, key)
      return `store: ${t.label} ${key} removed`
    }
    if (cmd === 'show') {
      var s = TtlStore.info(t.tag, key)
      return `store: ${t.label} ${key}: ${s.kind}, ${s.bytes} bytes, ${s.chunks} chunk(s), largest ${s.largest}, stale ${this.stale(t.tag, key)}`
    }
    if (cmd === 'expect') {
      var what = a.shift()
      var tag = t.tag
      var label = t.label
      if (what === 'disk') {
        tag = this.disk(server, t)
        label = `${t.label} (saved file)`
        what = a.shift()
      } else if (!tag) throw `${t.label} is not online`
      var bad = this.check(server, tag, key, what, a, label)
      return bad ? `ttl: store: ${bad}` : `ok (${label} ${key} ${what}${a.length ? ' ' + a.join(' ') : ''})`
    }
    throw `unknown store command ${cmd} (fill, legacy, clear, show, mark, expect)`
  }
}

ServerEvents.commandRegistry(event => {
  var C = event.commands
  var A = event.arguments
  event.register(C.literal('ttl').then(C.literal('ops').requires(src => src.hasPermission(2))
    .then(C.literal('store').then(C.argument('args', A.GREEDY_STRING.create(event)).executes(ctx => {
      var words = String(A.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/)
      var out
      try {
        out = TtlStoreTest.run(ctx.source.getServer(), words)
      } catch (e) {
        out = `ttl: store: ${e}`
      }
      var bad = out.indexOf('ttl: ') === 0
      ctx.source.sendSystemMessage(bad ? Text.red(out) : Text.green(out))
      if (!bad) console.info(`[ttl] ${out}`)
      return bad ? 0 : 1
    })))))
})
