#!/usr/bin/env python3
"""GD-B5 calibration (world/build/GRAND_DESIGN.md §3.8; formula v2 26/11/2026): do real fights go the way the formula says?

Drives `/ttl battle spar <A> <B> <n>` (battle/spar.js) over RCON on the local server, matchup by matchup, and compares each
observed win rate with the predicted p of formula v2 (battle/formula.js, ported below and checked against node by
tests/test_battle_formula.py) over the sheets the server froze for that matchup. Matchups 1-20 are the FIT set (the knobs
are chosen on them); 21-27 are a VALIDATION set that is never used to choose knobs (crowd against a pair, a mixed force,
armour against weak blows, Easy NPC enemies with weapons). Writes world/build/receipts/cp_calibration.json with every
matchup (predicted v2, predicted v1 at the time, observed, the fights), the error on the fit set, the leave-one-out error
of the refit over the fit set and the error on the validation set. Target (§3.8): mean absolute error <= 8 points, no
matchup off by more than 15.

    python tools/calibrate_cp.py --run-only --progress F [--fights 30] [--val-fights 20] [--only 1,2,21]   # fight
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
ALL = [(a, b, "fit") for a, b in MATCHUPS] + [(a, b, "validation") for a, b in VALIDATION]


# ---- the formula (a port of battle/formula.js v2; tests/test_battle_formula.py checks it against node) ---------------------

def load_cp() -> dict:
    import tomllib
    with TOMLFILE.open("rb") as f:
        return tomllib.load(f)["cp"]


def js_round(x: float) -> int:
    return math.floor(x + 0.5)  # Math.round, not banker's rounding


def cut(arm: float, dmg: float, cfg: dict) -> float:
    a = max(0.0, float(arm))
    v = a - max(0.0, float(dmg)) / cfg["armour_pierce"]
    lo = a * cfg["armour_floor"]
    v = lo if v < lo else min(v, cfg["armour_cap"])
    return min(0.95, max(0.0, v * cfg["armour_per"]))


def sheet(s: dict, cfg: dict) -> dict:
    """A wild unit's sheet (level 1, loyalty 50, no stance: what the spars field)."""
    hp = float(s["hp"])
    atk = float(s["atk"]) * (cfg["morale_base"] + cfg["morale_step"] * 50)
    arm = float(s.get("arm", 0))
    rate = cfg["rates"].get(s.get("role", "infantry"), 1.0)
    ep = float(s.get("ep", cfg["default_ep"]))
    aura = min(cfg["aura_max"], max(cfg["aura_min"], (max(0.0, ep) / 1000) ** cfg["aura_exp"]))
    ehp = hp / max(0.05, 1 - cut(arm, cfg["cp_ref_atk"], cfg))
    return {"hp": hp, "atk": atk, "arm": arm, "rate": rate, "aura": aura, "cp": js_round(cfg["scale"] * math.sqrt(max(0.0, ehp * atk * rate)) * aura)}


def blow(a: dict, d: dict, cfg: dict) -> float:
    return a["atk"] * a["rate"] * a["aura"] * (1 - cut(d["arm"], a["atk"], cfg))


def throughput(A: list, B: list, cfg: dict) -> float:
    e = min(len(A), len(B))
    if not e:
        return 0.0
    att = [u for _, u in sorted(enumerate(A), key=lambda iu: (-(iu[1]["atk"] * iu[1]["rate"] * iu[1]["aura"]), iu[0]))]
    w = sum(max(0.0, d["hp"]) for d in B)
    D = 0.0
    for k in range(e):
        g = att[k::e]
        for d in B:
            share = max(0.0, d["hp"]) / w if w > 0 else 1 / len(B)
            bl = sorted((blow(a, d, cfg) for a in g), reverse=True)
            D += share * (bl[0] + cfg["crowd_extra"] * sum(bl[1:]))
    return D


def force(A: list, B: list, cfg: dict) -> float:
    if not A:
        return 0.0
    hp = sum(max(0.0, u["hp"]) * u["aura"] for u in A)
    return cfg["scale"] * math.sqrt(max(0.0, hp * throughput(A, B, cfg)))


def chance(sa: float, sb: float, cfg: dict) -> float:
    a = max(0.0, sa) ** cfg["p_exp"]
    b = max(0.0, sb) ** cfg["p_exp"]
    if a + b <= 0:
        return 0.5
    return min(cfg["p_max"], max(cfg["p_min"], a / (a + b)))


def battle(sa: list, sb: list, cfg: dict) -> dict:
    A = [sheet(s, cfg) for s in sa]
    B = [sheet(s, cfg) for s in sb]
    fa, fb = force(A, B, cfg), force(B, A, cfg)
    return {"sA": fa, "sB": fb, "p": chance(fa, fb, cfg)}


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


def errs(rows: list, cfg: dict) -> list:
    return [abs(predict(r, cfg) - r["observed"]) * 100 for r in rows if r["n"]]


def stat(e: list) -> dict:
    return {"mae": round(sum(e) / len(e), 2), "max_err": round(max(e), 2), "matchups": len(e)} if e else {"mae": None, "max_err": None, "matchups": 0}


