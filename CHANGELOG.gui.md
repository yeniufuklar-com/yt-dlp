# Changelog — Yeni Ufuklar - YouTube İndirici

All notable changes to the **Yeni Ufuklar - YouTube İndirici** desktop GUI fork (`yeniufuklar-com/yt-dlp`) are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [2.1.4] - 2026-12-31

### Added
- **Live Stream From Start (`--live-from-start`):** Added `Canlı yayını baştan indir` option in **Ek Seçenekler** persisted in `config.json` and wired across downloads, queue, and history (all 15 languages).
- **Live Stream Badge & Recording Monitor:** Active live streams now display a `🔴 CANLI` badge in the preview card and live elapsed time + file size updates (`🔴 00:42 · 18.4 MB`) during recording.
- **Graceful Stop & Save Live (`Kaydı Bitir ve Kaydet`):** Stopping an active live recording now sends `q` to FFmpeg `stdin` (or cleanly breaks native live fragment loops via `KeyboardInterrupt`) so recorded footage up to that moment is cleanly finalized and saved as a playable file.

## [2.1.3] - 2026-12-31

### Added
- **`cookies.txt` 5-Step Help Popup & `?` Button:** Selecting `cookies.txt Dosyası` without an existing file now opens a 5-step localized guide popup (all 15 languages) with a direct **Select File...** button; a compact **`?`** button remains beside the file button to reopen the guide anytime.

## [2.1.2] - 2026-12-31

### Changed
- **Upstream `yt-dlp` Sync (`2026.12.12` + latest `upstream/master`, 37 commits):** Merged `curl_cffi 0.17.1` compatibility, YouTube livestream muxed m3u8 & JS fixes, fragment downloader options, format filtering fixes, `requests`/`urllib3` updates, and extractor fixes (`Naver`, `Bilibili`, `SVT Play`, `TV4`, `UR Play`, `xHamster`).
- **Synced Upstream Docs:** Updated preserved `README.yt-dlp.md` from `upstream/master:README.md` and regenerated `supportedsites.md`.

## [2.1.1] - 2026-12-31

### Added
- **`cookies.txt` File Support (`cookiefile`):** Added `cookies.txt Dosyası` option to the browser cookie selector with a browse button, persisted `config.cookies_file`, and wired into downloads, metadata fetch, and subtitle translation fallback.
- **Turkish Cookie & Bot Verification Error Hints:** Improved `translate_error()` messages for `Could not copy Chrome cookie database` / App-Bound Encryption errors and YouTube `Sign in to confirm you're not a bot` prompts.

### Fixed
- **Updater Version Display:** When a newer commit on `master` shares the same `APP_VERSION`, `gui/updater.py` now appends the short commit SHA (e.g. `2.1.0 (2d8e89d)`) instead of showing identical `Mevcut: 2.1.0 → Yeni: 2.1.0`.

## [2.1.0] - 2026-12-07

### Added
- **Live Queueing & Batch URL Import:** Decoupled URL/metadata fetching from active downloads so users can inspect new links and click **+ Add to Queue** while a download runs; added **Batch Add** (`.txt` / multi-line URLs) and **Queue Manager** (reorder/remove) dialogs.
- **YouTube JS Runtime (`Deno/Node/Bun/QuickJS`) Support (`gui/js_runtime.py`):** Auto-detects installed JS runtimes and passes `js_runtimes` to `yt-dlp`; added clickable header **JS** status badge with 1-click portable Deno installer plus `gui/installer/install_deno.bat` & `install_deno.sh`.
- **Subtitles / Cover Only Mode:** Added 3rd mode (`subs_only`) using `skip_download` + thumbnail JPG conversion without touching download archives.
- **Split Chapters & Flexible Naming Layout:** Added **Split by chapters** (`FFmpegSplitChapters` with chapter `outtmpl`), **Create subfolder** toggle, and selectable filename templates (`Title`, `Channel - Title`, `Date - Title`, `Index - Title`).
- **Thumbnail Preview & Live Dark Mode:** Added clickable 160x90 video cover thumbnail preview in the URL card and instant **🌙/☀️** Light/Dark theme switching persisted in `config.json`.
- **Bandwidth Limit, Proxy & Completion Notifications:** Added configurable download rate limit (`ratelimit`), optional HTTP/SOCKS5 `proxy` across info/download/subtitle-fallback calls, and desktop/sound completion notification.

