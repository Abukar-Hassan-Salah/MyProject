@echo off
setlocal
cd /d "%~dp0"
title EduSense - Open Dashboard
if not exist ".venv\Scripts\python.exe" (
  echo Please run 01_START_DEMO.bat first to install the environment.
  pause
  exit /b 1
)
if not exist "artifacts\risk_model.joblib" (
  echo No trained model. Run 01_START_DEMO.bat first.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m streamlit run app.py --server.headless true --server.address 0.0.0.0 --server.port 8501 --browser.gatherUsageStats false
if errorlevel 1 pause
