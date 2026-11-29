"""Phase 1 driver for the live server: per region, fetch it fresh, plan the re-skin against the protection mask, and
place it as structure pieces (tools/terrain/reskin.py). Resumable (the plan dir keeps live_state.json).

    python tools/terrain/phase1_live.py <plan dir> <halo dir> <region>... [--pause-online 6]

Between regions it checks who is online (tools/server.sh who): with a real player online it waits PAUSE_ONLINE seconds
between pieces instead of reskin.PAUSE, and skips (for later) a region within 300 blocks of any player.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tlib  # noqa: E402
import reskin  # noqa: E402


def humans():
    r = subprocess.run(["bash", str(tlib.ROOT / "tools" / "server.sh"), "who"], capture_output=True, text=True)
    return [h for h in r.stdout.strip().split(",") if h.strip()]


def player_xz(name):
    out = tlib.rcon(f"data get entity {name} Pos")
    m = re.search(r"\[(-?[\d.]+)d?, (-?[\d.]+)d?, (-?[\d.]+)d?\]", out)
    return (float(m.group(1)), float(m.group(3))) if m else None


def near(region, players, dist=300):
    rx, rz = map(int, region.split(".")[1:3])
    for x, z in players:
        dx = max(rx * 512 - x, 0, x - (rx * 512 + 511))
        dz = max(rz * 512 - z, 0, z - (rz * 512 + 511))
        if (dx * dx + dz * dz) ** 0.5 < dist:
            return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan")
    ap.add_argument("halo")
    ap.add_argument("regions", nargs="+")
    ap.add_argument("--pause-online", type=float, default=6.0)
    ap.add_argument("--tag", default="p1")
    a = ap.parse_args(argv)
    plan = Path(a.plan)
    fresh = plan / "fresh"
    log = plan / "driver.log"
    pending = list(a.regions)
    deferred = []
    while pending:
        reg = pending.pop(0)
        hs = humans()
        pos = [p for p in (player_xz(h) for h in hs) if p]
        if hs and near(reg, pos):
            deferred.append(reg)
            msg = f"{time.strftime('%H:%M:%S')} {reg} deferred: player nearby {hs}"
            print(msg, flush=True)
            with open(log, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
            if not pending and deferred:
                time.sleep(300)
                pending, deferred = deferred, []
            continue
        if not (plan / f"{reg}.npz").is_file():     # a plan is made once: a re-plan after placing would lose the undo
            f = tlib.fetch_region(reg, fresh)
            if f is None:
                continue
            subprocess.run([sys.executable, str(Path(__file__).with_name("reskin.py")), "plan", str(f), "--halo",
                            a.halo, "--out", str(plan)], check=True)
        st = reskin.apply_live(plan, a.tag, False, 0, [reg], pause=a.pause_online if hs else reskin.PAUSE)
        n = sum(1 for p in st["pieces"].values() if p.get("region") == reg and p.get("placed"))
        c = sum(p["cells"] for p in st["pieces"].values() if p.get("region") == reg and p.get("placed"))
        msg = f"{time.strftime('%H:%M:%S')} {reg} done: {n} pieces, {c} cells; online {hs}"
        print(msg, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
