"""AudioBridge status tags for the OBS Studio Audio Mixer.

Adds a status tag to audio input source names - which is what the OBS Audio
Mixer displays:

    Mic/Aux [CONNECTED]     device present
    Mic/Aux [REMOVED]       device not present (unplugged / removed)
    Mic/Aux [NO SIGNAL]     device present but silent (optional; needs
                            AudioBridge Manager running - see below)

How it works
------------
* Presence is checked here with ``pactl`` (works inside the OBS Flatpak via the
  PulseAudio socket; falls back to ``flatpak-spawn --host pactl``).  This
  works without AudioBridge Manager.
* OBS does not expose its level-meter callbacks to Python scripts, so the
  signal level is read from AudioBridge Manager's status file
  ``~/.local/state/audiobridge-manager/status.json`` when it is fresh.
* All checks run in a background thread; renames happen on the OBS UI thread.
* The original names are restored when the script is removed/reloaded or OBS
  exits.  Tags left behind by a crash are stripped automatically at the next
  load (also tags from the older 'obs_audio_device_status.py' script).

Note: OBS uses one name for the Mixer and the Sources list, so the tag shows
in both. Audio routing is never changed.
"""

import json
import os
import re
import shutil
import subprocess
import threading
import time

import obspython as obs

VERSION = "1.0.0"
STATUS_FILE = os.path.join(os.path.expanduser("~"), ".local", "state",
                           "audiobridge-manager", "status.json")
TAG_RE = re.compile(r"(\s+\[(CONNECTED|REMOVED|NO SIGNAL|ACTIVE|CHECK ERROR)\])+$")
INPUT_KINDS = ("pulse_input_capture", "alsa_input_capture")
ALL = "__all__"
STATUS_MAX_AGE = 6.0

_cfg = {"target": ALL, "show_no_signal": True, "interval_ms": 2000, "enabled": True}
_state = {"sources": None, "default": None, "status": None, "error": None, "checked": 0.0}
_lock = threading.Lock()
_stop = threading.Event()
_thread = None
_managed = set()          # uuids/names of sources we tagged
_timer_on = False


# --------------------------------------------------------------------------
# Background checks (no OBS calls here)
# --------------------------------------------------------------------------

def _pactl(args):
    cmds = []
    if shutil.which("pactl"):
        cmds.append(["pactl"] + args)
    if shutil.which("flatpak-spawn"):
        cmds.append(["flatpak-spawn", "--host", "pactl"] + args)
    last_err = "pactl not available"
    for cmd in cmds:
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               stdin=subprocess.DEVNULL, text=True, timeout=2,
                               env=dict(os.environ, LC_ALL="C"))
        except (OSError, subprocess.TimeoutExpired) as exc:
            last_err = str(exc)
            continue
        if r.returncode == 0:
            return r.stdout, None
        last_err = (r.stderr or "").strip() or "exit %d" % r.returncode
    return None, last_err


