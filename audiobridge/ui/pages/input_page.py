from __future__ import annotations

import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QProgressBar, QPushButton,
                               QSlider, QSpinBox, QWidget)

from ...core.alsa import AlsaBackend
from ...core.config import recordings_dir
from ...core.levels import analyze_wav
from ...core.models import SOURCE
from ...core.pulse import PulseBackend
from ..i18n import t
from ..texts import AMP_WARNING
from ..widgets import (Card, LevelMeter, StatusBadge, confirm_change, label, notice, row,
                       show_result)
from .base import Page

JACK_PORT_WORDS = ("headset", "headphone", "line", "mic-jack", "analog-input-mic")



def is_jack_port(port_name: str) -> bool:
    low = port_name.lower()
    return "internal" not in low and any(w in low for w in JACK_PORT_WORDS)


class InputPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Input Manager"),
                         t("Microphones and line inputs: choose the capture source, set levels, "
                           "watch the live signal and make a test recording."))
        c = controller
        self.current = ""
        self._updating = False
        self._last_path = None
        self._hw_signature = None
        self._hw_dirty = set()

        # ---- device selection -------------------------------------------------
        dev_card = Card(t("Input device"))
        self.combo = QComboBox()
        self.combo.setMinimumWidth(360)
        self.combo.currentIndexChanged.connect(self._combo_changed)
        self.badge = StatusBadge()
        self.btn_default = QPushButton(t("Set as default input"))
        self.btn_default.clicked.connect(self.set_default)
        dev_card.add_layout(row(self.combo, self.badge, None, self.btn_default))
        self.info = dev_card.add(label("", "Hint", wrap=True, selectable=True))
        self.body.addWidget(dev_card)

        # ---- PipeWire port (recommended way to pick Internal/Headset/Headphone mic)
        port_card = Card(t("Capture source (PipeWire port - recommended)"))
        port_card.add(label(t("Choose which physical input this device listens to. WirePlumber "
                              "then sets the matching ALSA 'Capture Source' for you."), "Hint", wrap=True))
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(300)
        self.btn_port = QPushButton(t("Apply capture source"))
        self.btn_port.setObjectName("Primary")
        self.btn_port.clicked.connect(self.apply_port)
        port_card.add_layout(row(self.port_combo, self.btn_port, None))
        self.port_hint = port_card.add(label("", "Hint", wrap=True))
        self.body.addWidget(port_card)

        # ---- level / mute -----------------------------------------------------
        lvl_card = Card(t("Capture level and live signal"))
        self.chk_enabled = QCheckBox(t("Microphone capture enabled (unmuted)"))
        self.chk_enabled.toggled.connect(self.toggle_mute)
        self.vol = QSlider(Qt.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.sliderReleased.connect(self.apply_volume)
        self.vol.valueChanged.connect(lambda v: self.vol_label.setText(f"{v}%"))
        self.vol_label = label("—")
        self.vol_label.setMinimumWidth(44)
        lvl_card.add(self.chk_enabled)
        lvl_card.add_layout(row(label(t("Capture volume")), self.vol, self.vol_label))
        self.meter = LevelMeter(height=26)
        lvl_card.add(self.meter)
        self.level_text = lvl_card.add(label("—", "Hint"))
        self.body.addWidget(lvl_card)

        # ---- ALSA hardware controls --------------------------------------------
        self.hw_card = Card(t("Hardware controls (ALSA - advanced)"))
        self.hw_card.add(notice(t("These change the sound card directly. Every change asks for "
                                  "confirmation and shows the exact command. WirePlumber may "
                                  "re-apply its own settings when the port changes."), "InfoBox"))
        self.hw_container = QWidget()
        self.hw_container.setObjectName("Transparent")
        self.hw_grid = QGridLayout(self.hw_container)
        self.hw_grid.setContentsMargins(0, 0, 0, 0)
        self.hw_grid.setHorizontalSpacing(10)
        self.hw_card.add(self.hw_container)
        self.jacks_label = self.hw_card.add(label("", "Hint", wrap=True))
        self.body.addWidget(self.hw_card)

        # ---- test recording ----------------------------------------------------
        rec_card = Card(t("Test recording"))
        self.spin = QSpinBox()
        self.spin.setRange(1, 30)
        self.spin.setValue(c.settings.record_seconds)
        self.spin.setSuffix(" s")
        self.btn_rec = QPushButton(t("Record test"))
        self.btn_rec.setObjectName("Primary")
        self.btn_rec.clicked.connect(self.record)
        self.btn_stop = QPushButton(t("Stop"))
        self.btn_stop.clicked.connect(c.recorder.stop)
        self.btn_play = QPushButton(t("Play recording"))
        self.btn_play.clicked.connect(self.play)
        self.btn_folder = QPushButton(t("Open recordings folder"))
        self.btn_folder.clicked.connect(self.open_folder)
        rec_card.add_layout(row(label(t("Duration")), self.spin, self.btn_rec, self.btn_stop,
                                self.btn_play, None, self.btn_folder))
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 1)
        rec_card.add(self.progress)
        self.rec_result = rec_card.add(label(t("No test recording yet."), "Hint", wrap=True,
                                             selectable=True))
        rec_card.add(label(t("Playback goes to the default output. Keep the amplifier volume low."),
                           "Hint", wrap=True))
        self.body.addWidget(rec_card)
        self.finish()

        c.snapshot_changed.connect(self.refresh)
        c.monitor_updated.connect(lambda *_: self._update_badge())
        c.alsa_changed.connect(self.refresh_hw)
        c.levels.connect(self.on_levels)
        c.recorder.state_changed.connect(self._rec_state)
        c.recorder.finished.connect(self._rec_done)
        self._rec_state("idle")

    # ------------------------------------------------------------------ device
    def selected(self):
        return self.controller.snapshot.find(self.current, SOURCE)

    def _combo_changed(self, idx):
        if self._updating or idx < 0:
            return
        self.current = self.combo.itemData(idx) or ""
        self.controller.want_probe(self.current, True)
        self.refresh(self.controller.snapshot, force=True)

    def refresh(self, snap, force=False):
        if not snap.ok:
            return
        inputs = snap.inputs(include_monitors=self.controller.settings.include_monitor_sources)
        names = [d.name for d in inputs]
        if not self.current or self.current not in names:
            self.current = snap.default_source if snap.default_source in names else (names[0] if names else "")
        self._updating = True
        combo_items = [(d.display_name + ("  ★" if d.is_default else ""), d.name) for d in inputs]
        existing = [(self.combo.itemText(i), self.combo.itemData(i)) for i in range(self.combo.count())]
        if combo_items != existing:
            self.combo.clear()
            for text, name in combo_items:
                self.combo.addItem(text, name)
        if self.current in names:
            self.combo.setCurrentIndex(names.index(self.current))
        self._updating = False

        dev = self.selected()
        enabled = dev is not None
        for w in (self.btn_default, self.port_combo, self.btn_port, self.chk_enabled, self.vol, self.btn_rec):
            w.setEnabled(enabled)
        if dev is None:
            self.info.setText(t("No input device found."))
            return
        self.controller.want_probe(dev.name, True)
        self.btn_default.setEnabled(not dev.is_default)
        self.info.setText(t("Type: {ty} · State: {st} · Device ID: {id}",
                            ty=t(dev.device_type), st=t(dev.state.title()), id=dev.name))
        # ports
        ports = [(f"{p.description}" + ("" if not p.unplugged else f"  ({t('unplugged')})"), p.name)
                 for p in sorted(dev.ports, key=lambda p: -p.priority)]
        existing = [(self.port_combo.itemText(i), self.port_combo.itemData(i))
                    for i in range(self.port_combo.count())]
        if ports != existing or force:
            self.port_combo.blockSignals(True)
            self.port_combo.clear()
            for text, name in ports:
                self.port_combo.addItem(text, name)
            self.port_combo.blockSignals(False)
        if force or not self.port_combo.hasFocus():
            for i in range(self.port_combo.count()):
                if self.port_combo.itemData(i) == dev.active_port:
                    self.port_combo.setCurrentIndex(i)
        active = dev.active_port_obj
        if dev.ports:
            self.port_hint.setText(t("Active: {p}", p=active.description if active else dev.active_port))
        else:
            self.port_hint.setText(t("This device has no selectable ports."))
            self.port_combo.setEnabled(False)
            self.btn_port.setEnabled(False)
        # mute / volume (don't fight the user while dragging)
        self.chk_enabled.blockSignals(True)
        self.chk_enabled.setChecked(not dev.mute)
        self.chk_enabled.blockSignals(False)
        if not self.vol.isSliderDown():
            self.vol.blockSignals(True)
            self.vol.setValue(min(100, dev.volume_percent))
            self.vol.blockSignals(False)
            self.vol_label.setText(f"{dev.volume_percent}%")
        self._update_badge()

    def _update_badge(self):
        st = self.controller.monitor.get(self.current)
        self.badge.set_status(st.status if st else "UNKNOWN")

    def set_default(self):
        dev = self.selected()
        if not dev:
            return
        if not confirm_change(self, t("Change default input"),
                              t("Make '{d}' the default input for all applications?", d=dev.display_name),
                              [PulseBackend.describe_command(SOURCE, "default", dev.name)]):
            return
        show_result(self, self.controller.pulse.set_default(SOURCE, dev.name))
        self.controller.refresh_now()

    def apply_port(self):
        dev = self.selected()
        port = self.port_combo.currentData()
        if not dev or not port or port == dev.active_port:
            return
        port_obj = next((p for p in dev.ports if p.name == port), None)
        warning, ack = "", ""
        if is_jack_port(port):
            warning = t(AMP_WARNING)
            ack = t("I confirm only a microphone, or a properly attenuated line-level signal, is "
                    "connected - NOT an amplifier speaker output.")
        if not confirm_change(self, t("Change capture source"),
                              t("Switch '{d}' to listen on '{p}'?", d=dev.description,
                                p=port_obj.description if port_obj else port),
                              [PulseBackend.describe_command(SOURCE, "port", dev.name, port)],
                              warning, ack):
            self.refresh(self.controller.snapshot, force=True)
            return
        show_result(self, self.controller.pulse.set_port(SOURCE, dev.name, port))
        self.controller.refresh_now()

    def toggle_mute(self, enabled):
        dev = self.selected()
        if not dev:
            return
        show_result(self, self.controller.pulse.set_mute(SOURCE, dev.name, not enabled))
        self.controller.refresh_now()

    def apply_volume(self):
        dev = self.selected()
        if not dev:
            return
        show_result(self, self.controller.pulse.set_volume(SOURCE, dev.name, self.vol.value()))
        self.controller.refresh_now()

    def on_levels(self, levels):
        if self.current in levels:
            db = levels[self.current]
            self.meter.set_db(db)
            if db > -0.5:
                self.level_text.setText(t("Peak {db} dBFS - CLIPPING: lower capture volume or boost", db=f"{db:.1f}"))
            elif db > -99:
                self.level_text.setText(t("Peak {db} dBFS", db=f"{db:.1f}"))
            else:
                self.level_text.setText(t("Silence"))

    # ------------------------------------------------------------------ ALSA
    def _card_for_device(self):
        dev = self.selected()
        states = self.controller.alsa_states
        if dev and dev.card is not None and dev.card in states:
            return dev.card
        return next(iter(states), None)

    def refresh_hw(self, states):
        card = self._card_for_device()
        st = states.get(card) if card is not None else None
        if st is None:
            self._clear_hw()
            self._hw_signature = None
            self.hw_grid.addWidget(label(t("No ALSA mixer for this device (e.g. Bluetooth/USB "
                                           "handled entirely by PipeWire)."), "Hint", wrap=True), 0, 0)
            self.jacks_label.setText("")
            return
        sig = (card, tuple((c.name, tuple(c.capabilities), c.limits) for c in st.capture_controls),
               tuple((s.name, tuple(s.items)) for s in st.selectors))
        if sig != self._hw_signature:
            self._hw_signature = sig
            self._build_hw(card, st)
        self._update_hw_values(st)
        jacks = [j for j in st.jacks if not j.phantom and "HDMI" not in j.name]
        if jacks:
            self.jacks_label.setText(t("Jack detection: ") + " · ".join(
                f"{j.name.replace(' Jack', '')}: {t('plugged in') if j.plugged else t('empty')}" for j in jacks))
        else:
            self.jacks_label.setText("")

    def _clear_hw(self):
        while self.hw_grid.count():
            item = self.hw_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.hw_widgets = {}

    def _build_hw(self, card, st):
        self._clear_hw()
        r = 0
        self.hw_grid.addWidget(label(t("Sound card {c}", c=card), "CardTitle"), r, 0, 1, 4)
        r += 1
        for sel in st.selectors:
            combo = QComboBox()
            combo.addItems(sel.items)
            combo.activated.connect(lambda _i, n=sel.name: self._hw_dirty.add(n))
            btn = QPushButton(t("Apply"))
            btn.clicked.connect(lambda _=False, s=sel.name, cb=combo, cd=card: self.apply_enum(cd, s, cb))
            self.hw_grid.addWidget(label(sel.name + " " + t("(enumerated, uses amixer cset)")), r, 0)
            self.hw_grid.addWidget(combo, r, 1, 1, 2)
            self.hw_grid.addWidget(btn, r, 3)
            self.hw_widgets[("enum", sel.name)] = combo
            r += 1
        for ctl in st.capture_controls:
            if ctl.has_volume:
                s = QSlider(Qt.Horizontal)
                s.setRange(*ctl.limits)
                val = label("")
                val.setMinimumWidth(110)
                s.valueChanged.connect(lambda v, lb=val, c_=ctl: lb.setText(self._fmt_level(c_, v)))
                s.sliderPressed.connect(lambda n=ctl.name: self._hw_dirty.add(n))
                btn = QPushButton(t("Apply"))
                btn.clicked.connect(lambda _=False, c_=ctl, sl=s, cd=card: self.apply_level(cd, c_, sl))
                self.hw_grid.addWidget(label(ctl.name), r, 0)
                self.hw_grid.addWidget(s, r, 1)
                self.hw_grid.addWidget(val, r, 2)
                self.hw_grid.addWidget(btn, r, 3)
                self.hw_widgets[("level", ctl.name)] = (s, val)
                r += 1
            if ctl.has_capture_switch and "cswitch-exclusive" not in ctl.capabilities:
                chk = QCheckBox(t("Hardware capture switch: {n}", n=ctl.name))
                chk.clicked.connect(lambda on, c_=ctl, cd=card, cb=None: self.apply_switch(cd, c_, on))
                self.hw_grid.addWidget(chk, r, 0, 1, 4)
                self.hw_widgets[("switch", ctl.name)] = chk
                r += 1
        excl = [c.name for c in st.capture_controls if "cswitch-exclusive" in c.capabilities]
        if excl:
            self.hw_grid.addWidget(label(t("Exclusive capture inputs (one at a time): {n}. Change "
                                           "them with the capture source selector above.",
                                           n=", ".join(excl)), "Hint", wrap=True), r, 0, 1, 4)
        self.hw_grid.setColumnStretch(1, 1)

    @staticmethod
    def _fmt_level(ctl, v):
        top = ctl.limits[1] if ctl.limits else 0
        return f"{v} / {top}"

    def _update_hw_values(self, st):
        for sel in st.selectors:
            combo = self.hw_widgets.get(("enum", sel.name))
            if combo is not None and sel.name not in self._hw_dirty:
                combo.setCurrentIndex(max(0, sel.current_index))
        for ctl in st.capture_controls:
            w = self.hw_widgets.get(("level", ctl.name))
            if w and ctl.name not in self._hw_dirty and ctl.raw_value is not None:
                s, val = w
                s.blockSignals(True)
                s.setValue(ctl.raw_value)
                s.blockSignals(False)
                db = f"  ({list(ctl.db.values())[0]:+.1f} dB)" if ctl.db else ""
                val.setText(self._fmt_level(ctl, ctl.raw_value) + db)
            chk = self.hw_widgets.get(("switch", ctl.name))
            if chk is not None and ctl.switch_on is not None:
                chk.setChecked(ctl.switch_on)

    def _state(self, card):
        return self.controller.alsa_states.get(card)

    def apply_enum(self, card, name, combo):
        self._hw_dirty.discard(name)
        st = self._state(card)
        sel = next((s for s in st.selectors if s.name == name), None) if st else None
        item = combo.currentText()
        if sel is None or item == sel.current:
            return
        warning, ack = "", ""
        if item.lower() != "internal mic":
            warning = t(AMP_WARNING)
            ack = t("I confirm only a microphone, or a properly attenuated line-level signal, is "
                    "connected - NOT an amplifier speaker output.")
        if not confirm_change(self, t("Change ALSA capture source"),
                              t("Set '{n}' on card {c} from '{a}' to '{b}'. PipeWire's port "
                                "selection above is normally preferred.", n=name, c=card,
                                a=sel.current, b=item),
                              [AlsaBackend.describe_enum(card, name, item, sel.items.index(item))],
                              warning, ack):
            combo.setCurrentIndex(max(0, sel.current_index))
            return
        show_result(self, self.controller.alsa.set_enum(card, name, item, sel))
        self.controller.refresh_now()

    def apply_level(self, card, ctl, slider):
        self._hw_dirty.discard(ctl.name)
        raw = slider.value()
        warning = ""
        if "boost" in ctl.name.lower() and ctl.limits and raw > ctl.raw_value:
            warning = t("Raising mic boost increases sensitivity a lot (+10 dB or more per step). "
                        "Never use boost with line-level or amplifier signals.")
        if not confirm_change(self, t("Change hardware level"),
                              t("Set '{n}' on card {c} to {v} (currently {o}).", n=ctl.name, c=card,
                                v=raw, o=ctl.raw_value), [AlsaBackend.describe_level(card, ctl, raw)],
                              warning):
            self.refresh_hw(self.controller.alsa_states)
            return
        show_result(self, self.controller.alsa.set_level(card, ctl, raw))
        self.controller.refresh_now()

    def apply_switch(self, card, ctl, on):
        if not confirm_change(self, t("Change hardware capture switch"),
                              t("Turn '{n}' capture {s} on card {c}?", n=ctl.name,
                                s=t("ON") if on else t("OFF"), c=card),
                              [AlsaBackend.describe_switch(card, ctl, on)]):
            self.refresh_hw(self.controller.alsa_states)
            return
        show_result(self, self.controller.alsa.set_capture_switch(card, ctl, on))
        self.controller.refresh_now()

    # ------------------------------------------------------------------ recording
    def record(self):
        dev = self.selected()
        if not dev:
            return
        secs = self.spin.value()
        self.controller.settings.record_seconds = secs
        err = self.controller.recorder.record(dev.name, secs)
        if err:
            self.rec_result.setText(t("Could not start recording: {e}", e=err))
            return
        self.progress.setRange(0, 0)
        self.rec_result.setText(t("Recording {s} seconds from '{d}'… speak now.", s=secs, d=dev.description))

    def play(self):
        path = self._last_path
        if path is None:
            files = sorted(recordings_dir().glob("*.wav"), key=lambda p: p.stat().st_mtime) \
                if recordings_dir().exists() else []
            path = files[-1] if files else None
        if path is None:
            self.rec_result.setText(t("No recording to play yet."))
            return
        err = self.controller.recorder.play(path)
        if err:
            self.rec_result.setText(err)

    def _rec_state(self, state):
        busy = state != "idle"
        self.btn_rec.setEnabled(not busy and self.selected() is not None)
        self.btn_play.setEnabled(not busy)
        self.btn_stop.setEnabled(busy)
        if not busy:
            self.progress.setRange(0, 1)
            self.progress.setValue(0)
        elif state == "playing":
            self.progress.setRange(0, 0)

    def _rec_done(self, path, err):
        if err:
            self.rec_result.setText(t("Recording/playback problem: {e}", e=err))
            return
        if self.controller.recorder.path and str(self.controller.recorder.path) == path \
                and path.endswith(".wav") and "test-" in Path(path).name:
            self._last_path = Path(path)
            try:
                a = analyze_wav(path)
                self.rec_result.setText(
                    t("Saved {f} · {s}s · peak {p} dBFS · RMS {r} dBFS", f=Path(path).name,
                      s=f"{a.seconds:.1f}", p=f"{a.peak_db:.1f}", r=f"{a.rms_db:.1f}")
                    + "\n" + t(a.verdict()))
            except Exception as exc:
                self.rec_result.setText(t("Could not analyse the recording: {e}", e=exc))

    def open_folder(self):
        d = recordings_dir()
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    def on_shown(self):
        if self.current:
            self.controller.want_probe(self.current, True)
