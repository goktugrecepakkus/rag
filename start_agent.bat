@echo off
cd /d "%~dp0"
if exist venv\Scripts\activate (
    call venv\Scripts\activate
)
echo Starting Windows AI Agent (FinTech Edition)...
python main.py %*
pause
