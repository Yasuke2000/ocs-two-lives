"""Write receipts for the smaller western sites (spec below)."""
import json
from pathlib import Path
R = Path(r"C:\ttl\r2-src\world\build\receipts")
SRC = {
    "MAP": ("https://www.ten-sura.com/map", "Official world guide: western nations geography (later states separated)"),
    "S4": ("https://www.ten-sura.com/anime/tensura/intro/3rd", "Official later-season intro: Kingdom of Siltrosso / Rosso family; El Dorado identity"),
    "E08": ("https://www.ten-sura.com/anime/tensura/story/no8", "Ep. 8: Shizu's backstory (Leon exists before E10)"),
    "E48": ("https://www.ten-sura.com/anime/tensura/story/no51", "Ep. 48: Octagram/Guy context (no palace exterior)"),
    "E65": ("https://www.ten-sura.com/anime/tensura/story/no69", "Ep. 65: later rescue context; does not show Ballachia"),
    "E76": ("https://www.ten-sura.com/anime/tensura/story/no81", "Ep. 76: Council of the West geography/context only"),
    "COLEUS": ("https://www.ten-sura.com/news/anime/tensura/news/post/8574", "Official OVA notice: desert kingdom Coleus between Englassia and Lubelius (later than E10)"),
    "RAJA": ("https://www.ten-sura.com/news/anime/tensura/news/post/7828", "Official Scarlet Bond notice: Raja, Queen Towa, miners (movie continuity)"),
    "GC18": ("https://gcnovels.jp/book/1164", "GC Novels vol. 18 publisher page (late context, no exterior)"),
    "GC19": ("https://gcnovels.jp/book/1245", "GC Novels vol. 19 publisher page (late context, no exterior)"),
    "TSV": ("C:/ttl/r2-handover/06-lore-en-bronnen/sites.tsv", "Handover site row: action/scope for this anchor"),
    "OWN": ("(none)", "No primary source for this pin: our interpretation (no primary source)"),
}
COMMON_CHECK = "lerfing_or_paulzero: none used"
def write(id, title, status, anchor, boxes, jobs, programs, srcs, literal, interp, checks, refs=None, removed=None):
    d = {"id": id, "title": title, "status": status, "anchor_xyz": anchor, "boxes_placed": boxes, "job_ids": jobs,
         "programs": programs, "sources": [{"url": SRC[s][0], "what": SRC[s][1]} for s in srcs],
         "literal": literal, "interpretation": interp, "checks": dict(checks, lerfing_or_paulzero="none"),
         "ref_images": refs or [], "after_render": f"world/build/refs/{id}/after_heightmap.png"}
    if removed:
        d["removed"] = removed
    (R / f"{id}.json").write_text(json.dumps(d, indent=1), encoding="utf-8")

P = "world/build/programs/"
write("siltrosso", "Siltrosso - independent coastal kingdom seat (Rosso family), small", "BUILT", [-2434, 65, -1508],
      [{"what": "market square + well + stalls at the falmuth_road end, Rosso palazzo with loggia and corner tower, counting house, chapel, 10 houses, harbour street, pier with lanterns, harbour watchtower", "from": [-2550, 42, -1565], "to": [-2395, 120, -1462]}],
      ["j20261124-005224-505"], [P + "siltrosso/gen_siltrosso.py", P + "siltrosso/siltrosso.json"], ["S4", "MAP", "TSV"],
      "Official later season names the Kingdom of Siltrosso and the Rosso family; no city view. sites.tsv: independent polity, not a Falmuth claim.",
      "Warm Mediterranean-merchant look (sandstone/terracotta stucco, brick roofs) is ours, chosen to set it apart from Falmuth. Counting house is an inert building. Scale: small capital-town.",
      {"walkable_in_out": "falmuth_road -> square -> harbour street -> pier: 175 steps, 0 blocked", "no_floating": "foundations to lowest terrain per house; pier on log piles into the seabed", "roads_water_kept": "falmuth_road ends in the square (kept); coast kept; v1 had one house on the road edge -> undone and rebuilt without it"},
      removed=[{"job": "j20261124-004126-371", "status": "REMOVED", "why": "v1 house at (-2420,-1500) clipped the falmuth_road; undone (j20261124-005205-500), v2 skips plots on roads"}])
