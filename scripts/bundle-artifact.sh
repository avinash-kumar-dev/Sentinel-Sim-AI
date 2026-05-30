#!/usr/bin/env bash
set -euo pipefail

# bundle-artifact.sh
# Bundles the React frontend into a single self-contained HTML artifact.
# Based on Anthropic's web-artifacts-builder skill.
# Usage: bash scripts/bundle-artifact.sh
# Must be run from inside the frontend directory.

if [ ! -f "index.html" ]; then
  echo "[bundle-artifact] Error: index.html not found. Run this from the frontend root."
  exit 1
fi

echo "[bundle-artifact] Installing bundling dependencies..."
npm install -D parcel@latest @parcel/config-default parcel-resolver-tspaths html-inline

# Write .parcelrc for path alias support
cat > .parcelrc << 'EOF'
{
  "extends": "@parcel/config-default",
  "resolvers": ["parcel-resolver-tspaths", "..."]
}
EOF

echo "[bundle-artifact] Building with Parcel..."
npx parcel build index.html --no-source-maps --dist-dir parcel-dist

echo "[bundle-artifact] Inlining assets into single HTML..."
npx html-inline parcel-dist/index.html -o bundle.html

echo "[bundle-artifact] Done. Output: bundle.html"
