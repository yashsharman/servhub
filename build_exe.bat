@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --windowed --icon "app_icon.ico" --name "ServerLauncher" main.py
echo.
echo Build complete! EXE is at: dist\ServerLauncher.exe
pause
