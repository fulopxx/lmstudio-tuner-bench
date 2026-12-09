@echo off
rem Start the web interface: checks the prerequisites, installs into the project folder after asking, builds,
rem starts the server on 127.0.0.1 and opens the browser (web\launcher.py; options: --yes, --lang en or hu, --no-browser).
setlocal
chcp 65001 >nul
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.15 from https://www.python.org/ and start again.
  echo A Python nem található. Telepítsd a Python 3.15-öt a https://www.python.org/ oldalról, és indítsd újra.
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0;%PYTHONPATH%"
cd /d "%~dp0"
python -m web.launcher %*
if errorlevel 1 pause
