from __future__ import annotations

from PySide6.QtWidgets import QCheckBox, QTextBrowser

from ..i18n import t
from ..texts import SAFETY_HTML
from ..widgets import Card, notice
from .base import Page



class SafetyPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("Audio Safety"),
                         t("Read this before connecting your amplifier or changing inputs."))
        self.body.addWidget(notice(t("<b>Never assume an amplifier output is safe for a microphone "
                                     "input.</b> A SPEAKER OUT can destroy the computer's audio input. "
                                     "LINE OUT and REC OUT need a LINE IN or an attenuator."), "Danger"))
        card = Card(t("Line out, REC out and speaker out explained"))
        tb = QTextBrowser()
        tb.setMinimumHeight(560)
        tb.setHtml(t(SAFETY_HTML))
        card.add(tb)
        self.body.addWidget(card)
        self.ack = QCheckBox(t("I have read and understood this safety guide"))
        self.ack.setChecked(controller.settings.safety_acknowledged)
        self.ack.toggled.connect(self._ack)
        self.body.addWidget(self.ack)
        self.finish()

    def _ack(self, on):
        self.controller.settings.safety_acknowledged = on
        self.controller.settings.save()
