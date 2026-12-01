@echo off
cd /d "%~dp0"
echo Installing EDU-SUPPORT dependencies...
py -m pip install -r requirements.txt
if errorlevel 1 (
  echo Installation failed. Check Python installation and internet connection.
  pause
  exit /b 1
)
echo Starting EDU-SUPPORT at http://127.0.0.1:8000
py run.py
pause
