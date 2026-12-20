import ast
import re
import unittest

from helpers import ROOT

from audiobridge.core.diagnostics import Diagnostics
from audiobridge.ui import texts
from audiobridge.ui.urdu import UR

PLACEHOLDER = re.compile(r"\{(\w*)\}")


def ui_strings():
    """Every literal passed to t() in the UI package (plus named constants)."""
    consts = {k: getattr(texts, k) for k in dir(texts) if k.isupper()}
    found = set()
    for f in (ROOT / "audiobridge" / "ui").rglob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                    and isinstance(node.value.value, str):
                for tg in node.targets:
                    if isinstance(tg, ast.Name):
                        consts.setdefault(tg.id, node.value.value)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "t" and node.args:
                a = node.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    found.add(a.value)
                elif isinstance(a, ast.Name) and a.id in consts:
                    found.add(consts[a.id])
    found |= {title for _k, title in Diagnostics.CHECKS}
    return found


class UrduTests(unittest.TestCase):
    def test_every_ui_string_is_translated(self):
        missing = sorted(s for s in ui_strings() if s not in UR)
        self.assertEqual(missing, [], "untranslated: %r" % missing[:5])

    def test_placeholders_preserved(self):
        for en, ur in UR.items():
            self.assertEqual(sorted(PLACEHOLDER.findall(en)), sorted(PLACEHOLDER.findall(ur)), en)

    def test_lookup_and_fallback(self):
        from audiobridge.ui.i18n import set_language, t
        set_language("ur")
        try:
            self.assertEqual(t("Dashboard"), "ڈیش بورڈ")
            self.assertEqual(t("Volume {v}%", v=40), "والیوم 40%")
            self.assertEqual(t("not a known string"), "not a known string")
        finally:
            set_language("en")
        self.assertEqual(t("Dashboard"), "Dashboard")


if __name__ == "__main__":
    unittest.main()
