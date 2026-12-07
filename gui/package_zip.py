"""Windows ve Linux için taşınabilir kurulum ZIP paketi oluşturucu."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

if __package__ is None and not getattr(sys, "frozen", False):
    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

from gui import FORK_REPO  # noqa: E402
from gui.config import get_repo_root  # noqa: E402
from gui.versioning import bump_patch_version, read_version  # noqa: E402


def _get_git_head_sha(repo_root: Path) -> str:
    """Yerel Git deposunun HEAD commit SHA bilgisini döndürür."""
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return ""


def _add_file_to_zip(
    zf: zipfile.ZipFile,
    src_path: Path,
    arcname: str,
    executable: bool = False,
) -> None:
    """Dosyayı ZIP içine ekler; gerekiyorsa Unix çalıştırma iznini işler."""
    st = src_path.stat()
    zinfo = zipfile.ZipInfo(arcname, date_time=time.localtime(st.st_mtime)[:6])
    zinfo.compress_type = zipfile.ZIP_DEFLATED
    if executable:
        zinfo.create_system = 3
        zinfo.external_attr = (0o100755 & 0xFFFF) << 16
    else:
        zinfo.create_system = 3
        zinfo.external_attr = (0o100644 & 0xFFFF) << 16
    raw_bytes = src_path.read_bytes()
    if src_path.suffix.lower() == ".bat":
        raw_bytes = raw_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    zf.writestr(zinfo, raw_bytes)


def create_zip_package(
    output_path: Path | None = None,
    repo_root: Path | None = None,
    fork_repo: str = FORK_REPO,
    branch: str = "master",
    bump_version: bool = False,
) -> Path:
    """Taşınabilir Windows + Linux kurulum ZIP arşivini oluşturur."""
    root = (repo_root or get_repo_root()).resolve()
    init_file = root / "gui" / "__init__.py"
    if bump_version and init_file.is_file():
        old_ver, new_ver = bump_patch_version(init_file)
        print(f"Sürüm yükseltildi: {old_ver} -> {new_ver}")
    current_version = read_version(init_file) if init_file.is_file() else ""

    out_zip = (output_path or (root / "dist" / "yt-dlp-gui-portable.zip")).resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)

    prefix = "yt-dlp-gui"
    installer_dir = root / "gui" / "installer"
    commit_sha = _get_git_head_sha(root)

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # Kurulum betikleri ve rehber
        _add_file_to_zip(
            zf,
            installer_dir / "install_windows.bat",
            f"{prefix}/install_windows.bat",
            executable=False,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "install_linux.sh",
            f"{prefix}/install_linux.sh",
            executable=True,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "KURULUM.txt",
            f"{prefix}/KURULUM.txt",
            executable=False,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "install_ffmpeg.bat",
            f"{prefix}/install_ffmpeg.bat",
            executable=False,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "install_ffmpeg.sh",
            f"{prefix}/install_ffmpeg.sh",
            executable=True,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "install_deno.bat",
            f"{prefix}/install_deno.bat",
            executable=False,
        )
        _add_file_to_zip(
            zf,
            installer_dir / "install_deno.sh",
            f"{prefix}/install_deno.sh",
            executable=True,
        )

        # Kök metadata ve belge dosyaları
        for top_file in (
            "pyproject.toml",
            "LICENSE",
            "README.md",
            "README.yt-dlp.md",
            "CHANGELOG.gui.md",
            "supportedsites.md",
        ):
            fpath = root / top_file
            if fpath.is_file():
                _add_file_to_zip(zf, fpath, f"{prefix}/{top_file}")

        # yt_dlp çekirdek paketi
        yt_dlp_dir = root / "yt_dlp"
        for item in sorted(yt_dlp_dir.rglob("*")):
            if not item.is_file():
                continue
            if "__pycache__" in item.parts or item.suffix in (".pyc", ".pyo"):
                continue
            rel = item.relative_to(root).as_posix()
            _add_file_to_zip(zf, item, f"{prefix}/{rel}")

        # gui paketi (test, config.json, history.json ve installer hariç)
        gui_dir = root / "gui"
        skip_gui_files = {"config.json", "history.json", "test_gui.py", ".build_meta.json"}
        for item in sorted(gui_dir.rglob("*")):
            if not item.is_file():
                continue
            rel_gui = item.relative_to(gui_dir)
            if "__pycache__" in item.parts or item.suffix in (".pyc", ".pyo"):
                continue
            if rel_gui.parts[0] == "installer":
                continue
            if item.name in skip_gui_files:
                continue
            rel = item.relative_to(root).as_posix()
            _add_file_to_zip(zf, item, f"{prefix}/{rel}")

        # Fork güncelleme takibi için .build_meta.json
        meta_bytes = json.dumps(
            {
                "fork_repo": fork_repo,
                "branch": branch,
                "commit": commit_sha,
                "app_version": current_version,
            },
            ensure_ascii=False,
            indent=2,
        ).encode("utf-8")
        zinfo = zipfile.ZipInfo(f"{prefix}/gui/.build_meta.json", date_time=time.localtime()[:6])
        zinfo.compress_type = zipfile.ZIP_DEFLATED
        zinfo.create_system = 3
        zinfo.external_attr = (0o100644 & 0xFFFF) << 16
        zf.writestr(zinfo, meta_bytes)

    return out_zip


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Taşınabilir Windows + Linux kurulum ZIP paketi üretir.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Çıktı ZIP dosya yolu (varsayılan: dist/yt-dlp-gui-portable.zip).",
    )
    parser.add_argument(
        "--no-bump",
        action="store_true",
        help="Derleme öncesi patch sürümü +1 artırmaz (örn. 1.2.0 -> 1.2.1).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    out = create_zip_package(output_path=args.output, bump_version=not args.no_bump)
    ver = read_version()
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"ZIP paketi oluşturuldu: {out} (Sürüm {ver}, {size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
