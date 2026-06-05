@echo off
setlocal
chcp 65001>nul
cd /d "%~dp0"
echo [install_env.bat] Starting install (this line must appear; if you only see "check environment", wrong file on disk).
echo === Smart Prison: install environment (no Docker / no Conda) ===

set "PY=py"
where py >nul 2>nul
if errorlevel 1 set "PY=python"

REM Require 64-bit Python 3.8+ (PyTorch wheels); recommend 3.10+ from python.org
"%PY%" -c "import sys,struct; assert sys.version_info[:2]>=(3,8), 'Need Python 3.8+'; assert struct.calcsize('P')>=8, 'Need 64-bit Python (you may have 32-bit)'"
if errorlevel 1 goto badpy

if not exist "runtime\venv\Scripts\python.exe" (
  echo Creating venv...
  "%PY%" -m venv runtime\venv
  if errorlevel 1 goto fail
)

call "%~dp0runtime\venv\Scripts\activate.bat"
if errorlevel 1 goto fail

python -m pip install --upgrade pip wheel setuptools
if errorlevel 1 goto fail

echo Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 goto fail

echo Creating directories...
if not exist "logs" mkdir logs
if not exist "uploads\demo_alert" mkdir uploads\demo_alert
if not exist "cache" mkdir cache
if not exist "config" mkdir config
if not exist "database" mkdir database
if not exist "frontend\public" mkdir frontend\public

echo Initializing SQLite database...
python -c "from backend.models_db import init_db; init_db()"
if errorlevel 1 goto fail

echo Probing optional MySQL (informational)...
python scripts\probe_mysql.py

where npm >nul 2>nul
if errorlevel 1 goto npm_missing

pushd frontend
call npm install
if errorlevel 1 goto npm_fail
call npm run build
if errorlevel 1 goto npm_fail
popd
goto done

:npm_fail
popd
goto fail

:npm_missing
echo WARN: npm not found. Install Node.js LTS, then run:
echo   cd frontend
echo   npm install
echo   npm run build

:done
echo.
echo === install finished ===
echo Next: double-click start.bat or run .\start.bat
exit /b 0

:badpy
echo ERROR: Need 64-bit Python 3.8 or newer.
echo Your machine reported 32-bit or older Python. Install 64-bit Python 3.10+ from:
echo https://www.python.org/downloads/windows/
echo During setup, check "Add python.exe to PATH" and use "Windows installer (64-bit)".
exit /b 1

:fail
echo ERROR: install_env failed.
exit /b 1
