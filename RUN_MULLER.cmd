@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH=%CD%"
set "PY=%CD%\.venv_arbac_home\Scripts\python.exe"
if not exist "%PY%" python -m venv .venv_arbac_home
if not exist "%PY%" goto error
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto error
"%PY%" -m pytest -q tests/test_muller_mpfr.py
if errorlevel 1 goto error
set "FOLDER=out\muller_%RANDOM%_%RANDOM%"
"%PY%" -m tools.muller_mpfr --out "%FOLDER%"
if errorlevel 1 goto error
echo Results: %FOLDER%
start "" "%CD%\%FOLDER%"
pause
exit /b 0
:error
echo Check Python and the messages above.
pause
exit /b 1
