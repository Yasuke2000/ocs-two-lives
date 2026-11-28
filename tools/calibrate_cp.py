#!/usr/bin/env python3
"""GD-B5 calibration (world/build/GRAND_DESIGN.md §3.8; formula v2 26/11/2026, v2.1 27/11/2026): do real fights go the way the formula says?

Drives `/ttl battle spar <A> <B> <n>` (battle/spar.js) over RCON on the local server, matchup by matchup, and compares each
observed win rate with the predicted p of formula v2 (battle/formula.js, ported below and checked against node by
tests/test_battle_formula.py) over the sheets the server froze for that matchup. Matchups 1-20 and 28-41 (Easy NPC enemies,
Wave 7b) are the FIT set (the knobs are chosen on them); 21-27 and 42-52 are a VALIDATION set that is never used to choose
knobs (crowd against a pair, a mixed force, armour against weak blows, more Easy NPC shapes, large mixed beast fights). Writes
world/build/receipts/cp_calibration.json with every matchup (predicted v2.1, v2 and v1, observed, the fights), the error on
the fit and validation sets (Tensura and Easy NPC rows apart), the leave-one-out error of the refit over the fit set, and
the same for formula v2 on the same fights. Target (§3.8): mean absolute error <= 8 points, no
matchup off by more than 15.

    python tools/calibrate_cp.py --run-only --progress F [--fights 30] [--val-fights 20] [--only 28,29,1,2]   # fight
    python tools/calibrate_cp.py --from F                 # no fights: receipt + refit from a progress file
    python tools/calibrate_cp.py --refit                  # no fights: receipt + refit from the receipt's own rows

Before a run: nothing else may use the probe platform (x 0, y 150, z -3000) and the own-world test lock should be held
(tools/local.sh protocol); the tool spawns TtlBotProbe, sets the cell up, samples every Tensura type live (`/ttl battle
sample`, so the sheets are the jar's real mobs), holds the time at noon (Tensura's orcs do not fight at night; the daylight
cycle is restored after), runs the matchups and takes the cell down. --progress makes a long run resumable: every finished
matchup is written at once and a rerun skips them.
"""
import argparse
import itertools
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
RECEIPT = ROOT / "world" / "build" / "receipts" / "cp_calibration.json"
TOMLFILE = ROOT / "design" / "data" / "battle.toml"

# 20 matchups (§3.8) over the launch kinds and two stronger types, chosen to spread the predicted p.
MATCHUPS = [
    ("tensura:goblin*1", "tensura:goblin*1"),
    ("tensura:goblin*3", "tensura:goblin*3"),
    ("tensura:orc*1", "tensura:goblin*2"),
    ("tensura:orc*1", "tensura:goblin*3"),
    ("tensura:orc*2", "tensura:goblin*5"),
    ("tensura:lizardman*1", "tensura:orc*1"),
    ("tensura:lizardman*1", "tensura:orc*2"),
    ("tensura:lizardman*2", "tensura:orc*3"),
    ("tensura:direwolf*1", "tensura:lizardman*1"),
    ("tensura:direwolf*1", "tensura:lizardman*2"),
    ("tensura:direwolf*1", "tensura:orc*3"),
    ("tensura:direwolf*2", "tensura:lizardman*4"),
    ("tensura:knight_spider*1", "tensura:direwolf*3"),
    ("tensura:knight_spider*1", "tensura:direwolf*5"),
    ("tensura:knight_spider*1", "tensura:lizardman*6"),
    ("tensura:orc*3", "tensura:goblin*8"),
    ("tensura:lizardman*3", "tensura:direwolf*1"),
    ("tensura:direwolf*1", "tensura:goblin*8"),
    ("tensura:knight_spider*1", "tensura:orc*10"),
    ("tensura:lizardman*2", "tensura:direwolf*1"),
]

