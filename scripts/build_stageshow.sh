#!/usr/bin/env bash
# Rebuild the landing-page console product shot after changing its React source.
set -euo pipefail
cd "$(dirname "$0")/.."
cd src/zentriq/ui/stageshow
npm install
npm run build
echo "built static/stageshow/console.js + console.css"
