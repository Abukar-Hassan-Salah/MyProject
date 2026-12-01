@echo off
setlocal
cd /d "%~dp0"
title EduSense - Train Using Official Anonymized OULAD
 echo =====================================================
echo   TRAIN WITH OFFICIAL OPEN UNIVERSITY DATA (OULAD)
 echo =====================================================
echo.
if not exist ".venv\Scripts\python.exe" (
  echo First run 01_START_DEMO.bat to set up Python and dependencies.
  goto :fail
)
call ".venv\Scripts\activate.bat"
set "OULAD_DIR="
if exist "data\studentInfo.csv" (
  if not exist "data\studentRegistration.csv" goto :missing
  if not exist "data\studentVle.csv" goto :missing
  set "OULAD_DIR=data"
)
if not defined OULAD_DIR if exist "data\OULAD\studentInfo.csv" (
  if not exist "data\OULAD\studentRegistration.csv" goto :missing
  if not exist "data\OULAD\studentVle.csv" goto :missing
  set "OULAD_DIR=data\OULAD"
)
if defined OULAD_DIR (
  echo [1/3] Aggregating day-0-to-27 learning activity from official OULAD files...
  python prepare_oulad.py --input "%OULAD_DIR%" --output data\oulad_first28days.csv
  if errorlevel 1 goto :fail
)
if not exist "data\oulad_first28days.csv" goto :missing
echo [2/3] Training real-data research model; replacing demo artifacts...
python train_model.py --data data\oulad_first28days.csv --output artifacts --source oulad
if errorlevel 1 goto :fail
echo [3/3] Opening research dashboard...
python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
if errorlevel 1 goto :fail
exit /b 0
:missing
echo Missing OULAD data.
echo Place studentInfo.csv, studentRegistration.csv, and studentVle.csv in data\
echo or data\OULAD\, OR place oulad_first28days.csv in data\.
echo See README.md for links and details.
:fail
pause
exit /b 1
