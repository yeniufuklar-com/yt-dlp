@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

echo ================================================
echo   Yeni Ufuklar - Medya Indirici - Windows Kurulumu
echo ================================================
echo.

set "SRC_DIR=%~dp0"
if "%SRC_DIR:~-1%"=="\" set "SRC_DIR=%SRC_DIR:~0,-1%"
set "DEFAULT_INSTALL_DIR=%LOCALAPPDATA%\yt-dlp-gui"

:: Python 3.11+ bul
set "PY_CMD="
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
    if !errorlevel!==0 set "PY_CMD=py -3"
)

if "%PY_CMD%"=="" (
    where python >nul 2>&1
    if %errorlevel%==0 (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
        if !errorlevel!==0 set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo [HATA] Sisteminizde Python 3.11 veya daha yeni bir surum bulunamadi.
    echo.
    echo Kurmak icin PowerShell/CMD uzerinde su komutu calistirabilirsiniz:
    echo   winget install -e --id Python.Python.3.12
    echo veya https://www.python.org/downloads/ adresinden kurup "Add Python to PATH" secin.
    pause
    exit /b 1
)

%PY_CMD% -c "import tkinter" >nul 2>&1
if not %errorlevel%==0 (
    echo [HATA] Python tkinter modulu bulunamadi.
    echo Lutfen Python kurulumunda "tcl/tk and IDLE" seceneginin aktif oldugundan emin olun.
    pause
    exit /b 1
)

echo Varsayilan kurulum konumu: %DEFAULT_INSTALL_DIR%
set "CUSTOM_DIR="
set /p "CUSTOM_DIR=Kurulum klasoru (varsayilan icin bos birakip Enter'a basin): "
if defined CUSTOM_DIR set "CUSTOM_DIR=!CUSTOM_DIR:"=!"

if "!CUSTOM_DIR!"=="" (
    set "INSTALL_DIR=%DEFAULT_INSTALL_DIR%"
) else (
    set "INSTALL_DIR=!CUSTOM_DIR!"
)

:: Sondaki ters egik cizgiyi temizle (orn. D:\Apps\ -> D:\Apps)
if not "!INSTALL_DIR!"=="" (
    if "!INSTALL_DIR:~-1!"=="\" if not "!INSTALL_DIR:~2,1!"=="" (
        if not "!INSTALL_DIR:~3!"=="" set "INSTALL_DIR=!INSTALL_DIR:~0,-1!"
    )
)

echo.
echo [1/4] Dosyalar kopyalaniyor: "!INSTALL_DIR!"
if not exist "!INSTALL_DIR!" mkdir "!INSTALL_DIR!"

if /I not "%SRC_DIR%"=="!INSTALL_DIR!" (
    set "CONFIG_BACKUP="
    if exist "!INSTALL_DIR!\gui\config.json" (
        copy /Y "!INSTALL_DIR!\gui\config.json" "%TEMP%\ytdlp_gui_cfg_bak.json" >nul
        set "CONFIG_BACKUP=%TEMP%\ytdlp_gui_cfg_bak.json"
    )
    set "HISTORY_BACKUP="
    if exist "!INSTALL_DIR!\gui\history.json" (
        copy /Y "!INSTALL_DIR!\gui\history.json" "%TEMP%\ytdlp_gui_hist_bak.json" >nul
        set "HISTORY_BACKUP=%TEMP%\ytdlp_gui_hist_bak.json"
    )

    if exist "!INSTALL_DIR!\yt_dlp" rmdir /S /Q "!INSTALL_DIR!\yt_dlp"
    if exist "!INSTALL_DIR!\gui" rmdir /S /Q "!INSTALL_DIR!\gui"

    xcopy /E /I /Y /Q "%SRC_DIR%\yt_dlp" "!INSTALL_DIR!\yt_dlp" >nul
    xcopy /E /I /Y /Q "%SRC_DIR%\gui" "!INSTALL_DIR!\gui" >nul
    if exist "%SRC_DIR%\pyproject.toml" copy /Y "%SRC_DIR%\pyproject.toml" "!INSTALL_DIR!\pyproject.toml" >nul
    if exist "%SRC_DIR%\LICENSE" copy /Y "%SRC_DIR%\LICENSE" "!INSTALL_DIR!\LICENSE" >nul
    if exist "%SRC_DIR%\README.md" copy /Y "%SRC_DIR%\README.md" "!INSTALL_DIR!\README.md" >nul
    if exist "%SRC_DIR%\README.yt-dlp.md" copy /Y "%SRC_DIR%\README.yt-dlp.md" "!INSTALL_DIR!\README.yt-dlp.md" >nul
    if exist "%SRC_DIR%\CHANGELOG.gui.md" copy /Y "%SRC_DIR%\CHANGELOG.gui.md" "!INSTALL_DIR!\CHANGELOG.gui.md" >nul
    if exist "%SRC_DIR%\supportedsites.md" copy /Y "%SRC_DIR%\supportedsites.md" "!INSTALL_DIR!\supportedsites.md" >nul
    if exist "%SRC_DIR%\install_ffmpeg.bat" (
        copy /Y "%SRC_DIR%\install_ffmpeg.bat" "!INSTALL_DIR!\install_ffmpeg.bat" >nul
    ) else if exist "%SRC_DIR%\gui\installer\install_ffmpeg.bat" (
        copy /Y "%SRC_DIR%\gui\installer\install_ffmpeg.bat" "!INSTALL_DIR!\install_ffmpeg.bat" >nul
    )
    if exist "%SRC_DIR%\install_deno.bat" (
        copy /Y "%SRC_DIR%\install_deno.bat" "!INSTALL_DIR!\install_deno.bat" >nul
    ) else if exist "%SRC_DIR%\gui\installer\install_deno.bat" (
        copy /Y "%SRC_DIR%\gui\installer\install_deno.bat" "!INSTALL_DIR!\install_deno.bat" >nul
    )

    if defined CONFIG_BACKUP (
        if exist "!CONFIG_BACKUP!" (
            copy /Y "!CONFIG_BACKUP!" "!INSTALL_DIR!\gui\config.json" >nul
            del "!CONFIG_BACKUP!" >nul 2>&1
        )
    )
    if defined HISTORY_BACKUP (
        if exist "!HISTORY_BACKUP!" (
            copy /Y "!HISTORY_BACKUP!" "!INSTALL_DIR!\gui\history.json" >nul
            del "!HISTORY_BACKUP!" >nul 2>&1
        )
    )
)

