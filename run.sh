#!/usr/bin/env bash
# Start AudioBridge Manager from the source folder (after ./install.sh).
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$APP_DIR/.venv/bin/python" ]]; then
  echo "Run ./install.sh first." >&2
  exit 1
fi
exec "$APP_DIR/.venv/bin/python" "$APP_DIR/main.py" "$@"
