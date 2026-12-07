# <span style="color:#E30A17">Yeni Ufuklar</span> - Medya İndirici (v2.1.0)

🌐 **Read in your language / Kendi dilinizde okuyun:**
[Türkçe](gui/docs/README.tr.md) · [English](gui/docs/README.en.md) · [Deutsch](gui/docs/README.de.md) · [Français](gui/docs/README.fr.md) · [العربية](gui/docs/README.ar.md) · [Русский](gui/docs/README.ru.md) · [فارسی](gui/docs/README.fa.md) · [Ελληνικά](gui/docs/README.el.md) · [Italiano](gui/docs/README.it.md) · [Español](gui/docs/README.es.md) · [Azərbaycan](gui/docs/README.az.md) · [Português](gui/docs/README.pt.md) · [中文](gui/docs/README.zh.md) · [日本語](gui/docs/README.ja.md) · [हिन्दी](gui/docs/README.hi.md)

📖 **User Guide / Kullanım Kılavuzu (HOWTO):**
[Türkçe](gui/docs/HOWTO.tr.md) · [English](gui/docs/HOWTO.en.md) · [Deutsch](gui/docs/HOWTO.de.md) · [Français](gui/docs/HOWTO.fr.md) · [العربية](gui/docs/HOWTO.ar.md) · [Русский](gui/docs/HOWTO.ru.md) · [فارسی](gui/docs/HOWTO.fa.md) · [Ελληνικά](gui/docs/HOWTO.el.md) · [Italiano](gui/docs/HOWTO.it.md) · [Español](gui/docs/HOWTO.es.md) · [Azərbaycan](gui/docs/HOWTO.az.md) · [Português](gui/docs/HOWTO.pt.md) · [中文](gui/docs/HOWTO.zh.md) · [日本語](gui/docs/HOWTO.ja.md) · [हिन्दी](gui/docs/HOWTO.hi.md)

🌍 **Supported Sites / Desteklenen Siteler:** [**1.700+ Desteklenen Site Listesi (`supportedsites.md`)**](supportedsites.md) *(YouTube, Vimeo, Dailymotion, Twitch, Instagram, TikTok, SoundCloud ve daha fazlası)*

---

**Yeni Ufuklar - Medya İndirici**, güçlü **yt-dlp** motoru üzerine inşa edilmiş; yalnızca YouTube değil [**1.700+ web sitesini**](supportedsites.md) destekleyen, **15 dilli canlı arayüze**, **Koyu/Açık temaya**, aktif indirme sırasında canlı kuyruk & toplu URL yönetimine, **JS (Deno/Node)** ve **FFmpeg** otomatik kurulumuna sahip çapraz platform (Windows & Linux) açık kaynak masaüstü uygulamasıdır.

## Öne Çıkan Özellikler / Key Features

- **1.700+ Site & JS Runtime (Deno/Node):** Tüm desteklenen siteler için [`supportedsites.md`](supportedsites.md); YouTube EJS doğrulaması için sistemdeki `deno`/`node`/`bun`/`quickjs` otomatik algılanır veya üst bardaki **`JS`** rozetinden tek tıkla taşınabilir Deno kurulur.
- **Aktif Kuyruk & Toplu URL (`.txt`) İndirme:** İndirme sürerken yeni URL yapıştırıp **`+ Kuyruğa Ekle`** diyebilir, **`Toplu Ekle`** ile satır satır liste/`.txt` ekleyebilir ve **`Kuyruk`** penceresinden sıralamayı düzenleyebilirsiniz.
- **3 İndirme Modu & Görsel Kapak Önizlemesi:** Video (4K/MP4/MKV), Sadece Ses (MP3/M4A/OPUS/WAV/FLAC) ve **Altyazı / Kapak** modu; 160x90 tıklanabilir kapak resmi önizlemesi.
- **Çoklu Dublaj & Akıllı `.srt` Altyazı:** Birden fazla dublaj ses kanalını tek dosyaya gömer; altyazıları `.srt` olarak indirir/gömer ve HTTP 429 engellerinde ücretsiz Google Çeviri `.srt` yedeği sunar.
- **Bölümlere Ayırma, Dosya Adı Şablonları & Koyu Tema:** **Bölümlere ayır (Chapters)**, **Alt klasör oluştur** aç/kapat, dosya adı şablonu (`Başlık`, `Kanal - Başlık`, `Tarih - Başlık`), hız sınırı, Proxy, tamamlanma bildirimi ve **`🌙/☀️`** Koyu Tema.
- **15 Dilli Canlı Arayüz (RTL Destekli):** `tr, en, de, fr, ar, ru, fa, el, it, es, az, pt, zh, ja, hi` dilleri arasında anında geçiş; Arapça/Farsça sağdan sola hizalama.

## Hızlı Kurulum / Quick Setup

### Windows
1. Release ZIP paketini bir klasöre çıkarın ve `install_windows.bat` dosyasına çift tıklayın.
2. Kurulum sırasında eksikse **FFmpeg** (`install_ffmpeg.bat`) ve **Deno** (`install_deno.bat`) otomatik kurulumu sunulur.
3. Masaüstüne ve Başlat Menüsüne **Yeni Ufuklar - Medya İndirici** kısayolu oluşturulur.

### Linux
```bash
chmod +x install_linux.sh
./install_linux.sh
```
- Eksikse FFmpeg (`./install_ffmpeg.sh`) ve Deno (`./install_deno.sh`) kurulumları sunulur.

### Kaynak Koddan / From Source (Python 3.11+)
```bash
python -m gui
```

## Açık Kaynak Atıf, Nezaket ve Lisanslar / Attribution & Licenses

Bu depo, açık kaynak ekosisteminin emeğine saygı ve şeffaflık ilkeleri doğrultusunda tüm üst bileşenlerin lisanslarını ve kaynaklarını açıkça belirtir:

| Bileşen / Component | Rolü / Role | Lisans / License | Kaynak / Upstream |
| :--- | :--- | :--- | :--- |
| **yt-dlp** | Çekirdek medya indirme motoru | **The Unlicense** (Kamu Malı) | [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) · [`README.yt-dlp.md`](README.yt-dlp.md) · [`LICENSE`](LICENSE) |
| **FFmpeg** | Video/ses birleştirme, MKV, altyazı, bölümleme | **LGPL v2.1+ / GPL v2+** | [ffmpeg.org](https://ffmpeg.org/) |
| **Deno** *(İsteğe bağlı)* | YouTube EJS JavaScript çalışma zamanı | **MIT License** | [denoland/deno](https://github.com/denoland/deno) |
| **curl_cffi** | Tarayıcı TLS parmak izi taklidi | **MIT License** | [lexiforest/curl_cffi](https://github.com/lexiforest/curl_cffi) |
| **Yeni Ufuklar GUI** | 15 dilli masaüstü arayüzü ve kurulum araçları | **The Unlicense** | [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp) · [`CHANGELOG.gui.md`](CHANGELOG.gui.md) |

> **Önemli Not:** Orijinal `yt-dlp` çekirdek komut satırı aracının tam belgelendirmesi hiçbir değişiklik yapılmadan [`README.yt-dlp.md`](README.yt-dlp.md) dosyasında korunmuştur. `yt-dlp` geliştiricilerine ve açık kaynak topluluğuna teşekkür ederiz.
