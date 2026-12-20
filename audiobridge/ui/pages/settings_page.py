from __future__ import annotations

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QPushButton

from ...core.config import config_dir, state_dir, status_file_path
from ..i18n import LANGUAGES, t
from ..widgets import Card, label, row
from .base import Page


class SettingsPage(Page):
    appearance_changed = Signal()     # theme or language -> main window rebuild

    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Settings"), t("Appearance, language and monitoring options."))
        s = controller.settings

        app = Card(t("Appearance"))
        form = QFormLayout()
        self.theme = QComboBox()
        self.theme.addItem(t("Dark"), "dark")
        self.theme.addItem(t("Light"), "light")
        self.theme.setCurrentIndex(0 if s.theme == "dark" else 1)
        self.lang = QComboBox()
        for code, name in LANGUAGES.items():
            self.lang.addItem(name, code)
        self.lang.setCurrentIndex(list(LANGUAGES).index(s.language))
        form.addRow(t("Theme"), self.theme)
        form.addRow(t("Language"), self.lang)
        app.add_layout(form)
        self.theme.currentIndexChanged.connect(self._appearance)
        self.lang.currentIndexChanged.connect(self._appearance)
        self.body.addWidget(app)

        mon = Card(t("Monitoring"))
        form2 = QFormLayout()
        self.refresh = QDoubleSpinBox()
        self.refresh.setRange(1, 10)
        self.refresh.setSingleStep(0.5)
        self.refresh.setSuffix(" s")
        self.refresh.setValue(s.refresh_seconds)
        self.refresh.valueChanged.connect(self._changed)
        form2.addRow(t("Refresh interval"), self.refresh)
        self.monitors = QCheckBox(t("Treat monitor sources (output loopbacks) as inputs"))
        self.monitors.setChecked(s.include_monitor_sources)
        self.monitors.toggled.connect(self._changed)
        form2.addRow("", self.monitors)
        self.obs = QCheckBox(t("Write status file for the OBS script (enables [NO SIGNAL] in OBS)"))
        self.obs.setChecked(s.write_obs_status)
        self.obs.toggled.connect(self._changed)
        form2.addRow("", self.obs)
        mon.add_layout(form2)
        mon.add(label(t("Notification and signal-threshold options are on the Connection Monitor page."),
                      "Hint", wrap=True))
        self.body.addWidget(mon)

        files = Card(t("Files"))
        files.add(label(t("Settings: {p}", p=str(config_dir() / 'settings.json')), "Hint", selectable=True))
        files.add(label(t("Log and diagnostics history: {p}", p=str(state_dir())), "Hint", selectable=True))
        files.add(label(t("OBS status file: {p}", p=str(status_file_path())), "Hint", selectable=True))
        b1 = QPushButton(t("Open log folder"))
        b1.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(state_dir()))))
        files.add_layout(row(b1, None))
        self.body.addWidget(files)
        self.finish()

    def _changed(self, *_):
        s = self.controller.settings
        s.refresh_seconds = self.refresh.value()
        s.include_monitor_sources = self.monitors.isChecked()
        s.write_obs_status = self.obs.isChecked()
        s.save()
        self.controller.apply_settings()

    def _appearance(self, *_):
        s = self.controller.settings
        s.theme = self.theme.currentData()
        s.language = self.lang.currentData()
        s.save()
        self.appearance_changed.emit()
