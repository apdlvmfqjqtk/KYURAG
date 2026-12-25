@echo off
setlocal
chcp 65001 > nul
cd /d "%~dp0"
set PYTHONUTF8=1
call tools\setup.bat
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m kyurag.update %*
set "result=%errorlevel%"
if not "%result%"=="0" goto done
if not exist cache\media\posts goto vectors
".venv\Scripts\python.exe" -u -m kyurag.media --guides
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -u -m kyurag.ingest
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m kyurag.audit
if errorlevel 1 exit /b 1
:vectors
if not exist cache\e5.sqlite goto done
".venv\Scripts\python.exe" -m kyurag.vectors
if errorlevel 1 exit /b 1
:done
echo 자료를 적용하려면 실행 중인 서버를 종료한 뒤 start.bat을 다시 열어 주세요.
exit /b %result%
