"""Linux ve Windows için taşınabilir PyInstaller derleme betiği."""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

if __package__ is None and not getattr(sys, "frozen", False):
    _repo_root = str(Path(__file__).resolve().parent.parent)
    if _repo_root not in sys.path:
        sys.path.insert(0, _repo_root)

from gui.versioning import bump_patch_version  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="yt-dlp GUI için taşınabilir derleme betiği")
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Tek dosya (--onefile) yerine klasör çıktısı (--onedir) üretir.",
    )
    parser.add_argument(
        "--ffmpeg-dir",
        type=Path,
        default=None,
        help="Paket içine gömülecek ffmpeg/ffprobe ikililerinin bulunduğu klasör.",
    )
    parser.add_argument(
        "--name",
        default="yt-dlp-gui",
        help="Üretilecek çalıştırılabilir dosya adı (varsayılan: yt-dlp-gui).",
    )
    parser.add_argument(
        "--no-bump",
        action="store_true",
        help="Derleme öncesi patch sürümü +1 artırmaz (örn. 1.2.0 -> 1.2.1).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if importlib.util.find_spec("PyInstaller") is None:
        print(
            "HATA: PyInstaller kurulu değil.\n"
            "Kurmak için şu komutu çalıştırın:\n"
            f"  {sys.executable} -m pip install pyinstaller",
            file=sys.stderr,
        )
        return 1

    args = parse_args(argv)
    gui_dir = Path(__file__).resolve().parent
    repo_root = gui_dir.parent
    entry = gui_dir / "__main__.py"

    if not args.no_bump:
        old_ver, new_ver = bump_patch_version(gui_dir / "__init__.py")
        print(f"Sürüm yükseltildi: {old_ver} -> {new_ver}")

    cmd: list[str] = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        args.name,
        "--onefile" if not args.onedir else "--onedir",
        "--paths",
        str(repo_root),
        "--collect-submodules",
        "yt_dlp",
        "--collect-submodules",
        "gui",
    ]
    if importlib.util.find_spec("curl_cffi") is not None:
        cmd.extend(["--collect-all", "curl_cffi"])
    for folder_name in ("locales", "docs"):
        sub_dir = gui_dir / folder_name
        if sub_dir.is_dir():
            cmd.extend(["--add-data", f"{sub_dir}{os.pathsep}gui/{folder_name}"])

    if args.ffmpeg_dir is not None:
        ffmpeg_dir = args.ffmpeg_dir.resolve()
        if not ffmpeg_dir.is_dir():
            print(f"HATA: --ffmpeg-dir geçerli bir klasör değil: {ffmpeg_dir}", file=sys.stderr)
            return 1

        suffix = ".exe" if sys.platform == "win32" else ""
        added = 0
        for tool in ("ffmpeg", "ffprobe"):
            candidate = ffmpeg_dir / f"{tool}{suffix}"
            if candidate.is_file():
                cmd.extend(["--add-binary", f"{candidate}{os.pathsep}."])
                added += 1
        if added == 0:
            print(f"UYARI: {ffmpeg_dir} içinde ffmpeg/ffprobe bulunamadı.", file=sys.stderr)

    cmd.append(str(entry))

    print("Çalıştırılıyor:", " ".join(cmd))
    completed = subprocess.run(cmd, cwd=str(repo_root))
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
