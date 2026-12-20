from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QPushButton, QSlider

from ...core.config import state_dir
from ...core.models import ACTIVE, CONNECTED, DISCONNECTED, SINK
from ...core.pulse import PulseBackend
from ...core.tone import write_test_tone
from ..i18n import t
from ..texts import AMP_OUT_WARNING
from ..widgets import (Card, LevelMeter, StatusBadge, confirm_change, label, notice, row,
                       show_result)
from .base import Page



def is_jack_output(port: str) -> bool:
    low = port.lower()
    return "headphone" in low or "line" in low


class OutputPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Output Manager"),
                         t("Playback devices: choose the default output, port, volume and mute."))
        c = controller
        self.current = ""
        self._updating = False

        dev_card = Card(t("Output device"))
        self.combo = QComboBox()
        self.combo.setMinimumWidth(360)
        self.combo.currentIndexChanged.connect(self._combo_changed)
        self.badge = StatusBadge()
        self.btn_default = QPushButton(t("Set as default output"))
        self.btn_default.clicked.connect(self.set_default)
        dev_card.add_layout(row(self.combo, self.badge, None, self.btn_default))
        self.info = dev_card.add(label("", "Hint", wrap=True, selectable=True))
        self.body.addWidget(dev_card)

        port_card = Card(t("Output port"))
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(300)
        self.btn_port = QPushButton(t("Apply output port"))
        self.btn_port.setObjectName("Primary")
        self.btn_port.clicked.connect(self.apply_port)
        port_card.add_layout(row(self.port_combo, self.btn_port, None))
        self.port_hint = port_card.add(label("", "Hint", wrap=True))
        self.body.addWidget(port_card)

        vol_card = Card(t("Volume and playback status"))
        self.chk_mute = QCheckBox(t("Muted"))
        self.chk_mute.toggled.connect(self.toggle_mute)
        self.vol = QSlider(Qt.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.sliderReleased.connect(self.apply_volume)
        self.vol.valueChanged.connect(lambda v: self.vol_label.setText(f"{v}%"))
        self.vol_label = label("—")
        self.vol_label.setMinimumWidth(44)
        vol_card.add_layout(row(label(t("Volume")), self.vol, self.vol_label, self.chk_mute))
        self.play_status = vol_card.add(label("—", "CardValue"))
        vol_card.add(label(t("Output signal (what is being played):"), "Hint"))
        self.meter = LevelMeter(height=22)
        vol_card.add(self.meter)
        self.btn_tone = QPushButton(t("Play quiet test tone"))
        self.btn_tone.clicked.connect(self.play_tone)
        vol_card.add_layout(row(self.btn_tone, None))
        self.body.addWidget(vol_card)
        self.body.addWidget(notice(t(AMP_OUT_WARNING), "Warning"))
        self.finish()

        c.snapshot_changed.connect(self.refresh)
        c.levels.connect(self.on_levels)

    def selected(self):
        return self.controller.snapshot.find(self.current, SINK)

    def _combo_changed(self, idx):
        if self._updating or idx < 0:
            return
        self.current = self.combo.itemData(idx) or ""
        self.refresh(self.controller.snapshot, force=True)

    def refresh(self, snap, force=False):
        if not snap.ok:
            return
        names = [d.name for d in snap.sinks]
        if not self.current or self.current not in names:
            self.current = snap.default_sink if snap.default_sink in names else (names[0] if names else "")
        items = [(d.display_name + ("  ★" if d.is_default else ""), d.name) for d in snap.sinks]
        existing = [(self.combo.itemText(i), self.combo.itemData(i)) for i in range(self.combo.count())]
        self._updating = True
        if items != existing:
            self.combo.clear()
            for text, name in items:
                self.combo.addItem(text, name)
        if self.current in names:
            self.combo.setCurrentIndex(names.index(self.current))
        self._updating = False
        dev = self.selected()
        for w in (self.btn_default, self.port_combo, self.btn_port, self.vol, self.chk_mute, self.btn_tone):
            w.setEnabled(dev is not None)
        if dev is None:
            self.info.setText(t("No output device found."))
            self.badge.set_status(DISCONNECTED)
            return
        self.btn_default.setEnabled(not dev.is_default)
        mon = dev.name + ".monitor"
        self.controller.want_probe(mon if snap.find(mon) else "", True, key="output")
        self.info.setText(t("Type: {ty} · State: {st} · Device ID: {id}",
                            ty=t(dev.device_type), st=t(dev.state.title()), id=dev.name))
        status = DISCONNECTED if not dev.available else (ACTIVE if dev.running else CONNECTED)
        self.badge.set_status(status)
        ports = [(p.description + (f"  ({t('unplugged')})" if p.unplugged else ""), p.name)
                 for p in sorted(dev.ports, key=lambda p: -p.priority)]
        existing = [(self.port_combo.itemText(i), self.port_combo.itemData(i))
                    for i in range(self.port_combo.count())]
        if ports != existing:
            self.port_combo.clear()
            for text, name in ports:
                self.port_combo.addItem(text, name)
        if force or not self.port_combo.hasFocus():
            for i in range(self.port_combo.count()):
                if self.port_combo.itemData(i) == dev.active_port:
                    self.port_combo.setCurrentIndex(i)
        act = dev.active_port_obj
        self.port_hint.setText(t("Active: {p}", p=act.description) if act else
                               t("This device has no selectable ports."))
        if not dev.ports:
            self.port_combo.setEnabled(False)
            self.btn_port.setEnabled(False)
        self.chk_mute.blockSignals(True)
        self.chk_mute.setChecked(dev.mute)
        self.chk_mute.blockSignals(False)
        if not self.vol.isSliderDown():
            self.vol.blockSignals(True)
            self.vol.setValue(min(100, dev.volume_percent))
            self.vol.blockSignals(False)
            self.vol_label.setText(f"{dev.volume_percent}%")
        state_text = {"RUNNING": t("Playing (an application is sending audio)"),
                      "IDLE": t("Idle (open but nothing playing)"),
                      "SUSPENDED": t("Suspended (no application is using it)")}
        self.play_status.setText(t("Playback status: ") + state_text.get(dev.state, t(dev.state.title())))

    def on_levels(self, levels):
        mon = self.current + ".monitor"
        if mon in levels:
            self.meter.set_db(levels[mon])

    def set_default(self):
        dev = self.selected()
        if not dev:
            return
        if not confirm_change(self, t("Change default output"),
                              t("Make '{d}' the default output for all applications?", d=dev.display_name),
                              [PulseBackend.describe_command(SINK, "default", dev.name)],
                              t("If this output feeds your amplifier, turn the amplifier volume DOWN first. "
                                "Switching outputs can change the level that reaches it.")):
            return
        show_result(self, self.controller.pulse.set_default(SINK, dev.name))
        self.controller.refresh_now()

    def apply_port(self):
        dev = self.selected()
        port = self.port_combo.currentData()
        if not dev or not port or port == dev.active_port:
            return
        warning = t(AMP_OUT_WARNING) if is_jack_output(port) else ""
        pdesc = next((p.description for p in dev.ports if p.name == port), port)
        if not confirm_change(self, t("Change output port"),
                              t("Switch '{d}' to '{p}'?", d=dev.description, p=pdesc),
                              [PulseBackend.describe_command(SINK, "port", dev.name, port)], warning):
            self.refresh(self.controller.snapshot, force=True)
            return
        show_result(self, self.controller.pulse.set_port(SINK, dev.name, port))
        self.controller.refresh_now()

    def toggle_mute(self, mute):
        dev = self.selected()
        if dev:
            show_result(self, self.controller.pulse.set_mute(SINK, dev.name, mute))
            self.controller.refresh_now()

    def apply_volume(self):
        dev = self.selected()
        if not dev:
            return
        new = self.vol.value()
        if new > 70 and new > dev.volume_percent and is_jack_output(dev.active_port):
            if not confirm_change(self, t("Raise output volume"),
                                  t("Raise '{d}' to {v}%? The headphone/line jack may be connected "
                                    "to your amplifier.", d=dev.description, v=new),
                                  [PulseBackend.describe_command(SINK, "volume", dev.name, new)],
                                  t(AMP_OUT_WARNING)):
                self.refresh(self.controller.snapshot, force=True)
                return
        show_result(self, self.controller.pulse.set_volume(SINK, dev.name, new))
        self.controller.refresh_now()

    def play_tone(self):
        dev = self.selected()
        if not dev:
            return
        if not confirm_change(self, t("Play test tone"),
                              t("Play a quiet 440 Hz tone (1.5 s, -24 dBFS) on '{d}'.", d=dev.display_name),
                              [f"pw-play --target={dev.name} test-tone.wav"],
                              t(AMP_OUT_WARNING) if is_jack_output(dev.active_port) else ""):
            return
        path = write_test_tone(state_dir() / "test-tone.wav")
        err = self.controller.recorder.play(path, dev.name)
        if err:
            self.port_hint.setText(err)
