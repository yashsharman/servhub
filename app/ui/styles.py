"""Dark Neo-Brutalist theme tokens & stylesheet (inspired by ProcuraAI /features), plus Light Brutalist toggle."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette

from app.ui.icons import svg_qss_url

THEMES: dict[str, dict[str, str]] = {
    "slate": {
        "window_bg": "#2b303a",
        "chrome_bg": "#232730",
        "sidebar_bg": "#232730",
        "log_container_bg": "#232730",
        "log_surface_bg": "#1e222a",
        "card_bg": "#343a46",
        "card_hover": "#3b4250",
        "card_selected_bg": "#2d3c47",
        "card_selected_border": "#00D3F2",
        "card_shadow": "#14171d",
        "card_shadow_selected": "#00D3F2",
        "group_hover": "#2d323d",
        "group_active_bg": "#293944",
        "group_active_border": "#00D3F2",
        "border": "#4b5363",
        "border_strong": "#12151a",
        "border_hover": "#94a3b8",
        "text_primary": "#f8fafc",
        "text_secondary": "#cbd5e1",
        "text_muted": "#94a3b8",
        "text_disabled": "#64748b",
        "btn_bg": "#2a2f3a",
        "btn_hover": "#3c4352",
        "btn_border": "#525b6e",
        "primary_bg": "#f8fafc",
        "primary_hover": "#00D3F2",
        "primary_border": "#12151a",
        "primary_fg": "#0f172a",
        "primary_shadow": "#00D3F2",
        "start_bg": "#05DF72",
        "start_hover": "#00C950",
        "start_border": "#12151a",
        "start_fg": "#000000",
        "stop_bg": "#3d2430",
        "stop_hover": "#F6339A",
        "stop_hover_fg": "#000000",
        "stop_border": "#F6339A",
        "stop_fg": "#ff85c2",
        "warn_bg": "#F0B100",
        "warn_hover": "#eab308",
        "warn_border": "#12151a",
        "warn_fg": "#000000",
        "claude_bg": "#253542",
        "claude_border": "#00D3F2",
        "claude_fg": "#38bdf8",
        "claude_hover_bg": "#00D3F2",
        "claude_hover_fg": "#000000",
        "ghost_hover": "#424958",
        "input_bg": "#20242c",
        "focus_border": "#00D3F2",
        "selection_bg": "#00D3F2",
        "check_bg": "#05DF72",
        "check_fg": "#000000",
        "scroll_handle": "#4b5363",
        "scroll_hover": "#00D3F2",
        "menu_bg": "#232730",
        "menu_sel": "#00D3F2",
        "menu_sel_fg": "#000000",
        "badge_neutral_bg": "#2a2f3a",
        "badge_neutral_fg": "#e2e8f0",
        "badge_neutral_border": "#525b6e",
        "running_bg": "#05DF72",
        "running_fg": "#000000",
        "running_border": "#12151a",
        "running_pill_bg": "#1e3d32",
        "running_pill_fg": "#4ade80",
        "running_pill_border": "#05DF72",
        "installing_bg": "#1d3744",
        "installing_fg": "#38bdf8",
        "installing_border": "#00D3F2",
        "starting_bg": "#F0B100",
        "starting_fg": "#000000",
        "starting_border": "#12151a",
        "crashed_bg": "#422130",
        "crashed_fg": "#ff70b8",
        "crashed_border": "#F6339A",
        "accent_running": "#05DF72",
        "accent_installing": "#00D3F2",
        "accent_starting": "#F0B100",
        "accent_crashed": "#F6339A",
        "accent_stopped": "#525b6e",
        "log_text": "#e2e8f0",
        "log_err": "#fb7185",
        "log_warn": "#fbbf24",
        "log_ok": "#4ade80",
        "log_info": "#38bdf8",
        "icon_muted": "#94a3b8",
        "icon_normal": "#e2e8f0",
        "icon_disabled": "#64748b",
    },
    "dark": {
        "window_bg": "#050507",
        "chrome_bg": "#000000",
        "sidebar_bg": "#000000",
        "log_container_bg": "#000000",
        "log_surface_bg": "#08080b",
        "card_bg": "#0e0e12",
        "card_hover": "#131318",
        "card_selected_bg": "#091519",
        "card_selected_border": "#00D3F2",
        "card_shadow": "#27272a",
        "card_shadow_selected": "#00D3F2",
        "group_hover": "#121217",
        "group_active_bg": "#081c22",
        "group_active_border": "#00D3F2",
        "border": "#3f3f46",
        "border_strong": "#ffffff",
        "border_hover": "#e4e4e7",
        "text_primary": "#ffffff",
        "text_secondary": "#d4d4d8",
        "text_muted": "#a1a1aa",
        "text_disabled": "#52525b",
        "btn_bg": "#121216",
        "btn_hover": "#1d1d24",
        "btn_border": "#52525b",
        "primary_bg": "#ffffff",
        "primary_hover": "#00D3F2",
        "primary_border": "#ffffff",
        "primary_fg": "#000000",
        "primary_shadow": "#00D3F2",
        "start_bg": "#05DF72",
        "start_hover": "#00C950",
        "start_border": "#05DF72",
        "start_fg": "#000000",
        "stop_bg": "#1c0912",
        "stop_hover": "#F6339A",
        "stop_hover_fg": "#000000",
        "stop_border": "#F6339A",
        "stop_fg": "#ff70b8",
        "warn_bg": "#F0B100",
        "warn_hover": "#eab308",
        "warn_border": "#ffffff",
        "warn_fg": "#000000",
        "claude_bg": "#06181e",
        "claude_border": "#00D3F2",
        "claude_fg": "#00D3F2",
        "claude_hover_bg": "#00D3F2",
        "claude_hover_fg": "#000000",
        "ghost_hover": "#1f1f26",
        "input_bg": "#0a0a0d",
        "focus_border": "#00D3F2",
        "selection_bg": "#00D3F2",
        "check_bg": "#05DF72",
        "check_fg": "#000000",
        "scroll_handle": "#3f3f46",
        "scroll_hover": "#00D3F2",
        "menu_bg": "#0a0a0d",
        "menu_sel": "#00D3F2",
        "menu_sel_fg": "#000000",
        "badge_neutral_bg": "#141418",
        "badge_neutral_fg": "#d4d4d8",
        "badge_neutral_border": "#52525b",
        "running_bg": "#05DF72",
        "running_fg": "#000000",
        "running_border": "#05DF72",
        "running_pill_bg": "#061f12",
        "running_pill_fg": "#05DF72",
        "running_pill_border": "#05DF72",
        "installing_bg": "#06181e",
        "installing_fg": "#00D3F2",
        "installing_border": "#00D3F2",
        "starting_bg": "#F0B100",
        "starting_fg": "#000000",
        "starting_border": "#F0B100",
        "crashed_bg": "#240a15",
        "crashed_fg": "#F6339A",
        "crashed_border": "#F6339A",
        "accent_running": "#05DF72",
        "accent_installing": "#00D3F2",
        "accent_starting": "#F0B100",
        "accent_crashed": "#F6339A",
        "accent_stopped": "#3f3f46",
        "log_text": "#e4e4e7",
        "log_err": "#F6339A",
        "log_warn": "#F0B100",
        "log_ok": "#05DF72",
        "log_info": "#00D3F2",
        "icon_muted": "#a1a1aa",
        "icon_normal": "#e4e4e7",
        "icon_disabled": "#52525b",
    },
    "light": {
        "window_bg": "#f0f0f0",
        "chrome_bg": "#ffffff",
        "sidebar_bg": "#ffffff",
        "log_container_bg": "#ffffff",
        "log_surface_bg": "#fafafa",
        "card_bg": "#ffffff",
        "card_hover": "#fafafa",
        "card_selected_bg": "#ecfeff",
        "card_selected_border": "#000000",
        "card_shadow": "#000000",
        "card_shadow_selected": "#00B8DB",
        "group_hover": "#f4f4f5",
        "group_active_bg": "#00D3F2",
        "group_active_border": "#000000",
        "border": "#000000",
        "border_strong": "#000000",
        "border_hover": "#000000",
        "text_primary": "#000000",
        "text_secondary": "#18181b",
        "text_muted": "#3f3f46",
        "text_disabled": "#a1a1aa",
        "btn_bg": "#ffffff",
        "btn_hover": "#f4f4f5",
        "btn_border": "#000000",
        "primary_bg": "#F6339A",
        "primary_hover": "#00D3F2",
        "primary_border": "#000000",
        "primary_fg": "#000000",
        "primary_shadow": "#000000",
        "start_bg": "#05DF72",
        "start_hover": "#00C950",
        "start_border": "#000000",
        "start_fg": "#000000",
        "stop_bg": "#ffffff",
        "stop_hover": "#F6339A",
        "stop_hover_fg": "#000000",
        "stop_border": "#000000",
        "stop_fg": "#db2777",
        "warn_bg": "#F0B100",
        "warn_hover": "#eab308",
        "warn_border": "#000000",
        "warn_fg": "#000000",
        "claude_bg": "#ecfeff",
        "claude_border": "#000000",
        "claude_fg": "#000000",
        "claude_hover_bg": "#00D3F2",
        "claude_hover_fg": "#000000",
        "ghost_hover": "#e4e4e7",
        "input_bg": "#ffffff",
        "focus_border": "#00B8DB",
        "selection_bg": "#00D3F2",
        "check_bg": "#05DF72",
        "check_fg": "#000000",
        "scroll_handle": "#000000",
        "scroll_hover": "#F6339A",
        "menu_bg": "#ffffff",
        "menu_sel": "#00D3F2",
        "menu_sel_fg": "#000000",
        "badge_neutral_bg": "#f4f4f5",
        "badge_neutral_fg": "#000000",
        "badge_neutral_border": "#000000",
        "running_bg": "#05DF72",
        "running_fg": "#000000",
        "running_border": "#000000",
        "running_pill_bg": "#05DF72",
        "running_pill_fg": "#000000",
        "running_pill_border": "#000000",
        "installing_bg": "#00D3F2",
        "installing_fg": "#000000",
        "installing_border": "#000000",
        "starting_bg": "#F0B100",
        "starting_fg": "#000000",
        "starting_border": "#000000",
        "crashed_bg": "#F6339A",
        "crashed_fg": "#000000",
        "crashed_border": "#000000",
        "accent_running": "#00C950",
        "accent_installing": "#00B8DB",
        "accent_starting": "#F0B100",
        "accent_crashed": "#F6339A",
        "accent_stopped": "#a1a1aa",
        "log_text": "#000000",
        "log_err": "#db2777",
        "log_warn": "#b45309",
        "log_ok": "#047857",
        "log_info": "#0284c7",
        "icon_muted": "#27272a",
        "icon_normal": "#000000",
        "icon_disabled": "#a1a1aa",
    },
}


def get_tokens(theme: str = "slate") -> dict[str, str]:
    return THEMES.get(theme, THEMES["slate"])


def build_palette(theme: str = "slate") -> QPalette:
    t = get_tokens(theme)
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["window_bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text_primary"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(t["input_bg"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(t["card_bg"]))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(t["menu_bg"]))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(t["text_primary"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text_primary"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["btn_bg"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text_primary"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(t["selection_bg"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#000000"))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(t["text_muted"]))
    return pal


def build_stylesheet(theme: str = "slate") -> str:
    t = get_tokens(theme)
    check_url = svg_qss_url("check", t["check_fg"], 11, stroke_width=3.2)
    chevron_url = svg_qss_url("chevron-down", t["icon_normal"], 12, stroke_width=2.5)

    return f"""