# Validation matchups (formula v2, 26/11/2026): never used to fit, only to report the error out of sample. Chosen to probe
# what v2 claims: a crowd against a pair, a mixed force, armour against weak blows, Easy NPC enemies with weapons.
VALIDATION = [
    ("tensura:goblin*4", "tensura:orc*2"),
    ("tensura:direwolf*1+tensura:goblin*4", "tensura:lizardman*3"),
    ("tensura:orc*6", "tensura:direwolf*2"),
    ("npc:bandit*1", "tensura:orc*2"),
    ("npc:bandit*2", "tensura:direwolf*1"),
    ("tensura:lizardman*1", "tensura:goblin*4"),
    ("tensura:knight_spider*1", "tensura:direwolf*8"),
]
# Wave 7b (27/11/2026): Easy NPC enemies (enemies.toml archetypes: bandit, deserter, rogue adventurer, temple knight) against
# goblins, orcs and direwolves, 1v1, 1vN and NvN. Wave 6a's 48 spars had them losing 0-6 where v2 said 98%; forces with an
# Easy NPC unit resolve by the formula only (`nolive`), so these rows are what those fights are. FIT rows choose knobs;
# VALIDATION rows (more Easy NPC shapes, and three large mixed beast fights, where v2 was too sure) never do. 20 fights each.
NPC_FIT = [
    ("npc:bandit*1", "tensura:goblin*1"),
    ("npc:bandit*1", "tensura:goblin*3"),
    ("npc:bandit*1", "tensura:orc*1"),
    ("npc:bandit*1", "tensura:direwolf*1"),
    ("npc:deserter*1", "tensura:orc*1"),
    ("npc:deserter*1", "tensura:goblin*2"),
    ("npc:rogue_adventurer*1", "tensura:orc*1"),
    ("npc:rogue_adventurer*1", "tensura:goblin*3"),
    ("npc:temple_knight*1", "tensura:orc*1"),
    ("npc:temple_knight*1", "tensura:goblin*3"),
    ("npc:bandit*3", "tensura:orc*3"),
    ("npc:deserter*2", "tensura:direwolf*1"),
    ("npc:rogue_adventurer*3", "tensura:goblin*6"),
    ("npc:temple_knight*2", "tensura:orc*4"),
]
NPC_VALIDATION = [
    ("npc:deserter*1", "tensura:goblin*1"),
    ("npc:rogue_adventurer*1", "tensura:direwolf*1"),
    ("npc:temple_knight*1", "tensura:direwolf*1"),
    ("npc:bandit*4", "tensura:goblin*6"),
    ("npc:rogue_adventurer*2", "tensura:orc*3"),
    ("npc:temple_knight*3", "tensura:direwolf*2"),
    ("npc:bandit*2+npc:deserter*1", "tensura:direwolf*1+tensura:goblin*3"),
    ("npc:deserter*1", "tensura:orc*2"),
    ("tensura:direwolf*3", "tensura:lizardman*6"),
    ("tensura:direwolf*4", "tensura:orc*12"),
    ("tensura:knight_spider*1+tensura:orc*3", "tensura:direwolf*6"),
]
# Numbering is stable across waves: 1-20 fit and 21-27 validation (formula v2), 28-41 fit and 42-52 validation (Wave 7b).
# The fourth field is the fights wanted (None: --fights for fit rows, --val-fights for validation rows).
ALL = ([(a, b, "fit", None) for a, b in MATCHUPS] + [(a, b, "validation", None) for a, b in VALIDATION]
       + [(a, b, "fit", 20) for a, b in NPC_FIT] + [(a, b, "validation", None) for a, b in NPC_VALIDATION])


# ---- the formula (a port of battle/formula.js v2.1; tests/test_battle_formula.py checks it against node) -------------------

def load_cp() -> dict:
    import tomllib
    with TOMLFILE.open("rb") as f:
        return tomllib.load(f)["cp"]


# Formula v2's table (26/11/2026), for the receipt's "v2 on the same fights": no npc role (an Easy NPC fought as infantry),
# no focus, no p_exp_role. Everything else as in the current table.
def v2_cfg(cfg: dict) -> dict:
    c = dict(cfg, crowd_extra=0.0, p_exp=32, aura_exp=0.05, p_min=0.02, p_max=0.98, focus={}, p_exp_role={}, p_exp_role_size=0)
    c["rates"] = {k: v for k, v in cfg["rates"].items() if k != "npc"} | {"beast": 0.6}
    return c


def js_round(x: float) -> int:
    return math.floor(x + 0.5)  # Math.round, not banker's rounding


def cut(arm: float, dmg: float, cfg: dict) -> float:
    a = max(0.0, float(arm))
    v = a - max(0.0, float(dmg)) / cfg["armour_pierce"]
    lo = a * cfg["armour_floor"]
    v = lo if v < lo else min(v, cfg["armour_cap"])
    return min(0.95, max(0.0, v * cfg["armour_per"]))


