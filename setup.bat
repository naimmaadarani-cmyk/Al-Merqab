@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === Al-Merqab 1.0.0 - Setup ===
if not exist "venv\Scripts\python.exe" python -m venv venv
if errorlevel 1 goto :err

venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
if errorlevel 1 echo WARN: optional cloud requirements skipped
echo.
echo Setup done. Run: run.bat
pause
exit /b 0

:err
echo Setup failed. Install Python 3.9+ and try again.
pause
exit /b 1
