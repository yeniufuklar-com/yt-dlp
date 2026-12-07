# <span style="color:#E30A17">Yeni Ufuklar</span> - Загрузчик медиа

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Современный кроссплатформенный загрузчик с интерфейсом на 15 языках, многодорожечным дубляжом, умными субтитрами `.srt`, выбором видео из плейлистов и автоустановкой FFmpeg.

📖 **[Руководство пользователя (HOWTO)](HOWTO.ru.md)** · 🌍 **[Поддерживаемые сайты (1700+)](../../supportedsites.md)** · 📋 **[История изменений (CHANGELOG)](../../CHANGELOG.gui.md)**

## Основные возможности

- **Видео 4K / 2K / 1080p и аудио:** Форматы MP4 (H.264), MKV, WEBM и аудио MP3/M4A/OPUS/WAV/FLAC.
- **Многоязычный дубляж:** Встраивает несколько выбранных аудиодорожек в один видеофайл.
- **Умные субтитры (.srt):** Скачивает ручные и авто-субтитры, вшивает их в видео и предлагает перевод через Google в `.srt` при ошибке HTTP 429.
- **Плейлисты, очередь и история:** Выбор роликов флажками, пауза/возобновление и журнал последних 20 загрузок.
- **Дополнительно:** Обрезка фрагмента (`MM:SS`), SponsorBlock, метаданные/обложка, cookies браузера и `curl_cffi`.
- **Интерфейс на 15 языках:** Мгновенное переключение без перезапуска программы.
- **Новое в v2.1.0:** **+ В очередь** и **Списком (.txt)**, автопоиск/установка **JS (Deno/Node)**, режим **Субтитры / Обложка**, **Разбивка по главам**, миниатюра, **🌙/☀️ Тёмная тема**, шаблоны имён, лимит скорости, Прокси и уведомления.

## Быстрая установка

- **Windows:** Распакуйте архив и запустите `install_windows.bat` (при отсутствии FFmpeg предложит `install_ffmpeg.bat`).
- **Linux:** Выполните `chmod +x install_linux.sh && ./install_linux.sh`; для FFmpeg используйте `install_ffmpeg.sh`.
- **Из исходников:** При Python 3.11+ выполните `python -m gui`.

## Благодарность и лицензии Open Source

Программа создана на базе проекта **yt-dlp** ([The Unlicense / Общественное достояние](../../LICENSE)). Оригинальная документация `yt-dlp` бережно сохранена в файле [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Движок загрузки:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Обработка медиа:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Эмуляция браузера:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — лицензия MIT
- **Форк GUI (Yeni Ufuklar):** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