def role_of(s: dict) -> str:
    """The role of a frozen spar sheet. Sessions before formula v2.1 (27/11/2026) froze an Easy NPC melee unit (key without a
    namespace) as infantry; battle.js npcSheet now says npc, so those rows are read as npc."""
    r = s.get("role", "infantry")
    return "npc" if r == "infantry" and "key" in s and ":" not in str(s["key"]) else r


def sheet(s: dict, cfg: dict) -> dict:
    """A wild unit's sheet (level 1, loyalty 50, no stance: what the spars field)."""
    role = role_of(s)
    hp = float(s["hp"])
    atk = float(s["atk"]) * (cfg["morale_base"] + cfg["morale_step"] * 50)
    arm = float(s.get("arm", 0))
    rate = cfg["rates"].get(role, 1.0)
    ep = float(s.get("ep", cfg["default_ep"]))
    aura = min(cfg["aura_max"], max(cfg["aura_min"], (max(0.0, ep) / 1000) ** cfg["aura_exp"]))
    ehp = hp / max(0.05, 1 - cut(arm, cfg["cp_ref_atk"], cfg))
    return {"hp": hp, "atk": atk, "arm": arm, "rate": rate, "aura": aura, "role": role,
            "cp": js_round(cfg["scale"] * math.sqrt(max(0.0, ehp * atk * rate)) * aura)}


def blow(a: dict, d: dict, cfg: dict) -> float:
    return a["atk"] * a["rate"] * a["aura"] * (1 - cut(d["arm"], a["atk"], cfg))


def focus_of(u: dict, m: float, cfg: dict) -> float:
    f = float(cfg.get("focus", {}).get(u.get("role", "infantry"), 0))
    return m ** -f if f > 0 and m > 1 else 1.0


def throughput(A: list, B: list, cfg: dict) -> float:
    e = min(len(A), len(B))
    if not e:
        return 0.0
    m = len(B) / len(A)
    att = [u for _, u in sorted(enumerate(A), key=lambda iu: (-(iu[1]["atk"] * iu[1]["rate"] * iu[1]["aura"] * focus_of(iu[1], m, cfg)), iu[0]))]
    w = sum(max(0.0, d["hp"]) for d in B)
    D = 0.0
    for k in range(e):
        g = att[k::e]
        for d in B:
            share = max(0.0, d["hp"]) / w if w > 0 else 1 / len(B)
            bl = sorted((blow(a, d, cfg) * focus_of(a, m, cfg) for a in g), reverse=True)
            D += share * (bl[0] + cfg["crowd_extra"] * sum(bl[1:]))
    return D


def force(A: list, B: list, cfg: dict) -> float:
    if not A:
        return 0.0
    hp = sum(max(0.0, u["hp"]) * u["aura"] for u in A)
    return cfg["scale"] * math.sqrt(max(0.0, hp * throughput(A, B, cfg)))


def pexp(A: list, B: list, cfg: dict) -> float:
    e = float(cfg["p_exp"])
    soft = None
    for u in A + B:
        r = cfg.get("p_exp_role", {}).get(u.get("role", "infantry"))
        if r is not None and (soft is None or float(r) < soft):
            soft = float(r)
    if soft is None:
        return e
    return min(e, soft * (max(2, len(A) + len(B)) / 2) ** float(cfg.get("p_exp_role_size", 0)))


def chance(sa: float, sb: float, cfg: dict, e: float | None = None) -> float:
    e = cfg["p_exp"] if e is None else e
    a, b = max(0.0, sa), max(0.0, sb)
    if a <= 0 and b <= 0:
        p = 0.5
    elif b <= 0:
        p = 1.0
    elif a <= 0:
        p = 0.0
    else:
        p = 1 / (1 + math.exp(min(700.0, max(-700.0, e * (math.log(b) - math.log(a))))))
    return min(cfg["p_max"], max(cfg["p_min"], p))


def battle(sa: list, sb: list, cfg: dict) -> dict:
    A = [sheet(s, cfg) for s in sa]
    B = [sheet(s, cfg) for s in sb]
    fa, fb = force(A, B, cfg), force(B, A, cfg)
    e = pexp(A, B, cfg)
    return {"sA": fa, "sB": fb, "p": chance(fa, fb, cfg, e), "pexp": e}


