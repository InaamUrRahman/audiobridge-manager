"""Application entry point."""

from __future__ import annotations

import argparse
import logging
import signal
import sys

from . import APP_ID, APP_NAME, __version__


def _check_qt_platform() -> str:
    """Return an explanation if Qt's X11 plugin cannot load (missing libxcb-cursor0)."""
    import ctypes.util
    import os
    if os.environ.get("QT_QPA_PLATFORM", "") not in ("", "xcb"):
        return ""
    if os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("DISPLAY"):
        return ""
    extra = [d for d in os.environ.get("LD_LIBRARY_PATH", "").split(":") if d]
    if ctypes.util.find_library("xcb-cursor") is None and \
            not any(os.path.exists(os.path.join(d, "libxcb-cursor.so.0")) for d in extra):
        return ("Qt needs the system library 'libxcb-cursor0' to open windows on X11.\n"
                "Install it once with:\n\n    sudo apt install libxcb-cursor0\n")
    return ""


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="audiobridge-manager", description=APP_NAME)
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--verbose", action="store_true", help="log debug output to the terminal")
    parser.add_argument("--page", default="dashboard", help="page to open first")
    parser.add_argument("--screenshot", metavar="PNG", help=argparse.SUPPRESS)
    parser.add_argument("--diagnose", action="store_true",
                        help="run all read-only diagnostics in the terminal and exit")
    args = parser.parse_args(argv)

    from .core.config import Settings, setup_logging
    log_path = setup_logging(args.verbose)
    log = logging.getLogger("audiobridge")
    log.info("starting %s %s", APP_NAME, __version__)

    if args.diagnose:
        from .core.diagnostics import Diagnostics
        d = Diagnostics()
        for key, _title in Diagnostics.CHECKS:
            if key == "test_recording":
                continue
            print(d.run_check(key).as_text())
        return 0

    problem = _check_qt_platform()
    if problem:
        print(problem, file=sys.stderr)
        return 2

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QFont, QIcon
    from PySide6.QtWidgets import QApplication

    from .ui.controller import AppController
    from .ui.i18n import is_rtl, set_language
    from .ui.main_window import MainWindow
    from .ui.theme import stylesheet
    from .ui.widgets import set_widget_theme

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(QIcon.fromTheme("audio-card"))
    settings = Settings.load()
    controller = AppController(settings)
    state = {"window": None}

    def build(start_page="dashboard"):
        set_language(settings.language)
        set_widget_theme(settings.theme)
        app.setLayoutDirection(Qt.RightToLeft if is_rtl() else Qt.LeftToRight)
        font = QFont(app.font())
        if is_rtl():
            font.setFamilies(["Noto Sans Arabic", "Noto Naskh Arabic", "Noto Nastaliq Urdu",
                              font.family()])
        app.setFont(font)
        app.setStyleSheet(stylesheet(settings.theme))
        old = state["window"]
        win = MainWindow(controller, start_page)
        win.rebuild_requested.connect(lambda: QTimer.singleShot(0, lambda: build("settings")))
        if old is not None:
            win.setGeometry(old.geometry())
            old.hide()
            old.deleteLater()
        state["window"] = win
        win.show()
        return win

    build(args.page)
    controller.start()
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    tick = QTimer()
    tick.start(300)
    tick.timeout.connect(lambda: None)      # lets Python handle Ctrl+C

    if args.screenshot:
        def shot():
            state["window"].grab().save(args.screenshot)
            app.quit()
        QTimer.singleShot(4500, shot)

    app.aboutToQuit.connect(controller.shutdown)
    code = app.exec()
    settings.save()
    log.info("exit (log: %s)", log_path)
    return code


if __name__ == "__main__":
    sys.exit(main())
