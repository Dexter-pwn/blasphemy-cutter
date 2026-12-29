@echo off
setlocal
set "HERE=%~dp0"
set "CUTTER=%HERE%BlasphemyCutter\cutter.exe"
if not exist "%CUTTER%" (
  echo Cutter not found: %CUTTER%
  echo Run bootstrap.ps1 first.
  exit /b 1
)
start "" "%CUTTER%" %*
