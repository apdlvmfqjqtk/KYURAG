@echo off
setlocal
chcp 65001 > nul
cd /d "%~dp0"
title KYURAG
set PYTHONUTF8=1
call tools\setup.bat
if errorlevel 1 goto fail
".venv\Scripts\python.exe" run.py %*
if errorlevel 1 goto fail
exit /b 0

:fail
echo 실행하지 못했습니다. 위의 오류를 확인해 주세요.
pause
exit /b 1
