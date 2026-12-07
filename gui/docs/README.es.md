# <span style="color:#E30A17">Yeni Ufuklar</span> - Descargador de Medios

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Descargador de escritorio multiplataforma con interfaz en vivo en 15 idiomas, múltiples pistas de doblaje, subtítulos `.srt` inteligentes, selector de listas e instalación automática de FFmpeg.

📖 **[Guía de Uso (HOWTO)](HOWTO.es.md)** · 🌍 **[Sitios Compatibles (1.700+)](../../supportedsites.md)** · 📋 **[Notas de la Versión (CHANGELOG)](../../CHANGELOG.gui.md)**

## Características principales

- **Vídeo 4K / 2K / 1080p y Audio:** MP4 (H.264), MKV, WEBM y audio MP3/M4A/OPUS/WAV/FLAC.
- **Doblaje multi-audio:** Combina varios idiomas de audio en un solo archivo de vídeo.
- **Subtítulos `.srt` inteligentes:** Descarga subtítulos manuales/automáticos, los incrusta como soft-sub y ofrece traducción automática con Google ante HTTP 429.
- **Listas, Cola e Historial:** Selector visual de vídeos, pausa/reanudación con archivo e historial de 20 descargas.
- **Opciones avanzadas:** Recorte temporal (`MM:SS`), SponsorBlock, portada/metadatos, cookies del navegador y `curl_cffi`.
- **Interfaz en 15 idiomas (con RTL):** Cambio instantáneo sin reiniciar.
- **Novedades v2.1.0:** **+ Añadir a cola** y **Por lotes (.txt)**, detección/instalación **JS (Deno/Node)**, modo **Subtítulos / Portada**, **Dividir por capítulos**, miniatura, **🌙/☀️ Tema oscuro**, plantillas de nombre, límite de velocidad, Proxy y notificación.

## Instalación rápida

- **Windows:** Extrae el ZIP y ejecuta `install_windows.bat` (incluye instalación asistida de FFmpeg mediante `install_ffmpeg.bat`).
- **Linux:** Ejecuta `chmod +x install_linux.sh && ./install_linux.sh` y usa `install_ffmpeg.sh` para FFmpeg.
- **Desde código fuente:** Con Python 3.11+ ejecuta `python -m gui`.

## Atribución Open-Source y Licencias

Esta aplicación está construida sobre **yt-dlp** ([The Unlicense / Dominio Público](../../LICENSE)). La documentación original de `yt-dlp` se conserva íntegra en [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Motor principal:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Procesado multimedia:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Suplantación de navegador:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — Licencia MIT
- **Fork GUI:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
