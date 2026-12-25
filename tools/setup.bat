@echo off
if exist .venv\Scripts\python.exe goto packages
echo KYURAG - 가상 환경을 준비합니다.
python -m venv .venv
if errorlevel 1 exit /b 1
:packages
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,bs4,httpx,dotenv,pydantic,protego; assert pydantic.VERSION.startswith('2.')" 2>nul
if not errorlevel 1 exit /b 0
".venv\Scripts\python.exe" -m pip install -r requirements.txt
exit /b %errorlevel%
