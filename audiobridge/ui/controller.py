"""Application controller: polling thread, level probes, recorder, notifications.

All slow work (pactl / amixer) runs in a background QThread so the window
never freezes. Level meters use long-running ``parec`` processes driven by
QProcess (asynchronous, no threads needed).
"""

from __future__ import annotations

import logging
import shutil
import time
from collections import deque
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, QProcess, Qt, QThread, QTimer, Signal, Slot

from .. import APP_NAME
from ..core.alsa import AlsaBackend
from ..core.config import Settings, recordings_dir
from ..core.levels import SILENCE_DB, s16_levels
from ..core.models import Snapshot
from ..core.monitor import ConnectionMonitor
from ..core.pulse import PulseBackend
from ..core.runner import default_runner
from ..core.status_file import build_status, write_status
from ..core.validation import ValidationError, validate_device_name, validate_duration

log = logging.getLogger("audiobridge.controller")


# ---------------------------------------------------------------------------
class PollWorker(QObject):
    """Runs in its own thread; polls pactl + amixer."""
    polled = Signal(object, object)      # Snapshot, {card: AlsaState}

    def __init__(self, interval: float):
        super().__init__()
        self.pulse = PulseBackend(default_runner)
        self.alsa = AlsaBackend(default_runner)
        self.interval = interval
        self._timer: Optional[QTimer] = None
        self._busy = False

    @Slot()
    def start(self):
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.poll)
        self._timer.start(int(self.interval * 1000))
        self.poll()

    @Slot(float)
    def set_interval(self, seconds: float):
        self.interval = seconds
        if self._timer:
            self._timer.setInterval(int(seconds * 1000))

    @Slot()
    def poll(self):
        if self._busy:
            return
        self._busy = True
        try:
            snap = self.pulse.snapshot()
            alsa_states = {}
            if self.alsa.amixer_available:
                for card in self.alsa.cards():
                    alsa_states[card.index] = self.alsa.state(card.index)
            self.polled.emit(snap, alsa_states)
        except Exception:
            log.exception("poll failed")
        finally:
            self._busy = False

    @Slot()
    def stop(self):
        if self._timer:
            self._timer.stop()
        # Hand the worker (and its timer) back to the GUI thread so it can be
        # destroyed there after this thread ends.
        from PySide6.QtCore import QCoreApplication
        self.moveToThread(QCoreApplication.instance().thread())


# ---------------------------------------------------------------------------
class LevelProbe(QObject):
    """One ``parec`` process measuring the peak level of a PipeWire source."""

    def __init__(self, source: str, parent=None):
        super().__init__(parent)
        self.source = validate_device_name(source)
        self.peak_db = SILENCE_DB
        self.window = deque(maxlen=20)     # last ~1 s of chunk peaks
        self.last_data = 0.0
        self.failed = False
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.SeparateChannels)
        self.proc.readyReadStandardOutput.connect(self._read)
        self.proc.finished.connect(self._finished)
        self._buf = b""

    def start(self):
        parec = shutil.which("parec")
        if not parec:
            self.failed = True
            return
        self.proc.start(parec, [
            "--raw", "--format=s16le", "--rate=16000", "--channels=1",
            "--latency-msec=50", f"--device={self.source}",
            "--client-name=AudioBridge Manager", "--stream-name=Level meter",
            "--property=node.dont-reconnect=true",
            "--property=application.id=audiobridge-manager",
        ])

    def _read(self):
        data = bytes(self.proc.readAllStandardOutput())
        if not data:
            return
        self._buf += data
        chunk = 1600  # 50 ms @ 16 kHz mono s16
        while len(self._buf) >= chunk:
            block, self._buf = self._buf[:chunk], self._buf[chunk:]
            peak, _rms = s16_levels(block)
            self.window.append(peak)
            self.peak_db = peak
        self.last_data = time.monotonic()

    def _finished(self, *_):
        self.failed = True

    @property
    def alive(self) -> bool:
        return self.proc.state() != QProcess.NotRunning and not self.failed

    @property
    def stale(self) -> bool:
        return self.last_data and time.monotonic() - self.last_data > 1.5

    def current(self) -> float:
        return self.peak_db if not self.stale else SILENCE_DB

    def recent_max(self) -> float:
        return max(self.window) if self.window else SILENCE_DB

    def stop(self):
        if self.proc.state() != QProcess.NotRunning:
            self.proc.terminate()
            if not self.proc.waitForFinished(500):
                self.proc.kill()
                self.proc.waitForFinished(500)


