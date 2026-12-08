#!/bin/bash
# after save-all: fetch every road's regions and verify (no edits)
cd "$(dirname "$0")"
: > final.jsonl
for r in $(python -c "import json;print(' '.join(r['id'] for r in json.load(open('C:/ttl/r2-src/pack/config/ttl/world/roads.json'))['roads']))"); do
  ./fetch.sh $(python roadregs.py $r)
  python verify_only.py $r >> final.jsonl
done
echo final done
