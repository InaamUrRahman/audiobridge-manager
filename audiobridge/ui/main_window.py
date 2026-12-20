from __future__ import annotations

import time

from PySide6.QtCore import QByteArray, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QMainWindow, QStackedWidget, QVBoxLayout, QWidget)

from .. import APP_NAME, __version__
from .i18n import t
from .pages.dashboard import DashboardPage
from .pages.devices import DevicesPage
from .pages.diagnostics_page import DiagnosticsPage
from .pages.input_page import InputPage
from .pages.monitor_page import MonitorPage
from .pages.obs_page import ObsPage
from .pages.output_page import OutputPage
from .pages.safety_page import SafetyPage
from .pages.settings_page import SettingsPage

NAV = [
    ("dashboard", "Dashboard", "go-home", DashboardPage),
    ("devices", "Audio Devices", "audio-card", DevicesPage),
    ("input", "Input Manager", "audio-input-microphone", InputPage),
    ("output", "Output Manager", "audio-speakers", OutputPage),
    ("monitor", "Connection Monitor", "network-transmit-receive", MonitorPage),
    ("diagnostics", "Diagnostics", "utilities-system-monitor", DiagnosticsPage),
    ("obs", "OBS Integration", "media-record", ObsPage),
    ("safety", "Audio Safety", "dialog-warning", SafetyPage),
    ("settings", "Settings", "preferences-system", SettingsPage),
]


class MainWindow(QMainWindow):
    rebuild_requested = Signal()

    def __init__(self, controller, start_page: str = "dashboard"):
        super().__init__()
        self.controller = controller
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon.fromTheme("audio-card"))
        self.setMinimumSize(980, 640)

        root = QWidget()
        lay = QHBoxLayout(root)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(232)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 12)
        title = QLabel(APP_NAME)
        title.setObjectName("AppTitle")
        sub = QLabel(t("Audio device manager · v{v}", v=__version__))
        sub.setObjectName("AppSubtitle")
        sl.addWidget(title)
        sl.addWidget(sub)
        self.nav = QListWidget()
        self.nav.setIconSize(self.nav.iconSize())
        sl.addWidget(self.nav, 1)
        self.server_lbl = QLabel("")
        self.server_lbl.setObjectName("AppSubtitle")
        self.server_lbl.setWordWrap(True)
        sl.addWidget(self.server_lbl)
        lay.addWidget(side)

        self.stack = QStackedWidget()
        lay.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.pages = {}
        for key, title_en, icon, cls in NAV:
            page = cls(controller)
            page.navigate.connect(self.show_page)
            self.pages[key] = page
            self.stack.addWidget(page)
            item = QListWidgetItem(QIcon.fromTheme(icon), t(title_en))
            item.setData(Qt.UserRole, key)
            self.nav.addItem(item)
        self.pages["settings"].appearance_changed.connect(self.rebuild_requested)
        self.nav.currentRowChanged.connect(self._nav_changed)

        self.status = self.statusBar()
        self.status_lbl = QLabel("")
        self.status.addWidget(self.status_lbl, 1)
        controller.snapshot_changed.connect(self._status)

        if controller.settings.window_geometry:
            self.restoreGeometry(QByteArray.fromBase64(controller.settings.window_geometry.encode()))
        else:
            self.resize(1180, 800)
        self.show_page(start_page)
        if controller.snapshot.timestamp:
            # Rebuilt window (theme/language change): fill pages immediately.
            controller.snapshot_changed.emit(controller.snapshot)
            controller.alsa_changed.emit(controller.alsa_states)
            controller.monitor_updated.emit(controller.monitor)

    def current_key(self) -> str:
        item = self.nav.currentItem()
        return item.data(Qt.UserRole) if item else "dashboard"

    def show_page(self, key: str):
        keys = [k for k, *_ in NAV]
        if key in keys:
            self.nav.setCurrentRow(keys.index(key))

    def _nav_changed(self, idx):
        if idx < 0:
            return
        old = self.stack.currentWidget()
        if old is not None and hasattr(old, "on_hidden"):
            old.on_hidden()
        self.stack.setCurrentIndex(idx)
        self.stack.currentWidget().on_shown()

    def _status(self, snap):
        stamp = time.strftime("%H:%M:%S", time.localtime(snap.timestamp)) if snap.timestamp else "—"
        if snap.ok:
            self.status_lbl.setText(t("Last refresh {t} · {s} · read-only until you confirm a change",
                                      t=stamp, s=snap.server_name))
            self.server_lbl.setText("● " + t("Sound server running"))
        else:
            self.status_lbl.setText(t("Last refresh {t} · ERROR: {e}", t=stamp, e=snap.error))
            self.server_lbl.setText("● " + t("Sound server not reachable"))

    def closeEvent(self, ev):
        self.controller.settings.window_geometry = bytes(self.saveGeometry().toBase64()).decode()
        self.controller.settings.save()
        super().closeEvent(ev)
