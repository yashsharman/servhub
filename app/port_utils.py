"""Windows port scanning and clean process-tree termination utilities."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Optional

import psutil


@dataclass
class PortOccupant:
    pid: int
    name: str
    port: int


def find_port_occupant(port: int) -> Optional[PortOccupant]:
    """Return the process listening on `port`, or None if free."""
    try:
        for conn in psutil.net_connections(kind="inet"):
            if conn.laddr and conn.laddr.port == port and conn.status == psutil.CONN_LISTEN:
                pid = conn.pid
                if pid:
                    try:
                        name = psutil.Process(pid).name()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        name = "unknown"
                    return PortOccupant(pid=pid, name=name, port=port)
    except (psutil.AccessDenied, OSError):
        pass
    return None


def kill_process_tree(pid: int, timeout: float = 3.0) -> bool:
    """Terminate a process and all its descendants cleanly on Windows."""
    if not pid:
        return False
    try:
        parent = psutil.Process(pid)
    except psutil.NoSuchProcess:
        return True

    children = parent.children(recursive=True)
    for child in children:
        try:
            child.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    try:
        parent.terminate()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

    _, alive = psutil.wait_procs([*children, parent], timeout=timeout)
    for proc in alive:
        try:
            proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    # Fallback taskkill /F /T in case Windows job/reloader held a handle
    if psutil.pid_exists(pid):
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    return not psutil.pid_exists(pid)


def kill_port(port: int) -> bool:
    """Kill whatever process is currently listening on `port`."""
    occupant = find_port_occupant(port)
    if not occupant:
        return True
    return kill_process_tree(occupant.pid)


def get_tree_stats(pid: int) -> tuple[float, float]:
    """Return (total_cpu_percent, total_ram_mb) for `pid` and all its children."""
    try:
        proc = psutil.Process(pid)
        procs = [proc, *proc.children(recursive=True)]
        cpu = 0.0
        mem_bytes = 0
        for p in procs:
            try:
                cpu += p.cpu_percent(interval=None)
                mem_bytes += p.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return round(cpu, 1), round(mem_bytes / (1024 * 1024), 1)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return 0.0, 0.0
