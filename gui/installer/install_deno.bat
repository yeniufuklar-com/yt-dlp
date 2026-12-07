@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "DENO_DIR=%APP_DIR%\deno"
set "AUTO_MODE=0"
if /I "%~1"=="--auto" set "AUTO_MODE=1"

echo ========================================================================
echo   Yeni Ufuklar - Medya Indirici : Deno (JS Runtime) Kurulum Betigi
echo ========================================================================
echo.

where deno >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [TAMAM] Sistem PATH icinde Deno zaten kurulu:
    where deno
    goto :done_ok
)

where node >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [TAMAM] Sistem PATH icinde Node.js zaten kurulu:
    where node
    goto :done_ok
)

if exist "%DENO_DIR%\deno.exe" (
    echo [TAMAM] Tasinabilir Deno zaten mevcut: "%DENO_DIR%\deno.exe"
    goto :done_ok
)

echo [BILGI] YouTube'un tam format listesi ve EJS cozumlemesi icin Deno/Node onerilir.
echo.

where winget >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [1/2] winget ile DenoLand.Deno kuruluyor...
    winget install -e --id DenoLand.Deno --accept-source-agreements --accept-package-agreements
    if !ERRORLEVEL!==0 (
        echo [TAMAM] winget ile Deno kuruldu.
        goto :done_ok
    )
    echo [UYARI] winget kurulumu basarisiz oldu, tasinabilir Deno indiriliyor...
)

echo [2/2] Tasinabilir Deno indiriliyor ^(github.com/denoland/deno^)...
if not exist "%DENO_DIR%" mkdir "%DENO_DIR%"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference = 'Stop'; " ^
  "$ProgressPreference = 'SilentlyContinue'; " ^
  "$arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'deno-aarch64-pc-windows-msvc.zip' } else { 'deno-x86_64-pc-windows-msvc.zip' }; " ^
  "$zipUrl = 'https://github.com/denoland/deno/releases/latest/download/' + $arch; " ^
  "$tmpZip = Join-Path $env:TEMP 'deno-portable.zip'; " ^
  "Invoke-WebRequest -Uri $zipUrl -OutFile $tmpZip -UseBasicParsing; " ^
  "Expand-Archive -Path $tmpZip -DestinationPath '%DENO_DIR%' -Force; " ^
  "Remove-Item -Force $tmpZip -ErrorAction SilentlyContinue"

if exist "%DENO_DIR%\deno.exe" (
    echo [TAMAM] Tasinabilir Deno kuruldu: "%DENO_DIR%\deno.exe"
    goto :done_ok
)

echo [HATA] Deno otomatik kurulamadi.
echo Elle kurmak icin: winget install -e --id DenoLand.Deno
if "%AUTO_MODE%"=="0" pause
exit /b 1

:done_ok
echo.
if "%AUTO_MODE%"=="0" pause
exit /b 0