def predict_v1(row: dict) -> float:
    """Formula v1 (until 26/11/2026) with its last table, for the receipt's comparison: CP = 10 x sqrt(EHP x DPS) x AURA
    (flat 4% armour per point, AURA ^0.25, beast 1.1), S = sum CP x (1 + 0.05 x min(n - 1, 6)), p = S^2 share in [0.05, 0.95]."""
    def cp(s):
        ehp = float(s["hp"]) / max(0.05, 1 - 0.04 * min(float(s.get("arm", 0)), 20))
        dps = float(s["atk"]) * {"beast": 1.1, "ranged": 0.8}.get(s.get("role", "infantry"), 1.0)
        return js_round(10 * math.sqrt(max(0.0, ehp * dps)) * min(4.0, max(0.8, (float(s.get("ep", 1000)) / 1000) ** 0.25)))
    def S(side):
        return sum(cp(x) for x in side) * (1 + 0.05 * min(len(side) - 1, 6))
    a, b = S(row["sa"]) ** 2, S(row["sb"]) ** 2
    return min(0.95, max(0.05, a / (a + b))) if a + b > 0 else 0.5


def predict(row: dict, cfg: dict) -> float:
    return battle(row["sa"], row["sb"], cfg)["p"]


def is_npc(row: dict) -> bool:
    return "npc:" in row["a"] + row["b"]


def errs(rows: list, cfg: dict) -> list:
    return [abs(predict(r, cfg) - r["observed"]) * 100 for r in rows if r["n"]]


def stat(e: list) -> dict:
    return {"mae": round(sum(e) / len(e), 2), "max_err": round(max(e), 2), "matchups": len(e)} if e else {"mae": None, "max_err": None, "matchups": 0}


# The refit grid (formula v2.1, Wave 7b 27/11/2026). Tensura knobs (chosen on the fit rows without an Easy NPC): crowd_extra,
# p_exp, aura_exp (kept above 0: CP rises with EP), the beast rate, p_max = 1 - p_min. Easy NPC knobs (chosen on the Easy NPC
# fit rows, given the Tensura knobs): the npc rate, focus.npc, p_exp_role.npc (None = no softer curve) and p_exp_role_size.
# Against overfitting, each block takes the grid point with the smallest change from formula v2's table among those whose
# fit MAE is within TOL points of the block's best (a change must buy at least TOL points).
TOL = 0.5
GRID_T = {
    "crowd_extra": [0.0, 0.05, 0.1, 0.2],
    "p_exp": [12, 16, 20, 24, 32],
    "aura_exp": [0.05, 0.1, 0.15],
    "beast": [0.5, 0.6, 0.7, 0.8],
    "p_max": [0.95, 0.98],
}
GRID_N = {
    "npc": [0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5],
    "focus": [0.0, 0.5, 1.0, 1.5, 2.0, 3.0],
    "p_exp_npc": [None, 1, 2, 3, 4, 6],
    "p_exp_role_size": [0, 0.5, 1.0, 1.5, 2.0],
}
V2_GRID = ({
    "crowd_extra": [0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5],
    "p_exp": [8, 12, 16, 20, 24, 32],
    "aura_exp": [0.05, 0.1, 0.15, 0.2, 0.25],
    "beast": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    "p_max": [0.95, 0.98],
}, {"npc": [None], "focus": [0.0], "p_exp_npc": [None], "p_exp_role_size": [0]})
CHANGE_SCALE = {"crowd_extra": 4, "p_exp": 1 / 8, "p_exp_role_size": 0.5, "aura_exp": 4, "beast": 1, "npc": 1, "focus": 0.5, "p_exp_npc": 1 / 4, "p_max": 10}


def with_knobs(cfg: dict, k: dict) -> dict:
    c = dict(cfg)
    c["rates"] = dict(cfg["rates"])
    for name, v in k.items():
        if name == "beast":
            c["rates"]["beast"] = v
        elif name == "npc":
            if v is None:
                c["rates"].pop("npc", None)
            else:
                c["rates"]["npc"] = v
        elif name == "focus":
            c["focus"] = {"npc": v} if v else {}
        elif name == "p_exp_npc":
            c["p_exp_role"] = {"npc": v} if v else {}
        elif name == "p_max":
            c["p_max"], c["p_min"] = v, round(1 - v, 4)
        else:
            c[name] = v
    return c


