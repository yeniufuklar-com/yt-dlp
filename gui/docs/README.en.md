# <span style="color:#E30A17">Yeni Ufuklar</span> - Media Downloader

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Modern cross-platform desktop media downloader featuring a 15-language live UI, multi-track dubbed audio, smart `.srt` subtitles, playlist picker, and automatic FFmpeg setup.

📖 **[User Guide (HOWTO)](HOWTO.en.md)** · 🌍 **[Supported Sites (1,700+)](../../supportedsites.md)** · 📋 **[Release Notes (CHANGELOG)](../../CHANGELOG.gui.md)**

## Key Features

- **4K / 2K / 1080p Video & Audio:** Downloads MP4 (H.264 compatible), MKV, WEBM, and MP3/M4A/OPUS/WAV/FLAC audio.
- **Multi-Audio Dubbing:** Merges multiple dubbed audio languages into a single video with labeled tracks.
- **Smart Subtitles (.srt):** Downloads manual & auto subtitles as `.srt`, embeds soft-sub tracks, and offers free Google Translate `.srt` fallback on YouTube HTTP 429 rate limits.
- **Playlists, Queue & History:** Visual playlist checkbox picker, pause/resume archive support, download queue, and 20-item history.
- **Power Tools:** Time-range clipping (`MM:SS`), SponsorBlock cut, cover/metadata embedding, browser cookies, and `curl_cffi` browser impersonation.
- **15-Language Live UI (with RTL):** Switch languages on the fly without restarting; full RTL text support for Arabic & Persian.
- **New in v2.1.0:** Live **+ Add to Queue** & **Batch Add (.txt)**, **JS (Deno/Node)** auto-detection & 1-click installer, **Subtitles / Cover** mode, **Split Chapters**, clickable cover thumbnail, **🌙/☀️ Dark Mode**, subfolder & filename templates, bandwidth limit, Proxy, and completion alert.

## Quick Installation

- **Windows:** Extract the ZIP and run `install_windows.bat`. If FFmpeg is missing, the installer offers automatic setup (or run `install_ffmpeg.bat`).
- **Linux:** Run `chmod +x install_linux.sh && ./install_linux.sh`. Use `install_ffmpeg.sh` for one-click FFmpeg installation.
- **From Source:** With Python 3.11+, run `python -m gui`.

## Open-Source Attribution & Licenses

This desktop application is built upon the **yt-dlp** project ([The Unlicense / Public Domain](../../LICENSE)). Out of respect for upstream maintainers, the original `yt-dlp` documentation is preserved intact in [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Core Engine:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Media Muxing & Subtitles:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Browser Impersonation:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT License
- **Desktop GUI Fork:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
