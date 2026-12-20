from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from ..widgets import PageHeader


class Page(QScrollArea):
    """Scrollable page with a header. Subclasses fill ``self.body``."""
    navigate = Signal(str)     # ask the main window to switch page

    def __init__(self, controller, title: str, subtitle: str = "", parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        self.body = QVBoxLayout(inner)
        self.body.setContentsMargins(28, 22, 28, 22)
        self.body.setSpacing(14)
        self.body.addWidget(PageHeader(title, subtitle))
        self.setWidget(inner)

    def finish(self):
        self.body.addStretch(1)

    def on_shown(self):
        """Called when the page becomes visible."""

    def on_hidden(self):
        """Called when another page becomes visible."""
