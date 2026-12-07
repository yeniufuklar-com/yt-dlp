# Yeni Ufuklar - Medien-Downloader · Kurzanleitung

🌐 [Türkçe](HOWTO.tr.md) · [English](HOWTO.en.md) · [Deutsch](HOWTO.de.md) · [Français](HOWTO.fr.md) · [العربية](HOWTO.ar.md) · [Русский](HOWTO.ru.md) · [فارسی](HOWTO.fa.md) · [Ελληνικά](HOWTO.el.md) · [Italiano](HOWTO.it.md) · [Español](HOWTO.es.md) · [Azərbaycan](HOWTO.az.md) · [Português](HOWTO.pt.md) · [中文](HOWTO.zh.md) · [日本語](HOWTO.ja.md) · [हिन्दी](HOWTO.hi.md)

🌍 **[Unterstützte Websites (1.700+)](../../supportedsites.md)**

## 1. Schnellstart

- Fügen Sie einen Video-, Audio- oder Playlist-Link von YouTube oder [1.700+ unterstützten Websites](../../supportedsites.md) in **Medien-URL** ein (oder klicken Sie auf **Einfügen**).
- Mit **Info abrufen** werden Auflösungen, Audiospuren und Untertitel geladen.
- Wählen Sie einen Zielordner und klicken Sie auf **Download starten**.

## 2. Qualität, Format & Ordner

- **Video-Modus:** **MP4 (H.264 · Empfohlen)** für Schnittprogramme und TV, **MKV** für verlustfreies Muxing.
- **Audio-Modus:** Extrahiert MP3, M4A, OPUS, WAV oder FLAC.
- Jeder Download wird automatisch in einem eigenen Unterordner gespeichert.

## 3. Mehrfach-Audio & Untertitel

- Über **Audiosprache → Mehrfachauswahl ▾** lassen sich mehrere Synchronspuren einbetten.
- Über **Untertitel → Mehrfachauswahl ▾** durchsuchen und wählen Sie Untertitel; bei HTTP-429-Blockade wird eine Google-Übersetzung ins `.srt`-Format angeboten.

## 4. Playlists, Ausschnitte & SponsorBlock

- Unter **Erweiterte Optionen** können Sie einzelne Playlist-Videos markieren, Zeitabschnitte (`01:30`–`03:00`) schneiden und **SponsorBlock** aktivieren.

## 5. FFmpeg & Cookies

- Klicken Sie oben rechts auf das **FFmpeg**-Badge. Bei Bedarf starten Sie `install_ffmpeg.bat` bzw. `install_ffmpeg.sh`.
- Für altersbeschränkte Videos wählen Sie Ihren Browser unter **Cookies**.

## 6. Sprache & Updates

- Wechseln Sie über **🌐** oben rechts jederzeit zwischen allen 15 Sprachen.
- Über **Auf Updates prüfen** aktualisieren Sie direkt aus `yeniufuklar-com/yt-dlp`.

## v2.1.0

- **Neu in v2.1.0:** **+ Zur Warteschlange** & **Stapel-URLs (.txt)**, **JS (Deno/Node)**-Erkennung, **Untertitel / Cover**-Modus, **Nach Kapiteln teilen**, Vorschaubild, **🌙/☀️ Dunkles Design**, Unterordner-/Dateinamenschema, Tempolimit, Proxy & Abschlussmeldung.
