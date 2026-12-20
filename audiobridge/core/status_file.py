"""Status file shared with the OBS script (``obs/audiobridge_obs_status.py``).

Format (version 1)::

    {"version": 1, "updated": 1734600000.0, "server_ok": true,
     "default_source": "alsa_input...",
     "sources": {"alsa_input...": {"status": "ACTIVE", "present": true,
                                   "available": true, "level_db": -32.1,
                                   "description": "Built-in Audio"}}}
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

from .config import status_file_path

STATUS_VERSION = 1


def build_status(monitor, default_source: str = "") -> dict:
    sources = {}
    for st in monitor.statuses():
        sources[st.name] = {
            "status": st.status,
            "present": st.present,
            "available": st.available,
            "muted": st.muted,
            "level_db": None if st.level_db is None else round(st.level_db, 1),
            "description": st.description,
        }
    return {"version": STATUS_VERSION, "updated": time.time(),
            "server_ok": monitor.server_ok, "default_source": default_source,
            "sources": sources}


def write_status(data: dict, path: Optional[Path] = None) -> None:
    path = path or status_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)          # atomic: OBS never reads a half-written file


def read_status(path: Optional[Path] = None, max_age: float = 8.0) -> Optional[dict]:
    path = path or status_file_path()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("version") != STATUS_VERSION:
        return None
    if time.time() - float(data.get("updated", 0)) > max_age:
        return None
    return data
