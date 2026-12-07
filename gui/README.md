# <span style="color:#E30A17">Yeni Ufuklar</span> - YouTube İndirici (Masaüstü GUI v2.0.0)

🌐 **Çoklu Dil Belgeleri:** [Türkçe](docs/README.tr.md) · [English](docs/README.en.md) · [Deutsch](docs/README.de.md) · [Français](docs/README.fr.md) · [العربية](docs/README.ar.md) · [Русский](docs/README.ru.md) · [فارسی](docs/README.fa.md) · [Ελληνικά](docs/README.el.md) · [Italiano](docs/README.it.md) · [Español](docs/README.es.md) · [Azərbaycan](docs/README.az.md) · [Português](docs/README.pt.md) · [中文](docs/README.zh.md) · [日本語](docs/README.ja.md) · [हिन्दी](docs/README.hi.md)

📖 **Kullanım Kılavuzları (HOWTO):** [Türkçe](docs/HOWTO.tr.md) · [English](docs/HOWTO.en.md) · [Deutsch](docs/HOWTO.de.md) · [Français](docs/HOWTO.fr.md) · [العربية](docs/HOWTO.ar.md) · [Русский](docs/HOWTO.ru.md) · [فارسی](docs/HOWTO.fa.md) · [Ελληνικά](docs/HOWTO.el.md) · [Italiano](docs/HOWTO.it.md) · [Español](docs/HOWTO.es.md) · [Azərbaycan](docs/HOWTO.az.md) · [Português](docs/HOWTO.pt.md) · [中文](docs/HOWTO.zh.md) · [日本語](docs/HOWTO.ja.md) · [हिन्दी](docs/HOWTO.hi.md)

## Yenilikler (v2.0.0)

- **Yeni Ufuklar Markası ve Başlık Tasarımı:** Türk bayrağı kırmızısı (`#E30A17`) vurgulu **"Yeni Ufuklar"** başlığı ve seçili dile göre güncellenen alt başlık.
- **15 Dilde Canlı Arayüz:** Türkçe, İngilizce, Almanca, Fransızca, Arapça (`RTL`), Rusça, Farsça (`RTL`), Yunanca, İtalyanca, İspanyolca, Azerbaycanca, Portekizce, Çince (Basitleştirilmiş), Japonca ve Hintçe.
- **Uygulama İçi Rehberler:** Sağ üst köşedeki **`?`** (Kullanım Kılavuzu) ve **`i`** (Hakkında ve Lisanslar) düğmeleri.
- **Otomatik FFmpeg Kurulumu:** `gui/installer/install_ffmpeg.bat` ve `gui/installer/install_ffmpeg.sh` betikleri hem tek başına çalışır hem de Windows/Linux kurulumlarına entegredir.

## Çalıştırma ve Paketleme

- Kaynak koddan başlatmak için:
  ```bash
  python -m gui
  ```
- Taşınabilir ZIP sürümü oluşturmak için (mevcut sürüm numarasını koruyarak):
  ```bash
  python gui/package_zip.py --no-bump
  ```
- Otomatik birim testlerini çalıştırmak için:
  ```bash
  python -m unittest gui/test_gui.py -v
  ```

## Lisans ve Atıf

`yt-dlp` ([The Unlicense](../LICENSE)) çekirdeği üzerine geliştirilmiştir. Orijinal upstream dokümanı [`README.yt-dlp.md`](../README.yt-dlp.md) dosyasında korunmaktadır. FFmpeg (LGPL/GPL) ve `curl_cffi` (MIT) ayrı lisanslara tabidir.
