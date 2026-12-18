@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Jozoor 1.0.1 - Setup ===
python -m venv venv
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :err
echo.
echo Installing optional cloud driver (libsql)...
venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
if errorlevel 1 echo WARN: cloud driver unavailable - local mode only
echo.
echo Setup done. Run: run.bat
pause
exit /b 0
:err
echo Setup failed. Make sure Python 3.9+ is installed.
pause
exit /b 1
