"""Plain data models shared by the backend, the monitor and the UI."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

SINK = "sink"
SOURCE = "source"

# Connection-monitor status labels
CONNECTED = "CONNECTED"
DISCONNECTED = "DISCONNECTED"
NO_SIGNAL = "NO SIGNAL"
ACTIVE = "ACTIVE"
UNKNOWN = "UNKNOWN"


@dataclass
class Port:
    name: str
    description: str = ""
    type: str = ""
    priority: int = 0
    availability: str = "availability unknown"   # available | not available | ...

    @property
    def unplugged(self) -> bool:
        return self.availability.strip().lower() in ("not available", "no")

    @property
    def plugged(self) -> bool:
        return self.availability.strip().lower() in ("available", "yes")


@dataclass
class AudioDevice:
    name: str
    kind: str                       # SINK or SOURCE
    description: str = ""
    index: int = -1
    state: str = "UNKNOWN"          # RUNNING | IDLE | SUSPENDED
    mute: bool = False
    volume_percent: int = 0
    channels: int = 2
    ports: list = field(default_factory=list)
    active_port: str = ""
    is_monitor: bool = False
    is_default: bool = False
    card: Optional[int] = None
    api: str = ""                   # alsa, bluez5, ...
    bus: str = ""                   # pci, usb, bluetooth
    form_factor: str = ""           # internal, headset, webcam ...
    nick: str = ""

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.name}"

    @property
    def active_port_obj(self) -> Optional[Port]:
        for port in self.ports:
            if port.name == self.active_port:
                return port
        return None

    @property
    def available(self) -> bool:
        """False when the active port reports the jack is unplugged."""
        port = self.active_port_obj
        return not (port is not None and port.unplugged)

    @property
    def running(self) -> bool:
        return self.state.upper() == "RUNNING"

    @property
    def display_name(self) -> str:
        base = self.description or self.name
        port = self.active_port_obj
        if port and port.description and not self.is_monitor and len(self.ports) > 1:
            return f"{base} — {port.description}"
        return base

    @property
    def device_type(self) -> str:
        """Short human-readable category."""
        if self.is_monitor:
            return "Monitor (loopback of output)"
        port = self.active_port_obj
        ptype = (port.type if port else "").lower()
        pname = (port.name if port else "").lower()
        if self.api == "bluez5" or self.bus == "bluetooth":
            return "Bluetooth"
        if "hdmi" in pname or "hdmi" in self.name.lower():
            return "HDMI / DisplayPort"
        if self.bus == "usb":
            return "USB audio"
        if self.kind == SOURCE:
            if "internal" in pname:
                return "Internal Mic"
            if "headset" in pname or ptype == "headset":
                return "Headset Mic"
            if "headphone-mic" in pname:
                return "Headphone/Combo-jack Mic"
            if "line" in pname:
                return "Line In"
            return "Microphone / Capture"
        if "speaker" in pname or ptype == "speaker":
            return "Speakers"
        if "headphone" in pname or ptype == "headphones":
            return "Headphones / Line Out jack"
        if "line" in pname:
            return "Line Out"
        return "Playback device"


@dataclass
class Snapshot:
    """One poll of the audio server."""
    sinks: list = field(default_factory=list)
    sources: list = field(default_factory=list)
    default_sink: str = ""
    default_source: str = ""
    server_name: str = ""
    error: str = ""
    timestamp: float = 0.0

    @property
    def ok(self) -> bool:
        return not self.error

    def all_devices(self) -> list:
        return list(self.sinks) + list(self.sources)

    def find(self, name: str, kind: Optional[str] = None) -> Optional[AudioDevice]:
        for dev in self.all_devices():
            if dev.name == name and (kind is None or dev.kind == kind):
                return dev
        return None

    def inputs(self, include_monitors: bool = False) -> list:
        return [s for s in self.sources if include_monitors or not s.is_monitor]


@dataclass
class AlsaCard:
    index: int
    id: str
    driver: str = ""
    name: str = ""
    long_name: str = ""


@dataclass
class AlsaPcm:
    card: int
    card_id: str
    device: int
    name: str
    description: str = ""
    direction: str = "capture"      # capture | playback

    @property
    def hw(self) -> str:
        return f"hw:{self.card},{self.device}"


@dataclass
class MixerControl:
    """An ALSA simple mixer control as reported by ``amixer scontents``."""
    name: str
    index: int = 0
    capabilities: list = field(default_factory=list)
    limits: Optional[tuple] = None      # (min, max) for volume-type controls
    values: dict = field(default_factory=dict)   # channel -> raw int
    percents: dict = field(default_factory=dict)
    db: dict = field(default_factory=dict)
    switches: dict = field(default_factory=dict)  # channel -> bool
    items: list = field(default_factory=list)     # enum items
    current_item: str = ""

    @property
    def is_enum(self) -> bool:
        return "enum" in self.capabilities or "cenum" in self.capabilities or bool(self.items)

    @property
    def has_volume(self) -> bool:
        return any(c in self.capabilities for c in ("volume", "cvolume", "pvolume")) \
            and self.limits is not None

    @property
    def has_capture_switch(self) -> bool:
        return "cswitch" in self.capabilities

    @property
    def is_capture(self) -> bool:
        caps = self.capabilities
        if any(c.startswith("c") for c in caps):
            return True
        lname = self.name.lower()
        return any(w in lname for w in ("mic", "capture", "line in", "boost"))

    @property
    def raw_value(self) -> Optional[int]:
        if not self.values:
            return None
        vals = list(self.values.values())
        return int(round(sum(vals) / len(vals)))

    @property
    def switch_on(self) -> Optional[bool]:
        if not self.switches:
            return None
        return any(self.switches.values())


@dataclass
class EnumControl:
    """A raw ALSA control of type ENUMERATED (``amixer cget``)."""
    name: str
    numid: int = -1
    items: list = field(default_factory=list)
    current_index: int = -1
    writable: bool = True

    @property
    def current(self) -> str:
        if 0 <= self.current_index < len(self.items):
            return self.items[self.current_index]
        return ""


@dataclass
class JackControl:
    name: str
    plugged: Optional[bool]
    phantom: bool = False   # "Phantom" jacks are always reported present