def knobs(c: dict) -> dict:
    return {"crowd_extra": c["crowd_extra"], "p_exp": c["p_exp"], "aura_exp": c["aura_exp"], "beast": c["rates"]["beast"],
            "p_min": c["p_min"], "p_max": c["p_max"], "npc": c["rates"].get("npc"), "focus": c.get("focus", {}).get("npc", 0),
            "p_exp_npc": c.get("p_exp_role", {}).get("npc"), "p_exp_role_size": c.get("p_exp_role_size", 0)}


def change_of(ref: dict, k: dict) -> float:
    now = knobs(ref)
    ch = 0.0
    for name, v in k.items():
        a = now.get(name)
        if a is None or v is None:
            ch += 0 if a == v else 1
        else:
            ch += abs(a - v) * CHANGE_SCALE[name]
    return ch


def refit(rows: list, cfg: dict, grid_t: dict | None = None, grid_n: dict | None = None) -> dict:
    """The chosen grid point on the fit rows (Tensura knobs on the Tensura fit rows, then the Easy NPC knobs on the Easy NPC fit
    rows given those; in each block the smallest change from formula v2 within TOL points of the block's best fit MAE), its
    error on the validation rows, and the leave-one-out error over the fit rows (each fit matchup predicted by the knobs
    chosen without it: an honest out-of-sample number for the fit set)."""
    fit = [r for r in rows if r.get("set", "fit") == "fit" and r["n"]]
    val = [r for r in rows if r.get("set") == "validation" and r["n"]]
    ref = v2_cfg(cfg)
    ft = [i for i, r in enumerate(fit) if not is_npc(r)]
    fn = [i for i, r in enumerate(fit) if is_npc(r)]
    gt, gn = grid_t or GRID_T, grid_n or GRID_N
    tcombos = [dict(zip(gt, v)) for v in itertools.product(*gt.values())]
    ncombos = [dict(zip(gn, v)) for v in itertools.product(*gn.values())]
    tab_t = []
    for tk in tcombos:
        c = with_knobs(cfg, tk)
        tab_t.append((tk, change_of(ref, tk), [abs(predict(fit[i], c) - fit[i]["observed"]) * 100 for i in ft]))
    tab_n = {}

    def ntab(k):
        key = json.dumps(k, sort_keys=True)
        if key not in tab_n:
            out = []
            for nk in ncombos:
                c = with_knobs(cfg, dict(k, **nk))
                out.append((nk, change_of(ref, nk), [abs(predict(fit[i], c) - fit[i]["observed"]) * 100 for i in fn]))
            tab_n[key] = out
        return tab_n[key]

    def pick(table, drop):
        n = len(table[0][2]) - (1 if drop is not None else 0)
        if n <= 0:
            return table[0]
        mae = lambda t: (sum(t[2]) - (t[2][drop] if drop is not None else 0)) / n
        best = min(mae(t) for t in table)
        return min((t for t in table if mae(t) <= best + TOL + 1e-9), key=lambda t: (t[1], round(mae(t), 6)))

    def solve(drop=None):
        tk = pick(tab_t, ft.index(drop) if drop in ft else None)
        nk = pick(ntab(tk[0]), fn.index(drop) if drop in fn else None) if fn else ({}, 0, [])
        return dict(tk[0], **nk[0])

    c = with_knobs(cfg, solve())
    loo = [abs(predict(fit[i], with_knobs(cfg, solve(i))) - fit[i]["observed"]) * 100 for i in range(len(fit))]
    return {"knobs": knobs(c), "fit": stat(errs(fit, c)), "fit_tensura": stat(errs([fit[i] for i in ft], c)),
            "fit_npc": stat(errs([fit[i] for i in fn], c)), "validation": stat(errs(val, c)),
            "validation_tensura": stat(errs([r for r in val if not is_npc(r)], c)), "validation_npc": stat(errs([r for r in val if is_npc(r)], c)),
            "loo_fit": stat(loo), "loo_fit_tensura": stat([loo[i] for i in ft]), "loo_fit_npc": stat([loo[i] for i in fn])}


# ---- the run ---------------------------------------------------------------------------------------------------------

