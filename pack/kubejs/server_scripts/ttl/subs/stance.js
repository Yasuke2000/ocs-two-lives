// priority: 63
// The sheet on the live entity (GD-B2, world/build/GRAND_DESIGN.md §3.2, §3.4; data design/data/battle.toml [cp],
// subs.toml [stance]). Three attribute modifiers carry our bonuses on a subordinate's entity, so the live fight and the
// auto resolver read the same numbers (GR4):
//   ttl:sub_level   max_health and attack_damage x (1 + level_step x (lvl - 1))        add_multiplied_total
//   ttl:sub_morale  attack_damage x (morale_base + morale_step x loyalty)              add_multiplied_total
//   ttl:sub_stance  attack_damage x stance.atk (add_multiplied_total), armor + stance.arm (add_value)
// battle/formula.js computes CP from the BASE sheet (the entity with these three removed) and the record's lvl, loy and
// stance: the same product. Line is the baseline stance (no modifier, battle.toml [cp] stances).
// API: TtlSubStance.apply(server, entry) (idempotent: removes ours, adds what the record says) · strip(server, id) ·
//      baseSheet(server, e, entry) (strips, reads the base sheet; the caller re-applies when the entity stays) ·
//      values(entry) -> {level, morale, satk, sarm} · setStance(server, ownerUuid, ids, stance) · names()
const TtlSubStance = {
  IDS: { level: 'ttl:sub_level', morale: 'ttl:sub_morale', stance: 'ttl:sub_stance' },
  HP: 'minecraft:generic.max_health',
  ATK: 'minecraft:generic.attack_damage',
  ARM: 'minecraft:generic.armor',

  cfg() {
    return TtlSub.cfg()
  },

  names() {
    return Object.keys(this.cfg().stances || {})
  },

  def(stance) {
    return (this.cfg().stances || {})[String(stance)] || null
  },

  // The modifier values the record asks for (0 = no modifier).
  values(entry) {
    var c = this.cfg()
    var lvl = TtlSub.num(entry.lvl, 1)
    var loy = TtlSub.num(entry.loy, 50)
    var st = this.def(entry.stance) || { atk: 1, arm: 0 }
    var r = x => Math.round(x * 10000) / 10000
    return {
      level: r(TtlSub.num(c.level_step, 0.04) * (lvl - 1)),
      morale: r(TtlSub.num(c.morale_base, 0.8) + TtlSub.num(c.morale_step, 0.004) * loy - 1),
      satk: r(TtlSub.num(st.atk, 1) - 1),
      sarm: r(TtlSub.num(st.arm, 0))
    }
  },

  mod(server, id, attr, mid, value, op) {
    var sel = TtlSub.sel(id)
    TtlCmd.run(server, `attribute ${sel} ${attr} modifier remove ${mid}`)
    if (value) TtlCmd.run(server, `attribute ${sel} ${attr} modifier add ${mid} ${value} ${op}`)
  },

  strip(server, id) {
    var self = this
    ;[[this.HP, this.IDS.level], [this.ATK, this.IDS.level], [this.ATK, this.IDS.morale], [this.ATK, this.IDS.stance], [this.ARM, this.IDS.stance]]
      .forEach(p => TtlCmd.run(server, `attribute ${TtlSub.sel(id)} ${p[0]} modifier remove ${p[1]}`))
    return self
  },

  // Puts the record's modifiers on its loaded entity. Health is kept (removing a max_health modifier clamps it).
  apply(server, entry, e) {
    if (!entry || !entry.id) return false
    e = e || TtlSub.loadedEntity(server, entry)
    if (!e) return false
    var hp = Number(e.getHealth())
    var v = this.values(entry)
    this.mod(server, entry.id, this.HP, this.IDS.level, v.level, 'add_multiplied_total')
    this.mod(server, entry.id, this.ATK, this.IDS.level, v.level, 'add_multiplied_total')
    this.mod(server, entry.id, this.ATK, this.IDS.morale, v.morale, 'add_multiplied_total')
    this.mod(server, entry.id, this.ATK, this.IDS.stance, v.satk, 'add_multiplied_total')
    this.mod(server, entry.id, this.ARM, this.IDS.stance, v.sarm, 'add_value')
    try {
      if (hp > 0) e.setHealth(Math.min(hp, Number(e.getMaxHealth())))
    } catch (err) {
      // health stays as the attribute change left it
    }
    return true
  },

  // The base sheet of a loaded entity: our modifiers removed, then read (GD-B1 readSheet). The entity keeps no modifiers.
  baseSheet(server, e, entry) {
    this.strip(server, entry.id)
    return TtlSub.readSheet(server, e, entry.id)
  },

  // Sets the stance of some subordinates of one soul (record + live modifiers). Returns how many changed.
  setStance(server, ownerUuid, ids, stance) {
    if (!this.def(stance)) throw `No stance ${stance} (${this.names().join(', ')}).`
    var rec = TtlSub.record(server, ownerUuid)
    var n = 0
    var self = this
    rec.list.forEach(x => {
      if (ids.indexOf(Number(x.id)) < 0) return
      x.stance = String(stance)
      n++
    })
    TtlSub.save(server, ownerUuid, rec)
    rec.list.forEach(x => { if (ids.indexOf(Number(x.id)) >= 0 && x.st === 'awake') self.apply(server, x) })
    return n
  }
}
