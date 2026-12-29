@echo off
rem Opens the board generator in the browser, with the Python that comes with KiCad 10.
setlocal
set "PY=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if not exist "%PY%" set "PY=python"
cd /d "%~dp0"
"%PY%" -m boardgen serve %*
if errorlevel 1 pause
