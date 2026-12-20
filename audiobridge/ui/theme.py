"""Dark / light themes. All colours live here so every page matches."""

from __future__ import annotations

PALETTES = {
    "dark": {
        "bg": "#15171c", "sidebar": "#101216", "surface": "#1e2128", "surface2": "#262a33",
        "border": "#333944", "text": "#e7e9ec", "muted": "#9aa3af", "accent": "#4c8dff",
        "accent_text": "#ffffff", "ok": "#2fbf71", "warn": "#f0b429", "err": "#ef5350",
        "info": "#5aa9e6", "idle": "#6b7280", "row_ok": "#1d3327", "row_err": "#3a1f22",
        "row_idle": "#22252c", "selection": "#2d4a7a",
    },
    "light": {
        "bg": "#f3f4f6", "sidebar": "#e8eaee", "surface": "#ffffff", "surface2": "#f0f2f5",
        "border": "#d6dae1", "text": "#1d2127", "muted": "#5d6876", "accent": "#2563eb",
        "accent_text": "#ffffff", "ok": "#15803d", "warn": "#a16207", "err": "#c62828",
        "info": "#1d6fa5", "idle": "#6b7280", "row_ok": "#e3f5ea", "row_err": "#fbe4e4",
        "row_idle": "#f4f5f7", "selection": "#cfe0ff",
    },
}

STATUS_COLOR_KEY = {
    "ACTIVE": "ok", "CONNECTED": "info", "NO SIGNAL": "warn", "DISCONNECTED": "err",
    "UNKNOWN": "idle", "OK": "ok", "WARN": "warn", "ERROR": "err", "INFO": "info",
}


def palette(name: str) -> dict:
    return PALETTES.get(name, PALETTES["dark"])


def status_color(theme: str, status: str) -> str:
    return palette(theme)[STATUS_COLOR_KEY.get(status, "idle")]


def stylesheet(name: str) -> str:
    p = palette(name)
    return f"""
* {{ font-size: 10pt; }}
QWidget {{ background: {p['bg']}; color: {p['text']}; }}
QToolTip {{ background: {p['surface2']}; color: {p['text']}; border: 1px solid {p['border']}; }}
#Sidebar {{ background: {p['sidebar']}; border-right: 1px solid {p['border']}; }}
#Sidebar QListWidget {{ background: transparent; border: none; outline: none; }}
#Sidebar QListWidget::item {{ padding: 10px 14px; border-radius: 6px; margin: 2px 8px;
    color: {p['muted']}; }}
#Sidebar QListWidget::item:selected {{ background: {p['accent']}; color: {p['accent_text']}; }}
#Sidebar QListWidget::item:hover:!selected {{ background: {p['surface2']}; color: {p['text']}; }}
#AppTitle {{ font-size: 13pt; font-weight: 600; background: transparent; padding: 16px 16px 2px 16px; }}
#AppSubtitle {{ color: {p['muted']}; background: transparent; padding: 0 16px 12px 16px; font-size: 9pt; }}
#PageTitle {{ font-size: 16pt; font-weight: 600; background: transparent; }}
#PageSubtitle {{ color: {p['muted']}; background: transparent; }}
#Card {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 10px; }}
#Card QLabel {{ background: transparent; }}
#Transparent {{ background: transparent; }}
#Card QSlider {{ background: transparent; }}
#Card QCheckBox {{ background: transparent; }}
#Card QRadioButton {{ background: transparent; }}
#CardTitle {{ font-weight: 600; color: {p['muted']}; font-size: 9pt; text-transform: uppercase; }}
#CardValue {{ font-size: 13pt; font-weight: 600; }}
#Muted {{ color: {p['muted']}; }}
#Hint {{ color: {p['muted']}; font-size: 9pt; }}
#Warning {{ background: {p['surface2']}; border: 1px solid {p['warn']}; border-left: 4px solid {p['warn']};
    border-radius: 6px; padding: 8px 10px; }}
#Danger {{ background: {p['surface2']}; border: 1px solid {p['err']}; border-left: 4px solid {p['err']};
    border-radius: 6px; padding: 8px 10px; }}
#InfoBox {{ background: {p['surface2']}; border: 1px solid {p['border']}; border-left: 4px solid {p['info']};
    border-radius: 6px; padding: 8px 10px; }}
QPushButton {{ background: {p['surface2']}; border: 1px solid {p['border']}; border-radius: 6px;
    padding: 6px 14px; }}
QPushButton:hover {{ border-color: {p['accent']}; }}
QPushButton:pressed {{ background: {p['border']}; }}
QPushButton:disabled {{ color: {p['muted']}; border-color: {p['surface2']}; }}
QPushButton#Primary {{ background: {p['accent']}; color: {p['accent_text']}; border-color: {p['accent']}; }}
QPushButton#Primary:disabled {{ background: {p['surface2']}; color: {p['muted']}; border-color: {p['border']}; }}
QPushButton#DangerButton {{ border-color: {p['err']}; color: {p['err']}; }}
QPushButton:checked {{ background: {p['accent']}; color: {p['accent_text']}; }}
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {p['surface2']}; border: 1px solid {p['border']};
    border-radius: 6px; padding: 5px 8px; min-height: 20px; }}
QComboBox QAbstractItemView {{ background: {p['surface']}; selection-background-color: {p['selection']};
    selection-color: {p['text']}; border: 1px solid {p['border']}; }}
QPlainTextEdit, QTextBrowser {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px;
    padding: 6px; selection-background-color: {p['selection']}; selection-color: {p['text']}; }}
QPlainTextEdit {{ font-family: "DejaVu Sans Mono", "Noto Mono", monospace; font-size: 9pt; }}
QTableWidget {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px;
    gridline-color: {p['border']}; selection-background-color: {p['selection']}; selection-color: {p['text']}; }}
QHeaderView::section {{ background: {p['surface2']}; color: {p['muted']}; border: none;
    border-bottom: 1px solid {p['border']}; padding: 6px; font-weight: 600; }}
QTableCornerButton::section {{ background: {p['surface2']}; border: none; }}
QSlider::groove:horizontal {{ height: 6px; background: {p['surface2']}; border: 1px solid {p['border']}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {p['accent']}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {p['text']}; width: 14px; margin: -5px 0; border-radius: 7px; }}
QSlider::handle:horizontal:disabled {{ background: {p['muted']}; }}
QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {p['border']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QStatusBar {{ background: {p['sidebar']}; color: {p['muted']}; border-top: 1px solid {p['border']}; }}
QStatusBar QLabel {{ background: transparent; color: {p['muted']}; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; }}
QGroupBox {{ border: 1px solid {p['border']}; border-radius: 8px; margin-top: 12px; padding-top: 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {p['muted']}; }}
QListWidget#EventList {{ background: {p['surface']}; border: 1px solid {p['border']}; border-radius: 8px; }}
QProgressBar {{ background: {p['surface2']}; border: 1px solid {p['border']}; border-radius: 4px; text-align: center; height: 14px; }}
QProgressBar::chunk {{ background: {p['accent']}; border-radius: 3px; }}
QDialog {{ background: {p['bg']}; }}
"""
