"""Tests for the OBS script's pure logic, using a stub ``obspython`` module.

These do not prove the script works inside OBS (that needs a manual check in
OBS → Tools → Scripts); they verify tag computation and name restoration.
"""

import importlib.util
import sys
import types
import unittest

from helpers import ROOT

from audiobridge.core.obs import tag_for_status

SCRIPT = ROOT / "obs" / "audiobridge_obs_status.py"
MIC = "alsa_input.pci-0000_00_1f.3.analog-stereo"


class _Src:
    def __init__(self, name, kind, device_id):
        self.name, self.kind, self.device_id = name, kind, device_id


def load_script(sources):
    obs = types.ModuleType("obspython")
    obs.obs_enum_sources = lambda: list(sources)
    obs.source_list_release = lambda lst: None
    obs.obs_source_get_ref = lambda s: s
    obs.obs_source_release = lambda s: None
    obs.obs_get_output_source = lambda ch: None
    obs.obs_source_get_unversioned_id = lambda s: s.kind
    obs.obs_source_get_uuid = lambda s: id(s)
    obs.obs_source_get_name = lambda s: s.name

    def set_name(src, name):
        # Like OBS: a name already in use gets " 2" appended instead of failing.
        if any(o is not src and o.name == name for o in sources):
            name += " 2"
        src.name = name

    obs.obs_source_set_name = set_name
    obs.obs_get_source_by_name = lambda n: next((o for o in sources if o.name == n), None)
    obs.LOG_WARNING = 200
    obs.logged = []
    obs.script_log = lambda level, msg: obs.logged.append(msg)
    obs.obs_source_get_settings = lambda s: s
    obs.obs_data_get_string = lambda d, k: d.device_id
    obs.obs_data_release = lambda d: None
    obs.timer_add = lambda cb, ms: None
    obs.timer_remove = lambda cb: None
    sys.modules["obspython"] = obs
    spec = importlib.util.spec_from_file_location("abr_obs_script", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ObsScriptTests(unittest.TestCase):
    def setUp(self):
        self.mic = _Src("Mic/Aux [REMOVED]", "pulse_input_capture", "default")   # stale tag
        self.usb = _Src("USB mic", "pulse_input_capture", "alsa_input.usb-X")
        self.video = _Src("Camera", "v4l2_input", "")
        self.mod = load_script([self.mic, self.usb, self.video])

    def snapshot(self, sources, status=None):
        return {"sources": sources, "default": MIC, "status": status, "error": None,
                "checked": 1.0}

    def test_base_name_strips_own_and_old_tags(self):
        b = self.mod.base_name
        self.assertEqual(b("Mic/Aux [CONNECTED]"), "Mic/Aux")
        self.assertEqual(b("Mic/Aux [CHECK ERROR]"), "Mic/Aux")      # older script's tag
        self.assertEqual(b("Mic/Aux [NO SIGNAL] [REMOVED]"), "Mic/Aux")
        self.assertEqual(b("Mic [Studio]"), "Mic [Studio]")             # user's own brackets kept

    def test_compute_tag(self):
        ct = self.mod.compute_tag
        snap = self.snapshot({MIC})
        self.assertEqual(ct("pulse_input_capture", "default", snap), "[CONNECTED]")
        self.assertEqual(ct("pulse_input_capture", "alsa_input.usb-X", snap), "[REMOVED]")
        status = {"sources": {MIC: {"present": True, "status": "NO SIGNAL"}}}
        snap = self.snapshot({MIC}, status)
        self.assertEqual(ct("pulse_input_capture", MIC, snap), "[NO SIGNAL]")
        self.assertEqual(ct("pulse_input_capture", MIC, snap, show_no_signal=False), "[CONNECTED]")
        # pactl unavailable -> fall back to the status file
        snap = self.snapshot(None, {"sources": {MIC: {"present": False, "status": "DISCONNECTED"}}})
        self.assertEqual(ct("pulse_input_capture", MIC, snap), "[REMOVED]")
        # nothing known -> no tag rather than a guess
        self.assertEqual(ct("pulse_input_capture", MIC, self.snapshot(None)), "")

    def test_apply_and_restore_names(self):
        with self.mod._lock:
            self.mod._state.update(self.snapshot({MIC}))
        self.mod._apply_tags()
        self.assertEqual(self.mic.name, "Mic/Aux [CONNECTED]")
        self.assertEqual(self.usb.name, "USB mic [REMOVED]")
        self.assertEqual(self.video.name, "Camera")                   # non-audio untouched
        self.mod._restore_all()
        self.assertEqual((self.mic.name, self.usb.name), ("Mic/Aux", "USB mic"))

    def test_single_target(self):
        self.mod._cfg["target"] = "USB mic"
        with self.mod._lock:
            self.mod._state.update(self.snapshot({MIC, "alsa_input.usb-X"}))
        self.mod._apply_tags()
        self.assertEqual(self.usb.name, "USB mic [CONNECTED]")
        self.assertEqual(self.mic.name, "Mic/Aux [REMOVED]")   # not managed: left as found
        self.mod._cfg["target"] = self.mod.ALL

    def test_name_collision_does_not_grow_names(self):
        # A source already carrying the tagged name (e.g. left by another script)
        # must not make the other one become "Mic/Aux [CONNECTED] 2 [CONNECTED] ...".
        a = _Src("Mic/Aux", "pulse_input_capture", "default")
        b = _Src("Mic/Aux [CONNECTED]", "pulse_input_capture", MIC)
        mod = load_script([a, b])
        with mod._lock:
            mod._state.update(self.snapshot({MIC}))
        for _ in range(5):
            mod._apply_tags()
        self.assertEqual(a.name, "Mic/Aux")                    # skipped, not "... 2"
        self.assertEqual(b.name, "Mic/Aux [CONNECTED]")
        logged = sys.modules["obspython"].logged
        self.assertEqual(len(logged), 1)                      # warned once, not every tick
        self.assertIn("another source", logged[0])
        mod._restore_all()
        self.assertEqual(a.name, "Mic/Aux")                   # restore never collides either
        self.assertEqual(b.name, "Mic/Aux [CONNECTED]")
        mod._stop.set()

    def test_app_preview_matches_script(self):
        snap = self.snapshot({MIC}, {"sources": {MIC: {"present": True, "status": "NO SIGNAL"}}})
        self.assertEqual(self.mod.compute_tag("pulse_input_capture", MIC, snap),
                         tag_for_status("NO SIGNAL"))
        self.assertEqual(tag_for_status("DISCONNECTED"), "[REMOVED]")

    def tearDown(self):
        self.mod._stop.set()
        sys.modules.pop("obspython", None)


if __name__ == "__main__":
    unittest.main()
