@echo off
setlocal
chcp 65001 > nul
cd /d "%~dp0"
set PYTHONUTF8=1
call tools\setup.bat
if errorlevel 1 exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist attachments mkdir attachments
"%PY%" -m pip install -r requirements-files.txt
if errorlevel 1 exit /b 1
"%PY%" -u -m kyurag.media --guides %*
if errorlevel 1 exit /b 1
"%PY%" -u -m kyurag.ingest --retry
if errorlevel 1 exit /b 1
"%PY%" -m kyurag.audit
if errorlevel 1 exit /b 1
"%PY%" -m kyurag.vectors
if errorlevel 1 exit /b 1
echo cache\files.csv 에서 결과를 확인하세요. 실행 중인 서버는 재시작해 주세요.
exit /b 0
