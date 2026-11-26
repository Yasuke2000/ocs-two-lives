// priority: 62
// Nation duties (GD-T13c, world/build/GRAND_DESIGN.md §4b.2 "Nation duty", Q1, Q7; data design/data/requests.toml [nation]
// [[duty]]). THE NATION'S OWN NEEDS AS REQUESTS: a duty exists only while a real shortage does.
//   Triggers  one per [[duty]] row, registered with TtlDuties.trigger(id, {open(server, key) -> [{ref, what}], done(server,
//             key, row) -> bool}): feed and fill_need by settle/workers.js (+line: TtlWorkers.granaryDays / needs),
//             supply_site by settle/site.js (+line: a stalled site's Site Chest), the rest here (ward: TtlMandate, bill: next
//             Monday's upkeep, tribe: TtlTribes, shipment: TtlContracts + the Warehouse, envoy: TtlNotice.waiting, GD-T12b;
//             garrison: no trigger until CL4, Wave 6). A trigger that throws is skipped.
//   Roll      the world_day step `duties` ([nation] step_order, after `requests`): per nation the board of the day: rows done
//             today and rows a member holds stay; then the shortages that exist now, most urgent first (the [[duty]] order),
//             until [nation] duties_per_day rows stand. Nothing rolls at login (GR2); ops `roll` rolls one nation now.
//   Take      `/ttl nation duties take <n|duty>`: a member seen in the last seen_days days (Q7), at most [limits] held.nation
//             at once, owner_only rows only by the owner. `drop` gives it back.
//   Done      `/ttl nation duties done`: every held duty whose shortage is gone completes (also checked in the step, for
//             holders offline): service for the holder (row service; bill: 1 per bill_per bronze paid in since taken, at most
//             its service; none for a soul unseen for seen_days, Q7) into the nation record's `svc`; the STIPEND (`stipend` x
//             service, from the treasury: a transfer, the faucet booked back; to the purse when offline) under the weekly cap
//             (stipend_cap_pct of the treasury as it stood at the week's first payout); titles at [nation] titles (stage
//             ttl.title.<id> and persistentData ttl.titles: titles only, GR6); SO-M3's objective `duties` +1; for an online
//             soul also a paid request (TtlReq.markBook: the objective `requests`, the book stages); a `request` ledger line.
//   Stipend   `/ttl nation stipend <bronze per service point>` (the owner); a rate above stipend_cap_pct of the treasury now is
//             refused; 0 switches it off.
// Not here: standing orders on duties (GD-T13b's job kind `request` reads city and guild rows; `delegable` is data for it).
// API: TtlDuties.trigger(id, impl) · roll(server, key, force) · daily(server) · take(server, player, ref) · done(server, player)
//      · drop(server, player, ref) · setStipend(server, player, bronze) · lines(server, key, player) · rowsOf(server, key)
// Storage: server `ttl.req.board` (quests/requests.js) field nation: {"<key>": {day, seq, list: [{rid, duty, ref, what, day, state
//   (open|taken|done), by, name, at, t0, n0, doneAt, svc}]}}, test: {"<key>": {duty: 1}} (fake shortages); nation record
//   (ttl.nations) fields svc: {"<uuid>": n}, stipend: bronze, stipWk: {wk, base, paid}.
const TtlDuties = {
  D: 86400000,
  triggers: {},

  conf() {
    return (typeof TtlData !== 'undefined' && TtlData.requests && TtlData.requests.nation) || {}
  },

  num(v, d) {
    var n = Number(v)
    return v !== undefined && v !== null && v !== '' && isFinite(n) ? n : d
  },

  rows() {
    return (typeof TtlData !== 'undefined' && TtlData.requests && TtlData.requests.duty) || []
  },

  def(id) {
    var out = null
    this.rows().forEach(r => { if (String(r.id) === String(id)) out = r })
    return out
  },

  trigger(id, impl) {
    this.triggers[String(id)] = impl
  },

  day() {
    return TtlDay.index(Date.now())
  },

  // ---- storage ---------------------------------------------------------------------------------------------------------

  board(server) {
    var b = TtlReq.read(server)
    if (!b.nation || typeof b.nation !== 'object') b.nation = {}
    if (!b.ntest || typeof b.ntest !== 'object') b.ntest = {}
    return b
  },

  nb(b, key) {
    var k = String(key)
    if (!b.nation[k] || typeof b.nation[k] !== 'object') b.nation[k] = { day: -1, seq: 0, list: [] }
    if (!Array.isArray(b.nation[k].list)) b.nation[k].list = []
    return b.nation[k]
  },

  rowsOf(server, key) {
    var n = this.board(server).nation[String(key)]
    return n && Array.isArray(n.list) ? n.list : []
  },

  // ---- shortages -------------------------------------------------------------------------------------------------------

  // [{ref, what}] of one duty for a nation now (a test fake adds one).
  openOf(server, key, id, b) {
    var out = []
    var t = this.triggers[String(id)]
    if (t && t.open) {
      try {
        ;(t.open(server, key) || []).forEach(x => out.push({ ref: String(x.ref), what: String(x.what || '') }))
      } catch (e) {
        console.warn(`[ttl] duties: trigger ${id} of ${key} failed: ${e}`)
      }
    }
    var fake = ((b || this.board(server)).ntest[String(key)] || {})[String(id)]
    if (fake) out.push({ ref: 'test', what: '(a test shortage)' })
    return out
  },

  // Is the shortage behind a row gone?
  isDone(server, key, row) {
    if (row.ref === 'test') return !((this.board(server).ntest[String(key)] || {})[String(row.duty)])
    var t = this.triggers[String(row.duty)]
    try {
      if (t && t.done) return !!t.done(server, key, row)
      return !this.openOf(server, key, row.duty).some(x => x.ref === String(row.ref))
    } catch (e) {
      console.warn(`[ttl] duties: done check ${row.duty} of ${key} failed: ${e}`)
      return false
    }
  },

  // ---- the roll --------------------------------------------------------------------------------------------------------

  roll(server, key, force) {
    key = String(key)
    var day = this.day()
    var b = this.board(server)
    var n = this.nb(b, key)
    if (n.day === day && !force) return n
    var per = this.num(this.conf().duties_per_day, 3)
    var self = this
    var keep = n.list.filter(r => r.state === 'taken' || (r.state === 'done' && Number(r.day) === day))
    // A held duty lapses a day after its day (Q10).
    keep = keep.filter(r => r.state !== 'taken' || day <= Number(r.day) + 1)
    var has = (id, ref) => keep.some(r => r.duty === id && r.ref === ref && r.state !== 'done')
    this.rows().forEach(d => {
      if (keep.length >= per) return
      self.openOf(server, key, d.id, b).forEach(x => {
        if (keep.length >= per || has(String(d.id), x.ref)) return
        n.seq = Number(n.seq || 0) + 1
        keep.push({ rid: `d${n.seq}`, duty: String(d.id), ref: x.ref, what: x.what, day: day, state: 'open', by: '', name: '' })
      })
    })
    n.list = keep
    n.day = day
    TtlReq.write(server, b)
    console.info(`[ttl] duties: ${TtlNations.nameOfKey(server, key)} has ${keep.length} dut${keep.length === 1 ? 'y' : 'ies'} for day ${day}: ${keep.map(r => `${r.duty}${r.state !== 'open' ? `(${r.state})` : ''}`).join(', ') || 'none'}`)
    return n
  },

  // The world_day step: held duties whose shortage is gone complete (holders may be offline), then every nation rolls.
  daily(server) {
    var nations = TtlNations.all(server)
    var b = this.board(server)
    Object.keys(b.nation).forEach(k => { if (!nations[k]) delete b.nation[k] })
    TtlReq.write(server, b)
    var self = this
    Object.keys(nations).forEach(key => {
      try {
        self.settle(server, key)
        self.roll(server, key, false)
      } catch (e) {
        console.error(`[ttl] duties: the day of ${key} failed: ${e}`)
      }
    })
  },

  // Completes every held duty of a nation whose shortage is gone (by anyone).
  settle(server, key) {
    var self = this
    var n = 0
    this.rowsOf(server, key).filter(r => r.state === 'taken').forEach(r => {
      if (self.isDone(server, key, r)) {
        self.complete(server, key, r.rid)
        n++
      }
    })
    return n
  },

  // ---- members ---------------------------------------------------------------------------------------------------------

  seen(server, uuid) {
    var days = this.num(this.conf().seen_days, 7)
    if (typeof TtlWar !== 'undefined') return TtlWar.seenWithin(server, String(uuid), days)
    return true
  },

  find(list, ref) {
    var r = String(ref || '')
    var i = Number(r)
    if (r && isFinite(i) && i >= 1 && i <= list.length && String(Math.floor(i)) === r) return list[i - 1]
    return list.filter(x => x.rid === r)[0] || list.filter(x => x.duty === r && x.state === 'open')[0] || list.filter(x => x.duty === r)[0] || null
  },

  take(server, player, ref) {
    if (TtlLife.phase(player) !== 'life2') throw 'life2: duties are for souls in their second life'
    var nat = TtlNations.require(server, player)
    var uuid = String(TtlLife.uuid(player))
    if (!this.seen(server, uuid)) throw `unseen: duties count only for souls seen in the last ${this.num(this.conf().seen_days, 7)} days`
    var b = this.board(server)
    var n = this.nb(b, nat.key)
    var row = this.find(n.list, ref)
    if (!row) throw `none: ${nat.rec.name} has no duty ${ref} today (/ttl nation duties)`
    if (row.state === 'done') throw 'done: that duty is done'
    if (row.state === 'taken') throw `taken: ${row.name || 'another member'} holds that duty`
    var d = this.def(row.duty) || {}
    if (d.owner_only && String(nat.rec.owner) !== uuid) throw 'owner: only the owner can answer that'
    var max = this.num(((TtlReq.lim() || {}).held || {}).nation, 2)
    var held = n.list.filter(x => x.state === 'taken' && x.by === uuid).length
    if (held >= max) throw `held: you hold ${held} duties (at most ${max})`
    row.state = 'taken'
    row.by = uuid
    row.name = String(player.username)
    row.at = Date.now()
    row.t0 = Number(TtlNations.all(server)[nat.key].treasury || 0)
    if (row.duty === 'ward') row.n0 = this.wardPatrols(server, nat.key, row.ref)
    TtlReq.write(server, b)
    console.info(`[ttl] duties: ${player.username} took ${row.duty} (${row.rid}) of ${nat.rec.name}`)
    return row
  },

  drop(server, player, ref) {
    var nat = TtlNations.require(server, player)
    var uuid = String(TtlLife.uuid(player))
    var b = this.board(server)
    var n = this.nb(b, nat.key)
    var row = this.find(n.list.filter(x => x.state === 'taken' && x.by === uuid), ref)
    if (!row) throw `none: you hold no duty ${ref}`
    row.state = 'open'
    row.by = ''
    row.name = ''
    TtlReq.write(server, b)
    return row
  },

  // The holder reports: every duty they hold whose shortage is gone completes. Returns the number done.
  done(server, player) {
    var nat = TtlNations.require(server, player)
    var uuid = String(TtlLife.uuid(player))
    var self = this
    var mine = this.rowsOf(server, nat.key).filter(r => r.state === 'taken' && r.by === uuid)
    if (!mine.length) throw 'none: you hold no duty (/ttl nation duties take <n>)'
    var done = 0
    mine.forEach(r => {
      if (!self.isDone(server, nat.key, r)) return
      self.complete(server, nat.key, r.rid, player)
      done++
    })
    this.titles(server, player, nat)
    if (!done) throw `notyet: the shortage is still there (${mine.map(r => (self.def(r.duty) || {}).title || r.duty).join(', ')})`
    return done
  },

  // ---- completion ------------------------------------------------------------------------------------------------------

  serviceOf(server, key, row) {
    var d = this.def(row.duty) || {}
    var s = this.num(d.service, 1)
    if (row.duty === 'bill') {
      var paid = Number(TtlNations.all(server)[key].treasury || 0) - Number(row.t0 || 0)
      s = Math.max(0, Math.min(s, Math.floor(paid / this.num(this.conf().bill_per, 50))))
    }
    return s
  },

  // The stipend for `svc` points under the weekly cap; takes it from the treasury (the record is saved). Returns bronze.
  stipendTake(server, key, svc) {
    var all = TtlNations.all(server)
    var rec = all[key]
    var rate = Number(rec.stipend || 0)
    if (!(rate > 0) || !(svc > 0)) return 0
    var wk = TtlEcon.weekKey()
    if (!rec.stipWk || rec.stipWk.wk !== wk) rec.stipWk = { wk: wk, base: Number(rec.treasury || 0), paid: 0 }
    var cap = Math.floor(Number(rec.stipWk.base) * this.num(this.conf().stipend_cap_pct, 0.2)) - Number(rec.stipWk.paid || 0)
    var pay = Math.max(0, Math.min(rate * svc, cap, Number(rec.treasury || 0)))
    if (pay <= 0) {
      TtlNations.save(server, all)
      return 0
    }
    rec.treasury = Number(rec.treasury || 0) - pay
    rec.stipWk.paid = Number(rec.stipWk.paid || 0) + pay
    TtlNations.save(server, all)
    return pay
  },

  complete(server, key, rid, player) {
    var b = this.board(server)
    var n = this.nb(b, key)
    var row = n.list.filter(x => x.rid === rid)[0]
    if (!row || row.state !== 'taken') return 0
    var uuid = String(row.by)
    var svc = this.seen(server, uuid) ? this.serviceOf(server, key, row) : 0
    row.state = 'done'
    row.doneAt = Date.now()
    row.svc = svc
    row.day = this.day()
    TtlReq.write(server, b)
    var all = TtlNations.all(server)
    var rec = all[key]
    if (!rec.svc || typeof rec.svc !== 'object') rec.svc = {}
    rec.svc[uuid] = Number(rec.svc[uuid] || 0) + svc
    TtlNations.save(server, all)
    var pay = this.stipendTake(server, key, svc)
    var p = player || TtlSub.online(server, uuid)
    if (pay > 0) {
      if (p) TtlEcon.pay(server, p, pay, 'nation:stipend')
      else TtlAway.purse(server, uuid, pay, 'nation:stipend')
      TtlEcon.note(server, 'faucet', -pay, 'nation:stipend') // a transfer from the treasury, not new money
    }
    var d = this.def(row.duty) || { title: row.duty }
    if (typeof TtlObjectives !== 'undefined') try { TtlObjectives.count(server, key, 'duties', 1) } catch (e) { console.error(`[ttl] duties: objective count failed: ${e}`) }
    if (p && typeof TtlReq !== 'undefined') {
      try {
        var pr = TtlReq.pread(p)
        TtlReq.markBook(p, pr, 'nation', 'daily')
        TtlReq.pwrite(p, pr)
      } catch (e) {
        console.error(`[ttl] duties: book stage failed: ${e}`)
      }
    }
    var what = `duty "${d.title}" done: +${svc} service${pay > 0 ? `, a stipend of ${TtlEcon.text(pay)}` : ''}`
    try {
      TtlAway.note(server, uuid, 'request', { place: String(rec.name), what: what }, { coins: 0, key: `duty:${key}:${rid}` })
    } catch (e) {
      console.error(`[ttl] duties: ledger line failed: ${e}`)
    }
    console.info(`[ttl] duties: ${row.name || uuid} finished ${row.duty} (${rid}) of ${rec.name}: service +${svc} (${rec.svc[uuid]}), stipend ${pay}`)
    if (p) this.titles(server, p, { key: key, rec: TtlNations.all(server)[key] })
    return svc
  },

  // Titles at the service thresholds (titles only, GR6): stage ttl.title.<id>, persistentData ttl.titles.
  titles(server, player, nat) {
    var rec = nat.rec || TtlNations.all(server)[nat.key]
    var have = Number(((rec || {}).svc || {})[String(TtlLife.uuid(player))] || 0)
    ;(this.conf().titles || []).forEach(t => {
      var id = String(t.id)
      if (have < Number(t.at) || player.stages.has(`ttl.title.${id}`)) return
      player.stages.add(`ttl.title.${id}`)
      var raw = String(player.persistentData.getString('ttl.titles') || '')
      var list = raw ? raw.split(',') : []
      if (list.indexOf(id) < 0) list.push(id)
      player.persistentData.putString('ttl.titles', list.join(','))
      var title = String(t.title).replace('{nation}', String(rec.name))
      player.tell(Text.gold(`Title earned: ${title} (${have} service).`))
      console.info(`[ttl] duties: ${player.username} earned the title ${title}`)
    })
  },

  setStipend(server, player, bronze) {
    var nat = TtlNations.requireOwner(server, player)
    var n = Math.floor(Number(bronze))
    if (!(n >= 0)) throw 'amount: a stipend is a number of bronze per service point (0 = none)'
    var cap = Math.floor(Number(nat.rec.treasury || 0) * this.num(this.conf().stipend_cap_pct, 0.2))
    if (n > cap) throw `cap: a stipend above ${Math.round(this.num(this.conf().stipend_cap_pct, 0.2) * 100)}% of the treasury (${TtlEcon.text(cap) || '0 bronze'}) is refused`
    var all = TtlNations.all(server)
    all[nat.key].stipend = n
    TtlNations.save(server, all)
    console.info(`[ttl] duties: ${nat.rec.name} pays a stipend of ${n} bronze per service point (${player.username})`)
    return n
  },

  // ---- reading ---------------------------------------------------------------------------------------------------------

  lines(server, key, player) {
    var rec = TtlNations.all(server)[key] || {}
    var list = this.rowsOf(server, key)
    var self = this
    var per = this.num(this.conf().duties_per_day, 3)
    var out = [`  duties today (${list.length} of ${per}; stipend ${Number(rec.stipend || 0) > 0 ? `${TtlEcon.text(Number(rec.stipend))} a service point` : 'none'}):`]
    if (!list.length) out.push('    none: no shortage was found at the last world_day')
    list.forEach((r, i) => {
      var d = self.def(r.duty) || { title: r.duty, service: 1 }
      var st = r.state === 'done' ? `[done by ${r.name}]` : r.state === 'taken' ? `[held by ${r.name}]` : '[open]'
      out.push(`    ${i + 1}. ${st} ${d.title}: ${r.what || d.text} (service ${d.service}${d.owner_only ? ', the owner' : ''})`)
    })
    if (player) {
      var mine = Number((rec.svc || {})[String(TtlLife.uuid(player))] || 0)
      out.push(`  your service: ${mine}${list.some(r => r.state === 'open') ? ' · take one: /ttl nation duties take <n>' : ''}`)
    }
    return out
  },

  // ---- triggers kept here ----------------------------------------------------------------------------------------------

  wardPatrols(server, key, region) {
    try {
      return Number((((TtlMandate.read(server).regions || {})[String(region)]) || {}).patrols || 0)
    } catch (e) {
      return 0
    }
  },

  // Next Monday's bill: upkeep per chunk x claimed chunks x the multipliers nations.js applies, plus what is owed.
  billOf(server, key) {
    var rec = TtlNations.all(server)[key]
    var team = TtlNations.teamByKey(key)
    if (!rec || !team || !TtlNations.conf().treasury.upkeep) return 0
    var per = 0
    try {
      per = TtlEcon.fee('upkeep_per_chunk_week')
    } catch (e) {
      return 0
    }
    var mult = 1
    try {
      if (typeof TtlOffice !== 'undefined') mult *= Number(TtlOffice.effect(server, key, 'upkeep', 1))
      if (typeof TtlWar !== 'undefined') mult *= Number(TtlWar.upkeepMult(server, key))
      if (typeof TtlNationMarket !== 'undefined') mult *= Number(TtlNationMarket.upkeepMult(server, key))
      if (typeof TtlCouncil !== 'undefined') mult *= Number(TtlCouncil.effect(server, key, 'upkeep', 1))
    } catch (e) {
      console.warn(`[ttl] duties: upkeep multipliers unread: ${e}`)
    }
    return Math.round(per * TtlNationClaims.count(team) * mult) + Number(rec.owed || 0)
  }
}

