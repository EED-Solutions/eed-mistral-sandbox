@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0start-open-webui.ps1"
set "exitCode=%ERRORLEVEL%"
if not "%exitCode%"=="0" (
    echo.
    echo Open WebUI launcher exited with code %exitCode%.
    pause
)
exit /b %exitCode%
