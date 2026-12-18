@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "venv\Scripts\pythonw.exe" (
  echo [Jozoor 1.0.2] First run: creating venv and installing requirements...
  python -m venv venv
  if errorlevel 1 goto :err
  venv\Scripts\python.exe -m pip install --upgrade pip
  if errorlevel 1 goto :err
  venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto :err
  echo [Jozoor] Installing optional cloud driver (libsql)...
  venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
  if errorlevel 1 echo [Jozoor] WARN: cloud driver unavailable - local mode only
)

start "" "venv\Scripts\pythonw.exe" "main.pyw"
exit /b 0

:err
echo.
echo [Jozoor] Setup failed. Install Python 3.9+ and run setup.bat manually.
pause
exit /b 1
