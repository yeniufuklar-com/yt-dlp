#!/usr/bin/env bash
set -euo pipefail

NO_PIP=0
YES_DEFAULT=0
CUSTOM_INSTALL_DIR=""

while [ "$#" -gt 0 ]; do
  case "$1" in
    --no-pip)
      NO_PIP=1
      shift
      ;;
    -y|--yes)
      YES_DEFAULT=1
      shift
      ;;
    --install-dir)
      if [ "$#" -lt 2 ]; then
        echo "[HATA] --install-dir parametresi için klasör yolu belirtilmelidir."
        exit 1
      fi
      CUSTOM_INSTALL_DIR="$2"
      shift 2
      ;;
    --install-dir=*)
      CUSTOM_INSTALL_DIR="${1#*=}"
      shift
      ;;
    -h|--help)
      echo "Kullanım: ./install_linux.sh [--no-pip] [-y|--yes] [--install-dir KLASOR]"
      exit 0
      ;;
    *)
      echo "[HATA] Bilinmeyen parametre: $1"
      exit 1
      ;;
  esac
done

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
DEFAULT_INSTALL_DIR="$DATA_HOME/yt-dlp-gui"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$DATA_HOME/applications"

echo "================================================"
echo "  Yeni Ufuklar - Medya İndirici - Linux Kurulumu"
echo "================================================"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[HATA] Sistemde python3 bulunamadı. Lütfen Python 3.11+ kurun."
  exit 1
fi

if ! python3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
  echo "[HATA] Python 3.11 veya daha yeni bir sürüm gereklidir."
  python3 --version || true
  exit 1
fi

if ! python3 -c "import tkinter" 2>/dev/null; then
  echo "[HATA] Python tkinter modülü bulunamadı."
  echo "Kurmak için dağıtımınıza göre şu komutu çalıştırın:"
  echo "  Ubuntu/Debian: sudo apt install python3-tk"
  echo "  Fedora:        sudo dnf install python3-tkinter"
  echo "  Arch:          sudo pacman -S tk"
  exit 1
fi

if [ -n "$CUSTOM_INSTALL_DIR" ]; then
  USER_INPUT="$CUSTOM_INSTALL_DIR"
elif [ "$YES_DEFAULT" -eq 1 ]; then
  USER_INPUT=""
else
  echo "Varsayılan kurulum klasörü: $DEFAULT_INSTALL_DIR"
  read -r -p "Kurulum klasörü (varsayılan için Enter'a basın): " USER_INPUT || USER_INPUT=""
fi