def run(args) -> list:
    """Runs the matchups (1-20 and 28-41 fit, 21-27 and 42-52 validation) and returns their rows; with --progress F every finished matchup is
    written to F at once and a later run with the same F skips what F already holds (a 5-hour run survives a crash)."""
    from rcon import Rcon
    pf = str(args.password_file)
    if len(pf) > 3 and pf[0] == "/" and pf[2] == "/":  # a Git Bash path (/c/...)
        pf = f"{pf[1]}:{pf[2:]}"
    pw = Path(pf).read_text(encoding="utf-8").strip()
    con = Rcon("127.0.0.1", args.port, pw)
    cmd = lambda c: con.command(c)
    prog = Path(args.progress) if args.progress else None
    rows = json.loads(prog.read_text(encoding="utf-8")) if prog and prog.exists() else []
    done = {r["i"] for r in rows if r.get("state") == "done" and r["n"] >= r.get("want", 0)}
    rows = [r for r in rows if r["i"] in done]
    t_end = time.time() + args.limit_minutes * 60 if args.limit_minutes else None
    # Noon, held: Tensura's orcs stop fighting at night (probed 26/11/2026: at daytime 16,672 a lone orc let two goblins
    # beat it untouched; at noon it won 3 of 3 with 57% hp left, as in every daytime spar), so every fight is fought by day.
    cycle = "true" if "true" in cmd("gamerule doDaylightCycle") else "false"
    try:
        print(cmd("gamerule doDaylightCycle false"))
        print(cmd("time set 6000"))
        print(cmd("ttlbot spawn TtlBotProbe"))
        time.sleep(4)
        print(cmd("ttl probe setup"))
        types = sorted({part.split("*")[0] for m in ALL for side in m[:2] for part in side.split("+") if not part.startswith("npc:")})
        for t in types:
            print(cmd(f"ttl battle sample {t}"))
            time.sleep(4)
        pick = [int(x) for x in args.only.split(",")] if args.only else list(range(1, len(ALL) + 1))
        for i in pick:
            if i in done:
                continue
            a, b, part, nwant = ALL[i - 1]
            want = nwant or (args.fights if part == "fit" else args.val_fights)
            if t_end and time.time() > t_end:
                print(f"time limit reached before matchup {i}")
                break
            reply = cmd(f"ttl battle spar {a} {b} {want} calibration")
            print(f"[{i}] {a} vs {b} ({part}, {want}): {reply}", flush=True)
            if "started" not in reply:  # refused (busy, no cell): never read another session's fights as this matchup's
                print("    -> not started: stopping the run")
                break
            st = None
            while True:
                time.sleep(5)
                out = cmd("ttl battle spar status")
                st = json.loads(out.split("spar: ", 1)[1]) if "spar: {" in out else None
                if not st or st.get("state") != "running":
                    break
                if t_end and time.time() > t_end + 600:
                    cmd("ttl battle spar stop")
            if not st:
                continue
            n = int(st["i"])
            w = st["wins"]
            obs = (w["a"] + 0.5 * w["draw"]) / n if n else 0.0
            fights = []
            try:
                out = cmd(f"ttl battle spar calib {n} calibration")
                fights = [{"win": f["win"], "secs": f["secs"], "hpA": f["hpA"], "hpB": f["hpB"]} for f in json.loads(out.split("spar calib: ", 1)[1])
                          if f.get("a") == a and f.get("b") == b][-n:]
            except Exception as e:  # the detail is a bonus: the win counts are in the session
                print(f"    (fight detail unread: {e})")
            rows.append({"i": i, "set": part, "a": a, "b": b, "n": n, "want": want, "wins_a": int(w["a"]), "wins_b": int(w["b"]), "draws": int(w["draw"]),
                         "observed": round(obs, 4), "predicted_server": round(float(st["p"]), 4),
                         "sa": st["sa"], "sb": st["sb"], "state": st["state"], "fights": fights})
            print(f"    -> {w['a']}/{w['b']}/{w['draw']} of {n}: observed {obs:.2f} (the server predicted {float(st['p']):.2f})", flush=True)
            if prog:
                prog.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n")
    except KeyboardInterrupt:
        print("stopped: writing a partial receipt")
        try:
            cmd("ttl battle spar stop")
        except Exception:
            pass
    finally:
        try:
            print(cmd(f"gamerule doDaylightCycle {cycle}"))
            print(cmd("ttl probe cleanup"))
            print(cmd("ttlbot remove TtlBotProbe"))
        except Exception:
            pass
        con.close()
    return rows


