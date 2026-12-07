"""YouTube EJS desteği için JavaScript çalışma zamanı (Deno/Node/Bun/QuickJS) keşfi ve taşınabilir Deno kurulumu."""

from __future__ import annotations

import os
import platform
import shutil
import stat
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

from gui.config import get_app_dir, get_repo_root


def find_js_runtime() -> tuple[str, Path] | None:
    """Taşınabilir dizinlerde veya sistem PATH'inde desteklenen JS çalışma zamanını bulur."""
    deno_exe = "deno.exe" if sys.platform == "win32" else "deno"
    candidate_dirs: list[Path] = []

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        mp = Path(meipass)
        candidate_dirs.extend([mp, mp / "deno", mp / "bin"])

    app_dir = get_app_dir()
    repo_root = get_repo_root()
    candidate_dirs.extend([
        app_dir / "deno",
        app_dir,
        app_dir / "bin",
        repo_root / "deno",
        repo_root / "bin",
        Path.home() / ".deno" / "bin",
    ])

    seen: set[Path] = set()
    for d in candidate_dirs:
        if d in seen:
            continue
        seen.add(d)
        cand = d / deno_exe
        if cand.is_file():
            return ("deno", cand)

    for rt_key, bin_name in (
        ("deno", "deno"),
        ("node", "node"),
        ("bun", "bun"),
        ("quickjs", "qjs"),
        ("quickjs", "quickjs"),
    ):
        found = shutil.which(bin_name)
        if found:
            p = Path(found)
            if p.is_file():
                return (rt_key, p)

    return None


def _deno_asset_name(plat: str | None = None, machine: str | None = None) -> str:
    p = (plat or sys.platform).lower()
    m = (machine or platform.machine()).lower()
    is_arm64 = m in ("arm64", "aarch64")
    if p == "win32":
        return "deno-aarch64-pc-windows-msvc.zip" if is_arm64 else "deno-x86_64-pc-windows-msvc.zip"
    if p == "darwin":
        return "deno-aarch64-apple-darwin.zip" if is_arm64 else "deno-x86_64-apple-darwin.zip"
    return "deno-aarch64-unknown-linux-gnu.zip" if is_arm64 else "deno-x86_64-unknown-linux-gnu.zip"


def install_portable_deno(
    target_dir: Path | None = None,
    progress_cb: Callable[[float, int, int], None] | None = None,
    opener=None,
) -> tuple[bool, Path | None, str]:
    """Resmi Deno sürümünü indirip uygulama klasöründeki deno/ altına kurar."""
    dest_dir = (target_dir or (get_app_dir() / "deno")).resolve()
    exe_name = "deno.exe" if sys.platform == "win32" else "deno"
    asset = _deno_asset_name()
    url = f"https://github.com/denoland/deno/releases/latest/download/{asset}"

    fd, raw_tmp = tempfile.mkstemp(prefix="ytdlp_deno_", suffix=".zip")
    os.close(fd)
    tmp_zip = Path(raw_tmp)

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Yeni-Ufuklar-Media-Downloader/2.1"},
        )
        open_fn = opener or urllib.request.urlopen
        with open_fn(req, timeout=60) as resp:
            total_hdr = resp.headers.get("Content-Length") if resp.headers else None
            total_bytes = int(total_hdr) if total_hdr and total_hdr.isdigit() else 0
            downloaded = 0
            with open(tmp_zip, "wb") as out_f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        pct = (downloaded / total_bytes * 100.0) if total_bytes > 0 else 0.0
                        progress_cb(pct, downloaded, total_bytes)

        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_exe = dest_dir / exe_name
        extracted = False
        with zipfile.ZipFile(tmp_zip, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if Path(info.filename).name.lower() == exe_name:
                    with zf.open(info, "r") as src, open(dest_exe, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    extracted = True
                    break

        if not extracted or not dest_exe.is_file():
            return False, None, f"{exe_name} indirilen arşivde bulunamadı."

        if sys.platform != "win32":
            cur_mode = dest_exe.stat().st_mode
            dest_exe.chmod(cur_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        return True, dest_exe, ""
    except Exception as exc:
        return False, None, str(exc)
    finally:
        try:
            tmp_zip.unlink(missing_ok=True)
        except OSError:
            pass
