@echo off
setlocal
chcp 65001>nul
cd /d "%~dp0"

echo === Smart Prison: check environment ===

set "PYEXE="
if exist "%~dp0runtime\venv\Scripts\python.exe" set "PYEXE=%~dp0runtime\venv\Scripts\python.exe"

if defined PYEXE (
  "%PYEXE%" -c "import sys,struct; print('Python', sys.version); print('Bits', struct.calcsize('P')*8)"
  if errorlevel 1 goto fail
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 -c "import sys,struct; print('Python', sys.version); print('Bits', struct.calcsize('P')*8)"
    if errorlevel 1 goto fail
  ) else (
    python -c "import sys,struct; print('Python', sys.version); print('Bits', struct.calcsize('P')*8)"
    if errorlevel 1 goto fail
  )
)

where npm >nul 2>nul
if errorlevel 1 (
  echo WARN: npm not found. Frontend build needs Node.js LTS.
  exit /b 0
)
call npm -v
if errorlevel 1 (
  echo WARN: npm -v failed.
  exit /b 0
)

echo OK
exit /b 0

:fail
echo ERROR: Python check failed.
exit /b 1