TtlDay.step(TtlDuties.num(((typeof TtlData !== 'undefined' && TtlData.requests && TtlData.requests.nation) || {}).step_order, 56), 'duties', (server, day) => TtlDuties.daily(server))

// ward: the week's won patrols of a ward the nation keeps are short from ward_weekday (UTC) on; done when one more is won.
TtlDuties.trigger('ward', {
  open(server, key) {
    if (typeof TtlMandate === 'undefined') return []
    var wd = new Date().getUTCDay()
    var from = TtlDuties.num(TtlDuties.conf().ward_weekday, 4)
    if (!(wd === 0 || wd >= from)) return []
    var need = TtlDuties.num((TtlMandate.part('ward') || {}).patrols_week, 2)
    return TtlMandate.wardsOf(server, key).filter(id => TtlDuties.wardPatrols(server, key, id) < need)
      .map(id => ({ ref: String(id), what: `${TtlMandate.title(id)}: ${TtlDuties.wardPatrols(server, key, id)} of ${need} patrols won this week` }))
  },
  done(server, key, row) {
    return TtlDuties.wardPatrols(server, key, row.ref) > Number(row.n0 || 0)
  }
})

// garrison: settlements' guard posts come with CL4 (Wave 6); until then no settlement asks for guards.
TtlDuties.trigger('garrison', { open: (server, key) => [] })

