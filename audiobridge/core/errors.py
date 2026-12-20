"""Translate raw command errors into readable explanations."""

from __future__ import annotations

from .runner import CommandResult

PACKAGE_HINTS = {
    "pactl": "pulseaudio-utils",
    "parec": "pulseaudio-utils",
    "paplay": "pulseaudio-utils",
    "wpctl": "wireplumber",
    "pw-cli": "pipewire-bin",
    "pw-dump": "pipewire-bin",
    "pw-record": "pipewire-bin",
    "pw-play": "pipewire-bin",
    "arecord": "alsa-utils",
    "aplay": "alsa-utils",
    "amixer": "alsa-utils",
    "notify-send": "libnotify-bin",
    "flatpak": "flatpak",
    "lspci": "pciutils",
    "lsusb": "usbutils",
}

_PATTERNS = [
    ("connection refused", "The sound server (PipeWire/PulseAudio) is not running or not "
     "reachable. Try: systemctl --user restart pipewire pipewire-pulse wireplumber"),
    ("connection failure", "Cannot connect to the sound server. PipeWire's PulseAudio "
     "service (pipewire-pulse) may be stopped."),
    ("no such entity", "That device no longer exists - it may have been unplugged or renamed."),
    ("device or resource busy", "The device is busy - another program (usually PipeWire "
     "itself) has it open. Record through PipeWire instead of the raw hw: device."),
    ("no such file or directory", "A required device or file was not found."),
    ("permission denied", "Permission denied. Your user may not have access to the sound "
     "devices (/dev/snd). Normally the logged-in desktop user has access automatically."),
    ("invalid argument", "The audio system rejected a value (invalid argument)."),
    ("unable to find simple control", "That mixer control does not exist on this sound card. "
     "Enumerated controls like 'Capture Source' need 'amixer cset', not 'sset'."),
    ("cannot find the given element", "That ALSA control does not exist on this card."),
    ("audio open error", "ALSA could not open the audio device."),
    ("host is down", "The audio device stopped responding."),
]


def humanize(result: CommandResult) -> str:
    """One readable paragraph explaining what went wrong (or 'OK')."""
    if result.ok:
        return "OK"
    prog = result.args[0] if result.args else "command"
    if result.missing:
        pkg = PACKAGE_HINTS.get(prog)
        hint = f" Install it with: sudo apt install {pkg}" if pkg else ""
        return f"The program '{prog}' is not installed.{hint}"
    if result.timed_out:
        return (f"'{prog}' did not answer in time. The audio service may be hung; "
                f"restarting PipeWire usually helps.")
    if result.error:
        return result.error
    raw = (result.stderr or result.stdout).strip()
    low = raw.lower()
    for needle, text in _PATTERNS:
        if needle in low:
            return f"{text}\n(Details: {raw.splitlines()[0] if raw else ''})"
    return f"'{prog}' failed (exit code {result.returncode}): {raw or 'no details'}"