# The refit grid: the knobs formula v2 names (crowd_extra, p_exp, aura_exp, the beast rate, p_max = 1 - p_min). Ties go to
# the smaller change from the current table. aura_exp stays above 0: CP must rise with EP (§5.4 tier 2, X8).
GRID = {
    "crowd_extra": [0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5],
    "p_exp": [8, 12, 16, 20, 24, 32],
    "aura_exp": [0.05, 0.1, 0.15, 0.2, 0.25],
    "beast": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    "p_max": [0.95, 0.98],
}


def candidates(cfg: dict) -> list:
    out = []
    for extra, pexp, aura, beast, pmax in itertools.product(*GRID.values()):
        c = dict(cfg)
        c["rates"] = dict(cfg["rates"], beast=beast)
        c.update(crowd_extra=extra, p_exp=pexp, aura_exp=aura, p_max=pmax, p_min=round(1 - pmax, 4))
        change = abs(extra - cfg["crowd_extra"]) * 4 + abs(pexp - cfg["p_exp"]) / 8 + abs(aura - cfg["aura_exp"]) * 4 + abs(beast - cfg["rates"]["beast"]) + abs(pmax - cfg["p_max"]) * 10
        out.append((c, change))
    return out


def knobs(c: dict) -> dict:
    return {"crowd_extra": c["crowd_extra"], "p_exp": c["p_exp"], "aura_exp": c["aura_exp"], "beast": c["rates"]["beast"], "p_min": c["p_min"], "p_max": c["p_max"]}


def refit(rows: list, cfg: dict) -> dict:
    """The best grid point on the fit rows, its error on the validation rows, and the leave-one-out error over the fit
    rows (each fit matchup predicted by the knobs refitted without it: an honest out-of-sample number for the fit set)."""
    fit = [r for r in rows if r.get("set", "fit") == "fit" and r["n"]]
    val = [r for r in rows if r.get("set") == "validation" and r["n"]]
    cands = candidates(cfg)
    table = [(c, ch, [abs(predict(r, c) - r["observed"]) * 100 for r in fit]) for c, ch in cands]
    best = min(table, key=lambda t: (round(sum(t[2]), 6), t[1]))
    loo = []
    for i in range(len(fit)):
        c = min(table, key=lambda t: (round(sum(t[2]) - t[2][i], 6), t[1]))
        loo.append(c[2][i])
    return {"knobs": knobs(best[0]), "fit": stat(best[2]), "validation": stat(errs(val, best[0])), "loo_fit": stat(loo)}


# ---- the run ---------------------------------------------------------------------------------------------------------

def run(args) -> list:
    """Runs the matchups (1-20 fit, 21-27 validation) and returns their rows; with --progress F every finished matchup is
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
            a, b, part = ALL[i - 1]
            want = args.fights if part == "fit" else args.val_fights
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


def receipt(rows: list, partial: bool, extra: dict | None = None) -> dict:
    cfg = load_cp()
    fit = [r for r in rows if r.get("set", "fit") == "fit" and r["n"]]
    val = [r for r in rows if r.get("set") == "validation" and r["n"]]
    for r in rows:
        if "predicted_v1" in r:  # an early progress file named the server's own prediction so
            r["predicted_server"] = r.pop("predicted_v1")
        r["predicted_v1"] = round(predict_v1(r), 4)
        b = battle(r["sa"], r["sb"], cfg)
        r["predicted"] = round(b["p"], 4)
        r["sA"], r["sB"] = round(b["sA"], 1), round(b["sB"], 1)
        r["err"] = round(abs(b["p"] - r["observed"]) * 100, 1)
    e_fit, e_val = errs(fit, cfg), errs(val, cfg)
    fights = sum(r["n"] for r in rows)
    out = {
        "what": "GD-B5 CP calibration (GRAND_DESIGN §3.8), formula v2 (26/11/2026): live spars in the probe cell vs the formula's p",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "tools/calibrate_cp.py",
        "formula": "v2",
        "target": {"mae": 8, "max_err": 15, "matchups": len(MATCHUPS), "fights_each": 30, "validation": len(VALIDATION)},
        "partial": partial or len(fit) < len(MATCHUPS) or any(r["n"] < 30 for r in fit),
        "fights": fights,
        "knobs_now": knobs(cfg) | {"rates": cfg["rates"], "cp_ref_atk": cfg["cp_ref_atk"]},
        "fit": stat(e_fit),
        "validation": stat(e_val),
        "all": stat(e_fit + e_val),
        "within_target": bool(e_fit) and stat(e_fit)["mae"] <= 8 and stat(e_fit)["max_err"] <= 15,
        "v1_fit": stat([abs(r["predicted_v1"] - r["observed"]) * 100 for r in fit]),
        "v1_validation": stat([abs(r["predicted_v1"] - r["observed"]) * 100 for r in val]),
        "refit": refit(rows, cfg) if fit else None,
        "matchups": rows,
    }
    if extra:
        out.update(extra)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=25576)
    ap.add_argument("--password-file", default="C:/ttl/own-world/state/rcon.password")
    ap.add_argument("--fights", type=int, default=30)
    ap.add_argument("--val-fights", type=int, default=20, help="fights per validation matchup (21-27)")
    ap.add_argument("--progress", default="", help="a JSON file: every finished matchup is saved there; a rerun resumes from it")
    ap.add_argument("--run-only", action="store_true", help="fight and save --progress, write no receipt")
    ap.add_argument("--only", default="", help="matchup numbers, comma-separated (1-20 fit, 21-27 validation)")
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
