@echo off
setlocal
title Push The Forgotten House to GitHub
set "REPO=https://github.com/Gaurav50015imed/The-Forgotten-House.git"
set "G=git -c core.autocrlf=true"

cd /d "%~dp0"
if exist "the_forgotten_house\main.py" cd the_forgotten_house
if not exist "main.py" goto nogame
where git >nul 2>nul || goto nogit

if exist ".git" goto ready
echo Connecting this folder to your repository...
git init -q || goto failed
git remote add origin %REPO% || goto failed
%G% fetch -q origin main || goto failed
git reset -q origin/main || goto failed
git branch -M main || goto failed

:ready
git remote set-url origin %REPO% 2>nul || git remote add origin %REPO% || goto failed
git config user.name >nul || git config user.name "Gaurav50015imed"
git config user.email >nul || git config user.email "gaurav.pandey1-imed@bvp.edu.in"

echo Saving your changes...
%G% add -A || goto failed
%G% diff --cached --quiet && goto sync
%G% commit -q -m "Update The Forgotten House" || goto failed

:sync
echo Backing up what is on GitHub now...
set "BACKUP="
%G% fetch -q origin main || goto upload
set "BACKUP=backup-%RANDOM%%RANDOM%"
git push -q origin FETCH_HEAD:refs/heads/%BACKUP% || goto failed

:upload
echo Overwriting GitHub with this folder. Sign in if a window opens.
git push --force -u origin HEAD:main || goto failed
if defined BACKUP echo The old version is saved on GitHub as branch %BACKUP%
echo.
echo DONE. Check the Actions tab on GitHub to see the web version build.
goto end

:nogame
echo Could not find the game. Put this file in the folder that contains
echo the_forgotten_house, or inside the_forgotten_house itself.
goto end

:nogit
echo Git is not installed. Get it from https://git-scm.com/download/win
echo Then run this file again.
goto end

:failed
echo.
echo Upload failed. Send a screenshot of this window for help.

:end
pause
