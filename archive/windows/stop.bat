@echo off
setlocal
chcp 65001>nul
cd /d "%~dp0"

if exist "%~dp0runtime\venv\Scripts\python.exe" (
  "%~dp0runtime\venv\Scripts\python.exe" "%~dp0stop_services.py"
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 "%~dp0stop_services.py"
  ) else (
    python "%~dp0stop_services.py"
  )
)
if errorlevel 1 goto fail
exit /b 0

:fail
echo stop.bat failed.
pause
exit /b 1
