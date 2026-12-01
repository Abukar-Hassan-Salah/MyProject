@echo off
setlocal
cd /d "%~dp0"
echo.
echo ==============================
echo  GoalTrack ML - FONT FIXED
echo ==============================
echo.
where py >nul 2>&1
if %errorlevel%==0 (set PYTHON=py) else (set PYTHON=python)
%PYTHON% --version
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 (
 echo Python package setup failed. Please install Python 3.10 or later.
 pause
 exit /b 1
)
echo.
echo Starting: http://127.0.0.1:8011
echo If the browser does not open, enter the address above manually.
%PYTHON% launch.py
pause
