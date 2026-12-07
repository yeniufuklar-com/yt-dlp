# <span style="color:#E30A17">Yeni Ufuklar</span> - Medien-Downloader

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Moderner Desktop-Medien-Downloader mit Live-Oberfläche in 15 Sprachen, mehrsprachigen Audiospuren, intelligenten `.srt`-Untertiteln, Playlist-Auswahl und automatischer FFmpeg-Einrichtung.

📖 **[Benutzerhandbuch (HOWTO)](HOWTO.de.md)** · 🌍 **[Unterstützte Websites (1.700+)](../../supportedsites.md)** · 📋 **[Versionshinweise (CHANGELOG)](../../CHANGELOG.gui.md)**

## Hauptfunktionen

- **4K / 2K / 1080p Video & Audio:** MP4 (H.264), MKV, WEBM sowie MP3/M4A/OPUS/WAV/FLAC.
- **Mehrfach-Synchronisation:** Bettet ausgewählte Synchronspuren als eigene Audiokanäle ein.
- **Intelligente `.srt`-Untertitel:** Lädt manuelle & automatische Untertitel, bettet sie als Soft-Subs ein und bietet Google-Translate-`.srt`-Fallback bei HTTP 429.
- **Playlists & Verlauf:** Video-Auswahldialog, Pause/Fortsetzen mit Archiv, Warteschlange und Verlauf der letzten 20 Downloads.
- **Zusatzfunktionen:** Zeitbereich-Zuschnitt (`MM:SS`), SponsorBlock, Cover/Metadaten, Browser-Cookies und `curl_cffi`.
- **15-Sprachen-UI (inkl. RTL):** Sofortiger Sprachwechsel ohne Neustart.
- **Neu in v2.1.0:** **+ Zur Warteschlange** & **Stapel-URLs (.txt)**, **JS (Deno/Node)**-Erkennung, **Untertitel / Cover**-Modus, **Nach Kapiteln teilen**, Vorschaubild, **🌙/☀️ Dunkles Design**, Unterordner-/Dateinamenschema, Tempolimit, Proxy & Abschlussmeldung.

## Schnellinstallation

- **Windows:** Archiv entpacken und `install_windows.bat` starten; fehlendes FFmpeg wird über `install_ffmpeg.bat` eingerichtet.
- **Linux:** `chmod +x install_linux.sh && ./install_linux.sh` ausführen; `install_ffmpeg.sh` installiert FFmpeg automatisch.
- **Aus Quellcode:** Mit Python 3.11+ `python -m gui` starten.

## Open-Source-Hinweise & Lizenzen

Diese Anwendung basiert auf **yt-dlp** ([The Unlicense / Gemeinfreiheit](../../LICENSE)). Die Originaldokumentation von `yt-dlp` bleibt in [`README.yt-dlp.md`](../../README.yt-dlp.md) erhalten.

- **Kern-Engine:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Medienverarbeitung:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Browser-Emulation:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT-Lizenz
- **Desktop-GUI-Fork:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
