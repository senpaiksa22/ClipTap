@echo off
title YT-Downloader Build Script
echo ========================================
echo    YT-Downloader - Build Script
echo ========================================
echo.

:: Step 1: Check Python
echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found! Install Python 3.8+ first.
    pause
    exit /b 1
)
echo       Python found.
echo.

:: Step 2: Install dependencies
echo [2/4] Installing dependencies...
pip install eel pyinstaller
if errorlevel 1 (
    echo ERROR: Failed to install dependencies!
    pause
    exit /b 1
)
echo       Dependencies installed.
echo.

:: Step 3: Build EXE with PyInstaller (using python -m to avoid PATH issues)
echo [3/4] Building EXE (this may take a minute)...
python -m PyInstaller --clean --noconfirm YT-Downloader.spec
if errorlevel 1 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)
echo       Build complete.
echo.

:: Step 4: Copy external binaries to dist folder
echo [4/4] Copying external files to dist...
set DIST=dist\YT-Downloader

:: Copy yt-dlp.exe if it exists in project root
if exist "yt-dlp.exe" (
    copy /Y "yt-dlp.exe" "%DIST%\yt-dlp.exe" >nul
    echo       Copied yt-dlp.exe
)

:: Copy ffmpeg.exe if it exists
if exist "ffmpeg.exe" (
    copy /Y "ffmpeg.exe" "%DIST%\ffmpeg.exe" >nul
    echo       Copied ffmpeg.exe
)

:: Copy ffprobe.exe if it exists
if exist "ffprobe.exe" (
    copy /Y "ffprobe.exe" "%DIST%\ffprobe.exe" >nul
    echo       Copied ffprobe.exe
)

:: Copy icon
if exist "logo80.ico" (
    copy /Y "logo80.ico" "%DIST%\logo80.ico" >nul
    echo       Copied logo80.ico
)

echo.
echo ========================================
echo    BUILD SUCCESSFUL!
echo    Output: %DIST%\YT-Downloader.exe
echo ========================================
echo.
echo You can now run the installer script
echo with Inno Setup to create Setup.exe
echo.
pause
