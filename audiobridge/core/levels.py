"""Audio level maths (no numpy needed)."""

from __future__ import annotations

import math
import wave
from array import array
from dataclasses import dataclass

SILENCE_DB = -100.0


def to_dbfs(linear: float) -> float:
    if linear <= 0:
        return SILENCE_DB
    return max(SILENCE_DB, 20.0 * math.log10(linear))


def s16_levels(data: bytes) -> tuple:
    """Return (peak_dbfs, rms_dbfs) for little-endian signed 16-bit PCM."""
    if len(data) < 2:
        return SILENCE_DB, SILENCE_DB
    if len(data) % 2:
        data = data[:-1]
    samples = array("h")
    samples.frombytes(data)
    import sys
    if sys.byteorder == "big":
        samples.byteswap()
    peak = 0
    total = 0
    for s in samples:
        a = -s if s < 0 else s
        if a > peak:
            peak = a
        total += s * s
    n = len(samples)
    peak_lin = min(1.0, peak / 32768.0)
    rms_lin = math.sqrt(total / n) / 32768.0 if n else 0.0
    return to_dbfs(peak_lin), to_dbfs(rms_lin)


def db_to_meter(db: float, floor: float = -60.0) -> float:
    """Map dBFS to a 0..1 meter position (floor dB -> 0, 0 dB -> 1)."""
    if db <= floor:
        return 0.0
    if db >= 0:
        return 1.0
    return (db - floor) / -floor


@dataclass
class WavAnalysis:
    path: str
    seconds: float
    channels: int
    rate: int
    peak_db: float
    rms_db: float
    clipped: bool

    def verdict(self) -> str:
        if self.seconds <= 0.05:
            return "Recording is empty - no audio data was captured."
        if self.peak_db <= -90:
            return ("Digital silence - the device delivered only zeros. The input is "
                    "probably muted, the wrong capture source is selected, or nothing "
                    "is plugged in.")
        if self.peak_db < -50:
            return ("Very low signal (only noise). Check the capture source, capture "
                    "volume and that the microphone/cable is connected.")
        if self.clipped:
            return ("Signal is clipping (too loud). Lower capture volume or boost. If a "
                    "line/amplifier output is connected, it may be far too hot for a mic input.")
        return "Audio signal detected - the recording path works."


def analyze_wav(path: str) -> WavAnalysis:
    with wave.open(path, "rb") as wf:
        channels, width, rate, frames = (wf.getnchannels(), wf.getsampwidth(),
                                         wf.getframerate(), wf.getnframes())
        data = wf.readframes(frames)
    seconds = frames / float(rate) if rate else 0.0
    if width == 2:
        peak, rms = s16_levels(data)
    elif width == 4:
        samples = array("i")
        samples.frombytes(data[: len(data) - len(data) % 4])
        mx = max((abs(s) for s in samples), default=0) / 2147483648.0
        rms_l = math.sqrt(sum(float(s) * s for s in samples) / len(samples)) / 2147483648.0 \
            if len(samples) else 0.0
        peak, rms = to_dbfs(mx), to_dbfs(rms_l)
    else:  # 8-bit unsigned
        vals = [abs(b - 128) for b in data]
        peak = to_dbfs(max(vals, default=0) / 128.0)
        rms = to_dbfs(math.sqrt(sum(v * v for v in vals) / len(vals)) / 128.0 if vals else 0)
    return WavAnalysis(path, seconds, channels, rate, peak, rms, clipped=peak > -0.1)