// bill: the treasury holds less than next Monday's upkeep (and any debt).
TtlDuties.trigger('bill', {
  open(server, key) {
    var bill = TtlDuties.billOf(server, key)
    var t = Number(TtlNations.all(server)[key].treasury || 0)
    return bill > 0 && t < bill ? [{ ref: 'bill', what: `the treasury holds ${TtlEcon.text(t) || '0 bronze'} of next Monday's ${TtlEcon.text(bill)}` }] : []
  },
  done(server, key, row) {
    return Number(TtlNations.all(server)[key].treasury || 0) >= TtlDuties.billOf(server, key)
  }
})

// tribe: a tribe sworn to the nation unfed for 7 days (GD-T2); done when it is fed again.
TtlDuties.trigger('tribe', {
  open(server, key) {
    if (typeof TtlTribes === 'undefined') return []
    var all = TtlTribes.read(server).tribes || {}
    return TtlTribes.swornTo(server, key).filter(id => Number((all[id] || {}).unfed || 0) >= 7)
      .map(id => ({ ref: String(id), what: `${(TtlTribes.def ? (TtlTribes.def(id) || {}).title : '') || id} were not fed for ${Number(all[id].unfed)} days` }))
  },
  done(server, key, row) {
    var r = ((TtlTribes.read(server).tribes || {})[String(row.ref)]) || {}
    return r.sworn !== String(key) || Number(r.unfed || 0) < 7
  }
})

