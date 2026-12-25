@echo off
setlocal
chcp 65001 > nul
cd /d "%~dp0"
set PYTHONUTF8=1
call tools\setup.bat
if errorlevel 1 exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist cache\e5.sqlite call setup_vectors.bat
if errorlevel 1 exit /b 1
"%PY%" -m kyurag.evaluate %*
set "result=%errorlevel%"
pause
exit /b %result%
