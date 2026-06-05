@echo off
setlocal
chcp 65001>nul
cd /d "%~dp0"

if not exist "runtime\venv\Scripts\python.exe" (
  echo Please run install_env.bat first.
  pause
  exit /b 1
)

if not exist "frontend\dist\index.html" (
  echo frontend\dist missing. Run install_env.bat to build the UI.
  pause
  exit /b 1
)

call "%~dp0runtime\venv\Scripts\activate.bat"
if errorlevel 1 (
  echo Failed to activate venv.
  pause
  exit /b 1
)

set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

echo Allocating ports...
python auto_port.py
if errorlevel 1 goto fail

echo Starting services (Ctrl+C to stop)...
echo If Windows Firewall prompts, allow Python and Node on private networks.
python launcher.py
if errorlevel 1 goto fail
exit /b 0

:fail
echo start.bat failed.
pause
exit /b 1
