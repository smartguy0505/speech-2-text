@echo off
setlocal

echo ============================================
echo  Audio to Text - Installer Setup
echo ============================================
echo.

where iscc >nul 2>&1
if errorlevel 1 (
    echo Inno Setup not found.
    echo.
    echo Install Inno Setup 6 from: https://jrsoftware.org/isinfo.php
    echo Then add its folder to PATH, e.g.:
    echo   C:\Program Files ^(x86^)\Inno Setup 6
    echo.
    echo Alternatively, distribute the folder:
    echo   dist\AudioToText\
    echo as a ZIP file — run AudioToText.exe inside it.
    pause
    exit /b 1
)

iscc build\installer.iss
echo.
echo Installer created in: dist\AudioToTextSetup.exe
pause
