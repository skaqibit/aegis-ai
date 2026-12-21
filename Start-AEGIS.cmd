@echo off
setlocal DisableDelayedExpansion
set "ERRORLEVEL="
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Missing .venv. See README.md for setup.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -IB "%~dp0aegis.py" start
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
