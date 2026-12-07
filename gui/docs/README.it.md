# <span style="color:#E30A17">Yeni Ufuklar</span> - Downloader Media

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Downloader desktop multipiattaforma con interfaccia live in 15 lingue, tracce audio doppiate multiple, sottotitoli `.srt` intelligenti, selettore playlist e installazione automatica di FFmpeg.

📖 **[Guida Utente (HOWTO)](HOWTO.it.md)** · 🌍 **[Siti Supportati (1.700+)](../../supportedsites.md)** · 📋 **[Note di Rilascio (CHANGELOG)](../../CHANGELOG.gui.md)**

## Funzionalità principali

- **Video 4K / 2K / 1080p e Audio:** Formati MP4 (H.264), MKV, WEBM e MP3/M4A/OPUS/WAV/FLAC.
- **Doppiaggio multi-audio:** Incorpora più lingue audio in un singolo video.
- **Sottotitoli `.srt` intelligenti:** Scarica sottotitoli manuali/auto, li incorpora come soft-sub e offre traduzione Google in `.srt` su errore HTTP 429.
- **Playlist, Coda e Cronologia:** Selezione video con caselle, pausa/riprendi con archivio e ultimi 20 download.
- **Strumenti avanzati:** Ritaglio intervallo (`MM:SS`), SponsorBlock, copertina/metadati, cookie del browser e `curl_cffi`.
- **Interfaccia in 15 lingue:** Cambio immediato senza riavvio.
- **Novità in v2.1.0:** **+ Aggiungi in coda** e **Aggiungi elenco (.txt)**, rilevamento/installazione **JS (Deno/Node)**, modalità **Sottotitoli / Cover**, **Dividi per capitoli**, anteprima copertina, **🌙/☀️ Tema scuro**, modelli nome, limite velocità, Proxy e notifica.

## Installazione rapida

- **Windows:** Estrai lo ZIP ed esegui `install_windows.bat` (configura anche FFmpeg con `install_ffmpeg.bat`).
- **Linux:** Esegui `chmod +x install_linux.sh && ./install_linux.sh` e usa `install_ffmpeg.sh` per FFmpeg.
- **Da sorgente:** Con Python 3.11+ esegui `python -m gui`.

## Attribuzione Open-Source e Licenze

Questa app è costruita su **yt-dlp** ([The Unlicense / Pubblico Dominio](../../LICENSE)). La documentazione originale di `yt-dlp` è preservata in [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Motore:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Elaborazione media:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Emulazione browser:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — Licenza MIT
- **Fork GUI:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
