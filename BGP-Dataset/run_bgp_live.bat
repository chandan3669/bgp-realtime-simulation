@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="
if exist ".venv\Scripts\python.exe" set "PYTHON_EXE=%cd%\.venv\Scripts\python.exe"
if not defined PYTHON_EXE (
    where python >nul 2>nul
    if %errorlevel%==0 set "PYTHON_EXE=python"
)
if not defined PYTHON_EXE (
    if exist "C:\Python314\python.exe" set "PYTHON_EXE=C:\Python314\python.exe"
)
if not defined PYTHON_EXE (
    echo Python was not found. Install Python or create a .venv folder first.
    pause
    exit /b 1
)

"%PYTHON_EXE%" -m pip show websocket-client >nul 2>nul
if errorlevel 1 (
    echo Installing websocket-client...
    "%PYTHON_EXE%" -m pip install websocket-client
    if errorlevel 1 (
        echo Failed to install websocket-client.
        pause
        exit /b 1
    )
)

if "%~1"=="" (
    set "DURATION_FLAG="
) else (
    set "DURATION_FLAG=--minutes %~1"
)

if defined DURATION_FLAG (
    echo Starting live BGP capture for %~1 minute(s)...
) else (
    echo Starting live BGP capture until you stop it...
)
echo Output CSV: %cd%\bgp_live_updates.csv
"%PYTHON_EXE%" bgp_live_to_csv.py --output bgp_live_updates.csv %DURATION_FLAG%
echo.
echo Done.
pause
