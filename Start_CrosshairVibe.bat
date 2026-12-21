@echo off
setlocal
cd /d "%~dp0"
set "LOG=%LOCALAPPDATA%\CrosshairVibe\launcher.log"
if not exist "%LOCALAPPDATA%\CrosshairVibe" mkdir "%LOCALAPPDATA%\CrosshairVibe" >nul 2>nul

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found in PATH. Install Python 3.11 or newer.> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)

python -c "import PySide6" >nul 2>nul
if errorlevel 1 (
    python -m pip install -r requirements.txt >> "%LOG%" 2>&1
    if errorlevel 1 (
        echo PySide6 installation failed. See this log: %LOG%>> "%LOG%"
        start "" notepad.exe "%LOG%"
        exit /b 1
    )
)

where pythonw >nul 2>nul
if errorlevel 1 (
    echo pythonw.exe was not found in PATH.>> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)

rem Start the GUI without leaving a CMD window open. Startup output is logged.
start "" /B pythonw "%~dp0CrosshairVibe.py" >> "%LOG%" 2>&1
endlocal
exit /b 0
