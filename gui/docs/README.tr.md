# <span style="color:#E30A17">Yeni Ufuklar</span> - Medya İndirici

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Çoklu dil arayüzlü, çok kanallı dublaj, akıllı `.srt` altyazı, oynatma listesi seçici ve otomatik FFmpeg kurulumuna sahip modern masaüstü medya indirici.

📖 **[Kullanım Kılavuzu (HOWTO)](HOWTO.tr.md)** · 🌍 **[Desteklenen Siteler (1.700+)](../../supportedsites.md)** · 📋 **[Değişiklik Günlüğü (CHANGELOG)](../../CHANGELOG.gui.md)**

## Öne Çıkan Özellikler

- **4K / 2K / 1080p Video ve Ses İndirme:** MP4 (H.264 uyumlu), MKV, WEBM ve MP3/M4A/OPUS/WAV/FLAC formatları.
- **Çoklu Dublaj (Multi-Audio):** Videodaki birden fazla dublaj dilini aynı dosyaya ayrı ses kanalları olarak gömer.
- **Akıllı Altyazı Sistemi (.srt):** Manuel ve otomatik altyazıları `.srt` olarak indirir, videoya gömer (soft-sub); YouTube HTTP 429 engeli durumunda ücretsiz Google Çeviri ile yedek `.srt` üretir.
- **Oynatma Listesi ve Kuyruk Yönetimi:** Video seçici pop-up, akıllı duraklat/devam et arşivi, kuyruk ve son 20 indirme geçmişi.
- **Ek Seçenekler:** Zaman aralığı kesme (`DD:SS`), SponsorBlock reklam kesme, kapak/metadata gömme, tarayıcı çerezi seçimi ve `curl_cffi` tarayıcı taklidi.
- **15 Dilli Canlı Arayüz (RTL Destekli):** Sağ üst menüden yeniden başlatma gerektirmeden anında dil değişimi.
- **v2.1.0 Yenilikleri:** Aktif indirme sırasında **+ Kuyruğa Ekle** & **Toplu Ekle (.txt)**, **JS (Deno/Node)** otomatik algılama/tek tıkla kurulum, **Altyazı / Kapak** modu, **Bölümlere Ayır (Chapters)**, 160x90 kapak önizlemesi, **🌙/☀️ Koyu Tema**, esnek dosya adı/alt klasör, hız sınırı, Proxy ve tamamlanma bildirimi.

## Hızlı Kurulum

- **Windows:** Paketi açıp `install_windows.bat` dosyasını çalıştırın. FFmpeg yoksa kurulum sırasında otomatik kurulum sunulur (veya `install_ffmpeg.bat` çalıştırılabilir).
- **Linux:** `chmod +x install_linux.sh && ./install_linux.sh` komutunu çalıştırın. FFmpeg için `install_ffmpeg.sh` betiğini kullanabilirsiniz.
- **Kaynak Koddan Çalıştırma:** Python 3.11+ ortamında `python -m gui` komutunu çalıştırın.

## Açık Kaynak Atıf, Nezaket ve Lisanslar

Bu uygulama, güçlü açık kaynak **yt-dlp** projesi ([The Unlicense / Kamu Malı](../../LICENSE)) üzerine geliştirilmiştir. Orijinal upstream projenin tüm belgeleri saygı ve şeffaflık gereği [`README.yt-dlp.md`](../../README.yt-dlp.md) dosyasında korunmaktadır.

- **Çekirdek Motor:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Medya İşleme / Birleştirme:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Tarayıcı Taklidi:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT Lisansı
- **Masaüstü Arayüzü (Yeni Ufuklar Forku):** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
