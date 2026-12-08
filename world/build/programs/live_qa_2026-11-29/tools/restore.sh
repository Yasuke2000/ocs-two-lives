#!/bin/bash
# restore.sh <capture_name> <x> <y> <z>: place a before-capture back at its corner (undo of one tile)
KC=$(cygpath -w ~/.kube/ocs-two-lives.yaml)
n=$1; t="r_$(date +%H%M%S)_$1"
MSYS2_ARG_CONV_EXCL='*' kubectl --kubeconfig "$KC" -n ocs-two-lives exec deploy/mc -- sh -c "mkdir -p /data/world-ttl/generated/ttlqa/structures && cp /data/ttl-captures/$n.nbt /data/world-ttl/generated/ttlqa/structures/$t.nbt"
python - "$t" "$2" "$3" "$4" <<'PY'
import sys, time, live
n, x, y, z = sys.argv[1], *map(int, sys.argv[2:5])
OW = "execute in minecraft:overworld run "
live.run_batch([f"{OW}forceload add {x} {z} {x + 64} {z + 64}"])
time.sleep(5)
r = live.run_batch([f"{OW}place template ttlqa:{n} {x} {y} {z}"])
print(r)
open("log_restore.txt", "a").write("".join(f"> {c}\n< {rep}\n" for c, rep in r))
live.run_batch([f"{OW}forceload remove {x} {z} {x + 64} {z + 64}"])
PY
