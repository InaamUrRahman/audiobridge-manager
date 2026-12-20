import unittest

from helpers import fake_runner, fixture

from audiobridge.core.models import SINK, SOURCE
from audiobridge.core.pulse import (PulseBackend, parse_devices_json, parse_devices_text,
                                    parse_info_json, parse_info_text)
from audiobridge.core.validation import ValidationError

INPUT = "alsa_input.pci-0000_00_1f.3.analog-stereo"
MONITOR = "alsa_output.pci-0000_00_1f.3.analog-stereo.monitor"
SINK_NAME = "alsa_output.pci-0000_00_1f.3.analog-stereo"


class ParseJsonTests(unittest.TestCase):
    def setUp(self):
        self.sources = parse_devices_json(fixture("pactl_sources.json"), SOURCE)
        self.sinks = parse_devices_json(fixture("pactl_sinks.json"), SINK)

    def test_sources_found_and_monitor_detected(self):
        names = {d.name: d for d in self.sources}
        self.assertIn(INPUT, names)
        self.assertIn(MONITOR, names)
        self.assertTrue(names[MONITOR].is_monitor)
        self.assertFalse(names[INPUT].is_monitor)
        self.assertEqual(names[MONITOR].ports, [])  # sink ports are not copied to monitors

    def test_input_ports_and_type(self):
        mic = next(d for d in self.sources if d.name == INPUT)
        port_names = [p.name for p in mic.ports]
        self.assertEqual(set(port_names), {"analog-input-internal-mic", "analog-input-headphone-mic",
                                           "analog-input-headset-mic"})
        self.assertEqual(mic.active_port, "analog-input-internal-mic")
        self.assertEqual(mic.device_type, "Internal Mic")
        self.assertEqual(mic.card, 0)
        self.assertTrue(mic.available)       # "availability unknown" is not "unplugged"
        self.assertIn("Internal Microphone", mic.display_name)

    def test_sink(self):
        self.assertEqual(len(self.sinks), 1)
        sink = self.sinks[0]
        self.assertEqual(sink.name, SINK_NAME)
        self.assertTrue(0 <= sink.volume_percent <= 100)
        self.assertEqual({p.name for p in sink.ports},
                         {"analog-output-speaker", "analog-output-headphones"})

    def test_usb_mic_fixture(self):
        srcs = parse_devices_json(fixture("pactl_sources_usb_mic.json"), SOURCE)
        usb = [d for d in srcs if "usb" in d.name]
        self.assertEqual(len(usb), 1)
        self.assertEqual(usb[0].bus, "usb")
        self.assertEqual(usb[0].device_type, "USB audio")

    def test_unplugged_port_makes_device_unavailable(self):
        mic = next(d for d in self.sources if d.name == INPUT)
        for p in mic.ports:
            if p.name == mic.active_port:
                p.availability = "not available"
        self.assertFalse(mic.available)

    def test_empty_and_bad_json(self):
        self.assertEqual(parse_devices_json("[]", SOURCE), [])
        self.assertEqual(parse_devices_json("", SOURCE), [])
        with self.assertRaises(ValueError):
            parse_devices_json("{}", SOURCE)


class ParseTextTests(unittest.TestCase):
    def test_text_matches_json(self):
        txt = {d.name: d for d in parse_devices_text(fixture("pactl_sources.txt"), SOURCE)}
        self.assertIn(INPUT, txt)
        self.assertTrue(txt[MONITOR].is_monitor)
        mic = txt[INPUT]
        self.assertEqual(mic.active_port, "analog-input-internal-mic")
        self.assertEqual(len(mic.ports), 3)
        self.assertEqual(mic.card, 0)
        self.assertEqual(mic.device_type, "Internal Mic")

    def test_text_sinks(self):
        sinks = parse_devices_text(fixture("pactl_sinks.txt"), SINK)
        self.assertEqual([s.name for s in sinks], [SINK_NAME])
        self.assertEqual(len(sinks[0].ports), 2)

    def test_info(self):
        j = parse_info_json(fixture("pactl_info.json"))
        t = parse_info_text(fixture("pactl_info.txt"))
        self.assertEqual(j["default_source"], INPUT)
        self.assertEqual(j["default_sink"], t["default_sink"])
        self.assertIn("PipeWire", j["server_name"])


class BackendTests(unittest.TestCase):
    def runner(self):
        return fake_runner({
            ("pactl", "-f", "json", "info"): fixture("pactl_info.json"),
            ("pactl", "-f", "json", "list", "sinks"): fixture("pactl_sinks.json"),
            ("pactl", "-f", "json", "list", "sources"): fixture("pactl_sources.json"),
            ("pactl", "set-default-source"): "",
            ("pactl", "set-source-port"): "",
            ("pactl", "set-sink-volume"): "",
        })

    def test_snapshot_and_defaults(self):
        runner, _ex = self.runner()
        snap = PulseBackend(runner).snapshot()
        self.assertTrue(snap.ok, snap.error)
        self.assertEqual(snap.default_source, INPUT)
        self.assertTrue(snap.find(INPUT).is_default)
        self.assertEqual([d.name for d in snap.inputs()], [INPUT])
        self.assertEqual(len(snap.inputs(include_monitors=True)), 2)

    def test_server_down_is_an_error_not_a_crash(self):
        runner, _ = fake_runner({})
        snap = PulseBackend(runner).snapshot()
        self.assertFalse(snap.ok)
        self.assertEqual(snap.sources, [])

    def test_commands_are_argument_lists(self):
        runner, ex = self.runner()
        b = PulseBackend(runner)
        self.assertTrue(b.set_default(SOURCE, INPUT).ok)
        self.assertTrue(b.set_port(SOURCE, INPUT, "analog-input-headset-mic").ok)
        self.assertTrue(b.set_volume(SINK, SINK_NAME, 40).ok)
        self.assertIn(["pactl", "set-default-source", INPUT], ex.calls)
        self.assertIn(["pactl", "set-source-port", INPUT, "analog-input-headset-mic"], ex.calls)
        self.assertIn(["pactl", "set-sink-volume", SINK_NAME, "40%"], ex.calls)
        self.assertEqual(len(runner.history), 3)      # mutating commands are recorded

    def test_rejects_unsafe_values(self):
        runner, ex = self.runner()
        b = PulseBackend(runner)
        for bad in ("-h", "name; rm -rf ~", "", "a b", "$(id)"):
            with self.assertRaises(ValidationError):
                b.set_default(SOURCE, bad)
        with self.assertRaises(ValidationError):
            b.set_volume(SINK, SINK_NAME, 150)      # never over-amplify
        self.assertEqual(ex.calls, [])


if __name__ == "__main__":
    unittest.main()
