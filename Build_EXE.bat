@echo off
setlocal
cd /d "%~dp0"
set "LOG=%~dp0build.log"
where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.11 or newer is required on PATH.> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)

python -c "import PySide6, PyInstaller, PIL" >nul 2>nul
if errorlevel 1 (
    python -m pip install -r requirements.txt > "%LOG%" 2>&1
    if errorlevel 1 (start "" notepad.exe "%LOG%" & exit /b 1)
)

python make_icon.py > "%LOG%" 2>&1
if errorlevel 1 (
    echo Icon generation failed. Details are in build.log.>> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)

python -m PyInstaller --noconfirm --clean --onefile --windowed --name CrosshairVibe --icon "crosshairvibe.ico" --add-data "preset_library.json;." --add-data "crosshairvibe.svg;." CrosshairVibe.py >> "%LOG%" 2>&1
if errorlevel 1 (
    echo Build failed. Details are in build.log.>> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)
if not exist "dist\CrosshairVibe.exe" (
    echo Build command finished but dist\CrosshairVibe.exe was not created.>> "%LOG%"
    start "" notepad.exe "%LOG%"
    exit /b 1
)
endlocal
exit /b 0