QMainWindow, QDialog, QWidget#RootWidget {{
    background-color: {t["window_bg"]};
    color: {t["text_primary"]};
    font-family: "Segoe UI Variable", "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}}

QToolTip {{
    background-color: {t["menu_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["border_strong"]};
    border-radius: 0px;
    padding: 5px 9px;
    font-size: 12px;
    font-weight: 600;
}}

QWidget#Sidebar {{
    background-color: {t["sidebar_bg"]};
    border-right: 3px solid {t["border_strong"]};
}}

QWidget#SidebarBrand {{
    background-color: {t["sidebar_bg"]};
    border-bottom: 3px solid {t["border_strong"]};
}}

QWidget#TopBar {{
    background-color: {t["chrome_bg"]};
    border-bottom: 3px solid {t["border_strong"]};
}}

QWidget#LogContainer {{
    background-color: {t["log_container_bg"]};
    border-top: 3px solid {t["border_strong"]};
}}

QScrollArea, QWidget#ScrollViewport, QWidget#ScrollContainer {{
    border: none;
    background-color: transparent;
}}

/* Brutalist Server Cards — painted in ServerCard.paintEvent for crisp 4x4 hard shadow */
QFrame#ServerCard {{
    background-color: transparent;
    border: none;
    border-radius: 0px;
}}

