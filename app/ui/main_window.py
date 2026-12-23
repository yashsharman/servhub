"""Main application window with groups sidebar, server cards, live logs, theme switcher, and tray."""

from __future__ import annotations

import os
import shutil
import subprocess
import webbrowser
from pathlib import Path
from typing import Dict, Optional

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QKeySequence, QPainter, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from app.config_manager import ConfigManager
from app.models import ServerConfig, ServerGroup, ServerStatus
from app.port_utils import PortOccupant, kill_port
from app.process_manager import ProcessManager
from app.ui.dialogs import EnvEditorDialog, GroupDialog, ServerDialog
from app.ui.icons import svg_icon
from app.ui.log_panel import LogPanel
from app.ui.server_card import ServerCard
from app.ui.styles import build_palette, build_stylesheet, get_tokens
from app.ui.widgets import ElidedLabel, apply_hard_shadow


def _create_app_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setBrush(QColor("#00D3F2"))
    painter.setPen(QColor("#ffffff"))
    painter.drawRect(4, 4, 55, 55)
    painter.setBrush(QColor("#000000"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon([QPoint(23, 18), QPoint(47, 32), QPoint(23, 46)])
    painter.end()
    return QIcon(pix)


class GroupCard(QFrame):
    clicked = Signal(str)
    start_group = Signal(str)
    stop_group = Signal(str)
    restart_group = Signal(str)
    edit_group = Signal(str)
    delete_group = Signal(str)

    def __init__(
        self,
        group_id: str,
        name: str,
        subtitle: str,
        tooltip: str = "",
        is_all: bool = False,
        theme: str = "light",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.group_id = group_id
        self.is_all = is_all
        self._theme = theme
        self._active = False
        self._hovered = False
        self._start_b: Optional[QPushButton] = None
        self._stop_b: Optional[QPushButton] = None
        self._more_b: Optional[QPushButton] = None
        self.setObjectName("GroupCard")
        self.setProperty("active", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if tooltip:
            self.setToolTip(tooltip)

        row = QHBoxLayout(self)
        row.setContentsMargins(10, 8, 8, 8)
        row.setSpacing(8)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedWidth(16)
        row.addWidget(self.icon_lbl)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(1)
        self.name_lbl = ElidedLabel(name)
        self.sub_lbl = ElidedLabel(subtitle)
        title_col.addWidget(self.name_lbl)
        title_col.addWidget(self.sub_lbl)
        row.addLayout(title_col, 1)

        if not is_all:
            btns = QHBoxLayout()
            btns.setContentsMargins(0, 0, 0, 0)
            btns.setSpacing(2)

            self._start_b = QPushButton()
            self._start_b.setObjectName("SidebarIconBtn")
            self._start_b.setIconSize(QSize(12, 12))
            self._start_b.setAccessibleName(f"Start {name}")
            self._start_b.setToolTip(f"Start {name}")
            self._start_b.clicked.connect(lambda: self.start_group.emit(self.group_id))

            self._stop_b = QPushButton()
            self._stop_b.setObjectName("SidebarIconBtn")
            self._stop_b.setIconSize(QSize(10, 10))
            self._stop_b.setAccessibleName(f"Stop {name}")
            self._stop_b.setToolTip(f"Stop {name}")
            self._stop_b.clicked.connect(lambda: self.stop_group.emit(self.group_id))

            self._more_b = QPushButton()
            self._more_b.setObjectName("SidebarIconBtn")
            self._more_b.setIconSize(QSize(12, 12))
            self._more_b.setAccessibleName(f"Options for {name}")
            self._more_b.setToolTip("Group options")
            self._more_b.clicked.connect(lambda: self._show_menu(self._more_b))

            btns.addWidget(self._start_b)
            btns.addWidget(self._stop_b)
            btns.addWidget(self._more_b)
            row.addLayout(btns)
            self._sync_action_visibility()

        self.apply_theme(theme)

    def apply_theme(self, theme: str) -> None:
        self._theme = theme
        t = get_tokens(theme)
        icon_name = "server" if self.is_all else "layers"
        self.icon_lbl.setPixmap(svg_icon(icon_name, t["icon_normal"], 14).pixmap(14, 14))
        self.name_lbl.setStyleSheet(
            f"font-weight: 600; font-size: 13px; color: {t['text_primary']};"
        )
        self.sub_lbl.setStyleSheet(f"font-size: 11px; color: {t['text_muted']};")
        if self._start_b:
            self._start_b.setIcon(svg_icon("play", t["accent_running"], 12))
        if self._stop_b:
            self._stop_b.setIcon(svg_icon("square", t["accent_crashed"], 10))
        if self._more_b:
            self._more_b.setIcon(svg_icon("more", t["icon_normal"], 12))

    def _sync_action_visibility(self) -> None:
        show = self._active or self._hovered
        if self._start_b:
            self._start_b.setVisible(show)
        if self._stop_b:
            self._stop_b.setVisible(show)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self._sync_action_visibility()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self._sync_action_visibility()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.group_id)
        super().mousePressEvent(event)

    def set_active(self, active: bool) -> None:
        self._active = active
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self._sync_action_visibility()

    def _show_menu(self, anchor: Optional[QPushButton]) -> None:
        if not anchor:
            return
        t = get_tokens(self._theme)
        menu = QMenu(self)
        act_restart = menu.addAction(svg_icon("refresh", t["icon_normal"], 14), "Restart Group")
        act_restart.triggered.connect(lambda: self.restart_group.emit(self.group_id))
        menu.addSeparator()
        act_edit = menu.addAction(svg_icon("edit", t["icon_normal"], 14), "Edit Group")
        act_edit.triggered.connect(lambda: self.edit_group.emit(self.group_id))
        act_del = menu.addAction(svg_icon("trash", t["stop_fg"], 14), "Delete Group")
        act_del.triggered.connect(lambda: self.delete_group.emit(self.group_id))
        menu.exec(anchor.mapToGlobal(anchor.rect().bottomLeft()))


class MainWindow(QMainWindow):
    ALL_GROUP_ID = "__ALL__"
    HEADER_HEIGHT = 64

    def __init__(self, config_manager: ConfigManager, process_manager: ProcessManager) -> None:
        super().__init__()
        self.cfg_mgr = config_manager
        self.proc_mgr = process_manager
        self.proc_mgr.set_servers(self.cfg_mgr.config.servers)

        self._theme: str = self.cfg_mgr.config.theme or "slate"
        self._active_group_id: str = (
            self.cfg_mgr.config.groups[0].id
            if self.cfg_mgr.config.groups
            else self.ALL_GROUP_ID
        )
        self._selected_server_id: Optional[str] = (
            self.cfg_mgr.config.servers[0].id if self.cfg_mgr.config.servers else None
        )
        self._server_cards: Dict[str, ServerCard] = {}
        self._group_cards: Dict[str, GroupCard] = {}
        self._force_quit = False

        self.setWindowTitle("Server Launcher")
        self.resize(1300, 850)
        self._app_icon = _create_app_icon()
        self.setWindowIcon(self._app_icon)

        self._build_ui()
        self._build_shortcuts()
        self._build_tray()
        self._connect_signals()
        self.apply_theme(self._theme)
        self._refresh_all()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootWidget")
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(280)
        sb_outer = QVBoxLayout(sidebar)
        sb_outer.setContentsMargins(0, 0, 0, 0)
        sb_outer.setSpacing(0)

        # Brand Header — exact 64px height matching TopBar
        sb_brand = QWidget()
        sb_brand.setObjectName("SidebarBrand")
        sb_brand.setFixedHeight(self.HEADER_HEIGHT)
        brand_row = QHBoxLayout(sb_brand)
        brand_row.setContentsMargins(16, 0, 12, 0)
        brand_row.setSpacing(10)

        brand_icon = QLabel()
        brand_icon.setPixmap(self._app_icon.pixmap(28, 28))
        brand_row.addWidget(brand_icon)

        brand_text = QVBoxLayout()
        brand_text.setContentsMargins(0, 0, 0, 0)
        brand_text.setSpacing(1)
        brand_text.addStretch()
        self.brand_title = QLabel("SERVHUB")
        self.brand_sub = QLabel("SERVER LAUNCHER")
        brand_text.addWidget(self.brand_title)
        brand_text.addWidget(self.brand_sub)
        brand_text.addStretch()
        brand_row.addLayout(brand_text, 1)

        self.theme_btn = QPushButton()
        self.theme_btn.setObjectName("GhostBtn")
        self.theme_btn.setFixedWidth(30)
        self.theme_btn.setIconSize(QSize(15, 15))
        self.theme_btn.setAccessibleName("Toggle light or dark theme")
        self.theme_btn.clicked.connect(self._toggle_theme)
        brand_row.addWidget(self.theme_btn)

        sb_outer.addWidget(sb_brand)

        # Sidebar Body
        sb_body = QWidget()
        sb_layout = QVBoxLayout(sb_body)
        sb_layout.setContentsMargins(14, 14, 14, 14)
        sb_layout.setSpacing(10)

        grp_hdr = QHBoxLayout()
        self.grp_lbl = QLabel("GROUPS")
        grp_hdr.addWidget(self.grp_lbl)
        grp_hdr.addStretch()
        self.new_grp_btn = QPushButton("NEW")
        self.new_grp_btn.setObjectName("GhostBtn")
        self.new_grp_btn.setIconSize(QSize(13, 13))
        self.new_grp_btn.setToolTip("Create a new server group")
        self.new_grp_btn.clicked.connect(self._add_group)
        grp_hdr.addWidget(self.new_grp_btn)
        sb_layout.addLayout(grp_hdr)

        self.groups_scroll = QScrollArea()
        self.groups_scroll.setWidgetResizable(True)
        self.groups_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.groups_scroll.viewport().setObjectName("ScrollViewport")
        self.groups_scroll.viewport().setAutoFillBackground(False)
        self.groups_container = QWidget()
        self.groups_container.setObjectName("ScrollContainer")
        self.groups_container.setAutoFillBackground(False)
        self.groups_layout = QVBoxLayout(self.groups_container)
        self.groups_layout.setContentsMargins(0, 0, 0, 0)
        self.groups_layout.setSpacing(6)
        self.groups_layout.addStretch()
        self.groups_scroll.setWidget(self.groups_container)
        sb_layout.addWidget(self.groups_scroll, 1)

        self.divider_bot = QFrame()
        self.divider_bot.setFixedHeight(2)
        sb_layout.addWidget(self.divider_bot)

        io_row = QHBoxLayout()
        io_row.setSpacing(8)
        self.imp_btn = QPushButton("IMPORT")
        self.imp_btn.setIconSize(QSize(13, 13))
        self.imp_btn.setToolTip("Import servers & groups from JSON")
        self.imp_btn.clicked.connect(self._import_config)

        self.exp_btn = QPushButton("EXPORT")
        self.exp_btn.setIconSize(QSize(13, 13))
        self.exp_btn.setToolTip("Export servers & groups to JSON")
        self.exp_btn.clicked.connect(self._export_config)

        io_row.addWidget(self.imp_btn, 1)
        io_row.addWidget(self.exp_btn, 1)
        sb_layout.addLayout(io_row)

        self.stop_all_btn = QPushButton("STOP ALL RUNNING")
        self.stop_all_btn.setObjectName("StopBtn")
        self.stop_all_btn.setIconSize(QSize(13, 13))
        self.stop_all_btn.clicked.connect(self._stop_all_servers)
        sb_layout.addWidget(self.stop_all_btn)

        sb_outer.addWidget(sb_body, 1)
        main_layout.addWidget(sidebar)

        # Right Main Content Area
        right_area = QWidget()
        right_layout = QVBoxLayout(right_area)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        topbar = QWidget()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(self.HEADER_HEIGHT)
        tb_layout = QHBoxLayout(topbar)
        tb_layout.setContentsMargins(16, 0, 16, 0)
        tb_layout.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)
        title_col.addStretch()
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        title_row.setSpacing(10)

        self.view_title = QLabel("All Servers")
        title_row.addWidget(self.view_title, 0, Qt.AlignmentFlag.AlignVCenter)

        self.running_badge = QLabel("0 / 6 running")
        self.running_badge.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        title_row.addWidget(self.running_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        title_col.addLayout(title_row)

        self.view_subtitle = QLabel("Manage and monitor your local development services")
        title_col.addWidget(self.view_subtitle)
        title_col.addStretch()

        tb_layout.addLayout(title_col)
        tb_layout.addStretch(1)

        self.server_search = QLineEdit()
        self.server_search.setPlaceholderText("Search (Ctrl+F)...")
        self.server_search.setFixedWidth(210)
        self.server_search.setClearButtonEnabled(True)
        self._search_action = self.server_search.addAction(
            svg_icon("search", "#64748b", 13), QLineEdit.ActionPosition.LeadingPosition
        )
        self.server_search.textChanged.connect(self._filter_servers)
        tb_layout.addWidget(self.server_search)

        self.top_start_btn = QPushButton("START GROUP")
        self.top_start_btn.setObjectName("StartBtn")
        self.top_start_btn.setIconSize(QSize(12, 12))
        self.top_start_btn.clicked.connect(self._start_active_view)
        tb_layout.addWidget(self.top_start_btn)

        self.top_restart_btn = QPushButton("RESTART GROUP")
        self.top_restart_btn.setIconSize(QSize(13, 13))
        self.top_restart_btn.setToolTip("Restart all servers in this view")
        self.top_restart_btn.clicked.connect(self._restart_active_view)
        tb_layout.addWidget(self.top_restart_btn)

        self.top_stop_btn = QPushButton("STOP GROUP")
        self.top_stop_btn.setObjectName("StopBtn")
        self.top_stop_btn.setIconSize(QSize(11, 11))
        self.top_stop_btn.clicked.connect(self._stop_active_view)
        tb_layout.addWidget(self.top_stop_btn)

        self.add_srv_btn = QPushButton("ADD SERVER")
        self.add_srv_btn.setObjectName("PrimaryBtn")
        self.add_srv_btn.setIconSize(QSize(13, 13))
        self.add_srv_btn.setToolTip("Add a new server (Ctrl+N)")
        self.add_srv_btn.clicked.connect(self._add_server)
        tb_layout.addWidget(self.add_srv_btn)

        right_layout.addWidget(topbar)

        # Splitter: Server Cards (top) + Live Logs (bottom)
        splitter = QSplitter(Qt.Orientation.Vertical)

        self.servers_scroll = QScrollArea()
        self.servers_scroll.setWidgetResizable(True)
        self.servers_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.servers_scroll.viewport().setObjectName("ScrollViewport")
        self.servers_scroll.viewport().setAutoFillBackground(False)
        self.servers_container = QWidget()
        self.servers_container.setObjectName("ScrollContainer")
        self.servers_container.setAutoFillBackground(False)
        self.servers_layout = QVBoxLayout(self.servers_container)
        self.servers_layout.setContentsMargins(16, 14, 20, 18)
        self.servers_layout.setSpacing(12)
        self.servers_layout.addStretch()
        self.servers_scroll.setWidget(self.servers_container)

        self.log_panel = LogPanel(theme=self._theme)

        splitter.addWidget(self.servers_scroll)
        splitter.addWidget(self.log_panel)
        splitter.setSizes([500, 270])

        right_layout.addWidget(splitter, 1)
        main_layout.addWidget(right_area, 1)

    def apply_theme(self, theme: str) -> None:
        self._theme = theme
        t = get_tokens(theme)

        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setPalette(build_palette(theme))
            app.setStyleSheet(build_stylesheet(theme))

        self.brand_title.setStyleSheet(
            f"font-size: 14px; font-weight: 900; letter-spacing: 0.5px; color: {t['text_primary']};"
        )
        self.brand_sub.setStyleSheet(
            f"font-size: 10px; font-weight: 700; letter-spacing: 1px; color: {t['text_muted']};"
        )
        self.grp_lbl.setStyleSheet(
            f"font-size: 11px; font-weight: 800; color: {t['text_muted']}; letter-spacing: 1.2px;"
        )
        self.divider_bot.setStyleSheet(f"background-color: {t['border']}; border: none;")

        if theme == "slate":
            self.theme_btn.setIcon(svg_icon("sliders", t["icon_normal"], 15))
            self.theme_btn.setToolTip("Theme: Slate (click for Dark)")
        elif theme == "dark":
            self.theme_btn.setIcon(svg_icon("moon", t["icon_normal"], 15))
            self.theme_btn.setToolTip("Theme: Dark (click for Light)")
        else:
            self.theme_btn.setIcon(svg_icon("sun", t["icon_normal"], 15))
            self.theme_btn.setToolTip("Theme: Light (click for Slate)")

        self.new_grp_btn.setIcon(svg_icon("plus", t["icon_normal"], 13))
        self.imp_btn.setIcon(svg_icon("download", t["icon_normal"], 13))
        self.exp_btn.setIcon(svg_icon("upload", t["icon_normal"], 13))
        self.stop_all_btn.setIcon(svg_icon("power", t["stop_fg"], 13))

        self.view_title.setStyleSheet(
            f"font-size: 16px; font-weight: 900; letter-spacing: 0.4px; color: {t['text_primary']};"
        )
        self.view_subtitle.setStyleSheet(f"font-size: 12px; font-weight: 500; color: {t['text_muted']};")
        self._search_action.setIcon(svg_icon("search", t["icon_muted"], 13))
        self.top_start_btn.setIcon(svg_icon("play", t["start_fg"], 12))
        self.top_restart_btn.setIcon(svg_icon("refresh", t["icon_normal"], 13))
        self.top_stop_btn.setIcon(svg_icon("square", t["stop_fg"], 11))
        self.add_srv_btn.setIcon(svg_icon("plus", t["primary_fg"], 13))
        apply_hard_shadow(self.add_srv_btn, t["primary_shadow"], 3, 3)

        for card in self._group_cards.values():
            card.apply_theme(theme)
        for card in self._server_cards.values():
            card.apply_theme(theme)
        self.log_panel.apply_theme(theme)
        self._update_running_badge()

    def _toggle_theme(self) -> None:
        order = ("slate", "dark", "light")
        idx = order.index(self._theme) if self._theme in order else 0
        new_theme = order[(idx + 1) % len(order)]
        self.cfg_mgr.config.theme = new_theme
        self.cfg_mgr.save()
        self.apply_theme(new_theme)

    def _build_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+F"), self, activated=lambda: self.server_search.setFocus())
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.log_panel.clear_current)
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self._add_server)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self._restart_selected_server)
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._toggle_selected_server)
        QShortcut(QKeySequence("Escape"), self, activated=self._clear_active_filter)
        QShortcut(
            QKeySequence("Up"),
            self.servers_scroll,
            activated=lambda: self._step_selection(-1),
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        QShortcut(
            QKeySequence("Down"),
            self.servers_scroll,
            activated=lambda: self._step_selection(1),
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        QShortcut(QKeySequence("Alt+Up"), self, activated=lambda: self._step_selection(-1))
        QShortcut(QKeySequence("Alt+Down"), self, activated=lambda: self._step_selection(1))

    def _clear_active_filter(self) -> None:
        if self.server_search.text():
            self.server_search.clear()
        elif self.log_panel.search_input.text():
            self.log_panel.search_input.clear()

    def _step_selection(self, delta: int) -> None:
        ids = list(self._server_cards.keys())
        if not ids:
            return
        if self._selected_server_id not in ids:
            self._select_server(ids[0])
            return
        idx = (ids.index(self._selected_server_id) + delta) % len(ids)
        self._select_server(ids[idx])

    def _toggle_selected_server(self) -> None:
        if not self._selected_server_id:
            return
        st = self.proc_mgr.get_state(self._selected_server_id)
        if st.status in (ServerStatus.RUNNING, ServerStatus.STARTING, ServerStatus.INSTALLING):
            self.proc_mgr.stop_server(self._selected_server_id)
        else:
            self._start_and_select(self._selected_server_id)

    def _restart_selected_server(self) -> None:
        if self._selected_server_id:
            self._restart_and_select(self._selected_server_id)

    def _build_tray(self) -> None:
        self.tray_icon = QSystemTrayIcon(self._app_icon, self)
        self.tray_icon.setToolTip("Server Launcher")
        tray_menu = QMenu(self)

        act_show = QAction("Show Window", self)
        act_show.triggered.connect(self._show_from_tray)
        tray_menu.addAction(act_show)

        act_stop_all = QAction("Stop All Servers", self)
        act_stop_all.triggered.connect(self._stop_all_servers)
        tray_menu.addAction(act_stop_all)

        tray_menu.addSeparator()
        act_quit = QAction("Quit", self)
        act_quit.triggered.connect(self._quit_app)
        tray_menu.addAction(act_quit)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _connect_signals(self) -> None:
        self.proc_mgr.log_received.connect(self.log_panel.append_log)
        self.proc_mgr.status_changed.connect(self._on_server_status_changed)
        self.proc_mgr.stats_updated.connect(self._on_stats_updated)
        self.proc_mgr.deps_changed.connect(self._on_deps_changed)

    def _refresh_all(self) -> None:
        self.proc_mgr.set_servers(self.cfg_mgr.config.servers)
        self.log_panel.set_servers([(s.id, s.name) for s in self.cfg_mgr.config.servers])
        self._rebuild_groups()
        self._rebuild_server_cards()
        self._update_running_badge()

    def _rebuild_groups(self) -> None:
        while self.groups_layout.count() > 1:
            item = self.groups_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._group_cards.clear()

        total_cnt = len(self.cfg_mgr.config.servers)
        all_card = GroupCard(
            self.ALL_GROUP_ID,
            "All Servers",
            f"{total_cnt} service" if total_cnt == 1 else f"{total_cnt} services",
            is_all=True,
            theme=self._theme,
        )
        all_card.clicked.connect(self._select_group)
        self.groups_layout.insertWidget(self.groups_layout.count() - 1, all_card)
        self._group_cards[self.ALL_GROUP_ID] = all_card

        for grp in self.cfg_mgr.config.groups:
            cnt = len(grp.server_ids)
            card = GroupCard(
                grp.id,
                grp.name,
                f"{cnt} service" if cnt == 1 else f"{cnt} services",
                tooltip=grp.description,
                is_all=False,
                theme=self._theme,
            )
            card.clicked.connect(self._select_group)
            card.start_group.connect(self._start_group_by_id)
            card.stop_group.connect(self._stop_group_by_id)
            card.restart_group.connect(self._restart_group_by_id)
            card.edit_group.connect(self._edit_group)
            card.delete_group.connect(self._delete_group)
            self.groups_layout.insertWidget(self.groups_layout.count() - 1, card)
            self._group_cards[grp.id] = card

        if self._active_group_id not in self._group_cards:
            self._active_group_id = self.ALL_GROUP_ID
        for gid, card in self._group_cards.items():
            card.set_active(gid == self._active_group_id)

    def _get_visible_servers(self) -> list[ServerConfig]:
        servers = self.cfg_mgr.config.servers
        is_all = self._active_group_id == self.ALL_GROUP_ID
        if not is_all:
            grp = next((g for g in self.cfg_mgr.config.groups if g.id == self._active_group_id), None)
            if grp:
                id_set = set(grp.server_ids)
                servers = [s for s in servers if s.id in id_set]
                self.view_title.setText(grp.name.upper())
                self.view_subtitle.setText(
                    grp.description or f"{len(servers)} services in group · {grp.startup_delay_ms}ms stagger"
                )
            else:
                is_all = True

        if is_all:
            self.view_title.setText("ALL SERVERS")
            self.view_subtitle.setText("Manage and monitor all configured services")
            self.top_start_btn.setText("START ALL")
            self.top_restart_btn.setText("RESTART ALL")
            self.top_stop_btn.setText("STOP ALL")
        else:
            self.top_start_btn.setText("START GROUP")
            self.top_restart_btn.setText("RESTART GROUP")
            self.top_stop_btn.setText("STOP GROUP")

        needle = self.server_search.text().strip().lower()
        if needle:
            servers = [s for s in servers if needle in s.name.lower() or str(s.port or "") in needle]
        return servers

    def _rebuild_server_cards(self) -> None:
        while self.servers_layout.count() > 1:
            item = self.servers_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._server_cards.clear()

        visible = self._get_visible_servers()
        has_any = bool(visible)
        self.top_start_btn.setEnabled(has_any)
        self.top_restart_btn.setEnabled(has_any)
        self.top_stop_btn.setEnabled(has_any)

        if not visible:
            t = get_tokens(self._theme)
            empty = QLabel("No servers match this view. Click 'Add Server' or press Esc to clear your filter.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(f"color: {t['text_muted']}; padding: 48px; font-size: 13px;")
            self.servers_layout.insertWidget(0, empty)
            return

        for srv in visible:
            card = ServerCard(srv, self.proc_mgr.has_dependencies(srv), theme=self._theme)
            st = self.proc_mgr.get_state(srv.id)
            card.set_status(st.status.value)
            card.set_selected(srv.id == self._selected_server_id)

            card.selected.connect(self._select_server)
            card.start_clicked.connect(self._start_and_select)
            card.stop_clicked.connect(self.proc_mgr.stop_server)
            card.restart_clicked.connect(self._restart_and_select)
            card.install_clicked.connect(self._install_and_select)
            card.kill_port_clicked.connect(self._kill_port)
            card.open_url_clicked.connect(webbrowser.open)
            card.open_folder_clicked.connect(self._open_folder)
            card.open_vscode_clicked.connect(self._open_vscode)
            card.open_claude_clicked.connect(self._open_claude_code)
            card.edit_env_clicked.connect(self._edit_env)
            card.edit_server_clicked.connect(self._edit_server)
            card.delete_server_clicked.connect(self._delete_server)

            self.servers_layout.insertWidget(self.servers_layout.count() - 1, card)
            self._server_cards[srv.id] = card

    def _start_and_select(self, server_id: str) -> None:
        self._select_server(server_id)
        self.proc_mgr.start_server(server_id)

    def _restart_and_select(self, server_id: str) -> None:
        self._select_server(server_id)
        self.proc_mgr.restart_server(server_id)

    def _install_and_select(self, server_id: str, clean: bool) -> None:
        self._select_server(server_id)
        self.proc_mgr.install_dependencies(server_id, clean)

    def _filter_servers(self) -> None:
        self._rebuild_server_cards()

    def _select_group(self, group_id: str) -> None:
        self._active_group_id = group_id
        for gid, card in self._group_cards.items():
            card.set_active(gid == group_id)
        self._rebuild_server_cards()

    def _select_server(self, server_id: str) -> None:
        self._selected_server_id = server_id
        for sid, card in self._server_cards.items():
            card.set_selected(sid == server_id)
        self.log_panel.select_server(server_id)

    def _on_server_status_changed(self, server_id: str, status_val: str) -> None:
        if server_id in self._server_cards:
            self._server_cards[server_id].set_status(status_val)
        self._update_running_badge()

    def _on_stats_updated(
        self,
        server_id: str,
        cpu: float,
        ram_mb: float,
        uptime_sec: int,
        occupant: Optional[PortOccupant],
    ) -> None:
        if server_id in self._server_cards:
            self._server_cards[server_id].update_stats(cpu, ram_mb, uptime_sec, occupant)

    def _on_deps_changed(self, server_id: str, has_deps: bool) -> None:
        if server_id in self._server_cards:
            self._server_cards[server_id].set_deps_present(has_deps)

    def _update_running_badge(self) -> None:
        t = get_tokens(self._theme)
        running = self.proc_mgr.running_count()
        total = len(self.cfg_mgr.config.servers)
        self.running_badge.setText(f"{running} / {total} RUNNING")
        self.stop_all_btn.setEnabled(running > 0)
        if running > 0:
            self.running_badge.setStyleSheet(
                f"background-color: {t['running_bg']}; color: {t['running_fg']}; "
                f"border: 2px solid {t['running_border']}; "
                "border-radius: 0px; padding: 2px 9px; font-size: 10px; font-weight: 800;"
            )
        else:
            self.running_badge.setStyleSheet(
                f"background-color: {t['badge_neutral_bg']}; color: {t['text_muted']}; "
                f"border: 2px solid {t['badge_neutral_border']}; "
                "border-radius: 0px; padding: 2px 9px; font-size: 10px; font-weight: 800;"
            )

    def _kill_port(self, port: int, server_id: str) -> None:
        ok = kill_port(port)
        if ok:
            self.log_panel.append_log(server_id, f"[INFO] Freed port {port}.")
        else:
            QMessageBox.warning(
                self, "Port Busy", f"Could not kill process on port {port}. Try running as Administrator."
            )

    def _open_folder(self, path: str) -> None:
        if Path(path).exists():
            os.startfile(path)
        else:
            QMessageBox.warning(self, "Not Found", f"Directory does not exist:\n{path}")

    def _open_vscode(self, path: str) -> None:
        if Path(path).exists():
            subprocess.Popen(["code", path], shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            QMessageBox.warning(self, "Not Found", f"Directory does not exist:\n{path}")

    def _open_claude_code(self, path: str) -> None:
        if not Path(path).exists():
            QMessageBox.warning(self, "Not Found", f"Directory does not exist:\n{path}")
            return
        if shutil.which("wt"):
            subprocess.Popen(
                ["wt", "-d", path, "powershell", "-NoExit", "-Command", "claude"],
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            subprocess.Popen(
                ["powershell", "-NoExit", "-Command", "claude"],
                cwd=path,
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )

    def _edit_env(self, server_id: str) -> None:
        srv = next((s for s in self.cfg_mgr.config.servers if s.id == server_id), None)
        if srv:
            EnvEditorDialog(srv, theme=self._theme, parent=self).exec()

    # Group actions
    def _start_group_by_id(self, group_id: str) -> None:
        grp = next((g for g in self.cfg_mgr.config.groups if g.id == group_id), None)
        if grp:
            self.proc_mgr.start_group(grp)

    def _stop_group_by_id(self, group_id: str) -> None:
        grp = next((g for g in self.cfg_mgr.config.groups if g.id == group_id), None)
        if grp:
            self.proc_mgr.stop_group(grp)

    def _restart_group_by_id(self, group_id: str) -> None:
        grp = next((g for g in self.cfg_mgr.config.groups if g.id == group_id), None)
        if grp:
            self.proc_mgr.restart_group(grp)

    def _start_active_view(self) -> None:
        if self._active_group_id == self.ALL_GROUP_ID:
            all_grp = ServerGroup(
                id=self.ALL_GROUP_ID,
                name="All",
                server_ids=[s.id for s in self.cfg_mgr.config.servers],
                startup_delay_ms=600,
            )
            self.proc_mgr.start_group(all_grp)
        else:
            self._start_group_by_id(self._active_group_id)

    def _stop_active_view(self) -> None:
        if self._active_group_id == self.ALL_GROUP_ID:
            self._stop_all_servers()
        else:
            self._stop_group_by_id(self._active_group_id)

    def _restart_active_view(self) -> None:
        if self._active_group_id == self.ALL_GROUP_ID:
            all_grp = ServerGroup(
                id=self.ALL_GROUP_ID,
                name="All",
                server_ids=[s.id for s in self.cfg_mgr.config.servers],
                startup_delay_ms=300,
            )
            self.proc_mgr.restart_group(all_grp)
        else:
            self._restart_group_by_id(self._active_group_id)

    def _stop_all_servers(self) -> None:
        for srv in self.cfg_mgr.config.servers:
            self.proc_mgr.stop_server(srv.id)

    # CRUD: Servers & Groups
    def _add_server(self) -> None:
        dlg = ServerDialog(self)
        if dlg.exec():
            new_srv = dlg.get_server()
            self.cfg_mgr.config.servers.append(new_srv)
            if self._active_group_id != self.ALL_GROUP_ID:
                grp = next((g for g in self.cfg_mgr.config.groups if g.id == self._active_group_id), None)
                if grp:
                    grp.server_ids.append(new_srv.id)
            self.cfg_mgr.save()
            self._refresh_all()

    def _edit_server(self, server_id: str) -> None:
        idx = next((i for i, s in enumerate(self.cfg_mgr.config.servers) if s.id == server_id), -1)
        if idx < 0:
            return
        dlg = ServerDialog(self, server=self.cfg_mgr.config.servers[idx])
        if dlg.exec():
            self.cfg_mgr.config.servers[idx] = dlg.get_server()
            self.cfg_mgr.save()
            self._refresh_all()

    def _delete_server(self, server_id: str) -> None:
        srv = next((s for s in self.cfg_mgr.config.servers if s.id == server_id), None)
        if not srv:
            return
        reply = QMessageBox.question(
            self,
            "Delete Server",
            f"Remove '{srv.name}' from Server Launcher?\n(Files on disk will NOT be deleted.)",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.proc_mgr.stop_server(server_id)
        self.cfg_mgr.config.servers = [s for s in self.cfg_mgr.config.servers if s.id != server_id]
        for grp in self.cfg_mgr.config.groups:
            grp.server_ids = [sid for sid in grp.server_ids if sid != server_id]
        self.cfg_mgr.save()
        self._refresh_all()

    def _add_group(self) -> None:
        dlg = GroupDialog(self.cfg_mgr.config.servers, self)
        if dlg.exec():
            grp = dlg.get_group()
            self.cfg_mgr.config.groups.append(grp)
            self.cfg_mgr.save()
            self._active_group_id = grp.id
            self._refresh_all()

    def _edit_group(self, group_id: str) -> None:
        idx = next((i for i, g in enumerate(self.cfg_mgr.config.groups) if g.id == group_id), -1)
        if idx < 0:
            return
        dlg = GroupDialog(self.cfg_mgr.config.servers, self, group=self.cfg_mgr.config.groups[idx])
        if dlg.exec():
            self.cfg_mgr.config.groups[idx] = dlg.get_group()
            self.cfg_mgr.save()
            self._refresh_all()

    def _delete_group(self, group_id: str) -> None:
        grp = next((g for g in self.cfg_mgr.config.groups if g.id == group_id), None)
        if not grp:
            return
        reply = QMessageBox.question(self, "Delete Group", f"Delete group '{grp.name}'?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.cfg_mgr.config.groups = [g for g in self.cfg_mgr.config.groups if g.id != group_id]
        self.cfg_mgr.save()
        self._active_group_id = self.ALL_GROUP_ID
        self._refresh_all()

    # Import / Export
    def _export_config(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export Configuration", "servers_config.json", "JSON Files (*.json)"
        )
        if path:
            self.cfg_mgr.export_to(Path(path))
            QMessageBox.information(self, "Exported", f"Configuration saved to:\n{path}")

    def _import_config(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Configuration", "", "JSON Files (*.json)"
        )
        if path:
            try:
                self.cfg_mgr.import_from(Path(path))
                self.apply_theme(self.cfg_mgr.config.theme)
                self._refresh_all()
            except Exception as exc:
                QMessageBox.critical(self, "Import Failed", f"Invalid JSON config:\n{exc}")

    # Tray & Safe Exit
    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_from_tray()

    def _show_from_tray(self) -> None:
        self.showNormal()
        self.activateWindow()

    def _quit_app(self) -> None:
        running = self.proc_mgr.running_count()
        if running > 0:
            reply = QMessageBox.question(
                self,
                "Servers Running",
                f"{running} server(s) are still running.\nStop all servers and quit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self._force_quit = True
        self.proc_mgr.stop_all_sync()
        self.tray_icon.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        if self._force_quit:
            event.accept()
            return
        if self.cfg_mgr.config.minimize_to_tray:
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Server Launcher",
                "Minimized to system tray. Right-click tray icon to Quit.",
                QSystemTrayIcon.MessageIcon.Information,
                2000,
            )
        else:
            self._quit_app()
            if not self._force_quit:
                event.ignore()
