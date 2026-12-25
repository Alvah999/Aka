@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Start.cmd once before connecting an account.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" backend\setup_personal.py
pause
