"""Road step fixes on LIVE (receipt live_qa_2026-11-29, 'Night 29 -> 30/11'): capture, pull, analyse, apply, verify."""
import json, os, re, subprocess, sys, time
sys.path.insert(0, "C:/ttl/scratch/wt-fixes/tools")
import cluster, nbt
HERE = os.path.dirname(os.path.abspath(__file__))
OW = "execute in minecraft:overworld run "
STEPS = [
    ("tempest_dwargon", 202, 72, -1120), ("tempest_dwargon", 364, 76, -1120), ("tempest_dwargon", 367, 73, -1120),
    ("tempest_dwargon", 490, 79, -1187),
    ("eurazania_road", 604, 72, 675), ("eurazania_road", 1153, 94, 1074), ("eurazania_road", 1372, 98, 1315),
    ("eurazania_road", 1431, 62, 1393),
    ("el_dorado_volcanic_way", -4253, 129, 3321), ("el_dorado_volcanic_way", -4350, 182, 3355),
    ("el_dorado_volcanic_way", -4367, 186, 3361), ("el_dorado_volcanic_way", -4397, 193, 3371),
    ("el_dorado_volcanic_way", -4409, 196, 3375),
    ("treyni_marsh_trail", 483, 71, 434), ("treyni_marsh_trail", 488, 74, 436), ("treyni_marsh_trail", 493, 70, 440),
    ("frost_palace_forecourt", -2625, 93, -3886), ("frost_palace_forecourt", -2614, 92, -3897),
    ("frost_palace_forecourt", -2615, 94, -3898), ("frost_palace_forecourt", -2572, 94, -3889),
    ("frost_palace_forecourt", -2269, 101, -3819), ("frost_palace_forecourt", -2257, 105, -3826),
    ("frost_palace_forecourt", -2223, 107, -3810), ("frost_palace_forecourt", -2197, 109, -3814),
    ("frost_palace_forecourt", -2193, 110, -3813), ("frost_palace_forecourt", -2177, 112, -3810),
]
R, H = 7, 9


def rcon(cmds):
    sh = r'''while IFS= read -r l; do printf '@@CMD %s\n' "$l"; rcon-cli "$l"; printf '\n'; done'''
    p = subprocess.run([cluster.kubectl(), "--kubeconfig", str(cluster.KUBECONFIG), "-n", cluster.NS, "exec", "-i", "deploy/mc",
                        "--", "sh", "-c", sh], input=("\n".join(cmds) + "\n").encode(), capture_output=True, timeout=600)
    out = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout.decode(errors="replace"))
    return [(part.partition("\n")[0], part.partition("\n")[2].strip()) for part in out.split("@@CMD ")[1:]]


def box(i):
    _, x, y, z = STEPS[i]
    return (x - R, y - H, z - R, x + R, y + H, z + R)


def capture(idxs, tag):
    cmds = []
    for i in idxs:
        x0, y0, z0, x1, y1, z1 = box(i)
        cmds += [f"{OW}forceload add {x0} {z0} {x1} {z1}"]
    res = rcon(cmds)
    time.sleep(2)
    cmds = [f"{OW}ttlcapture stepfix_{i:02d}_{tag} {' '.join(map(str, box(i)[:3]))} {' '.join(map(str, box(i)[3:]))}" for i in idxs]
    res += rcon(cmds)
    cmds = [f"{OW}forceload remove {box(i)[0]} {box(i)[2]} {box(i)[3]} {box(i)[5]}" for i in idxs]
    res += rcon(cmds)
    for c, r in res:
        if "ttlcapture" in c and "Captured" not in r:
            print("CAPTURE FAIL", c, r)
    for i in idxs:
        data = cluster.mc(f"cat /data/ttl-captures/stepfix_{i:02d}_{tag}.nbt").stdout
        open(os.path.join(HERE, f"stepfix_{i:02d}_{tag}.nbt"), "wb").write(data)


def load(i, tag):
    d = nbt.read_gzip(os.path.join(HERE, f"stepfix_{i:02d}_{tag}.nbt"))
    def st(e):
        pr = e.get("Properties")
        return e["Name"].replace("minecraft:", "") + ("[" + ",".join(f"{k}={v}" for k, v in sorted(pr.items())) + "]" if pr else "")
    pal = [st(e) for e in d["palette"]]
    x0, y0, z0 = box(i)[:3]
    return {(b["pos"][0] + x0, b["pos"][1] + y0, b["pos"][2] + z0): pal[b["state"]] for b in d["blocks"]}


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "capture":
        capture([int(a) for a in sys.argv[3:]] or range(len(STEPS)), sys.argv[2])


def apply(path):
    """Forceload every step box, run the command file, unload; log replies."""
    cmds = [l.strip() for l in open(os.path.join(HERE, path)) if l.strip() and not l.startswith("#")]
    fl = [f"{OW}forceload add {box(i)[0]} {box(i)[2]} {box(i)[3]} {box(i)[5]}" for i in range(len(STEPS))]
    ufl = [f"{OW}forceload remove {box(i)[0]} {box(i)[2]} {box(i)[3]} {box(i)[5]}" for i in range(len(STEPS))]
    res = rcon(fl)
    time.sleep(3)
    res += rcon(cmds)
    res += rcon(ufl)
    with open(os.path.join(HERE, "log_apply.txt"), "a") as log:
        for c, r in res:
            log.write(f"{c}\n  -> {r}\n")
    bad = [(c, r) for c, r in res if "setblock" in c and not r.startswith("Changed the block")]
    print(len(res), "replies;", len(bad), "setblock replies not 'Changed the block'")
    for c, r in bad[:20]: print(" ", c, "->", r)


if __name__ == "__main__" and sys.argv[1] == "apply":
    apply(sys.argv[2])
