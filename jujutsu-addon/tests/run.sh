#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
python3 ../tools/check.py > /tmp/jujutsu_planes.log 2>&1 &
planes=$!
python3 test_data.py
data=$?
wait $planes
shape=$?
cat /tmp/jujutsu_planes.log
rm -f /tmp/jujutsu_planes.log
[ $data -eq 0 ] && [ $shape -eq 0 ] && echo "ALL OK" || { echo "FAILED"; exit 1; }
