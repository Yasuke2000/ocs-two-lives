#!/bin/bash
# Night batch: per road fetch -> plan -> run (tiled, captures) -> fetch -> verify. Stops when a human is online.
cd "$(dirname "$0")"
for r in "$@"; do
  echo "=== $(date +%H:%M:%S) $r"
  ./fetch.sh $(python roadregs.py $r)
  python roadfix.py $r || { echo "plan failed $r"; continue; }
  n=$(grep -c . cmd_rf_$r.txt)
  if [ "$n" -gt 0 ]; then
    cp cmd_rf_$r.txt cmd_rf_${r}_p$PASS.txt; python live2.py cmd_rf_${r}_p$PASS.txt rf_${r}_p$PASS > out_rf_${r}_p$PASS.txt 2>&1
    rc=$?
    tail -2 out_rf_${r}_p$PASS.txt
    if [ $rc -eq 3 ]; then echo "STOPPED: human online"; exit 3; fi
    sleep 5
    ./fetch.sh $(python roadregs.py $r)
  fi
  python verify_road.py $r | tee -a results.jsonl
done
echo "=== $(date +%H:%M:%S) all done"
