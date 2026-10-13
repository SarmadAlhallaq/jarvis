@echo off
cd /d "%~dp0"
set "PLAYWRIGHT_BROWSERS_PATH=%~dp0.browsers"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Jarvis Python environment is missing. Please return to Codex to repair the installation.
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "main.py"
