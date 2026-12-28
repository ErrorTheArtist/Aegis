#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
v=$(python3 -c "import json;print('_'.join(map(str,json.load(open('behavior_pack/manifest.json'))['header']['version'])))")
rm -rf dist && mkdir -p dist/tmp
cp -r behavior_pack "dist/tmp/True Jujutsu BP"
cp -r resource_pack "dist/tmp/True Jujutsu RP"
(cd dist/tmp && zip -qr "../TrueJujutsu_v$v.mcaddon" "True Jujutsu BP" "True Jujutsu RP")
rm -rf dist/tmp
echo "Built dist/TrueJujutsu_v$v.mcaddon"
