# <span style="color:#E30A17">Yeni Ufuklar</span> - Téléchargeur Média

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Téléchargeur multimédia multiplateforme avec interface en direct en 15 langues, pistes audio doublées multiples, sous-titres `.srt` intelligents, sélecteur de playlist et installation automatique de FFmpeg.

📖 **[Guide d'utilisation (HOWTO)](HOWTO.fr.md)** · 🌍 **[Sites pris en charge (1 700+)](../../supportedsites.md)** · 📋 **[Notes de version (CHANGELOG)](../../CHANGELOG.gui.md)**

## Fonctionnalités principales

- **Vidéo & Audio 4K / 2K / 1080p :** MP4 (H.264), MKV, WEBM ainsi que MP3/M4A/OPUS/WAV/FLAC.
- **Doublage multi-audio :** Intègre plusieurs pistes audio sélectionnées dans un seul fichier.
- **Sous-titres `.srt` intelligents :** Télécharge les sous-titres manuels/auto, les intègre en soft-sub et propose une traduction Google en `.srt` en cas de limite HTTP 429.
- **Playlists & Historique :** Sélecteur visuel, pause/reprise avec archive, file d'attente et historique des 20 derniers téléchargements.
- **Outils avancés :** Découpe temporelle (`MM:SS`), SponsorBlock, métadonnées/pochette, cookies navigateur et `curl_cffi`.
- **Interface 15 langues (avec RTL) :** Changement de langue instantané sans redémarrage.
- **Nouveau en v2.1.0 :** **+ File d'attente** & **Ajout par lot (.txt)**, détection/installation **JS (Deno/Node)**, mode **Sous-titres / Image**, **Découper par chapitres**, miniature, **🌙/☀️ Thème sombre**, modèles de nom, limite débit, Proxy et notification.

## Installation rapide

- **Windows :** Extrayez l'archive et lancez `install_windows.bat` (installe aussi FFmpeg via `install_ffmpeg.bat`).
- **Linux :** Exécutez `chmod +x install_linux.sh && ./install_linux.sh` (`install_ffmpeg.sh` configure FFmpeg).
- **Depuis les sources :** Avec Python 3.11+, exécutez `python -m gui`.

## Attribution Open-Source et Licences

Cette application est basée sur **yt-dlp** ([The Unlicense / Domaine public](../../LICENSE)). La documentation originale de `yt-dlp` est conservée dans [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Moteur principal :** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Traitement média :** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Usurpation navigateur :** [curl_cffi](https://github.com/lexiforest/curl_cffi) — Licence MIT
- **Fork GUI :** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
