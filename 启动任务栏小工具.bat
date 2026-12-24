@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq '状态栏小工具.exe' -or $_.CommandLine -like '*status_widget.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" >nul 2>nul
timeout /t 1 /nobreak >nul
if exist "%~dp0状态栏小工具.exe" (
  start "" "%~dp0状态栏小工具.exe"
  exit /b
)
start "" "%LocalAppData%\Programs\Python\Python311\pythonw.exe" "%~dp0status_widget.py"
if errorlevel 1 (
  start "" pythonw.exe "%~dp0status_widget.py"
)
