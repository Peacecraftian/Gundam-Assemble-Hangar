@echo off
setlocal
title Gundam Station - Clean up automatic starts
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if exist "%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe" set "ps=%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe"
if /i "%~1"=="/preview" goto preview
if not "%~1"=="" exit /b 2
"%ps%" -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0CleanStationStartup.ps1"
set "result=%errorlevel%"
pause
exit /b %result%
:preview
"%ps%" -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0CleanStationStartup.ps1" -Preview
exit /b %errorlevel%
