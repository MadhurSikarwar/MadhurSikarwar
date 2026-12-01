@echo off
cd /d "%~dp0"
python scripts\preview_profile.py --open
if errorlevel 1 pause
