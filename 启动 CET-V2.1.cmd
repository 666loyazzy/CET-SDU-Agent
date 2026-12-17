@echo off
setlocal
cd /d "%~dp0cet-agent"
echo CET Agent V2.1 - Starting the web app and pronunciation service...
echo Press Ctrl+C to stop both services.
if not exist ".venv\Scripts\python.exe" goto missing
if not exist ".speech-venv\Scripts\python.exe" goto missing
if not exist "frontend\vocab\index.html" goto missing
".venv\Scripts\python.exe" scripts\run_pronunciation.py --open-browser
if errorlevel 1 pause
exit /b
:missing
echo Missing local dependencies or frontend build. See README.md.
pause
exit /b 1
