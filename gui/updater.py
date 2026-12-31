"""Fork (yeniufuklar-com/yt-dlp) üzerinden sürüm güncelleme denetimi ve otomatik güncelleme."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from gui import APP_VERSION, FORK_REPO, RELEASES_URL
from gui.config import get_repo_root

BUILD_META_FILENAME = ".build_meta.json"
CURL_CFFI_SPEC = "curl-cffi>=0.10,<0.18"


def is_curl_cffi_available() -> bool:
    """yt-dlp tarafından desteklenen sürümde curl_cffi kurulu mu kontrol eder."""
    if importlib.util.find_spec("curl_cffi") is None:
        return False
    try:
        import curl_cffi  # type: ignore[import-not-found]

        raw_ver = str(getattr(curl_cffi, "__version__", "") or "")
        parts = tuple(int(p) for p in re.split(r"[^\d]+", raw_ver)[:3] if p.isdigit())
        return parts == (0, 5, 10) or (0, 10) <= parts < (0, 18)
    except Exception:
        return False


def ensure_curl_cffi_installed(repo_root: Path | None = None) -> tuple[bool, str]:
    """Eksikse aktif sanal ortam içine curl_cffi paketini pip ile kurar (hata verirse çökmez)."""
    if is_frozen_app():
        return (True, "frozen")
    if is_curl_cffi_available():
        return (True, "already_installed")

    root = (repo_root or get_repo_root()).resolve()
    venv_dir = (root / ".venv").resolve()
    exe_path = Path(sys.executable).resolve()
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix) or venv_dir in exe_path.parents
    if not in_venv:
        return (False, "not_in_venv")

    kwargs: dict[str, object] = {
        "capture_output": True,
        "text": True,
        "timeout": 120,
    }
    if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        res = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--quiet", CURL_CFFI_SPEC],
            **kwargs,  # type: ignore[arg-type]
        )
    except Exception as exc:
        return (False, str(exc))

    if res.returncode == 0:
        importlib.invalidate_caches()
        return (True, "installed")
    detail = (res.stderr or res.stdout or "").strip()
    return (False, detail or f"pip exit code {res.returncode}")


def _get_yt_dlp_version() -> str:
    """yt-dlp çekirdek sürüm numarasını döndürür."""
    try:
        from yt_dlp.version import __version__ as ytdlp_ver
        return str(ytdlp_ver)
    except ImportError:
        repo_root = str(get_repo_root())
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)
        try:
            from yt_dlp.version import __version__ as ytdlp_ver
            return str(ytdlp_ver)
        except Exception:
            return "0.0.0"


def is_frozen_app() -> bool:
    """Uygulamanın PyInstaller ile paketlenmiş çalıştırılabilir dosya olup olmadığını döndürür."""
    return bool(getattr(sys, "frozen", False))


def get_install_mode(repo_root: Path | None = None) -> str:
    """Kurulum kipini döndürür: 'frozen', 'git' veya 'zip'."""
    if is_frozen_app():
        return "frozen"
    root = repo_root or get_repo_root()
    if (root / ".git").exists():
        return "git"
    return "zip"


def get_build_meta_path(repo_root: Path | None = None) -> Path:
    """Taşınabilir kaynak kurulumunun sürüm üstveri dosyası yolunu döndürür."""
    root = repo_root or get_repo_root()
    return root / "gui" / BUILD_META_FILENAME


def load_build_meta(repo_root: Path | None = None) -> dict[str, str]:
    """gui/.build_meta.json içeriğini okur; yoksa veya bozuksa boş sözlük döner."""
    meta_path = get_build_meta_path(repo_root)
    if not meta_path.is_file():
        return {}
    try:
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {}
        return {str(k): str(v) for k, v in raw.items()}
    except (OSError, ValueError, TypeError):
        return {}


def save_build_meta(meta: dict[str, str], repo_root: Path | None = None) -> None:
    """gui/.build_meta.json dosyasına sürüm üstverisini yazar."""
    meta_path = get_build_meta_path(repo_root)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


@dataclass
class UpdateCheckResult:
    """GitHub Releases veya Git güncelleme denetimi sonucu."""

    has_update: bool
    current_version: str
    latest_version: str
    release_url: str
    download_url: str
    notes: str
    status_message: str
    source_type: str = "release"  # "release" | "git"


@dataclass
class UpdateApplyResult:
    """Güncelleme uygulama sonucu."""

    success: bool
    needs_restart: bool
    message: str
    updated_path: str = ""


def parse_version_tuple(tag: str) -> tuple[int, ...]:
    """Sürüm etiketinden sayısal karşılaştırma demeti çıkarır."""
    nums = re.findall(r"\d+", tag or "")
    return tuple(int(n) for n in nums)


def _parse_app_version_from_source(source_text: str) -> str:
    """gui/__init__.py kaynağından APP_VERSION değerini ayıklar."""
    match = re.search(r'^\s*APP_VERSION\s*=\s*["\']([^"\']+)["\']', source_text or "", re.MULTILINE)
    return match.group(1).strip() if match else ""


def _fetch_remote_app_version(
    repo: str,
    ref: str,
    timeout: int = 8,
    opener=None,
) -> str:
    """GitHub ham içeriğinden hedef dalın APP_VERSION numarasını okur."""
    if not repo or not ref:
        return ""
    raw_url = f"https://raw.githubusercontent.com/{repo}/{ref}/gui/__init__.py"
    req = urllib.request.Request(
        raw_url,
        headers={"User-Agent": f"yt-dlp-gui/{APP_VERSION}"},
    )
    try:
        open_fn = opener or urllib.request.urlopen
        with open_fn(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="ignore")
        return _parse_app_version_from_source(text)
    except Exception:
        return ""


def get_current_app_version() -> str:
    """Mevcut GUI ve yt-dlp sürüm bilgisini okunabilir biçimde döndürür."""
    return f"GUI {APP_VERSION} (yt-dlp {_get_yt_dlp_version()})"


def select_platform_asset(assets: list[dict], platform_name: str | None = None) -> str:
    """İşletim sistemine uygun derlenmiş sürüm dosyasının indirme URL'sini seçer."""
    if not isinstance(assets, list):
        return ""

    plat = platform_name or sys.platform
    valid_assets = [
        a for a in assets
        if isinstance(a, dict) and a.get("name") and a.get("browser_download_url")
    ]
    if not valid_assets:
        return ""

    def _find(predicate) -> str:
        for asset in valid_assets:
            name = str(asset["name"]).lower()
            if predicate(name):
                return str(asset["browser_download_url"])
        return ""

    if plat == "win32":
        return (
            _find(lambda n: "gui" in n and n.endswith(".exe"))
            or _find(lambda n: n.endswith(".exe"))
            or _find(lambda n: "win" in n and n.endswith(".zip"))
        )
    if plat == "darwin":
        return (
            _find(lambda n: "gui" in n and ("mac" in n or "darwin" in n))
            or _find(lambda n: "mac" in n or "darwin" in n)
        )
    # Linux ve diğer Unix benzeri sistemler
    return (
        _find(lambda n: "gui" in n and ("linux" in n or not n.endswith((".exe", ".zip", ".dmg"))))
        or _find(lambda n: "linux" in n)
        or ""
    )


