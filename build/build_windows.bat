@echo off
setlocal enabledelayedexpansion

echo ============================================
echo  Audio to Text - Windows Build
echo ============================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo Python not found. Install Python 3.11+ from https://python.org
    echo Make sure "Add Python to PATH" is checked during install.
    pause
    exit /b 1
)

python --version
echo.

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo.
echo Building executable...
python -m PyInstaller ^
    --noconfirm ^
    --windowed ^
    --name "AudioToText" ^
    --paths src ^
    --collect-all RealtimeSTT ^
    --hidden-import RealtimeSTT ^
    --hidden-import sherpa_onnx ^
    --hidden-import pyaudio ^
    src\main.py

echo.
echo ============================================
echo  Build complete!
echo  Output: dist\AudioToText\AudioToText.exe
echo ============================================
echo.
echo To create an installer, run:
echo   build\create_installer.bat
echo.
pause
