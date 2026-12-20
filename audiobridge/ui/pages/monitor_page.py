from __future__ import annotations

import time

from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDoubleSpinBox, QFileDialog,
                               QHeaderView, QListWidget, QPushButton, QTableWidget,
                               QTableWidgetItem)

from ..i18n import t
from ..widgets import Card, LevelMeter, StatusBadge, label, notice, row
from .base import Page


class MonitorPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Connection Monitor"),
                         t("Continuously watches every recording device. Availability (is the "
                           "device there?) and signal (is audio arriving?) are shown separately."))
        c = controller
        self.body.addWidget(notice(t(
            "<b>CONNECTED</b> - device present, signal not measured or still measuring · "
            "<b>ACTIVE</b> - audio above the threshold · <b>NO SIGNAL</b> - device present but "
            "silent (muted, wrong jack, source turned off) · <b>DISCONNECTED</b> - device removed "
            "or jack unplugged."), "InfoBox"))

        card = Card(t("Recording devices"))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([t("Status"), t("Device"), t("Level"), t("Peak"),
                                              t("Last seen"), t("Details")])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setShowGrid(False)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Fixed)
        self.table.setColumnWidth(2, 200)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setMinimumHeight(170)
        card.add(self.table)
        self.body.addWidget(card)
        self._rows: list = []

        opt = Card(t("Monitoring options"))
        self.chk_notify = QCheckBox(t("Desktop notification when an input disconnects or reconnects"))
        self.chk_notify.setChecked(c.settings.notifications)
        self.chk_notify.toggled.connect(self._opt_changed)
        self.chk_probe = QCheckBox(t("Measure the signal on every input (needed for NO SIGNAL / ACTIVE)"))
        self.chk_probe.setChecked(c.settings.signal_probe)
        self.chk_probe.toggled.connect(self._opt_changed)
        self.thr = QDoubleSpinBox()
        self.thr.setRange(-90, -10)
        self.thr.setSuffix(" dBFS")
        self.thr.setValue(c.settings.signal_threshold_db)
        self.thr.valueChanged.connect(self._opt_changed)
        self.hold = QDoubleSpinBox()
        self.hold.setRange(1, 60)
        self.hold.setSuffix(" s")
        self.hold.setValue(c.settings.no_signal_after)
        self.hold.valueChanged.connect(self._opt_changed)
        btn_test = QPushButton(t("Send test notification"))
        btn_test.clicked.connect(lambda: c.notify(t("Test notification from AudioBridge Manager")))
        opt.add(self.chk_notify)
        opt.add(self.chk_probe)
        opt.add_layout(row(label(t("Signal threshold")), self.thr, label(t("NO SIGNAL after")),
                           self.hold, None, btn_test))
        self.body.addWidget(opt)

        ev = Card(t("Event log"))
        self.events = QListWidget()
        self.events.setObjectName("EventList")
        self.events.setMinimumHeight(160)
        ev.add(self.events)
        b_clear = QPushButton(t("Clear"))
        b_clear.clicked.connect(self._clear)
        b_save = QPushButton(t("Save log…"))
        b_save.clicked.connect(self._save)
        ev.add_layout(row(b_clear, b_save, None))
        self.body.addWidget(ev)
        self.finish()

        c.monitor_updated.connect(self.refresh)
        c.levels.connect(self.on_levels)
        c.events.connect(self.add_events)

    def _opt_changed(self, *_):
        s = self.controller.settings
        s.notifications = self.chk_notify.isChecked()
        s.signal_probe = self.chk_probe.isChecked()
        s.signal_threshold_db = self.thr.value()
        s.no_signal_after = self.hold.value()
        s.save()
        self.controller.apply_settings()

    def refresh(self, monitor):
        statuses = monitor.statuses()
        names = [s.name for s in statuses]
        if names != self._rows:
            self._rows = names
            self.table.setRowCount(len(statuses))
            for r, st in enumerate(statuses):
                self.table.setCellWidget(r, 0, StatusBadge(st.status))
                m = LevelMeter(height=14, show_scale=False)
                self.table.setCellWidget(r, 2, m)
        now = time.time()
        for r, st in enumerate(statuses):
            badge = self.table.cellWidget(r, 0)
            if badge.status != st.status:
                badge.set_status(st.status)
            name = (st.description or st.name) + ("  ★" if st.is_default else "")
            self._set(r, 1, name, st.name)
            meter = self.table.cellWidget(r, 2)
            meter.set_active(st.present)
            self._set(r, 3, "—" if st.level_db is None or st.level_db <= -99 else f"{st.level_db:.0f} dB")
            ago = now - st.last_seen if st.last_seen else None
            self._set(r, 4, t("now") if ago is not None and ago < 5 else
                      (time.strftime("%H:%M:%S", time.localtime(st.last_seen)) if st.last_seen else "—"))
            details = ", ".join(x for x in (t(st.note) if st.note else "", t("muted") if st.muted else "",
                                            st.port) if x)
            self._set(r, 5, details)

    def _set(self, r, col, text, tip=""):
        item = self.table.item(r, col)
        if item is None:
            item = QTableWidgetItem()
            self.table.setItem(r, col, item)
        if item.text() != text:
            item.setText(text)
        if tip:
            item.setToolTip(tip)

    def on_levels(self, levels):
        for r, name in enumerate(self._rows):
            if name in levels:
                m = self.table.cellWidget(r, 2)
                if m:
                    m.set_db(levels[name])

    def add_events(self, evs):
        for ev in evs:
            self.events.insertItem(0, f"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ev.timestamp))}"
                                      f"  {t(ev.kind.upper())}  {ev.description or ev.name}")

    def _clear(self):
        self.events.clear()

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, t("Save event log"), "audiobridge-events.txt",
                                              "Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                for i in range(self.events.count()):
                    fh.write(self.events.item(i).text() + "\n")

    def on_shown(self):
        if self.events.count() == 0:
            self.add_events(self.controller.event_log)
