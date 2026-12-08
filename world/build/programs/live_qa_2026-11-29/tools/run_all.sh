#!/bin/bash
# Night batch: per road fetch -> plan -> run (tiled, captures) -> fetch -> verify. Stops when a human is online.
cd "$(dirname "$0")"
for r in "$@"; do
  echo "=== $(date +%H:%M:%S) $r"
  ./fetch.sh $(python roadregs.py $r)
  python roadfix.py $r || { echo "plan failed $r"; continue; }
  n=$(grep -c . cmd_rf_$r.txt)
  if [ "$n" -gt 0 ]; then
    python live2.py cmd_rf_$r.txt rf_$r > out_rf_$r.txt 2>&1
    rc=$?
    tail -2 out_rf_$r.txt
    if [ $rc -eq 3 ]; then echo "STOPPED: human online"; exit 3; fi
    sleep 5
    ./fetch.sh $(python roadregs.py $r)
  fi
  python verify_road.py $r | tee -a results.jsonl
done
echo "=== $(date +%H:%M:%S) all done"
