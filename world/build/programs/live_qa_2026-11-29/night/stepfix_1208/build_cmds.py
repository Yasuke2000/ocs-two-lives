import json, plan
from steps import STEPS
plan.THR = 2
SKIP = {1: "waystation access stair (Midway, 361 79 -1131): cobblestone steps up from the road, 1-block rises, intended",
        2: "same stair as #1"}
orig = plan.load
def patched(i, tag):
    b = orig(i, tag)
    if i == 12 and tag == "before":
        for y in range(189, 193): b[(-4407, y, 3376)] = "dirt"
        b[(-4407, 193, 3376)] = "dirt_path"
    return b
plan.load = patched
allc, seen, report, expect = [], set(), [], {}
PRE = {12: [f"execute in minecraft:overworld run setblock -4407 {y} 3376 minecraft:dirt" for y in range(189, 193)]
       + ["execute in minecraft:overworld run setblock -4407 193 3376 minecraft:dirt_path"]}
for i in range(len(STEPS)):
    if i in SKIP:
        report.append({"i": i, "step": STEPS[i], "result": "skip", "why": SKIP[i]}); continue
    T, H, T0, v0, err = plan.plan(i)
    if err:
        report.append({"i": i, "step": STEPS[i], "result": err}); continue
    cmds, why, exp = plan.commands(i, T, H, patched(i, "before"))
    if why:
        report.append({"i": i, "step": STEPS[i], "result": "blocked", "why": sorted(set(why))}); continue
    cmds = PRE.get(i, []) + cmds
    if i == 12:
        for y in range(189, 193): exp[(-4407, y, 3376)] = "dirt"
    ch = {f"{c[0]},{c[1]}": [T0[c] / 2, T[c] / 2] for c in T if T[c] != T0[c]}
    report.append({"i": i, "step": STEPS[i], "result": "fix" if ch else "none", "viol": len(v0), "changes": ch, "cmds": len(cmds)})
    for c in cmds:
        if c not in seen: seen.add(c); allc.append(c)
    for k, v in exp.items(): expect[f"{k[0]},{k[1]},{k[2]}"] = v
open("cmd_steps.txt", "w").write("\n".join(allc) + "\n")
json.dump({"report": report, "expect": expect}, open("plan_steps.json", "w"), indent=1, default=str)
for r in report: print(r["i"], r["step"][0], r["step"][1:], r["result"], r.get("viol", ""), r.get("why", "") or len(r.get("changes", {})))
print(len(allc), "commands")
