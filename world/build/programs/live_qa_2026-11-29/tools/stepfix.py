"""Open 2+ steps left on the roads: around each, raise the lower road cell to one below its higher neighbour."""
import audit, roadfix, tops, mca, json
OW = "execute in minecraft:overworld run "
R = {r['id']: r for r in audit.ROADS}
cmds = []; spots = []
for rid in ('western_belt_road', 'frost_palace_forecourt', 'imperial_volcano_road', 'tempest_dwargon', 'eurazania_road',
            'blumund_englassia_lubelius', 'treyni_marsh_trail', 'siss_cavern_and_orc_trail', 'el_dorado_volcanic_way',
            'milim_river_road', 'siss_landing_trail', 'falmuth_road'):
    rows = audit.walk(R[rid])
    for r in audit.runs(audit.defects(R[rid], rows)):
        if r['kind'] != 'step': continue
        x, y, z = r['frm']
        if roadfix.protected(x, z) or roadfix.wetside(x, z, 1) or roadfix.near_other_road(rid, x, z): continue
        H = {}
        for a in range(-3, 4):
            for b in range(-3, 4):
                s = roadfix.surf(x + a, z + b)
                if s and not roadfix.protected(x + a, z + b): H[(x + a, z + b)] = s[0] + (0.5 if s[1] else 1.0) - 1.0
        raised = {}
        for _ in range(4):
            for c, h in list(H.items()):
                hi = max([H[n] for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)) if n in H] or [h])
                if hi - h > 1.25:
                    H[c] = hi - 1; raised[c] = int(hi - 1)
        for c, nh in raised.items():
            y0 = roadfix.surf(*c)[0]
            if nh - y0 > 4 or nh <= y0: continue
            cmds.append(f"{OW}clone {c[0]} {y0} {c[1]} {c[0]} {y0} {c[1]} {c[0]} {nh} {c[1]} replace force")
            cmds.append(f"{OW}fill {c[0]} {y0} {c[1]} {c[0]} {nh - 1} {c[1]} minecraft:dirt")
            cmds.append(f"{OW}fill {c[0]} {nh + 1} {c[1]} {c[0]} {nh + 2} {c[1]} minecraft:air replace #minecraft:replaceable")
        spots.append((rid, x, y, z, len(raised)))
print(len(spots), 'open steps,', len(cmds) // 3, 'cells raised')
for s in spots: print(s)
open('cmd_stepfix.txt', 'w').write("\n".join(cmds) + ("\n" if cmds else ""))
