"""Helpers for the OBS Studio (Flatpak) integration page."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .runner import CommandRunner, default_runner

FLATPAK_ID = "com.obsproject.Studio"
SCRIPT_NAME = "audiobridge_obs_status.py"
TAG_RE = re.compile(r"\s+\[(CONNECTED|REMOVED|NO SIGNAL|ACTIVE|CHECK ERROR)\]$")


def obs_config_dirs() -> list:
    home = Path.home()
    return [home / ".var/app" / FLATPAK_ID / "config/obs-studio",   # Flatpak
            home / ".config/obs-studio"]                              # native


def bundled_script() -> Path:
    return Path(__file__).resolve().parents[2] / "obs" / SCRIPT_NAME


def tag_for_status(status: str, show_no_signal: bool = True) -> str:
    """Same mapping as the OBS script."""
    if status == "DISCONNECTED":
        return "[REMOVED]"
    if status == "NO SIGNAL" and show_no_signal:
        return "[NO SIGNAL]"
    if status in ("CONNECTED", "ACTIVE", "NO SIGNAL"):
        return "[CONNECTED]"
    return ""


@dataclass
class ObsInfo:
    flatpak_installed: bool = False
    version: str = ""
    running: bool = False
    config_dir: Optional[Path] = None
    scripts_dir: Optional[Path] = None
    installed_script: Optional[Path] = None
    script_up_to_date: bool = False
    other_tag_scripts: list = field(default_factory=list)


def inspect_obs(runner: CommandRunner = default_runner) -> ObsInfo:
    info = ObsInfo()
    if runner.available("flatpak"):
        res = runner.run(["flatpak", "info", FLATPAK_ID], timeout=8)
        if res.ok:
            info.flatpak_installed = True
            for line in res.stdout.splitlines():
                if line.strip().lower().startswith("version:"):
                    info.version = line.split(":", 1)[1].strip()
        ps = runner.run(["flatpak", "ps", "--columns=application"], timeout=5)
        info.running = ps.ok and FLATPAK_ID in ps.stdout
    for d in obs_config_dirs():
        if d.is_dir():
            info.config_dir = d
            break
    if info.config_dir is None and info.flatpak_installed:
        info.config_dir = obs_config_dirs()[0]
    if info.config_dir:
        info.scripts_dir = info.config_dir / "scripts"
        cand = info.scripts_dir / SCRIPT_NAME
        if cand.exists():
            info.installed_script = cand
            try:
                info.script_up_to_date = cand.read_bytes() == bundled_script().read_bytes()
            except OSError:
                pass
        # Other scripts that also tag source names (e.g. an older status script)
        scenes = info.config_dir / "basic" / "scenes"
        if scenes.is_dir():
            for js in scenes.glob("*.json"):
                try:
                    text = js.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                for m in re.finditer(r'"path"\s*:\s*"([^"]+\.py)"', text):
                    p = m.group(1)
                    if Path(p).name != SCRIPT_NAME and "status" in Path(p).name.lower() \
                            and p not in info.other_tag_scripts:
                        info.other_tag_scripts.append(p)
    return info


def install_script(info: ObsInfo) -> Path:
    """Copy the bundled script into OBS's scripts folder (user files only)."""
    if info.scripts_dir is None:
        raise RuntimeError("OBS configuration folder not found - start OBS once first.")
    info.scripts_dir.mkdir(parents=True, exist_ok=True)
    dest = info.scripts_dir / SCRIPT_NAME
    shutil.copyfile(bundled_script(), dest)
    return dest
