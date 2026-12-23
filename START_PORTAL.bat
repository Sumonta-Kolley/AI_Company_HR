@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The project Python environment is missing. Follow PORTAL_GUIDE.md to install it.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" run_portal.py
pause
