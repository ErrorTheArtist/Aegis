#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
v=$(python3 -c "import json;print('_'.join(map(str,json.load(open('behavior_pack/manifest.json'))['header']['version'])))")
rm -rf dist && mkdir -p dist/tmp
cp -r behavior_pack "dist/tmp/TruePiece BP"
cp -r resource_pack "dist/tmp/TruePiece RP"
(cd dist/tmp && zip -qr "../TruePiece_v$v.mcaddon" "TruePiece BP" "TruePiece RP")
rm -rf dist/tmp
echo "Built dist/TruePiece_v$v.mcaddon"
