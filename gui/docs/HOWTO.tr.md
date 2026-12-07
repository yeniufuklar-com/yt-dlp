# Yeni Ufuklar - Medya İndirici · Kullanım Kılavuzu

🌐 [Türkçe](HOWTO.tr.md) · [English](HOWTO.en.md) · [Deutsch](HOWTO.de.md) · [Français](HOWTO.fr.md) · [العربية](HOWTO.ar.md) · [Русский](HOWTO.ru.md) · [فارسی](HOWTO.fa.md) · [Ελληνικά](HOWTO.el.md) · [Italiano](HOWTO.it.md) · [Español](HOWTO.es.md) · [Azərbaycan](HOWTO.az.md) · [Português](HOWTO.pt.md) · [中文](HOWTO.zh.md) · [日本語](HOWTO.ja.md) · [हिन्दी](HOWTO.hi.md)

🌍 **[Desteklenen Siteler (1.700+)](../../supportedsites.md)**

## 1. Hızlı Başlangıç

- YouTube ve [1.700+ desteklenen siteden](../../supportedsites.md) video, ses veya oynatma listesi bağlantısını **Medya Bağlantısı (URL)** kutusuna yapıştırın (veya **Yapıştır** düğmesine basın).
- Bağlantı otomatik çözümlenir veya **Bilgi Getir** ile başlık, süre, kaliteler, dublajlar ve altyazılar yüklenir.
- Hedef klasörü seçip **İndirmeyi Başlat** düğmesine tıklayın.

## 2. Kalite, Format ve Klasör Düzeni

- **Video Modu:** Kurgu yazılımları ve TV uyumluluğu için **MP4 (H.264 · Önerilen)**; çok dilli dublaj ve kayıpsız akışlar için **MKV** önerilir.
- **Ses Modu:** MP3, M4A, OPUS, WAV veya FLAC formatlarında yalnızca sesi indirir.
- Her video veya oynatma listesi, seçtiğiniz ana klasör içinde kendi başlığıyla otomatik bir alt klasöre kaydedilir.

## 3. Çoklu Dublaj ve Akıllı Altyazı (.srt)

- Birden fazla dublaj içeren videolarda **Ses Dili → Çoklu Dil Seç ▾** ile istediğiniz dilleri seçip tek dosyaya gömebilirsiniz.
- **Altyazı → Çoklu Dil Seç ▾** açılır penceresinde arama yapabilir, manuel altyazıları tek tıkla seçebilirsiniz.
- **Videoya göm** seçiliyse altyazılar oynatıcıdan açılıp kapatılabilir kanal olarak gömülür ve `.srt` dosyaları da saklanır. Bazı diller HTTP 429 nedeniyle inmezse, indirme sonunda otomatik Google Çeviri `.srt` üretimi teklif edilir.

## 4. Oynatma Listesi, Kesit ve SponsorBlock

- **Ek Seçenekler** bölümünden **Oynatma listesini indir** kutusunu işaretleyip **Videoları Seç ▾** ile istediğiniz videoları işaretleyin veya `1-5,8` gibi aralık girin.
- **Zaman Aralığı (Kesit):** Videonun yalnızca belirli bir bölümünü (`01:30` – `03:00`) indirin.
- **SponsorBlock:** Topluluk işaretlerine göre sponsorlu bölümleri otomatik atlayın (FFmpeg gerekir).

## 5. FFmpeg Kurulumu ve Tarayıcı Çerezleri

- Üstteki yeşil/sarı **FFmpeg** rozetine tıklayarak durumunu görebilirsiniz. Eksikse kurulum klasöründeki `install_ffmpeg.bat` (Windows) veya `install_ffmpeg.sh` (Linux) betiğini çalıştırın.
- Yaş sınırlı veya oturum gerektiren videolarda **Çerez** menüsünden aktif tarayıcınızı (Chrome/Edge/Firefox vb.) seçebilirsiniz.

## 6. Arayüz Dili ve Güncellemeler

- Sağ üstteki **🌐 Dil** menüsünden 15 dil arasında anında geçiş yapabilirsiniz (Arapça ve Farsça otomatik sağdan sola hizalanır).
- Sağ üstteki **Güncelleme Kontrolü** düğmesi yeni sürüm olduğunda kırmızıya döner ve tek tıkla yerinde güncelleme yapar.

## 7. Kuyruk, Bölümler, Kapak Önizleme ve Koyu Tema (v2.1.0)

- **İndirme Sırasında Kuyruğa Ekle & Toplu Ekle:** İndirme devam ederken URL kutusu aktif kalır; yeni bağlantıyı getirip **+ Kuyruğa Ekle**'ye basabilir veya **Toplu Ekle** ile `.txt`/çok satırlı liste ekleyebilirsiniz. Kuyruk satırındaki **Kuyruk (N)** düğmesinden sıralamayı yönetebilirsiniz.
- **Altyazı / Kapak Modu & Bölümlere Ayır:** Videoyu indirmeden saniyeler içinde yalnızca `.srt` altyazıları ve kapak resmini çekin; **Ek Seçenekler** altında **Bölümlere ayır (Chapters)**, **Alt klasör oluştur** ve **Dosya Adı** şablonunu (`Başlık`, `Kanal - Başlık`, `Tarih - Başlık`) ayarlayın.
- **JS Runtime (Deno), Koyu Tema & Ağ:** Üst bardaki **JS** rozetinden tek tıkla Deno kurabilir, **🌙/☀️** düğmesiyle Koyu/Açık temaya geçebilir, Ek Seçenekler'de hız sınırı, Proxy ve tamamlanma bildirimi belirleyebilirsiniz.
