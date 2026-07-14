@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang cai dat thu vien (neu thieu)...
py -3 -m pip install -r requirements.txt -q
echo.
echo Khoi dong bot...
py -3 bot.py
pause
