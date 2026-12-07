#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AUTO_MODE=0
if [ "${1:-}" = "--auto" ]; then
  AUTO_MODE=1
fi

echo "========================================================================"
echo "  Yeni Ufuklar - YouTube İndirici : FFmpeg Kurulum Betiği"
echo "========================================================================"
echo

if command -v ffmpeg >/dev/null 2>&1; then
  echo "[TAMAM] Sistem PATH içinde FFmpeg zaten kurulu: $(command -v ffmpeg)"
  exit 0
fi

if [ -x "$APP_DIR/ffmpeg/ffmpeg" ] || [ -x "$APP_DIR/ffmpeg" ]; then
  echo "[TAMAM] Taşınabilir FFmpeg zaten mevcut: $APP_DIR/ffmpeg"
  exit 0
fi

echo "[BİLGİ] FFmpeg bulunamadı."
echo "Yüksek çözünürlük birleştirme, MKV, altyazı gömme ve MP3/WAV/FLAC dönüşümleri için gereklidir."
echo

if [ "$AUTO_MODE" = "0" ]; then
  read -r -p "Sistem paket yöneticisi ile FFmpeg şimdi kurulsun mu? [E/h]: " ans
  ans="${ans:-E}"
  case "$ans" in
    [HhNn]*)
      echo "[BİLGİ] FFmpeg kurulumu atlandı."
      exit 0
      ;;
  esac
fi

SUDO=""
if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
  SUDO="sudo"
fi

if command -v apt-get >/dev/null 2>&1; then
  echo "[KURULUM] apt-get update && apt-get install -y ffmpeg"
  $SUDO apt-get update
  $SUDO apt-get install -y ffmpeg
elif command -v dnf >/dev/null 2>&1; then
  echo "[KURULUM] dnf install -y ffmpeg"
  $SUDO dnf install -y ffmpeg
elif command -v pacman >/dev/null 2>&1; then
  echo "[KURULUM] pacman -S --noconfirm ffmpeg"
  $SUDO pacman -S --noconfirm ffmpeg
elif command -v zypper >/dev/null 2>&1; then
  echo "[KURULUM] zypper install -y ffmpeg"
  $SUDO zypper install -y ffmpeg
elif command -v brew >/dev/null 2>&1; then
  echo "[KURULUM] brew install ffmpeg"
  brew install ffmpeg
else
  echo "[HATA] Desteklenen paket yöneticisi (apt-get, dnf, pacman, zypper, brew) bulunamadı."
  echo "Lütfen ffmpeg paketini dağıtımınızın paket yöneticisiyle kurun."
  exit 1
fi

if command -v ffmpeg >/dev/null 2>&1; then
  echo "[TAMAM] FFmpeg başarıyla kuruldu: $(command -v ffmpeg)"
  exit 0
fi

echo "[HATA] FFmpeg kurulumu tamamlanamadı."
exit 1
