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
cp "$here"/harness.mjs "$here"/test*.mjs "$tmp/"
fail=0
for t in "$tmp"/${1:-test*}.mjs; do
  out=$(cd "$tmp" && TP_ROOT="$here/.." node "$t" 2>&1) || true
  last=$(echo "$out" | tail -1)
  echo "$(basename "$t" .mjs): $last"
  if [ "$last" != "ALL OK" ]; then echo "$out" | grep -E "FAIL|Error|WARN" | head -30; fail=1; fi
done
exit $fail
