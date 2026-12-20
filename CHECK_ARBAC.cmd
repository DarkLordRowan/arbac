@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH=%CD%"
set "PY=%CD%\.venv_arbac_home\Scripts\python.exe"
if not exist "%PY%" (
 echo Run INSTALL.cmd first.
 pause
 exit /b 1
)
"%PY%" -m pytest tests research_tests -q -rs
pause