/* Brutalist Sidebar Group Items */
QFrame#GroupCard {{
    background-color: transparent;
    border: 2px solid transparent;
    border-radius: 0px;
}}

QFrame#GroupCard:hover {{
    background-color: {t["group_hover"]};
    border: 2px solid {t["border"]};
}}

QFrame#GroupCard[active="true"] {{
    background-color: {t["group_active_bg"]};
    border: 2px solid {t["group_active_border"]};
}}

/* Brutalist Buttons — 0px radius, bold 2px borders, uppercase clarity */
QPushButton {{
    background-color: {t["btn_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["btn_border"]};
    border-radius: 0px;
    padding: 0px 10px;
    min-height: 28px;
    max-height: 28px;
    font-weight: 700;
    font-size: 11px;
}}

QPushButton:hover {{
    background-color: {t["btn_hover"]};
    border-color: {t["border_strong"]};
}}

QPushButton:focus {{
    border-color: {t["focus_border"]};
}}

QPushButton:disabled {{
    color: {t["text_disabled"]};
    background-color: {t["btn_bg"]};
    border-color: {t["border"]};
}}

/* Primary CTA — High-Contrast Brutalist Block */
QPushButton#PrimaryBtn {{
    background-color: {t["primary_bg"]};
    border: 2px solid {t["primary_border"]};
    color: {t["primary_fg"]};
    font-weight: 800;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: {t["primary_hover"]};
    border-color: {t["primary_hover"]};
    color: #000000;
}}

