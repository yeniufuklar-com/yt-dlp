#!/usr/bin/env python3
"""Fork (yeniufuklar-com/yt-dlp) üzerinden güncelleme denetleyen ve uygulayan betik."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ is None and not getattr(sys, "frozen", False):
    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

from gui import FORK_REPO  # noqa: E402
from gui.updater import (  # noqa: E402
    apply_binary_update,
    apply_git_update,
    apply_zip_source_update,
    check_for_updates,
    check_fork_branch_updates,
    check_git_updates,
    get_install_mode,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="yt-dlp GUI ve çekirdeğini fork üzerinden denetler ve günceller."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Yalnızca güncelleme olup olmadığını denetler; değişiklik uygulamaz.",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Onay sormadan bulunan güncellemeyi otomatik uygular.",
    )
    parser.add_argument(
        "--no-restart",
        action="store_true",
        help="Güncelleme tamamlandıktan sonra uygulamayı yeniden başlatmaz.",
    )
    parser.add_argument(
        "--repo",
        default=FORK_REPO,
        help=f"Hedef GitHub deposu (varsayılan: {FORK_REPO}).",
    )
    return parser.parse_args(argv)


def _print_progress(percent: float, downloaded: int, total: int) -> None:
    if total > 0:
        sys.stdout.write(f"\rİndiriliyor: %{percent:.1f} ({downloaded}/{total} bayt)")
    else:
        sys.stdout.write(f"\rİndiriliyor: {downloaded} bayt")
    sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    mode = get_install_mode()

    print(f"Güncelleme kaynağı: https://github.com/{args.repo} (kip: {mode})")
    if mode == "frozen":
        check_res = check_for_updates(repo=args.repo)
    elif mode == "git":
        check_res = check_git_updates(repo=args.repo)
    else:
        check_res = check_fork_branch_updates(repo=args.repo)

    print(check_res.status_message)

    if args.check:
        return 2 if check_res.has_update else 0

    if not check_res.has_update:
        return 0

    if mode == "frozen" and not check_res.download_url:
        print(f"Bu işletim sistemi için hazır paket bulunamadı. Sürüm sayfası: {check_res.release_url}")
        return 1

    if not args.yes:
        try:
            answer = input("Güncellemeyi şimdi uygulamak istiyor musunuz? [E/h]: ").strip().lower()
        except EOFError:
            answer = "h"
        if answer not in ("", "e", "evet", "y", "yes"):
            print("Güncelleme iptal edildi.")
            return 0

    if mode == "frozen":
        apply_res = apply_binary_update(
            check_res.download_url,
            restart=not args.no_restart,
            progress_cb=_print_progress,
        )
        print()
    elif mode == "git":
        apply_res = apply_git_update()
    else:
        apply_res = apply_zip_source_update(
            check_res.download_url,
            new_commit=check_res.notes,
            repo=args.repo,
            progress_cb=_print_progress,
        )
        print()

    print(apply_res.message)
    return 0 if apply_res.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
