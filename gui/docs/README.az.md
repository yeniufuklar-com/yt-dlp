# <span style="color:#E30A17">Yeni Ufuklar</span> - Media Yükləyici

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> 15 dilli canlı interfeys, çoxkanallı dublyaj, ağıllı `.srt` altyazılar, pleylist seçicisi və avtomatik FFmpeg quraşdırılması ilə müasir masaüstü media yükləyici.

📖 **[İstifadə Təlimatı (HOWTO)](HOWTO.az.md)** · 🌍 **[Dəstəklənən Saytlar (1.700+)](../../supportedsites.md)** · 📋 **[Dəyişikliklər Jurnalı (CHANGELOG)](../../CHANGELOG.gui.md)**

## Əsas Xüsusiyyətlər

- **4K / 2K / 1080p Video və Səs:** MP4 (H.264), MKV, WEBM və MP3/M4A/OPUS/WAV/FLAC formatları.
- **Çoxlu Dublyaj:** Bir neçə səs dilini tək video faylına ayrıca kanallar kimi birləşdirir.
- **Ağıllı `.srt` Altyazı:** Manual və avto altyazıları yükləyir, videoya yerləşdirir və HTTP 429 zamanı Google Tərcümə ilə `.srt` yaradır.
- **Pleylist və Tarixçə:** Video seçici, fasilə/davam et arxivi, növbə və son 20 yükləmə tarixçəsi.
- **Əlavə Alətlər:** Zaman aralığı kəsmə (`DD:SS`), SponsorBlock, metadata/qapaq, brauzer kukiləri və `curl_cffi`.
- **15 Dilli Canlı İnterfeys:** Yenidən başlatmadan dərhal dil dəyişimi.
- **v2.1.0 Yenilikləri:** Canlı **+ Növbəyə əlavə et** və **Toplu Əlavə (.txt)**, **JS (Deno/Node)** tanıma/qurma, **Altyazı / Qapaq** rejimi, **Bölümlərə ayır**, qapaq önbaxışı, **🌙/☀️ Tünd mövzu**, fayl adı şablonu, sürət limiti, Proksi və bildiriş.

## Sürətli Quraşdırma

- **Windows:** Arxivi açın və `install_windows.bat` faylını işə salın (FFmpeg yoxdursa `install_ffmpeg.bat` təklif olunur).
- **Linux:** `chmod +x install_linux.sh && ./install_linux.sh` işlədin; FFmpeg üçün `install_ffmpeg.sh` istifadə edin.
- **Mənbədən:** Python 3.11+ ilə `python -m gui` əmrini icra edin.

## Açıq Mənbə İstinad və Lisenziyalar

Bu proqram **yt-dlp** layihəsi ([The Unlicense / İctimai Mülkiyyət](../../LICENSE)) üzərində qurulub. Orijinal `yt-dlp` sənədləri [`README.yt-dlp.md`](../../README.yt-dlp.md) faylında qorunub.

- **Əsas Mühərrik:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Media Emalı:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Brauzer Təqlidi:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT Lisenziyası
- **GUI Forku:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
