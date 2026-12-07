# <span style="color:#E30A17">Yeni Ufuklar</span> - Medya İndirici (v2.0.1)

🌐 **Read in your language / Kendi dilinizde okuyun:**
[Türkçe](gui/docs/README.tr.md) · [English](gui/docs/README.en.md) · [Deutsch](gui/docs/README.de.md) · [Français](gui/docs/README.fr.md) · [العربية](gui/docs/README.ar.md) · [Русский](gui/docs/README.ru.md) · [فارسی](gui/docs/README.fa.md) · [Ελληνικά](gui/docs/README.el.md) · [Italiano](gui/docs/README.it.md) · [Español](gui/docs/README.es.md) · [Azərbaycan](gui/docs/README.az.md) · [Português](gui/docs/README.pt.md) · [中文](gui/docs/README.zh.md) · [日本語](gui/docs/README.ja.md) · [हिन्दी](gui/docs/README.hi.md)

📖 **User Guide / Kullanım Kılavuzu (HOWTO):**
[Türkçe](gui/docs/HOWTO.tr.md) · [English](gui/docs/HOWTO.en.md) · [Deutsch](gui/docs/HOWTO.de.md) · [Français](gui/docs/HOWTO.fr.md) · [العربية](gui/docs/HOWTO.ar.md) · [Русский](gui/docs/HOWTO.ru.md) · [فارسی](gui/docs/HOWTO.fa.md) · [Ελληνικά](gui/docs/HOWTO.el.md) · [Italiano](gui/docs/HOWTO.it.md) · [Español](gui/docs/HOWTO.es.md) · [Azərbaycan](gui/docs/HOWTO.az.md) · [Português](gui/docs/HOWTO.pt.md) · [中文](gui/docs/HOWTO.zh.md) · [日本語](gui/docs/HOWTO.ja.md) · [हिन्दी](gui/docs/HOWTO.hi.md)

🌍 **Supported Sites / Desteklenen Siteler:** [**1.700+ Desteklenen Site Listesi (`supportedsites.md`)**](supportedsites.md) *(YouTube, Vimeo, Dailymotion, Twitch, Instagram, TikTok, SoundCloud ve daha fazlası)*

---

**Yeni Ufuklar - Medya İndirici**, güçlü **yt-dlp** motoru üzerine inşa edilmiş; yalnızca YouTube değil [**1.700+ web sitesini**](supportedsites.md) destekleyen, **15 dilli canlı arayüze**, çok kanallı dublaj desteğine, akıllı `.srt` altyazı & yedek çeviri sistemine, görsel oynatma listesi seçicisine ve otomatik **FFmpeg** kurulumuna sahip çapraz platform (Windows & Linux) açık kaynak masaüstü uygulamasıdır.

## Öne Çıkan Özellikler / Key Features

- **1.700+ Site Desteği:** YouTube dahil desteklenen tüm sitelerin güncel tam listesi için [`supportedsites.md`](supportedsites.md) dosyasına göz atın.
- **15 Dilli Canlı Arayüz (RTL Destekli):** `tr, en, de, fr, ar, ru, fa, el, it, es, az, pt, zh, ja, hi` dilleri arasında yeniden başlatmadan anında geçiş; Arapça (`ar`) ve Farsça (`fa`) için sağdan sola (RTL) metin hizalama.
- **4K / 2K / 1080p Video ve Ses:** MP4 (H.264 uyumlu), MKV (kayıpsız çok kanallı kapsayıcı), WEBM ve MP3/M4A/OPUS/WAV/FLAC ses çıktıları.
- **Çoklu Dublaj (Multi-Audio):** Videodaki seçili dublaj dillerini ayrı etiketli ses kanalları olarak tek dosyaya gömer.
- **Akıllı Altyazı Sistemi (`.srt`) & Google Çeviri Yedeği:** Manuel ve otomatik altyazıları `.srt` olarak indirir, oynatıcıdan açılıp kapatılabilir soft-sub kanal olarak gömer; HTTP 429 hız sınırı durumunda indirilen kaynak altyazıdan otomatik çeviri `.srt` üretir.
- **Oynatma Listesi, Duraklat / Devam Et & Kuyruk:** Video seçici pop-up, yarım kalan listeleri kaldığı yerden sürdürme ve son 20 indirme geçmişi.
- **Tarayıcı Taklidi & Ek Araçlar:** Dahili `curl_cffi` desteği, zaman aralığı kesme (`DD:SS`), SponsorBlock, kapak/metadata gömme ve tarayıcı çerez seçimi.
- **Otomatik FFmpeg Kurulumu:** `install_windows.bat` / `install_linux.sh` içinde FFmpeg yoksa tek tuşla `install_ffmpeg.bat` (`winget` / `gyan.dev`) veya `install_ffmpeg.sh` (`apt`/`dnf`/`pacman`/`zypper`/`brew`) ile kurulum.

## Hızlı Kurulum / Quick Setup

### Windows
1. Release ZIP paketini bir klasöre çıkarın ve `install_windows.bat` dosyasına çift tıklayın.
2. Kurulum sırasında FFmpeg bulunmazsa otomatik kurulum sunulur (veya daha sonra `install_ffmpeg.bat` dosyasını çalıştırabilirsiniz).
3. Masaüstüne ve Başlat Menüsüne **Yeni Ufuklar - Medya İndirici** kısayolu oluşturulur.

### Linux
```bash
chmod +x install_linux.sh
./install_linux.sh
```
- FFmpeg kurulu değilse otomatik kurulum sorulur; istediğiniz zaman `./install_ffmpeg.sh` betiğini çalıştırabilirsiniz.

### Kaynak Koddan / From Source (Python 3.11+)
```bash
python -m gui
```

## Açık Kaynak Atıf, Nezaket ve Lisanslar / Attribution & Licenses

Bu depo, açık kaynak ekosisteminin emeğine saygı ve şeffaflık ilkeleri doğrultusunda tüm üst bileşenlerin lisanslarını ve kaynaklarını açıkça belirtir:

| Bileşen / Component | Rolü / Role | Lisans / License | Kaynak / Upstream |
| :--- | :--- | :--- | :--- |
| **yt-dlp** | Çekirdek medya indirme motoru | **The Unlicense** (Kamu Malı) | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) · [`README.yt-dlp.md`](README.yt-dlp.md) · [`LICENSE`](LICENSE) |
| **FFmpeg** | Video/ses birleştirme, MKV, altyazı, kesit | **LGPL v2.1+ / GPL v2+** | [ffmpeg.org](https://ffmpeg.org/) |
| **curl_cffi** | Tarayıcı TLS parmak izi taklidi | **MIT License** | [lexiforest/curl_cffi](https://github.com/lexiforest/curl_cffi) |
| **Yeni Ufuklar GUI** | 15 dilli masaüstü arayüzü ve kurulum araçları | **The Unlicense** | [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp) · [`CHANGELOG.gui.md`](CHANGELOG.gui.md) |

> **Önemli Not:** Orijinal `yt-dlp` çekirdek komut satırı aracının tam belgelendirmesi hiçbir değişiklik yapılmadan [`README.yt-dlp.md`](README.yt-dlp.md) dosyasında korunmuştur. `yt-dlp` geliştiricilerine ve açık kaynak topluluğuna teşekkür ederiz.
