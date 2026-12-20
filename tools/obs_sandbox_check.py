"""Check the OBS script logic inside the OBS Flatpak sandbox (no OBS UI needed).

Usage:  flatpak run --command=python3 com.obsproject.Studio tools/obs_sandbox_check.py obs/audiobridge_obs_status.py
"""
import sys, types, importlib.util, json, time
obs = types.ModuleType("obspython")
for n in ("timer_add","timer_remove"): setattr(obs, n, lambda *a: None)
sys.modules["obspython"] = obs
spec = importlib.util.spec_from_file_location("s", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m._check_once()
snap = dict(m._state)
print("python", sys.version.split()[0])
print("pactl sources seen in sandbox:", sorted(snap["sources"] or []))
print("default:", snap["default"], "| error:", snap["error"])
print("status file fresh:", snap["status"] is not None)
print("tag for default mic:", m.compute_tag("pulse_input_capture", "default", snap))
print("tag for unplugged usb mic:", m.compute_tag("pulse_input_capture", "alsa_input.usb-Actions_BOYAMIC_SERIAL0001-01.analog-stereo", snap))
print("tag for alsa hw:0,0:", m.compute_tag("alsa_input_capture", "hw:0,0", snap))
