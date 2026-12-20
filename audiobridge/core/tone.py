"""Generate a quiet test tone for output testing (no external tools)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path


def write_test_tone(path: Path, freq: float = 440.0, seconds: float = 1.5,
                    level_dbfs: float = -24.0, rate: int = 48000) -> Path:
    """Stereo sine tone with 50 ms fades. -24 dBFS is deliberately quiet so a
    connected amplifier is not hit with a loud signal."""
    amp = 10 ** (level_dbfs / 20.0) * 32767
    total = int(seconds * rate)
    fade = int(0.05 * rate)
    frames = bytearray()
    for i in range(total):
        env = min(1.0, i / fade, (total - i) / fade)
        v = int(amp * env * math.sin(2 * math.pi * freq * i / rate))
        frames += struct.pack("<hh", v, v)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))
    return path
