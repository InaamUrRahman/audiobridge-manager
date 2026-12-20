"""Validation of every value that is passed to an external command.

Values are never interpolated into a shell (``shell=True`` is never used),
but we still validate them so a malformed name cannot be mistaken for an
option (e.g. a value starting with ``-``) and so errors are caught early
with a readable message.
"""

from __future__ import annotations

import re

# PipeWire / PulseAudio node names: alsa_input.pci-0000_00_1f.3.analog-stereo,
# bluez_input.AA:BB:CC:DD:EE:FF.0, alsa_output.usb-Foo_Bar-00.analog-stereo.monitor
_DEVICE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:\-@+]{0,254}$")
# Port names: analog-input-internal-mic, [Out] Speaker, hdmi-output-0
_PORT_RE = re.compile(r"^[A-Za-z0-9\[][A-Za-z0-9_.:\-\[\] ]{0,127}$")
# ALSA control names: 'Capture Source', 'Internal Mic Boost', 'IEC958'
_CONTROL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _\-/.()]{0,63}$")
# ALSA enumerated item names: 'Internal Mic', 'Headset Mic'
_ENUM_ITEM_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _\-/.()+]{0,63}$")
# ALSA PCM device strings: hw:0,0  plughw:1,0  default  pulse  pipewire
_ALSA_PCM_RE = re.compile(r"^(default|pulse|pipewire|(plug)?hw:\d{1,2}(,\d{1,2}){0,2})$")


class ValidationError(ValueError):
    """Raised when a value is not safe/valid to pass to an audio command."""


def validate_device_name(name: str) -> str:
    if not isinstance(name, str) or not _DEVICE_RE.match(name):
        raise ValidationError(f"Invalid audio device name: {name!r}")
    return name


def validate_port_name(name: str) -> str:
    if not isinstance(name, str) or not _PORT_RE.match(name):
        raise ValidationError(f"Invalid port name: {name!r}")
    return name


def validate_control_name(name: str) -> str:
    if not isinstance(name, str) or not _CONTROL_RE.match(name):
        raise ValidationError(f"Invalid ALSA control name: {name!r}")
    return name


def validate_enum_item(name: str) -> str:
    if not isinstance(name, str) or not _ENUM_ITEM_RE.match(name):
        raise ValidationError(f"Invalid ALSA item name: {name!r}")
    return name


def validate_card_index(index) -> int:
    try:
        value = int(index)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid sound card index: {index!r}") from None
    if not 0 <= value <= 31:
        raise ValidationError(f"Sound card index out of range: {value}")
    return value


def validate_alsa_pcm(device: str) -> str:
    if not isinstance(device, str) or not _ALSA_PCM_RE.match(device):
        raise ValidationError(f"Invalid ALSA PCM device: {device!r}")
    return device


def validate_percent(value, maximum: int = 100) -> int:
    """Volume percentage. ``maximum`` defaults to 100 so the app never
    over-amplifies (>100% software gain) unless explicitly allowed."""
    try:
        pct = int(round(float(value)))
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid volume value: {value!r}") from None
    if not 0 <= pct <= maximum:
        raise ValidationError(f"Volume {pct}% is outside 0-{maximum}%")
    return pct


def validate_raw_level(value, minimum: int, maximum: int) -> int:
    try:
        raw = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid control level: {value!r}") from None
    if not minimum <= raw <= maximum:
        raise ValidationError(f"Level {raw} is outside {minimum}-{maximum}")
    return raw


def validate_duration(seconds, maximum: int = 60) -> int:
    try:
        sec = int(seconds)
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid duration: {seconds!r}") from None
    if not 1 <= sec <= maximum:
        raise ValidationError(f"Duration must be 1-{maximum} seconds")
    return sec
