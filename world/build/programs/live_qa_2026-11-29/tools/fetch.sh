#!/bin/bash
# fetch.sh rx.rz ... : re-download region files from the live server into regions/
KC=$(cygpath -w ~/.kube/ocs-two-lives.yaml)
for rr in "$@"; do
  MSYS2_ARG_CONV_EXCL='*' kubectl --kubeconfig "$KC" -n ocs-two-lives exec deploy/mc -- sh -c "[ -f /data/world-ttl/region/r.$rr.mca ] && cat /data/world-ttl/region/r.$rr.mca" > regions/r.$rr.mca.tmp && mv regions/r.$rr.mca.tmp regions/r.$rr.mca
done