def check_for_updates(
    repo: str = FORK_REPO,
    timeout: int = 8,
    opener=None,
) -> UpdateCheckResult:
    """Fork'un GitHub Releases sayfasından en son sürümü denetler."""
    api_url = f"https://api.github.com/repos/{repo}/releases/latest"
    fallback_url = f"https://github.com/{repo}/releases"
    ytdlp_ver = _get_yt_dlp_version()

    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": f"yt-dlp-gui/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )

    try:
        open_fn = opener or urllib.request.urlopen
        with open_fn(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return UpdateCheckResult(
                has_update=False,
                current_version=get_current_app_version(),
                latest_version="",
                release_url=fallback_url or RELEASES_URL,
                download_url="",
                notes="",
                status_message="Henüz yayınlanmış bir sürüm bulunamadı.",
                source_type="release",
            )
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=fallback_url or RELEASES_URL,
            download_url="",
            notes="",
            status_message=f"Güncelleme sunucusu yanıt vermedi (HTTP {exc.code}).",
            source_type="release",
        )
    except Exception:
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=fallback_url or RELEASES_URL,
            download_url="",
            notes="",
            status_message="Güncelleme sunucusuna ulaşılamadı. İnternet bağlantınızı kontrol edin.",
            source_type="release",
        )

    tag = str(payload.get("tag_name") or payload.get("name") or "").strip()
    release_url = str(payload.get("html_url") or fallback_url)
    download_url = select_platform_asset(payload.get("assets") or [])
    notes = str(payload.get("body") or "").strip()

    latest_tuple = parse_version_tuple(tag)
    if not latest_tuple:
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version=tag,
            release_url=release_url,
            download_url=download_url,
            notes=notes,
            status_message="Sürüm etiketi okunamadı; lütfen sürüm sayfasını kontrol edin.",
            source_type="release",
        )

    # Tarih tabanlı yt-dlp sürümü (örn. 2026.12.04) vs GUI semantik sürümü (örn. v1.0.1)
    if latest_tuple[0] >= 2000:
        current_cmp = ytdlp_ver
        current_tuple = parse_version_tuple(ytdlp_ver)
    else:
        current_cmp = APP_VERSION
        current_tuple = parse_version_tuple(APP_VERSION)

    has_update = latest_tuple > current_tuple
    if has_update:
        msg = f"Güncelleme var (Mevcut: {current_cmp} → Yeni: {tag})"
    else:
        msg = f"Programınız Güncel (Sürüm {current_cmp})"

    return UpdateCheckResult(
        has_update=has_update,
        current_version=current_cmp,
        latest_version=tag,
        release_url=release_url,
        download_url=download_url,
        notes=notes,
        status_message=msg,
        source_type="release",
    )


