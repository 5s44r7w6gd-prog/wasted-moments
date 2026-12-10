@echo off
REM Wasted Moments - one-time setup. Right-click > Run as administrator.
cd /d "%~dp0"
echo Installing yt-dlp, FFmpeg and GitHub CLI (skip any already installed)...
winget install -e --id yt-dlp.yt-dlp --accept-source-agreements --accept-package-agreements
winget install -e --id Gyan.FFmpeg.Essentials --accept-source-agreements --accept-package-agreements
winget install -e --id GitHub.cli --accept-source-agreements --accept-package-agreements
set "PATH=%PATH%;%ProgramFiles%\GitHub CLI"
echo.
echo Now log in to GitHub (account that owns 5s44r7w6gd-prog/wasted-moments).
echo Choose: GitHub.com  ^>  HTTPS  ^>  Login with a web browser
gh auth login
echo.
echo Creating the automatic task (runs at every login and every 2 hours while the PC is on)...
schtasks /create /tn "WastedMomentsSync" /tr "powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"%~dp0wm_sync.ps1\"" /sc hourly /mo 2 /f
schtasks /create /tn "WastedMomentsSyncLogin" /tr "powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"%~dp0wm_sync.ps1\"" /sc onlogon /f
echo.
echo SETUP DONE. Starting the first sync now (keep this window open until it says Sync finished).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0wm_sync.ps1"
pause
