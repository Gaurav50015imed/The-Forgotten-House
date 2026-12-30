@echo off
title The Forgotten House
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto deps
echo First-time setup, this takes a minute...
py -3 -m venv .venv 2>nul || python -m venv .venv
if not exist .venv\Scripts\python.exe goto nopython
:deps
.venv\Scripts\python -c "import pygame, numpy" 2>nul || .venv\Scripts\python -m pip install -r requirements.txt || goto failed
.venv\Scripts\python main.py || goto failed
exit /b 0
:nopython
echo Python was not found. Install it from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH" during install, then run PLAY.bat again.
pause
exit /b 1
:failed
echo.
echo Something went wrong. Copy the text above and send it for a fix.
pause
exit /b 1
