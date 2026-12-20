"""Read-only audio diagnostics with plain-language findings.

Every check only *reads* system state, except ``test_recording`` which
records a short WAV file into the app's own state directory.
"""

from __future__ import annotations

import os
import stat
import time
from dataclasses import dataclass, field
from pathlib import Path

from .alsa import AlsaBackend
from .config import recordings_dir
from .errors import humanize
from .levels import analyze_wav
from .pulse import PulseBackend
from .runner import CommandRunner, default_runner

OK, WARN, ERROR, INFO = "ok", "warn", "error", "info"
_ICON = {OK: "[ OK ]", WARN: "[WARN]", ERROR: "[FAIL]", INFO: "[INFO]"}


@dataclass
class DiagnosticReport:
    title: str
    findings: list = field(default_factory=list)   # (level, text)
    raw: list = field(default_factory=list)        # (command line, output)

    def add(self, level: str, text: str) -> None:
        self.findings.append((level, text))

    def add_raw(self, label: str, output: str) -> None:
        self.raw.append((label, output.rstrip()))

    @property
    def worst(self) -> str:
        levels = [lvl for lvl, _ in self.findings]
        for lvl in (ERROR, WARN, OK):
            if lvl in levels:
                return lvl
        return INFO

    def as_text(self) -> str:
        out = [f"=== {self.title} ===  ({time.strftime('%Y-%m-%d %H:%M:%S')})", ""]
        out += [f"{_ICON[lvl]} {text}" for lvl, text in self.findings]
        for label, output in self.raw:
            out += ["", f"--- $ {label}", output or "(no output)"]
        return "\n".join(out) + "\n"


