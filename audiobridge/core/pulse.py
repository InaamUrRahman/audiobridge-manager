"""PipeWire (pipewire-pulse) / PulseAudio access through ``pactl``.

``pactl -f json`` (pactl >= 16) is preferred; plain-text output is parsed as
a fallback so older systems still work.
"""

from __future__ import annotations

import json
import re
import time
from typing import Optional

from .models import SINK, SOURCE, AudioDevice, Port, Snapshot
from .runner import CommandResult, CommandRunner, default_runner
from .validation import validate_device_name, validate_percent, validate_port_name

PACTL_TIMEOUT = 4.0


# --------------------------------------------------------------------------
# Parsing helpers (pure functions - unit tested against real fixtures)
# --------------------------------------------------------------------------

def _int_or_none(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _avg_volume_percent(volume) -> int:
    if not isinstance(volume, dict) or not volume:
        return 0
    pcts = []
    for chan in volume.values():
        if isinstance(chan, dict):
            raw = str(chan.get("value_percent", "0")).strip().rstrip("%")
            try:
                pcts.append(float(raw))
            except ValueError:
                pass
    return int(round(sum(pcts) / len(pcts))) if pcts else 0


def _device_from_props(dev: AudioDevice, props: dict) -> None:
    dev.card = _int_or_none(props.get("alsa.card", props.get("api.alsa.card")))
    dev.api = str(props.get("device.api", ""))
    dev.bus = str(props.get("device.bus", ""))
    dev.form_factor = str(props.get("device.form_factor", ""))
    dev.nick = str(props.get("node.nick", ""))
    if props.get("device.class") == "monitor":
        dev.is_monitor = True


def parse_devices_json(text: str, kind: str) -> list:
    """Parse ``pactl -f json list sinks|sources``."""
    data = json.loads(text) if text.strip() else []
    if not isinstance(data, list):
        raise ValueError("Unexpected pactl JSON (expected a list)")
    devices = []
    for item in data:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        dev = AudioDevice(
            name=str(item["name"]),
            kind=kind,
            description=str(item.get("description", "")),
            index=_int_or_none(item.get("index")) or -1,
            state=str(item.get("state", "UNKNOWN")).upper(),
            mute=bool(item.get("mute", False)),
            volume_percent=_avg_volume_percent(item.get("volume")),
            channels=len(item.get("volume") or {}) or 2,
            active_port=str(item.get("active_port") or ""),
        )
        for p in item.get("ports") or []:
            if isinstance(p, dict) and p.get("name"):
                dev.ports.append(Port(
                    name=str(p["name"]),
                    description=str(p.get("description", "")),
                    type=str(p.get("type", "")),
                    priority=_int_or_none(p.get("priority")) or 0,
                    availability=str(p.get("availability", "availability unknown")),
                ))
        _device_from_props(dev, item.get("properties") or {})
        if kind == SOURCE and item.get("monitor_source") == "" and dev.name.endswith(".monitor"):
            dev.is_monitor = True
        if kind == SOURCE and str(item.get("monitor_of_sink", "n/a")) not in ("n/a", "", "None"):
            dev.is_monitor = True
        if dev.name.endswith(".monitor"):
            dev.is_monitor = True
        if dev.is_monitor:
            # pactl reports the *sink's* ports on monitor sources - ignore them.
            dev.ports = []
            dev.active_port = ""
        devices.append(dev)
    return devices


_SECTION_RE = re.compile(r"^(Sink|Source) #(\d+)\s*$")
_PORT_LINE_RE = re.compile(r"^\s+([^:]+): (.*?) \((.*)\)\s*$")


def parse_devices_text(text: str, kind: str) -> list:
    """Parse plain ``pactl list sinks|sources`` (LC_ALL=C)."""
    devices = []
    dev: Optional[AudioDevice] = None
    section = ""
    for raw in text.splitlines():
        m = _SECTION_RE.match(raw)
        if m:
            dev = AudioDevice(name="", kind=kind, index=int(m.group(2)))
            devices.append(dev)
            section = ""
            continue
        if dev is None:
            continue
        line = raw.strip()
        if raw.startswith("\t") and not raw.startswith("\t\t"):
            section = ""
            key, _, value = line.partition(":")
            value = value.strip()
            if key == "Name":
                dev.name = value
            elif key == "Description":
                dev.description = value
            elif key == "State":
                dev.state = value.upper()
            elif key == "Mute":
                dev.mute = value.lower() == "yes"
            elif key == "Volume":
                pcts = [float(p) for p in re.findall(r"(\d+)%", value)]
                if pcts:
                    dev.volume_percent = int(round(sum(pcts) / len(pcts)))
                    dev.channels = len(pcts)
            elif key == "Monitor of Sink":
                if value not in ("n/a", ""):
                    dev.is_monitor = True
            elif key == "Active Port":
                dev.active_port = value
            elif key == "Ports":
                section = "ports"
            elif key == "Properties":
                section = "props"
            continue
        if section == "ports" and raw.startswith("\t\t"):
            pm = _PORT_LINE_RE.match(raw)
            if pm:
                pname, pdesc, extra = pm.group(1).strip(), pm.group(2), pm.group(3)
                fields = dict(
                    (k.strip(), v.strip()) for k, _, v in
                    (part.partition(":") for part in extra.split(","))
                )
                avail = "availability unknown"
                for part in extra.split(","):
                    part = part.strip()
                    if part in ("available", "not available", "availability unknown"):
                        avail = part
                dev.ports.append(Port(
                    name=pname, description=pdesc, type=fields.get("type", ""),
                    priority=_int_or_none(fields.get("priority")) or 0,
                    availability=avail,
                ))
        elif section == "props" and raw.startswith("\t\t"):
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"')
            if key in ("alsa.card", "api.alsa.card"):
                dev.card = _int_or_none(value)
            elif key == "device.api":
                dev.api = value
            elif key == "device.bus":
                dev.bus = value
            elif key == "device.form_factor":
                dev.form_factor = value
            elif key == "node.nick":
                dev.nick = value
            elif key == "device.class" and value == "monitor":
                dev.is_monitor = True
    result = []
    for d in devices:
        if not d.name:
            continue
        if d.name.endswith(".monitor"):
            d.is_monitor = True
        if d.is_monitor:
            d.ports, d.active_port = [], ""
        result.append(d)
    return result


def parse_info_json(text: str) -> dict:
    data = json.loads(text)
    return {
        "server_name": str(data.get("server_name", "")),
        "default_sink": str(data.get("default_sink_name", "")),
        "default_source": str(data.get("default_source_name", "")),
    }


def parse_info_text(text: str) -> dict:
    info = {"server_name": "", "default_sink": "", "default_source": ""}
    for line in text.splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        if key == "Server Name":
            info["server_name"] = value
        elif key == "Default Sink":
            info["default_sink"] = value
        elif key == "Default Source":
            info["default_source"] = value
    return info


# --------------------------------------------------------------------------
# Backend
# --------------------------------------------------------------------------

class PulseBackend:
    def __init__(self, runner: CommandRunner = default_runner):
        self.runner = runner
        self._json_supported: Optional[bool] = None

    @property
    def available(self) -> bool:
        return self.runner.available("pactl")

    def _pactl(self, *args, mutating=False) -> CommandResult:
        return self.runner.run(["pactl", *args], timeout=PACTL_TIMEOUT, mutating=mutating)

    def _list(self, what: str, kind: str) -> list:
        if self._json_supported is not False:
            res = self._pactl("-f", "json", "list", what)
            if res.ok:
                try:
                    devices = parse_devices_json(res.stdout, kind)
                    self._json_supported = True
                    return devices
                except (ValueError, json.JSONDecodeError):
                    self._json_supported = False
            elif res.missing:
                raise RuntimeError(res.summary())
            elif "invalid" in res.stderr.lower() or "unrecognized" in res.stderr.lower():
                self._json_supported = False
            else:
                raise RuntimeError(res.summary())
        res = self._pactl("list", what)
        if not res.ok:
            raise RuntimeError(res.summary())
        return parse_devices_text(res.stdout, kind)

    def server_info(self) -> dict:
        if self._json_supported is not False:
            res = self._pactl("-f", "json", "info")
            if res.ok:
                try:
                    return parse_info_json(res.stdout)
                except (ValueError, json.JSONDecodeError):
                    pass
        res = self._pactl("info")
        if not res.ok:
            raise RuntimeError(res.summary())
        return parse_info_text(res.stdout)

    def snapshot(self) -> Snapshot:
        snap = Snapshot(timestamp=time.time())
        if not self.available:
            snap.error = "pactl is not installed (package: pulseaudio-utils)"
            return snap
        try:
            info = self.server_info()
            snap.sinks = self._list("sinks", SINK)
            snap.sources = self._list("sources", SOURCE)
        except RuntimeError as exc:
            snap.error = str(exc)
            return snap
        snap.server_name = info["server_name"]
        snap.default_sink = info["default_sink"]
        snap.default_source = info["default_source"]
        for dev in snap.sinks:
            dev.is_default = dev.name == snap.default_sink
        for dev in snap.sources:
            dev.is_default = dev.name == snap.default_source
        return snap

    # ---- state-changing operations (callers must confirm with the user) ----

    def set_default(self, kind: str, name: str) -> CommandResult:
        validate_device_name(name)
        verb = "set-default-sink" if kind == SINK else "set-default-source"
        return self._pactl(verb, name, mutating=True)

    def set_volume(self, kind: str, name: str, percent) -> CommandResult:
        validate_device_name(name)
        pct = validate_percent(percent)
        verb = "set-sink-volume" if kind == SINK else "set-source-volume"
        return self._pactl(verb, name, f"{pct}%", mutating=True)

    def set_mute(self, kind: str, name: str, mute: bool) -> CommandResult:
        validate_device_name(name)
        verb = "set-sink-mute" if kind == SINK else "set-source-mute"
        return self._pactl(verb, name, "1" if mute else "0", mutating=True)

    def set_port(self, kind: str, name: str, port: str) -> CommandResult:
        validate_device_name(name)
        validate_port_name(port)
        verb = "set-sink-port" if kind == SINK else "set-source-port"
        return self._pactl(verb, name, port, mutating=True)

    @staticmethod
    def describe_command(kind: str, action: str, name: str, value=None) -> str:
        """Human-readable preview of the command, for confirmation dialogs."""
        prefix = "sink" if kind == SINK else "source"
        if action == "default":
            return f"pactl set-default-{prefix} {name}"
        if action == "port":
            return f"pactl set-{prefix}-port {name} {value}"
        if action == "mute":
            return f"pactl set-{prefix}-mute {name} {'1' if value else '0'}"
        if action == "volume":
            return f"pactl set-{prefix}-volume {name} {value}%"
        return f"pactl {action} {name}"
