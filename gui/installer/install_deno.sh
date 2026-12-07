#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DENO_DIR="$APP_DIR/deno"
AUTO_MODE=0
if [ "${1:-}" = "--auto" ]; then
  AUTO_MODE=1
fi

echo "========================================================================"
echo "  Yeni Ufuklar - Medya İndirici : Deno (JS Runtime) Kurulum Betiği"
echo "========================================================================"
echo

for rt in deno node bun qjs quickjs; do
  if command -v "$rt" >/dev/null 2>&1; then
    echo "[TAMAM] Sistemde JS çalışma zamanı zaten kurulu ($rt): $(command -v "$rt")"
    exit 0
  fi
done

if [ -x "$DENO_DIR/deno" ]; then
  echo "[TAMAM] Taşınabilir Deno zaten mevcut: $DENO_DIR/deno"
  exit 0
fi

echo "[BİLGİ] YouTube EJS doğrulaması için Deno veya Node.js önerilir."
if [ "$AUTO_MODE" = "0" ]; then
  read -r -p "Taşınabilir Deno şimdi indirilsin mi? [E/h]: " ans
  ans="${ans:-E}"
  case "$ans" in
    [HhNn]*)
      echo "[BİLGİ] Deno kurulumu atlandı."
      exit 0
      ;;
  esac
fi

mkdir -p "$DENO_DIR"
python3 - "$DENO_DIR" <<'PY'
import platform, shutil, stat, sys, tempfile, urllib.request, zipfile
from pathlib import Path

dest_dir = Path(sys.argv[1])
arch = platform.machine().lower()
asset = "deno-aarch64-unknown-linux-gnu.zip" if arch in ("arm64", "aarch64") else "deno-x86_64-unknown-linux-gnu.zip"
url = f"https://github.com/denoland/deno/releases/latest/download/{asset}"

with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tf:
    tmp_zip = Path(tf.name)

try:
    req = urllib.request.Request(url, headers={"User-Agent": "Yeni-Ufuklar-Installer/2.1"})
    with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_zip, "wb") as out:
        shutil.copyfileobj(resp, out)
    with zipfile.ZipFile(tmp_zip, "r") as zf:
        for info in zf.infolist():
            if not info.is_dir() and Path(info.filename).name == "deno":
                dest_exe = dest_dir / "deno"
                with zf.open(info, "r") as src, open(dest_exe, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                dest_exe.chmod(dest_exe.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                print(f"[TAMAM] Taşınabilir Deno kuruldu: {dest_exe}")
                sys.exit(0)
    raise RuntimeError("deno ikilisi arşivde bulunamadı")
finally:
    tmp_zip.unlink(missing_ok=True)
PY
