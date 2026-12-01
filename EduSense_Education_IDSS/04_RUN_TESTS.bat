@echo off
setlocal
cd /d "%~dp0"
title EduSense - Automated Tests
if not exist ".venv\Scripts\python.exe" (
  echo Run 01_START_DEMO.bat before running the tests.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m pytest -v
pause
