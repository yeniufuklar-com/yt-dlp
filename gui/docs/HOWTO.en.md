# Yeni Ufuklar - Media Downloader · User Guide

🌐 [Türkçe](HOWTO.tr.md) · [English](HOWTO.en.md) · [Deutsch](HOWTO.de.md) · [Français](HOWTO.fr.md) · [العربية](HOWTO.ar.md) · [Русский](HOWTO.ru.md) · [فارسی](HOWTO.fa.md) · [Ελληνικά](HOWTO.el.md) · [Italiano](HOWTO.it.md) · [Español](HOWTO.es.md) · [Azərbaycan](HOWTO.az.md) · [Português](HOWTO.pt.md) · [中文](HOWTO.zh.md) · [日本語](HOWTO.ja.md) · [हिन्दी](HOWTO.hi.md)

🌍 **[Supported Sites (1,700+)](../../supportedsites.md)**

## 1. Quick Start

- Paste a video, audio, or playlist URL from YouTube or [1,700+ supported sites](../../supportedsites.md) into **Media URL** (or click **Paste**).
- Click **Fetch Info** (or wait for auto-fetch) to inspect resolution, audio dubs, and subtitles.
- Pick your target **Folder** and click **Start Download**.

## 2. Quality, Format & Subfolders

- **Video Mode:** Use **MP4 (H.264 · Recommended)** for broad editing/TV compatibility, or **MKV** for lossless multi-track muxing.
- **Audio Mode:** Extracts best audio to MP3, M4A, OPUS, WAV, or FLAC.
- Each video or playlist is saved into its own titled subfolder inside your selected output directory.

## 3. Multi-Audio Dubs & Smart Subtitles

- Use **Audio Language → Multi-Language ▾** to embed specific dubs as selectable tracks in one file.
- Use **Subtitles → Multi-Language ▾** to search and select multiple manual or auto subtitles.
- Enable **Embed in video** to soft-mux subtitles while keeping external `.srt` files. If YouTube blocks a subtitle (HTTP 429), the app offers automatic Google Translate `.srt` generation after download.

## 4. Playlists, Time Clips & SponsorBlock

- Open **Advanced Options** to toggle **Download playlist**, select individual videos via **Pick Videos ▾**, or type ranges like `1-5,8`.
- **Time Range (Clip):** Download only a segment (`01:30` to `03:00`).
- **SponsorBlock:** Automatically removes sponsored segments (requires FFmpeg).

## 5. FFmpeg & Browser Cookies

- Click the top-right **FFmpeg** badge to inspect status. Run `install_ffmpeg.bat` (Windows) or `install_ffmpeg.sh` (Linux) if missing.
- For age-restricted or member-only videos, select your browser under **Cookies**.

## 6. Interface Language & Updates

- Use the top-right **🌐 Language** dropdown to switch between 15 languages live.
- Click **Check Updates** anytime to pull the latest improvements from `yeniufuklar-com/yt-dlp`.