def _run_git(args: list[str], cwd: Path, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    """Belirtilen dizinde git komutunu çalıştırır."""
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def check_git_updates(repo_root: Path | None = None, repo: str = FORK_REPO) -> UpdateCheckResult:
    """Kaynak kod kurulumunda fork (origin) üzerindeki yeni commit'leri denetler."""
    root = repo_root or get_repo_root()
    release_url = f"https://github.com/{repo}"

    if shutil.which("git") is None:
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=release_url,
            download_url="",
            notes="",
            status_message="Sistemde git bulunamadığı için kaynak güncellemesi denetlenemedi.",
            source_type="git",
        )

    if not (root / ".git").exists():
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=release_url,
            download_url="",
            notes="",
            status_message="Bu kurulum bir Git deposu değil.",
            source_type="git",
        )

    try:
        fetch_res = _run_git(["fetch", "origin"], root, timeout=30)
    except Exception:
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=release_url,
            download_url="",
            notes="",
            status_message="Güncelleme sunucusuna ulaşılamadı. İnternet bağlantınızı kontrol edin.",
            source_type="git",
        )

    if fetch_res.returncode != 0:
        err = (fetch_res.stderr or fetch_res.stdout or "").strip().splitlines()
        detail = err[0] if err else "bağlantı hatası"
        return UpdateCheckResult(
            has_update=False,
            current_version=get_current_app_version(),
            latest_version="",
            release_url=release_url,
            download_url="",
            notes="",
            status_message=f"Güncelleme denetlenemedi: {detail}",
            source_type="git",
        )

    branch_res = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    branch = branch_res.stdout.strip() if branch_res.returncode == 0 and branch_res.stdout.strip() else "master"

    upstream_res = _run_git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], root)
    remote_ref = upstream_res.stdout.strip() if upstream_res.returncode == 0 and upstream_res.stdout.strip() else f"origin/{branch}"

    local_hash_res = _run_git(["rev-parse", "--short", "HEAD"], root)
    remote_hash_res = _run_git(["rev-parse", "--short", remote_ref], root)
    local_hash = local_hash_res.stdout.strip() if local_hash_res.returncode == 0 else "?"
    remote_hash = remote_hash_res.stdout.strip() if remote_hash_res.returncode == 0 else "?"

    count_res = _run_git(["rev-list", "--count", f"HEAD..{remote_ref}"], root)
    if count_res.returncode != 0:
        return UpdateCheckResult(
            has_update=False,
            current_version=local_hash,
            latest_version=remote_hash,
            release_url=release_url,
            download_url="",
            notes="",
            status_message=f"Uzak dal ({remote_ref}) karşılaştırılamadı.",
            source_type="git",
        )

    try:
        behind_count = int(count_res.stdout.strip() or "0")
    except ValueError:
        behind_count = 0

    current_ver = APP_VERSION
    if behind_count > 0:
        remote_ver = ""
        try:
            ver_res = _run_git(["show", f"{remote_ref}:gui/__init__.py"], root)
            if ver_res.returncode == 0:
                remote_ver = _parse_app_version_from_source(ver_res.stdout)
        except Exception:
            pass
        if remote_ver and remote_ver != current_ver:
            latest_display = remote_ver
        elif remote_ver:
            latest_display = f"{remote_ver} ({remote_hash})"
        else:
            latest_display = remote_hash
        return UpdateCheckResult(
            has_update=True,
            current_version=current_ver,
            latest_version=latest_display,
            release_url=release_url,
            download_url="",
            notes="",
            status_message=f"Güncelleme var (Mevcut: {current_ver} → Yeni: {latest_display})",
            source_type="git",
        )

    return UpdateCheckResult(
        has_update=False,
        current_version=current_ver,
        latest_version=current_ver,
        release_url=release_url,
        download_url="",
        notes="",
        status_message=f"Programınız Güncel (Sürüm {current_ver})",
        source_type="git",
    )


