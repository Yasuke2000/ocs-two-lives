// TtlStore (pack/kubejs/server_scripts/ttl/store.js): long strings are cut into chunks of at most LIMIT bytes of modified
// UTF-8 (writeUTF's limit is 65,535; a longer NBT string is saved empty), short ones stay plain, legacy plain strings read,
// a shrinking value leaves no stale chunk. The in-game checks (saved files included) are tests/ingame/store*.rcon.
const assert = require('node:assert/strict')
const vm = require('node:vm')
const { Tag, loadStore } = require('./store_mock')

const ctx = vm.createContext({ console })
const S = loadStore(ctx)
// Objects from the vm context have its prototypes: compare as JSON.
const same = (a, b) => assert.equal(JSON.stringify(a), JSON.stringify(b))

// Modified UTF-8 as Java's DataOutputStream.writeUTF counts it.
function mutf8 (s) {
  let n = 0
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i)
    n += c >= 1 && c <= 0x7f ? 1 : c <= 0x7ff ? 2 : 3
  }
  return n
}

const samples = ['', 'abc', 'Grüße', '§6Tempest§r', '日本語', '\u0000', '🜂', 'naïve Œuvre Δelta', 'x'.repeat(1000)]
samples.forEach(s => assert.equal(S.bytes(s), mutf8(s), `bytes(${JSON.stringify(s)})`))

function big (kb, seed) {
  const words = ['Grüße', '§6Tempest§r', '日本語', '🜂', 'goblin', 'direwolf', 'Ŝalom']
  const out = []
  let x = seed
  let size = 2
  while (size < kb * 1024) {
    x = (x * 48271) % 2147483647
    const row = { i: out.length, t: `${words[x % words.length]} ${words[Math.floor(x / 64) % words.length]}`, n: (x % 1000) / 8 }
    out.push(row)
    size += mutf8(JSON.stringify(row)) + 1
  }
  return out
}

const tag = new Tag()
// Short: a plain string, as before.
S.putJSON(tag, 'ttl.t', { a: 1, s: 'Grüße' })
assert.equal(tag.getTagType('ttl.t'), 8)
same(S.getJSON(tag, 'ttl.t', null), { a: 1, s: 'Grüße' })

// 200 kB with non-ASCII: chunked, every chunk within LIMIT, reads back exactly.
const v200 = big(200, 1)
S.putJSON(tag, 'ttl.t', v200)
assert.equal(tag.getTagType('ttl.t'), 10)
const c = tag.getCompound('ttl.t')
const n = c.getInt('n')
assert(n >= 4, `chunks ${n}`)
for (let i = 0; i < n; i++) {
  const part = c.getString(`c${i}`)
  assert(mutf8(part) <= S.LIMIT, `chunk ${i}: ${mutf8(part)} bytes`)
  const last = part.charCodeAt(part.length - 1)
  if (i < n - 1) assert(!(last >= 0xd800 && last <= 0xdbff), `chunk ${i} ends on a high surrogate`)
}
assert.equal(S.getRaw(tag, 'ttl.t'), JSON.stringify(v200))
same(S.getJSON(tag, 'ttl.t', null), v200)
const info = S.info(tag, 'ttl.t')
assert.equal(info.kind, 'chunked')
assert.equal(info.chunks, n)
assert.equal(info.bytes, mutf8(JSON.stringify(v200)))

// All 3-byte characters: the chunk boundary is bytes, not characters.
const cjk = '日'.repeat(50000)
S.putRaw(tag, 'ttl.cjk', cjk)
assert.equal(S.getRaw(tag, 'ttl.cjk'), cjk)
assert(S.info(tag, 'ttl.cjk').largest <= S.LIMIT)
assert.equal(S.info(tag, 'ttl.cjk').chunks, Math.ceil(150000 / S.LIMIT))

// Shrink: fewer chunks, none of the old ones left.
const v100 = big(100, 2)
S.putJSON(tag, 'ttl.t', v100)
const c2 = tag.getCompound('ttl.t')
const n2 = c2.getInt('n')
assert(n2 < n)
const keys = []
c2.getAllKeys().forEach(k => keys.push(k))
assert.deepEqual(keys.sort(), ['len', 'n', 'ttl.store'].concat([...Array(n2).keys()].map(i => `c${i}`)).sort())
same(S.getJSON(tag, 'ttl.t', null), v100)
// Short again: a plain string under the same key.
S.putJSON(tag, 'ttl.t', [1, 2])
assert.equal(tag.getTagType('ttl.t'), 8)
same(S.getJSON(tag, 'ttl.t', null), [1, 2])

// Legacy plain string written with putString reads; missing, empty and broken values give the fallback.
tag.putString('ttl.legacy', '{"x":"Grüße"}')
same(S.getJSON(tag, 'ttl.legacy', null), { x: 'Grüße' })
assert.equal(S.getRaw(tag, 'ttl.none'), '')
assert.equal(S.getJSON(tag, 'ttl.none', 7), 7)
tag.putString('ttl.bad', '{oops')
const errors = console.error
console.error = () => {}
assert.equal(S.getJSON(tag, 'ttl.bad', 'fb'), 'fb')
// A damaged chunk compound (a chunk missing) reads as empty, not as a cut value.
S.putJSON(tag, 'ttl.t', v200)
tag.getCompound('ttl.t').remove('c1')
assert.equal(S.getRaw(tag, 'ttl.t'), '')
console.error = errors
// A compound that is not ours (a container such as ttl.subs) is not a value.
const box = new Tag()
box.putString('uuid', '{}')
tag.put('ttl.box', box)
assert.equal(S.getRaw(tag, 'ttl.box'), '')
assert.equal(S.info(tag, 'ttl.box').kind, 'other')
// Inside a container compound (ttl.subs records): the same rules.
S.putJSON(box, 'owner', v200)
same(S.getJSON(box, 'owner', null), v200)
// remove / has on both forms.
S.remove(tag, 'ttl.t')
assert.equal(S.has(tag, 'ttl.t'), false)
// undefined is stored as an empty string.
S.putJSON(tag, 'ttl.u', undefined)
assert.equal(S.getRaw(tag, 'ttl.u'), '')
console.log('store: ok')