/* Start — Acid Green Neo-Brutalist Block */
QPushButton#StartBtn {{
    background-color: {t["start_bg"]};
    border: 2px solid {t["start_border"]};
    color: {t["start_fg"]};
    font-weight: 800;
}}

QPushButton#StartBtn:hover {{
    background-color: {t["start_hover"]};
    border-color: {t["border_strong"]};
}}

/* Stop — Hot Pink / Safety Accent */
QPushButton#StopBtn {{
    background-color: {t["stop_bg"]};
    border: 2px solid {t["stop_border"]};
    color: {t["stop_fg"]};
    font-weight: 800;
}}

QPushButton#StopBtn:hover {{
    background-color: {t["stop_hover"]};
    color: {t["stop_hover_fg"]};
}}

QPushButton#StopBtn:disabled {{
    color: {t["text_disabled"]};
    background-color: {t["btn_bg"]};
    border-color: {t["border"]};
}}

/* Warning / Free Port — Signal Yellow */
QPushButton#WarnBtn {{
    background-color: {t["warn_bg"]};
    border: 2px solid {t["warn_border"]};
    color: {t["warn_fg"]};
    font-weight: 800;
}}

QPushButton#WarnBtn:hover {{
    background-color: {t["warn_hover"]};
}}

/* Secondary Card Buttons — clean at rest, crisp 2px brutalist border on hover */
QPushButton#GhostBtn {{
    background-color: transparent;
    border: 2px solid transparent;
    color: {t["text_secondary"]};
    padding: 0px 9px;
    min-height: 28px;
    max-height: 28px;
    font-weight: 700;
}}

QPushButton#GhostBtn:hover {{
    background-color: {t["ghost_hover"]};
    border-color: {t["border_strong"]};
    color: {t["text_primary"]};
}}

QPushButton#GhostBtn:disabled {{
    background-color: transparent;
    border-color: transparent;
    color: {t["text_disabled"]};
}}

QPushButton#ClaudeGhostBtn {{
    background-color: transparent;
    border: 2px solid transparent;
    color: {t["claude_fg"]};
    padding: 0px 9px;
    min-height: 28px;
    max-height: 28px;
    font-weight: 800;
}}

QPushButton#ClaudeGhostBtn:hover {{
    background-color: {t["claude_hover_bg"]};
    border-color: {t["claude_border"]};
    color: {t["claude_hover_fg"]};
}}

QPushButton#IconBtn {{
    background-color: {t["btn_bg"]};
    border: 2px solid {t["btn_border"]};
    color: {t["text_secondary"]};
    padding: 0px 8px;
    min-height: 28px;
    max-height: 28px;
    font-weight: 700;
    font-size: 11px;
}}

