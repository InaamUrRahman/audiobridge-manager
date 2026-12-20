#!/usr/bin/env bash
# AudioBridge Manager uninstaller. Asks before removing anything beyond the
# launcher/menu entry/icon. Never uses sudo.
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ask() { local reply; read -r -p "$1 [y/N] " reply || true; [[ "$reply" =~ ^[Yy]$ ]]; }
rm_if() { if [[ -e "$1" ]]; then rm -f -- "$1" && echo "removed $1"; fi; }

echo "== Removing launcher, menu entry and icon"
rm_if "$HOME/.local/bin/audiobridge-manager"
rm_if "$HOME/.local/share/applications/audiobridge-manager.desktop"
rm_if "$HOME/.local/share/icons/hicolor/scalable/apps/audiobridge-manager.svg"
command -v update-desktop-database >/dev/null && \
  update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

for d in "$HOME/.var/app/com.obsproject.Studio/config/obs-studio/scripts" "$HOME/.config/obs-studio/scripts"; do
  if [[ -f "$d/audiobridge_obs_status.py" ]]; then
    echo
    echo "The OBS script is installed at: $d/audiobridge_obs_status.py"
    echo "First remove it inside OBS (Tools → Scripts → select it → '-') so source names are restored."
    if ask "Delete the script file now?"; then rm_if "$d/audiobridge_obs_status.py"; fi
  fi
done

if [[ -d "$HOME/.config/audiobridge-manager" || -d "$HOME/.local/state/audiobridge-manager" ]]; then
  echo
  echo "Settings:              $HOME/.config/audiobridge-manager"
  echo "Logs/recordings/status: $HOME/.local/state/audiobridge-manager"
  if ask "Delete settings, logs, diagnostics history and test recordings?"; then
    rm -rf -- "$HOME/.config/audiobridge-manager" "$HOME/.local/state/audiobridge-manager"
    echo "removed settings and state"
  fi
fi

if [[ -d "$APP_DIR/.venv" ]]; then
  echo
  if ask "Delete the virtual environment ($APP_DIR/.venv, contains PySide6)?"; then
    rm -rf -- "$APP_DIR/.venv"
    echo "removed $APP_DIR/.venv"
  fi
fi

echo
echo "Done. The source folder itself was left in place: $APP_DIR"
echo "Delete it manually if you no longer need it."
echo "System packages (alsa-utils, libxcb-cursor0, ...) were not touched."
