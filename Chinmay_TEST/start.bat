@echo off
rem Writes the test file and the test sheet of a board. Drag the root .kicad_sch onto this file.
setlocal
set "PY=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if not exist "%PY%" set "PY=python"
if "%~1"=="" (
  echo Drag the root .kicad_sch file of your board onto this file.
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0"
"%PY%" -m blocktest board %*
pause
