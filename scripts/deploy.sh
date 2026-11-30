#!/usr/bin/env bash
set -euo pipefail

# Builds the tech tree and installs it where Caddy on lawrence serves it:
# https://sfdb.home.tealgardens.com (tailnet only; route in ../homelab/scripts/caddy/Caddyfile).
# The installed copy lives outside ~/Documents because that tree is TCC-protected.

REPO="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${SFDB_DEST:-/opt/homebrew/var/sfdb}"

python3 "$REPO/scripts/build-techtree.py"
mkdir -p "$DEST"
cp "$REPO/content/tech-tree.html" "$DEST/index.html.new"
mv -f "$DEST/index.html.new" "$DEST/index.html"
echo "installed -> $DEST/index.html"
