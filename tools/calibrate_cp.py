#!/usr/bin/env python3
"""GD-B5 calibration (world/build/GRAND_DESIGN.md §3.8): do real fights go the way the CP formula says?

Drives `/ttl battle spar <A> <B> <n>` (battle/spar.js) over RCON on the local server, matchup by matchup, compares each
observed win rate with the predicted p (the auto resolver's formula, battle/formula.js, over the sheets the server used),
writes world/build/receipts/cp_calibration.json and proposes knob values (aura_exp, the role rates, coh_step, p_exp) that
would lower the mean absolute error. Target (§3.8): mean absolute error <= 8 points, no matchup off by more than 15.

    python tools/calibrate_cp.py [--port 25576] [--password-file F] [--fights 30] [--only 1,2,5] [--limit-minutes 60]
    python tools/calibrate_cp.py --refit            # no fights: refit the knobs from the receipt's rows

Before a run: nothing else may use the probe platform (x 0, y 150, z -3000); the tool spawns TtlBotProbe, sets the cell up,
samples every Tensura type live (`/ttl battle sample`, so the sheets are the jar's real mobs), runs the matchups and takes the
cell down. A run that stops early (--limit-minutes, Ctrl-C) still writes a receipt, marked `"partial": true`.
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


# ---- the formula (a port of battle/formula.js; tests/test_battle_formula.py keeps the JS honest) --------------------------

def load_cp() -> dict:
    import tomllib
    with TOMLFILE.open("rb") as f:
        return tomllib.load(f)["cp"]


def cp_of(s: dict, cfg: dict) -> int:
    hp = float(s["hp"])
    arm = float(s.get("arm", 0))
    cut = cfg["armour_per"] * max(0.0, min(arm, cfg["armour_cap"]))
    ehp = hp / max(0.05, 1 - cut)
    dps = float(s["atk"]) * (cfg["morale_base"] + cfg["morale_step"] * 50) * cfg["rates"].get(s.get("role", "infantry"), 1.0)
    aura = min(cfg["aura_max"], max(cfg["aura_min"], (max(0.0, float(s.get("ep", cfg["default_ep"]))) / 1000) ** cfg["aura_exp"]))
    # morale at the default loyalty is 1.0 for wild units (0.8 + 0.004 x 50); kept explicit like the JS
    return math.floor(cfg["scale"] * math.sqrt(max(0.0, ehp * dps)) * aura + 0.5)  # Math.round, not banker's rounding


def strength(cps: list, cfg: dict) -> float:
    n = len(cps)
    if not n:
        return 0.0
    return sum(cps) * (1 + cfg["coh_step"] * min(n - 1, cfg["coh_cap"]))


def chance(sa: float, sb: float, cfg: dict) -> float:
    a = max(0.0, sa) ** cfg["p_exp"]
    b = max(0.0, sb) ** cfg["p_exp"]
    if a + b <= 0:
        return 0.5
    return min(cfg["p_max"], max(cfg["p_min"], a / (a + b)))


def predict(row: dict, cfg: dict) -> float:
    return chance(strength([cp_of(s, cfg) for s in row["sa"]], cfg), strength([cp_of(s, cfg) for s in row["sb"]], cfg), cfg)


def errors(rows: list, cfg: dict) -> tuple[float, float]:
    errs = [abs(predict(r, cfg) - r["observed"]) * 100 for r in rows if r["n"]]
    if not errs:
        return 0.0, 0.0
    return sum(errs) / len(errs), max(errs)


def refit(rows: list, cfg: dict) -> dict:
    """A grid over the knobs §3.8 names; the best mean absolute error wins (ties: the smaller change)."""
    best = None
    grid = itertools.product(
        [0.15, 0.2, 0.25, 0.3, 0.35, 0.4],          # aura_exp
        [0.0, 0.025, 0.05, 0.075, 0.1],             # coh_step
        [1.0, 1.5, 2.0, 2.5, 3.0, 4.0],             # p_exp
        [0.9, 1.0, 1.1, 1.25, 1.4],                 # beast rate
        [0.9, 1.0, 1.1],                            # infantry rate
    )
    for aura, coh, pexp, beast, inf in grid:
        c = dict(cfg)
        c["rates"] = dict(cfg["rates"], beast=beast, infantry=inf)
        c.update(aura_exp=aura, coh_step=coh, p_exp=pexp)
        mae, mx = errors(rows, c)
        change = abs(aura - cfg["aura_exp"]) * 4 + abs(coh - cfg["coh_step"]) * 10 + abs(pexp - cfg["p_exp"]) / 2 + abs(beast - cfg["rates"]["beast"]) + abs(inf - cfg["rates"]["infantry"])
        key = (round(mae, 2), round(change, 3))
        if best is None or key < best[0]:
            best = (key, {"aura_exp": aura, "coh_step": coh, "p_exp": pexp, "rates": {"beast": beast, "infantry": inf}, "mae": round(mae, 2), "max_err": round(mx, 2)})
    return best[1]


# ---- the run ---------------------------------------------------------------------------------------------------------

def run(args) -> list:
    from rcon import Rcon
    pf = str(args.password_file)
    if len(pf) > 3 and pf[0] == "/" and pf[2] == "/":  # a Git Bash path (/c/...)
        pf = f"{pf[1]}:{pf[2:]}"
    pw = Path(pf).read_text(encoding="utf-8").strip()
    con = Rcon("127.0.0.1", args.port, pw)
    cmd = lambda c: con.command(c)
    rows = []
    t_end = time.time() + args.limit_minutes * 60 if args.limit_minutes else None
    try:
        print(cmd("ttlbot spawn TtlBotProbe"))
        time.sleep(4)
        print(cmd("ttl probe setup"))
        types = sorted({part.split("*")[0] for m in MATCHUPS for side in m for part in side.split("+")})
        for t in types:
            print(cmd(f"ttl battle sample {t}"))
            time.sleep(4)
        pick = [int(x) for x in args.only.split(",")] if args.only else list(range(1, len(MATCHUPS) + 1))
        for i in pick:
            a, b = MATCHUPS[i - 1]
            if t_end and time.time() > t_end:
                print(f"time limit reached before matchup {i}")
                break
            print(f"[{i}] {a} vs {b}: {cmd(f'ttl battle spar {a} {b} {args.fights} calibration')}")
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
            rows.append({"i": i, "a": a, "b": b, "n": n, "wins_a": int(w["a"]), "wins_b": int(w["b"]), "draws": int(w["draw"]),
                         "observed": round(obs, 4), "predicted": round(float(st["p"]), 4), "err": round(abs(obs - float(st["p"])) * 100, 1),
                         "sA": round(float(st["sA"]), 1), "sB": round(float(st["sB"]), 1), "sa": st["sa"], "sb": st["sb"], "state": st["state"]})
            print(f"    -> {w['a']}/{w['b']}/{w['draw']} of {n}: observed {obs:.2f}, predicted {float(st['p']):.2f}")
    except KeyboardInterrupt:
        print("stopped: writing a partial receipt")
        try:
            cmd("ttl battle spar stop")
        except Exception:
            pass
    finally:
        try:
            print(cmd("ttl probe cleanup"))
            print(cmd("ttlbot remove TtlBotProbe"))
        except Exception:
            pass
        con.close()
    return rows


def receipt(rows: list, args, partial: bool, extra: dict | None = None) -> dict:
    cfg = load_cp()
    mae, mx = errors(rows, cfg)
    fit = refit(rows, cfg) if rows else None
    fights = sum(r["n"] for r in rows)
    out = {
        "what": "GD-B5 CP calibration (GRAND_DESIGN §3.8): live spars in the probe cell vs the formula's p",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": "tools/calibrate_cp.py",
        "target": {"mae": 8, "max_err": 15, "matchups": len(MATCHUPS), "fights_each": 30},
        "partial": partial or len(rows) < len(MATCHUPS) or any(r["n"] < 30 for r in rows),
        "fights": fights,
        "knobs_now": {k: cfg[k] for k in ("aura_exp", "coh_step", "coh_cap", "p_exp")} | {"rates": cfg["rates"]},
        "mae": round(mae, 2),
        "max_err": round(mx, 2),
        "within_target": bool(rows) and mae <= 8 and mx <= 15,
        "proposal": fit,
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
    ap.add_argument("--only", default="", help="matchup numbers, comma-separated (1-20)")
    ap.add_argument("--limit-minutes", type=float, default=0)
    ap.add_argument("--refit", action="store_true", help="no fights: refit the knobs from the receipt's rows")
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    if args.refit:
        old = json.loads(RECEIPT.read_text(encoding="utf-8"))
        rows = old["matchups"]
        rec = receipt(rows, args, bool(old.get("partial")), {"note": old.get("note", "")})
    else:
        rows = run(args)
        rec = receipt(rows, args, bool(args.limit_minutes), {"note": args.note} if args.note else None)
    RECEIPT.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {RECEIPT.relative_to(ROOT)}: {rec['fights']} fights in {len(rows)} matchups, MAE {rec['mae']} (max {rec['max_err']}),"
          f" proposal {json.dumps(rec['proposal'])}, partial {rec['partial']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