class ProbeManager(QObject):
    """Keeps one LevelProbe per wanted source; restarts dead probes."""
    levels = Signal(dict)       # {source: current peak dB} at ~15 Hz

    MAX_PROBES = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.probes: dict = {}
        self._wanted: set = set()
        self._retry_at: dict = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(66)

    def set_wanted(self, sources):
        wanted = set(list(sources)[: self.MAX_PROBES])
        self._wanted = wanted
        for name in list(self.probes):
            if name not in wanted:
                self.probes.pop(name).stop()
        now = time.monotonic()
        for name in wanted:
            probe = self.probes.get(name)
            if probe and not probe.alive:
                probe.stop()
                self.probes.pop(name)
                probe = None
            if probe is None and now >= self._retry_at.get(name, 0):
                try:
                    p = LevelProbe(name, self)
                except ValidationError:
                    continue
                p.start()
                self.probes[name] = p
                self._retry_at[name] = now + 3.0

    def recent_levels(self) -> dict:
        """Peak over the last second for each probed source (for NO SIGNAL)."""
        return {n: p.recent_max() for n, p in self.probes.items() if p.alive and p.window}

    def _tick(self):
        if self.probes:
            self.levels.emit({n: p.current() for n, p in self.probes.items() if p.alive})

    def stop_all(self):
        for p in self.probes.values():
            p.stop()
        self.probes.clear()


# ---------------------------------------------------------------------------
class Recorder(QObject):
    """Test recording with pw-record (parecord fallback), and playback."""
    state_changed = Signal(str)          # idle | recording | playing
    finished = Signal(str, str)          # path, error

    def __init__(self, parent=None):
        super().__init__(parent)
        self.proc: Optional[QProcess] = None
        self.state = "idle"
        self.path: Optional[Path] = None
        self._stop_timer = QTimer(self)
        self._stop_timer.setSingleShot(True)
        self._stop_timer.timeout.connect(self._stop_recording)

    def record(self, source: str, seconds: int) -> str:
        if self.state != "idle":
            return "Busy"
        try:
            validate_device_name(source)
            seconds = validate_duration(seconds, 30)
        except ValidationError as exc:
            return str(exc)
        out = recordings_dir()
        out.mkdir(parents=True, exist_ok=True)
        self.path = out / f"test-{time.strftime('%Y%m%d-%H%M%S')}.wav"
        if shutil.which("pw-record"):
            prog, args = shutil.which("pw-record"), [
                f"--target={source}", "--rate=48000", "--channels=2", "--format=s16",
                "-P", "media.name=AudioBridge test recording", str(self.path)]
        elif shutil.which("parecord"):
            prog, args = shutil.which("parecord"), [
                f"--device={source}", "--file-format=wav", "--format=s16le",
                "--rate=48000", "--channels=2", str(self.path)]
        else:
            return "Neither pw-record nor parecord is installed."
        self._start(prog, args, "recording")
        self._stop_timer.start(seconds * 1000)
        log.info("test recording %ss from %s -> %s", seconds, source, self.path)
        return ""

    def play(self, path: Path, sink: str = "") -> str:
        if self.state != "idle":
            return "Busy"
        if not Path(path).is_file():
            return "No recording to play yet."
        if shutil.which("pw-play"):
            args = ([f"--target={validate_device_name(sink)}"] if sink else []) + [str(path)]
            prog = shutil.which("pw-play")
        elif shutil.which("paplay"):
            args = ([f"--device={validate_device_name(sink)}"] if sink else []) + [str(path)]
            prog = shutil.which("paplay")
        elif shutil.which("aplay"):
            prog, args = shutil.which("aplay"), ["-q", str(path)]
        else:
            return "No playback program (pw-play/paplay/aplay) found."
        self.path = Path(path)
        self._start(prog, args, "playing")
        return ""

    def _start(self, prog, args, state):
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.finished.connect(self._done)
        self.proc.start(prog, args)
        self.state = state
        self.state_changed.emit(state)

    def _stop_recording(self):
        if self.proc and self.proc.state() != QProcess.NotRunning:
            # SIGTERM lets pw-record/parecord finalise the WAV header
            # (verified: header is rewritten with the correct length).
            self.proc.terminate()
            if not self.proc.waitForFinished(2000):
                self.proc.kill()

    def stop(self):
        self._stop_timer.stop()
        if self.state == "recording":
            self._stop_recording()
        elif self.proc and self.proc.state() != QProcess.NotRunning:
            self.proc.terminate()

    def _done(self, code, _status):
        output = bytes(self.proc.readAll()).decode(errors="replace").strip() if self.proc else ""
        was = self.state
        self.state = "idle"
        self.state_changed.emit("idle")
        err = ""
        if was == "recording" and (not self.path or not self.path.exists()
                                   or self.path.stat().st_size <= 44):
            err = output or "Recording failed - no audio data was written."
        elif was == "playing" and code not in (0, 15, -15) and output:
            err = output
        self.finished.emit(str(self.path) if self.path else "", err)


