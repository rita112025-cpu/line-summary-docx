@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
start "" powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -WindowStyle Hidden -Command "$code=[IO.File]::ReadAllText('%~dp0gui.ps1',[Text.Encoding]::UTF8); & ([ScriptBlock]::Create($code))"
exit /b 0
:missing
echo ERROR: .venv not found. Follow README.md to install first.
pause
exit /b 1