def apply_git_update(repo_root: Path | None = None, sync_deps: bool = True) -> UpdateApplyResult:
    """Kaynak kod kurulumunu fork (origin) üzerinden fast-forward pull ile günceller."""
    root = repo_root or get_repo_root()
    if shutil.which("git") is None:
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message="Sistemde git komutu bulunamadı.",
        )

    branch_res = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    branch = branch_res.stdout.strip() if branch_res.returncode == 0 and branch_res.stdout.strip() else "master"

    try:
        pull_res = _run_git(["pull", "--ff-only", "origin", branch], root, timeout=45)
    except Exception as exc:
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Güncelleme indirilirken hata oluştu: {exc}",
        )

    if pull_res.returncode != 0:
        detail = (pull_res.stderr or pull_res.stdout or "").strip()
        lower = detail.lower()
        if "local changes" in lower or "overwritten by merge" in lower or "commit your changes" in lower:
            msg = "Yerel değişiklikler bulunduğu için otomatik güncelleme durduruldu. Değişikliklerinizi koruyup elle birleştirin."
        elif "not possible to fast-forward" in lower or "diverging" in lower:
            msg = "Yerel sürüm ile uzak sürüm ayrışmış; veri kaybını önlemek için elle birleştirme gerekiyor."
        else:
            first_line = detail.splitlines()[0] if detail else "bilinmeyen git hatası"
            msg = f"Güncelleme uygulanamadı: {first_line}"
        return UpdateApplyResult(success=False, needs_restart=False, message=msg)

    msg = "Güncelleme tamamlandı. Değişikliklerin geçerli olması için uygulamayı yeniden başlatın."
    if sync_deps:
        ok_cffi, state_cffi = ensure_curl_cffi_installed(root)
        if ok_cffi and state_cffi == "installed":
            msg = f"{msg} (Tarayıcı taklidi paketi curl_cffi de kuruldu.)"

    return UpdateApplyResult(
        success=True,
        needs_restart=True,
        message=msg,
        updated_path=str(root),
    )


def download_release_binary(
    download_url: str,
    dest_path: Path,
    progress_cb: Callable[[float, int, int], None] | None = None,
    timeout: int = 30,
    opener=None,
) -> Path:
    """Release ikilisini akış halinde dest_path konumuna indirir."""
    if not download_url:
        raise ValueError("Geçerli bir indirme bağlantısı yok.")

    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": f"yt-dlp-gui/{APP_VERSION}"},
    )
    open_fn = opener or urllib.request.urlopen
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    try:
        with open_fn(req, timeout=timeout) as resp:
            total_header = resp.headers.get("Content-Length") if hasattr(resp, "headers") and resp.headers else None
            try:
                total_bytes = int(total_header) if total_header else 0
            except ValueError:
                total_bytes = 0

            with open(dest_path, "wb") as out_f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb:
                        pct = (downloaded / total_bytes) * 100.0 if total_bytes > 0 else 0.0
                        progress_cb(min(100.0, pct), downloaded, total_bytes)

        if downloaded <= 0 or not dest_path.is_file() or dest_path.stat().st_size == 0:
            raise IOError("İndirilen dosya boş.")
        return dest_path
    except Exception:
        if dest_path.exists():
            try:
                dest_path.unlink()
            except OSError:
                pass
        raise