def _read_status_file():
    try:
        with open(STATUS_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    if data.get("version") != 1 or time.time() - float(data.get("updated", 0)) > STATUS_MAX_AGE:
        return None
    return data


def _check_once():
    out, err = _pactl(["list", "short", "sources"])
    sources = None
    if out is not None:
        sources = set()
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2:
                sources.add(parts[1].strip())
    default, _ = _pactl(["get-default-source"])
    status = _read_status_file()
    with _lock:
        _state["sources"] = sources
        _state["default"] = default.strip() if default else (status or {}).get("default_source")
        _state["status"] = status
        _state["error"] = err if sources is None else None
        _state["checked"] = time.time()


def _worker():
    while not _stop.is_set():
        try:
            _check_once()
        except Exception as exc:  # never let the thread die
            with _lock:
                _state["error"] = str(exc)
        _stop.wait(max(0.5, _cfg["interval_ms"] / 1000.0))


# --------------------------------------------------------------------------
# Status -> tag
# --------------------------------------------------------------------------

def _alsa_present(device_id):
    try:
        with open("/proc/asound/cards", encoding="utf-8") as fh:
            cards = fh.read()
    except OSError:
        return None
    if device_id in ("", "default", "pulse", "pipewire"):
        return bool(cards.strip()) and "no soundcards" not in cards
    m = re.search(r"hw:(\d+)", device_id)
    if m:
        return re.search(r"^\s*%s\s+\[" % m.group(1), cards, re.M) is not None
    m = re.search(r"CARD=([^,]+)", device_id)
    if m:
        return re.search(r"\[%s\s*\]" % re.escape(m.group(1)), cards) is not None
    return None


def compute_tag(kind, device_id, snapshot, show_no_signal=True):
    """Return '[CONNECTED]', '[REMOVED]', '[NO SIGNAL]' or '' (unknown)."""
    sources, default, status = snapshot["sources"], snapshot["default"], snapshot["status"]
    if kind == "alsa_input_capture":
        present = _alsa_present(device_id or "default")
        if present is None:
            return ""
        return "[CONNECTED]" if present else "[REMOVED]"
    name = default if device_id in ("", "default", None) else device_id
    if not name:
        return ""
    entry = (status or {}).get("sources", {}).get(name)
    if sources is not None:
        present = name in sources
    elif entry is not None:
        present = bool(entry.get("present"))
    else:
        return ""
    if not present:
        return "[REMOVED]"
    if entry is not None:
        if entry.get("status") == "DISCONNECTED":       # jack reports unplugged
            return "[REMOVED]"
        if show_no_signal and entry.get("status") == "NO SIGNAL":
            return "[NO SIGNAL]"
    return "[CONNECTED]"


def base_name(name):
    return TAG_RE.sub("", name or "")


# --------------------------------------------------------------------------
# OBS side (UI thread)
# --------------------------------------------------------------------------

def _source_key(source):
    try:
        return obs.obs_source_get_uuid(source)
    except AttributeError:
        return obs.obs_source_get_name(source)


def _audio_inputs():
    """Yield (source, needs_release) for every audio input source, including
    the global 'Mic/Aux' devices from Settings → Audio."""
    seen = set()
    result = []
    sources = obs.obs_enum_sources()
    if sources:
        for s in sources:
            if obs.obs_source_get_unversioned_id(s) in INPUT_KINDS:
                key = _source_key(s)
                if key not in seen:
                    seen.add(key)
                    result.append(obs.obs_source_get_ref(s))
        obs.source_list_release(sources)
    for ch in range(1, 7):
        s = obs.obs_get_output_source(ch)
        if s is None:
            continue
        if obs.obs_source_get_unversioned_id(s) in INPUT_KINDS and _source_key(s) not in seen:
            seen.add(_source_key(s))
            result.append(s)
        else:
            obs.obs_source_release(s)
    return result


def _device_id(source):
    settings = obs.obs_source_get_settings(source)
    try:
        return obs.obs_data_get_string(settings, "device_id")
    finally:
        obs.obs_data_release(settings)


_name_conflicts = set()


def _name_taken_by_other(source, name):
    """True when a *different* source already uses ``name``.

    OBS does not refuse a duplicate name: it silently appends " 2". The tag
    would then no longer be at the end of the name, so the next tick would add
    another tag, and the name would grow every interval. Skipping the rename
    avoids that loop.
    """
    other = obs.obs_get_source_by_name(name)
    if other is None:
        return False
    try:
        return _source_key(other) != _source_key(source)
    finally:
        obs.obs_source_release(other)


def _rename(source, new_name):
    old = obs.obs_source_get_name(source)
    if old == new_name:
        return
    if _name_taken_by_other(source, new_name):
        if (old, new_name) not in _name_conflicts:
            _name_conflicts.add((old, new_name))
            obs.script_log(obs.LOG_WARNING,
                           f"[AudioBridge] Not renaming '{old}': another source is already "
                           f"named '{new_name}'. Give your audio sources distinct names.")
        return
    obs.obs_source_set_name(source, new_name)


def _apply_tags():
    if not _cfg["enabled"]:
        return
    with _lock:
        snapshot = dict(_state)
    if not snapshot["checked"]:
        return
    for s in _audio_inputs():
        try:
            name = obs.obs_source_get_name(s)
            base = base_name(name)
            if _cfg["target"] not in (ALL, base):
                if TAG_RE.search(name) and _source_key(s) in _managed:
                    _rename(s, base)
                continue
            tag = compute_tag(obs.obs_source_get_unversioned_id(s), _device_id(s),
                              snapshot, _cfg["show_no_signal"])
            _managed.add(_source_key(s))
            _rename(s, base + " " + tag if tag else base)
        finally:
            obs.obs_source_release(s)


def _restore_all():
    for s in _audio_inputs():
        try:
            name = obs.obs_source_get_name(s)
            if TAG_RE.search(name):
                _rename(s, base_name(name))
        finally:
            obs.obs_source_release(s)
    _managed.clear()
    _name_conflicts.clear()


def _start():
    global _thread, _timer_on
    _stop.clear()
    if _thread is None or not _thread.is_alive():
        _thread = threading.Thread(target=_worker, name="audiobridge-status", daemon=True)
        _thread.start()
    if _timer_on:
        obs.timer_remove(_apply_tags)
    obs.timer_add(_apply_tags, max(500, int(_cfg["interval_ms"])))
    _timer_on = True


def _stop_all():
    global _timer_on, _thread
    if _timer_on:
        obs.timer_remove(_apply_tags)
        _timer_on = False
    _stop.set()
    if _thread is not None:
        _thread.join(timeout=3)
        _thread = None


def _on_frontend_event(event):
    if event in (obs.OBS_FRONTEND_EVENT_EXIT, obs.OBS_FRONTEND_EVENT_SCRIPTING_SHUTDOWN):
        _stop_all()
        _restore_all()
    elif event == obs.OBS_FRONTEND_EVENT_SCENE_COLLECTION_CHANGING:
        _restore_all()          # never save tags into the collection we leave
    elif event == obs.OBS_FRONTEND_EVENT_FINISHED_LOADING:
        _restore_all()          # clean leftovers from a crash, then re-tag


# --------------------------------------------------------------------------
# OBS script API
# --------------------------------------------------------------------------

def script_description():
    return ("<b>AudioBridge status tags</b> v%s<br>"
            "Shows <b>[CONNECTED]</b>, <b>[REMOVED]</b> or <b>[NO SIGNAL]</b> after audio input "
            "source names in the Audio Mixer. Original names are restored when the script is "
            "removed.<br><small>[NO SIGNAL] needs AudioBridge Manager running (it supplies the "
            "level). Presence works on its own.</small>" % VERSION)


def script_properties():
    props = obs.obs_properties_create()
    obs.obs_properties_add_bool(props, "enabled", "Enable status tags")
    lst = obs.obs_properties_add_list(props, "target", "Source to monitor",
                                      obs.OBS_COMBO_TYPE_LIST, obs.OBS_COMBO_FORMAT_STRING)
    obs.obs_property_list_add_string(lst, "All audio input sources", ALL)
    names = []
    for s in _audio_inputs():
        names.append(base_name(obs.obs_source_get_name(s)))
        obs.obs_source_release(s)
    for n in sorted(set(names)):
        obs.obs_property_list_add_string(lst, n, n)
    obs.obs_properties_add_bool(props, "show_no_signal",
                                "Show [NO SIGNAL] when the device is present but silent")
    obs.obs_properties_add_int_slider(props, "interval_ms", "Update interval (ms)", 1000, 10000, 500)
    return props


def script_defaults(settings):
    obs.obs_data_set_default_bool(settings, "enabled", True)
    obs.obs_data_set_default_string(settings, "target", ALL)
    obs.obs_data_set_default_bool(settings, "show_no_signal", True)
    obs.obs_data_set_default_int(settings, "interval_ms", 2000)


def script_update(settings):
    _cfg["enabled"] = obs.obs_data_get_bool(settings, "enabled")
    _cfg["target"] = obs.obs_data_get_string(settings, "target") or ALL
    _cfg["show_no_signal"] = obs.obs_data_get_bool(settings, "show_no_signal")
    _cfg["interval_ms"] = obs.obs_data_get_int(settings, "interval_ms") or 2000
    _restore_all()
    if _cfg["enabled"]:
        _start()
    else:
        _stop_all()


def script_load(settings):
    obs.obs_frontend_add_event_callback(_on_frontend_event)
    _restore_all()
    print("[AudioBridge] status tags loaded (v%s)" % VERSION)


def script_unload():
    _stop_all()
    _restore_all()
    print("[AudioBridge] status tags unloaded - original names restored")
