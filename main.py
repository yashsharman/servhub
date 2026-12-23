"""Application entry point for Server Launcher."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtWidgets import QApplication

from app.config_manager import ConfigManager
from app.process_manager import ProcessManager
from app.ui.main_window import MainWindow
from app.ui.styles import build_palette, build_stylesheet


def main() -> int:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("servhub.server.launcher.1")
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Server Launcher")

    cfg_mgr = ConfigManager()
    theme = cfg_mgr.config.theme
    app.setPalette(build_palette(theme))
    app.setStyleSheet(build_stylesheet(theme))

    proc_mgr = ProcessManager()
    window = MainWindow(cfg_mgr, proc_mgr)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
