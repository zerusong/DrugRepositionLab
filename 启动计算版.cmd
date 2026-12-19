@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
title Celecoxib Lab
if not exist "py\python.exe" (
 echo Extract the entire ZIP file before starting the app.
 pause
 exit /b 1
)
"py\python.exe" -B -X utf8 "server.py" %*
if errorlevel 1 pause
endlocal