write("ballachia", "Ballachia - neutral traveller court (small)", "BUILT", [-2455, 72, -460],
      [{"what": "plant preclear, packed-earth court, handover roadside_lodging + covered_weighing_pavilion + market_and_wagon (unchanged), well, hitching rail, waymark", "from": [-2484, 66, -476], "to": [-2429, 95, -433]},
       {"what": "trail north to the Blumund-Englassia-Lubelius road", "from": [-2466, 65, -667], "to": [-2445, 85, -470]}],
      ["j20261124-004220-379", "j20261124-004222-380"], [P + "ballachia/gen_ballachia.py", P + "ballachia/ballachia.json", P + "ballachia/road_north.json"], ["E65", "MAP", "TSV"],
      "Official material gives no Ballachia city view; later events (chains, cages, rescue) are excluded.",
      "The handover's three original structures arranged as a roadside traveller court; no cast, no cages. Small by design.",
      {"walkable_in_out": "Blumund road -> trail -> court -> lodging door: 218 steps, 0 blocked", "no_floating": "structures' own floors on y71 plate; well basin dug in", "roads_water_kept": "no road or water in the plate; natural lava at (-2400,~71,-510) left outside"})
write("englassia_road", "Englassia road shelter (project original)", "BUILT", [-2650, 73, -520],
      [{"what": "timber roadside shelter, benches, hay, well, signpost", "from": [-2662, 67, -532], "to": [-2638, 110, -508]},
       {"what": "trail north to the Blumund road", "from": [-2656, 66, -667], "to": [-2644, 85, -522]},
       {"what": "trail east to Ballachia", "from": [-2647, 64, -523], "to": [-2451, 80, -474]}],
      ["j20261124-004241-393", "j20261124-004243-394", "j20261124-004244-395"], [P + "englassia_road/gen_englassia_road.py", P + "englassia_road/shelter.json", P + "englassia_road/road_north.json", P + "englassia_road/road_east.json"], ["MAP", "TSV"],
      "Project-original pin; no canon claim.", "Small open shelter on the new Englassia-Ballachia link; no sovereignty claim.",
      {"walkable_in_out": "Blumund road -> shelter: 156 steps, 0 blocked (only a test line into a tree trunk)", "no_floating": "posts on cobble footings", "roads_water_kept": "new trails only"})
write("coleus", "Coleus - small desert border settlement (qualified)", "BUILT", [-3520, 69, -860],
      [{"what": "mud-brick enclosure with S/N sandstone gates, yard with well and awnings, 6 flat-roofed houses, domed customs house, palms", "from": [-3548, 62, -888], "to": [-3492, 109, -786]},
       {"what": "sandstone road south gate -> end of the royal approach (-3520,-787)", "from": [-3525, 62, -846], "to": [-3515, 76, -785]},
       {"what": "trail west -> Lubelius east link", "from": [-3672, 61, -804], "to": [-3517, 75, -766]}],
      ["j20261124-004346-404", "j20261124-004347-406", "j20261124-004349-408"], [P + "coleus/gen_coleus.py", P + "coleus/coleus.json", P + "coleus/road_south.json", P + "coleus/road_west.json"], ["COLEUS", "TSV"],
      "Official OVA notice places a separate desert kingdom Coleus between Englassia and Lubelius; it is later than E10. sites.tsv: hold_boundary_and_plots.",
      "Only a walled desert border/caravan post: no palace, no OVA events, no Violet. Desert cues (sandstone, mud brick, palms) follow the OVA concept but the plan is ours.",
      {"walkable_in_out": "royal approach end -> south gate -> yard -> north gate: 97 steps, only the well in my test line", "no_floating": "walls on sandstone footings", "roads_water_kept": "royal approach kept and joined"})
