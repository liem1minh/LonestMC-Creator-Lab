@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 server.py
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Install Python 3.10+ from python.org, enable Add Python to PATH.
  ) else (
    python server.py
  )
)
pause
