@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem ─── إعادة إنشاء venv إن كان Python 3.14 (لا عجلة libsql له على Windows) ───
if exist "venv\Scripts\python.exe" (
  venv\Scripts\python.exe -c "import sys;sys.exit(0 if sys.version_info[1] < 14 else 1)" >nul 2>nul
  if errorlevel 1 (
    echo [Jozoor] Python 3.14 venv detected - recreating with a supported version...
    rmdir /s /q venv
  )
)

if not exist "venv\Scripts\pythonw.exe" goto :setup

:start
start "" "venv\Scripts\pythonw.exe" "main.pyw"
exit /b 0

:setup
echo [Jozoor 1.0.3] First run: creating venv and installing requirements...
call :mkvenv
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :err
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :err
echo [Jozoor] Installing optional cloud driver (libsql)...
venv\Scripts\python.exe -m pip install -r requirements-cloud.txt
if errorlevel 1 echo [Jozoor] WARN: cloud driver missing - use Python 3.12 or 3.13 for Turso
goto :start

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
echo.
echo [Jozoor] Setup failed. Install Python 3.12 or 3.13 and run setup.bat manually.
pause
exit /b 1
