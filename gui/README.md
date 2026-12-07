# <span style="color:#E30A17">Yeni Ufuklar</span> - Medya İndirici (Masaüstü GUI v2.1.0)

🌐 **Çoklu Dil Belgeleri:** [Türkçe](docs/README.tr.md) · [English](docs/README.en.md) · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md) · [العربية](docs/README.ar.md) · [Русский](docs/README.ru.md) · [فارسی](docs/README.fa.md) · [Ελληνικά](docs/README.el.md) · [Italiano](docs/README.it.md) · [Español](docs/README.es.md) · [Azərbaycan](docs/README.az.md) · [Português](docs/README.pt.md) · [中文](docs/README.zh.md) · [日本語](docs/README.ja.md) · [हिन्दी](docs/README.hi.md)

📖 **Kullanım Kılavuzları (HOWTO):** [Türkçe](docs/HOWTO.tr.md) · [English](docs/HOWTO.en.md) · [Deutsch](docs/HOWTO.de.md) · [Français](docs/HOWTO.fr.md) · [العربية](docs/HOWTO.ar.md) · [Русский](docs/HOWTO.ru.md) · [فارسی](docs/HOWTO.fa.md) · [Ελληνικά](docs/HOWTO.el.md) · [Italiano](docs/HOWTO.it.md) · [Español](docs/HOWTO.es.md) · [Azərbaycan](docs/HOWTO.az.md) · [Português](docs/HOWTO.pt.md) · [中文](docs/HOWTO.zh.md) · [日本語](docs/HOWTO.ja.md) · [हिन्दी](docs/HOWTO.hi.md)

🌍 **Desteklenen Siteler (1.700+):** [`../supportedsites.md`](../supportedsites.md)

## Yenilikler (v2.1.0)

- **Aktif Kuyruk & Toplu URL (`.txt`) Desteği:** İndirme sürerken yeni URL ekleyip **+ Kuyruğa Ekle**, **Toplu Ekle** ve **Kuyruk Yönetimi** (sırala/çıkar) pencereleri.
- **JS Runtime (`Deno/Node`) Algılama & Kurulumu:** `gui/js_runtime.py`, üst bardaki tıklanabilir **JS** rozeti ve `install_deno.bat` / `install_deno.sh` kurulum betikleri.
- **3. Mod, Bölüm Ayırma ve Görsel Önizleme:** **Altyazı / Kapak** modu, **Bölümlere ayır (Chapters)**, 160x90 tıklanabilir kapak önizlemesi ve **`🌙/☀️` Koyu Tema**.
- **Esnek Klasör, Ağ & Bildirim:** Alt klasör oluşturma seçimi, dosya adı şablonları, hız sınırı, Proxy ve indirme sonu masaüstü bildirimi.

## Çalıştırma ve Paketleme

- Kaynak koddan başlatmak için:
  ```bash
  python -m gui
  ```
- Taşınabilir ZIP sürümü oluşturmak için:
  ```bash
  python gui/package_zip.py --no-bump
  ```
- Otomatik birim testlerini çalıştırmak için:
  ```bash
  python -m unittest gui/test_gui.py -v
  ```

## Lisans ve Atıf

`yt-dlp` ([The Unlicense](../LICENSE)) çekirdeği üzerine geliştirilmiştir. Orijinal upstream dokümanı [`README.yt-dlp.md`](../README.yt-dlp.md) dosyasında korunmaktadır. FFmpeg (LGPL/GPL), Deno (MIT) ve `curl_cffi` (MIT) ayrı lisanslara tabidir.
