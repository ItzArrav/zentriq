#!/usr/bin/env bash
# Rebuild the committed Tailwind bundles after changing UI classes or templates.
set -euo pipefail
cd "$(dirname "$0")/.."

npx -y tailwindcss@3.4.17 -c tailwind.app.config.js \
  -i src/zentriq/ui/tailwind.app.css \
  -o src/zentriq/ui/static/app.css --minify

npx -y tailwindcss@3.4.17 -c tailwind.site.config.js \
  -i src/zentriq/ui/tailwind.site.css \
  -o src/zentriq/ui/static/site.css --minify

echo "built app.css + site.css"
