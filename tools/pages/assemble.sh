#!/usr/bin/env bash
# Assemble the GitHub Pages site into $1 (default _site), exactly as CI does:
#   - site/ (the main page) at the root
#   - every "live" entry in site/sites.json under /<slug>/
#     ("build": "markdown" entries are rendered by build_books.py first)
#   - a redirect from the course's old URL
# Local preview:  make pages && python3 -m http.server -d _site 8000
set -euo pipefail

OUT="${1:-_site}"
PY="${PYTHON:-python3}"
cd "$(dirname "$0")/../.."

rm -rf "$OUT" _build
mkdir -p "$OUT"
cp -r site/. "$OUT/"

"$PY" tools/pages/build_books.py --out _build

jq -r '.sites[] | select(.status == "live") |
       "\(.slug)\t\(if .build == "markdown" then "_build/\(.slug)" else .source end)"' site/sites.json |
while IFS=$'\t' read -r slug dir; do
  if [ ! -f "$dir/index.html" ]; then
    echo "::error::$dir/index.html not found for site '$slug'" >&2; exit 1
  fi
  rsync -a \
    --exclude node_modules --exclude tests --exclude tools \
    --exclude test-results --exclude playwright-report \
    --exclude 'package*.json' --exclude 'playwright.config.*' \
    --exclude '.gitignore' --exclude '*.md' \
    "$dir/" "$OUT/$slug/"
done

# Keep the old long URL of the Quant SWE course working.
mkdir -p "$OUT/quant-swe-course/guide"
cat > "$OUT/quant-swe-course/guide/index.html" <<'EOF'
<!doctype html>
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=../../quant-swe/">
<link rel="canonical" href="../../quant-swe/">
<a href="../../quant-swe/">This course has moved.</a>
<script>location.replace("../../quant-swe/" + location.search + location.hash)</script>
EOF

touch "$OUT/.nojekyll"
find "$OUT" -maxdepth 2 -type d | sort
