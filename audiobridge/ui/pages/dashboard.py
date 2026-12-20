from __future__ import annotations

import time

from PySide6.QtWidgets import QGridLayout, QListWidget, QPushButton

from ...core.models import DISCONNECTED
from ..i18n import t
from ..widgets import Card, LevelMeter, StatusBadge, label, notice, row
from .base import Page


def device_alerts(controller) -> list:
    """Plain-language warnings derived from the current state."""
    snap = controller.snapshot
    alerts = []
    if not snap.ok:
        if snap.error:
            alerts.append(("Danger", t("Sound server problem: {e}", e=snap.error)))
        return alerts
    src = snap.find(snap.default_source)
    if not snap.inputs():
        alerts.append(("Danger", t("No microphone or input device is visible to PipeWire.")))
    if src and src.mute:
        alerts.append(("Warning", t("The default input '{d}' is muted - applications record silence.",
                                    d=src.description)))
    if src and not src.available:
        alerts.append(("Warning", t("The default input's jack reports nothing plugged in.")))
    for card, st in controller.alsa_states.items():
        cap = st.control("Capture")
        if cap and cap.switch_on is False:
            alerts.append(("Warning", t("ALSA 'Capture' switch is OFF on card {c} - recording is "
                                        "disabled in hardware.", c=card)))
        boosts = [c for c in st.capture_controls if "Boost" in c.name and c.limits
                  and c.raw_value is not None and c.raw_value >= c.limits[1] and c.limits[1] > 0]
        if cap and cap.limits and cap.raw_value is not None and cap.raw_value >= cap.limits[1] and boosts:
            alerts.append(("Warning", t("Capture gain is at maximum with mic boost enabled on card "
                                        "{c}. This often causes clipping/distortion - consider "
                                        "lowering Capture volume or boost.", c=card)))
    for st in controller.monitor.statuses():
        if st.status == DISCONNECTED and not st.is_monitor:
            alerts.append(("Warning", t("Input device disconnected: {d}", d=st.description or st.name)))
    return alerts


class DashboardPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Dashboard"),
                         t("Live overview of your audio devices. Status refreshes automatically."))
        c = controller
        if not c.settings.safety_acknowledged:
            banner = notice(t("<b>Amplifier safety:</b> your amplifier is connected through the 3.5 mm "
                              "jack. Never connect a SPEAKER OUT to the computer. Read the Audio "
                              "Safety guide before changing inputs."), "Danger")
            btn = QPushButton(t("Open safety guide"))
            btn.clicked.connect(lambda: self.navigate.emit("safety"))
            self.body.addWidget(banner)
            self.body.addLayout(row(btn, None))

        grid = QGridLayout()
        grid.setSpacing(14)
        self.server_card = Card(t("Sound server"))
        self.server_value = self.server_card.add(label("—", "CardValue", wrap=True))
        self.server_hint = self.server_card.add(label("", "Hint", wrap=True))

        self.out_card = Card(t("Default output"))
        self.out_value = self.out_card.add(label("—", "CardValue", wrap=True))
        self.out_hint = self.out_card.add(label("", "Hint", wrap=True))

        self.in_card = Card(t("Default input"))
        self.in_value = self.in_card.add(label("—", "CardValue", wrap=True))
        self.in_badge = StatusBadge()
        self.in_card.add_layout(row(self.in_badge, None))
        self.in_hint = self.in_card.add(label("", "Hint", wrap=True))

        self.level_card = Card(t("Input signal (default input)"))
        self.meter = self.level_card.add(LevelMeter(height=22))
        self.level_text = self.level_card.add(label("—", "Hint"))

        self.count_card = Card(t("Devices"))
        self.count_value = self.count_card.add(label("—", "CardValue", wrap=True))
        self.count_hint = self.count_card.add(label("", "Hint", wrap=True))

        self.capture_card = Card(t("ALSA capture source"))
        self.capture_value = self.capture_card.add(label("—", "CardValue", wrap=True))
        self.capture_hint = self.capture_card.add(label("", "Hint", wrap=True))

        for i, card in enumerate([self.server_card, self.out_card, self.in_card,
                                  self.level_card, self.count_card, self.capture_card]):
            grid.addWidget(card, i // 3, i % 3)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        self.body.addLayout(grid)

        self.alert_card = Card(t("Alerts"))
        self.alert_box = self.alert_card.layout_
        self.alert_widgets = []
        self.body.addWidget(self.alert_card)

        ev_card = Card(t("Recent connection events"))
        self.events = QListWidget()
        self.events.setObjectName("EventList")
        self.events.setMaximumHeight(170)
        ev_card.add(self.events)
        self.body.addWidget(ev_card)
        self.finish()

        c.snapshot_changed.connect(self.refresh)
        c.alsa_changed.connect(lambda *_: self.refresh(c.snapshot))
        c.levels.connect(self.on_levels)
        c.events.connect(lambda *_: self.refresh_events())

    def refresh(self, snap):
        c = self.controller
        if snap.ok:
            self.server_value.setText(t("Running"))
            self.server_hint.setText(snap.server_name)
        else:
            self.server_value.setText(t("Not reachable"))
            self.server_hint.setText(snap.error)
        sink = snap.find(snap.default_sink)
        if sink:
            self.out_value.setText(sink.display_name)
            self.out_hint.setText(t("Volume {v}%", v=sink.volume_percent) + (" · " + t("MUTED") if sink.mute else "")
                                  + " · " + t(sink.state.title()))
        else:
            self.out_value.setText(t("None"))
            self.out_hint.setText("")
        src = snap.find(snap.default_source)
        if src:
            self.in_value.setText(src.display_name)
            st = c.monitor.get(src.name)
            self.in_badge.set_status(st.status if st else "UNKNOWN")
            self.in_hint.setText(t("Volume {v}%", v=src.volume_percent) + (" · " + t("MUTED") if src.mute else "")
                                 + (" · " + st.note if st and st.note else ""))
        else:
            self.in_value.setText(t("None"))
            self.in_badge.set_status("DISCONNECTED")
            self.in_hint.setText("")
        disc = sum(1 for s in c.monitor.statuses() if not s.present)
        self.count_value.setText(t("{p} playback · {r} recording", p=len(snap.sinks), r=len(snap.inputs())))
        self.count_hint.setText(t("{m} monitor source(s) · {d} disconnected", m=len(snap.sources) - len(snap.inputs()), d=disc))
        sels = [(card, s) for card, st in c.alsa_states.items() for s in st.selectors]
        if sels:
            card, sel = sels[0]
            self.capture_value.setText(sel.current or "—")
            self.capture_hint.setText(t("'{n}' on card {c} · options: {o}", n=sel.name, c=card, o=", ".join(sel.items)))
        else:
            self.capture_value.setText(t("No selector"))
            self.capture_hint.setText(t("This hardware has no enumerated capture-source control."))
        self.refresh_alerts()
        self.refresh_events()

    def refresh_alerts(self):
        alerts = device_alerts(self.controller)
        if alerts == getattr(self, "_last_alerts", None):
            return
        self._last_alerts = alerts
        for w in self.alert_widgets:
            w.deleteLater()
        self.alert_widgets = []
        if not alerts:
            alerts = [("InfoBox", t("No problems detected."))]
        for kind, text in alerts:
            w = notice(text, kind)
            self.alert_box.addWidget(w)
            self.alert_widgets.append(w)

    def refresh_events(self):
        log = self.controller.event_log[-30:]
        if self.events.count() and len(log) == getattr(self, "_ev_count", -1):
            return
        self._ev_count = len(log)
        self.events.clear()
        if not log:
            self.events.addItem(t("No connection changes since the app started."))
        for ev in reversed(log):
            self.events.addItem(f"{time.strftime('%H:%M:%S', time.localtime(ev.timestamp))}  {ev.message()}")

    def on_levels(self, levels: dict):
        src = self.controller.snapshot.default_source
        if src in levels:
            db = levels[src]
            self.meter.set_db(db)
            self.level_text.setText(t("Peak {db} dBFS", db=f"{db:.1f}") if db > -99 else t("Silence"))
