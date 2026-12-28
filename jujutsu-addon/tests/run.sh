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
./stage.sh "$work/js" || exit 1
cd "$work/js"
JJ_ROOT="$root" node test_mahoraga.mjs > "$work/skills.log" 2>&1 &
skills=$!
JJ_ROOT="$root" node test_record.mjs > "$work/record.log" 2>&1 &
record=$!
(JJ_ROOT="$root" node shelf.mjs "$work/forms.json" && python3 "$root/tests/test_screen.py" "$work/forms.json") > "$work/screen.log" 2>&1 &
screen=$!
bad=0
for job in $planes $data $skills $record $screen; do wait $job || bad=1; done
cat "$work/planes.log" "$work/data.log" "$work/skills.log" "$work/record.log" "$work/screen.log"
for log in skills record; do grep -q "^ALL OK$" "$work/$log.log" || bad=1; done
[ $bad -eq 0 ] && echo "EVERYTHING OK" || { echo "FAILED"; exit 1; }
