@echo off
rem Daily profile refresh on this PC: ledger counts, rebuild artwork + README, commit and push if anything changed.
rem Runs from Task Scheduler (see install_daily_task.ps1). Usage: daily_update.cmd [path\to\python.exe]
setlocal
cd /d "%~dp0.."
set "PY=%~1"
if "%PY%"=="" set "PY=python"
if not exist output mkdir output
set "LOG=output\daily.log"
echo. >> "%LOG%"
echo [%date% %time%] Daily update started >> "%LOG%"

git pull --rebase --autostash >> "%LOG%" 2>&1 || goto :fail
"%PY%" scripts\refresh_ledger.py >> "%LOG%" 2>&1 || goto :fail
"%PY%" scripts\build_profile.py >> "%LOG%" 2>&1 || goto :fail

git add README.md assets/profile >> "%LOG%" 2>&1
git diff --cached --quiet && (echo Nothing changed. >> "%LOG%" & exit /b 0)
git commit -m "Daily ledger update" >> "%LOG%" 2>&1 || goto :fail
git push >> "%LOG%" 2>&1 || goto :fail
echo Pushed. >> "%LOG%"
exit /b 0

:fail
echo FAILED - see the lines above. >> "%LOG%"
exit /b 1