class Diagnostics:
    def __init__(self, runner: CommandRunner = default_runner):
        self.runner = runner
        self.pulse = PulseBackend(runner)
        self.alsa = AlsaBackend(runner)

    def _run(self, report: DiagnosticReport, args, timeout=5.0, show=True):
        res = self.runner.run(args, timeout=timeout)
        if show:
            report.add_raw(res.command_line, res.stdout if res.ok else
                           (res.stdout + "\n" + res.stderr).strip() or res.summary())
        return res

    # ------------------------------------------------------------------
    def detect_hardware(self) -> DiagnosticReport:
        r = DiagnosticReport("Detect audio hardware")
        cards = self.alsa.cards()
        if cards:
            for c in cards:
                r.add(OK, f"Sound card {c.index}: {c.name} (driver {c.driver}, id {c.id})")
        else:
            r.add(ERROR, "No ALSA sound cards found in /proc/asound/cards. The kernel did "
                         "not detect any audio hardware (driver missing or device disabled in BIOS).")
        try:
            with open("/proc/asound/cards", encoding="utf-8") as fh:
                r.add_raw("cat /proc/asound/cards", fh.read())
        except OSError as exc:
            r.add_raw("cat /proc/asound/cards", str(exc))
        if self.runner.available("lspci"):
            res = self.runner.run(["lspci", "-nn"], timeout=5)
            lines = [l for l in res.stdout.splitlines()
                     if "audio" in l.lower() or "multimedia" in l.lower()]
            r.add_raw("lspci -nn | grep -i audio", "\n".join(lines) or "(none)")
        if self.runner.available("lsusb"):
            res = self.runner.run(["lsusb"], timeout=5)
            lines = [l for l in res.stdout.splitlines()
                     if any(w in l.lower() for w in ("audio", "sound", "mic", "headset", "webcam"))]
            if lines:
                r.add(INFO, f"{len(lines)} USB device(s) that look audio-related.")
            r.add_raw("lsusb | grep -iE 'audio|sound|mic|headset'", "\n".join(lines) or "(none)")
        return r

    # ------------------------------------------------------------------
    def inspect_alsa(self) -> DiagnosticReport:
        r = DiagnosticReport("Inspect ALSA cards and controls")
        cards = self.alsa.cards()
        if not cards:
            r.add(ERROR, "No ALSA cards to inspect.")
            return r
        if not self.alsa.amixer_available:
            r.add(ERROR, humanize(self.runner.run(["amixer"])))
            return r
        self._run(r, ["aplay", "-l"])
        for card in cards:
            controls = self.alsa.simple_controls(card.index)
            r.add(INFO, f"Card {card.index} ({card.name}) has {len(controls)} simple mixer controls: "
                        + ", ".join(c.name for c in controls))
            for sel in self.alsa.enum_selectors(card.index):
                r.add(OK, f"Card {card.index}: enumerated control '{sel.name}' = "
                          f"'{sel.current}' (options: {', '.join(sel.items)}). "
                          f"Change it with 'amixer cset', not 'sset'.")
            for jack in self.alsa.jacks(card.index):
                if jack.phantom:
                    continue
                state = "plugged in" if jack.plugged else "empty"
                r.add(INFO, f"Card {card.index}: jack '{jack.name}' reports: {state}")
            self._run(r, ["amixer", "-c", str(card.index), "scontents"])
        return r

    # ------------------------------------------------------------------
    def inspect_capture(self) -> DiagnosticReport:
        r = DiagnosticReport("Inspect capture devices")
        pcms = self.alsa.capture_pcms()
        self._run(r, ["arecord", "-l"])
        if not pcms:
            r.add(ERROR, "ALSA reports no capture (recording) hardware.")
        for p in pcms:
            r.add(OK, f"Capture hardware {p.hw}: {p.name} on card '{p.card_id}'")
        for card in self.alsa.cards():
            for c in self.alsa.capture_controls(card.index):
                parts = []
                if c.has_volume and c.raw_value is not None and c.limits:
                    parts.append(f"level {c.raw_value}/{c.limits[1]}")
                    if c.db:
                        parts.append(f"{list(c.db.values())[0]:+.1f} dB")
                if c.switch_on is not None:
                    parts.append("capture ON" if c.switch_on else "capture off")
                r.add(INFO, f"Card {card.index} control '{c.name}': {', '.join(parts) or '-'}")
                if c.name.lower() == "capture" and c.switch_on is False:
                    r.add(WARN, "The main 'Capture' switch is OFF - nothing can be recorded "
                                "until it is enabled (Input Manager → hardware controls).")
            for sel in self.alsa.enum_selectors(card.index):
                r.add(OK, f"Selected capture source on card {card.index}: '{sel.current}'")
        return r

    # ------------------------------------------------------------------
    def inspect_pipewire(self) -> DiagnosticReport:
        r = DiagnosticReport("Inspect PipeWire sources and sinks")
        if not self.runner.available("wpctl"):
            r.add(WARN, humanize(self.runner.run(["wpctl"])))
        else:
            res = self._run(r, ["wpctl", "status"])
            if not res.ok:
                r.add(ERROR, humanize(res))
            else:
                r.add(OK, "WirePlumber answered (wpctl status).")
        snap = self.pulse.snapshot()
        if snap.ok:
            r.add(OK, f"{len(snap.sinks)} playback device(s), "
                      f"{len(snap.inputs())} input device(s), "
                      f"{len(snap.sources) - len(snap.inputs())} monitor source(s).")
        if self.runner.available("pw-cli"):
            self._run(r, ["pw-cli", "info", "0"], timeout=5)
        return r

    # ------------------------------------------------------------------
    def inspect_pactl(self) -> DiagnosticReport:
        r = DiagnosticReport("Inspect PulseAudio-compatible sources (pactl)")
        snap = self.pulse.snapshot()
        if not snap.ok:
            r.add(ERROR, snap.error)
            return r
        r.add(OK, f"Sound server: {snap.server_name}")
        r.add(INFO, f"Default output: {snap.default_sink or '(none)'}")
        r.add(INFO, f"Default input:  {snap.default_source or '(none)'}")
        for s in snap.sources:
            kind = "monitor" if s.is_monitor else "input"
            flags = []
            if s.is_default:
                flags.append("DEFAULT")
            if s.mute:
                flags.append("MUTED")
            if not s.available:
                flags.append("UNPLUGGED")
            r.add(WARN if (s.mute and not s.is_monitor) else OK,
                  f"{kind}: {s.name}  [{s.state}] vol {s.volume_percent}% "
                  f"{' '.join(flags)}  port={s.active_port or '-'}")
            if s.mute and not s.is_monitor:
                r.add(WARN, f"'{s.description}' is muted - applications will receive silence.")
        if not snap.inputs():
            r.add(ERROR, "No input sources besides monitors. PipeWire sees no microphone.")
        self._run(r, ["pactl", "list", "short", "sources"])
        self._run(r, ["pactl", "list", "short", "sinks"])
        return r

    # ------------------------------------------------------------------
    def check_services(self) -> DiagnosticReport:
        r = DiagnosticReport("Check PipeWire and WirePlumber services")
        if not self.runner.available("systemctl"):
            r.add(WARN, "systemctl not available - cannot check user services.")
            return r
        for svc in ("pipewire", "pipewire-pulse", "wireplumber"):
            res = self.runner.run(["systemctl", "--user", "is-active", f"{svc}.service"], timeout=5)
            state = res.stdout.strip() or res.summary()
            if state == "active":
                r.add(OK, f"{svc} is running.")
            else:
                r.add(ERROR, f"{svc} is {state}. Restart with: systemctl --user restart {svc}")
        res = self.runner.run(["systemctl", "--user", "is-active", "pulseaudio.service"], timeout=5)
        if res.stdout.strip() == "active":
            r.add(WARN, "The legacy PulseAudio daemon is also running and may conflict with "
                        "pipewire-pulse.")
        self._run(r, ["systemctl", "--user", "--no-pager", "status", "pipewire.service",
                      "pipewire-pulse.service", "wireplumber.service"], timeout=6)
        return r

    # ------------------------------------------------------------------
    def check_permissions(self) -> DiagnosticReport:
        r = DiagnosticReport("Check microphone permissions")
        snd = Path("/dev/snd")
        if not snd.exists():
            r.add(ERROR, "/dev/snd does not exist - no sound devices are available to users.")
        else:
            nodes = sorted(p for p in snd.iterdir() if p.name.startswith(("pcmC", "controlC")))
            capture_nodes = [p for p in nodes if p.name.endswith("c")]
            unreadable = [p.name for p in capture_nodes if not os.access(p, os.R_OK | os.W_OK)]
            if capture_nodes and not unreadable:
                r.add(OK, f"Your user can open all {len(capture_nodes)} capture device node(s) "
                          "in /dev/snd.")
            elif unreadable:
                r.add(WARN, "Your user cannot open: " + ", ".join(unreadable) + ". Usually "
                            "this is granted automatically to the active desktop session; "
                            "being in the 'audio' group is NOT recommended with PipeWire.")
            listing = []
            for p in nodes:
                st = p.stat()
                listing.append(f"{stat.filemode(st.st_mode)} {p.name}")
            r.add_raw("ls -l /dev/snd", "\n".join(listing))
        self._run(r, ["id"])
        if self.runner.available("getfacl"):
            self._run(r, ["getfacl", "-p", "/dev/snd/controlC0"])
        # Flatpak OBS microphone access
        if self.runner.available("flatpak"):
            res = self.runner.run(["flatpak", "info", "--show-permissions",
                                   "com.obsproject.Studio"], timeout=8)
            if res.ok:
                perms = res.stdout
                if "pulseaudio" in perms:
                    r.add(OK, "OBS (Flatpak) has the 'pulseaudio' socket permission, so it can "
                              "use microphones through PipeWire.")
                else:
                    r.add(WARN, "OBS (Flatpak) lacks the 'pulseaudio' socket permission - "
                                "it may not see microphones. Fix (asks first): flatpak override "
                                "--user --socket=pulseaudio com.obsproject.Studio")
                if "org.freedesktop.Flatpak=talk" in perms:
                    r.add(INFO, "OBS (Flatpak) may run host commands (flatpak-spawn --host); "
                                "the AudioBridge OBS script can use host pactl as a fallback.")
                r.add_raw("flatpak info --show-permissions com.obsproject.Studio", perms)
            else:
                r.add(INFO, "OBS Studio Flatpak is not installed (or flatpak failed).")
        snap = self.pulse.snapshot()
        if snap.ok and snap.inputs():
            r.add(OK, "Desktop applications can see input devices through PipeWire.")
        return r

    # ------------------------------------------------------------------
    def test_recording(self, seconds: int = 3) -> DiagnosticReport:
        r = DiagnosticReport("Test audio recording (default input)")
        if not self.runner.available("arecord"):
            r.add(ERROR, humanize(self.runner.run(["arecord"])))
            return r
        snap = self.pulse.snapshot()
        if snap.ok:
            r.add(INFO, f"Recording {seconds}s from the default input: {snap.default_source}")
        out_dir = recordings_dir()
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "diagnostic-test.wav"
        res = self._run(r, ["arecord", "-q", "-D", "default", "-d", str(seconds), "-f", "S16_LE",
                            "-r", "48000", "-c", "2", str(path)], timeout=seconds + 6)
        if not res.ok:
            r.add(ERROR, humanize(res))
            return r
        try:
            a = analyze_wav(str(path))
        except Exception as exc:  # corrupt/empty file
            r.add(ERROR, f"Could not read the recording: {exc}")
            return r
        level = ERROR if a.peak_db <= -90 else WARN if (a.peak_db < -50 or a.clipped) else OK
        r.add(level, f"Recorded {a.seconds:.1f}s, peak {a.peak_db:.1f} dBFS, "
                     f"RMS {a.rms_db:.1f} dBFS. {a.verdict()}")
        r.add(INFO, f"Saved to {path} (play it from the Input Manager page).")
        return r

    # ------------------------------------------------------------------
    CHECKS = (
        ("detect_hardware", "Detect audio hardware"),
        ("inspect_alsa", "Inspect ALSA cards"),
        ("inspect_capture", "Inspect capture devices"),
        ("inspect_pipewire", "Inspect PipeWire sources/sinks"),
        ("inspect_pactl", "Inspect pactl sources"),
        ("check_services", "Check PipeWire/WirePlumber services"),
        ("check_permissions", "Check microphone permissions"),
        ("test_recording", "Test audio recording"),
    )

    def run_check(self, key: str) -> DiagnosticReport:
        if key not in dict(self.CHECKS):
            raise ValueError(f"Unknown diagnostic: {key}")
        try:
            return getattr(self, key)()
        except Exception as exc:  # never crash the UI because of a diagnostic
            r = DiagnosticReport(dict(self.CHECKS)[key])
            r.add(ERROR, f"The check itself failed unexpectedly: {exc}")
            return r
