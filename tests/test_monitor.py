import unittest

from helpers import fixture

from audiobridge.core.models import (ACTIVE, CONNECTED, DISCONNECTED, NO_SIGNAL, SOURCE,
                                     UNKNOWN, Snapshot)
from audiobridge.core.monitor import ConnectionMonitor
from audiobridge.core.pulse import parse_devices_json

INPUT = "alsa_input.pci-0000_00_1f.3.analog-stereo"


def snap(with_input=True, unplugged=False, muted=False):
    sources = parse_devices_json(fixture("pactl_sources.json"), SOURCE)
    if not with_input:
        sources = [s for s in sources if s.name != INPUT]
    for s in sources:
        if s.name == INPUT:
            s.mute = muted
            if unplugged:
                for p in s.ports:
                    if p.name == s.active_port:
                        p.availability = "not available"
    return Snapshot(sources=sources, default_source=INPUT, timestamp=1)


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.m = ConnectionMonitor(signal_threshold_db=-55, no_signal_after=3)

    def test_first_update_has_no_events_and_ignores_monitors(self):
        self.assertEqual(self.m.update(snap(), now=0), [])
        self.assertEqual([s.name for s in self.m.statuses()], [INPUT])
        self.assertEqual(self.m.get(INPUT).status, CONNECTED)   # no level measured

    def test_disconnect_and_reconnect(self):
        self.m.update(snap(), now=0)
        ev = self.m.update(snap(with_input=False), now=2)
        self.assertEqual([e.kind for e in ev], ["disconnected"])
        self.assertEqual(self.m.get(INPUT).status, DISCONNECTED)
        ev = self.m.update(snap(with_input=False), now=4)
        self.assertEqual(ev, [])                                 # no duplicate events
        ev = self.m.update(snap(), now=6)
        self.assertEqual([e.kind for e in ev], ["reconnected"])
        self.assertNotEqual(self.m.get(INPUT).status, DISCONNECTED)

    def test_jack_unplug_is_distinct_from_removal(self):
        self.m.update(snap(), now=0)
        ev = self.m.update(snap(unplugged=True), now=2)
        self.assertEqual([e.kind for e in ev], ["unplugged"])
        st = self.m.get(INPUT)
        self.assertTrue(st.present)
        self.assertEqual(st.status, DISCONNECTED)
        ev = self.m.update(snap(), now=4)
        self.assertEqual([e.kind for e in ev], ["plugged"])

    def test_signal_active_then_no_signal(self):
        self.m.update(snap(), {INPUT: -100}, now=0)
        self.assertEqual(self.m.get(INPUT).status, CONNECTED)    # still measuring
        self.m.update(snap(), {INPUT: -20}, now=1)
        self.assertEqual(self.m.get(INPUT).status, ACTIVE)
        self.m.update(snap(), {INPUT: -90}, now=2)
        self.assertEqual(self.m.get(INPUT).status, ACTIVE)       # hold, no flicker
        self.m.update(snap(), {INPUT: -90}, now=5)
        self.assertEqual(self.m.get(INPUT).status, NO_SIGNAL)

    def test_silent_from_start_becomes_no_signal(self):
        self.m.update(snap(), {INPUT: -100}, now=0)
        self.m.update(snap(), {INPUT: -100}, now=4)
        st = self.m.get(INPUT)
        self.assertEqual(st.status, NO_SIGNAL)
        self.assertIn("no audio", st.note)

    def test_muted_note(self):
        self.m.update(snap(muted=True), {INPUT: -100}, now=0)
        self.m.update(snap(muted=True), {INPUT: -100}, now=5)
        self.assertEqual(self.m.get(INPUT).note, "source is muted")

    def test_server_error_does_not_fake_disconnects(self):
        self.m.update(snap(), now=0)
        ev = self.m.update(Snapshot(error="Connection failure"), now=2)
        self.assertEqual(ev, [])
        self.assertEqual(self.m.get(INPUT).status, UNKNOWN)
        self.assertFalse(self.m.server_ok)

    def test_new_device_event_after_start(self):
        s = snap(with_input=False)
        self.m.update(s, now=0)
        ev = self.m.update(snap(), now=2)
        self.assertEqual([e.kind for e in ev], ["new"])
        self.assertIn("New input device", ev[0].message())


if __name__ == "__main__":
    unittest.main()