def receipt(rows: list, partial: bool, extra: dict | None = None, loo_v2: bool = True) -> dict:
    cfg = load_cp()
    v2 = v2_cfg(cfg)
    fit = [r for r in rows if r.get("set", "fit") == "fit" and r["n"]]
    val = [r for r in rows if r.get("set") == "validation" and r["n"]]
    for r in rows:
        if "predicted_v1" in r:  # an early progress file named the server's own prediction so
            r["predicted_server"] = r.pop("predicted_v1")
        r["predicted_v1"] = round(predict_v1(r), 4)
        r["predicted_v2"] = round(predict(r, v2), 4)
        b = battle(r["sa"], r["sb"], cfg)
        r["predicted"] = round(b["p"], 4)
        r["sA"], r["sB"] = round(b["sA"], 1), round(b["sB"], 1)
        r["err"] = round(abs(b["p"] - r["observed"]) * 100, 1)
        r["err_v2"] = round(abs(r["predicted_v2"] - r["observed"]) * 100, 1)
    parts = {"fit": fit, "fit_tensura": [r for r in fit if not is_npc(r)], "fit_npc": [r for r in fit if is_npc(r)],
             "validation": val, "validation_tensura": [r for r in val if not is_npc(r)], "validation_npc": [r for r in val if is_npc(r)]}
    fights = sum(r["n"] for r in rows)
    out = {
        "what": "GD-B5 CP calibration (GRAND_DESIGN §3.8), formula v2.1 (27/11/2026): live spars in the probe cell vs the formula's p",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "tools/calibrate_cp.py",
        "formula": "v2.1",
        "target": {"mae": 8, "max_err": 15, "fit": len(MATCHUPS) + len(NPC_FIT), "validation": len(VALIDATION) + len(NPC_VALIDATION),
                   "fights_each": "fit 1-20: 30, fit 28-41: 20, validation: 20"},
        "partial": partial or len(fit) < len(MATCHUPS) + len(NPC_FIT) or any(r["n"] < r.get("want", 0) for r in rows),
        "fights": fights,
        "knobs_now": knobs(cfg) | {"rates": cfg["rates"], "cp_ref_atk": cfg["cp_ref_atk"]},
    }
    for name, rs in parts.items():
        out[name] = stat(errs(rs, cfg))
    out["all"] = stat(errs(fit + val, cfg))
    out["within_target"] = bool(fit) and out["fit"]["mae"] <= 8 and out["fit"]["max_err"] <= 15
    out["v2"] = {name: stat(errs(rs, v2)) for name, rs in parts.items()}
    out["v1"] = {name: stat([abs(r["predicted_v1"] - r["observed"]) * 100 for r in rs]) for name, rs in parts.items()}
    out["refit"] = refit(rows, cfg) if fit else None
    if loo_v2 and fit:
        out["refit_v2_structure"] = refit(rows, v2, *V2_GRID)  # formula v2's own structure and grid, same rules
    out["matchups"] = rows
    if extra:
        out.update(extra)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=25576)
    ap.add_argument("--password-file", default="C:/ttl/own-world/state/rcon.password")
    ap.add_argument("--fights", type=int, default=30)
    ap.add_argument("--val-fights", type=int, default=20, help="fights per validation matchup (21-27, 42-52); 28-41 always fight 20")
    ap.add_argument("--progress", default="", help="a JSON file: every finished matchup is saved there; a rerun resumes from it")
    ap.add_argument("--run-only", action="store_true", help="fight and save --progress, write no receipt")
    ap.add_argument("--only", default="", help="matchup numbers, comma-separated, run in that order (1-20 and 28-41 fit, 21-27 and 42-52 validation)")
    ap.add_argument("--limit-minutes", type=float, default=0)
    ap.add_argument("--refit", action="store_true", help="no fights: receipt and refit from the receipt's own rows")
    ap.add_argument("--from", dest="src", default="", help="no fights: receipt and refit from a --progress file")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    if args.refit or args.src:
        old = json.loads(RECEIPT.read_text(encoding="utf-8")) if args.refit else {}
        rows = old["matchups"] if args.refit else json.loads(Path(args.src).read_text(encoding="utf-8"))
        rec = receipt(rows, bool(old.get("partial")), {"note": args.note or old.get("note", "")})
    else:
        rows = run(args)
        if args.run_only:
            print(f"saved {len(rows)} matchups to {args.progress}")
            return 0
        rec = receipt(rows, bool(args.limit_minutes), {"note": args.note} if args.note else None)
    RECEIPT.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {RECEIPT.relative_to(ROOT)}: {rec['fights']} fights in {len(rows)} matchups; fit {rec['fit']}, validation {rec['validation']};"
          f" refit {json.dumps(rec['refit'])}; partial {rec['partial']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
