"""Tiled live runner: python live2.py <commands.txt> <job> [--tile 64] [--nocapture]
Groups the commands by 64x64 tile (order kept inside a tile), and per tile: checks nobody is online, forceloads the
tile's box, captures it (qa_<job>_<n>_before, y range of its commands +-3), runs the commands, captures it again
(_after), removes the forceload. Writes log_<job>.txt and tiles_<job>.json (tile boxes and capture names).
Stops if a human is online (exit 3) or a reply shows a real error.
"""
import json, os, re, subprocess, sys, time
import live

HERE = os.path.dirname(os.path.abspath(__file__))
OW = "execute in minecraft:overworld run "
NUM = re.compile(r"(?:setblock|fill|clone)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)(?:\s+(-?\d+)\s+(-?\d+)\s+(-?\d+))?(?:\s+(-?\d+)\s+(-?\d+)\s+(-?\d+))?")


def humans():
    for _ in range(5):
        r = live.run_batch(["list"])
        m = re.search(r"There are (\d+) of a max of \d+ players online:(.*)", r[0][1] if r else "")
        if m: break
        time.sleep(1)
    else:
        return ["<list reply unreadable>"]
    names = [n.strip() for n in m.group(2).split(",") if n.strip()]
    return [n for n in names if not n.startswith("TtlBot")]


def boxes(cmd):
    m = NUM.search(cmd)
    if not m: return None
    v = [int(g) for g in m.groups() if g is not None]
    pts = [v[i:i + 3] for i in range(0, len(v), 3)]
    return pts


def main():
    path, job = sys.argv[1], sys.argv[2]
    T = int(sys.argv[sys.argv.index("--tile") + 1]) if "--tile" in sys.argv else 64
    cap = "--nocapture" not in sys.argv
    cmds = [l.strip() for l in open(path) if l.strip() and not l.startswith("#")]
    tiles = {}
    order = []
    for c in cmds:
        pts = boxes(c)
        if c.startswith(OW + "kill"):
            key = order[-1] if order else (0, 0)
        else:
            x, y, z = pts[0]
            key = (x // T, z // T)
        if key not in tiles:
            tiles[key] = {"cmds": [], "pts": []}; order.append(key)
        tiles[key]["cmds"].append(c)
        if pts: tiles[key]["pts"] += pts
    log = open(os.path.join(HERE, f"log_{job}.txt"), "a")
    log.write(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} {job} {len(cmds)} commands in {len(order)} tiles\n")
    rec = []
    bad_all = []
    skip = int(sys.argv[sys.argv.index("--skip") + 1]) if "--skip" in sys.argv else 0
    for n, key in enumerate(order):
        if n < skip: continue
        t = tiles[key]
        h = humans()
        if h:
            print("HUMAN ONLINE, stopping:", h); log.write(f"STOP: humans online {h}\n"); log.close(); sys.exit(3)
        xs = [p[0] for p in t["pts"]]; ys = [p[1] for p in t["pts"]]; zs = [p[2] for p in t["pts"]]
        x1, x2, z1, z2 = min(xs), max(xs), min(zs), max(zs)
        y1, y2 = max(-64, min(ys) - 3), min(319, max(ys) + 3)
        box = [x1 - 1, y1, z1 - 1, x2 + 1, y2, z2 + 1]
        name = f"qa_{job}_{n:03d}"
        r = live.run_batch([f"{OW}forceload add {box[0]} {box[2]} {box[3]} {box[5]}"])
        for c, rep in r: log.write(f"> {c}\n< {rep}\n")
        ok = False
        for _ in range(20):
            probes = [f"execute in minecraft:overworld if loaded {cx * 16} {y1} {cz * 16}" for cx in range(box[0] >> 4, (box[3] >> 4) + 1) for cz in range(box[2] >> 4, (box[5] >> 4) + 1)]
            rr = live.run_batch(probes)
            if all("passed" in rep for c, rep in rr): ok = True; break
            time.sleep(1.5)
        if not ok:
            log.write("chunks did not load\n"); print("chunks did not load", key); break
        if cap:
            for suf in ("before",):
                r = live.run_batch([f"{OW}ttlcapture {name}_{suf} {box[0]} {box[1]} {box[2]} {box[3]} {box[4]} {box[5]}"])
                for c, rep in r: log.write(f"> {c}\n< {rep}\n")
        bad = []
        for i in range(0, len(t["cmds"]), 60):
            r = live.run_batch(t["cmds"][i:i + 60])
            for c, rep in r:
                log.write(f"> {c}\n< {rep}\n")
                if live.BAD.search(rep) and not any(b in rep for b in live.BENIGN) and "Expected whitespace" not in rep:
                    bad.append((c, rep))
            time.sleep(0.3)
        if cap:
            r = live.run_batch([f"{OW}ttlcapture {name}_after {box[0]} {box[1]} {box[2]} {box[3]} {box[4]} {box[5]}"])
            for c, rep in r: log.write(f"> {c}\n< {rep}\n")
        r = live.run_batch([f"{OW}forceload remove {box[0]} {box[2]} {box[3]} {box[5]}"])
        for c, rep in r: log.write(f"> {c}\n< {rep}\n")
        rec.append({"tile": list(key), "box": box, "capture": name if cap else None, "commands": len(t["cmds"]), "errors": len(bad)})
        log.flush()
        bad_all += bad
        print(f"tile {n + 1}/{len(order)} {key} {len(t['cmds'])} cmds, {len(bad)} errors")
        if bad:
            print("errors:", bad[:3])
            if len(bad) > 5: break
    json.dump(rec, open(os.path.join(HERE, f"tiles_{job}.json"), "w"), indent=0)
    log.close()
    print("done", len(rec), "tiles,", len(bad_all), "errors")


if __name__ == "__main__":
    main()
