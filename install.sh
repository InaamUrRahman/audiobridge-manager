#!/usr/bin/env bash
# AudioBridge Manager installer (per-user, no root needed for the app itself).
#
#   ./install.sh                 interactive install
#   ./install.sh --no-system     never offer to install apt packages
#   ./install.sh --skip-tests    do not run the test suite
#
# What it does:
#   1. checks Python and the audio command-line tools
#   2. OPTIONALLY (only after you answer "y") runs: sudo apt install <missing packages>
#   3. creates a virtual environment in ./.venv and installs PySide6 into it
#   4. runs the test suite
#   5. installs a launcher (~/.local/bin/audiobridge-manager), a desktop menu
#      entry and an icon - all inside your home folder
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$APP_DIR/.venv"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
LAUNCHER="$BIN_DIR/audiobridge-manager"
OFFER_SYSTEM=1
RUN_TESTS=1

for arg in "$@"; do
  case "$arg" in
    --no-system) OFFER_SYSTEM=0 ;;
    --skip-tests) RUN_TESTS=0 ;;
    -h|--help) sed -n '2,16p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 1 ;;
  esac
done

say()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[!]\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m[ok]\033[0m %s\n' "$*"; }
ask()  { local reply; read -r -p "$1 [y/N] " reply || true; [[ "$reply" =~ ^[Yy]$ ]]; }

if [[ $EUID -eq 0 ]]; then
  echo "Do not run this installer as root. It installs into your home folder." >&2
  exit 1
fi

# ---------------------------------------------------------------- 1. checks
say "Checking Python"
PY="$(command -v python3 || true)"
[[ -n "$PY" ]] || { echo "python3 not found. Install it with: sudo apt install python3" >&2; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "Python 3.10 or newer is required." >&2; exit 1; }
ok "$("$PY" --version)"

say "Checking audio tools"
declare -A PKG=(
  [pactl]=pulseaudio-utils [parec]=pulseaudio-utils [wpctl]=wireplumber
  [pw-record]=pipewire-bin [pw-play]=pipewire-bin [pw-cli]=pipewire-bin
  [amixer]=alsa-utils [arecord]=alsa-utils [aplay]=alsa-utils [notify-send]=libnotify-bin
)
MISSING_PKGS=()
for cmd in pactl parec wpctl pw-record pw-play pw-cli amixer arecord aplay notify-send; do
  if command -v "$cmd" >/dev/null 2>&1; then
    ok "$cmd"
  else
    warn "$cmd is missing (package ${PKG[$cmd]})"
    MISSING_PKGS+=("${PKG[$cmd]}")
  fi
done

# Qt >= 6.5 needs libxcb-cursor0 for X11 windows.
if ! ldconfig -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'; then
  warn "libxcb-cursor0 is missing (Qt needs it to open windows on X11)"
  MISSING_PKGS+=(libxcb-cursor0)
fi

HAVE_ENSUREPIP=1
"$PY" -c 'import ensurepip' 2>/dev/null || HAVE_ENSUREPIP=0
if [[ $HAVE_ENSUREPIP -eq 0 ]]; then
  PYVER="$("$PY" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')"
  warn "python${PYVER}-venv is missing (needed to create a virtual environment with pip)"
  MISSING_PKGS+=("python${PYVER}-venv")
fi

# ---------------------------------------------------------------- 2. optional apt
if [[ ${#MISSING_PKGS[@]} -gt 0 ]]; then
  mapfile -t MISSING_PKGS < <(printf '%s\n' "${MISSING_PKGS[@]}" | sort -u)
  echo
  echo "Missing system packages: ${MISSING_PKGS[*]}"
  echo "Command:  sudo apt install ${MISSING_PKGS[*]}"
  if [[ $OFFER_SYSTEM -eq 1 ]] && ask "Run this command now? (asks for your password)"; then
    sudo apt install "${MISSING_PKGS[@]}"
    "$PY" -c 'import ensurepip' 2>/dev/null && HAVE_ENSUREPIP=1
  else
    warn "Skipped. You can run the command above later."
  fi
fi

# ---------------------------------------------------------------- 3. venv
say "Creating virtual environment in $VENV"
if [[ -x "$VENV/bin/pip" ]]; then
  ok "existing virtual environment found"
elif [[ $HAVE_ENSUREPIP -eq 1 ]]; then
  "$PY" -m venv "$VENV"
else
  echo
  echo "python3-venv is not installed, so pip cannot be set up the normal way."
  echo "Alternative without root: download the official pip bootstrap from"
  echo "  https://bootstrap.pypa.io/pip/pip.pyz  (Python Packaging Authority, ~2 MB)"
  if ask "Download it and use it to install pip into the virtual environment?"; then
    "$PY" -m venv --without-pip "$VENV"
    TMP_PIP="$(mktemp -d)/pip.pyz"
    curl -fsSL -o "$TMP_PIP" https://bootstrap.pypa.io/pip/pip.pyz
    "$VENV/bin/python" "$TMP_PIP" install --quiet pip
    rm -f "$TMP_PIP"
  else
    echo "Cannot continue without pip. Install python3-venv and run ./install.sh again." >&2
    exit 1
  fi
fi

say "Installing Python requirements (PySide6) from PyPI"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -r "$APP_DIR/requirements.txt"
ok "PySide6 $("$VENV/bin/python" -c 'import PySide6; print(PySide6.__version__)')"

# ---------------------------------------------------------------- 4. tests
if [[ $RUN_TESTS -eq 1 ]]; then
  say "Running test suite"
  (cd "$APP_DIR/tests" && "$VENV/bin/python" -m unittest discover -s . -t . 2>&1 | tail -n 4)
fi

# ---------------------------------------------------------------- 5. launcher
say "Installing launcher, menu entry and icon (in your home folder)"
mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"
cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
# AudioBridge Manager launcher (generated by install.sh)
exec "$VENV/bin/python" "$APP_DIR/main.py" "\$@"
EOF
chmod 755 "$LAUNCHER"
chmod 755 "$APP_DIR/run.sh" 2>/dev/null || true
install -m 644 "$APP_DIR/data/audiobridge-manager.svg" "$ICON_DIR/audiobridge-manager.svg"
sed "s|@LAUNCHER@|$LAUNCHER|" "$APP_DIR/data/audiobridge-manager.desktop.in" \
  > "$APPS_DIR/audiobridge-manager.desktop"
chmod 644 "$APPS_DIR/audiobridge-manager.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS_DIR" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null && \
  gtk-update-icon-cache -q -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
ok "launcher:   $LAUNCHER"
ok "menu entry: $APPS_DIR/audiobridge-manager.desktop"

echo
say "Done. Start AudioBridge Manager with any of:"
echo "    audiobridge-manager            (if ~/.local/bin is on your PATH)"
echo "    $LAUNCHER"
echo "    Menu → Sound & Video → AudioBridge Manager"
if ! ldconfig -p 2>/dev/null | grep -q 'libxcb-cursor\.so\.0'; then
  echo
  warn "Remember: the window will not open until you run:  sudo apt install libxcb-cursor0"
fi
