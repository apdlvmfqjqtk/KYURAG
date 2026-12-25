@echo off
cd /d "%~dp0"
call evaluate.bat --provider gemini --all
exit /b %errorlevel%
