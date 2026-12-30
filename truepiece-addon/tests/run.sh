#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
for m in server server-ui; do
  mkdir -p "$tmp/node_modules/@minecraft/$m"
  cp "$here/mock/$m.mjs" "$tmp/node_modules/@minecraft/$m/index.mjs"
  echo "{\"name\":\"@minecraft/$m\",\"type\":\"module\",\"exports\":\"./index.mjs\"}" > "$tmp/node_modules/@minecraft/$m/package.json"
done
for f in "$here/../behavior_pack/scripts/"*.js; do
  b=$(basename "$f" .js)
  sed -E 's#from "\./([a-z_0-9]+)\.js"#from "./\1.mjs"#; s#^import "\./([a-z_0-9]+)\.js";#import "./\1.mjs";#' "$f" > "$tmp/$b.mjs"
  node --check "$tmp/$b.mjs"
done
cp "$here"/harness.mjs "$here"/shelf.mjs "$here"/test*.mjs "$tmp/"
export TP_ROOT="$here/.."
if [ "${1:-}" = shelf ]; then
  out="$(realpath -m "$2")"
  cd "$tmp"
  node shelf.mjs "$out"
  exit
fi
cd "$tmp"
printf '%s\0' ${1:-test*}.mjs | xargs -0 -P "$(nproc)" -I{} sh -c 'node "$1" > "$1.out" 2>&1 || true' _ {}
fail=0
for t in ${1:-test*}.mjs; do
  last=$(tail -1 "$t.out")
  echo "$(basename "$t" .mjs): $last"
  if [ "$last" != "ALL OK" ]; then grep -E "FAIL|Error|WARN" "$t.out" | head -30 || true; fail=1; fi
done
exit $fail
