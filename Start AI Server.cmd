@echo off
rem Double-click to start the SehatSaathi AI server in phone mode (reachable on Wi-Fi and over adb).
setlocal
cd /d "%~dp0"
title SehatSaathi AI server
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
chcp 65001 >nul

if not exist ".venv-ai\Scripts\python.exe" (
  echo Could not find .venv-ai\Scripts\python.exe in %CD%
  echo Create the AI environment first ^(see docs\ai\PLAN.md^).
  echo.
  pause
  exit /b 1
)

".venv-ai\Scripts\python.exe" scripts\start_ai_server.py --lan %*
set EXITCODE=%ERRORLEVEL%
if not "%EXITCODE%"=="0" (
  echo.
  echo The AI server stopped with an error ^(code %EXITCODE%^). Read the messages above.
  pause
)
exit /b %EXITCODE%
