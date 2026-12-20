"""Shared widgets used by every page."""

from __future__ import annotations

import time

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout,
                               QLabel, QMessageBox, QPlainTextEdit, QSizePolicy, QVBoxLayout,
                               QWidget)

from ..core.levels import db_to_meter
from .i18n import t
from .theme import palette, status_color

_CURRENT_THEME = {"name": "dark"}


def set_widget_theme(name: str) -> None:
    _CURRENT_THEME["name"] = name


def current_theme() -> str:
    return _CURRENT_THEME["name"]


class Card(QFrame):
    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(16, 14, 16, 14)
        self.layout_.setSpacing(8)
        if title:
            lbl = QLabel(title)
            lbl.setObjectName("CardTitle")
            self.layout_.addWidget(lbl)

    def add(self, widget, stretch=0):
        self.layout_.addWidget(widget, stretch)
        return widget

    def add_layout(self, layout):
        self.layout_.addLayout(layout)
        return layout


def label(text: str = "", obj: str = "", wrap: bool = False, selectable: bool = False) -> QLabel:
    lbl = QLabel(text)
    if obj:
        lbl.setObjectName(obj)
    lbl.setWordWrap(wrap)
    if selectable:
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return lbl


def notice(text: str, kind: str = "Warning") -> QLabel:
    """kind: Warning | Danger | InfoBox"""
    lbl = QLabel(text)
    lbl.setObjectName(kind)
    lbl.setWordWrap(True)
    lbl.setTextFormat(Qt.RichText)
    return lbl


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 4)
        lay.setSpacing(2)
        lay.addWidget(label(title, "PageTitle"))
        if subtitle:
            lay.addWidget(label(subtitle, "PageSubtitle", wrap=True))