write("heaven_tower", "Heaven Tower - qualified landmark", "BUILT", [-4200, 73, -200],
      [{"what": "stepped sandstone platform, 4 obelisks, tapering tower to ~y140 with bands and pyramidal cap, sealed great door frame (closed), east stairs", "from": [-4222, 66, -222], "to": [-4170, 150, -178]},
       {"what": "sandstone link to the end of the western desert caravan road", "from": [-4185, 66, -210], "to": [-4135, 80, -195]}],
      ["j20261124-004448-428", "j20261124-004450-430"], [P + "heaven_tower/gen_heaven_tower.py", P + "heaven_tower/heaven_tower.json", P + "heaven_tower/road_east.json"], ["GC18", "GC19", "TSV"],
      "Publisher pages give late context only; no exterior.", "Sandstone profile, steps and a closed opening frame are our design; door sealed (no open gate, no transfer, no damage, no NPCs).",
      {"walkable_in_out": "caravan road -> stairs -> door landing: 53 steps, 0 blocked; same way down", "no_floating": "solid platform on desert", "roads_water_kept": "caravan road kept and joined"})
for (id, title, anchor, job, box, roadjob, srcs, lit, interp, walk) in (
    ("morgdahl", "Morgdahl - original mill only", [-3200, 72, 330], "j20261124-004805-443", ([-3246, 60, 284], [-3154, 120, 376]), "j20261124-004817-451", ["E76", "TSV"],
     "Council-of-the-West context only; no primary production evidence.", "Windmill with sails, granary hall, two farm plots, two houses; no ruler or national claims.", "belt road -> granary door: link 12 steps; belt road walked end-to-end after the lava fix: 0 blocked"),
    ("raja", "Raja - early mining town (pre-crisis variant)", [-2850, 74, 360], "j20261124-004806-444", ([-2902, 57, 308], [-2798, 120, 412]), "j20261124-004901-467", ["RAJA", "TSV"],
     "Official movie notice: Raja, Queen Towa and miners (later, movie continuity).", "Ordinary working mining town only: timber headframe over a ladder shaft to a small ore gallery with rail, smithy (blast furnace/anvil), ore pile, well, 7 houses. No cured lake, no exhausted mine, no tribute, no Towa.", "belt road -> gravel link -> headframe: 32 steps, 0 blocked"),
    ("nostraille", "Nostraille - original wool hall only", [-2550, 76, 330], "j20261124-004807-445", ([-2596, 63, 284], [-2504, 120, 376]), "j20261124-004821-454", ["E76", "TSV"],
     "Later Council context only; no documentary architecture.", "Wool market hall (looms, wool bales), sheep pen, three houses; a project proposal, not canon industry.", "belt road -> hall door: link 6 steps"),
):
    write(id, title, "BUILT", anchor, [{"what": "settlement program (terrain-aware, houses skip road corridors)", "from": box[0], "to": box[1]}, {"what": "trail to the western belt road", "job": roadjob}],
          [job, roadjob], [P + "belt/gen_belt.py", P + f"{id}/{id}.json", P + f"{id}/road_link.json"], srcs, lit, interp,
          {"walkable_in_out": walk, "no_floating": "every house founded to the lowest terrain column of its plot", "roads_water_kept": "western belt road kept; houses placed only off its corridor"},
          removed=([{"job": "j20261124-004819-452", "status": "REMOVED", "why": "first mine link ran over a house roof; undone (j20261124-004843-463) and re-laid between houses"}] if id == "raja" else None))