echo [2/4] Sanal ortam (.venv) hazirlaniyor...
if not exist "!INSTALL_DIR!\.venv\Scripts\python.exe" (
    %PY_CMD% -m venv "!INSTALL_DIR!\.venv"
)

echo [3/4] Baslaticilar ve kisayollar olusturuluyor...
set "VENV_PY=!INSTALL_DIR!\.venv\Scripts\python.exe"
if exist "!VENV_PY!" (
    "!VENV_PY!" "!INSTALL_DIR!\gui\win_shortcut.py" "!INSTALL_DIR!"
) else (
    echo [UYARI] Sanal ortam olusturulamadi, sistem Python kullanilacak.
    %PY_CMD% "!INSTALL_DIR!\gui\win_shortcut.py" "!INSTALL_DIR!"
)
if not !errorlevel!==0 (
    echo [UYARI] Kisayol adiminda bir uyari olustu; yukaridaki mesajlari kontrol edin.
)

if exist "!VENV_PY!" (
    echo.
    echo [4/4] Onerilen ag/medya paketleri kontrol ediliyor...
    "!VENV_PY!" -m pip install --disable-pip-version-check --quiet certifi mutagen pycryptodomex requests urllib3 websockets yt-dlp-ejs "curl-cffi>=0.10,<0.18"
    if not !errorlevel!==0 (
        echo [BILGI] Ek paket kurulumu atlandi veya kismen yuklendi; temel ozellikler calisacaktir.
    )
) else (
    echo [4/4] Ek paket adimi atlandi.
)

echo.
echo Kurulum tamamlandi!
echo Kurulum klasoru : !INSTALL_DIR!
echo Yedek kisayol   : !INSTALL_DIR!\Yeni Ufuklar - Medya Indirici.lnk
echo Alternatif      : !INSTALL_DIR!\yt-dlp-gui.bat
echo Guncellemek icin arayuzdeki "Guncelleme Kontrolu" dugmesine basabilir veya update.bat calistirabilirsiniz.

where ffmpeg >nul 2>&1
if not %errorlevel%==0 (
    if not exist "!INSTALL_DIR!\ffmpeg\ffmpeg.exe" (
        echo.
        echo [BILGI] FFmpeg bulunamadi. Yuksek cozunurluk birlestirme, altyazi gomme ve MP3/WAV/FLAC icin gereklidir.
        set "INSTALL_FF=E"
        set /p "INSTALL_FF=FFmpeg simdi otomatik kurulsun mu? [E/h]: "
        if /I "!INSTALL_FF!"=="E" (
            if exist "!INSTALL_DIR!\install_ffmpeg.bat" call "!INSTALL_DIR!\install_ffmpeg.bat" --auto
        ) else (
            echo   Daha sonra "!INSTALL_DIR!\install_ffmpeg.bat" betigini calistirabilir veya:
            echo   winget install -e --id Gyan.FFmpeg
        )
    )
)

where deno >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    where node >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        if not exist "!INSTALL_DIR!\deno\deno.exe" (
            echo.
            echo [BILGI] YouTube tam formatlari ^(EJS^) icin Deno veya Node.js onerilir.
            set "INSTALL_DN=E"
            set /p "INSTALL_DN=Tasinabilir Deno simdi kurulsun mu? [E/h]: "
            if /I "!INSTALL_DN!"=="E" (
                if exist "!INSTALL_DIR!\install_deno.bat" call "!INSTALL_DIR!\install_deno.bat" --auto
            ) else (
                echo   Daha sonra "!INSTALL_DIR!\install_deno.bat" betigini calistirabilirsiniz.
            )
        )
    )
)

echo.
pause
