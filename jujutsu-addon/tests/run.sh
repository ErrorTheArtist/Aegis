#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
root="$(cd .. && pwd)"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 ../tools/check.py > "$work/planes.log" 2>&1 &
planes=$!
python3 test_data.py > "$work/data.log" 2>&1 &
data=$!
(./stage.sh "$work/js" && cd "$work/js" && JJ_ROOT="$root" node test_mahoraga.mjs) > "$work/skills.log" 2>&1 &
skills=$!
wait $planes; a=$?
wait $data; b=$?
wait $skills; c=$?
cat "$work/planes.log" "$work/data.log" "$work/skills.log"
grep -q "^ALL OK$" "$work/skills.log" || c=1
[ $a -eq 0 ] && [ $b -eq 0 ] && [ $c -eq 0 ] && echo "EVERYTHING OK" || { echo "FAILED"; exit 1; }
