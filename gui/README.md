# MCD YouTube İndirici (`gui/`)

Bu klasör, `yt-dlp` çekirdek kodlarına dokunmadan geliştirilen çapraz platform (Linux & Windows) `tkinter`/`ttk` masaüstü arayüzünü (**MCD YouTube İndirici**) içerir.

## Özellikler

- **Sıfır Ekstra GUI Bağımlılığı**: Python ile birlikte gelen `tkinter`/`ttk` kullanır.
- **Temel UI/UX Standartları**:
  - 2 sekmeli düzen (**İndir** ve **Geçmiş (Son 20)**) + açılır/kapanır **Ek Seçenekler**
  - Video (`mp4`, `mkv`, `webm`, `orijinal`) veya Sadece Ses (`mp3`, `m4a`, `opus`, `wav`, `flac`) kayıt formatı seçimi (mümkün oldukça kayıpsız remux)
  - **Bilgi Getir** ile başlık, kanal, süre, mevcut çözünürlükler (FPS ve tahmini dosya boyutu) ve kaynak akış formatları önizlemesi
  - **Oynatma Listesi İndirme**: Liste adına göre alt klasöre ve sıra numarasına (`01 - Başlık`) göre kaydetme, isteğe bağlı aralık (`1-10`) ve ilerleme takibi (`3 / 15`)
  - **Ek yt-dlp Seçenekleri**: Altyazı indirme/gömme, zaman aralığı keserek indirme (`DD:SS`), kapak resmi/metadata gömme, SponsorBlock (sponsorlu bölümleri kesme) ve tarayıcı çerezleri
  - İndirme yüzdesi, hız, kalan süre (ETA), iptal etme ve açılır/kapanır teknik günlük paneli
  - Windows HiDPI uyumu
- **Taşınabilirlik**:
  - Ayarlar (`config.json`) yazma izni varsa uygulamanın hemen yanında saklanır; salt-okunur konumda ise kullanıcı profili dizinine (`%APPDATA%\yt-dlp-gui` veya `~/.config/yt-dlp-gui`) düşer.
  - `ffmpeg` / `ffmpeg.exe` önce uygulama yanında (`./`, `./ffmpeg/`, `./bin/`), ardından sistem `PATH` üzerinde aranır.
- **Fork Güncelleme Kontrolü**: Arayüzdeki **Güncelleme Kontrolü** düğmesi `yeniufuklar-com/yt-dlp` GitHub Releases sayfasından yeni sürümleri denetler.

---

## Kaynak Koddan Çalıştırma

Depo kök dizininden:

```bash
python3 -m gui
```

Opsiyonel `yt-dlp` bağımlılıklarıyla kurulum (ör. `curl-cffi`, `mutagen`, `pycryptodomex`):

```bash
pip install -e ".[default,curl-cffi]"
```

---

## Taşınabilir Kurulum ZIP Paketi (Windows + Linux)

Her iki işletim sistemine özel kurulum betiklerini içeren taşınabilir Python kurulum arşivi üretmek için:

```bash
python3 gui/package_zip.py
```

Çıktı `dist/yt-dlp-gui-portable.zip` olarak oluşur (her derlemede sürüm otomatik olarak `1.2.0 -> 1.2.1` şeklinde patch `+1` artar; artırmamak için `--no-bump` kullanabilirsiniz). Arşiv içinde:
- `install_windows.bat`: Kurulum klasörünü sorar (Enter ile varsayılan `%LOCALAPPDATA%\yt-dlp-gui`), `.venv` oluşturur ve Masaüstüne (`D:` gibi başka sürücüye taşınmış olsa dahi) + Başlat Menüsüne `MCD YouTube İndirici` kısayolu ekler.
- `install_linux.sh`: Kurulum klasörünü sorar (Enter ile varsayılan `~/.local/share/yt-dlp-gui`), `~/.local/bin/yt-dlp-gui` başlatıcısı, uygulama menüsü kaydı ve Masaüstüne (`~/Masaüstü` veya `~/Desktop`) `yt-dlp-gui.desktop` kısayolu ekler.
- `gui/.build_meta.json`: `git` olmadan da fork üzerinden tek tıkla güncelleme almayı sağlar.

---

## Taşınabilir Derleme (PyInstaller)

Başka bilgisayarlara (Python kurulu olmasa bile) taşımak için PyInstaller ile tek dosya çalıştırılabilir sürüm üretebilirsiniz:

```bash
pip install pyinstaller
python3 gui/build.py
```

- Her derlemede sürüm otomatik `1.2.0 -> 1.2.1` şeklinde patch `+1` artırılır (`--no-bump` ile atlanabilir).
- Çıktı `dist/yt-dlp-gui` (Linux) veya `dist/yt-dlp-gui.exe` (Windows) olarak üretilir.
- `--onedir` ile klasör halinde derleme alabilirsiniz.
- `--ffmpeg-dir /klasor/yolu` parametresiyle `ffmpeg` ikilisini doğrudan paketin içine gömebilirsiniz.

---

## Fork ve Güncelleme İş Akışı (`yeniufuklar-com/yt-dlp`)

Bu yerel depo iki uzak depo (remote) ile yapılandırılmıştır:
- `origin`: `https://github.com/yeniufuklar-com/yt-dlp.git` (sizin fork'unuz)
- `upstream`: `https://github.com/yt-dlp/yt-dlp.git` (ana yt-dlp deposu)

### 1. Ana depodaki (`upstream`) güncellemeleri fork'unuza alma
```bash
git fetch upstream
git checkout master
git merge upstream/master
git push origin master
```

### 2. Kullanıcılara güncelleme dağıtma
`.github/workflows/build-gui.yml` iş akışı sayesinde:
- GitHub'da **Releases -> Draft a new release** üzerinden bir sürüm yayınladığınızda Windows (`.exe`) ve Linux ikilileri otomatik derlenip sürüme eklenir.
- Kullanıcılar uygulamadaki **Güncelleme Kontrolü** düğmesine basarak doğrudan sizin fork'unuzdaki en son sürümü görüp otomatik güncelleyebilir:
  - Derlenmiş (`.exe` / Linux binary) kullanıcıları: Yeni sürüm doğrudan indirilip mevcut çalıştırılabilir dosyanın yerine konur.
  - Kaynak kod kullanıcıları: Fork üzerindeki yeni commit'ler otomatik olarak `git pull --ff-only` ile çekilir.

### 3. Komut satırından güncelleme betiği (`gui/update.py`)
```bash
# Yalnızca güncelleme var mı kontrol et
python3 gui/update.py --check

# Onay sormadan fork üzerinden otomatik güncelle
python3 gui/update.py --yes
```
