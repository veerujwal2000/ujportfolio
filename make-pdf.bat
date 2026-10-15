@echo off
REM Re-creates assets\Ujwal_Jain_Biodata.pdf from tools\biodata-pdf.html using Microsoft Edge.
REM Run this after changing details in tools\biodata-pdf.html (or the main photo).
cd /d "%~dp0"

set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" (
    echo Microsoft Edge was not found, so the PDF could not be made.
    pause
    exit /b 1
)

"%EDGE%" --headless --disable-gpu --no-pdf-header-footer --allow-file-access-from-files --virtual-time-budget=5000 --print-to-pdf="%~dp0assets\Ujwal_Jain_Biodata.pdf" "file:///%~dp0tools/biodata-pdf.html"

echo.
echo PDF saved to assets\Ujwal_Jain_Biodata.pdf
pause