for (id, title, anchor, job, box, roadjob, interp, walk) in (
    ("rostia", "Rostia - Duchy of Rostia, a duke's seat (not a capital)", [-2780, 72, 200], "j20261124-004808-446", ([-2836, 42, 144], [-2724, 120, 256]), "j20261124-004823-455",
     "Stone manor hall with side tower and walled garden, chapel of the Western Church, five houses; trail to the belt road.", "manor -> trail -> belt road (151 blocks, y68..74)"),
    ("yuzalgh", "Yuzalgh - hamlet", [-2350, 76, 300], "j20261124-004809-448", ([-2388, 63, 262], [-2312, 120, 338]), "j20261124-004825-456",
     "Three houses, well and a wheat field by the belt road.", "well -> belt road: 12 blocks"),
    ("yggdonia", "Yggdonia - hamlet with watchtower", [-2150, 76, -80], "j20261124-004810-449", ([-2190, 59, -120], [-2110, 120, -40]), "j20261124-004935-480",
     "Watchtower, well, houses; trail east to the belt road.", "well -> belt road: 111 steps, 0 blocked"),
    ("ghastone", "Ghastone - caravanserai at the belt/caravan road junction", [-3200, 73, -300], "j20261124-004811-450", ([-3248, 62, -348], [-3152, 120, -252]), "j20261124-004828-459",
     "Mud-brick caravanserai (rooms round a yard, well, two gates), two market awnings, watchtower.", "caravanserai south gate -> caravan road: 7 blocks; caravan road walked 940 steps, 0 blocked after ramp fix"),
):
    write(id, title, "BUILT", anchor, [{"what": "modest settlement program", "from": box[0], "to": box[1]}, {"what": "trail to the nearest road", "job": roadjob}], [job, roadjob],
          [P + "belt/gen_belt.py", P + f"{id}/{id}.json", P + f"{id}/road_link.json"], ["OWN", "MAP"],
          "Map pin only. Our interpretation (no primary source).", interp + " Our interpretation (no primary source).",
          {"walkable_in_out": walk, "no_floating": "foundations to lowest terrain column", "roads_water_kept": "kept; houses avoid road corridors"},
          removed=([{"job": "j20261124-004827-457", "status": "REMOVED", "why": "first trail crossed a house/farm; undone (j20261124-004920-475) and re-routed"}] if id == "yggdonia" else None))
write("el_dorado", "El Dorado - Leon's older seat (modest, qualified)", "BUILT", [-4940, 71, 3164],
      [{"what": "white walled court with gilded gate, processional court, seat hall with flat terrace roof and gold dome, throne, two garden basins, 6 houses outside", "from": [-5022, 52, 3082], "to": [-4858, 140, 3246]},
       {"what": "diorite road east gate -> start of el_dorado_volcanic_way", "from": [-4911, 61, 3159], "to": [-4836, 75, 3169]}],
      ["j20261124-005121-488", "j20261124-005126-489"], [P + "el_dorado/gen_el_dorado.py", P + "el_dorado/el_dorado.json", P + "el_dorado/road_east.json"], ["S4", "E08", "TSV"],
      "Official intro names El Dorado (Leon's realm); Leon exists before E10. No appearance or plan.", "Kept modest: white/gold seat court, not a golden city; no ritual, no Shizu, no visitors.",
      {"walkable_in_out": "volcanic way walked from its start: 1532 steps, 0 blocked; court reachable via east gate", "no_floating": "foundations to terrain", "roads_water_kept": "volcanic way kept; a 6-deep dip on the link was embanked"})
write("frost_palace", "White Ice Palace of Guy Crimson - exterior vista only", "BUILT", [-2736, 102, -3955],
      [{"what": "snow/ice terraces, sealed hall with ice buttresses and glass lancets, stepped ice roof, central and four corner spires, sealed ice door, forecourt pylons and steps", "from": [-2790, 95, -3990], "to": [-2682, 190, -3918]},
       {"what": "packed-ice link from forecourt steps to the forecourt road", "from": [-2743, 95, -3930], "to": [-2729, 110, -3908]}],
      ["j20261124-005042-487", "j20261124-005136-490"], [P + "frost_palace/gen_frost_palace.py", P + "frost_palace/frost_palace.json", P + "frost_palace/road_link.json"], ["MAP", "E48", "TSV"],
      "Official guide: frozen northern continent and Guy's White Ice Palace; no published plan.", "Exterior landmark only (frozen_inland_no_visit): no door, no interior, no Walpurgis or entourage. Architecture is ours.",
      {"walkable_in_out": "forecourt road -> steps -> forecourt and back; palace itself sealed by design", "no_floating": "on the y101 plate", "roads_water_kept": "forecourt road kept; mountains behind untouched"})
print("ok")