QPushButton#IconBtn:hover {{
    background-color: {t["btn_hover"]};
    border-color: {t["border_strong"]};
    color: {t["text_primary"]};
}}

QPushButton#SidebarIconBtn {{
    background-color: transparent;
    border: 2px solid transparent;
    border-radius: 0px;
    padding: 0px;
    min-height: 24px;
    max-height: 24px;
    min-width: 24px;
    max-width: 24px;
}}

QPushButton#SidebarIconBtn:hover {{
    background-color: {t["ghost_hover"]};
    border-color: {t["border_strong"]};
}}

/* Inputs — 0px sharp borders */
QLineEdit, QComboBox, QSpinBox {{
    background-color: {t["input_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["btn_border"]};
    border-radius: 0px;
    padding: 0px 10px;
    min-height: 28px;
    max-height: 28px;
    selection-background-color: {t["selection_bg"]};
    selection-color: #000000;
}}

QPlainTextEdit {{
    background-color: {t["input_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["btn_border"]};
    border-radius: 0px;
    padding: 6px 10px;
    selection-background-color: {t["selection_bg"]};
    selection-color: #000000;
}}

QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border-color: {t["focus_border"]};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 2px solid {t["btn_border"]};
}}

QComboBox::down-arrow {{
    image: url({chevron_url});
    width: 12px;
    height: 12px;
}}

QComboBox QAbstractItemView {{
    background-color: {t["menu_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["border_strong"]};
    selection-background-color: {t["menu_sel"]};
    selection-color: {t["menu_sel_fg"]};
    outline: none;
}}

QCheckBox {{
    color: {t["text_secondary"]};
    spacing: 7px;
    font-size: 12px;
    font-weight: 700;
}}

QCheckBox::indicator, QListWidget::indicator {{
    width: 15px;
    height: 15px;
    border-radius: 0px;
    border: 2px solid {t["border_strong"]};
    background-color: {t["input_bg"]};
}}

QCheckBox::indicator:hover, QListWidget::indicator:hover {{
    border-color: {t["focus_border"]};
}}

QCheckBox::indicator:checked, QListWidget::indicator:checked {{
    background-color: {t["check_bg"]};
    border-color: {t["check_bg"]};
    image: url({check_url});
}}

QListWidget {{
    background-color: {t["input_bg"]};
    border: 2px solid {t["border"]};
    border-radius: 0px;
    outline: none;
    padding: 4px;
}}

QListWidget::item {{
    padding: 5px 6px;
    border-radius: 0px;
}}

QListWidget::item:hover {{
    background-color: {t["group_hover"]};
}}

/* Brutalist Table (Env Editor) */
QTableWidget {{
    background-color: {t["input_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["border_strong"]};
    border-radius: 0px;
    gridline-color: {t["border"]};
    outline: none;
}}

QHeaderView::section {{
    background-color: {t["chrome_bg"]};
    color: {t["text_muted"]};
    border: none;
    border-bottom: 2px solid {t["border_strong"]};
    border-right: 1px solid {t["border"]};
    padding: 6px 10px;
    font-size: 11px;
    font-weight: 800;
}}

/* Sharp Brutalist Scrollbars */
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: {t["scroll_handle"]};
    min-height: 28px;
    border-radius: 0px;
}}

QScrollBar::handle:vertical:hover {{
    background: {t["scroll_hover"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    height: 0px;
    background: none;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 2px;
}}

QScrollBar::handle:horizontal {{
    background: {t["scroll_handle"]};
    min-width: 28px;
    border-radius: 0px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    width: 0px;
    background: none;
}}

QSplitter::handle {{
    background-color: {t["border_strong"]};
    height: 4px;
}}

QSplitter::handle:hover {{
    background-color: {t["focus_border"]};
}}

QMenu {{
    background-color: {t["menu_bg"]};
    color: {t["text_primary"]};
    border: 2px solid {t["border_strong"]};
    border-radius: 0px;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 14px;
    border-radius: 0px;
    font-weight: 600;
}}

QMenu::item:selected {{
    background-color: {t["menu_sel"]};
    color: {t["menu_sel_fg"]};
}}

QMenu::separator {{
    height: 2px;
    background: {t["border"]};
    margin: 4px 4px;
}}
"""


def build_dark_palette() -> QPalette:
    return build_palette("dark")


def build_dark_stylesheet() -> str:
    return build_stylesheet("dark")
