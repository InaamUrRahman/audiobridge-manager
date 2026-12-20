from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QHeaderView, QPushButton,
                               QTableWidget, QTableWidgetItem)

from ...core.models import (ACTIVE, CONNECTED, DISCONNECTED, SINK, SOURCE, AudioDevice)
from ...core.pulse import PulseBackend
from ..i18n import t
from ..theme import palette, status_color
from ..widgets import Card, confirm_change, current_theme, label, row, show_result
from .base import Page

COLS = ["Status", "Name", "Type", "State", "Default", "Volume", "Device ID"]


class DeviceTable(QTableWidget):
    def __init__(self):
        super().__init__(0, len(COLS))
        self.setHorizontalHeaderLabels([t(c) for c in COLS])
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        self.setAlternatingRowColors(False)
        hh = self.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(6, QHeaderView.Interactive)
        self.setColumnWidth(6, 300)
        self.setWordWrap(False)
        self.setMinimumHeight(150)

    def selected_name(self):
        rows = self.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.item(rows[0].row(), 6)
        return item.text() if item else None

    def fill(self, entries):
        """entries: list of (status, AudioDevice-or-None, name, description)."""
        keep = self.selected_name()
        p = palette(current_theme())
        self.setRowCount(len(entries))
        for r, (status, dev, name, desc) in enumerate(entries):
            if dev is None:
                vals = [t(status), desc or name, "—", t("Removed"), "", "", name]
                bg = p["row_err"]
            else:
                vals = [t(status), dev.display_name, t(dev.device_type), t(dev.state.title()),
                        "★ " + t("Default") if dev.is_default else "",
                        (t("Muted") if dev.mute else f"{dev.volume_percent}%"), dev.name]
                if not dev.available:
                    bg = p["row_err"]
                elif dev.running:
                    bg = p["row_ok"]
                else:
                    bg = p["row_idle"]
            for col, text in enumerate(vals):
                item = QTableWidgetItem(text)
                item.setBackground(QBrush(QColor(bg)))
                if col == 0:
                    item.setForeground(QBrush(QColor(status_color(current_theme(), status))))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                if col == 4 and text:
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                if dev is not None and dev.is_default and col == 1:
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                item.setToolTip(name)
                self.setItem(r, col, item)
            if name == keep:
                self.selectRow(r)


class DevicesPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Audio Devices"),
                         t("All playback and recording devices known to PipeWire. Green rows are "
                           "active, red rows are unplugged or removed. Refreshes every few seconds."))
        self.known_sinks: dict = {}

        out_card = Card(t("Playback devices"))
        self.sinks = DeviceTable()
        out_card.add(self.sinks)
        self.btn_sink_default = QPushButton(t("Set as default output"))
        self.btn_sink_default.clicked.connect(lambda: self.set_default(SINK))
        out_card.add_layout(row(self.btn_sink_default, None))
        self.body.addWidget(out_card)

        in_card = Card(t("Recording devices"))
        self.sources = DeviceTable()
        in_card.add(self.sources)
        self.show_monitors = QCheckBox(t("Show monitor sources (loopback of outputs)"))
        self.show_monitors.toggled.connect(lambda *_: self.refresh(controller.snapshot))
        self.btn_src_default = QPushButton(t("Set as default input"))
        self.btn_src_default.clicked.connect(lambda: self.set_default(SOURCE))
        in_card.add_layout(row(self.btn_src_default, None, self.show_monitors))
        self.body.addWidget(in_card)
        self.body.addWidget(label(t("Status meanings: ACTIVE = audio signal detected, CONNECTED = "
                                    "present but signal not measured, NO SIGNAL = present but "
                                    "silent, DISCONNECTED = removed or unplugged."), "Hint", wrap=True))
        self.finish()
        controller.monitor_updated.connect(lambda *_: self.refresh(controller.snapshot))

    def refresh(self, snap):
        if not snap.ok:
            return
        mon = self.controller.monitor
        sink_entries = []
        for d in snap.sinks:
            self.known_sinks[d.name] = d.description
            status = DISCONNECTED if not d.available else (ACTIVE if d.running else CONNECTED)
            sink_entries.append((status, d, d.name, d.description))
        present = {d.name for d in snap.sinks}
        for name, desc in self.known_sinks.items():
            if name not in present:
                sink_entries.append((DISCONNECTED, None, name, desc))
        self.sinks.fill(sink_entries)

        src_entries = []
        show_mon = self.show_monitors.isChecked()
        for d in snap.sources:
            if d.is_monitor and not show_mon:
                continue
            st = mon.get(d.name)
            status = st.status if st else (DISCONNECTED if not d.available else CONNECTED)
            src_entries.append((status, d, d.name, d.description))
        current = {d.name for d in snap.sources}
        for st in mon.statuses():
            if st.name not in current:
                src_entries.append((DISCONNECTED, None, st.name, st.description))
        self.sources.fill(src_entries)

    def set_default(self, kind):
        table = self.sinks if kind == SINK else self.sources
        name = table.selected_name()
        snap = self.controller.snapshot
        dev = snap.find(name, kind) if name else None
        if dev is None:
            return
        if dev.is_default:
            return
        what = t("output") if kind == SINK else t("input")
        warning = ""
        if kind == SINK:
            warning = t("If this output feeds your amplifier, turn the amplifier volume DOWN first. "
                        "Switching outputs can change the level that reaches it.")
        if not confirm_change(self, t("Change default {w}", w=what),
                              t("Make '{d}' the default {w} for all applications?",
                                d=dev.display_name, w=what),
                              [PulseBackend.describe_command(kind, "default", dev.name)], warning):
            return
        res = self.controller.pulse.set_default(kind, dev.name)
        show_result(self, res)
        self.controller.refresh_now()
