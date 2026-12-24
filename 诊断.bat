@echo off
cd /d "%~dp0"
python "%~dp0status_widget.py" --diagnose
pause
