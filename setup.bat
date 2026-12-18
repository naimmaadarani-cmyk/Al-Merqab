@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
  venv\Scripts\python.exe -c "import sys;sys.exit(0 if sys.version_info[1] < 14 else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [Jozoor] Python 3.14 venv detected - recreating with a supported version...
    rmdir /s /q venv
  )
)

echo === Jozoor 1.0.3 - Setup ===
if not exist "venv\Scripts\python.exe" call :mkvenv
if errorlevel 1 goto :err

venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :err
echo.
echo Installing optional cloud driver (libsql)...
venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
if errorlevel 1 echo WARN: cloud driver missing - use Python 3.12 or 3.13 for Turso
echo.
echo Setup done. Run: run.bat
pause
exit /b 0

:mkvenv
for %%V in (3.12 3.13 3.11 3.10) do (
  py -%%V -c "import sys" >nul 2>nul
  if not errorlevel 1 (
    py -%%V -m venv venv
    if not errorlevel 1 exit /b 0
  )
)
python -m venv venv
exit /b %errorlevel%

:err
echo Setup failed. Install Python 3.12 or 3.13 and try again.
pause
exit /b 1
