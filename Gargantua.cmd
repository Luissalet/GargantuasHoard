@echo off
setlocal
set "reader=%~dp0index.html"
if /i "%~1"=="demo" set "reader=%~dp0demo\Gargantua.html"
if not exist "%reader%" (
    echo No se encuentra "%reader%". 1>&2
    exit /b 1
)
start "" "%reader%"
exit /b %errorlevel%
