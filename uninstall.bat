@echo off
title YT-Downloader Uninstaller
echo =====================================
echo    YT-Downloader Source Uninstaller 
echo             (For Windows)
echo =====================================
echo.

:: Get current directory
set DIR=%~dp0

echo This will permanently delete the application source code and settings located at:
echo %DIR%
echo.
set /p ans="Are you sure you want to proceed? (Y/N): "
if /i "%ans%" neq "Y" (
    echo.
    echo [X] Uninstallation aborted. No files were removed.
    pause
    exit /b
)

echo.
echo Removing files...

:: We launch a separate hidden command prompt to safely delete the folder after this script closes
start /b "" cmd /c "(timeout /t 2 >nul) & (rmdir /s /q \"%DIR%\")"

echo.
echo [!] The folder has been marked for deletion and will disappear in 2 seconds.
echo You can safely close this window.
pause
exit
