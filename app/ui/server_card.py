"""Brutalist server card widget with 0px sharp geometry, hard offset shadow, and uppercase telemetry."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.models import ServerConfig, ServerStatus, ServerType
from app.port_utils import PortOccupant
from app.ui.icons import svg_icon
from app.ui.styles import get_tokens
from app.ui.widgets import ElidedLabel


def _format_uptime(seconds: int) -> str:
    if seconds <= 0:
        return "0s"
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


class ServerCard(QFrame):
    selected = Signal(str)
    start_clicked = Signal(str)
    stop_clicked = Signal(str)
    restart_clicked = Signal(str)
    install_clicked = Signal(str, bool)   # server_id, clean
    kill_port_clicked = Signal(int, str)  # port, server_id
    open_url_clicked = Signal(str)
    open_folder_clicked = Signal(str)
    open_vscode_clicked = Signal(str)
    open_claude_clicked = Signal(str)
    edit_env_clicked = Signal(str)
    edit_server_clicked = Signal(str)
    delete_server_clicked = Signal(str)

    def __init__(
        self,
        server: ServerConfig,
        has_deps: bool,
        theme: str = "dark",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.server = server
        self._theme = theme
        self._selected = False
        self._hovered = False
        self._status = ServerStatus.STOPPED.value
        self._has_deps = has_deps
        self._last_occupant: Optional[PortOccupant] = None
        self.setObjectName("ServerCard")
        self.setProperty("selected", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(15, 11, 18, 15)
        outer.setSpacing(12)

        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.status_dot = QFrame()
        self.status_dot.setFixedSize(10, 10)
        top.addWidget(self.status_dot, 0, Qt.AlignmentFlag.AlignVCenter)

        self.name_label = QLabel(server.name.upper())
        top.addWidget(self.name_label)

        type_text = (
            "NODE"
            if server.server_type == ServerType.NODE.value
            else ("PYTHON" if server.server_type == ServerType.PYTHON.value else "CUSTOM")
        )
        meta_text = f"{type_text} · :{server.port}" if server.port else type_text
        self.meta_badge = QLabel(meta_text)
        mono = QFont("Cascadia Code", 9)
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self.meta_badge.setFont(mono)
        top.addWidget(self.meta_badge)

        self.deps_badge = QLabel()
        top.addWidget(self.deps_badge)

        top.addStretch(1)

        self.kill_port_btn = QPushButton("FREE PORT")
        self.kill_port_btn.setObjectName("WarnBtn")
        self.kill_port_btn.setIconSize(QSize(13, 13))
        self.kill_port_btn.setVisible(False)
        self.kill_port_btn.clicked.connect(
            lambda: self.server.port and self.kill_port_clicked.emit(self.server.port, self.server.id)
        )
        top.addWidget(self.kill_port_btn)

        self.start_stop_btn = QPushButton()
        self.start_stop_btn.setObjectName("StartBtn")
        self.start_stop_btn.setIconSize(QSize(13, 13))
        self.start_stop_btn.setFixedWidth(34)
        self.start_stop_btn.setAccessibleName(f"Start or stop {server.name}")
        self.start_stop_btn.clicked.connect(self._on_start_stop)
        top.addWidget(self.start_stop_btn)

        self.restart_btn = QPushButton()
        self.restart_btn.setObjectName("GhostBtn")
        self.restart_btn.setIconSize(QSize(14, 14))
        self.restart_btn.setFixedWidth(32)
        self.restart_btn.setAccessibleName(f"Restart {server.name}")
        self.restart_btn.setToolTip("Restart server (Ctrl+R)")
        self.restart_btn.clicked.connect(lambda: self.restart_clicked.emit(self.server.id))
        top.addWidget(self.restart_btn)

        install_label = (
            "NPM I"
            if server.server_type == ServerType.NODE.value
            else ("PIP INSTALL" if server.server_type == ServerType.PYTHON.value else "INSTALL")
        )
        self.install_btn = QPushButton(install_label)
        self.install_btn.setObjectName("GhostBtn")
        self.install_btn.setIconSize(QSize(13, 13))
        self.install_btn.setToolTip("Install dependencies in one click")
        self.install_btn.clicked.connect(lambda: self.install_clicked.emit(self.server.id, False))
        top.addWidget(self.install_btn)

        self.claude_btn = QPushButton("CLAUDE")
        self.claude_btn.setObjectName("ClaudeGhostBtn")
        self.claude_btn.setIconSize(QSize(13, 13))
        self.claude_btn.setToolTip("Launch Claude Code in this folder")
        self.claude_btn.clicked.connect(lambda: self.open_claude_clicked.emit(self.server.working_dir))
        top.addWidget(self.claude_btn)

        if server.url:
            self.open_url_btn = QPushButton()
            self.open_url_btn.setObjectName("GhostBtn")
            self.open_url_btn.setIconSize(QSize(14, 14))
            self.open_url_btn.setFixedWidth(30)
            self.open_url_btn.setAccessibleName(f"Open {server.name} in browser")
            self.open_url_btn.setToolTip(f"Open {server.url}")
            self.open_url_btn.clicked.connect(lambda: self.open_url_clicked.emit(self.server.url))
            top.addWidget(self.open_url_btn)
        else:
            self.open_url_btn = None

        self.more_btn = QPushButton()
        self.more_btn.setObjectName("GhostBtn")
        self.more_btn.setIconSize(QSize(14, 14))
        self.more_btn.setFixedWidth(30)
        self.more_btn.setAccessibleName(f"More actions for {server.name}")
        self.more_btn.setToolTip("More actions (VS Code, Explorer, .env, Edit, Delete)")
        self.more_btn.clicked.connect(self._show_more_menu)
        top.addWidget(self.more_btn)

        root.addLayout(top)

        bottom = QHBoxLayout()
        bottom.setSpacing(12)

        self.path_lbl = ElidedLabel(server.working_dir, Qt.TextElideMode.ElideMiddle)
        self.path_lbl.setToolTip(server.working_dir)
        bottom.addWidget(self.path_lbl, 1)

        self.stats_label = QLabel("")
        stats_font = QFont("Cascadia Code", 9)
        stats_font.setStyleHint(QFont.StyleHint.Monospace)
        self.stats_label.setFont(stats_font)
        bottom.addWidget(self.stats_label)

        root.addLayout(bottom)
        outer.addLayout(root, 1)

        self.apply_theme(theme)

    def apply_theme(self, theme: str) -> None:
        self._theme = theme
        t = get_tokens(theme)
        self.name_label.setStyleSheet(
            f"font-size: 13px; font-weight: 800; letter-spacing: 0.3px; color: {t['text_primary']};"
        )
        self.meta_badge.setStyleSheet(
            f"background-color: {t['badge_neutral_bg']}; color: {t['badge_neutral_fg']}; "
            f"border: 2px solid {t['badge_neutral_border']}; "
            "border-radius: 0px; padding: 1px 7px; font-size: 11px; font-weight: 700;"
        )
        self.path_lbl.setStyleSheet(f"color: {t['text_muted']}; font-size: 11px;")
        self.kill_port_btn.setIcon(svg_icon("alert", t["warn_fg"], 13))
        self.restart_btn.setIcon(svg_icon("refresh", t["icon_normal"], 13))
        self.claude_btn.setIcon(svg_icon("claude", t["claude_fg"], 13))
        if self.open_url_btn:
            self.open_url_btn.setIcon(svg_icon("external", t["icon_normal"], 14))
        self.more_btn.setIcon(svg_icon("more", t["icon_normal"], 14))
        self._sync_shadow()
        self.set_deps_present(self._has_deps)
        self.set_status(self._status)
        if self._status != ServerStatus.RUNNING.value:
            self.update_stats(0.0, 0.0, 0, self._last_occupant)

    def _sync_shadow(self) -> None:
        self.update()

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        t = get_tokens(self._theme)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        card_rect = self.rect().adjusted(1, 1, -5, -5)
        shadow_col = t["card_shadow_selected"] if self._selected else t["card_shadow"]
        painter.fillRect(card_rect.translated(4, 4), QColor(shadow_col))

        if self._selected:
            bg = t["card_selected_bg"]
            border = t["card_selected_border"]
        elif self._hovered:
            bg = t["card_hover"]
            border = t["border_hover"]
        else:
            bg = t["card_bg"]
            border = t["border"]

        painter.fillRect(card_rect, QColor(bg))
        pen = QPen(QColor(border), 2)
        pen.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        painter.setPen(pen)
        painter.drawRect(card_rect)

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self.server.id)
        super().mousePressEvent(event)

    def set_selected(self, is_selected: bool) -> None:
        self._selected = is_selected
        self.setProperty("selected", "true" if is_selected else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self._sync_shadow()

    def set_deps_present(self, present: bool) -> None:
        self._has_deps = present
        if self.server.server_type == ServerType.CUSTOM.value or present:
            self.deps_badge.setVisible(False)
            return
        t = get_tokens(self._theme)
        self.deps_badge.setVisible(True)
        dep_name = "NODE_MODULES" if self.server.server_type == ServerType.NODE.value else "VENV"
        self.deps_badge.setText(f"{dep_name} MISSING")
        self.deps_badge.setStyleSheet(
            f"background-color: {t['warn_bg']}; color: {t['warn_fg']}; "
            f"border: 2px solid {t['warn_border']}; "
            "border-radius: 0px; padding: 1px 7px; font-size: 10px; font-weight: 800;"
        )

    def set_status(self, status_val: str) -> None:
        self._status = status_val
        t = get_tokens(self._theme)
        dot_map = {
            ServerStatus.STOPPED.value: (t["accent_stopped"], "Stopped"),
            ServerStatus.INSTALLING.value: (t["accent_installing"], "Installing dependencies..."),
            ServerStatus.STARTING.value: (t["accent_starting"], "Starting..."),
            ServerStatus.RUNNING.value: (t["accent_running"], "Running"),
            ServerStatus.CRASHED.value: (t["accent_crashed"], "Crashed"),
        }
        dot_color, dot_tip = dot_map.get(status_val, (t["accent_stopped"], status_val.title()))
        self.status_dot.setStyleSheet(
            f"background-color: {dot_color}; border-radius: 5px; border: none;"
        )
        self.status_dot.setToolTip(f"Status: {dot_tip}")

        is_active = status_val in (
            ServerStatus.RUNNING.value,
            ServerStatus.STARTING.value,
            ServerStatus.INSTALLING.value,
        )
        if is_active:
            self.start_stop_btn.setObjectName("StopBtn")
            self.start_stop_btn.setIcon(svg_icon("square", t["stop_fg"], 12))
            self.start_stop_btn.setToolTip("Stop server")
            self.install_btn.setEnabled(False)
            self.install_btn.setIcon(svg_icon("package", t["icon_disabled"], 13))
        else:
            self.start_stop_btn.setObjectName("StartBtn")
            self.start_stop_btn.setIcon(svg_icon("play", t["start_fg"], 13))
            self.start_stop_btn.setToolTip("Start server")
            self.install_btn.setEnabled(True)
            self.install_btn.setIcon(svg_icon("package", t["icon_normal"], 13))

        self.start_stop_btn.style().unpolish(self.start_stop_btn)
        self.start_stop_btn.style().polish(self.start_stop_btn)

    def update_stats(
        self,
        cpu: float,
        ram_mb: float,
        uptime_sec: int,
        occupant: Optional[PortOccupant],
    ) -> None:
        self._last_occupant = occupant
        t = get_tokens(self._theme)
        if self._status == ServerStatus.RUNNING.value:
            self.stats_label.setText(
                f"CPU {cpu:.1f}%  |  {ram_mb:.0f} MB  |  UP {_format_uptime(uptime_sec)}"
            )
            self.stats_label.setStyleSheet(f"color: {t['text_secondary']}; font-size: 11px;")
            self.kill_port_btn.setVisible(False)
        else:
            if occupant:
                self.stats_label.setText(
                    f"PORT {occupant.port} BUSY · {occupant.name} (PID {occupant.pid})"
                )
                self.stats_label.setStyleSheet(
                    f"color: {t['log_warn']}; font-size: 11px; font-weight: 700;"
                )
                self.kill_port_btn.setVisible(True)
                self.kill_port_btn.setToolTip(
                    f"Terminate {occupant.name} (PID {occupant.pid}) on port {occupant.port}"
                )
            else:
                self.stats_label.setText("")
                self.stats_label.setStyleSheet(f"color: {t['text_muted']}; font-size: 11px;")
                self.kill_port_btn.setVisible(False)

    def _on_start_stop(self) -> None:
        if self._status in (
            ServerStatus.RUNNING.value,
            ServerStatus.STARTING.value,
            ServerStatus.INSTALLING.value,
        ):
            self.stop_clicked.emit(self.server.id)
        else:
            self.start_clicked.emit(self.server.id)

    def _show_more_menu(self) -> None:
        t = get_tokens(self._theme)
        menu = QMenu(self)
        if self.server.url:
            act_url = menu.addAction(svg_icon("external", t["claude_fg"], 14), f"Open {self.server.url}")
            act_url.triggered.connect(lambda: self.open_url_clicked.emit(self.server.url))

        act_vscode = menu.addAction(svg_icon("code", t["icon_normal"], 14), "Open in VS Code")
        act_vscode.triggered.connect(lambda: self.open_vscode_clicked.emit(self.server.working_dir))

        act_claude = menu.addAction(svg_icon("claude", t["claude_fg"], 14), "Launch Claude Code")
        act_claude.triggered.connect(lambda: self.open_claude_clicked.emit(self.server.working_dir))

        act_folder = menu.addAction(svg_icon("folder", t["icon_normal"], 14), "Open Folder in Explorer")
        act_folder.triggered.connect(lambda: self.open_folder_clicked.emit(self.server.working_dir))

        act_env = menu.addAction(svg_icon("sliders", t["icon_normal"], 14), "Edit .env File")
        act_env.triggered.connect(lambda: self.edit_env_clicked.emit(self.server.id))

        menu.addSeparator()
        act_clean = menu.addAction(svg_icon("package", t["log_warn"], 14), "Clean Reinstall Dependencies")
        act_clean.setEnabled(self._status in (ServerStatus.STOPPED.value, ServerStatus.CRASHED.value))
        act_clean.triggered.connect(lambda: self.install_clicked.emit(self.server.id, True))

        menu.addSeparator()
        act_edit = menu.addAction(svg_icon("edit", t["icon_normal"], 14), "Edit Server")
        act_edit.triggered.connect(lambda: self.edit_server_clicked.emit(self.server.id))

        act_delete = menu.addAction(svg_icon("trash", t["stop_fg"], 14), "Delete Server")
        act_delete.triggered.connect(lambda: self.delete_server_clicked.emit(self.server.id))

        menu.exec(self.more_btn.mapToGlobal(self.more_btn.rect().bottomLeft()))
