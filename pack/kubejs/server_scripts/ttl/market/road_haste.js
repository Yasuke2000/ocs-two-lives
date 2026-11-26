// priority: 0
// Road haste (EP3, world/build/ECONOMY_POLITICS_DESIGN.md §6.2; knobs design/data/market.toml [road_haste]): a Life 2 soul
// standing on a road surface block (`blocks`) inside a road corridor gets Speed I for `seconds`, refreshed every `ticks`.
// A corridor = a world road of generated/market_graph.js or a laid chartered road (life/road_charter.js), within the road's
// half width + 2 + half the polyline step of a kept point. One poll over the online souls only (no block scan); the point
// index (32-block cells) is rebuilt when the set of laid charters changes.
// API: TtlRoadHaste.onRoad(server, player) -> true when the player stands on a road (tests: `ttl road charter expect <p> haste`).
const TtlRoadHaste = {
  CELL: 32,
  index: null,
  stamp: '',

  conf() {
    return (TtlData.market && TtlData.market.road_haste) || {}
  },

  // {"cx,cz": [[x, z, reach], ...]} over every road point.
  build(server) {
    var laid = typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.laidRoads(server) : {}
    var stamp = Object.keys(laid).sort().join(',')
    if (this.index && stamp === this.stamp) return this.index
    var g = typeof TtlMarketGraph !== 'undefined' ? TtlMarketGraph : { roads: {}, step: 8 }
    var step = Number(g.step || 8)
    var idx = {}
    var self = this
    var add = (pts, half) => {
      var reach = Number(half) + 2 + step / 2
      pts.forEach(p => {
        var k = `${Math.floor(p[0] / self.CELL)},${Math.floor(p[1] / self.CELL)}`
        if (!idx[k]) idx[k] = []
        idx[k].push([p[0], p[1], reach])
      })
    }
    Object.keys(g.roads || {}).forEach(id => add(g.roads[id].pts, g.roads[id].half || 2))
    var half = typeof TtlRoadCharter !== 'undefined' ? TtlRoadCharter.num(TtlRoadCharter.conf().half, 2) : 2
    Object.keys(laid).forEach(id => {
      // A charter keeps its stakes' corners only: walk it at the graph's step.
      var pts = TtlTradeRoads.arcSamples(laid[id].pts).filter((s, i) => i % Math.max(1, Math.round(step)) === 0)
      add(pts, half)
    })
    this.index = idx
    this.stamp = stamp
    return idx
  },

  inCorridor(server, x, z) {
    var idx = this.build(server)
    var cx = Math.floor(x / this.CELL)
    var cz = Math.floor(z / this.CELL)
    for (var dx = -1; dx <= 1; dx++) {
      for (var dz = -1; dz <= 1; dz++) {
        var list = idx[`${cx + dx},${cz + dz}`]
        if (!list) continue
        for (var i = 0; i < list.length; i++) {
          var p = list[i]
          if ((p[0] - x) * (p[0] - x) + (p[1] - z) * (p[1] - z) <= p[2] * p[2]) return true
        }
      }
    }
    return false
  },

  onRoad(server, player) {
    if (TtlLife.phase(player) !== 'life2' || TtlLife.dimensionOf(player) !== TtlLife.OVERWORLD) return false
    var x = Math.floor(player.getX())
    var y = Math.floor(player.getY())
    var z = Math.floor(player.getZ())
    var level = server.getLevel(TtlLife.OVERWORLD)
    var under = String(level.getBlock(x, y - 1, z).id)
    var at = String(level.getBlock(x, y, z).id)
    var blocks = (this.conf().blocks || []).map(String)
    if (blocks.indexOf(under) < 0 && blocks.indexOf(at) < 0) return false
    return this.inCorridor(server, x + 0.5, z + 0.5)
  },

  poll(server) {
    var c = this.conf()
    if (c.enabled === false) return
    var secs = Number(c.seconds || 3)
    var self = this
    server.getPlayerList().getPlayers().forEach(p => {
      try {
        if (self.onRoad(server, p)) TtlCmd.run(server, `effect give ${p.username} minecraft:speed ${secs} 0 true`)
      } catch (e) {
        // the next poll tries again
      }
    })
  }
}

// The poll starts on the first tick after a (re)load with a stamp (a /reload does not fire ServerEvents.loaded).
TtlRoadHaste.started = false
ServerEvents.tick(event => {
  if (TtlRoadHaste.started) return
  TtlRoadHaste.started = true
  var server = event.server
  var stamp = String(Date.now())
  server.persistentData.putString('ttl.roadhaste.loop', stamp)
  var alive = () => String(server.persistentData.getString('ttl.roadhaste.loop')) === stamp
  var loop = () => server.scheduleInTicks(Math.max(10, Number(TtlRoadHaste.conf().ticks || 40)), () => {
    if (!alive()) return
    try {
      TtlRoadHaste.poll(server)
    } catch (e) {
      console.error(`[ttl] road haste: poll failed: ${e}`)
    }
    loop()
  })
  loop()
})
