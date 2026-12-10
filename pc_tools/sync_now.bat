@echo off
REM Run the footage sync right now and watch it.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0wm_sync.ps1"
pause
