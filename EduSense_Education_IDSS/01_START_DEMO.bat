@echo off
setlocal
cd /d "%~dp0"
title EduSense - Install Train and Start Demo
color 0B
echo ======================================================
echo   EDU-SENSE ^| Education IDSS - FIRST RUN
 echo   Synthetic data only - not real university records
 echo ======================================================
echo.
if not exist ".venv\Scripts\python.exe" (
  echo [1/5] Creating Python virtual environment...
  where py >nul 2>&1
  if errorlevel 1 (
    echo ERROR: Python launcher not found. Install Python 3.11 or 3.12 from python.org.
    goto :fail
  )
  py -3.12 -m venv .venv >nul 2>&1
  if errorlevel 1 py -3.11 -m venv .venv >nul 2>&1
  if errorlevel 1 py -3 -m venv .venv
  if errorlevel 1 goto :fail
)
call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :fail
echo [2/5] Installing required Python libraries (internet needed first time)...
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail
echo [3/5] Generating fictional sample student data...
python generate_demo_data.py --output data\demo_students.csv --rows 2400
if errorlevel 1 goto :fail
echo [4/5] Training and evaluating the synthetic research model...
python train_model.py --data data\demo_students.csv --output artifacts --source demo
if errorlevel 1 goto :fail
echo [5/5] Launching dashboard at http://localhost:8501
python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
if errorlevel 1 goto :fail
exit /b 0
:fail
echo.
echo An error occurred. Read the message above and send a screenshot for help.
pause
exit /b 1