def _create_windows_swap_script(current_exe: Path, new_exe: Path, restart: bool = True) -> Path:
    """Windows'ta çalışan exe kapandıktan sonra yeni sürümü yerine taşıyan .bat betiği üretir."""
    fd, raw_path = tempfile.mkstemp(prefix="ytdlp_gui_update_", suffix=".bat")
    os.close(fd)
    bat_path = Path(raw_path)

    launch_line = f'start "" "{current_exe}"\r\n' if restart else ""
    content = (
        "@echo off\r\n"
        "setlocal\r\n"
        "set /a tries=0\r\n"
        ":retry\r\n"
        "ping -n 2 127.0.0.1 >nul\r\n"
        f'move /Y "{new_exe}" "{current_exe}" >nul 2>&1\r\n'
        "if errorlevel 1 (\r\n"
        "  set /a tries+=1\r\n"
        "  if %tries% lss 15 goto retry\r\n"
        "  exit /b 1\r\n"
        ")\r\n"
        f"{launch_line}"
        'del "%~f0" >nul 2>&1\r\n'
    )
    bat_path.write_text(content, encoding="utf-8")
    return bat_path


def apply_binary_update(
    download_url: str,
    current_exe: Path | None = None,
    restart: bool = True,
    progress_cb: Callable[[float, int, int], None] | None = None,
    opener=None,
) -> UpdateApplyResult:
    """Paketlenmiş çalıştırılabilir uygulamayı indirir ve yerinde günceller."""
    target_exe = (current_exe or Path(sys.executable)).resolve()
    target_dir = target_exe.parent

    if not os.access(target_dir, os.W_OK):
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Uygulama klasörüne yazma izni yok: {target_dir}",
        )

    suffix = ".new.exe" if sys.platform == "win32" else ".new"
    temp_path = target_dir / f"{target_exe.name}{suffix}"

    try:
        download_release_binary(
            download_url,
            temp_path,
            progress_cb=progress_cb,
            opener=opener,
        )
    except Exception as exc:
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Yeni sürüm indirilemedi: {exc}",
        )

    if sys.platform == "win32":
        bat_path = _create_windows_swap_script(target_exe, temp_path, restart=restart)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            ["cmd", "/c", str(bat_path)],
            cwd=str(target_dir),
            creationflags=creationflags,
            close_fds=True,
        )
        return UpdateApplyResult(
            success=True,
            needs_restart=True,
            message="Yeni sürüm indirildi. Uygulama kapanınca güncelleme tamamlanacaktır.",
            updated_path=str(target_exe),
        )

    try:
        os.chmod(temp_path, 0o755)
        os.replace(temp_path, target_exe)
    except Exception as exc:
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Yeni sürüm yerine taşınamadı: {exc}",
        )

    if restart:
        subprocess.Popen(
            [str(target_exe)],
            cwd=str(target_dir),
            start_new_session=True,
            close_fds=True,
        )

    return UpdateApplyResult(
        success=True,
        needs_restart=True,
        message="Güncelleme tamamlandı." + (" Uygulama yeniden başlatılıyor..." if restart else ""),
        updated_path=str(target_exe),
    )