## [2.0.1] - 2026-12-07

### Changed
- **Brand Subtitle Refresh (`Yeni Ufuklar - Medya İndirici`):** Renamed subtitle from `YouTube İndirici` / `YouTube Downloader` to `Medya İndirici` / `Media Downloader` across all 15 locales, `gui/__init__.py`, `gui/win_shortcut.py`, installers, and documentation to reflect support for 1,700+ media websites.
- **Updated Supported Sites (`supportedsites.md`):** Regenerated `supportedsites.md` from synced upstream `yt-dlp` (`2026.12.06`) extractors (including `nrlwatch`, `SPWN`, `SPWNCrew`), linked it from `README.md`, all 15 `gui/docs/README.<lang>.md` & `HOWTO.<lang>.md`, and bundled it in portable ZIP builds and `gui/updater.py`.

### Added
- **Supported Sites Button in About Dialog:** Added a localized **"Desteklenen Siteler (1.700+)"** (`dialog.about_btn_sites`) button in the `i` About/Licenses dialog linking directly to `supportedsites.md`.
- **Supported Site Tooltip:** Updated `tip.url` across all 15 languages to highlight support for YouTube and 1,700+ supported sites.

## [2.0.0] - 2026-12-07

### Added
- **15-Language Live Internationalization (`gui/i18n.py`, `gui/locales/*.json`):** Added complete translations (187 UI keys) and instant live language switching for `tr`, `en`, `de`, `fr`, `ar`, `ru`, `fa`, `el`, `it`, `es`, `az`, `pt`, `zh`, `ja`, and `hi`, with OS locale auto-detection on first launch and persisted `config.language`.
- **RTL Support:** Automatic right-aligned text and layout adjustments for Arabic (`ar`) and Persian (`fa`).
- **Yeni Ufuklar Branding:** Prominent Turkish-flag red (`#E30A17`) **Yeni Ufuklar** brand title paired with localized subtitle in header, About dialog, window title, shortcuts, and installers.
- **In-App Help & Attribution Dialogs:** Added **`?`** (How-To Guide viewer loading `gui/docs/HOWTO.<lang>.md`) and **`i`** (About & Open-Source Licenses dialog attributing `yt-dlp` Unlicense, `FFmpeg` LGPL/GPL, and `curl_cffi` MIT).
- **Multilingual Documentation (`gui/docs/`):** Created `README.<lang>.md` and `HOWTO.<lang>.md` in all 15 supported languages, a new root `README.md` showcase, and preserved the original upstream yt-dlp documentation in `README.yt-dlp.md`.
- **Automatic FFmpeg Installers:** Added standalone `gui/installer/install_ffmpeg.bat` (`winget` / portable `gyan.dev` fallback) and `gui/installer/install_ffmpeg.sh` (`apt-get`/`dnf`/`pacman`/`zypper`/`brew`), integrated optionally into `install_windows.bat` and `install_linux.sh` and bundled inside portable ZIP builds.

### Changed
- Upgraded `APP_VERSION` to `2.0.0`, updated `PillTabBar` with `set_labels()` dynamic width recalculation on language switch, updated `gui/build.py` to bundle `gui/locales` and `gui/docs`, updated `gui/updater.py` ZIP sync allowlist (`CHANGELOG.md`, `README.yt-dlp.md`), and updated GitHub Actions workflow title.

## [1.3.x] - Prior GUI Milestones
- **Unified Multi-Stage Progress Bar:** Weighted overall download progress (`%0–%100`) across video, multi-audio streams, and FFmpeg merge steps with active stage indicator (e.g. `2/4`).
- **Browser Impersonation & Smart Subtitle Fallback:** Background `curl_cffi` provisioning, subtitle HTTP 429 sleep/retry spacing, missing-subtitle reporting, and optional free Google Translate `.srt` generation + FFmpeg soft-sub embedding.
- **Multi-Audio Dubbing & Playlist Picker:** Checkbox pickers for dubbed audio tracks, searchable subtitles, individual playlist video selection, pause/resume download archive, queue, and 20-entry history.
