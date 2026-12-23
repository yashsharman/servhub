"""Dialogs for adding/editing servers, groups, and .env files."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from app.models import ServerConfig, ServerGroup, ServerType
from app.ui.icons import svg_icon
from app.ui.styles import get_tokens


class ServerDialog(QDialog):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        server: Optional[ServerConfig] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Server" if server else "Add Server")
        self.setMinimumWidth(520)
        self._existing = server

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)
        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit(server.name if server else "")
        self.name_edit.setPlaceholderText("e.g. User Auth")
        form.addRow("Server Name:", self.name_edit)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Python (venv + pip)", ServerType.PYTHON.value)
        self.type_combo.addItem("Node.js (npm)", ServerType.NODE.value)
        self.type_combo.addItem("Custom Command", ServerType.CUSTOM.value)
        if server:
            idx = self.type_combo.findData(server.server_type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        form.addRow("Type:", self.type_combo)

        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit(server.working_dir if server else "")
        self.dir_edit.setPlaceholderText(r"D:\Projects\my-app\backend")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_dir)
        dir_row.addWidget(self.dir_edit, 1)
        dir_row.addWidget(browse_btn)
        form.addRow("Working Directory:", dir_row)

        self.start_edit = QLineEdit(server.start_command if server else "")
        self.start_edit.setPlaceholderText("python -m uvicorn main:app --port 8000 --reload")
        form.addRow("Start Command:", self.start_edit)

        self.install_edit = QLineEdit(server.install_command if server else "")
        self.install_edit.setPlaceholderText("python -m pip install -r requirements.txt watchfiles")
        form.addRow("Install Command:", self.install_edit)

        port_row = QHBoxLayout()
        self.port_spin = QSpinBox()
        self.port_spin.setRange(0, 65535)
        self.port_spin.setSpecialValueText("None")
        self.port_spin.setValue(server.port if (server and server.port) else 0)
        port_row.addWidget(self.port_spin)
        port_row.addWidget(QLabel("(0 = no port check)"))
        port_row.addStretch()
        form.addRow("Port:", port_row)

        self.url_edit = QLineEdit(server.url if server else "")
        self.url_edit.setPlaceholderText("http://localhost:8000/docs")
        form.addRow("Quick Open URL:", self.url_edit)

        self.auto_deps_cb = QCheckBox("Auto-install dependencies (venv / node_modules) if missing on start")
        self.auto_deps_cb.setChecked(server.auto_setup_deps if server else True)
        form.addRow("", self.auto_deps_cb)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        if save_btn := buttons.button(QDialogButtonBox.StandardButton.Save):
            save_btn.setObjectName("PrimaryBtn")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if not server:
            self._on_type_changed()

    def _on_type_changed(self) -> None:
        if self._existing:
            return
        stype = self.type_combo.currentData()
        py_inst = "python -m pip install -r requirements.txt watchfiles"
        py_start = "python -m uvicorn main:app --port 8000 --reload --reload-exclude venv"
        node_inst = "npm i"
        node_start = "npm run dev"
        cur_inst = self.install_edit.text().strip()
        cur_start = self.start_edit.text().strip()
        if stype == ServerType.PYTHON.value:
            if not cur_inst or cur_inst == node_inst:
                self.install_edit.setText(py_inst)
            if not cur_start or cur_start == node_start:
                self.start_edit.setText(py_start)
        elif stype == ServerType.NODE.value:
            if not cur_inst or cur_inst == py_inst:
                self.install_edit.setText(node_inst)
            if not cur_start or cur_start == py_start:
                self.start_edit.setText(node_start)

    def _browse_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Server Directory", self.dir_edit.text() or "D:\\")
        if folder:
            self.dir_edit.setText(folder)

    def _validate_and_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter a server name.")
            return
        if not self.dir_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter a working directory.")
            return
        if not self.start_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter a start command.")
            return
        self.accept()

    def get_server(self) -> ServerConfig:
        port_val = self.port_spin.value()
        port = port_val if port_val > 0 else None
        if self._existing:
            return ServerConfig(
                id=self._existing.id,
                name=self.name_edit.text().strip(),
                server_type=self.type_combo.currentData(),
                working_dir=self.dir_edit.text().strip(),
                start_command=self.start_edit.text().strip(),
                install_command=self.install_edit.text().strip(),
                port=port,
                url=self.url_edit.text().strip(),
                auto_setup_deps=self.auto_deps_cb.isChecked(),
            )
        return ServerConfig.create(
            name=self.name_edit.text().strip(),
            server_type=self.type_combo.currentData(),
            working_dir=self.dir_edit.text().strip(),
            start_command=self.start_edit.text().strip(),
            install_command=self.install_edit.text().strip(),
            port=port,
            url=self.url_edit.text().strip(),
            auto_setup_deps=self.auto_deps_cb.isChecked(),
        )


class GroupDialog(QDialog):
    def __init__(
        self,
        servers: List[ServerConfig],
        parent: Optional[QWidget] = None,
        group: Optional[ServerGroup] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Group" if group else "New Group")
        self.setMinimumWidth(440)
        self._existing = group

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)
        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit(group.name if group else "")
        self.name_edit.setPlaceholderText("e.g. Auth + Intake")
        form.addRow("Group Name:", self.name_edit)

        self.desc_edit = QLineEdit(group.description if group else "")
        self.desc_edit.setPlaceholderText("Optional description")
        form.addRow("Description:", self.desc_edit)

        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 10000)
        self.delay_spin.setSingleStep(100)
        self.delay_spin.setSuffix(" ms")
        self.delay_spin.setValue(group.startup_delay_ms if group else 800)
        form.addRow("Startup Delay:", self.delay_spin)

        layout.addLayout(form)

        layout.addWidget(QLabel("Servers in this group:"))
        self.server_list = QListWidget()
        selected_ids = set(group.server_ids) if group else set()
        for srv in servers:
            port_label = f" (:{srv.port})" if srv.port else ""
            item = QListWidgetItem(f"{srv.name}{port_label}")
            item.setData(Qt.ItemDataRole.UserRole, srv.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if srv.id in selected_ids else Qt.CheckState.Unchecked
            )
            self.server_list.addItem(item)
        layout.addWidget(self.server_list, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        if save_btn := buttons.button(QDialogButtonBox.StandardButton.Save):
            save_btn.setObjectName("PrimaryBtn")
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate_and_accept(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Please enter a group name.")
            return
        self.accept()

    def get_group(self) -> ServerGroup:
        selected_ids = []
        for i in range(self.server_list.count()):
            item = self.server_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected_ids.append(item.data(Qt.ItemDataRole.UserRole))

        if self._existing:
            return ServerGroup(
                id=self._existing.id,
                name=self.name_edit.text().strip(),
                description=self.desc_edit.text().strip(),
                server_ids=selected_ids,
                startup_delay_ms=self.delay_spin.value(),
            )
        return ServerGroup.create(
            name=self.name_edit.text().strip(),
            description=self.desc_edit.text().strip(),
            server_ids=selected_ids,
            startup_delay_ms=self.delay_spin.value(),
        )


class EnvEditorDialog(QDialog):
    """Structured Key-Value + Raw .env editor with search, secret masking, and 1-click add/delete."""

    def __init__(
        self,
        server: ServerConfig,
        theme: str = "slate",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self.setWindowTitle(f".ENV MANAGER — {server.name.upper()}")
        self.resize(780, 540)
        self.env_path = Path(server.working_dir) / ".env"
        self._mask_values = False
        self._raw_comments: list[str] = []

        t = get_tokens(theme)
        mono = QFont("Cascadia Code", 9)
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self._mono_font = mono

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # Header: File path + existence badge + Mode toggle
        hdr = QHBoxLayout()
        hdr.setSpacing(8)

        path_label = QLabel(str(self.env_path))
        path_label.setFont(mono)
        path_label.setStyleSheet(f"color: {t['text_muted']}; font-size: 11px;")
        hdr.addWidget(path_label, 1)

        exists = self.env_path.exists()
        status_pill = QLabel("FILE EXISTS" if exists else "NEW FILE")
        status_pill.setStyleSheet(
            f"background-color: {t['running_pill_bg'] if exists else t['warn_bg']}; "
            f"color: {t['running_pill_fg'] if exists else t['warn_fg']}; "
            f"border: 2px solid {t['running_pill_border'] if exists else t['warn_border']}; "
            "padding: 1px 7px; font-size: 10px; font-weight: 800;"
        )
        hdr.addWidget(status_pill)

        self.kv_mode_btn = QPushButton("KEY-VALUE")
        self.kv_mode_btn.setCheckable(True)
        self.kv_mode_btn.setChecked(True)
        self.kv_mode_btn.clicked.connect(lambda: self._switch_mode(0))

        self.raw_mode_btn = QPushButton("RAW TEXT")
        self.raw_mode_btn.setCheckable(True)
        self.raw_mode_btn.clicked.connect(lambda: self._switch_mode(1))

        hdr.addWidget(self.kv_mode_btn)
        hdr.addWidget(self.raw_mode_btn)
        layout.addLayout(hdr)

        # Stacked View: 0 = Key-Value Table, 1 = Raw Text
        self.stack = QStackedWidget()

        # Page 0: Structured Key-Value View
        kv_page = QWidget()
        kv_layout = QVBoxLayout(kv_page)
        kv_layout.setContentsMargins(0, 0, 0, 0)
        kv_layout.setSpacing(10)

        kv_toolbar = QHBoxLayout()
        kv_toolbar.setSpacing(8)

        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter variables by key or value...")
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.addAction(
            svg_icon("search", t["icon_muted"], 13), QLineEdit.ActionPosition.LeadingPosition
        )
        self.filter_edit.textChanged.connect(self._apply_filter)
        kv_toolbar.addWidget(self.filter_edit, 1)

        self.mask_btn = QPushButton("HIDE VALUES")
        self.mask_btn.setIcon(svg_icon("eye-off", t["icon_normal"], 13))
        self.mask_btn.setIconSize(QSize(13, 13))
        self.mask_btn.clicked.connect(self._toggle_mask)
        kv_toolbar.addWidget(self.mask_btn)

        add_var_btn = QPushButton("ADD VARIABLE")
        add_var_btn.setObjectName("StartBtn")
        add_var_btn.setIcon(svg_icon("plus", t["start_fg"], 13))
        add_var_btn.setIconSize(QSize(13, 13))
        add_var_btn.clicked.connect(lambda: self._add_row("", "", focus_key=True))
        kv_toolbar.addWidget(add_var_btn)

        kv_layout.addLayout(kv_toolbar)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["KEY", "VALUE", ""])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 240)
        self.table.setColumnWidth(2, 42)
        kv_layout.addWidget(self.table, 1)

        self.stack.addWidget(kv_page)

        # Page 1: Raw Text Editor
        self.raw_editor = QPlainTextEdit()
        self.raw_editor.setFont(mono)
        self.raw_editor.setPlaceholderText(
            "# .env does not exist yet. Add KEY=VALUE lines and click Save."
        )
        self.stack.addWidget(self.raw_editor)

        layout.addWidget(self.stack, 1)

        # Footer: Variable count + Reload + Cancel + Save
        footer = QHBoxLayout()
        footer.setSpacing(8)

        self.count_lbl = QLabel("0 variables")
        self.count_lbl.setStyleSheet(f"color: {t['text_muted']}; font-size: 11px; font-weight: 700;")
        footer.addWidget(self.count_lbl)
        footer.addStretch()

        reload_btn = QPushButton("RELOAD")
        reload_btn.setIcon(svg_icon("refresh", t["icon_normal"], 13))
        reload_btn.setIconSize(QSize(13, 13))
        reload_btn.clicked.connect(self._load_from_disk)
        footer.addWidget(reload_btn)

        cancel_btn = QPushButton("CANCEL")
        cancel_btn.clicked.connect(self.reject)
        footer.addWidget(cancel_btn)

        save_btn = QPushButton("SAVE .ENV")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(self._save)
        footer.addWidget(save_btn)

        layout.addLayout(footer)

        self._load_from_disk()
        self._sync_mode_buttons()

    def _sync_mode_buttons(self) -> None:
        t = get_tokens(self._theme)
        is_kv = self.stack.currentIndex() == 0
        self.kv_mode_btn.setChecked(is_kv)
        self.raw_mode_btn.setChecked(not is_kv)
        active_css = (
            f"background-color: {t['claude_bg']}; color: {t['claude_fg']}; "
            f"border: 2px solid {t['claude_border']}; font-weight: 800;"
        )
        idle_css = ""
        self.kv_mode_btn.setStyleSheet(active_css if is_kv else idle_css)
        self.raw_mode_btn.setStyleSheet(active_css if not is_kv else idle_css)

    def _switch_mode(self, idx: int) -> None:
        if idx == self.stack.currentIndex():
            self._sync_mode_buttons()
            return
        if idx == 1:
            self.raw_editor.setPlainText(self._serialize_table())
        else:
            self._populate_table_from_text(self.raw_editor.toPlainText())
        self.stack.setCurrentIndex(idx)
        self._sync_mode_buttons()

    def _load_from_disk(self) -> None:
        text = ""
        if self.env_path.exists():
            text = self.env_path.read_text(encoding="utf-8", errors="replace")
        self.raw_editor.setPlainText(text)
        self._populate_table_from_text(text)

    def _populate_table_from_text(self, text: str) -> None:
        self.table.setRowCount(0)
        self._raw_comments = []
        for raw_line in text.splitlines():
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                if stripped.startswith("#"):
                    self._raw_comments.append(raw_line)
                continue
            if "=" in raw_line:
                key, val = raw_line.split("=", 1)
                val = val.strip()
                if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                    val = val[1:-1]
                self._add_row(key.strip(), val, focus_key=False)
        self._update_count()
        self._apply_filter()

    def _add_row(self, key: str, value: str, focus_key: bool = False) -> None:
        t = get_tokens(self._theme)
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setRowHeight(row, 34)

        cell_css = (
            f"QLineEdit {{ background-color: transparent; border: none; padding: 0px 8px; "
            f"color: {t['text_primary']}; }} "
            f"QLineEdit:focus {{ background-color: {t['card_hover']}; }}"
        )

        key_edit = QLineEdit(key)
        key_edit.setPlaceholderText("VARIABLE_NAME")
        key_edit.setFont(self._mono_font)
        key_edit.setStyleSheet(cell_css + " QLineEdit { font-weight: 700; }")
        key_edit.textChanged.connect(self._update_count)

        val_edit = QLineEdit(value)
        val_edit.setPlaceholderText("value")
        val_edit.setFont(self._mono_font)
        val_edit.setStyleSheet(cell_css)
        if self._mask_values:
            val_edit.setEchoMode(QLineEdit.EchoMode.Password)

        del_btn = QPushButton()
        del_btn.setObjectName("GhostBtn")
        del_btn.setIcon(svg_icon("trash", t["stop_fg"], 13))
        del_btn.setIconSize(QSize(13, 13))
        del_btn.setToolTip("Remove variable")
        del_btn.setAccessibleName("Remove variable")
        del_btn.clicked.connect(lambda: self._remove_row_by_button(del_btn))

        self.table.setCellWidget(row, 0, key_edit)
        self.table.setCellWidget(row, 1, val_edit)
        self.table.setCellWidget(row, 2, del_btn)

        self._update_count()
        if focus_key:
            self.table.scrollToBottom()
            key_edit.setFocus()

    def _remove_row_by_button(self, btn: QPushButton) -> None:
        for r in range(self.table.rowCount()):
            if self.table.cellWidget(r, 2) is btn:
                self.table.removeRow(r)
                break
        self._update_count()

    def _toggle_mask(self) -> None:
        t = get_tokens(self._theme)
        self._mask_values = not self._mask_values
        mode = QLineEdit.EchoMode.Password if self._mask_values else QLineEdit.EchoMode.Normal
        for r in range(self.table.rowCount()):
            val_w = self.table.cellWidget(r, 1)
            if isinstance(val_w, QLineEdit):
                val_w.setEchoMode(mode)
        if self._mask_values:
            self.mask_btn.setText("SHOW VALUES")
            self.mask_btn.setIcon(svg_icon("eye", t["icon_normal"], 13))
        else:
            self.mask_btn.setText("HIDE VALUES")
            self.mask_btn.setIcon(svg_icon("eye-off", t["icon_normal"], 13))

    def _apply_filter(self) -> None:
        needle = self.filter_edit.text().strip().lower()
        for r in range(self.table.rowCount()):
            k_w = self.table.cellWidget(r, 0)
            v_w = self.table.cellWidget(r, 1)
            k = k_w.text().lower() if isinstance(k_w, QLineEdit) else ""
            v = v_w.text().lower() if isinstance(v_w, QLineEdit) else ""
            self.table.setRowHidden(r, bool(needle) and needle not in k and needle not in v)

    def _update_count(self) -> None:
        count = 0
        for r in range(self.table.rowCount()):
            k_w = self.table.cellWidget(r, 0)
            if isinstance(k_w, QLineEdit) and k_w.text().strip():
                count += 1
        self.count_lbl.setText(f"{count} variable" if count == 1 else f"{count} variables")

    def _serialize_table(self) -> str:
        lines: list[str] = list(self._raw_comments)
        for r in range(self.table.rowCount()):
            k_w = self.table.cellWidget(r, 0)
            v_w = self.table.cellWidget(r, 1)
            if not isinstance(k_w, QLineEdit) or not isinstance(v_w, QLineEdit):
                continue
            k = k_w.text().strip()
            v = v_w.text()
            if not k:
                continue
            if any(ch in v for ch in (" ", "#", "\t")) and not (v.startswith('"') and v.endswith('"')):
                v = f'"{v}"'
            lines.append(f"{k}={v}")
        return "\n".join(lines) + ("\n" if lines else "")

    def _save(self) -> None:
        try:
            content = (
                self.raw_editor.toPlainText()
                if self.stack.currentIndex() == 1
                else self._serialize_table()
            )
            self.env_path.parent.mkdir(parents=True, exist_ok=True)
            self.env_path.write_text(content, encoding="utf-8")
            self.accept()
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Could not save .env:\n{exc}")