# Başındaki/sonundaki boşlukları temizle
USER_INPUT="${USER_INPUT#"${USER_INPUT%%[![:space:]]*}"}"
USER_INPUT="${USER_INPUT%"${USER_INPUT##*[![:space:]]}"}"

if [ -n "$USER_INPUT" ]; then
  INSTALL_DIR="$(python3 -c 'import os, sys; print(os.path.abspath(os.path.expanduser(sys.argv[1])))' "$USER_INPUT")"
else
  INSTALL_DIR="$DEFAULT_INSTALL_DIR"
fi

echo
echo "[1/4] Dosyalar kopyalanıyor: $INSTALL_DIR"
mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR"

CONFIG_BACKUP=""
if [ -f "$INSTALL_DIR/gui/config.json" ]; then
  CONFIG_BACKUP="$(mktemp)"
  cp "$INSTALL_DIR/gui/config.json" "$CONFIG_BACKUP"
fi
HISTORY_BACKUP=""
if [ -f "$INSTALL_DIR/gui/history.json" ]; then
  HISTORY_BACKUP="$(mktemp)"
  cp "$INSTALL_DIR/gui/history.json" "$HISTORY_BACKUP"
fi

rm -rf "$INSTALL_DIR/yt_dlp" "$INSTALL_DIR/gui"
cp -a "$SRC_DIR/yt_dlp" "$INSTALL_DIR/yt_dlp"
cp -a "$SRC_DIR/gui" "$INSTALL_DIR/gui"
for f in pyproject.toml LICENSE README.md README.yt-dlp.md CHANGELOG.gui.md supportedsites.md; do
  if [ -f "$SRC_DIR/$f" ]; then
    cp -f "$SRC_DIR/$f" "$INSTALL_DIR/$f"
  fi
done
if [ -f "$SRC_DIR/install_ffmpeg.sh" ]; then
  cp -f "$SRC_DIR/install_ffmpeg.sh" "$INSTALL_DIR/install_ffmpeg.sh"
  chmod +x "$INSTALL_DIR/install_ffmpeg.sh"
elif [ -f "$SRC_DIR/gui/installer/install_ffmpeg.sh" ]; then
  cp -f "$SRC_DIR/gui/installer/install_ffmpeg.sh" "$INSTALL_DIR/install_ffmpeg.sh"
  chmod +x "$INSTALL_DIR/install_ffmpeg.sh"
fi
if [ -f "$SRC_DIR/install_deno.sh" ]; then
  cp -f "$SRC_DIR/install_deno.sh" "$INSTALL_DIR/install_deno.sh"
  chmod +x "$INSTALL_DIR/install_deno.sh"
elif [ -f "$SRC_DIR/gui/installer/install_deno.sh" ]; then
  cp -f "$SRC_DIR/gui/installer/install_deno.sh" "$INSTALL_DIR/install_deno.sh"
  chmod +x "$INSTALL_DIR/install_deno.sh"
fi

if [ -n "$CONFIG_BACKUP" ] && [ -f "$CONFIG_BACKUP" ]; then
  cp -f "$CONFIG_BACKUP" "$INSTALL_DIR/gui/config.json"
  rm -f "$CONFIG_BACKUP"
fi
if [ -n "$HISTORY_BACKUP" ] && [ -f "$HISTORY_BACKUP" ]; then
  cp -f "$HISTORY_BACKUP" "$INSTALL_DIR/gui/history.json"
  rm -f "$HISTORY_BACKUP"
fi

RUNNER_PY="$(command -v python3)"
echo "[2/4] Python ortamı hazırlanıyor..."
if [ "$NO_PIP" -eq 0 ]; then
  if [ ! -x "$INSTALL_DIR/.venv/bin/python" ]; then
    python3 -m venv --system-site-packages "$INSTALL_DIR/.venv" >/dev/null 2>&1 || true
  fi
  if [ -x "$INSTALL_DIR/.venv/bin/python" ] && "$INSTALL_DIR/.venv/bin/python" -c "import tkinter" >/dev/null 2>&1; then
    RUNNER_PY="$INSTALL_DIR/.venv/bin/python"
    echo "[3/4] Önerilen bağımlılıklar kuruluyor (internet yoksa atlanır)..."
    if ! (cd "$INSTALL_DIR" && "$RUNNER_PY" -m pip install --quiet --upgrade ".[default,curl-cffi]" >/dev/null 2>&1); then
      echo "[BİLGİ] Ek paket kurulumu atlandı; temel özelliklerle çalışacak."
    fi
  else
    echo "[3/4] Sanal ortam kullanılamadı, sistem python3 ile devam ediliyor."
  fi
else
  echo "[3/4] --no-pip verildi; sistem python3 kullanılıyor."
fi

echo "[4/4] Başlatıcılar ve kısayollar oluşturuluyor..."
cat > "$BIN_DIR/yt-dlp-gui" <<EOF
#!/usr/bin/env bash
cd "$INSTALL_DIR"
exec "$RUNNER_PY" -m gui "\$@"
EOF
chmod +x "$BIN_DIR/yt-dlp-gui"

cat > "$INSTALL_DIR/update.sh" <<EOF
#!/usr/bin/env bash
cd "$INSTALL_DIR"
exec "$RUNNER_PY" gui/update.py "\$@"
EOF
chmod +x "$INSTALL_DIR/update.sh"

DESKTOP_CONTENT="[Desktop Entry]
Type=Application
Name=Yeni Ufuklar - Medya İndirici
Comment=Yeni Ufuklar - Medya İndirici (yt-dlp Grafik Arayüzü)
Exec=$BIN_DIR/yt-dlp-gui
Icon=multimedia-video-player
Terminal=false
Categories=AudioVideo;Network;Utility;
"

printf "%s" "$DESKTOP_CONTENT" > "$INSTALL_DIR/yt-dlp-gui.desktop"
chmod +x "$INSTALL_DIR/yt-dlp-gui.desktop"

printf "%s" "$DESKTOP_CONTENT" > "$APP_DIR/yt-dlp-gui.desktop"
chmod +x "$APP_DIR/yt-dlp-gui.desktop"

DESKTOP_DIR=""
if command -v xdg-user-dir >/dev/null 2>&1; then
  CAND_DESKTOP="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
  if [ -n "$CAND_DESKTOP" ] && [ "$CAND_DESKTOP" != "$HOME" ] && [ -d "$CAND_DESKTOP" ]; then
    DESKTOP_DIR="$CAND_DESKTOP"
  fi
fi
if [ -z "$DESKTOP_DIR" ]; then
  if [ -d "$HOME/Masaüstü" ]; then
    DESKTOP_DIR="$HOME/Masaüstü"
  elif [ -d "$HOME/Desktop" ]; then
    DESKTOP_DIR="$HOME/Desktop"
  fi
fi

if [ -n "$DESKTOP_DIR" ]; then
  printf "%s" "$DESKTOP_CONTENT" > "$DESKTOP_DIR/yt-dlp-gui.desktop"
  chmod +x "$DESKTOP_DIR/yt-dlp-gui.desktop"
  if command -v gio >/dev/null 2>&1; then
    gio set "$DESKTOP_DIR/yt-dlp-gui.desktop" metadata::trusted true 2>/dev/null || true
  fi
fi

echo
echo "Kurulum tamamlandı!"
echo "Kurulum klasörü : $INSTALL_DIR"
echo "Komut satırından: $BIN_DIR/yt-dlp-gui"
if [ -n "$DESKTOP_DIR" ]; then
  echo "Masaüstü kısayolu: $DESKTOP_DIR/yt-dlp-gui.desktop"
else
  echo "[BİLGİ] Masaüstü klasörü bulunamadı; başlatıcı $BIN_DIR/yt-dlp-gui konumundadır."
fi
echo "Güncelleme için : Uygulama içindeki 'Güncelleme Kontrolü' veya $INSTALL_DIR/update.sh"

if ! command -v ffmpeg >/dev/null 2>&1 && [ ! -f "$INSTALL_DIR/ffmpeg/ffmpeg" ]; then
  echo
  echo "[BİLGİ] Sistemde ffmpeg bulunamadı. Yüksek çözünürlük birleştirme ve MP3/WAV/FLAC için gereklidir."
  if [ -t 0 ] && [ -x "$INSTALL_DIR/install_ffmpeg.sh" ]; then
    read -r -p "FFmpeg şimdi otomatik kurulsun mu? [e/H]: " FF_ANS
    case "$FF_ANS" in
      [EeYy]*)
        "$INSTALL_DIR/install_ffmpeg.sh" --auto || true
        ;;
      *)
        echo "  Daha sonra kurmak için: $INSTALL_DIR/install_ffmpeg.sh"
        ;;
    esac
  else
    echo "  Otomatik kurulum için: $INSTALL_DIR/install_ffmpeg.sh"
    echo "  Ubuntu/Debian      : sudo apt install ffmpeg"
  fi
fi

if ! command -v deno >/dev/null 2>&1 && ! command -v node >/dev/null 2>&1 && ! command -v bun >/dev/null 2>&1 && [ ! -x "$INSTALL_DIR/deno/deno" ]; then
  echo
  echo "[BİLGİ] YouTube EJS doğrulaması için Deno veya Node.js önerilir."
  if [ -t 0 ] && [ -x "$INSTALL_DIR/install_deno.sh" ]; then
    read -r -p "Taşınabilir Deno şimdi kurulsun mu? [e/H]: " DENO_ANS
    case "$DENO_ANS" in
      [EeYy]*)
        "$INSTALL_DIR/install_deno.sh" --auto || true
        ;;
      *)
        echo "  Daha sonra kurmak için: $INSTALL_DIR/install_deno.sh"
        ;;
    esac
  else
    echo "  Otomatik kurulum için: $INSTALL_DIR/install_deno.sh"
  fi
fi
