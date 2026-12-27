@echo off
cd /d "%~dp0.." || exit /b 1
set GIT_TERMINAL_PROMPT=0
set GCM_INTERACTIVE=never
set PYTHONUTF8=1
echo [%date% %time%] Starting hourly news job >> hourly.log
".venv\Scripts\python.exe" -u -m hadoop.batch --scheduled --push <nul >> hourly.log 2>&1
exit /b %errorlevel%