def check_fork_branch_updates(
    repo: str = FORK_REPO,
    branch: str = "master",
    repo_root: Path | None = None,
    timeout: int = 10,
    opener=None,
) -> UpdateCheckResult:
    """Git kurulu olmayan taşınabilir Python kurulumlarında fork dalındaki son commit'i denetler."""
    root = repo_root or get_repo_root()
    meta = load_build_meta(root)
    target_repo = meta.get("fork_repo") or repo
    target_branch = meta.get("branch") or branch
    local_sha = meta.get("commit", "").strip()

    api_url = f"https://api.github.com/repos/{target_repo}/commits/{target_branch}"
    archive_url = f"https://github.com/{target_repo}/archive/refs/heads/{target_branch}.zip"
    repo_url = f"https://github.com/{target_repo}"

    req = urllib.request.Request(
        api_url,
        headers={
            "User-Agent": f"yt-dlp-gui/{APP_VERSION}",
            "Accept": "application/vnd.github+json",
        },
    )

    try:
        open_fn = opener or urllib.request.urlopen
        with open_fn(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return UpdateCheckResult(
            has_update=False,
            current_version=local_sha[:7] if local_sha else "bilinmiyor",
            latest_version="",
            release_url=repo_url,
            download_url="",
            notes="",
            status_message=f"Güncelleme denetlenemedi (HTTP {exc.code}).",
            source_type="zip",
        )
    except Exception:
        return UpdateCheckResult(
            has_update=False,
            current_version=local_sha[:7] if local_sha else "bilinmiyor",
            latest_version="",
            release_url=repo_url,
            download_url="",
            notes="",
            status_message="Güncelleme sunucusuna ulaşılamadı. İnternet bağlantınızı kontrol edin.",
            source_type="zip",
        )

    remote_sha = str(payload.get("sha") or "").strip()
    if not remote_sha:
        return UpdateCheckResult(
            has_update=False,
            current_version=local_sha[:7] if local_sha else "bilinmiyor",
            latest_version="",
            release_url=repo_url,
            download_url="",
            notes="",
            status_message="Uzak sürüm bilgisi okunamadı.",
            source_type="zip",
        )

    short_remote = remote_sha[:7]
    has_update = bool(remote_sha and remote_sha != local_sha)
    current_ver = APP_VERSION

    if has_update:
        remote_ver = _fetch_remote_app_version(
            target_repo,
            remote_sha,
            timeout=timeout,
            opener=opener,
        )
        if not remote_ver:
            commit_obj = payload.get("commit") if isinstance(payload.get("commit"), dict) else {}
            commit_msg = str(commit_obj.get("message") or "")
            m = re.search(r"\bv(\d+\.\d+\.\d+)\b", commit_msg)
            if m:
                remote_ver = m.group(1)
        if remote_ver and remote_ver != current_ver:
            latest_display = remote_ver
        elif remote_ver:
            latest_display = f"{remote_ver} ({short_remote})"
        else:
            latest_display = short_remote
        msg = f"Güncelleme var (Mevcut: {current_ver} → Yeni: {latest_display})"
    else:
        latest_display = current_ver
        msg = f"Programınız Güncel (Sürüm {current_ver})"

    return UpdateCheckResult(
        has_update=has_update,
        current_version=current_ver,
        latest_version=latest_display,
        release_url=repo_url,
        download_url=archive_url,
        notes=remote_sha,
        status_message=msg,
        source_type="zip",
    )


def apply_zip_source_update(
    download_url: str,
    target_root: Path | None = None,
    new_commit: str = "",
    repo: str = FORK_REPO,
    branch: str = "master",
    progress_cb: Callable[[float, int, int], None] | None = None,
    opener=None,
    sync_deps: bool = True,
) -> UpdateApplyResult:
    """Git olmayan Python kurulumunu fork ZIP arşivi indirerek yerinde günceller."""
    root = (target_root or get_repo_root()).resolve()
    if not os.access(root, os.W_OK):
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Kurulum klasörüne yazma izni yok: {root}",
        )

    fd, raw_tmp = tempfile.mkstemp(prefix="ytdlp_gui_src_", suffix=".zip")
    os.close(fd)
    tmp_zip = Path(raw_tmp)

    try:
        download_release_binary(
            download_url,
            tmp_zip,
            progress_cb=progress_cb,
            timeout=60,
            opener=opener,
        )

        allowed_top = {
            "pyproject.toml",
            "LICENSE",
            "README.md",
            "README.yt-dlp.md",
            "CHANGELOG.gui.md",
            "supportedsites.md",
        }
        with zipfile.ZipFile(tmp_zip, "r") as zf:
            members = zf.infolist()
            if not members:
                return UpdateApplyResult(
                    success=False,
                    needs_restart=False,
                    message="İndirilen güncelleme arşivi boş.",
                )

            for info in members:
                if info.is_dir():
                    continue
                parts = Path(info.filename).parts
                if len(parts) < 2:
                    continue
                # Güvenlik: yol atlama (path traversal) engeli
                if any(part in ("..", "") for part in parts) or Path(info.filename).is_absolute():
                    return UpdateApplyResult(
                        success=False,
                        needs_restart=False,
                        message="Güvenlik nedeniyle geçersiz arşiv yolu reddedildi.",
                    )

                rel_parts = parts[1:]  # İlk kök klasörü (örn. yt-dlp-master/) atla
                rel_path = Path(*rel_parts)
                top = rel_parts[0]

                if top == "yt_dlp" or top == "gui":
                    pass
                elif len(rel_parts) == 1 and top in allowed_top:
                    pass
                else:
                    continue

                # Kullanıcının mevcut config.json, history.json ve .venv dosyalarını koru
                if rel_parts in (("gui", "config.json"), ("gui", "history.json")) or top == ".venv":
                    continue

                dest_file = (root / rel_path).resolve()
                try:
                    dest_file.relative_to(root)
                except ValueError:
                    return UpdateApplyResult(
                        success=False,
                        needs_restart=False,
                        message="Güvenlik nedeniyle hedef klasör dışına yazma engellendi.",
                    )

                dest_file.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(dest_file, "wb") as dst:
                    shutil.copyfileobj(src, dst)

        save_build_meta(
            {
                "fork_repo": repo,
                "branch": branch,
                "commit": new_commit,
            },
            repo_root=root,
        )
    except Exception as exc:
        return UpdateApplyResult(
            success=False,
            needs_restart=False,
            message=f"Güncelleme uygulanamadı: {exc}",
        )
    finally:
        if tmp_zip.exists():
            try:
                tmp_zip.unlink()
            except OSError:
                pass

    msg = "Güncelleme tamamlandı. Değişikliklerin geçerli olması için uygulamayı yeniden başlatın."
    if sync_deps and opener is None:
        ok_cffi, state_cffi = ensure_curl_cffi_installed(root)
        if ok_cffi and state_cffi == "installed":
            msg = f"{msg} (Tarayıcı taklidi paketi curl_cffi de kuruldu.)"

    return UpdateApplyResult(
        success=True,
        needs_restart=True,
        message=msg,
        updated_path=str(root),
    )


