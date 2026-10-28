@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The project Python environment is missing. See docs\OPERATIONS.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 scripts\demo.py
if errorlevel 1 pause
