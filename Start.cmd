@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto fail
choice /C DL /M "D = Demo without AI, L = Local Ollama"
if errorlevel 2 goto local
".venv\Scripts\python.exe" backend\launch.py --demo
goto end
:local
".venv\Scripts\python.exe" backend\launch.py
goto end
:fail
echo Install Python 3.12 with the Windows py launcher and check your internet connection.
:end
pause
