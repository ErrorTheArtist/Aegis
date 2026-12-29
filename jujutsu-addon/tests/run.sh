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
JJ_ROOT="$root" timeout 240 node test_mahoraga.mjs > "$work/skills.log" 2>&1 &
skills=$!
JJ_ROOT="$root" timeout 240 node test_record.mjs > "$work/record.log" 2>&1 &
record=$!
JJ_ROOT="$root" timeout 240 node test_drops.mjs > "$work/drops.log" 2>&1 &
drops=$!
JJ_ROOT="$root" timeout 240 node test_paths.mjs > "$work/paths.log" 2>&1 &
paths=$!
JJ_ROOT="$root" timeout 240 node test_limitless.mjs > "$work/limitless.log" 2>&1 &
limitless=$!
JJ_ROOT="$root" timeout 240 node test_film.mjs > "$work/film.log" 2>&1 &
film=$!
(JJ_ROOT="$root" node shelf.mjs "$work/forms.json" && python3 "$root/tests/test_screen.py" "$work/forms.json") > "$work/screen.log" 2>&1 &
screen=$!
(JJ_ROOT="$root" timeout 240 node test_hud.mjs "$work/lines.json" > "$work/feed.log" 2>&1; python3 "$root/tests/test_hud.py" "$work/lines.json" > "$work/hud.log" 2>&1) &
hud=$!
bad=0
for job in $planes $data $skills $record $drops $paths $limitless $film $screen $hud; do wait $job || bad=1; done
cat "$work/planes.log" "$work/data.log" "$work/skills.log" "$work/record.log" "$work/drops.log" "$work/paths.log" "$work/limitless.log" "$work/film.log" "$work/screen.log" "$work/feed.log" "$work/hud.log"
for log in skills record drops paths limitless film feed; do grep -q "^ALL OK$" "$work/$log.log" || bad=1; done
[ $bad -eq 0 ] && echo "EVERYTHING OK" || { echo "FAILED"; exit 1; }
