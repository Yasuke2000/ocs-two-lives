"""Send world-edit commands to the LIVE server over RCON (kubectl exec, batched), log every command and reply.
python live.py <commands.txt> <tag> [--forceload x1 z1 x2 z2] [--dry]
Lines starting with '#' are comments. Each command is run as given (prefix 'execute in minecraft:overworld run' yourself).
Stops at the first reply that looks like a real error.
"""
import os, re, subprocess, sys, time, json
KC = os.path.expanduser("~/.kube/ocs-two-lives.yaml")
KUBECTL = "kubectl"
HERE = os.path.dirname(os.path.abspath(__file__))
BENIGN = ("Could not set the block", "No blocks were filled", "Successfully filled", "Changed the block",
          "Successfully cloned", "Added chunk", "Marked chunk", "removed", "Removed", "No blocks were cloned",
          "is not force loaded", "Chunk at", "No chunks were removed", "Unmarked", "does not force load")
BAD = re.compile(r"(Unknown|Incorrect|Expected|not loaded|Invalid|Too many blocks|out of the world|error|Error|cannot|Can't)", re.I)


def run_batch(cmds):
    """Run commands inside the pod in one exec; returns list of replies."""
    script = "\n".join(cmds) + "\n"
    sh = r'''while IFS= read -r l; do printf '@@CMD %s\n' "$l"; rcon-cli "$l"; printf '\n'; sleep 0.04; done'''
    p = subprocess.run([KUBECTL, "--kubeconfig", KC, "-n", "ocs-two-lives", "exec", "-i", "deploy/mc", "--", "sh", "-c", sh],
                       input=script.encode(), capture_output=True, timeout=600)
    out = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout.decode(errors="replace"))
    parts = out.split("@@CMD ")[1:]
    res = []
    for part in parts:
        cmd, _, reply = part.partition("\n")
        res.append((cmd, reply.strip()))
    if p.returncode != 0:
        res.append(("<exec>", p.stderr.decode(errors="replace")[:500]))
    return res


def main():
    path, tag = sys.argv[1], sys.argv[2]
    dry = "--dry" in sys.argv
    fl = None
    if "--forceload" in sys.argv:
        i = sys.argv.index("--forceload"); fl = list(map(int, sys.argv[i + 1:i + 5]))
    cmds = [l.strip() for l in open(path) if l.strip() and not l.startswith("#")]
    log = open(os.path.join(HERE, f"log_{tag}.txt"), "a")
    log.write(f"=== {time.strftime('%Y-%m-%d %H:%M:%S')} {tag} {len(cmds)} commands\n")
    if dry:
        print(len(cmds), "commands (dry)"); return
    pre = []
    if fl:
        pre = [f"execute in minecraft:overworld run forceload add {fl[0]} {fl[1]} {fl[2]} {fl[3]}"]
        r = run_batch(["execute in minecraft:overworld run forceload query"] + pre)
        for c, rep in r: log.write(f"> {c}\n< {rep}\n")
        print(r)
        time.sleep(4)
    ok = 0; bad = []
    B = 60
    try:
        for i in range(0, len(cmds), B):
            r = run_batch(cmds[i:i + B])
            for c, rep in r:
                log.write(f"> {c}\n< {rep}\n")
                if BAD.search(rep) and not any(b in rep for b in BENIGN):
                    bad.append((c, rep))
                else:
                    ok += 1
            log.flush()
            if bad:
                print("STOP at error:", bad[:5]); break
            time.sleep(0.5)
    finally:
        if fl:
            r = run_batch([f"execute in minecraft:overworld run forceload remove {fl[0]} {fl[1]} {fl[2]} {fl[3]}"])
            for c, rep in r: log.write(f"> {c}\n< {rep}\n")
            print(r)
    print(f"{ok} ok, {len(bad)} errors")
    log.close()


if __name__ == "__main__":
    main()