def check_and_update(
    auto_apply: bool = True,
    restart: bool = True,
    repo: str = FORK_REPO,
    progress_cb: Callable[[float, int, int], None] | None = None,
    log_cb: Callable[[str], None] | None = None,
) -> tuple[UpdateCheckResult, UpdateApplyResult | None]:
    """Çalışma kipine göre fork üzerinden güncelleme denetler ve isterse uygular."""
    mode = get_install_mode()
    if mode == "frozen":
        check_res = check_for_updates(repo=repo)
        if log_cb:
            log_cb(check_res.status_message)
        if check_res.has_update and check_res.download_url and auto_apply:
            apply_res = apply_binary_update(
                check_res.download_url,
                restart=restart,
                progress_cb=progress_cb,
            )
            if log_cb:
                log_cb(apply_res.message)
            return check_res, apply_res
        return check_res, None

    if mode == "git":
        check_res = check_git_updates(repo=repo)
        if log_cb:
            log_cb(check_res.status_message)
        if check_res.has_update and auto_apply:
            apply_res = apply_git_update()
            if log_cb:
                log_cb(apply_res.message)
            return check_res, apply_res
        return check_res, None

    check_res = check_fork_branch_updates(repo=repo)
    if log_cb:
        log_cb(check_res.status_message)
    if check_res.has_update and check_res.download_url and auto_apply:
        apply_res = apply_zip_source_update(
            check_res.download_url,
            new_commit=check_res.notes,
            repo=repo,
            progress_cb=progress_cb,
        )
        if log_cb:
            log_cb(apply_res.message)
        return check_res, apply_res
    return check_res, None
