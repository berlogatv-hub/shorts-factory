@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 upload.py --auth
) else (
  python upload.py --auth
)
echo.
echo If you see an error above, copy it into the chat.
pause