// shipment: an open export contract whose Warehouse lacks this week's units (GD-T9); done when it holds them.
TtlDuties.trigger('shipment', {
  open(server, key) {
    if (typeof TtlContracts === 'undefined' || typeof TtlWorkers === 'undefined') return []
    return TtlContracts.of(server, key).filter(c => TtlWorkers.count(server, key, c.item) < Number(c.units))
      .map(c => ({ ref: String(c.n), what: `contract #${c.n} with ${TtlMarket.title(c.market)} needs ${c.units} ${String(c.item).replace(/^minecraft:/, '').replace(/_/g, ' ')} in the Warehouse` }))
  },
  done(server, key, row) {
    var c = TtlContracts.of(server, key).filter(x => String(x.n) === String(row.ref))[0]
    return !c || TtlWorkers.count(server, key, c.item) >= Number(c.units)
  }
})

// envoy: a Notice envoy (GD-T12b) waits 3 days for the owner's answer.
TtlDuties.trigger('envoy', {
  open(server, key) {
    if (typeof TtlNotice === 'undefined') return []
    return TtlNotice.waiting(server, key, 3).map(e => ({ ref: String(e.id), what: `an envoy of ${e.w} waits at your Town Hall` }))
  },
  done(server, key, row) {
    return typeof TtlNotice === 'undefined' || !(TtlNotice.view(server, key).ev || []).some(e => String(e.id) === String(row.ref) && e.state === 'open')
  }
})

