#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="${1:?a folder to work in}"
for m in server server-ui; do
  mkdir -p "$work/node_modules/@minecraft/$m"
  cp "$here/mock/$m.mjs" "$work/node_modules/@minecraft/$m/index.mjs"
  echo "{\"name\":\"@minecraft/$m\",\"type\":\"module\",\"exports\":\"./index.mjs\"}" > "$work/node_modules/@minecraft/$m/package.json"
done
for f in "$here/../behavior_pack/scripts/"*.js; do
  b=$(basename "$f" .js)
  sed -E 's#from "\./([a-z_0-9]+)\.js"#from "./\1.mjs"#; s#^import "\./([a-z_0-9]+)\.js";#import "./\1.mjs";#' "$f" > "$work/$b.mjs"
  node --check "$work/$b.mjs"
done
cp "$here"/*.mjs "$work/"
