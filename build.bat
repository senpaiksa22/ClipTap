@echo off
title ClipTap v2.0 Build Script
echo ========================================
echo    ClipTap v2.0 - Build Script
echo ========================================
echo.

echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found! Install Python 3.10+ first.
    pause
    exit /b 1
)

echo [2/4] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies!
    pause
    exit /b 1
)

echo [3/4] Building ClipTap.exe (WebView2 native app)...
python -m PyInstaller --clean --noconfirm YT-Downloader.spec
if errorlevel 1 (
    echo ERROR: PyInstaller build failed!
    pause
    exit /b 1
)

echo [4/4] Copying external binaries to dist\ClipTap...
set DIST=dist\ClipTap

if exist "yt-dlp.exe" copy /Y "yt-dlp.exe" "%DIST%\yt-dlp.exe" >nul
if exist "ffmpeg.exe" copy /Y "ffmpeg.exe" "%DIST%\ffmpeg.exe" >nul
if exist "ffprobe.exe" copy /Y "ffprobe.exe" "%DIST%\ffprobe.exe" >nul
if exist "logo80.ico" copy /Y "logo80.ico" "%DIST%\logo80.ico" >nul

echo.
echo [Optional] Building Setup.exe with Inno Setup 6...
set ISCC1=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
set ISCC2=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
if exist "%ISCC1%" (
    "%ISCC1%" installer.iss
) else if exist "%ISCC2%" (
    "%ISCC2%" installer.iss
) else (
    echo Inno Setup 6 not found. Skipped Setup.exe creation.
)

echo.
echo ========================================
echo    BUILD COMPLETE!
echo    App:       %DIST%\ClipTap.exe
echo    Installer: installer_output\ClipTap-Setup-v2.0.0.exe
echo ========================================
pause
