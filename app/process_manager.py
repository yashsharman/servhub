"""Process lifecycle, dependency installation, and stats monitoring."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtCore import QObject, QTimer, Signal

from app.models import ServerConfig, ServerGroup, ServerStatus, ServerType
from app.port_utils import PortOccupant, find_port_occupant, get_tree_stats, kill_process_tree

ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


@dataclass
class RuntimeState:
    status: ServerStatus = ServerStatus.STOPPED
    process: Optional[subprocess.Popen] = None
    started_at: Optional[float] = None
    stop_requested: bool = False
    restart_after_stop: bool = False
    start_after_install: bool = False
    cpu_percent: float = 0.0
    ram_mb: float = 0.0
    port_occupant: Optional[PortOccupant] = None


class ProcessManager(QObject):
    log_received = Signal(str, str)          # server_id, line
    status_changed = Signal(str, str)        # server_id, ServerStatus.value
    stats_updated = Signal(str, float, float, int, object)  # id, cpu, ram, uptime, PortOccupant|None
    deps_changed = Signal(str, bool)         # server_id, deps_present
    _delayed_start_requested = Signal(str)   # marshals thread -> Qt main thread

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._servers: Dict[str, ServerConfig] = {}
        self._states: Dict[str, RuntimeState] = {}
        self._lock = threading.Lock()
        self._delayed_start_requested.connect(self._schedule_delayed_start)

        self._stats_timer = QTimer(self)
        self._stats_timer.setInterval(2000)
        self._stats_timer.timeout.connect(self._poll_stats)
        self._stats_timer.start()

    def _schedule_delayed_start(self, server_id: str) -> None:
        QTimer.singleShot(350, lambda sid=server_id: self.start_server(sid))

    def set_servers(self, servers: List[ServerConfig]) -> None:
        self._servers = {s.id: s for s in servers}
        for s in servers:
            self._states.setdefault(s.id, RuntimeState())

    def get_state(self, server_id: str) -> RuntimeState:
        return self._states.setdefault(server_id, RuntimeState())

    def has_dependencies(self, server: ServerConfig) -> bool:
        wd = Path(server.working_dir)
        if not wd.exists():
            return False
        if server.server_type == ServerType.NODE.value:
            return (wd / "node_modules").exists()
        if server.server_type == ServerType.PYTHON.value:
            return (wd / "venv" / "Scripts" / "python.exe").exists()
        return True

    def running_count(self) -> int:
        return sum(
            1
            for st in self._states.values()
            if st.status in (ServerStatus.RUNNING, ServerStatus.STARTING, ServerStatus.INSTALLING)
        )

    def _emit_log(self, server_id: str, msg: str) -> None:
        clean = ANSI_ESCAPE_RE.sub("", msg).rstrip("\r\n")
        if clean:
            self.log_received.emit(server_id, clean)

    def _set_status(self, server_id: str, status: ServerStatus) -> None:
        st = self.get_state(server_id)
        st.status = status
        self.status_changed.emit(server_id, status.value)

    def _build_env(self, server: ServerConfig) -> dict:
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["FORCE_COLOR"] = "0"
        wd = Path(server.working_dir)
        if server.server_type == ServerType.PYTHON.value:
            venv_dir = wd / "venv"
            venv_scripts = venv_dir / "Scripts"
            if venv_scripts.exists():
                env["VIRTUAL_ENV"] = str(venv_dir)
                env["PATH"] = f"{venv_scripts}{os.pathsep}{env.get('PATH', '')}"
        return env

    def _resolve_python_cmd(self, server: ServerConfig, command: str) -> str:
        wd = Path(server.working_dir)
        venv_python = wd / "venv" / "Scripts" / "python.exe"
        if server.server_type == ServerType.PYTHON.value and venv_python.exists():
            stripped = command.strip()
            if stripped.startswith("python "):
                return f'"{venv_python}" {stripped[7:]}'
            if stripped.startswith("python.exe "):
                return f'"{venv_python}" {stripped[11:]}'
            if stripped.startswith("pip "):
                return f'"{venv_python}" -m pip {stripped[4:]}'
        return command

    def start_server(self, server_id: str) -> None:
        server = self._servers.get(server_id)
        if not server:
            return
        st = self.get_state(server_id)
        if st.status in (ServerStatus.RUNNING, ServerStatus.STARTING, ServerStatus.INSTALLING):
            return

        wd = Path(server.working_dir)
        if not wd.exists():
            self._emit_log(server_id, f"[ERROR] Directory not found: {server.working_dir}")
            self._set_status(server_id, ServerStatus.CRASHED)
            return

        # Auto-install if dependencies are missing and auto_setup_deps is enabled
        if server.auto_setup_deps and not self.has_dependencies(server):
            self._emit_log(server_id, "[INFO] Dependencies missing. Running automatic setup first...")
            st.start_after_install = True
            self.install_dependencies(server_id)
            return

        # Check port conflict before starting
        if server.port:
            occupant = find_port_occupant(server.port)
            if occupant:
                self._emit_log(
                    server_id,
                    f"[WARN] Port {server.port} is already in use by {occupant.name} (PID {occupant.pid}). "
                    f"Use 'Free Port' or stop the conflicting process.",
                )

        st.stop_requested = False
        st.restart_after_stop = False
        st.start_after_install = False
        self._set_status(server_id, ServerStatus.STARTING)

        cmd = self._resolve_python_cmd(server, server.start_command)
        self._emit_log(server_id, f"[CMD] > {cmd}  (cwd: {server.working_dir})")

        thread = threading.Thread(
            target=self._run_process_thread,
            args=(server, cmd, False),
            daemon=True,
        )
        thread.start()

    def install_dependencies(self, server_id: str, clean: bool = False) -> None:
        server = self._servers.get(server_id)
        if not server:
            return
        st = self.get_state(server_id)
        if st.status in (ServerStatus.RUNNING, ServerStatus.STARTING, ServerStatus.INSTALLING):
            if not st.start_after_install:
                self._emit_log(server_id, "[WARN] Stop the server before installing dependencies.")
                return

        wd = Path(server.working_dir)
        if not wd.exists():
            self._emit_log(server_id, f"[ERROR] Directory not found: {server.working_dir}")
            return

        st.stop_requested = False
        self._set_status(server_id, ServerStatus.INSTALLING)

        thread = threading.Thread(
            target=self._run_install_thread,
            args=(server, clean),
            daemon=True,
        )
        thread.start()

    def _run_install_thread(self, server: ServerConfig, clean: bool) -> None:
        st = self.get_state(server.id)
        wd = Path(server.working_dir)
        try:
            if server.server_type == ServerType.NODE.value:
                if clean and (wd / "node_modules").exists():
                    self._emit_log(server.id, "[INFO] Removing existing node_modules...")
                    shutil.rmtree(wd / "node_modules", ignore_errors=True)
                cmd = server.install_command.strip() or "npm i"
                self._emit_log(server.id, f"[INSTALL] > {cmd}")
                exit_code = self._run_blocking_streamed(server, cmd)
            elif server.server_type == ServerType.PYTHON.value:
                venv_dir = wd / "venv"
                if clean and venv_dir.exists():
                    self._emit_log(server.id, "[INFO] Removing existing venv...")
                    shutil.rmtree(venv_dir, ignore_errors=True)
                if not (venv_dir / "Scripts" / "python.exe").exists():
                    self._emit_log(server.id, "[INSTALL] > python -m venv venv")
                    rc = self._run_blocking_streamed(server, "python -m venv venv")
                    if rc != 0:
                        self._emit_log(server.id, f"[ERROR] Failed to create venv (exit {rc}).")
                        self._set_status(server.id, ServerStatus.CRASHED)
                        st.start_after_install = False
                        return
                raw_cmd = server.install_command.strip() or "python -m pip install -r requirements.txt watchfiles"
                cmd = self._resolve_python_cmd(server, raw_cmd)
                self._emit_log(server.id, f"[INSTALL] > {cmd}")
                exit_code = self._run_blocking_streamed(server, cmd)
            else:
                cmd = server.install_command.strip()
                if not cmd:
                    self._emit_log(server.id, "[INFO] No install command configured.")
                    exit_code = 0
                else:
                    self._emit_log(server.id, f"[INSTALL] > {cmd}")
                    exit_code = self._run_blocking_streamed(server, cmd)

            self.deps_changed.emit(server.id, self.has_dependencies(server))

            if st.stop_requested:
                self._emit_log(server.id, "[INFO] Installation cancelled.")
                self._set_status(server.id, ServerStatus.STOPPED)
                st.start_after_install = False
                return

            if exit_code == 0:
                self._emit_log(server.id, "[SUCCESS] Dependencies installed successfully.")
                self._set_status(server.id, ServerStatus.STOPPED)
                if st.start_after_install:
                    st.start_after_install = False
                    self._delayed_start_requested.emit(server.id)
            else:
                self._emit_log(server.id, f"[ERROR] Install failed with exit code {exit_code}.")
                self._set_status(server.id, ServerStatus.CRASHED)
                st.start_after_install = False
        except Exception as exc:
            self._emit_log(server.id, f"[ERROR] Install exception: {exc}")
            self._set_status(server.id, ServerStatus.CRASHED)
            st.start_after_install = False

    def _run_blocking_streamed(self, server: ServerConfig, cmd: str) -> int:
        st = self.get_state(server.id)
        proc = subprocess.Popen(
            cmd,
            cwd=server.working_dir,
            env=self._build_env(server),
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        st.process = proc
        if proc.stdout:
            for line in iter(proc.stdout.readline, ""):
                self._emit_log(server.id, line)
            proc.stdout.close()
        rc = proc.wait()
        st.process = None
        return rc

    def _run_process_thread(self, server: ServerConfig, cmd: str, is_install: bool) -> None:
        st = self.get_state(server.id)
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=server.working_dir,
                env=self._build_env(server),
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP,
            )
            st.process = proc
            st.started_at = time.time()
            self._set_status(server.id, ServerStatus.RUNNING)

            if proc.stdout:
                for line in iter(proc.stdout.readline, ""):
                    self._emit_log(server.id, line)
                proc.stdout.close()

            rc = proc.wait()
            st.process = None
            st.started_at = None
            st.cpu_percent = 0.0
            st.ram_mb = 0.0

            if st.stop_requested:
                self._emit_log(server.id, "[INFO] Server stopped.")
                self._set_status(server.id, ServerStatus.STOPPED)
                if st.restart_after_stop:
                    st.restart_after_stop = False
                    self._delayed_start_requested.emit(server.id)
            else:
                self._emit_log(server.id, f"[EXIT] Process exited with code {rc}.")
                self._set_status(
                    server.id,
                    ServerStatus.STOPPED if rc == 0 else ServerStatus.CRASHED,
                )
        except Exception as exc:
            st.process = None
            st.started_at = None
            self._emit_log(server.id, f"[ERROR] Failed to start: {exc}")
            self._set_status(server.id, ServerStatus.CRASHED)

    def stop_server(self, server_id: str, restart: bool = False) -> None:
        st = self.get_state(server_id)
        if st.status in (ServerStatus.STOPPED, ServerStatus.CRASHED):
            if restart:
                self.start_server(server_id)
            return

        st.stop_requested = True
        st.restart_after_stop = restart
        st.start_after_install = False

        proc = st.process
        if proc and proc.pid:
            self._emit_log(server_id, "[INFO] Stopping process tree...")
            threading.Thread(
                target=kill_process_tree,
                args=(proc.pid,),
                daemon=True,
            ).start()
        else:
            self._set_status(server_id, ServerStatus.STOPPED)
            if restart:
                QTimer.singleShot(300, lambda sid=server_id: self.start_server(sid))

    def restart_server(self, server_id: str) -> None:
        self._emit_log(server_id, "[INFO] Restarting server...")
        self.stop_server(server_id, restart=True)

    def start_group(self, group: ServerGroup) -> None:
        delay = max(0, group.startup_delay_ms)
        for idx, sid in enumerate(group.server_ids):
            if sid in self._servers:
                QTimer.singleShot(idx * delay, lambda s=sid: self.start_server(s))

    def stop_group(self, group: ServerGroup) -> None:
        for sid in group.server_ids:
            if sid in self._servers:
                self.stop_server(sid, restart=False)

    def restart_group(self, group: ServerGroup) -> None:
        for idx, sid in enumerate(group.server_ids):
            if sid in self._servers:
                QTimer.singleShot(idx * 250, lambda s=sid: self.restart_server(s))

    def stop_all_sync(self) -> None:
        """Synchronously terminate all active server processes on app exit."""
        for sid, st in self._states.items():
            st.stop_requested = True
            st.restart_after_stop = False
            if st.process and st.process.pid:
                kill_process_tree(st.process.pid, timeout=1.5)
                st.process = None
            st.status = ServerStatus.STOPPED

    def _poll_stats(self) -> None:
        for sid, server in self._servers.items():
            st = self.get_state(sid)
            if st.status == ServerStatus.RUNNING and st.process and st.process.pid:
                cpu, ram = get_tree_stats(st.process.pid)
                st.cpu_percent = cpu
                st.ram_mb = ram
                uptime = int(time.time() - st.started_at) if st.started_at else 0
                st.port_occupant = None
                self.stats_updated.emit(sid, cpu, ram, uptime, None)
            else:
                occupant = None
                if server.port and st.status in (ServerStatus.STOPPED, ServerStatus.CRASHED):
                    occupant = find_port_occupant(server.port)
                st.port_occupant = occupant
                self.stats_updated.emit(sid, 0.0, 0.0, 0, occupant)
