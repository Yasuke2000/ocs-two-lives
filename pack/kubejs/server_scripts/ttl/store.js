// priority: 1000
// TtlStore: the one way to keep a JSON (or any long) string in a CompoundTag (server.persistentData, a player's
// persistentData, or a compound inside either). Loaded before every other ttl script (priority 1000; the generated data
// files are 200, life/state.js 100), so any file can call it.
//
// Why: Minecraft 1.21 writes NBT strings with DataOutput.writeUTF, at most 65,535 bytes of modified UTF-8. A longer string
// is logged as "[net.minecraft.Util/]: Failed to write NBT String ... UTFDataFormatException ... too long" and SAVED AS AN
// EMPTY STRING, so the key was silently wiped on every save (own world, 27/11/2026: ttl.battle.log up to 129,665 bytes,
// ttl.battle.calib up to 205,304, ttl.away up to 70,710). In memory nothing is wrong until the next restart.
//
// Format (backward compatible, nothing to migrate):
//   a string of at most LIMIT bytes (modified UTF-8)  ->  a plain StringTag under `key`, exactly as before
//   a longer string                                   ->  a CompoundTag under the SAME `key`:
//        {"ttl.store": 1 (format), n: <chunks>, len: <chars in all>, c0: "...", c1: "...", ...}, every chunk <= LIMIT bytes
// One key, so nothing can collide with another key, and every write replaces the whole value: a value that shrinks drops
// its old chunks (a short value is a plain string again). A plain string written by an older script still reads.
// The size is counted in modified-UTF-8 bytes, not JS string length: U+0000 and U+0080..U+07FF are 2 bytes, U+0800..U+FFFF
// 3 (each half of a surrogate pair is 3; a chunk never ends on a high surrogate), so non-ASCII text and § codes count extra.
// tag.contains(key) and tag.remove(key) work on both forms; a reader must use getRaw/getJSON, never tag.getString(key)
// (it returns "" for the chunked form).
//
// API: TtlStore.putJSON(tag, key, value) · getJSON(tag, key, fallback) (fallback when missing, empty or unreadable) ·
//      putRaw(tag, key, string) · getRaw(tag, key) -> string ('' when missing) · remove(tag, key) · has(tag, key) ·
//      bytes(string) (modified UTF-8) · info(tag, key) -> {kind: none|plain|chunked|other, bytes (logical), chunks,
//      largest (the biggest stored string)} · isChunked(tag, key) · LIMIT · CAP (the audit's growth warning)
const TtlStore = {
  FORMAT: 1,
  MARK: 'ttl.store',
  // Bytes per stored string: under writeUTF's 65,535 with room to spare.
  LIMIT: 60000,
  // A logical value above this is a growth warning in /ttl audit keys (not an error: it still saves).
  CAP: 1048576,

  // Modified UTF-8 length (what DataOutput.writeUTF writes).
  bytes(s) {
    var str = String(s === undefined || s === null ? '' : s)
    var two = str.match(/[\u0000\u0080-߿]/g)
    var three = str.match(/[ࠀ-￿]/g)
    return str.length + (two ? two.length : 0) + (three ? three.length * 2 : 0)
  },

  // The string cut into pieces of at most LIMIT bytes each.
  split(str) {
    var out = []
    var i = 0
    var max = this.LIMIT
    while (i < str.length) {
      var len = Math.min(str.length - i, max)
      var piece = str.substring(i, i + len)
      var b = this.bytes(piece)
      while (b > max) {
        len = Math.max(1, Math.floor(len * max / b) - 16)
        piece = str.substring(i, i + len)
        b = this.bytes(piece)
      }
      var last = piece.charCodeAt(piece.length - 1)
      if (len > 1 && i + len < str.length && last >= 0xd800 && last <= 0xdbff) {
        len--
        piece = str.substring(i, i + len)
      }
      out.push(piece)
      i += len
    }
    return out
  },

  type(tag, key) {
    return tag.contains(String(key)) ? Number(tag.getTagType(String(key))) : 0
  },

  isChunked(tag, key) {
    if (this.type(tag, key) !== 10) return false
    return Number(tag.getCompound(String(key)).getInt(this.MARK)) > 0
  },

  putRaw(tag, key, value) {
    var k = String(key)
    var str = String(value === undefined || value === null ? '' : value)
    if (str.length * 3 <= this.LIMIT || this.bytes(str) <= this.LIMIT) {
      tag.putString(k, str)
      return
    }
    var parts = this.split(str)
    // A fresh compound: a copy of whatever getCompound gives, emptied (no Java.loadClass needed). The old value stays in
    // place until the new one is complete.
    var c = tag.getCompound(k).copy()
    var old = []
    var it = c.getAllKeys().iterator()
    while (it.hasNext()) old.push(String(it.next()))
    old.forEach(x => c.remove(x))
    c.putInt(this.MARK, this.FORMAT)
    c.putInt('n', parts.length)
    c.putInt('len', str.length)
    for (var i = 0; i < parts.length; i++) c.putString(`c${i}`, parts[i])
    tag.put(k, c)
  },

  getRaw(tag, key) {
    var k = String(key)
    var t = this.type(tag, k)
    if (t === 8) return String(tag.getString(k))
    if (t !== 10) return ''
    var c = tag.getCompound(k)
    if (Number(c.getInt(this.MARK)) <= 0) return ''
    var n = Number(c.getInt('n'))
    var out = []
    for (var i = 0; i < n; i++) out.push(String(c.getString(`c${i}`)))
    var str = out.join('')
    if (str.length !== Number(c.getInt('len'))) {
      console.error(`[ttl] store: ${k} is damaged (${n} chunks, ${str.length} of ${c.getInt('len')} chars); read as empty`)
      return ''
    }
    return str
  },

  putJSON(tag, key, value) {
    var s = value === undefined ? '' : JSON.stringify(value)
    this.putRaw(tag, key, s === undefined ? '' : s)
  },

  getJSON(tag, key, fallback) {
    var raw = this.getRaw(tag, key)
    if (!raw) return fallback
    try {
      return JSON.parse(raw)
    } catch (e) {
      console.error(`[ttl] store: ${key} unreadable (${e}); using the fallback`)
      return fallback
    }
  },

  has(tag, key) {
    return tag.contains(String(key))
  },

  remove(tag, key) {
    tag.remove(String(key))
  },

  // {kind, bytes, chunks, largest} of one key (for the audit and the tests).
  info(tag, key) {
    var k = String(key)
    var t = this.type(tag, k)
    if (t === 0) return { kind: 'none', bytes: 0, chunks: 0, largest: 0 }
    if (t === 8) {
      var b = this.bytes(tag.getString(k))
      return { kind: 'plain', bytes: b, chunks: 1, largest: b }
    }
    if (t === 10 && this.isChunked(tag, k)) {
      var c = tag.getCompound(k)
      var n = Number(c.getInt('n'))
      var total = 0
      var largest = 0
      for (var i = 0; i < n; i++) {
        var bi = this.bytes(c.getString(`c${i}`))
        total += bi
        if (bi > largest) largest = bi
      }
      return { kind: 'chunked', bytes: total, chunks: n, largest: largest }
    }
    return { kind: 'other', bytes: 0, chunks: 0, largest: 0 }
  }
}
