"""Taşınabilir yapılandırma, FFmpeg keşfi ve işletim sistemi yardımcıları."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

CONFIG_FILENAME = "config.json"
APP_DIR_NAME = "yt-dlp-gui"


def get_app_dir() -> Path:
    """Uygulama dizinini döndürür (PyInstaller ise exe yanı, değilse gui/)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_repo_root() -> Path:
    """Kaynak koddan çalıştırıldığında yt-dlp depo kökünü döndürür."""
    return Path(__file__).resolve().parent.parent


def get_default_download_dir() -> Path:
    """Varsayılan indirme klasörünü döndürür."""
    downloads = Path.home() / "Downloads"
    if downloads.is_dir():
        return downloads
    return Path.home()


def _is_dir_writable(directory: Path) -> bool:
    """Dizine geçici dosya açıp silerek yazma izni olup olmadığını sınar."""
    if not directory.is_dir():
        return False
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix=".ytdlp_gui_probe_", delete=True):
            return True
    except OSError:
        return False


def get_user_config_dir() -> Path:
    """Platform standardına uygun kullanıcı yapılandırma dizinini döndürür."""
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else Path.home() / ".config"
    return base / APP_DIR_NAME


def get_config_path() -> Path:
    """Taşınabilir öncelikli yapılandırma dosyası yolunu belirler.

    Uygulama dizini yazılabilirse config.json orada tutulur; aksi halde
    kullanıcı profilindeki standart yapılandırma dizinine düşer.
    """
    app_dir = get_app_dir()
    if _is_dir_writable(app_dir):
        return app_dir / CONFIG_FILENAME
    return get_user_config_dir() / CONFIG_FILENAME


VALID_BROWSERS = ("none", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "file")
VALID_THEMES = ("light", "dark")
VALID_FILENAME_TEMPLATES = ("title", "uploader_title", "date_title", "index_title")


@dataclass
class AppConfig:
    """Kullanıcı arayüzü kalıcı tercihleri."""

    download_dir: str = ""
    mode: str = "video"
    video_quality: str = "best"
    video_format: str = "mp4"
    audio_format: str = "mp3"
    show_log: bool = False
    window_geometry: str = ""
    download_playlist: bool = False
    download_subs: bool = False
    sub_langs: str = "tr,en"
    embed_subs: bool = True
    embed_metadata: bool = False
    sponsorblock: bool = False
    cookies_browser: str = "none"
    cookies_file: str = ""
    show_advanced: bool = False
    overwrite_existing: bool = False
    language: str = ""
    theme: str = "light"
    create_subfolder: bool = True
    filename_template: str = "title"
    split_chapters: bool = False
    rate_limit: str = ""
    proxy: str = ""
    notify_on_complete: bool = True
    live_from_start: bool = False

    def normalized(self) -> "AppConfig":
        """Geçersiz veya eksik alanları güvenli varsayılanlarla düzeltir."""
        download_dir = self.download_dir or str(get_default_download_dir())
        mode = self.mode if self.mode in ("video", "audio", "subs_only") else "video"
        video_quality = (
            self.video_quality
            if self.video_quality == "best" or (isinstance(self.video_quality, str) and self.video_quality.isdigit())
            else "best"
        )
        video_format = self.video_format if self.video_format in ("mp4", "mkv", "webm", "original") else "mp4"
        audio_format = self.audio_format if self.audio_format in ("mp3", "m4a", "opus", "wav", "flac") else "mp3"
        sub_langs = (self.sub_langs or "tr,en").strip() or "tr,en"
        cookies_browser = self.cookies_browser if self.cookies_browser in VALID_BROWSERS else "none"
        cookies_file = (self.cookies_file or "").strip() if isinstance(self.cookies_file, str) else ""
        raw_lang = (self.language or "").strip().lower()
        language = (
            raw_lang
            if raw_lang in ("tr", "en", "de", "fr", "ar", "ru", "fa", "el", "it", "es", "az", "pt", "zh", "ja", "hi")
            else ""
        )
        theme = self.theme if self.theme in VALID_THEMES else "light"
        filename_template = (
            self.filename_template if self.filename_template in VALID_FILENAME_TEMPLATES else "title"
        )
        rate_limit = (self.rate_limit or "").strip() if isinstance(self.rate_limit, str) else ""
        proxy = (self.proxy or "").strip() if isinstance(self.proxy, str) else ""
        return AppConfig(
            download_dir=download_dir,
            mode=mode,
            video_quality=video_quality,
            video_format=video_format,
            audio_format=audio_format,
            show_log=bool(self.show_log),
            window_geometry=self.window_geometry if isinstance(self.window_geometry, str) else "",
            download_playlist=bool(self.download_playlist),
            download_subs=bool(self.download_subs),
            sub_langs=sub_langs,
            embed_subs=bool(self.embed_subs),
            embed_metadata=bool(self.embed_metadata),
            sponsorblock=bool(self.sponsorblock),
            cookies_browser=cookies_browser,
            cookies_file=cookies_file,
            show_advanced=bool(self.show_advanced),
            overwrite_existing=bool(self.overwrite_existing),
            language=language,
            theme=theme,
            create_subfolder=bool(self.create_subfolder),
            filename_template=filename_template,
            split_chapters=bool(self.split_chapters),
            rate_limit=rate_limit,
            proxy=proxy,
            notify_on_complete=bool(self.notify_on_complete),
            live_from_start=bool(self.live_from_start),
        )


