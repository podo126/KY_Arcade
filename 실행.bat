@echo off
rem Open the game in Chrome with sound allowed from the start (no click needed).
rem To use the deployed site, replace the URL below with its address.
set "URL=%~dp0index.html"

set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%LocalAppData%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" (echo Chrome not found. & pause & exit /b 1)

rem Separate profile so the flag applies even when normal Chrome is already open.
start "" "%CHROME%" --user-data-dir="%LocalAppData%\KY_Arcade_Booth_Chrome" --autoplay-policy=no-user-gesture-required --no-first-run "%URL%"
