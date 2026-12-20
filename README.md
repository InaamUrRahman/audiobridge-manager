# AudioBridge Manager – Linux Audio Device Manager, Mic Monitor & OBS Audio Status

**A free, open-source GUI to manage, monitor and troubleshoot microphones, headsets and speakers on
Linux Mint 22 and Ubuntu 24.04, with PipeWire, WirePlumber, PulseAudio (`pactl`) and ALSA
(`amixer`), plus an OBS Studio script that shows `[CONNECTED]`, `[REMOVED]` or `[NO SIGNAL]` in the
OBS Audio Mixer.**

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Platform: Linux](https://img.shields.io/badge/platform-Linux%20Mint%2022%20%7C%20Ubuntu%2024.04-orange)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Qt: PySide6](https://img.shields.io/badge/GUI-PySide6%20%2F%20Qt%206-41cd52)
![Audio: PipeWire](https://img.shields.io/badge/audio-PipeWire%20%7C%20PulseAudio%20%7C%20ALSA-purple)
![Languages: English, Urdu](https://img.shields.io/badge/UI-English%20%7C%20اردو-lightgrey)

![AudioBridge Manager Input Manager page: live microphone level meter, PipeWire capture source and ALSA Capture Source / Mic Boost controls](data/screenshot-input.png)

## Why use it?

* **Microphone not working on Linux?** See every input and output, which one is the default,
  whether it is plugged in, and whether it actually carries a signal, refreshed every 2 seconds.
* **Live streaming with OBS Studio (Flatpak)?** Get a warning in the OBS mixer the moment a USB
  or wireless mic is unplugged or goes silent, and a desktop notification.
* **Headset mic vs internal mic on a combo jack?** Switch the capture source safely. The app
  reads the real ALSA controls (`Capture Source`, `Mic Boost`, `Capture`) of your sound card at
  runtime instead of guessing.
* **Mic too loud or clipping?** Live peak meters, a test recording with an automatic
  clipping/silence verdict, and capture volume and boost controls.
* **One-click diagnostics** in plain language: ALSA cards, `arecord -l`, PipeWire nodes
  (`wpctl status`), `pactl` sources and sinks, PipeWire/WirePlumber services and mic permissions.

Highlights:

* Python 3 + PySide6 (Qt 6). Runs as your normal user; no root is needed.
* Safe by design: every change to hardware or routing asks first and shows the exact command it
  will run. Diagnostics are read-only.
* English (default) and Urdu (اردو) interface, with a right-to-left layout for Urdu. Dark and light themes.

---

## 1. Install

```bash
git clone https://github.com/InaamUrRahman/audiobridge-manager.git ~/AudioBridgeManager
cd ~/AudioBridgeManager
./install.sh
```

(Or download the ZIP from GitHub and extract it to `~/AudioBridgeManager`. Any folder works; the
scripts find their own location.)

The installer:

1. Checks Python (3.10 or newer) and the audio tools (`pactl`, `parec`, `wpctl`, `pw-record`,
   `pw-play`, `amixer`, `arecord`, `aplay`, `notify-send`).
2. Lists any missing system packages and asks before running `sudo apt install …`. If you
   answer *N*, nothing system-wide is touched.
3. Creates a virtual environment in `./.venv` and installs PySide6 from PyPI into it.
4. Runs the test suite.
5. Installs a launcher at `~/.local/bin/audiobridge-manager`, a menu entry and an icon. All
   three go inside your home folder.

### One-time system packages on Linux Mint 22

Qt 6.5 and newer need `libxcb-cursor0` to open a window on X11. Mint does not ship it by
default. `python3.12-venv` is the normal way to create the virtual environment.

```bash
sudo apt install libxcb-cursor0 python3.12-venv
```

If `python3.12-venv` is missing, the installer can still bootstrap pip without root, from the
official `https://bootstrap.pypa.io/pip/pip.pyz`. It asks first.

## 2. Launch

Any of these:

```bash
audiobridge-manager
```

```bash
~/AudioBridgeManager/run.sh
```

Or use **Menu → Sound & Video → AudioBridge Manager**.

Useful options:

```bash
audiobridge-manager --page input      # open a specific page (dashboard, devices, input, output, monitor, diagnostics, obs, safety, settings)
audiobridge-manager --diagnose        # print all read-only diagnostics in the terminal, no GUI
audiobridge-manager --verbose         # also print debug logging to the terminal
```

## 3. Uninstall

```bash
~/AudioBridgeManager/uninstall.sh
```

This removes the launcher, menu entry and icon. It then **asks** separately before deleting:
the OBS script copy, your settings and logs, and the virtual environment. It never uses sudo
and never removes system packages.

---

## 4. Features

| Page | What it does |
|---|---|
| **Dashboard** | Status cards for the sound server, default output and input (with a status badge), a live input meter, device counts and the ALSA capture source. It also shows plain-language alerts (muted input, Capture switch off, clipping risk, disconnected devices) and recent connection events. |
| **Audio Devices** | Tables of playback and recording devices with status, type, state, default (★), volume and device ID. Green rows are running, red rows are unplugged or removed, and removed devices stay listed. Refreshes every 2 s. You can set the default device (asks first). |
| **Input Manager** | Choose the input device. Choose its **capture source** via the PipeWire port (Internal Microphone / Headset Microphone / Microphone = combo jack). Mute or unmute, set capture volume (up to 100 %) and watch a live peak meter with a clipping warning. **ALSA hardware controls** are discovered at runtime: enumerated selectors such as `Capture Source` (changed with `amixer cset`), Capture volume/switch and each `* Boost` control. Also shows jack detection, and offers a **test recording** with automatic analysis (peak/RMS, silence or clipping verdict) and playback. |
| **Output Manager** | Choose the output device and port (Speakers / Headphones). Volume and mute, playback status (Playing / Idle / Suspended), a live output meter (from the sink's monitor), and a quiet −24 dBFS test tone (asks first). |
| **Connection Monitor** | Continuously checks every input. **CONNECTED** = present, **ACTIVE** = signal above the threshold, **NO SIGNAL** = present but silent, **DISCONNECTED** = removed or jack unplugged. Detects removal, reconnection and jack plug/unplug. Desktop notifications (`notify-send`), an event log you can save, and adjustable threshold and hold time. |
| **Diagnostics** | Read-only checks: detect hardware, ALSA cards and controls, capture devices, PipeWire nodes (`wpctl`), `pactl` sources and sinks, PipeWire/WirePlumber services, microphone permissions (including OBS Flatpak permissions), and a 3-second test recording. Output appears in a copyable panel with `[ OK ]/[WARN]/[FAIL]` findings in plain language, plus the raw command output. Every run is appended to the diagnostics history. |
| **OBS Integration** | Installs the OBS script (asks first), detects OBS and conflicting scripts, and shows a live preview of the tags OBS will display. |
| **Audio Safety** | Explains LINE OUT, REC OUT, SPEAKER OUT and headphone out, and how to connect your amplifier safely. |
| **Settings** | Theme, language, refresh interval, monitor sources and the OBS status file. Shows where the logs and settings files are. |

### How levels are measured

Each input is metered by a lightweight `parec` stream (16 kHz mono, 50 ms blocks) that
appears in PipeWire as *"AudioBridge Manager – Level meter"*. The peak over the last second
decides between ACTIVE and NO SIGNAL. You can turn this off under **Connection Monitor →
Measure the signal on every input**. Status then falls back to CONNECTED/DISCONNECTED only.

### Example: HDA Intel PCH / Realtek ALC3204 (combo headphone/mic jack)

* `Capture Source` is an **ENUMERATED** control (Internal Mic / Headset Mic / Headphone Mic).
  On this codec it is *not* a simple mixer control, so `amixer sset 'Capture Source'` fails.
  The app uses `amixer -c 0 cset name='Capture Source' <index>`, resolving the index from the
  live control.
* The **recommended** way to switch microphones is the PipeWire port selector on the Input
  page. WirePlumber then sets `Capture Source` and the matching switches itself, and it may
  undo a direct ALSA change the next time the port changes.
* Nothing is assumed: the app lists only the controls `amixer` reports on the running system.

---

## 5. OBS Studio integration (Flatpak 33)

Status tags appear in the OBS **Audio Mixer** itself:

```
Mic/Aux [CONNECTED]     Mic/Aux [REMOVED]     Mic/Aux [NO SIGNAL]
```

**How:** OBS does not let other programs draw inside its mixer. The only reliable method is an
**OBS Python script running inside OBS** that renames the audio source. The mixer displays source
names, so the tag shows there and in the Sources list, because OBS uses one name for both.

Setup:

1. AudioBridge Manager → **OBS Integration → Install / update OBS script**. This copies
   `obs/audiobridge_obs_status.py` to
   `~/.var/app/com.obsproject.Studio/config/obs-studio/scripts/`.
2. In OBS: **Tools → Scripts → +** and select `audiobridge_obs_status.py`.
3. Choose *All audio input sources* or one source. Optionally tick *Show [NO SIGNAL]*.

How it works, and its limits:

* **[CONNECTED]/[REMOVED]** are computed by the script itself with `pactl`. Inside the Flatpak
  sandbox this works through the PulseAudio socket, with `flatpak-spawn --host pactl` as a
  fallback. This part works **without** AudioBridge Manager running.
* **[NO SIGNAL]** needs a level measurement. OBS does not give Python scripts its meter
  callbacks, so the script reads the level from AudioBridge Manager's status file
  (`~/.local/state/audiobridge-manager/status.json`, updated every 2 s). **[NO SIGNAL]
  therefore only appears while AudioBridge Manager is running.** If the file is older than 6 s,
  the script ignores it.
* Checks run in a background thread, so OBS's UI never waits on `pactl`.
* Original names are restored when the script is removed or reloaded, when OBS exits, and before
  switching scene collections. Tags left behind by a crash are stripped automatically the next
  time the script loads.
* While tagged, the scene collection file stores the tagged name. If you delete the script
  while OBS is closed, rename the source once by hand.
* OBS WebSocket automations that look up the mic **by name** will see the tagged name.
* **Only one status script at a time.** If another script that renames audio sources is loaded,
  remove it in **Tools → Scripts** first, or both will rename the same sources. This script also
  cleans up `[CONNECTED]/[REMOVED]/[CHECK ERROR]` tags left by such scripts.
* **Give every audio source a unique name.** If a tagged name is already taken by another source,
  the script skips the rename and writes one warning to the Script Log, instead of letting OBS
  append " 2" over and over.

You can check the script logic inside the OBS sandbox without opening OBS:

```bash
cd ~/AudioBridgeManager && flatpak run --command=python3 com.obsproject.Studio tools/obs_sandbox_check.py obs/audiobridge_obs_status.py
```

OBS WebSocket (built into OBS 33) is not required. Renaming has to happen inside OBS anyway, and
the script is the more reliable route.

---

## 6. Audio safety (amplifiers and the 3.5 mm combo jack)

* **Never** connect an amplifier **SPEAKER OUT** to any computer input.
* **LINE OUT / REC OUT** run at roughly 0.3–2 V. That is about 100× a microphone signal. Use a
  USB audio interface with LINE IN, or a proper attenuator. Never use mic boost with them.
* Computer → amplifier: headphone jack → amplifier AUX/LINE IN. Turn the amplifier down first,
  keep the laptop at or below about 70 %, then raise the amplifier slowly. Use a 3-pole (TRS)
  cable.
* The app warns before every output switch and before raising a jack output above 70 %.
  Selecting a jack-based input (Headset / Headphone mic) requires ticking an acknowledgement.
* Jack sensing can only tell that *something* is plugged in, not what it is.

## 7. Engineering notes

* `subprocess` is used only through `audiobridge/core/runner.py`: an allow-list of programs,
  argument lists only (no `shell=True`, enforced by a test), timeouts on every call, `LC_ALL=C`
  for parseable output, and missing programs reported as readable errors with the apt package
  to install.
* Every device, port, control and value is validated (`core/validation.py`) before it reaches a
  command. Volumes are capped at 100 %.
* Polling runs in a background `QThread`. Meters, recording and playback use asynchronous
  `QProcess`.
* Files (all in your home folder; nothing system-wide is modified):
  * settings: `~/.config/audiobridge-manager/settings.json`
  * log: `~/.local/state/audiobridge-manager/audiobridge.log` (rotating). Every command that
    changes something is logged at INFO level.
  * diagnostics history: `~/.local/state/audiobridge-manager/diagnostics-history.log`
  * test recordings: `~/.local/state/audiobridge-manager/recordings/`
  * OBS status file: `~/.local/state/audiobridge-manager/status.json`

### Project layout

```
main.py                      entry point
audiobridge/app.py           argument parsing, Qt start-up, theme/language rebuild
audiobridge/core/            GUI-independent backend
  runner.py validation.py    safe command execution and input validation
  pulse.py alsa.py           pactl (JSON with text fallback) and amixer/arecord parsing and control
  monitor.py levels.py       connection/signal state machine, dBFS maths, WAV analysis
  diagnostics.py errors.py   read-only checks and plain-language error messages
  config.py status_file.py   settings, logging, OBS status file
  obs.py tone.py models.py
audiobridge/ui/              PySide6 interface (controller, theme, i18n, widgets, pages/)
obs/audiobridge_obs_status.py  OBS Python script
tests/                       unittest suite with fixtures captured from a real system
tools/obs_sandbox_check.py   checks the OBS script inside the Flatpak sandbox
install.sh uninstall.sh run.sh requirements.txt data/ (desktop entry, icon)
```

### Tests

```bash
cd ~/AudioBridgeManager/tests && ../.venv/bin/python -m unittest discover -s . -t . -v
```

The suite covers parsing (with real `pactl`/`amixer`/`arecord` output captured from a real
machine), the backend commands (fake runner, so no hardware is touched), validation, the
monitor state machine, level maths, the status file, the OBS script logic (stubbed `obspython`)
and Urdu translation coverage.

## 8. Verification status

**Verified on the reference machine (Linux Mint 22.3, PipeWire 1.0.5, Realtek ALC3204, USB wireless mic):** device detection, 2 s
polling, live meters, Connection Monitor states, disconnect/reconnect events and notifications
(removal simulated in a test), ALSA control discovery (`Capture Source` enum, boosts, jacks),
all diagnostics, test recording and analysis, the confirmation dialog (cancel runs nothing), the
X11 window, Urdu/RTL and light theme, the installer, and the OBS script logic inside the OBS
Flatpak sandbox.

**Not yet verified on real hardware (please report results):**

* Applying real hardware changes (port/Capture Source/boost/default device). These were
  deliberately not executed on the reference machine. Their commands are covered by tests with a fake
  runner.
* Audible playback (test recording playback, test tone) through an amplifier.
* Loading the script in OBS → Tools → Scripts and seeing the tags in the Audio Mixer.
* Physically unplugging or replugging a USB mic or jack (the logic is tested with simulated
  events).

## 9. FAQ

**Does it work on Ubuntu 24.04, Linux Mint 22, Pop!_OS, Zorin or other PipeWire distributions?**
It is built and tested on Linux Mint 22 (Ubuntu 24.04 base). Any distribution with PipeWire
(`pipewire-pulse`), `pactl` 16+ and Python 3.10+ should work. Reports are welcome.

**Can an external app write into the OBS Audio Mixer?** No. OBS does not allow that, which is why
the status tags come from an OBS Python script that runs inside OBS (see section 5).

**Does it need root or change system files?** No. It runs as your user, writes only inside your
home folder, and asks before any `sudo apt install`.

**Can I connect an amplifier's output to the laptop's mic jack?** Not directly. See section 6:
use a USB audio interface with LINE IN, or a proper attenuator.

## Contributing

Bug reports, translations and test results on other sound cards are welcome: please open an
issue with the output of `audiobridge-manager --diagnose`.

## License

[MIT](LICENSE) © 2026 AudioBridge Manager contributors.
