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
set "PATH=%CD%\.venv_arbac_home\Scripts;%PATH%"
cmd /k python --version
