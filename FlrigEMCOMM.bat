@echo off
rem Flrig EMCOMM for Windows - double-click to start it from the code, no build needed.
rem Uses the "py" launcher if present, otherwise "python".
rem Test runs use their own copy of your station list, kept in %APPDATA%\Flrig EMCOMM Test,
rem so it carries over from build to build and the list your installed Flrig EMCOMM uses
rem is never changed. Delete that folder for a fresh copy of your installed list.
cd /d "%~dp0"

set "PY=py"
where py >nul 2>nul || set "PY=python"
where %PY% >nul 2>nul || (
    echo Python was not found. Install Python 3.9+ from python.org and tick "Add Python to PATH".
    pause
    exit /b 1
)

set "FLRIG_EMCOMM_DATA=%APPDATA%\Flrig EMCOMM Test"
if not exist "%FLRIG_EMCOMM_DATA%\flrig_stations.json" if exist "%APPDATA%\Flrig EMCOMM\flrig_stations.json" (
    mkdir "%FLRIG_EMCOMM_DATA%" 2>nul
    copy /y "%APPDATA%\Flrig EMCOMM\flrig_stations.json" "%FLRIG_EMCOMM_DATA%\" >nul
    echo Copied your station list into %FLRIG_EMCOMM_DATA% for testing.
)

%PY% run.py
if errorlevel 1 (
    echo.
    echo Flrig EMCOMM exited with an error - see the messages above, or "%FLRIG_EMCOMM_DATA%\flrig_emcomm.log"
    pause
)
