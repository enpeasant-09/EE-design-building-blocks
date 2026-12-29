@echo off
rem Places a generated project with the Python that comes with KiCad 10. Drop a project folder on this file, or run:
rem     place.bat C:\boards\my-board [options]
setlocal
set "PY=%ProgramFiles%\KiCad\10.0\bin\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0place.py" %*
pause
