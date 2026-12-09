#!/usr/bin/env bash
# Per-user install for Arch-based distros (CachyOS, EndeavourOS, Manjaro, ...).
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v pacman >/dev/null; then
  missing=()
  for p in pyside6 qt6-declarative qt6-svg qt6-wayland python-cryptography; do
    pacman -Qq "$p" &>/dev/null || missing+=("$p")
  done
  if [ ${#missing[@]} -gt 0 ]; then
    echo "Installing dependencies: ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
  fi
else
  echo "pacman not found: install PySide6, Qt6 SVG/Wayland and python-cryptography yourself." >&2
fi

APP="$HOME/.local/share/ghostvault/app"
rm -rf "$APP"
mkdir -p "$APP" "$HOME/.local/bin"
cp -r src/ghostvault "$APP/ghostvault"
find "$APP" -name __pycache__ -type d -prune -exec rm -rf {} +

# Absolute paths everywhere: app launchers often start with a minimal PATH.
cat > "$HOME/.local/bin/ghostvault" <<LAUNCH
#!/bin/sh
export PYTHONPATH="$APP\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m ghostvault "\$@"
LAUNCH
chmod +x "$HOME/.local/bin/ghostvault"

install -Dm644 src/ghostvault/ghostvault.svg \
  "$HOME/.local/share/icons/hicolor/scalable/apps/ghostvault.svg"
install -Dm644 data/local.ghostvault.desktop \
  "$HOME/.local/share/applications/local.ghostvault.desktop"
sed -i "s|^Exec=.*|Exec=$HOME/.local/bin/ghostvault|" \
  "$HOME/.local/share/applications/local.ghostvault.desktop"

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
gtk-update-icon-cache -f "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "Installed. Launch 'GhostVault' from your launcher, or run: ghostvault"
