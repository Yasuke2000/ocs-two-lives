// priority: 61
// Threat ratings (GD-T7a, world/build/GRAND_DESIGN.md §3.2 rating letters, §4 T7; data design/data/battle.toml [might]).
// MIGHT of a nation = the sum of the [might] top highest CP among its members' subordinates and legionnaires
// (TtlSub.forceOf), counting only members seen recently (X13: TtlAway.factor > 0, i.e. within away.toml [decay]
// half_days). Formula v2 (26/11/2026): no numbers bonus (v1's COH is gone; an army against an army of its size fights by
// the sum of its CP). Classes: below each [might] classes bound, else class_top. The class is public (G11; the news line on a change is
// GD-T7b world/notice.js; a change calls TtlNotice.touch, GD-T12a); the exact number is intelligence: `/ttl might` shows it to the nation's own
// members only. A solo soul has a Might of its own (`ofSoul`), shown to itself.
// The rating letter of a single unit is TtlBattleFormula.rank (F .. S) and sits on the roster card.
// The `might` step of world_day (order 62, after `nations`) refreshes every nation into server ttl.might
// ({key: {might, cls, at, units}}: the last class, for GD-T7b's change line) and the scoreboard objective ttl.might on
// online members (for Easy NPC and FTB Quests conditions).
// API: TtlMight.ofNation(server, key) -> {might, cls, units, counted} · ofSoul(server, uuid) · classOf(might) · refresh(server)
//      · last(server, key)
const TtlMight = {
  KEY: 'ttl.might',
  OBJ: 'ttl.might',

  conf() {
    return (TtlData.battle || {}).might || {}
  },

  classOf(might) {
    var c = this.conf()
    var rows = c.classes || []
    for (var i = 0; i < rows.length; i++) if (Number(might) < Number(rows[i][0])) return String(rows[i][1])
    return String(c.class_top || 'Calamity')
  },

  seen(server, uuid) {
    try {
      return typeof TtlAway === 'undefined' || TtlAway.factor(server, String(uuid)) > 0
    } catch (e) {
      return true
    }
  },

  rate(cps) {
    var top = Number(this.conf().top || 8)
    var list = cps.filter(c => Number(c) > 0).sort((a, b) => b - a).slice(0, top)
    var cfg = TtlBattleFormula.cfgOf((TtlData.battle || {}).cp)
    var might = list.length ? Math.round(TtlBattleFormula.strength(list, {}, cfg)) : 0
    return { might: might, cls: this.classOf(might), units: list.length }
  },

  cpsOf(server, uuid) {
    return TtlSub.forceOf(server, String(uuid), null).map(x => Number(x.cp))
  },

  ofSoul(server, uuid) {
    var r = this.rate(this.seen(server, uuid) ? this.cpsOf(server, uuid) : [])
    r.counted = this.seen(server, uuid) ? 1 : 0
    return r
  },

  ofNation(server, key) {
    var self = this
    var cps = []
    var counted = 0
    TtlNations.membersOf(key).forEach(u => {
      if (!self.seen(server, u)) return
      counted++
      self.cpsOf(server, u).forEach(c => cps.push(c))
    })
    var r = this.rate(cps)
    r.counted = counted
    return r
  },

  last(server, key) {
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      return (raw ? JSON.parse(raw) : {})[String(key)] || null
    } catch (e) {
      return null
    }
  },

  ensureObjective(server) {
    TtlCmd.run(server, `scoreboard objectives add ${this.OBJ} dummy`)
  },

  refresh(server) {
    var all = {}
    try {
      var raw = String(server.persistentData.getString(this.KEY) || '')
      all = raw ? JSON.parse(raw) : {}
    } catch (e) {
      all = {}
    }
    this.ensureObjective(server)
    var self = this
    var nations = TtlNations.all(server)
    var changed = []
    var moves = []
    Object.keys(nations).forEach(key => {
      var r = self.ofNation(server, key)
      var before = all[key] ? String(all[key].cls) : ''
      all[key] = { might: r.might, cls: r.cls, units: r.units, at: Date.now() }
      if (before && before !== r.cls) console.info(`[ttl] might: ${nations[key].name} is now ${r.cls} (was ${before})`)
      if (before && before !== r.cls) changed.push(key) // GD-T12a: the Notice score follows (after the save below)
      if (before && before !== r.cls) moves.push({ key: key, from: before, to: r.cls }) // GD-T7b: the class-change line (after the save)
      TtlNations.membersOf(key).forEach(u => {
        var p = TtlSub.online(server, String(u))
        if (p) TtlCmd.run(server, `scoreboard players set ${p.username} ${self.OBJ} ${r.might}`)
      })
    })
    server.persistentData.putString(this.KEY, JSON.stringify(all))
    if (typeof TtlNotice !== 'undefined') changed.forEach(k => { try { TtlNotice.touch(server, k) } catch (e) { console.error(`[ttl] might: notice touch failed: ${e}`) } }) // GD-T12a
    if (typeof TtlWorldNotice !== 'undefined') moves.forEach(m => { try { TtlWorldNotice.onClass(server, m.key, m.from, m.to) } catch (e) { console.error(`[ttl] might: world notice failed: ${e}`) } }) // GD-T7b
    return all
  },

  tellOwn(server, p) {
    var n = TtlNations.of(server, p)
    var r = n ? this.ofNation(server, n.key) : this.ofSoul(server, TtlLife.uuid(p))
    p.tell(Text.gold(`${n ? n.rec.name : 'Your'} Might: ${r.might} (${r.cls}) · ${r.units} strongest units counted${n ? ` from ${r.counted} member${r.counted === 1 ? '' : 's'} seen this week` : ''}.`))
    p.tell(Text.gray('Others only learn your class; the number is for intelligence reports.'))
  }
}

TtlDay.step(62, 'might', (server, day) => TtlMight.refresh(server))
