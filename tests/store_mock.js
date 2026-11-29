// A CompoundTag stand-in for node unit tests of KubeJS scripts that keep data through TtlStore (store.js): the tag
// methods TtlStore and the scripts use (strings, ints, booleans, nested compounds, type ids), and a loader that puts
// store.js into a vm context. Usage: const { Tag, loadStore } = require('./store_mock'); loadStore(ctx).
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')

class Tag {
  constructor () { this.m = new Map() }
  contains (k) { return this.m.has(String(k)) }
  getTagType (k) {
    const v = this.m.get(String(k))
    if (v === undefined) return 0
    if (v instanceof Tag) return 10
    if (typeof v === 'string') return 8
    if (typeof v === 'boolean') return 1
    return 3
  }
  getString (k) { const v = this.m.get(String(k)); return typeof v === 'string' ? v : '' }
  putString (k, v) { this.m.set(String(k), String(v)) }
  getInt (k) { const v = this.m.get(String(k)); return typeof v === 'number' ? v : 0 }
  putInt (k, v) { this.m.set(String(k), Math.trunc(Number(v))) }
  getBoolean (k) { return this.m.get(String(k)) === true }
  putBoolean (k, v) { this.m.set(String(k), !!v) }
  getCompound (k) { const v = this.m.get(String(k)); return v instanceof Tag ? v : new Tag() }
  put (k, v) { this.m.set(String(k), v) }
  get (k) { return this.m.get(String(k)) }
  remove (k) { this.m.delete(String(k)) }
  getAllKeys () {
    const keys = [...this.m.keys()]
    return { iterator: () => { let i = 0; return { hasNext: () => i < keys.length, next: () => keys[i++] } }, forEach: f => keys.forEach(f) }
  }
  copy () {
    const t = new Tag()
    this.m.forEach((v, k) => t.m.set(k, v instanceof Tag ? v.copy() : v))
    return t
  }
}

// Runs store.js in the context and exposes TtlStore on it (a top-level const is not a property of the context).
function loadStore (ctx) {
  const file = path.join(__dirname, '../pack/kubejs/server_scripts/ttl/store.js')
  vm.runInContext(fs.readFileSync(file, 'utf8') + '\nthis.TtlStore = TtlStore', ctx, { filename: 'store.js' })
  return ctx.TtlStore
}

module.exports = { Tag, loadStore }
