#!/bin/bash
# western-nations helper: forge <tool> <json|@file>
cd /c/ttl/r2-src && TTL_LOCAL_DIR=/c/ttl/own-world python -I tools/forge/call.py "$@"
