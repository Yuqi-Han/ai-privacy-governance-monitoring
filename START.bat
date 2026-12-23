@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3 run.py --serve
goto done
:fallback
python run.py --serve
:done
if errorlevel 1 (
  echo Check that Python 3.10 or newer is installed and extract the entire ZIP.
  pause
  exit /b 1
)
