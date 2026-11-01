@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -X utf8 scripts\demo.py --speech groq
if errorlevel 1 pause