class StatusBadge(QLabel):
    """Coloured pill showing CONNECTED / DISCONNECTED / NO SIGNAL / ACTIVE."""

    def __init__(self, status: str = "UNKNOWN", parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumWidth(110)
        self.set_status(status)

    def set_status(self, status: str, text: str = ""):
        self.status = status
        color = status_color(current_theme(), status)
        self.setText(text or t(status))
        self.setStyleSheet(
            f"QLabel {{ color: {color}; border: 1px solid {color}; border-radius: 10px;"
            f" padding: 2px 10px; font-weight: 700; font-size: 9pt; background: transparent; }}")


class LevelMeter(QWidget):
    """Horizontal peak meter, -60..0 dBFS, with 1.5 s peak hold."""

    FLOOR = -60.0

    def __init__(self, parent=None, height: int = 18, show_scale: bool = True):
        super().__init__(parent)
        self._level = 0.0
        self._db = -100.0
        self._hold = 0.0
        self._hold_time = 0.0
        self._active = True
        self.show_scale = show_scale
        self.setMinimumHeight(height + (14 if show_scale else 0))
        self.setMinimumWidth(160)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._decay = QTimer(self)
        self._decay.timeout.connect(self._tick)
        self._decay.start(50)
        self.bar_height = height

    def set_db(self, db: float):
        self._db = db
        target = db_to_meter(db, self.FLOOR)
        if target >= self._level:
            self._level = target
        if target >= self._hold:
            self._hold = target
            self._hold_time = time.monotonic()
        self.update()

    def set_active(self, active: bool):
        self._active = active
        if not active:
            self._level = self._hold = 0.0
        self.update()

    def _tick(self):
        changed = False
        if self._level > 0:
            self._level = max(0.0, self._level - 0.04)   # smooth fall
            changed = True
        if self._hold > 0 and time.monotonic() - self._hold_time > 1.5:
            self._hold = max(0.0, self._hold - 0.03)
            changed = True
        if changed:
            self.update()

    def paintEvent(self, _ev):
        p = palette(current_theme())
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        h = self.bar_height
        rect = QRectF(0.5, 0.5, w - 1, h - 1)
        qp.setPen(QPen(QColor(p["border"])))
        qp.setBrush(QColor(p["surface2"]))
        qp.drawRoundedRect(rect, 4, 4)
        if self._active and self._level > 0:
            grad = QLinearGradient(0, 0, w, 0)
            grad.setColorAt(0.0, QColor(p["ok"]))
            grad.setColorAt(0.70, QColor(p["ok"]))
            grad.setColorAt(0.85, QColor(p["warn"]))
            grad.setColorAt(1.0, QColor(p["err"]))
            qp.setPen(Qt.NoPen)
            qp.setBrush(grad)
            qp.drawRoundedRect(QRectF(1, 1, max(2.0, (w - 2) * self._level), h - 2), 3, 3)
        if self._active and self._hold > 0.01:
            x = 1 + (w - 3) * self._hold
            qp.setPen(QPen(QColor(p["text"]), 2))
            qp.drawLine(int(x), 2, int(x), h - 2)
        if self.show_scale:
            qp.setPen(QColor(p["muted"]))
            f = QFont(self.font())
            f.setPointSizeF(7.5)
            qp.setFont(f)
            for db in (-60, -48, -36, -24, -12, -6, 0):
                x = (w - 1) * db_to_meter(db, self.FLOOR)
                qp.drawLine(int(x), h + 1, int(x), h + 3)
                txt = f"{db}"
                tw = qp.fontMetrics().horizontalAdvance(txt)
                tx = min(max(0, x - tw / 2), w - tw)
                qp.drawText(int(tx), h + 13, txt)
        qp.end()


def confirm_change(parent, title: str, explanation: str, commands: list,
                   warning: str = "", acknowledgement: str = "") -> bool:
    """Every hardware/routing change goes through here. Shows the exact
    command(s) that will run. With ``acknowledgement`` the user must tick a
    checkbox before OK is enabled."""
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setMinimumWidth(560)
    lay = QVBoxLayout(dlg)
    lay.setSpacing(10)
    head = label(title, "PageTitle")
    head.setStyleSheet("font-size: 13pt;")
    lay.addWidget(head)
    lay.addWidget(label(explanation, wrap=True))
    if warning:
        lay.addWidget(notice(warning, "Danger"))
    lay.addWidget(label(t("The following command will be run (no root, no shell):"), "Hint"))
    cmd = QPlainTextEdit("\n".join(commands))
    cmd.setReadOnly(True)
    cmd.setMaximumHeight(28 + 18 * len(commands))
    lay.addWidget(cmd)
    ack = None
    if acknowledgement:
        ack = QCheckBox(acknowledgement)
        ack.setStyleSheet("font-weight: 600;")
        lay.addWidget(ack)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    ok = buttons.button(QDialogButtonBox.Ok)
    ok.setText(t("Apply change"))
    ok.setObjectName("Primary")
    buttons.button(QDialogButtonBox.Cancel).setText(t("Cancel"))
    buttons.button(QDialogButtonBox.Cancel).setDefault(True)
    if ack is not None:
        ok.setEnabled(False)
        ack.toggled.connect(ok.setEnabled)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    lay.addWidget(buttons)
    return dlg.exec() == QDialog.Accepted


def show_result(parent, result, success_text: str = "") -> bool:
    """Show a readable error for a failed CommandResult. Returns result.ok."""
    from ..core.errors import humanize
    if result.ok:
        return True
    QMessageBox.warning(parent, t("The change could not be applied"), humanize(result))
    return False


def hline() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.HLine)
    f.setStyleSheet("color: rgba(127,127,127,0.25);")
    return f


def row(*widgets, stretch_last=False, spacing=8) -> QHBoxLayout:
    lay = QHBoxLayout()
    lay.setSpacing(spacing)
    for w in widgets:
        if w is None:
            lay.addStretch(1)
        elif isinstance(w, QWidget):
            lay.addWidget(w)
        else:
            lay.addLayout(w)
    if stretch_last:
        lay.addStretch(1)
    return lay
