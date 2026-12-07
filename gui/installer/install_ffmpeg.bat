@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "FFMPEG_DIR=%APP_DIR%\ffmpeg"
set "AUTO_MODE=0"
if /I "%~1"=="--auto" set "AUTO_MODE=1"

echo ========================================================================
echo   Yeni Ufuklar - YouTube Indirici : FFmpeg Kurulum Betigi
echo ========================================================================
echo.

where ffmpeg >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [TAMAM] Sistem PATH icinde FFmpeg zaten kurulu:
    where ffmpeg
    goto :done_ok
)

if exist "%FFMPEG_DIR%\ffmpeg.exe" (
    echo [TAMAM] Tasinabilir FFmpeg zaten mevcut: "%FFMPEG_DIR%\ffmpeg.exe"
    goto :done_ok
)

if exist "%APP_DIR%\ffmpeg.exe" (
    echo [TAMAM] Tasinabilir FFmpeg zaten mevcut: "%APP_DIR%\ffmpeg.exe"
    goto :done_ok
)

echo [BILGI] FFmpeg bulunamadi.
echo Yuksek cozunurluk (1080p/4K) birlestirme, MKV, altyazi gomme ve MP3/WAV/FLAC
echo donusumu icin FFmpeg gereklidir.
echo.

where winget >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [1/2] winget ile Gyan.FFmpeg kuruluyor...
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
    if !ERRORLEVEL!==0 (
        echo [TAMAM] winget ile FFmpeg kuruldu.
        goto :done_ok
    )
    echo [UYARI] winget kurulumu basarisiz oldu, tasinabilir ZIP indirmeye geciliyor...
)

echo [2/2] Tasinabilir FFmpeg indiriliyor ^(gyan.dev^)...
if not exist "%FFMPEG_DIR%" mkdir "%FFMPEG_DIR%"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference = 'Stop'; " ^
  "$ProgressPreference = 'SilentlyContinue'; " ^
  "$zipUrl = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'; " ^
  "$tmpZip = Join-Path $env:TEMP 'ffmpeg-essentials.zip'; " ^
  "$tmpExt = Join-Path $env:TEMP 'ffmpeg-extract'; " ^
  "if (Test-Path $tmpExt) { Remove-Item -Recurse -Force $tmpExt }; " ^
  "Invoke-WebRequest -Uri $zipUrl -OutFile $tmpZip -UseBasicParsing; " ^
  "Expand-Archive -Path $tmpZip -DestinationPath $tmpExt -Force; " ^
  "$ff = Get-ChildItem -Path $tmpExt -Recurse -Filter 'ffmpeg.exe' | Select-Object -First 1; " ^
  "if (-not $ff) { throw 'ffmpeg.exe arsivde bulunamadi' }; " ^
  "Copy-Item -Force $ff.FullName (Join-Path '%FFMPEG_DIR%' 'ffmpeg.exe'); " ^
  "$fp = Join-Path $ff.DirectoryName 'ffprobe.exe'; " ^
  "if (Test-Path $fp) { Copy-Item -Force $fp (Join-Path '%FFMPEG_DIR%' 'ffprobe.exe') }; " ^
  "Remove-Item -Force $tmpZip -ErrorAction SilentlyContinue; " ^
  "Remove-Item -Recurse -Force $tmpExt -ErrorAction SilentlyContinue"

if exist "%FFMPEG_DIR%\ffmpeg.exe" (
    echo [TAMAM] Tasinabilir FFmpeg kuruldu: "%FFMPEG_DIR%\ffmpeg.exe"
    goto :done_ok
)

echo [HATA] FFmpeg otomatik kurulamadi.
echo Elle kurmak icin: winget install -e --id Gyan.FFmpeg
echo veya https://www.gyan.dev/ffmpeg/builds/ adresinden indirip
echo ffmpeg.exe dosyasini "%FFMPEG_DIR%\" klasorune kopyalayin.
if "%AUTO_MODE%"=="0" pause
exit /b 1

:done_ok
echo.
if "%AUTO_MODE%"=="0" pause
exit /b 0
