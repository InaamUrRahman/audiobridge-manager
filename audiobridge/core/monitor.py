"""Connection monitoring logic (pure Python, GUI-independent).

Separates two different questions:

* **Availability** - does the device exist in PipeWire, and does its jack
  report it as plugged in?  -> CONNECTED / DISCONNECTED
* **Signal** - is any audio actually arriving?  -> ACTIVE / NO SIGNAL

A device can be CONNECTED but have NO SIGNAL (e.g. cable plugged into the
wrong jack, source muted, amplifier off).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional

from .models import ACTIVE, CONNECTED, DISCONNECTED, NO_SIGNAL, UNKNOWN, Snapshot


@dataclass
class DeviceStatus:
    name: str
    description: str = ""
    status: str = UNKNOWN
    present: bool = False
    available: bool = False
    muted: bool = False
    level_db: Optional[float] = None
    last_seen: float = 0.0
    last_signal: float = 0.0
    first_seen: float = 0.0
    is_default: bool = False
    is_monitor: bool = False
    port: str = ""
    note: str = ""


@dataclass
class MonitorEvent:
    kind: str           # "disconnected" | "reconnected" | "new" | "unplugged" | "plugged"
    name: str
    description: str
    timestamp: float = field(default_factory=time.time)

    def message(self) -> str:
        label = self.description or self.name
        return {
            "disconnected": f"Input device disconnected: {label}",
            "reconnected": f"Input device reconnected: {label}",
            "new": f"New input device detected: {label}",
            "unplugged": f"Input jack unplugged: {label}",
            "plugged": f"Input jack plugged in: {label}",
        }.get(self.kind, f"{self.kind}: {label}")


class ConnectionMonitor:
    def __init__(self, signal_threshold_db: float = -55.0,
                 no_signal_after: float = 3.0, include_monitors: bool = False):
        self.signal_threshold_db = signal_threshold_db
        self.no_signal_after = no_signal_after
        self.include_monitors = include_monitors
        self.devices: dict = {}
        self._initialised = False
        self.server_ok = True

    def update(self, snap: Snapshot, levels: Optional[dict] = None,
               now: Optional[float] = None) -> list:
        """Feed a new snapshot (and optional {source_name: peak_dBFS}).
        Returns the list of MonitorEvents caused by this update."""
        now = time.time() if now is None else now
        levels = levels or {}
        events = []
        if not snap.ok:
            # Audio server unreachable: don't claim devices were removed.
            self.server_ok = False
            for st in self.devices.values():
                st.status = UNKNOWN
                st.note = "audio server not reachable"
            return events
        self.server_ok = True

        current = {d.name: d for d in snap.inputs(self.include_monitors)}
        for name, dev in current.items():
            st = self.devices.get(name)
            if st is None:
                st = DeviceStatus(name=name, first_seen=now)
                self.devices[name] = st
                if self._initialised:
                    events.append(MonitorEvent("new", name, dev.description, now))
            elif not st.present:
                events.append(MonitorEvent("reconnected", name, dev.description, now))
            elif st.available and not dev.available:
                events.append(MonitorEvent("unplugged", name, dev.description, now))
            elif not st.available and dev.available:
                events.append(MonitorEvent("plugged", name, dev.description, now))
            st.description = dev.description
            st.present = True
            st.available = dev.available
            st.muted = dev.mute
            st.last_seen = now
            st.is_default = dev.is_default
            st.is_monitor = dev.is_monitor
            st.port = dev.active_port
            st.level_db = levels.get(name)
            self._classify(st, now)

        for name, st in self.devices.items():
            if name not in current and st.present:
                st.present = False
                st.available = False
                st.level_db = None
                st.status = DISCONNECTED
                st.note = "device removed from the audio server"
                events.append(MonitorEvent("disconnected", name, st.description, now))
        self._initialised = True
        return events

    def _classify(self, st: DeviceStatus, now: float) -> None:
        st.note = ""
        if not st.present or not st.available:
            st.status = DISCONNECTED
            st.note = "jack reports unplugged" if st.present else "device removed"
            return
        if st.level_db is None:
            st.status = CONNECTED
            st.note = "signal not measured"
            return
        if st.level_db >= self.signal_threshold_db:
            st.last_signal = now
            st.status = ACTIVE
            return
        # Hold ACTIVE briefly to avoid flicker between words.
        if st.last_signal and now - st.last_signal < self.no_signal_after:
            st.status = ACTIVE
            return
        if not st.last_signal and now - st.first_seen < self.no_signal_after:
            st.status = CONNECTED
            st.note = "measuring…"
            return
        st.status = NO_SIGNAL
        st.note = "source is muted" if st.muted else "device present, but no audio above threshold"

    def statuses(self) -> list:
        return sorted(self.devices.values(), key=lambda s: (not s.present, s.description or s.name))

    def get(self, name: str) -> Optional[DeviceStatus]:
        return self.devices.get(name)
