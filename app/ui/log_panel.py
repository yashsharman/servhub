"""Integrated live log viewer with search, copy, auto-scroll, and theme-aware coloring."""

from __future__ import annotations

import html
from collections import deque
from typing import Deque, Dict, List

from PySide6.QtCore import QSize, QTimer
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.icons import svg_icon
from app.ui.styles import get_tokens

MAX_LOG_LINES = 2500


class LogPanel(QWidget):
    def __init__(self, theme: str = "light", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LogContainer")
        self._theme = theme
        self._buffers: Dict[str, Deque[str]] = {}
        self._server_names: Dict[str, str] = {}
        self._current_server_id: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 10, 16, 12)
        layout.setSpacing(8)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.icon_lbl = QLabel()
        toolbar.addWidget(self.icon_lbl)

        self.title_lbl = QLabel("CONSOLE OUTPUT")
        toolbar.addWidget(self.title_lbl)

        self.server_combo = QComboBox()
        self.server_combo.setMinimumWidth(200)
        self.server_combo.currentIndexChanged.connect(self._on_combo_changed)
        toolbar.addWidget(self.server_combo)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter logs (e.g. ERROR, 8000, uvicorn)...")
        self.search_input.setClearButtonEnabled(True)
        self._search_action = self.search_input.addAction(
            svg_icon("search", "#64748b", 13), QLineEdit.ActionPosition.LeadingPosition
        )
        self.search_input.textChanged.connect(self._render_current)
        toolbar.addWidget(self.search_input, 1)

        self.autoscroll_cb = QCheckBox("AUTO-SCROLL")
        self.autoscroll_cb.setChecked(True)
        toolbar.addWidget(self.autoscroll_cb)

        self.copy_btn = QPushButton("COPY")
        self.copy_btn.setObjectName("IconBtn")
        self.copy_btn.setIconSize(QSize(13, 13))
        self.copy_btn.setToolTip("Copy console logs to clipboard")
        self.copy_btn.clicked.connect(self.copy_current)
        toolbar.addWidget(self.copy_btn)

        self.clear_btn = QPushButton("CLEAR")
        self.clear_btn.setObjectName("IconBtn")
        self.clear_btn.setIconSize(QSize(13, 13))
        self.clear_btn.setToolTip("Clear logs (Ctrl+L)")
        self.clear_btn.clicked.connect(self.clear_current)
        toolbar.addWidget(self.clear_btn)

        layout.addLayout(toolbar)

        self.text_edit = QPlainTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setMaximumBlockCount(MAX_LOG_LINES)
        self.text_edit.setPlaceholderText("Select a server or click Start to stream live logs here...")
        font = QFont("Cascadia Code", 9)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.text_edit.setFont(font)
        layout.addWidget(self.text_edit, 1)

        self.apply_theme(theme)

    def apply_theme(self, theme: str) -> None:
        self._theme = theme
        t = get_tokens(theme)
        self.icon_lbl.setPixmap(svg_icon("terminal", t["icon_normal"], 15).pixmap(15, 15))
        self.title_lbl.setStyleSheet(
            f"font-weight: 800; font-size: 12px; letter-spacing: 0.6px; color: {t['text_primary']};"
        )
        self._search_action.setIcon(svg_icon("search", t["icon_muted"], 13))
        self.copy_btn.setIcon(svg_icon("copy", t["icon_normal"], 13))
        self.clear_btn.setIcon(svg_icon("trash", t["icon_normal"], 13))
        self.text_edit.setStyleSheet(
            f"QPlainTextEdit {{ background-color: {t['log_surface_bg']}; "
            f"border: 2px solid {t['border']}; border-radius: 0px; "
            f"padding: 10px; color: {t['log_text']}; }}"
        )
        self._render_current()

    def set_servers(self, servers: List[tuple[str, str]]) -> None:
        prev_id = self._current_server_id
        self.server_combo.blockSignals(True)
        self.server_combo.clear()
        self._server_names = dict(servers)
        for sid, name in servers:
            self._buffers.setdefault(sid, deque(maxlen=MAX_LOG_LINES))
            self.server_combo.addItem(name, sid)

        if prev_id and prev_id in self._server_names:
            idx = self.server_combo.findData(prev_id)
            if idx >= 0:
                self.server_combo.setCurrentIndex(idx)
        elif servers:
            self._current_server_id = servers[0][0]
        self.server_combo.blockSignals(False)
        self._render_current()

    def select_server(self, server_id: str) -> None:
        idx = self.server_combo.findData(server_id)
        if idx >= 0 and idx != self.server_combo.currentIndex():
            self.server_combo.setCurrentIndex(idx)
        elif self._current_server_id != server_id:
            self._current_server_id = server_id
            self._render_current()

    def _on_combo_changed(self, idx: int) -> None:
        sid = self.server_combo.itemData(idx)
        if sid:
            self._current_server_id = sid
            self._render_current()

    def append_log(self, server_id: str, line: str) -> None:
        buf = self._buffers.setdefault(server_id, deque(maxlen=MAX_LOG_LINES))
        buf.append(line)
        if server_id == self._current_server_id:
            needle = self.search_input.text().strip().lower()
            if not needle or needle in line.lower():
                if self.text_edit.toPlainText().startswith("No log lines match "):
                    self.text_edit.clear()
                self._append_formatted_line(line)

    def copy_current(self) -> None:
        QApplication.clipboard().setText(self.text_edit.toPlainText())
        self.copy_btn.setText("COPIED")
        QTimer.singleShot(1400, lambda: self.copy_btn.setText("COPY"))

    def clear_current(self) -> None:
        if self._current_server_id and self._current_server_id in self._buffers:
            self._buffers[self._current_server_id].clear()
        self.text_edit.clear()

    def _render_current(self) -> None:
        self.text_edit.clear()
        if not self._current_server_id:
            return
        t = get_tokens(self._theme)
        buf = self._buffers.get(self._current_server_id, deque())
        needle = self.search_input.text().strip().lower()
        matched = 0
        for line in buf:
            if not needle or needle in line.lower():
                self._append_formatted_line(line)
                matched += 1
        if buf and needle and matched == 0:
            escaped_q = html.escape(self.search_input.text().strip())
            self.text_edit.appendHtml(
                f'<span style="color:{t["text_muted"]};">No log lines match "{escaped_q}".</span>'
            )

    def _append_formatted_line(self, line: str) -> None:
        t = get_tokens(self._theme)
        lower = line.lower()
        color = t["log_text"]
        if "[error]" in lower or "traceback" in lower or "exception" in lower or "error:" in lower:
            color = t["log_err"]
        elif "[warn]" in lower or "warning" in lower:
            color = t["log_warn"]
        elif "[success]" in lower or "application startup complete" in lower or "ready in" in lower:
            color = t["log_ok"]
        elif "[cmd]" in lower or "[install]" in lower or "[info]" in lower or "[exit]" in lower:
            color = t["log_info"]

        escaped = html.escape(line)
        self.text_edit.appendHtml(
            f'<span style="color:{color}; white-space:pre-wrap;">{escaped}</span>'
        )
        if self.autoscroll_cb.isChecked():
            cursor = self.text_edit.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.text_edit.setTextCursor(cursor)