# ---------------------------------------------------------------------------
class AppController(QObject):
    snapshot_changed = Signal(object)        # Snapshot
    alsa_changed = Signal(object)            # {card: AlsaState}
    monitor_updated = Signal(object)         # ConnectionMonitor
    events = Signal(list)                    # [MonitorEvent]
    levels = Signal(dict)
    request_poll = Signal()
    interval_changed = Signal(float)
    stop_worker = Signal()

    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.pulse = PulseBackend(default_runner)
        self.alsa = AlsaBackend(default_runner)
        self.runner = default_runner
        self.snapshot = Snapshot()
        self.alsa_states: dict = {}
        self.event_log: list = []
        self.monitor = ConnectionMonitor(settings.signal_threshold_db, settings.no_signal_after,
                                         settings.include_monitor_sources)
        self.probes = ProbeManager(self)
        self.probes.levels.connect(self.levels)
        self.recorder = Recorder(self)
        self.page_probes: dict = {}   # key -> source (e.g. "output" -> sink monitor)

        self.thread = QThread()
        self.worker = PollWorker(settings.refresh_seconds)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.start)
        self.worker.polled.connect(self._on_polled)
        self.request_poll.connect(self.worker.poll)
        self.interval_changed.connect(self.worker.set_interval)
        self.stop_worker.connect(self.worker.stop, Qt.BlockingQueuedConnection)

    def start(self):
        self.thread.start()

    def shutdown(self):
        self.probes.stop_all()
        self.recorder.stop()
        if self.thread.isRunning():
            self.stop_worker.emit()
        self.thread.quit()
        self.thread.wait(3000)

    def refresh_now(self):
        self.request_poll.emit()

    def apply_settings(self):
        m = self.monitor
        m.signal_threshold_db = self.settings.signal_threshold_db
        m.no_signal_after = self.settings.no_signal_after
        m.include_monitors = self.settings.include_monitor_sources
        self.interval_changed.emit(self.settings.refresh_seconds)
        self._update_probes()

    def want_probe(self, source: str, on: bool = True, key: str = "input"):
        """Ask for a level meter on ``source`` (one per key, e.g. the source
        selected on the Input page and the sink monitor on the Output page)."""
        new = source if (on and source) else None
        if self.page_probes.get(key) == new:
            return
        if new:
            self.page_probes[key] = new
        else:
            self.page_probes.pop(key, None)
        self._update_probes()

    def _update_probes(self):
        wanted = set()
        snap = self.snapshot
        present = {d.name for d in snap.sources}
        if self.settings.signal_probe and snap.ok:
            wanted |= {d.name for d in snap.inputs(self.settings.include_monitor_sources)}
        elif snap.default_source:
            wanted.add(snap.default_source)
        wanted |= set(self.page_probes.values())
        self.probes.set_wanted([w for w in wanted if w in present])

    @Slot(object, object)
    def _on_polled(self, snap: Snapshot, alsa_states: dict):
        self.snapshot = snap
        self.alsa_states = alsa_states
        self._update_probes()
        levels = self.probes.recent_levels() if (self.settings.signal_probe or snap.default_source) else {}
        evs = self.monitor.update(snap, levels)
        if evs:
            self.event_log.extend(evs)
            del self.event_log[:-500]
            for ev in evs:
                log.info("monitor event: %s", ev.message())
            if self.settings.notifications:
                for ev in evs:
                    if ev.kind in ("disconnected", "reconnected", "unplugged", "plugged"):
                        self.notify(ev.message())
            self.events.emit(evs)
        if self.settings.write_obs_status:
            try:
                write_status(build_status(self.monitor, snap.default_source))
            except OSError:
                log.exception("could not write OBS status file")
        self.snapshot_changed.emit(snap)
        self.alsa_changed.emit(alsa_states)
        self.monitor_updated.emit(self.monitor)

    def notify(self, body: str, title: str = APP_NAME):
        prog = shutil.which("notify-send")
        if prog:
            QProcess.startDetached(prog, ["-a", APP_NAME, "-i", "audio-input-microphone",
                                          title, body])
