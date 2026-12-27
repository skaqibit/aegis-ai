@echo off
setlocal DisableDelayedExpansion
set "ERRORLEVEL="
if not exist "%~dp0.venv\Scripts\python.exe" (
    echo Missing .venv interpreter. Prepare Windows Python 3.12.10 per README.md before running diagnostics.
    pause
    exit /b 1
)
if not exist "%~dp0aegis.py" (
    echo Missing launcher. Check the trusted checkout and run diagnose.py per README.md.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -IB "%~dp0aegis.py" start
set "result=%errorlevel%"
if not "%result%"=="0" (
    echo See docs\WINDOWS_LAUNCHER.md for offline checks and recovery.
    pause
)
exit /b %result%
