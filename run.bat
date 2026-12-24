@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist "venv\Scripts\pythonw.exe" goto :setup

:start
start "" "venv\Scripts\pythonw.exe" "main.pyw"
exit /b 0

:setup
echo [Al-Merqab 1.0.0] First run: creating venv and installing requirements...
python -m venv venv
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
goto :start

:err
echo.
echo [Al-Merqab] Setup failed. Install Python 3.9+ and run setup.bat manually.
pause
exit /b 1
