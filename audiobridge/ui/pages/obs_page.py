from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QMessageBox, QPushButton, QTextBrowser

from ...core.obs import SCRIPT_NAME, bundled_script, inspect_obs, install_script, tag_for_status
from ...core.status_file import read_status
from ..i18n import t
from ..texts import OBS_HOWTO_HTML
from ..widgets import Card, confirm_change, label, notice, row
from .base import Page


class ObsPage(Page):
    def __init__(self, controller, parent=None):
        super().__init__(controller, t("OBS Integration"),
                         t("Show [CONNECTED], [REMOVED] or [NO SIGNAL] next to your microphone in "
                           "the OBS Audio Mixer."))
        self.info = None

        st = Card(t("OBS Studio status"))
        self.status_lbl = st.add(label("—", wrap=True, selectable=True))
        self.warn_box = st.add(notice("", "Warning"))
        self.warn_box.hide()
        self.btn_install = QPushButton(t("Install / update OBS script"))
        self.btn_install.setObjectName("Primary")
        self.btn_install.clicked.connect(self.install)
        b_open = QPushButton(t("Open OBS scripts folder"))
        b_open.clicked.connect(self.open_folder)
        b_copy = QPushButton(t("Copy script path"))
        b_copy.clicked.connect(self.copy_path)
        b_ref = QPushButton(t("Re-check"))
        b_ref.clicked.connect(self.refresh_info)
        st.add_layout(row(self.btn_install, b_open, b_copy, None, b_ref))
        self.body.addWidget(st)

        how = Card(t("How it works"))
        tb = QTextBrowser()
        tb.setOpenExternalLinks(False)
        tb.setMinimumHeight(300)
        tb.setHtml(t(OBS_HOWTO_HTML))
        how.add(tb)
        self.body.addWidget(how)

        prev = Card(t("Live preview - what OBS will show"))
        self.preview = prev.add(label("—", wrap=True, selectable=True))
        self.body.addWidget(prev)
        self.finish()
        controller.monitor_updated.connect(lambda *_: self.refresh_preview())

    def on_shown(self):
        self.refresh_info()

    def refresh_info(self):
        self.info = info = inspect_obs(self.controller.runner)
        lines = []
        if info.flatpak_installed:
            lines.append(t("OBS Studio Flatpak {v} is installed.", v=info.version)
                         + " " + (t("OBS is running.") if info.running else t("OBS is not running.")))
        else:
            lines.append(t("OBS Studio Flatpak (com.obsproject.Studio) was not found."))
        if info.scripts_dir:
            lines.append(t("Scripts folder: {p}", p=str(info.scripts_dir)))
        if info.installed_script:
            lines.append(t("AudioBridge script installed: {s}", s=t("up to date") if info.script_up_to_date
                           else t("outdated - click Install / update")))
        else:
            lines.append(t("AudioBridge script is not installed yet."))
        self.status_lbl.setText("\n".join(lines))
        if info.other_tag_scripts:
            self.warn_box.setText(t("Another status script is loaded in OBS: {p}. Remove it in Tools → "
                                    "Scripts before adding the AudioBridge script, otherwise both rename "
                                    "the same sources. (The AudioBridge script also cleans up that "
                                    "script's [CONNECTED]/[REMOVED] tags.)",
                                    p=", ".join(info.other_tag_scripts)))
            self.warn_box.show()
        else:
            self.warn_box.hide()
        self.btn_install.setEnabled(info.scripts_dir is not None)

    def refresh_preview(self):
        data = read_status()
        if not self.controller.settings.write_obs_status:
            self.preview.setText(t("Status file disabled in Settings - [NO SIGNAL] will not be available in OBS."))
            return
        if not data:
            self.preview.setText(t("No status file yet."))
            return
        lines = []
        for name, s in data.get("sources", {}).items():
            if name.endswith(".monitor"):
                continue
            desc = s.get("description") or name
            lines.append(f"{desc} {tag_for_status(s.get('status', ''))}")
        self.preview.setText("\n".join(lines) or t("No input sources."))

    def install(self):
        info = self.info or inspect_obs(self.controller.runner)
        if info.scripts_dir is None:
            return
        dest = info.scripts_dir / SCRIPT_NAME
        if not confirm_change(self, t("Install OBS script"),
                              t("Copy the AudioBridge status script into OBS's scripts folder? This "
                                "only writes one file in your home folder; OBS settings are not changed. "
                                "You still add it yourself in OBS → Tools → Scripts."),
                              [f"cp {bundled_script()} {dest}"]):
            return
        try:
            path = install_script(info)
        except (OSError, RuntimeError) as exc:
            QMessageBox.warning(self, t("Install OBS script"), str(exc))
            return
        QMessageBox.information(self, t("Install OBS script"),
                                t("Installed to:\n{p}\n\nNow open OBS → Tools → Scripts → + and select it.",
                                  p=str(path)))
        self.refresh_info()

    def open_folder(self):
        info = self.info or inspect_obs(self.controller.runner)
        if info.scripts_dir:
            info.scripts_dir.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(info.scripts_dir)))

    def copy_path(self):
        info = self.info or inspect_obs(self.controller.runner)
        p = info.installed_script or bundled_script()
        QGuiApplication.clipboard().setText(str(p))
