# Server Launcher

A lightweight Windows desktop application built with **Python** and **PySide6** to spin up, group, monitor, and manage multiple local development servers from a single dashboard—replacing scattered terminal tabs with one unified interface.

---

## Key Features

### Server & Group Management
- **Custom Server Groups:** Organize services into groups (e.g., *Full Stack*, *Backend*, *Frontend*) and **Start**, **Stop**, or **Restart** an entire group in one click with configurable startup stagger delays.
- **One-Click Server Controls:** Start, stop, or restart individual servers (`Node.js`, `Python`, or custom commands) with a single click.
- **JSON Import & Export:** Back up or share server and group configurations via JSON.

### Dependency & Environment Tools
- **One-Click Dependency Installation:** Run `npm i` for Node.js services or automatically create a `venv` and install `requirements.txt` for Python services in one click (with optional auto-setup on first launch and clean reinstall support).
- **Built-in `.env` Manager:** Structured **Key-Value** table editor with inline editing, search filtering, secret value masking (`Hide/Show Values`), one-click variable addition/deletion, and a synchronized **Raw Text** mode.

### Process Control, Port Safety & Telemetry
- **Clean Process-Tree Termination:** Terminates parent processes and all spawned child processes cleanly on Windows (`psutil` + `taskkill /F /T` fallback) so dev reloaders never leave orphaned background processes.
- **Port Conflict Detection:** Automatically detects if a configured port is already occupied while a server is stopped and provides a one-click **Free Port** button to terminate the blocking process.
- **Live Resource Telemetry:** Displays real-time **CPU %**, **RAM (MB)**, and **uptime** for each running server, alongside compact status dot indicators.

### Integrated Console & Developer Workflow
- **Live Console Output:** Streams real-time `stdout`/`stderr` logs per server with color-coded severity levels, log search filtering, auto-scroll toggle, and one-click copy/clear.
- **Quick Actions:**
  - Launch **Claude Code** directly inside a service's working directory.
  - Open the service URL in your default browser.
  - Open the project folder in **VS Code** or **File Explorer**.
- **Neo-Brutalist Themes:** Live 1-click theme switcher cycling between **Slate** (mid-tone default), **Dark**, and **Light** modes.
- **Windows System Tray:** Minimize to tray to keep servers running in the background, with a safe **Stop All & Quit** confirmation on exit.

---

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl + F` | Focus server search |
| `Esc` | Clear active search/log filter |
| `Ctrl + N` | Add a new server |
| `Ctrl + R` | Restart selected server |
| `Ctrl + Enter` | Start / Stop selected server |
| `Ctrl + L` | Clear current console logs |
| `Up` / `Down` *(or `Alt + Up/Down`)* | Navigate between servers |

---

## Tech Stack

- **Language:** Python 3.10+
- **GUI Framework:** PySide6 (Qt 6 + QtSvg)
- **Process & System Monitoring:** `psutil`
- **Packaging (Optional):** PyInstaller

---

## Getting Started

### Run from Source

1. Clone the repository and navigate to the project folder:
   ```bash
   git clone <your-repo-url>
   cd server-launcher
   ```
2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Launch the application:
   ```bash
   .venv\Scripts\pythonw.exe main.py
   ```
   *(Or double-click `run.bat` on Windows.)*

### Build a Standalone `.exe` (Optional)

Run `build_exe.bat` (or invoke PyInstaller directly) to package the app into a standalone Windows executable in `dist/`:

```bash
.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed main.py
```

---

## Project Structure

```text
├── main.py                  # Application entry point & theme initialization
├── requirements.txt         # Python dependencies (PySide6, psutil)
├── run.bat                  # Quick-launch script
├── build_exe.bat            # Standalone Windows .exe build script
└── app/
    ├── models.py            # Server, group, and app configuration dataclasses
    ├── config_manager.py    # JSON persistence & import/export
    ├── port_utils.py        # Port conflict scanning & process-tree cleanup
    ├── process_manager.py   # Async process lifecycle, venv/npm setup & stats
    └── ui/
        ├── main_window.py   # Main window, sidebar groups, shortcuts & tray
        ├── server_card.py   # Server card widget with telemetry & quick actions
        ├── log_panel.py     # Integrated console output viewer
        ├── dialogs.py       # Add/Edit server, group, and .env Manager dialogs
        ├── icons.py         # Vector SVG icon renderer
        ├── styles.py        # Slate / Dark / Light Neo-Brutalist theme tokens
        └── widgets.py       # Reusable custom widgets (elided labels, shadows)
```
