// priority: 63
// Goblin Riders (GD-T3, world/build/GRAND_DESIGN.md §4 T3; data design/data/subs.toml [pair]). A named rider (a roster
// entry whose role is in [pair] rider_roles: the goblin, orc and lizardman) and a named, saddled mount (a subs.toml [[kind]]
// with mount = true: the direwolf) of the same soul become ONE PAIR: role cavalry,
//   hp = mount.hp + hp_rider x rider.hp     atk = rider.atk + atk_mount x mount.atk     armour = the rider's     EP = the higher
//   level and loyalty = the lower of the two
// CP is battle/formula.js over that sheet (TtlSub.unitSheet: the mount's entry carries the pair, the rider counts 0), so the
// roster, the auto resolver, musters and Might all see one unit. The pair still uses two name slots and ONE awake slot: the
// rider rides in its mount's slot (TtlSub.awakeOf). Live: rousing the mount rouses the rider and sets it as the mount's
// passenger (Wave 0 probe `ride`: a mounted goblin keeps fighting); stowing the mount stows the rider; the rider cannot be
// roused alone. Effects: expedition time x exped_time (subs/expedition.js), +escort_bonus on caravan escorts (the expedition
// job `escort`), banner_range for war banners (SO-W2, later: TtlPair.bannerRange).
// The rider's sheet is a snapshot in the mount's record (pair.r), refreshed whenever the two are stowed together.
// API: TtlPair.pair(server, player, riderId, mountId) · unpair(server, player, id) · unpairIn(rec, entry, why) ·
//      sheet(mountEntry) -> unit sheet · saddled(server, entry) · timeMult(entries) · escortBonus(entries) · bannerRange(entry)
//      · afterRouse(server, player, mountEntry) · afterStow(server, ownerUuid, mountEntry, opts) (subs/subs.js +lines)
// Record fields: rider.pair = {with: mountId, as: 'rider', at}, mount.pair = {with: riderId, as: 'mount', at, r: {hp, atk,
//   arm, ep, lvl, loy, name}}.
const TtlPair = {
  conf() {
    return TtlSub.part('pair')
  },

  num(v, d) {
    return TtlSub.num(v, d)
  },

  kindDef(type) {
    var out = null
    ;(TtlSub.conf().kind || []).forEach(k => { if (String(k.type) === String(type)) out = k })
    return out
  },

  isMountKind(entry) {
    var k = this.kindDef(entry.kind || entry.type)
    return !!(k && k.mount)
  },

  isRider(entry) {
    return (this.conf().rider_roles || ['infantry']).map(String).indexOf(String(entry.role)) >= 0
  },

  // A saddle on the mount: the live entity's isSaddled(), else the stored NBT's saddle item; a test fixture counts as saddled.
  saddled(server, entry) {
    if (this.conf().need_saddle === false || entry.fake || server.persistentData.getBoolean('ttl.pair.testnosaddle')) return true
    if (entry.st === 'awake') {
      var e = TtlSub.loadedEntity(server, entry)
      if (e) {
        try {
          return !!e.isSaddled()
        } catch (err) {
          console.warn(`[ttl] pair: isSaddled unreadable on #${entry.id}: ${err}`)
        }
      }
    }
    var nbt = String(entry.nbt || '')
    return /minecraft:saddle/.test(nbt) || /Saddled?:1b/i.test(nbt)
  },

  snapshot(rider) {
    return { hp: Number(rider.sheet.hp), atk: Number(rider.sheet.atk), arm: Number(rider.sheet.arm), ep: Number(rider.sheet.ep), lvl: Number(rider.lvl || 1), loy: Number(rider.loy || 50), name: String(rider.tname || '') }
  },

  // The pair's unit sheet from the mount's entry (null when it is not a mount of a pair).
  sheet(m) {
    if (!m || !m.pair || m.pair.as !== 'mount' || !m.pair.r) return null
    var c = this.conf()
    var r = m.pair.r
    var hr = this.num(c.hp_rider, 0.5)
    var am = this.num(c.atk_mount, 0.5)
    return {
      hp: Number(m.sheet.hp) + hr * Number(r.hp),
      atk: Number(r.atk) + am * Number(m.sheet.atk),
      arm: Number(r.arm),
      ep: Math.max(Number(m.sheet.ep || 0), Number(r.ep || 0)),
      lvl: Math.min(Number(m.lvl || 1), Number(r.lvl || 1)),
      loy: Math.min(Number(m.loy || 50), Number(r.loy || 50)),
      role: String(c.role || 'cavalry'),
      hpNow: m.hpNow === null || m.hpNow === undefined ? null : Number(m.hpNow) + hr * Number(r.hp)
    }
  },

  name(m) {
    return m.pair && m.pair.r ? `${m.tname} & ${m.pair.r.name}` : String(m.tname)
  },

  // Why these two cannot pair, or ''.
  refusal(server, rec, rider, mount) {
    if (!rider || !mount) return 'No such subordinate on your roster.'
    if (Number(rider.id) === Number(mount.id)) return 'A rider needs a mount.'
    if (!this.isRider(rider)) return `${rider.tname} cannot ride (only ${(this.conf().rider_roles || ['infantry']).join(', ')} subordinates do).`
    if (!this.isMountKind(mount)) return `${mount.tname} is not a mount.`
    var bad = [rider, mount].filter(x => x.st === 'fallen' || x.unsustained || x.st === 'away' || (x.st === 'injured' && Number(x.until) > Date.now()))
    if (bad.length) return `${bad[0].tname} cannot (${bad[0].unsustained ? 'unsustained' : bad[0].st}).`
    var paired = [rider, mount].filter(x => x.pair)
    if (paired.length) return `${paired[0].tname} already rides in a pair.`
    var posted = [rider, mount].filter(x => ['retinue', 'rest', 'none', ''].indexOf(String(x.post || 'retinue')) < 0)
    if (posted.length) return `${posted[0].tname} holds a post (${posted[0].post}).`
    if (!this.saddled(server, mount)) return `${mount.tname} wears no saddle.`
    return ''
  },

  pair(server, player, riderId, mountId) {
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var rider = TtlSub.entry(rec, riderId)
    var mount = TtlSub.entry(rec, mountId)
    var why = this.refusal(server, rec, rider, mount)
    if (why) throw why
    // The rider goes into the saddle: stowed now when its mount is resting, carried when the mount is awake.
    if (rider.st === 'awake' && mount.st !== 'awake') {
      var st = TtlSub.stow(server, uuid, rider.id, { force: true, why: 'into the saddle' })
      if (!st.ok) throw `${rider.tname} cannot be called in (${TtlSub.why(st.why)}).`
      rec = TtlSub.record(server, uuid)
      rider = TtlSub.entry(rec, riderId)
      mount = TtlSub.entry(rec, mountId)
    }
    var now = Date.now()
    rider.pair = { with: Number(mount.id), as: 'rider', at: now }
    mount.pair = { with: Number(rider.id), as: 'mount', at: now, r: this.snapshot(rider) }
    TtlSub.save(server, uuid, rec)
    if (mount.st === 'awake') this.afterRouse(server, player, mount)
    var cp = TtlSub.cpOf(TtlSub.entry(TtlSub.record(server, uuid), mountId))
    console.info(`[ttl] pair: ${player.username} paired #${rider.id} ${rider.tname} on #${mount.id} ${mount.tname}: CP ${cp}`)
    player.tell(Text.gold(`${this.name(mount)} ride as one (CP ${cp}, ${TtlBattleFormula.rank(cp, TtlSub.cfg())}).`))
    return { rider: rider, mount: mount, cp: cp }
  },

  // Clears the pair of `entry` and its partner inside one record (the caller saves). The partner stays where it is.
  unpairIn(rec, entry, why) {
    if (!entry || !entry.pair) return null
    var other = TtlSub.entry(rec, entry.pair.with)
    delete entry.pair
    if (other) delete other.pair
    console.info(`[ttl] pair: #${entry.id} ${entry.tname} and #${other ? other.id : '?'} unpaired (${why || 'unpair'})`)
    return other
  },

  unpair(server, player, id) {
    var uuid = TtlSub.uid(player)
    var rec = TtlSub.record(server, uuid)
    var x = TtlSub.entry(rec, id)
    if (!x || !x.pair) throw 'That one rides in no pair.'
    var riderId = x.pair.as === 'rider' ? x.id : x.pair.with
    var other = this.unpairIn(rec, x, 'by the owner')
    TtlSub.save(server, uuid, rec)
    var rider = TtlSub.entry(rec, riderId)
    if (rider && rider.st === 'awake') TtlCmd.run(server, `ride ${TtlSub.sel(riderId)} dismount`)
    player.tell(Text.yellow(`${x.tname} and ${other ? other.tname : 'its partner'} go their own ways.`))
    return x
  },

  // TtlSub.rouse of a mount: its rider is roused too (in the mount's slot) and sat in the saddle.
  afterRouse(server, player, mount) {
    var uuid = TtlSub.uid(player)
    var rid = Number(mount.pair.with)
    var rider = TtlSub.entry(TtlSub.record(server, uuid), rid)
    if (!rider) return
    if (rider.st === 'stowed' && rider.nbt) {
      TtlSub.pairRousing = true
      var r = null
      try {
        r = TtlSub.rouse(server, player, rid, { fromQueue: true })
      } finally {
        TtlSub.pairRousing = false
      }
      if (!r || !r.ok) {
        console.warn(`[ttl] pair: rider #${rid} not roused with its mount (${r ? r.why : '?'})`)
        return
      }
    }
    if (TtlSub.entry(TtlSub.record(server, uuid), rid).st === 'awake') TtlCmd.run(server, `ride ${TtlSub.sel(rid)} mount ${TtlSub.sel(mount.id)}`)
  },

  // TtlSub.stow of a mount: its rider is stowed too, and the rider's snapshot in the pair is refreshed.
  afterStow(server, ownerUuid, mount, opts) {
    var rid = Number(mount.pair.with)
    var rec = TtlSub.record(server, ownerUuid)
    var rider = TtlSub.entry(rec, rid)
    if (!rider) return
    if (rider.st === 'awake') {
      var r = TtlSub.stow(server, ownerUuid, rid, { force: true, why: 'with its mount', withMount: true })
      if (!r.ok) console.warn(`[ttl] pair: rider #${rid} not stowed with its mount (${r.why})`)
      rec = TtlSub.record(server, ownerUuid)
      rider = TtlSub.entry(rec, rid)
    }
    var m = TtlSub.entry(rec, mount.id)
    if (m && m.pair && rider) {
      m.pair.r = this.snapshot(rider)
      TtlSub.save(server, ownerUuid, rec)
    }
  },

  // Expedition time: x exped_time when a pair goes (subs/expedition.js).
  timeMult(entries) {
    return (entries || []).some(x => x && x.pair && x.pair.as === 'mount') ? this.num(this.conf().exped_time, 0.75) : 1
  },

  // Pay bonus on a caravan escort (the expedition job `escort`).
  escortBonus(entries) {
    return (entries || []).some(x => x && x.pair && x.pair.as === 'mount') ? this.num(this.conf().escort_bonus, 0.1) : 0
  },

  // SO-W2 hook: how far a pair may be committed to a war banner, as a multiple of the normal distance.
  bannerRange(entry) {
    return entry && entry.pair && entry.pair.as === 'mount' ? this.num(this.conf().banner_range, 2) : 1
  }
}