// Players: /ttl nation duties                     today's duties of your nation and your service
//          /ttl nation duties take <n|duty>        hold one (at most [limits] held.nation)
//          /ttl nation duties done                 report: held duties whose shortage is gone complete
//          /ttl nation duties drop <n|duty>        give a held duty back
//          /ttl nation stipend [<bronze>]          the stipend per service point (the owner sets it)
// Ops:     /ttl nation duties test <player> roll | daily | fake <duty> on|off | reset | svc <n>
//          /ttl nation duties expect <player> count <n> | listed <duty> yes|no | state <duty> open|taken|done|none | held <n> |
//                                    svc <n> | stipend <n> | trytake <ref> ok|<reason> | trydone ok|<reason> |
//                                    trystipend <bronze> ok|<reason> | title <id> yes|no
ServerEvents.commandRegistry(event => {
  var { commands: Commands, arguments: Arguments } = event
  var server = ctx => ctx.source.getServer()
  var say = (ctx, line) => ctx.source.sendSystemMessage(Text.of(line))
  var ops = src => src.hasPermission(2)
  var words = ctx => String(Arguments.GREEDY_STRING.getResult(ctx, 'args')).trim().split(/\s+/).filter(w => w !== '')
  var logged = fn => ctx => {
    try {
      return fn(ctx)
    } catch (e) {
      console.info(`[ttl] duties: command refused: ${e}`)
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
      console.info(`[ttl] duties: ${p.username} refused: ${e}`)
      return 0
    }
  }
  var who = (s, name) => {
    var p = s.getPlayerList().getPlayerByName(String(name))
    if (!p) throw `no player ${name} online`
    return p
  }
  var reason = e => (/only the owner/.test(String(e)) ? 'notowner' : /not in a nation|in no nation/.test(String(e)) ? 'nonation' : String(e).split(':')[0])

  var test = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var nat = TtlNations.require(s, p)
    if (a[1] === 'roll') TtlDuties.roll(s, nat.key, true)
    else if (a[1] === 'daily') TtlDuties.daily(s)
    else if (a[1] === 'fake') {
      if (!TtlDuties.def(a[2])) throw `no duty ${a[2]}`
      var b = TtlDuties.board(s)
      if (!b.ntest[nat.key]) b.ntest[nat.key] = {}
      if (a[3] === 'off') delete b.ntest[nat.key][a[2]]
      else b.ntest[nat.key][a[2]] = 1
      TtlReq.write(s, b)
    } else if (a[1] === 'reset') {
      var br = TtlDuties.board(s)
      delete br.nation[nat.key]
      delete br.ntest[nat.key]
      TtlReq.write(s, br)
      var all = TtlNations.all(s)
      delete all[nat.key].svc
      delete all[nat.key].stipend
      delete all[nat.key].stipWk
      TtlNations.save(s, all)
    } else if (a[1] === 'svc') {
      var al = TtlNations.all(s)
      if (!al[nat.key].svc) al[nat.key].svc = {}
      al[nat.key].svc[String(TtlLife.uuid(p))] = Number(a[2] || 0)
      TtlNations.save(s, al)
    } else throw 'nation duties test <player> roll | daily | fake <duty> on|off | reset | svc <n>'
    say(ctx, `duties: test ${a.slice(1).join(' ')} done`)
    return 1
  }

  var expect = ctx => {
    var s = server(ctx)
    var a = words(ctx)
    var p = who(s, a[0])
    var want = a[a.length - 1]
    var nat = TtlNations.require(s, p)
    var list = TtlDuties.rowsOf(s, nat.key)
    var rec = TtlNations.all(s)[nat.key]
    var got
    if (a[1] === 'count') got = String(list.length)
    else if (a[1] === 'listed') got = list.some(r => r.duty === a[2]) ? 'yes' : 'no'
    else if (a[1] === 'state') {
      var r = list.filter(x => x.duty === a[2])
      got = r.length ? r[r.length - 1].state : 'none'
    } else if (a[1] === 'held') got = String(list.filter(x => x.state === 'taken' && x.by === String(TtlLife.uuid(p))).length)
    else if (a[1] === 'svc') got = String(Number((rec.svc || {})[String(TtlLife.uuid(p))] || 0))
    else if (a[1] === 'stipend') got = String(Number(rec.stipend || 0))
    else if (a[1] === 'title') got = p.stages.has(`ttl.title.${a[2]}`) ? 'yes' : 'no'
    else if (a[1] === 'trytake' || a[1] === 'trydone' || a[1] === 'trystipend') {
      try {
        if (a[1] === 'trytake') TtlDuties.take(s, p, a[2])
        else if (a[1] === 'trydone') TtlDuties.done(s, p)
        else TtlDuties.setStipend(s, p, a[2])
        got = 'ok'
      } catch (e) {
        console.info(`[ttl] duties: refused: ${e}`)
        got = reason(e)
      }
    } else throw 'nation duties expect <player> count|held|svc|stipend <n> | listed <duty> yes|no | state <duty> <s> | title <id> yes|no | trytake <ref> | trydone | trystipend <bronze> ok|<reason>'
    if (got !== want) throw `duties ${a.join(' ')}: expected ${want}, got ${got}`
    say(ctx, `duties ${a.join(' ')} as expected`)
    return 1
  }

  var board = (ctx, p) => {
    var s = server(ctx)
    var nat = TtlNations.require(s, p)
    TtlDuties.titles(s, p, nat)
    p.tell(Text.gold(`Duties of ${nat.rec.name}:`))
    TtlDuties.lines(s, nat.key, p).forEach(l => p.tell(Text.of(l)))
    return 1
  }

  event.register(Commands.literal('ttl').then(Commands.literal('nation')
    .then(Commands.literal('duties')
      .executes(own(board))
      .then(Commands.literal('take').then(Commands.argument('ref', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlDuties.take(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'ref')))
        p.tell(Text.green(`You hold the duty "${(TtlDuties.def(r.duty) || {}).title || r.duty}": ${r.what}. Report with /ttl nation duties done.`))
        return 1
      }))))
      .then(Commands.literal('done').executes(own((ctx, p) => {
        var n = TtlDuties.done(server(ctx), p)
        p.tell(Text.green(`${n} dut${n === 1 ? 'y' : 'ies'} done.`))
        return 1
      })))
      .then(Commands.literal('drop').then(Commands.argument('ref', Arguments.STRING.create(event)).executes(own((ctx, p) => {
        var r = TtlDuties.drop(server(ctx), p, String(Arguments.STRING.getResult(ctx, 'ref')))
        p.tell(Text.gray(`You gave the duty "${(TtlDuties.def(r.duty) || {}).title || r.duty}" back.`))
        return 1
      }))))
      .then(Commands.literal('test').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(test))))
      .then(Commands.literal('expect').requires(ops).then(Commands.argument('args', Arguments.GREEDY_STRING.create(event)).executes(logged(expect)))))
    .then(Commands.literal('stipend')
      .executes(own((ctx, p) => {
        var nat = TtlNations.require(server(ctx), p)
        var n = Number(nat.rec.stipend || 0)
        p.tell(Text.gold(`Stipend of ${nat.rec.name}: ${n > 0 ? `${TtlEcon.text(n)} per service point` : 'none'} (at most ${Math.round(TtlDuties.num(TtlDuties.conf().stipend_cap_pct, 0.2) * 100)}% of the treasury a week).`))
        return 1
      }))
      .then(Commands.argument('bronze', Arguments.INTEGER.create(event)).executes(own((ctx, p) => {
        var n = TtlDuties.setStipend(server(ctx), p, Number(Arguments.INTEGER.getResult(ctx, 'bronze')))
        p.tell(Text.green(n > 0 ? `Stipend set: ${TtlEcon.text(n)} per service point.` : 'Stipend off.'))
        return 1
      }))))))
})
