@echo off
setlocal
chcp 65001 > nul
cd /d "%~dp0"
set PYTHONUTF8=1
call tools\setup.bat
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m pip install -r requirements-vector.txt
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m kyurag.vectors
exit /b %errorlevel%
