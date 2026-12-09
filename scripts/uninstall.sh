#!/usr/bin/env bash
# Removes the app. Never touches your vault (~/.local/share/ghostvault/data.bin).
set -euo pipefail
rm -rf "$HOME/.local/share/ghostvault/app"
rm -f "$HOME/.local/bin/ghostvault" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/ghostvault.svg" \
      "$HOME/.local/share/applications/local.ghostvault.desktop"
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "App removed. Your vault file (if any) was left alone."
echo "To delete it too: rm -rf ~/.local/share/ghostvault"
