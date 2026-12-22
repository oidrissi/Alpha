@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv || goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m pip install --no-deps https://github.com/walidboulanouar/freefall/archive/e96ce3ed220afd79c3b25bb93c0cb5041fa7dc53.zip || goto fail
".venv\Scripts\python.exe" -m playwright install --no-shell chromium || goto fail
".venv\Scripts\python.exe" -m alpha.extension || goto fail
".venv\Scripts\python.exe" -m alpha.voices || goto fail
echo Ready. Run Launch.cmd
exit /b 0
:fail
echo Check Python 3.12 and network access.
pause
exit /b 1
