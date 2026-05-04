@echo off
cd /d "%~dp0"
if exist venv\Scripts\activate (
    call venv\Scripts\activate
)
echo Starting Telegram Bot...
python main.py --mode telegram
pause
