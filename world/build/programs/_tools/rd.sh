#!/bin/bash
# rd.sh <site> <name> <width> <block> <pts...>  -> builds road program, places it (no dry-run prompt), prints job
site=$1; name=$2; shift 2
out=/c/ttl/r2-src/world/build/programs/$site/road_$name.json
mkdir -p /c/ttl/r2-src/world/build/programs/$site
cd /c/ttl/r2-src
res=$(TTL_LOCAL_DIR=/c/ttl/own-world python -I world/build/programs/_tools/road.py "$out" "$@") || exit 1
echo "$res"
origin=$(echo "$res" | python -I -c "import json,sys; print(json.dumps(json.load(sys.stdin)['origin']))")
TTL_LOCAL_DIR=/c/ttl/own-world python -I tools/forge/call.py apply_build "{\"program\":\"world/build/programs/$site/road_$name.json\",\"origin\":$origin,\"dry_run\":false,\"label\":\"west:$site road $name\"}" | grep -E '"id"|cells"|error|ERROR'
