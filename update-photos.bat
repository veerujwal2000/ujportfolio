@echo off
REM Double-click this after adding, removing or renaming photos in the photos folder.
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
    python tools\update_photos.py
) else (
    py tools\update_photos.py
)
echo.
pause
