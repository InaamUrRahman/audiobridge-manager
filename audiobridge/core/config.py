"""Paths, settings and logging.

Everything lives in the user's home directory - no system files are touched.

* settings: ~/.config/audiobridge-manager/settings.json
* logs:     ~/.local/state/audiobridge-manager/audiobridge.log
* history:  ~/.local/state/audiobridge-manager/diagnostics-history.log
* OBS link: ~/.local/state/audiobridge-manager/status.json
* recordings: ~/.local/state/audiobridge-manager/recordings/
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_DIR_NAME = "audiobridge-manager"


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / APP_DIR_NAME


def state_dir() -> Path:
    # Fixed location (not $XDG_STATE_HOME): the OBS Flatpak script reads the
    # status file from here, and inside Flatpak XDG_STATE_HOME points elsewhere.
    return Path(os.path.expanduser("~/.local/state")) / APP_DIR_NAME


def recordings_dir() -> Path:
    return state_dir() / "recordings"


def status_file_path() -> Path:
    return state_dir() / "status.json"


@dataclass
class Settings:
    language: str = "en"                 # en | ur
    theme: str = "dark"                  # dark | light
    refresh_seconds: float = 2.0
    notifications: bool = True
    signal_probe: bool = True            # meter all inputs (needed for NO SIGNAL)
    signal_threshold_db: float = -55.0
    no_signal_after: float = 3.0
    include_monitor_sources: bool = False
    write_obs_status: bool = True
    record_seconds: int = 5
    safety_acknowledged: bool = False
    window_geometry: str = ""
    extra: dict = field(default_factory=dict)

    @classmethod
    def load(cls) -> "Settings":
        path = config_dir() / "settings.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        s = cls(**known)
        if s.language not in ("en", "ur"):
            s.language = "en"
        if s.theme not in ("dark", "light"):
            s.theme = "dark"
        s.refresh_seconds = min(10.0, max(1.0, float(s.refresh_seconds)))
        s.record_seconds = min(30, max(1, int(s.record_seconds)))
        return s

    def save(self) -> None:
        path = config_dir() / "settings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        os.replace(tmp, path)


def setup_logging(verbose: bool = False) -> Path:
    sdir = state_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    log_path = sdir / "audiobridge.log"
    root = logging.getLogger("audiobridge")
    root.setLevel(logging.DEBUG)
    if not any(isinstance(h, logging.handlers.RotatingFileHandler) for h in root.handlers):
        fh = logging.handlers.RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3,
                                                  encoding="utf-8")
        fh.setLevel(logging.DEBUG if verbose else logging.INFO)
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root.addHandler(fh)
        sh = logging.StreamHandler()
        sh.setLevel(logging.DEBUG if verbose else logging.ERROR)
        sh.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        root.addHandler(sh)
    return log_path


def append_history(title: str, text: str) -> None:
    """Append a diagnostic run to the persistent diagnostics history."""
    try:
        sdir = state_dir()
        sdir.mkdir(parents=True, exist_ok=True)
        path = sdir / "diagnostics-history.log"
        if path.exists() and path.stat().st_size > 2_000_000:
            path.replace(path.with_suffix(".log.1"))
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} - {title} =====\n")
            fh.write(text.rstrip() + "\n")
    except OSError:
        logging.getLogger("audiobridge").exception("could not write diagnostics history")