def load_config(config_path: Path | None = None) -> AppConfig:
    """Yapılandırmayı diskten okur; hata durumunda varsayılanları döndürür."""
    path = config_path or get_config_path()
    if not path.is_file():
        return AppConfig().normalized()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppConfig().normalized()
        return AppConfig(
            download_dir=str(raw.get("download_dir", "")),
            mode=str(raw.get("mode", "video")),
            video_quality=str(raw.get("video_quality", "best")),
            video_format=str(raw.get("video_format", "mp4")),
            audio_format=str(raw.get("audio_format", "mp3")),
            show_log=bool(raw.get("show_log", False)),
            window_geometry=str(raw.get("window_geometry", "")),
            download_playlist=bool(raw.get("download_playlist", False)),
            download_subs=bool(raw.get("download_subs", False)),
            sub_langs=str(raw.get("sub_langs", "tr,en")),
            embed_subs=bool(raw.get("embed_subs", True)),
            embed_metadata=bool(raw.get("embed_metadata", False)),
            sponsorblock=bool(raw.get("sponsorblock", False)),
            cookies_browser=str(raw.get("cookies_browser", "none")),
            cookies_file=str(raw.get("cookies_file", "")),
            show_advanced=bool(raw.get("show_advanced", False)),
            overwrite_existing=bool(raw.get("overwrite_existing", False)),
            language=str(raw.get("language", "")),
            theme=str(raw.get("theme", "light")),
            create_subfolder=bool(raw.get("create_subfolder", True)),
            filename_template=str(raw.get("filename_template", "title")),
            split_chapters=bool(raw.get("split_chapters", False)),
            rate_limit=str(raw.get("rate_limit", "")),
            proxy=str(raw.get("proxy", "")),
            notify_on_complete=bool(raw.get("notify_on_complete", True)),
            live_from_start=bool(raw.get("live_from_start", False)),
        ).normalized()
    except (OSError, ValueError, TypeError):
        return AppConfig().normalized()


def save_config(cfg: AppConfig, config_path: Path | None = None) -> bool:
    """Yapılandırmayı diske kaydeder; yazma hatasında sessizce False döner."""
    path = config_path or get_config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(asdict(cfg.normalized()), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False


def find_ffmpeg() -> Path | None:
    """Taşınabilir konumlar ve sistem PATH üzerinde ffmpeg ikilisini arar."""
    exe_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    candidate_dirs: list[Path] = []

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        mei_path = Path(meipass)
        candidate_dirs.extend([mei_path, mei_path / "ffmpeg", mei_path / "bin"])

    app_dir = get_app_dir()
    candidate_dirs.extend([
        app_dir,
        app_dir / "ffmpeg",
        app_dir / "bin",
        get_repo_root(),
        get_repo_root() / "ffmpeg",
        get_repo_root() / "bin",
    ])

    seen: set[Path] = set()
    for directory in candidate_dirs:
        if directory in seen:
            continue
        seen.add(directory)
        candidate = directory / exe_name
        if candidate.is_file():
            return candidate

    which_path = shutil.which("ffmpeg")
    if which_path:
        return Path(which_path)
    return None


def open_folder(path: str | Path) -> tuple[bool, str]:
    """Verilen klasörü işletim sisteminin dosya yöneticisinde açar."""
    target = Path(path)
    if not target.exists():
        return False, "Klasör bulunamadı."
    if not target.is_dir():
        target = target.parent

    try:
        if sys.platform == "win32":
            os.startfile(str(target))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return True, ""
    except Exception as exc:
        return False, f"Klasör açılamadı: {exc}"
