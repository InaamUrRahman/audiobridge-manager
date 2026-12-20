"""English / Urdu translations. English is the default and the lookup key.

``t("Some text {n}", n=3)`` returns the Urdu translation when Urdu is active
(falling back to English for any missing entry) and fills placeholders.
"""

from __future__ import annotations

from .urdu import UR

_STATE = {"lang": "en"}

LANGUAGES = {"en": "English", "ur": "اردو (Urdu)"}


def set_language(lang: str) -> None:
    _STATE["lang"] = lang if lang in LANGUAGES else "en"


def language() -> str:
    return _STATE["lang"]


def is_rtl() -> bool:
    return _STATE["lang"] == "ur"


def t(text: str, **fmt) -> str:
    out = UR.get(text, text) if _STATE["lang"] == "ur" else text
    if fmt:
        try:
            return out.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text.format(**fmt)
    return out
