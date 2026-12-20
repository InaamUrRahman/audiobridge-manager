import math
import struct
import tempfile
import time
import unittest
from pathlib import Path

import helpers  # noqa: F401  (sets sys.path)

from audiobridge.core import runner as runner_mod
from audiobridge.core.errors import humanize
from audiobridge.core.levels import SILENCE_DB, analyze_wav, db_to_meter, s16_levels
from audiobridge.core.models import SOURCE, Snapshot
from audiobridge.core.monitor import ConnectionMonitor
from audiobridge.core.pulse import parse_devices_json
from audiobridge.core.runner import CommandResult, CommandRunner
from audiobridge.core.status_file import build_status, read_status, write_status
from audiobridge.core.tone import write_test_tone
from audiobridge.core.validation import (ValidationError, validate_alsa_pcm,
                                         validate_control_name, validate_device_name,
                                         validate_duration, validate_percent)


class ValidationTests(unittest.TestCase):
    def test_device_names(self):
        for ok in ("alsa_input.pci-0000_00_1f.3.analog-stereo",
                   "bluez_input.AA:BB:CC:DD:EE:FF.0",
                   "alsa_input.usb-Actions_BOYAMIC_SERIAL0001-01.analog-stereo"):
            self.assertEqual(validate_device_name(ok), ok)
        for bad in ("", "-d", "--help", "a b", "x;y", "x|y", "$(id)", "a\nb", "x" * 300, None):
            with self.assertRaises(ValidationError):
                validate_device_name(bad)

    def test_controls_and_numbers(self):
        self.assertEqual(validate_control_name("Capture Source"), "Capture Source")
        for bad in ("-x", "name='x'", "a,b", "a;b"):
            with self.assertRaises(ValidationError):
                validate_control_name(bad)
        self.assertEqual(validate_percent("55.4"), 55)
        for bad in (-1, 101, "x"):
            with self.assertRaises(ValidationError):
                validate_percent(bad)
        self.assertEqual(validate_alsa_pcm("hw:0,0"), "hw:0,0")
        with self.assertRaises(ValidationError):
            validate_alsa_pcm("hw:0,0;ls")
        with self.assertRaises(ValidationError):
            validate_duration(0)


class RunnerTests(unittest.TestCase):
    def test_refuses_programs_not_allow_listed(self):
        r = CommandRunner()
        res = r.run(["bash", "-c", "echo hi"])
        self.assertFalse(res.ok)
        self.assertIn("not allowed", res.error)
        res = r.run(["sudo", "amixer"])
        self.assertFalse(res.ok)

    def test_missing_program_is_reported(self):
        r = CommandRunner()
        r._which_cache["wpctl"] = None
        res = r.run(["wpctl", "status"])
        self.assertTrue(res.missing)
        self.assertIn("not installed", humanize(res))
        self.assertIn("wireplumber", humanize(res))

    def test_real_command_and_timeout(self):
        r = CommandRunner()
        res = r.run(["ls", "/"], timeout=5)
        self.assertTrue(res.ok)
        self.assertIn("usr", res.stdout)
        if r.which("pactl"):
            # 'pactl subscribe' never exits on its own (read-only event stream):
            # the runner must kill it at the timeout and report that.
            start = time.monotonic()
            res = r.run(["pactl", "subscribe"], timeout=0.5)
            self.assertTrue(res.timed_out)
            self.assertLess(time.monotonic() - start, 3)

    def test_mutating_history_listener(self):
        seen = []
        r = CommandRunner(executor=lambda args, timeout: CommandResult(args, 0))
        r.history_listeners.append(seen.append)
        r.run(["pactl", "set-sink-mute", "x", "1"], mutating=True)
        r.run(["pactl", "info"])
        self.assertEqual(len(seen), 1)
        self.assertEqual(len(r.history), 1)

    def test_no_shell_true_anywhere(self):
        import ast
        root = Path(runner_mod.__file__).resolve().parents[2]
        files = list((root / "audiobridge").rglob("*.py")) + list((root / "obs").glob("*.py"))
        for f in files:
            for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                if isinstance(node, ast.keyword) and node.arg == "shell":
                    self.assertFalse(getattr(node.value, "value", True), f"shell=True in {f}")


class ErrorTests(unittest.TestCase):
    def test_patterns(self):
        res = CommandResult(["pactl", "info"], 1, "", "Connection failure: Connection refused")
        self.assertIn("sound server", humanize(res).lower())
        res = CommandResult(["amixer", "sset"], 1, "", "amixer: Unable to find simple control 'Capture Source',0")
        self.assertIn("cset", humanize(res))
        res = CommandResult(["arecord"], 1, "", "arecord: main:831: audio open error: Device or resource busy")
        self.assertIn("busy", humanize(res).lower())
        self.assertEqual(humanize(CommandResult(["ls"], 0)), "OK")


class LevelTests(unittest.TestCase):
    def test_silence_and_full_scale(self):
        self.assertEqual(s16_levels(b"\x00\x00" * 100)[0], SILENCE_DB)
        peak, _ = s16_levels(struct.pack("<h", -32768) * 10)
        self.assertAlmostEqual(peak, 0.0, places=3)
        self.assertEqual(s16_levels(b""), (SILENCE_DB, SILENCE_DB))

    def test_sine_rms(self):
        amp = 16384
        data = b"".join(struct.pack("<h", int(amp * math.sin(2 * math.pi * i / 48)))
                        for i in range(4800))
        peak, rms = s16_levels(data)
        self.assertAlmostEqual(peak, -6.02, delta=0.1)
        self.assertAlmostEqual(rms, -9.03, delta=0.2)

    def test_meter_mapping(self):
        self.assertEqual(db_to_meter(-100), 0.0)
        self.assertEqual(db_to_meter(0), 1.0)
        self.assertAlmostEqual(db_to_meter(-30), 0.5)

    def test_tone_file_analysis(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_test_tone(Path(d) / "t.wav", seconds=0.5, level_dbfs=-24)
            a = analyze_wav(str(p))
            self.assertAlmostEqual(a.seconds, 0.5, delta=0.01)
            self.assertAlmostEqual(a.peak_db, -24, delta=0.2)
            self.assertFalse(a.clipped)
            self.assertIn("signal detected", a.verdict())


class StatusFileTests(unittest.TestCase):
    def test_roundtrip_and_staleness(self):
        from helpers import fixture
        m = ConnectionMonitor()
        sources = parse_devices_json(fixture("pactl_sources.json"), SOURCE)
        m.update(Snapshot(sources=sources, default_source=sources[1].name), {sources[1].name: -20}, now=time.time())
        data = build_status(m, sources[1].name)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "status.json"
            write_status(data, path)
            back = read_status(path)
            self.assertEqual(back["default_source"], sources[1].name)
            self.assertEqual(back["sources"][sources[1].name]["status"], "ACTIVE")
            data["updated"] = time.time() - 60
            write_status(data, path)
            self.assertIsNone(read_status(path, max_age=8))


if __name__ == "__main__":
    unittest.main()
