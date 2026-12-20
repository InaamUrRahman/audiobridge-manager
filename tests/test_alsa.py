import unittest

from helpers import fake_runner, fixture

from audiobridge.core.alsa import (AlsaBackend, enum_from_cget, parse_contents, parse_pcm_list,
                                   parse_proc_cards, parse_scontents, state_from_outputs)
from audiobridge.core.models import MixerControl
from audiobridge.core.validation import ValidationError


class ParserTests(unittest.TestCase):
    def test_proc_cards(self):
        cards = parse_proc_cards(fixture("proc_asound_cards.txt"))
        self.assertEqual(len(cards), 1)
        self.assertEqual((cards[0].index, cards[0].id, cards[0].name), (0, "PCH", "HDA Intel PCH"))
        self.assertIn("irq", cards[0].long_name)
        self.assertEqual(parse_proc_cards("--- no soundcards ---"), [])

    def test_arecord_l(self):
        pcms = parse_pcm_list(fixture("arecord_l.txt"), "capture")
        self.assertEqual(len(pcms), 1)
        self.assertEqual(pcms[0].hw, "hw:0,0")
        self.assertEqual(pcms[0].name, "ALC3204 Analog")

    def test_aplay_l_has_hdmi(self):
        pcms = parse_pcm_list(fixture("aplay_l.txt"), "playback")
        self.assertGreaterEqual(len(pcms), 1)

    def test_scontents_controls(self):
        ctl = {c.name: c for c in parse_scontents(fixture("amixer_scontents.txt"))}
        for name in ("Capture", "Internal Mic Boost", "Headset Mic Boost", "Headphone Mic Boost",
                     "Internal Mic", "Headset Mic", "Headphone Mic"):
            self.assertIn(name, ctl)
        cap = ctl["Capture"]
        self.assertEqual(cap.limits, (0, 63))
        self.assertTrue(cap.has_volume and cap.has_capture_switch)
        self.assertIn(cap.switch_on, (True, False))
        self.assertEqual(ctl["Internal Mic Boost"].limits, (0, 1))
        self.assertIn("cswitch-exclusive", ctl["Headset Mic"].capabilities)
        self.assertTrue(ctl["Auto-Mute Mode"].is_enum)
        self.assertEqual(ctl["Auto-Mute Mode"].items, ["Disabled", "Enabled"])
        # 'Capture Source' is NOT a simple control on this codec
        self.assertNotIn("Capture Source", ctl)

    def test_contents_enum_and_jacks(self):
        st = state_from_outputs(0, fixture("amixer_scontents.txt"), fixture("amixer_contents.txt"))
        self.assertEqual(len(st.selectors), 1)
        sel = st.selectors[0]
        self.assertEqual(sel.name, "Capture Source")
        self.assertEqual(sel.items, ["Internal Mic", "Headset Mic", "Headphone Mic"])
        self.assertIn(sel.current, sel.items)
        jacks = {j.name: j for j in st.jacks}
        self.assertIn("Headphone Mic Jack", jacks)
        self.assertTrue(jacks["Internal Mic Phantom Jack"].phantom)
        self.assertIn(jacks["Headphone Mic Jack"].plugged, (True, False))
        self.assertGreater(len(parse_contents(fixture("amixer_contents.txt"))), 20)

    def test_cget_enum(self):
        enum = enum_from_cget(fixture("amixer_cget_capture_source.txt"))
        self.assertEqual(enum.numid, 6)
        self.assertEqual(enum.current, "Internal Mic")
        self.assertTrue(enum.writable)

    def test_missing_controls_are_not_assumed(self):
        text = ("Simple mixer control 'Master',0\n  Capabilities: pvolume\n"
                "  Limits: Playback 0 - 87\n  Mono: Playback 40 [46%] [-35.25dB]\n")
        st = state_from_outputs(1, text, "")
        self.assertEqual(st.selectors, [])
        self.assertEqual(st.capture_controls, [])
        self.assertIsNone(st.control("Capture"))


class BackendTests(unittest.TestCase):
    def test_set_enum_uses_cset_with_index(self):
        runner, ex = fake_runner({
            ("amixer", "-c", "0", "cget", "name=Capture Source"): fixture("amixer_cget_capture_source.txt"),
            ("amixer", "-c", "0", "cset"): "",
        })
        res = AlsaBackend(runner).set_enum(0, "Capture Source", "Headset Mic")
        self.assertTrue(res.ok, res.summary())
        self.assertIn(["amixer", "-c", "0", "cset", "name=Capture Source", "1"], ex.calls)
        self.assertFalse(any(c[3] == "sset" for c in ex.calls if len(c) > 3))

    def test_set_enum_rejects_unknown_item(self):
        runner, ex = fake_runner({
            ("amixer", "-c", "0", "cget"): fixture("amixer_cget_capture_source.txt"),
        })
        res = AlsaBackend(runner).set_enum(0, "Capture Source", "Line In")
        self.assertFalse(res.ok)
        self.assertFalse(any("cset" in c for c in ex.calls))

    def test_set_level_validates_range(self):
        runner, ex = fake_runner({("amixer", "-c", "0", "sset"): ""})
        ctl = MixerControl(name="Internal Mic Boost", capabilities=["volume"], limits=(0, 1))
        self.assertTrue(AlsaBackend(runner).set_level(0, ctl, 0).ok)
        self.assertIn(["amixer", "-c", "0", "sset", "Internal Mic Boost,0", "0"], ex.calls)
        with self.assertRaises(ValidationError):
            AlsaBackend(runner).set_level(0, ctl, 3)

    def test_bad_card_and_control(self):
        runner, _ = fake_runner({})
        b = AlsaBackend(runner)
        with self.assertRaises(ValidationError):
            b.simple_controls(99)
        with self.assertRaises(ValidationError):
            b.set_enum(0, "Capture Source', 'x", "Headset Mic")


if __name__ == "__main__":
    unittest.main()
