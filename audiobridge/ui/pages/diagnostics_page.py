from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QFileDialog, QGridLayout, QPlainTextEdit, QPushButton

from ...core.config import append_history, state_dir
from ...core.diagnostics import ERROR, OK, WARN, Diagnostics
from ..i18n import t
from ..theme import palette
from ..widgets import Card, current_theme, label, notice, row
from .base import Page


class _Signals(QObject):
    done = Signal(str, object)      # key, DiagnosticReport


class _Job(QRunnable):
    def __init__(self, diag, key, signals):
        super().__init__()
        self.diag, self.key, self.signals = diag, key, signals

    def run(self):
        self.signals.done.emit(self.key, self.diag.run_check(self.key))


class DiagnosticsPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Audio Diagnostics"),
                         t("Read-only checks of your audio system. Results can be copied and are "
                           "saved to the diagnostics history."))
        self.diag = Diagnostics(controller.runner)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)          # run checks one after another
        self.signals = _Signals()
        self.signals.done.connect(self._done)
        self.pending = 0
        self.buttons = []

        self.body.addWidget(notice(t("All checks only read information. 'Test audio recording' records "
                                     "3 seconds from the default input into the app's own folder - it "
                                     "changes no settings."), "InfoBox"))
        card = Card(t("Checks"))
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, (key, title) in enumerate(Diagnostics.CHECKS):
            b = QPushButton(t(title))
            b.clicked.connect(lambda _=False, k=key: self.run([k]))
            grid.addWidget(b, i // 4, i % 4)
            self.buttons.append(b)
        card.add_layout(grid)
        self.btn_all = QPushButton(t("Run all checks"))
        self.btn_all.setObjectName("Primary")
        self.btn_all.clicked.connect(lambda: self.run([k for k, _ in Diagnostics.CHECKS]))
        self.summary = label("", wrap=True)
        card.add_layout(row(self.btn_all, self.summary, None))
        self.body.addWidget(card)

        out = Card(t("Diagnostic output (copyable)"))
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setMinimumHeight(360)
        self.text.setPlaceholderText(t("Run a check to see results here."))
        out.add(self.text, 1)
        b_copy = QPushButton(t("Copy all"))
        b_copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.text.toPlainText()))
        b_clear = QPushButton(t("Clear"))
        b_clear.clicked.connect(self.text.clear)
        b_save = QPushButton(t("Save report…"))
        b_save.clicked.connect(self._save)
        b_hist = QPushButton(t("Open history and logs folder"))
        b_hist.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(state_dir()))))
        out.add_layout(row(b_copy, b_clear, b_save, None, b_hist))
        self.body.addWidget(out, 1)

    def run(self, keys):
        for b in self.buttons + [self.btn_all]:
            b.setEnabled(False)
        self.pending = len(keys)
        self.worst = OK
        self.summary.setText(t("Running {n} check(s)…", n=len(keys)))
        for k in keys:
            self.pool.start(_Job(self.diag, k, self.signals))

    def _done(self, key, report):
        text = report.as_text()
        self.text.appendPlainText(text)
        append_history(report.title, text)
        order = {OK: 0, "info": 0, WARN: 1, ERROR: 2}
        if order.get(report.worst, 0) > order.get(self.worst, 0):
            self.worst = report.worst
        self.pending -= 1
        if self.pending <= 0:
            for b in self.buttons + [self.btn_all]:
                b.setEnabled(True)
            p = palette(current_theme())
            msg, color = {OK: (t("All checks passed."), p["ok"]),
                          WARN: (t("Finished with warnings - see [WARN] lines."), p["warn"]),
                          ERROR: (t("Problems found - see [FAIL] lines."), p["err"])}[self.worst]
            self.summary.setText(msg)
            self.summary.setStyleSheet(f"color: {color}; font-weight: 600; background: transparent;")

    def _save(self):
        path, _ = QFileDialog.getSaveFileName(self, t("Save diagnostic report"),
                                              "audiobridge-diagnostics.txt", "Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.text.toPlainText())
