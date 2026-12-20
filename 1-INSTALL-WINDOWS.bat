@echo off
cd /d "%~dp0"
echo Installing Python packages, wait 1-2 minutes...
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 -m pip install -r requirements.txt
) else (
  python -m pip install -r requirements.txt
)
echo.
echo DONE. Now double-click 2-AUTH-WINDOWS.bat
pause
