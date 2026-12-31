"""yt-dlp bilgi çekme ve medya indirme arka uç modülü."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import threading
import time
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from gui.config import get_repo_root
from gui.subtitle_translate import pick_best_source_srt, pick_fallback_orig_lang


def _ensure_yt_dlp_importable() -> None:
    """Kaynak koddan çalışırken depo kökünü sys.path'e ekler."""
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        repo_root = str(get_repo_root())
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)


_ensure_yt_dlp_importable()

from yt_dlp import YoutubeDL  # noqa: E402
from yt_dlp.postprocessor.metadataparser import MetadataParserPP  # noqa: E402
from yt_dlp.utils import DownloadCancelled, download_range_func  # noqa: E402

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
STANDARD_HEIGHTS = [2160, 1440, 1080, 720, 480, 360]
MP4_COMPAT_FORMAT_SORT = ["vcodec:h264", "lang", "quality", "res", "fps", "hdr:12", "acodec:aac"]
LANGUAGE_DISPLAY_NAMES: dict[str, str] = {
    "tr": "Türkçe",
    "en": "İngilizce",
    "de": "Almanca",
    "fr": "Fransızca",
    "es": "İspanyolca",
    "ar": "Arapça",
    "ru": "Rusça",
    "it": "İtalyanca",
    "pt": "Portekizce",
    "ja": "Japonca",
    "ko": "Korece",
    "zh": "Çince",
    "hi": "Hintçe",
    "az": "Azerbaycan Türkçesi",
    "nl": "Felemenkçe",
    "pl": "Lehçe",
    "uk": "Ukraynaca",
    "id": "Endonezce",
    "vi": "Vietnamca",
    "fa": "Farsça",
}


class UserCancelledError(DownloadCancelled):
    """Kullanıcı tarafından iptal edilen işlemler için özel hata."""


@dataclass
class QualityOption:
    """Belirli bir video çözünürlüğü için mevcut akış özeti."""

    height: int
    fps: int | None = None
    estimated_bytes: int | None = None
    exts: list[str] = field(default_factory=list)
    label: str = ""


@dataclass
class PlaylistItem:
    """Oynatma listesindeki tek bir video öğesinin özeti."""

    index: int
    title: str
    duration_str: str = ""
    video_id: str = ""


@dataclass
class AudioTrack:
    """Medyadaki bir seslendirme / dublaj kanalı özeti."""

    code: str
    label: str
    is_original: bool = False
    is_default: bool = False


@dataclass
class SubtitleTrack:
    """Medyadaki bir altyazı dili özeti (manuel veya otomatik)."""

    code: str
    label: str
    is_auto: bool = False
    is_original: bool = False


@dataclass
class VideoInfo:
    """Ayrıştırılmış temel video/medya önizleme bilgileri."""

    url: str
    title: str
    uploader: str
    duration_str: str
    heights: list[int] = field(default_factory=list)
    is_playlist: bool = False
    playlist_count: int | None = None
    quality_options: list[QualityOption] = field(default_factory=list)
    audio_exts: list[str] = field(default_factory=list)
    best_audio_bytes: int | None = None
    best_video_bytes: int | None = None
    formats_summary: str = ""
    playlist_entries: list[PlaylistItem] = field(default_factory=list)
    audio_tracks: list[AudioTrack] = field(default_factory=list)
    subtitle_tracks: list[SubtitleTrack] = field(default_factory=list)
    thumbnail_url: str = ""
    chapters_count: int = 0
    is_live: bool = False


@dataclass
class DownloadRequest:
    """Kullanıcının başlattığı indirme isteği parametreleri."""

    url: str
    output_dir: str
    mode: str = "video"  # "video" | "audio" | "subs_only"
    video_quality: str = "best"  # "best" veya "2160", "1080", "720", ...
    video_format: str = "mp4"  # "mp4" | "mkv" | "webm" | "original"
    audio_format: str = "mp3"  # "mp3" | "m4a" | "opus" | "wav" | "flac"
    ffmpeg_location: str | None = None
    download_playlist: bool = False
    playlist_items: str = ""
    download_subs: bool = False
    sub_langs: str = "tr,en"
    embed_subs: bool = True
    time_start: str = ""
    time_end: str = ""
    embed_metadata: bool = False
    sponsorblock: bool = False
    cookies_browser: str = "none"
    cookies_file: str = ""
    download_archive: str | None = None
    audio_language: str = "auto"
    audio_languages: list[str] = field(default_factory=list)
    overwrite_existing: bool = False
    split_chapters: bool = False
    create_subfolder: bool = True
    filename_template: str = "title"
    rate_limit: str = ""
    proxy: str = ""
    js_runtime: tuple[str, str] | None = None
    live_from_start: bool = False


class GuiLogger:
    """yt-dlp çıktılarını arayüz günlüğüne ileten günlükleyici."""

    def __init__(self, log_cb: Callable[[str], None] | None) -> None:
        self._log_cb = log_cb

    def _emit(self, prefix: str, msg: Any) -> None:
        if not self._log_cb:
            return
        cleaned = strip_ansi(str(msg)).strip()
        if cleaned:
            self._log_cb(f"{prefix}{cleaned}" if prefix else cleaned)

    def debug(self, msg: Any) -> None:
        text = strip_ansi(str(msg))
        if text.startswith("[debug] "):
            return
        self._emit("", text)

    def info(self, msg: Any) -> None:
        self._emit("", msg)

    def warning(self, msg: Any) -> None:
        self._emit("UYARI: ", msg)

    def error(self, msg: Any) -> None:
        self._emit("HATA: ", msg)


def strip_ansi(text: str) -> str:
    """Metindeki ANSI renk/biçim kaçış dizilerini temizler."""
    return ANSI_RE.sub("", text or "")


def format_duration(seconds: int | float | None) -> str:
    """Saniye cinsinden süreyi SS:DD:SS veya DD:SS biçimine çevirir."""
    if seconds is None:
        return "Bilinmiyor"
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return "Bilinmiyor"
    if total < 0:
        return "Bilinmiyor"
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_bytes(num: int | float | None) -> str:
    """Bayt boyutunu okunabilir birime dönüştürür."""
    if num is None:
        return "?"
    try:
        value = float(num)
    except (TypeError, ValueError):
        return "?"
    if value < 0:
        return "?"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024.0
    return "?"


def translate_error(exc: Exception) -> str:
    """Sık karşılaşılan yt-dlp hatalarını anlaşılır Türkçe mesajlara dönüştürür."""
    if isinstance(exc, (UserCancelledError, DownloadCancelled)):
        return "İşlem kullanıcı tarafından iptal edildi."

    msg = strip_ansi(str(exc)).strip()
    lower = msg.lower()

    if "unsupported url" in lower:
        return "Bu bağlantı veya site desteklenmiyor. Geçerli bir medya bağlantısı girin."
    if "is not a valid url" in lower:
        return "Geçersiz bağlantı biçimi. Lütfen http:// veya https:// ile başlayan bir adres girin."
    if "private video" in lower:
        return "Bu video gizli olduğu için erişilemiyor."
    if "video unavailable" in lower or "unavailable" in lower:
        return "Video bulunamadı veya kaldırılmış olabilir."
    if "sign in to confirm your age" in lower or "age-restricted" in lower:
        return "Bu içerik yaş sınırı veya oturum açma gerektiriyor."
    if "not a bot" in lower or "sign in to confirm" in lower:
        return (
            "YouTube bot doğrulaması istiyor. Çerez seçeneğinden 'Firefox' veya "
            "eklentiyle dışa aktarılmış bir 'cookies.txt Dosyası' seçip tekrar deneyin."
        )
    if (
        "could not copy" in lower
        or "cookie database" in lower
        or "failed to decrypt" in lower
        or "app-bound" in lower
    ):
        return (
            "Tarayıcı çerez veritabanı okunamadı (tarayıcı açık olabilir veya Windows şifrelemesi engelliyor olabilir). "
            "Tarayıcıyı tamamen kapatıp tekrar deneyin, 'Firefox' seçin veya 'cookies.txt Dosyası' kullanın."
        )
    if "ffmpeg" in lower and ("not found" in lower or "installed" in lower):
        return "Bu işlem için FFmpeg gerekli ancak bulunamadı. Lütfen FFmpeg ekleyin."
    if any(k in lower for k in ("timed out", "connection", "name resolution", "getaddrinfo", "network")):
        return "Ağ bağlantısı hatası oluştu. İnternet bağlantınızı kontrol edip tekrar deneyin."
    if "http error 403" in lower or "403: forbidden" in lower:
        return "Sunucu erişimi reddetti (HTTP 403). Bağlantı süresi dolmuş veya engellenmiş olabilir."
    if "http error 429" in lower or "too many requests" in lower:
        return "YouTube hız sınırına (HTTP 429) takıldı. Birkaç saniye bekleyip tekrar deneyin."
    if "http error 404" in lower:
        return "İçerik sunucuda bulunamadı (HTTP 404)."
    if "permission denied" in lower or "read-only" in lower:
        return "Hedef klasöre yazma izni yok. Başka bir klasör seçin."

    first_line = msg.splitlines()[0] if msg else exc.__class__.__name__
    return f"İşlem başarısız oldu: {first_line}"


def _estimate_format_bytes(fmt: dict[str, Any], duration: int | float | None) -> int | None:
    """Akış boyutunu doğrudan alanlardan veya bit hızı × süreden tahmin eder."""
    size = fmt.get("filesize") or fmt.get("filesize_approx")
    if isinstance(size, (int, float)) and size > 0:
        return int(size)
    tbr = fmt.get("tbr")
    if isinstance(tbr, (int, float)) and tbr > 0 and isinstance(duration, (int, float)) and duration > 0:
        return int(tbr * duration * 125)
    return None


def build_quality_label(
    height: int,
    fps: int | None = None,
    estimated_bytes: int | None = None,
) -> str:
    """Kalite açılır listesi için okunabilir çözünürlük, FPS ve boyut etiketi üretir."""
    named_heights = {
        2160: "2160p (4K)",
        1440: "1440p (2K)",
        1080: "1080p (Full HD)",
        720: "720p (HD)",
    }
    parts = [named_heights.get(height, f"{height}p")]
    if fps is not None and fps >= 24:
        parts.append(f"{fps}fps")
    if estimated_bytes is not None and estimated_bytes > 0:
        parts.append(f"~{format_bytes(estimated_bytes)}")
    return " · ".join(parts)


def _sanitize_lang_code(code: str) -> str:
    """yt-dlp format filtresi için dil kodunu güvenli karakterlerle temizler."""
    return re.sub(r"[^A-Za-z0-9_-]", "", (code or "").strip())


def _extract_audio_tracks(formats: list[dict[str, Any]]) -> list[AudioTrack]:
    """Mevcut akışlardan benzersiz seslendirme/dublaj dillerini çıkarır ve sıralar."""
    audio_only = [
        f
        for f in formats
        if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")
    ]
    candidates = audio_only if any(f.get("language") for f in audio_only) else [
        f for f in formats if f.get("acodec") not in (None, "none") and f.get("language")
    ]

    grouped: dict[str, dict[str, Any]] = {}
    for fmt in candidates:
        code = str(fmt.get("language") or "").strip()
        if not code:
            continue
        pref_raw = fmt.get("language_preference")
        pref = int(pref_raw) if isinstance(pref_raw, (int, float)) else 0
        note = str(fmt.get("format_note") or "").strip()
        note_lower = note.lower()
        is_orig = pref >= 10 or "original" in note_lower
        is_def = pref >= 5 or "(default)" in note_lower or note_lower == "default"

        entry = grouped.setdefault(
            code,
            {"is_original": False, "is_default": False, "note": ""},
        )
        entry["is_original"] = entry["is_original"] or is_orig
        entry["is_default"] = entry["is_default"] or is_def
        if note and not entry["note"]:
            entry["note"] = note

    tracks: list[AudioTrack] = []
    for code, meta in grouped.items():
        base = code.split("-", 1)[0].lower()
        name = LANGUAGE_DISPLAY_NAMES.get(code.lower()) or LANGUAGE_DISPLAY_NAMES.get(base)
        if not name and meta["note"]:
            cleaned_note = meta["note"].split(",", 1)[0].replace("original", "").replace("(default)", "").strip()
            if cleaned_note and cleaned_note.lower() not in ("low", "medium", "high"):
                name = cleaned_note
        base_label = f"{name} ({code})" if name else code.upper()
        if meta["is_original"]:
            label = f"{base_label} · Orijinal"
        elif meta["is_default"]:
            label = f"{base_label} · Varsayılan"
        else:
            label = base_label
        tracks.append(
            AudioTrack(
                code=code,
                label=label,
                is_original=bool(meta["is_original"]),
                is_default=bool(meta["is_default"]),
            )
        )

    def _sort_key(t: AudioTrack) -> tuple[int, int, int, str]:
        return (
            0 if t.is_original else 1,
            0 if t.is_default else 1,
            0 if t.code.lower().startswith("tr") else (1 if t.code.lower().startswith("en") else 2),
            t.code.lower(),
        )

    tracks.sort(key=_sort_key)
    return tracks


def _resolve_subtitle_display_name(code: str, items: list[Any]) -> str:
    """Altyazı dil kodu ve yt-dlp öğelerinden okunabilir dil adı üretir."""
    code_lower = code.lower()
    base = code_lower.split("-", 1)[0]
    name = LANGUAGE_DISPLAY_NAMES.get(code_lower) or LANGUAGE_DISPLAY_NAMES.get(base)
    if not name:
        for item in items:
            if not isinstance(item, dict):
                continue
            raw_name = str(item.get("name") or "").strip()
            if not raw_name:
                continue
            cleaned = re.sub(r"\s*\([^)]*original[^)]*\)", "", raw_name, flags=re.IGNORECASE)
            cleaned = re.sub(r"\s*-\s*auto-generated.*$", "", cleaned, flags=re.IGNORECASE).strip()
            if cleaned and cleaned.lower() != code_lower:
                name = cleaned
                break
    return f"{name} ({code})" if name else code.upper()


def _extract_subtitle_tracks(
    subtitles: dict[str, Any] | None,
    automatic_captions: dict[str, Any] | None,
) -> list[SubtitleTrack]:
    """Manuel ve otomatik altyazı dillerini tekilleştirip öncelik sırasına göre listeler."""
    tracks: list[SubtitleTrack] = []
    seen_codes: set[str] = set()

    if isinstance(subtitles, dict):
        for raw_code, raw_items in subtitles.items():
            code = str(raw_code or "").strip()
            code_lower = code.lower()
            if not code or code_lower == "live_chat" or code_lower.startswith("live_chat"):
                continue
            if code in seen_codes:
                continue
            seen_codes.add(code)
            items = list(raw_items) if isinstance(raw_items, list) else []
            label = _resolve_subtitle_display_name(code, items)
            tracks.append(SubtitleTrack(code=code, label=label, is_auto=False, is_original=False))

    if isinstance(automatic_captions, dict):
        for raw_code, raw_items in automatic_captions.items():
            code = str(raw_code or "").strip()
            code_lower = code.lower()
            if not code or code_lower == "live_chat" or code_lower.startswith("live_chat"):
                continue
            if code in seen_codes:
                continue
            seen_codes.add(code)
            items = list(raw_items) if isinstance(raw_items, list) else []
            is_orig = code_lower.endswith("-orig") or any(
                "original" in str(it.get("name") or "").lower()
                for it in items
                if isinstance(it, dict)
            )
            base_label = _resolve_subtitle_display_name(code, items)
            suffix = " · Oto (Orijinal)" if is_orig else " · Oto"
            tracks.append(
                SubtitleTrack(
                    code=code,
                    label=f"{base_label}{suffix}",
                    is_auto=True,
                    is_original=is_orig,
                )
            )

    def _sort_key(t: SubtitleTrack) -> tuple[int, int, int, str]:
        cl = t.code.lower()
        lang_prio = 0 if (cl in ("tr", "tr-orig") or cl.startswith("tr-")) else (
            1 if (cl in ("en", "en-orig") or cl.startswith("en-")) else 2
        )
        return (
            0 if not t.is_auto else 1,
            0 if (t.is_auto and t.is_original) else 1,
            lang_prio,
            cl,
        )

    tracks.sort(key=_sort_key)
    return tracks


def _build_video_format_selector(
    quality: str,
    video_format: str,
    has_ffmpeg: bool,
    audio_language: str = "auto",
    audio_languages: list[str] | None = None,
) -> str:
    """Video kalitesi, hedef format, FFmpeg ve ses diline göre yt-dlp format seçicisini üretir."""
    h_filter = f"[height<={int(quality)}]" if quality != "best" and quality.isdigit() else ""
    fallback_best = f"b{h_filter}/b" if h_filter else "b"

    if not has_ffmpeg:
        if video_format == "webm":
            return f"b{h_filter}[ext=webm]/{fallback_best}"
        if video_format == "mp4":
            return f"b{h_filter}[ext=mp4]/{fallback_best}"
        return fallback_best

    if video_format == "mp4":
        base_selector = (
            f"bv*{h_filter}[vcodec^=avc1][ext=mp4]+ba[acodec^=mp4a][ext=m4a]/"
            f"bv*{h_filter}[vcodec^=avc1]+ba[acodec^=mp4a]/"
            f"bv*{h_filter}[ext=mp4]+ba[ext=m4a]/"
            f"bv*{h_filter}+ba/"
            f"b{h_filter}[ext=mp4]/"
            f"{fallback_best}"
        )
    elif video_format == "webm":
        base_selector = (
            f"bv*{h_filter}[ext=webm]+ba[ext=webm]/"
            f"bv*{h_filter}+ba/"
            f"b{h_filter}[ext=webm]/"
            f"{fallback_best}"
        )
    else:
        # mkv veya original: en iyi video + en iyi ses (kayıpsız paketleme için)
        base_selector = f"bv*{h_filter}+ba/{fallback_best}"

    lang_mode = (audio_language or "auto").strip()
    if lang_mode in ("all", "multi"):
        cleaned_langs: list[str] = []
        seen_langs: set[str] = set()
        for raw_lang in audio_languages or []:
            sanitized = _sanitize_lang_code(raw_lang)
            if sanitized and sanitized not in seen_langs:
                seen_langs.add(sanitized)
                cleaned_langs.append(sanitized)
        if len(cleaned_langs) >= 2:
            any_chain = "+".join(f"ba[language={c}]" for c in cleaned_langs)
            if video_format == "mp4":
                aac_chain = "+".join(f"ba[language={c}][acodec^=mp4a][ext=m4a]" for c in cleaned_langs)
                return (
                    f"bv*{h_filter}[vcodec^=avc1][ext=mp4]+{aac_chain}/"
                    f"bv*{h_filter}[vcodec^=avc1]+{any_chain}/"
                    f"bv*{h_filter}+{any_chain}/"
                    f"{base_selector}"
                )
            if video_format == "webm":
                webm_chain = "+".join(f"ba[language={c}][ext=webm]" for c in cleaned_langs)
                return (
                    f"bv*{h_filter}[ext=webm]+{webm_chain}/"
                    f"bv*{h_filter}+{any_chain}/"
                    f"{base_selector}"
                )
            return f"bv*{h_filter}+{any_chain}/{base_selector}"
        if len(cleaned_langs) == 1:
            lang_mode = cleaned_langs[0]

    if lang_mode and lang_mode not in ("auto", "all", "multi"):
        lang = _sanitize_lang_code(lang_mode)
        if lang:
            if video_format == "mp4":
                return (
                    f"bv*{h_filter}[vcodec^=avc1][ext=mp4]+ba[language={lang}][acodec^=mp4a][ext=m4a]/"
                    f"bv*{h_filter}[vcodec^=avc1]+ba[language={lang}][acodec^=mp4a]/"
                    f"bv*{h_filter}[vcodec^=avc1]+ba[language={lang}]/"
                    f"bv*{h_filter}[ext=mp4]+ba[language={lang}]/"
                    f"bv*{h_filter}+ba[language^={lang}]/"
                    f"{base_selector}"
                )
            if video_format == "webm":
                return (
                    f"bv*{h_filter}[ext=webm]+ba[language={lang}][ext=webm]/"
                    f"bv*{h_filter}+ba[language={lang}]/"
                    f"bv*{h_filter}+ba[language^={lang}]/"
                    f"{base_selector}"
                )
            return (
                f"bv*{h_filter}+ba[language={lang}]/"
                f"bv*{h_filter}+ba[language^={lang}]/"
                f"{base_selector}"
            )

    return base_selector


def compute_archive_path(output_dir: str, url: str, mode: str, is_playlist: bool) -> str:
    """İndirme işi için benzersiz ve taşınabilir arşiv dosyası yolunu üretir."""
    digest = hashlib.sha1(f"{url.strip()}|{mode}|{int(is_playlist)}".encode("utf-8")).hexdigest()[:12]
    return str(Path(output_dir) / ".ytdlp_archives" / f"{digest}.txt")


def count_archive_entries(archive_file: str | Path | None) -> int:
    """Arşiv dosyasındaki tamamlanmış video kayıt sayısını döndürür."""
    if not archive_file:
        return 0
    path = Path(archive_file)
    if not path.is_file():
        return 0
    try:
        return sum(
            1
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines()
            if line.strip()
        )
    except OSError:
        return 0


MEDIA_FILE_EXTS = {".mp4", ".mkv", ".webm", ".mov", ".m4a", ".mp3", ".opus", ".wav", ".flac"}


def _build_filename_stem(template_key: str, download_playlist: bool) -> str:
    key = (template_key or "title").strip()
    if key == "uploader_title":
        stem = "%(uploader,channel|Unknown).40s - %(title).70s"
    elif key == "date_title":
        stem = "%(upload_date>%Y-%m-%d,release_date>%Y-%m-%d|)s%(upload_date& - |)s%(title).75s"
    elif key == "index_title":
        return "%(playlist_index,autonumber)02d - %(title).80s"
    else:
        stem = "%(title).80s"

    if download_playlist:
        return f"%(playlist_index&{{:02d}} - |)s{stem}"
    return stem


def _build_outtmpl_str(req: DownloadRequest) -> str:
    base_dir = Path(req.output_dir)
    stem = _build_filename_stem(req.filename_template, req.download_playlist)
    filename = f"{stem}.%(ext)s"
    if req.create_subfolder:
        subfolder = "%(playlist_title,title).80s" if req.download_playlist else "%(title).80s"
        return str(base_dir / subfolder / filename)
    return str(base_dir / filename)


def parse_rate_limit(raw: str) -> int | None:
    """Kullanıcının hız sınırı girdisini (ör. '2M', '500K', '5 MB/s') bayt/sn değerine çevirir."""
    text = (raw or "").strip().lower()
    if not text or text in ("0", "none", "unlimited", "sınırsız", "limitsiz"):
        return None
    cleaned = re.sub(r"(\s|/s$|ps$|/sn$)", "", text).strip()
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*([km]?b?)", cleaned)
    if not m:
        raise ValueError(f"Geçersiz hız sınırı: '{raw}'. Örnek: 500K, 2M, 5M")
    val = float(m.group(1).replace(",", "."))
    if val <= 0:
        return None
    unit = m.group(2)
    if unit.startswith("k"):
        return max(1024, int(val * 1024))
    if unit.startswith("m"):
        return max(1024, int(val * 1024 * 1024))
    if val <= 1000:
        return max(1024, int(val * 1024 * 1024))
    return max(1024, int(val))


def find_existing_single_video_files(
    output_dir: str,
    title: str,
    create_subfolder: bool = True,
) -> list[Path]:
    """Tekil video için hedef konumda daha önce indirilmiş medya dosyalarını bulur."""
    clean_title = (title or "").strip()
    if not clean_title or not output_dir:
        return []
    outtmpl = (
        str(Path(output_dir) / "%(title).80s" / "%(title).80s.%(ext)s")
        if create_subfolder
        else str(Path(output_dir) / "%(title).80s.%(ext)s")
    )
    try:
        ydl = YoutubeDL({"outtmpl": outtmpl, "windowsfilenames": True, "quiet": True, "no_warnings": True})
        prepared = Path(ydl.prepare_filename({"title": clean_title, "ext": "mp4"}))
    except Exception:
        return []
    target_dir = prepared.parent
    if not target_dir.is_dir():
        return []
    try:
        if create_subfolder:
            return sorted(
                p for p in target_dir.iterdir()
                if p.is_file() and p.suffix.lower() in MEDIA_FILE_EXTS
            )
        stem_lower = prepared.stem.lower()
        return sorted(
            p for p in target_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in MEDIA_FILE_EXTS
            and (p.stem.lower() == stem_lower or p.stem.lower().endswith(f" - {stem_lower}"))
        )
    except OSError:
        return []


def format_playlist_range(indices: Iterable[int]) -> str:
    """Seçili 1-tabanlı video indekslerini kompakt yt-dlp aralık metnine çevirir."""
    cleaned = sorted({i for i in indices if isinstance(i, int) and i >= 1})
    if not cleaned:
        return ""

    parts: list[str] = []
    start = prev = cleaned[0]
    for num in cleaned[1:]:
        if num == prev + 1:
            prev = num
            continue
        parts.append(f"{start}-{prev}" if prev > start else str(start))
        start = prev = num
    parts.append(f"{start}-{prev}" if prev > start else str(start))
    return ",".join(parts)


def parse_playlist_range(spec: str, max_index: int) -> set[int]:
    """yt-dlp aralık metnini (ör. '1-3,5,8-10') 1..max_index içinde indeks kümesine çözer."""
    if max_index <= 0:
        return set()
    raw = (spec or "").strip()
    if not raw:
        return set(range(1, max_index + 1))

    selected: set[int] = set()
    for token in raw.split(","):
        part = token.strip()
        if not part:
            continue
        sep = "-" if "-" in part else (":" if ":" in part else "")
        if sep:
            left_s, right_s = part.split(sep, 1)
            left_s = left_s.strip()
            right_s = right_s.strip()
            try:
                start = int(left_s) if left_s else 1
                end = int(right_s) if right_s else max_index
            except ValueError:
                continue
            lo, hi = sorted((start, end))
            lo = max(1, lo)
            hi = min(max_index, hi)
            if lo <= hi:
                selected.update(range(lo, hi + 1))
        else:
            try:
                val = int(part)
            except ValueError:
                continue
            if 1 <= val <= max_index:
                selected.add(val)
    return selected


def parse_timestamp(text: str) -> float | None:
    """SS:DD:SS, DD:SS veya saniye metnini saniyeye çevirir; boşsa None döner."""
    raw = (text or "").strip()
    if not raw:
        return None
    parts = raw.split(":")
    if len(parts) > 3:
        raise ValueError(f"Geçersiz zaman biçimi: '{raw}'. Örnek: 01:30 veya 01:02:03")
    try:
        nums = [float(p) for p in parts]
    except ValueError as exc:
        raise ValueError(f"Geçersiz zaman biçimi: '{raw}'. Sayısal DD:SS veya SS:DD:SS girin.") from exc

    if any(n < 0 for n in nums):
        raise ValueError(f"Zaman değeri negatif olamaz: '{raw}'.")

    total = 0.0
    for val in nums:
        total = total * 60.0 + val
    return total


def build_ydl_options(
    req: DownloadRequest,
    logger: GuiLogger | None = None,
    progress_hook: Callable[[dict[str, Any]], None] | None = None,
    postprocessor_hook: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """DownloadRequest nesnesinden YoutubeDL seçenek sözlüğünü oluşturur."""
    has_ffmpeg = bool(req.ffmpeg_location)

    if req.mode == "audio" and req.audio_format in ("mp3", "wav", "flac") and not has_ffmpeg:
        fmt_upper = req.audio_format.upper()
        raise RuntimeError(
            f"{fmt_upper} dönüştürme için FFmpeg gereklidir. FFmpeg olmadan M4A/OPUS deneyebilir "
            "veya ffmpeg ikilisini uygulama klasörüne ekleyebilirsiniz."
        )

    start_sec = parse_timestamp(req.time_start)
    end_sec = parse_timestamp(req.time_end)
    has_time_range = start_sec is not None or end_sec is not None
    if has_time_range:
        if not has_ffmpeg:
            raise RuntimeError("Zaman aralığı keserek indirme için FFmpeg gereklidir.")
        if start_sec is not None and end_sec is not None and start_sec >= end_sec:
            raise ValueError("Başlangıç zamanı bitiş zamanından küçük olmalıdır.")

    if req.sponsorblock and not has_ffmpeg and req.mode != "subs_only":
        raise RuntimeError("SponsorBlock ile bölüm kesme için FFmpeg gereklidir.")

    if req.split_chapters and req.mode != "subs_only" and not has_ffmpeg:
        raise RuntimeError("Bölümlere göre ayırma (Chapters) için FFmpeg gereklidir.")

    default_tmpl = _build_outtmpl_str(req)
    if req.split_chapters and req.mode != "subs_only":
        chapter_tmpl = str(Path(default_tmpl).parent / "%(section_number)03d - %(section_title,title).80s.%(ext)s")
        outtmpl_value: str | dict[str, str] = {"default": default_tmpl, "chapter": chapter_tmpl}
    else:
        outtmpl_value = default_tmpl

    opts: dict[str, Any] = {
        "outtmpl": outtmpl_value,
        "windowsfilenames": True,
        "continuedl": True,
        "noplaylist": not req.download_playlist,
        "nocolor": True,
        "quiet": True,
        "no_warnings": False,
        "ignoreerrors": bool(req.download_playlist),
        "retries": 3,
        "fragment_retries": 3,
    }

    limit_bytes = parse_rate_limit(req.rate_limit)
    if limit_bytes is not None:
        opts["ratelimit"] = limit_bytes

    if req.proxy and req.proxy.strip():
        opts["proxy"] = req.proxy.strip()

    if req.js_runtime and req.js_runtime[0]:
        rt_name, rt_path = req.js_runtime
        opts["js_runtimes"] = {rt_name: {"path": rt_path} if rt_path else {}}

    if req.mode != "subs_only":
        if req.overwrite_existing:
            opts["overwrites"] = True
            opts["continuedl"] = False
        elif req.download_archive and req.download_archive.strip():
            opts["download_archive"] = req.download_archive.strip()
    elif req.overwrite_existing:
        opts["overwrites"] = True

    if req.download_playlist and req.playlist_items.strip():
        opts["playlist_items"] = req.playlist_items.strip()

    if has_time_range:
        opts["download_ranges"] = download_range_func(
            [],
            [[start_sec or 0.0, end_sec if end_sec is not None else float("inf")]],
        )

    if req.live_from_start and req.mode != "subs_only":
        opts["live_from_start"] = True

    apply_cookie_options(opts, req.cookies_browser, req.cookies_file)

    if req.ffmpeg_location:
        opts["ffmpeg_location"] = req.ffmpeg_location
    if logger is not None:
        opts["logger"] = logger
    if progress_hook is not None:
        opts["progress_hooks"] = [progress_hook]
    if postprocessor_hook is not None:
        opts["postprocessor_hooks"] = [postprocessor_hook]

    postprocessors: list[dict[str, Any]] = []

    if req.sponsorblock and req.mode != "subs_only":
        postprocessors.append({
            "key": "SponsorBlock",
            "categories": {"sponsor"},
            "api": "https://sponsor.ajay.app",
            "when": "after_filter",
        })
        postprocessors.append({
            "key": "ModifyChapters",
            "remove_chapters_patterns": [],
            "remove_sponsor_segments": {"sponsor"},
            "remove_ranges": [],
            "sponsorblock_chapter_title": "[SponsorBlock]: %(category_names)l",
            "force_keyframes": False,
        })

    if req.mode == "subs_only":
        opts["skip_download"] = True
        opts["writethumbnail"] = True
        if has_ffmpeg:
            postprocessors.append({
                "key": "FFmpegThumbnailsConvertor",
                "format": "jpg",
                "when": "before_dl",
            })
    elif req.mode == "audio":
        lang_mode = (req.audio_language or "auto").strip()
        if lang_mode == "multi":
            first_lang = next((_sanitize_lang_code(x) for x in req.audio_languages if _sanitize_lang_code(x)), "")
            opts["format"] = (
                f"ba[language={first_lang}]/ba[language^={first_lang}]/bestaudio/best"
                if first_lang
                else "bestaudio/best"
            )
        elif lang_mode not in ("", "auto", "all"):
            lang = _sanitize_lang_code(lang_mode)
            opts["format"] = f"ba[language={lang}]/ba[language^={lang}]/bestaudio/best" if lang else "bestaudio/best"
        else:
            opts["format"] = "bestaudio/best"
        if has_ffmpeg:
            postprocessors.append({
                "key": "FFmpegExtractAudio",
                "preferredcodec": req.audio_format,
                "preferredquality": "0",
            })
    else:
        if req.audio_language in ("all", "multi"):
            cleaned_langs: list[str] = []
            seen_langs: set[str] = set()
            for raw_lang in req.audio_languages:
                sanitized = _sanitize_lang_code(raw_lang)
                if sanitized and sanitized not in seen_langs:
                    seen_langs.add(sanitized)
                    cleaned_langs.append(sanitized)
            if req.audio_language == "all" or len(cleaned_langs) >= 2:
                if not has_ffmpeg:
                    raise RuntimeError("Birden fazla ses kanalını tek videoya gömmek için FFmpeg gereklidir.")
                opts["allow_multiple_audio_streams"] = True
        video_fmt = req.video_format if req.video_format in ("mp4", "mkv", "webm", "original") else "mp4"
        opts["format"] = _build_video_format_selector(
            req.video_quality,
            video_fmt,
            has_ffmpeg,
            audio_language=req.audio_language,
            audio_languages=req.audio_languages,
        )
        if video_fmt == "mp4":
            opts["format_sort"] = list(MP4_COMPAT_FORMAT_SORT)
        if has_ffmpeg and video_fmt in ("mp4", "mkv", "webm"):
            opts["merge_output_format"] = video_fmt
            postprocessors.append({
                "key": "FFmpegVideoRemuxer",
                "preferedformat": video_fmt,
            })

    if req.download_subs:
        langs = [item.strip() for item in (req.sub_langs or "tr,en").split(",") if item.strip()]
        if not langs:
            langs = ["tr", "en"]
        langs = sorted(
            langs,
            key=lambda c: 0 if (c.lower() == "tr" or c.lower().startswith("tr-")) else 1,
        )
        opts["writesubtitles"] = True
        opts["writeautomaticsub"] = True
        opts["subtitleslangs"] = langs
        opts["sleep_interval_subtitles"] = 5 if len(langs) >= 4 else 3
        video_fmt = req.video_format if req.video_format in ("mp4", "mkv", "webm", "original") else "mp4"
        embed_subs_active = bool(req.embed_subs and has_ffmpeg and req.mode == "video")
        embed_into_webm = bool(embed_subs_active and video_fmt == "webm")
        opts["subtitlesformat"] = "vtt/best" if embed_into_webm else "srt/best"
        if has_ffmpeg and not embed_into_webm:
            postprocessors.append({
                "key": "FFmpegSubtitlesConvertor",
                "format": "srt",
                "when": "before_dl",
            })
        if embed_subs_active:
            postprocessors.append({
                "key": "FFmpegEmbedSubtitle",
                "already_have_subtitle": True,
            })
        if has_ffmpeg and embed_into_webm:
            postprocessors.append({
                "key": "FFmpegSubtitlesConvertor",
                "format": "srt",
                "when": "post_process",
            })

    if req.split_chapters and req.mode != "subs_only" and has_ffmpeg:
        postprocessors.append({
            "key": "FFmpegSplitChapters",
            "force_keyframes": False,
        })

    if req.embed_metadata and req.mode != "subs_only":
        opts["writethumbnail"] = True
        if has_ffmpeg:
            postprocessors.append({
                "key": "FFmpegMetadata",
                "add_chapters": True,
                "add_metadata": True,
                "add_infojson": "if_exists",
            })
            postprocessors.append({
                "key": "EmbedThumbnail",
                "already_have_thumbnail": False,
            })

    postprocessors.append({
        "key": "MetadataParser",
        "when": "pre_process",
        "actions": [
            (MetadataParserPP.Actions.REPLACE, "title", r"[\[\]]", ""),
            (MetadataParserPP.Actions.REPLACE, "playlist_title", r"[\[\]]", ""),
        ],
    })

    if postprocessors:
        opts["postprocessors"] = postprocessors

    return opts


def apply_cookie_options(
    opts: dict[str, Any],
    cookies_browser: str = "none",
    cookies_file: str = "",
) -> None:
    """Seçili tarayıcı veya cookies.txt dosyasını yt-dlp seçeneklerine ekler."""
    if cookies_browser == "file":
        cleaned_file = (cookies_file or "").strip()
        if cleaned_file and Path(cleaned_file).expanduser().is_file():
            opts["cookiefile"] = str(Path(cleaned_file).expanduser())
    elif cookies_browser and cookies_browser != "none":
        opts["cookiesfrombrowser"] = (cookies_browser, None, None, None)


def fetch_video_info(
    url: str,
    cancel_event: threading.Event,
    log_cb: Callable[[str], None] | None = None,
    cookies_browser: str = "none",
    include_playlist: bool = False,
    proxy: str = "",
    js_runtime: tuple[str, str] | None = None,
    cookies_file: str = "",
) -> VideoInfo:
    """Verilen URL'nin temel meta verilerini, mevcut çözünürlük ve akış formatlarını çeker."""
    if cancel_event.is_set():
        raise UserCancelledError("İptal edildi")

    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": False,
        "noplaylist": not include_playlist,
        "extract_flat": "in_playlist",
        "nocolor": True,
        "skip_download": True,
        "logger": GuiLogger(log_cb),
    }
    apply_cookie_options(opts, cookies_browser, cookies_file)
    if proxy and proxy.strip():
        opts["proxy"] = proxy.strip()
    if js_runtime and js_runtime[0]:
        rt_name, rt_path = js_runtime
        opts["js_runtimes"] = {rt_name: {"path": rt_path} if rt_path else {}}

    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if cancel_event.is_set():
        raise UserCancelledError("İptal edildi")

    if not info:
        raise ValueError("Video bilgisi alınamadı.")

    is_playlist = info.get("_type") == "playlist" or "entries" in info
    entries_raw = info.get("entries") if is_playlist else None
    entries = list(entries_raw) if entries_raw is not None and not isinstance(entries_raw, dict) else None
    playlist_count = len(entries) if isinstance(entries, list) else info.get("playlist_count")

    playlist_entries: list[PlaylistItem] = []
    if is_playlist and isinstance(entries, list):
        for idx, item in enumerate(entries, start=1):
            if not isinstance(item, dict):
                continue
            item_title = str(item.get("title") or item.get("id") or f"Video {idx}")
            item_dur = format_duration(item.get("duration")) if item.get("duration") is not None else ""
            item_id = str(item.get("id") or "")
            playlist_entries.append(
                PlaylistItem(
                    index=idx,
                    title=item_title,
                    duration_str=item_dur,
                    video_id=item_id,
                )
            )

    target_info = info
    if is_playlist and isinstance(entries, list) and entries:
        first = entries[0]
        if isinstance(first, dict):
            target_info = first

    duration_val = target_info.get("duration")
    formats = [f for f in (target_info.get("formats") or []) if isinstance(f, dict)]

    # Ses akışlarını analiz et
    audio_sizes: list[int] = []
    audio_ext_set: set[str] = set()
    for fmt in formats:
        acodec = fmt.get("acodec")
        vcodec = fmt.get("vcodec")
        if acodec not in (None, "none") and vcodec in (None, "none"):
            if fmt.get("ext"):
                audio_ext_set.add(str(fmt["ext"]).lower())
            est = _estimate_format_bytes(fmt, duration_val)
            if est:
                audio_sizes.append(est)
    best_audio_bytes = max(audio_sizes) if audio_sizes else None
    audio_exts = sorted(audio_ext_set)
    audio_tracks = _extract_audio_tracks(formats)
    subtitle_tracks = _extract_subtitle_tracks(
        target_info.get("subtitles"),
        target_info.get("automatic_captions"),
    )

    # Video akışlarını yüksekliğe göre grupla
    by_height: dict[int, list[dict[str, Any]]] = {}
    video_ext_set: set[str] = set()
    for fmt in formats:
        height = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if height and vcodec not in (None, "none"):
            by_height.setdefault(int(height), []).append(fmt)
            if fmt.get("ext"):
                video_ext_set.add(str(fmt["ext"]).lower())

    standard_hits = [h for h in STANDARD_HEIGHTS if h in by_height]
    selected_heights = standard_hits if standard_hits else sorted(by_height.keys(), reverse=True)[:6]

    quality_options: list[QualityOption] = []
    for h in selected_heights:
        group = by_height[h]
        fps_vals = [int(round(f["fps"])) for f in group if isinstance(f.get("fps"), (int, float)) and f["fps"] > 0]
        max_fps = max(fps_vals) if fps_vals else None

        combined_estimates: list[int] = []
        for f in group:
            est = _estimate_format_bytes(f, duration_val)
            if est is None:
                continue
            if f.get("acodec") in (None, "none") and best_audio_bytes:
                combined_estimates.append(est + best_audio_bytes)
            else:
                combined_estimates.append(est)
        best_est = max(combined_estimates) if combined_estimates else None
        exts = sorted({str(f["ext"]).lower() for f in group if f.get("ext")})

        quality_options.append(
            QualityOption(
                height=h,
                fps=max_fps,
                estimated_bytes=best_est,
                exts=exts,
                label=build_quality_label(h, max_fps, best_est),
            )
        )

    best_video_bytes = max(
        (opt.estimated_bytes for opt in quality_options if opt.estimated_bytes),
        default=None,
    )

    summary_parts: list[str] = []
    if selected_heights:
        q_text = ", ".join(f"{h}p" for h in selected_heights)
        summary_parts.append(f"Mevcut kaliteler: {q_text}")
    elif audio_exts:
        summary_parts.append("Yalnızca ses akışı mevcut")

    all_stream_exts = sorted(video_ext_set | audio_ext_set)
    if all_stream_exts:
        summary_parts.append(f"Kaynak akışları: {', '.join(all_stream_exts)}")
    if best_audio_bytes:
        summary_parts.append(f"En iyi ses: ~{format_bytes(best_audio_bytes)}")
    if len(audio_tracks) > 1:
        lang_codes = ", ".join(t.code for t in audio_tracks[:6])
        if len(audio_tracks) > 6:
            lang_codes += ", ..."
        summary_parts.append(f"Ses dilleri ({len(audio_tracks)}): {lang_codes}")
    if subtitle_tracks:
        manual_cnt = sum(1 for t in subtitle_tracks if not t.is_auto)
        auto_cnt = len(subtitle_tracks) - manual_cnt
        if manual_cnt and auto_cnt:
            summary_parts.append(f"Altyazı: {manual_cnt} manuel, {auto_cnt} oto")
        elif manual_cnt:
            summary_parts.append(f"Altyazı: {manual_cnt} manuel")
        else:
            summary_parts.append(f"Altyazı: {auto_cnt} oto")

    if summary_parts:
        formats_summary = " · ".join(summary_parts)
    elif is_playlist:
        count_txt = f"{playlist_count} video" if playlist_count else "çoklu video"
        formats_summary = f"Oynatma listesi algılandı ({count_txt}) — Ek Seçenekler'den tümünü indirebilirsiniz."
    else:
        formats_summary = "Format bilgisi bulunamadı."

    title = str(info.get("title") or target_info.get("title") or "Başlıksız Medya")
    uploader = str(
        target_info.get("uploader")
        or target_info.get("channel")
        or info.get("uploader")
        or info.get("channel")
        or "Bilinmeyen Kanal"
    )
    duration_str = format_duration(duration_val)

    thumb_url = str(target_info.get("thumbnail") or info.get("thumbnail") or "").strip()
    if not thumb_url:
        thumbs = target_info.get("thumbnails") or info.get("thumbnails") or []
        if isinstance(thumbs, list):
            for th in reversed(thumbs):
                if isinstance(th, dict) and str(th.get("url") or "").startswith(("http://", "https://")):
                    thumb_url = str(th["url"]).strip()
                    break
    chapters_raw = target_info.get("chapters") or info.get("chapters") or []
    chapters_count = len(chapters_raw) if isinstance(chapters_raw, list) else 0
    is_live = bool(
        target_info.get("is_live")
        or info.get("is_live")
        or target_info.get("live_status") == "is_live"
        or info.get("live_status") == "is_live"
    )

    return VideoInfo(
        url=url,
        title=title,
        uploader=uploader,
        duration_str=duration_str,
        heights=selected_heights,
        is_playlist=bool(is_playlist),
        playlist_count=playlist_count if isinstance(playlist_count, int) else None,
        quality_options=quality_options,
        audio_exts=audio_exts,
        best_audio_bytes=best_audio_bytes,
        best_video_bytes=best_video_bytes,
        formats_summary=formats_summary,
        playlist_entries=playlist_entries,
        audio_tracks=audio_tracks,
        subtitle_tracks=subtitle_tracks,
        thumbnail_url=thumb_url,
        chapters_count=chapters_count,
        is_live=is_live,
    )


def fetch_thumbnail_png_bytes(
    thumbnail_url: str,
    ffmpeg_location: str | None = None,
    proxy: str = "",
) -> bytes | None:
    """Kapak resmini indirip Tkinter için 160x90 PNG baytına çevirir."""
    url = (thumbnail_url or "").strip()
    if not url.startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; YeniUfuklar/2.1)"},
        )
        if proxy and proxy.strip():
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy.strip(), "https": proxy.strip()})
            )
            open_fn = opener.open
        else:
            open_fn = urllib.request.urlopen
        with open_fn(req, timeout=8) as resp:
            raw_bytes = resp.read(5 * 1024 * 1024)
        if not raw_bytes:
            return None
        if ffmpeg_location:
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc = subprocess.run(
                [
                    str(ffmpeg_location),
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    "pipe:0",
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=160:90:force_original_aspect_ratio=decrease,pad=160:90:(ow-iw)/2:(oh-ih)/2:color=0x0F172A",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "png",
                    "pipe:1",
                ],
                input=raw_bytes,
                capture_output=True,
                timeout=6,
                creationflags=creationflags,
            )
            if proc.returncode == 0 and proc.stdout.startswith(b"\x89PNG"):
                return proc.stdout
        if raw_bytes.startswith(b"\x89PNG"):
            return raw_bytes
    except Exception:
        return None
    return None


class _DownloadProgressTracker:
    """Video, çoklu ses kanalı ve altyazı indirmelerini tek sürekli 0-100% barında birleştirir."""

    def __init__(self, is_playlist: bool = False) -> None:
        self.is_playlist = bool(is_playlist)
        self.pl_index: int | None = None
        self.pl_count: int | None = None
        self.title: str = ""
        self.sub_total: int = 0
        self.sub_index: int = 0
        self.sub_budget: float = 0.0
        self.streams: list[dict[str, Any]] = []
        self.stream_index: int = 0
        self.in_subtitle: bool = False
        self.current_sub_lang: str = ""
        self.pp_step_count: int = 0
        self.max_overall_pct: float = 0.0

    @staticmethod
    def _detect_stream_kind(fmt: dict[str, Any]) -> str:
        has_v = fmt.get("vcodec") not in (None, "none")
        has_a = fmt.get("acodec") not in (None, "none")
        if has_v and not has_a:
            return "video"
        if has_a and not has_v:
            return "audio"
        return "media"

    def begin_video(self, info_dict: dict[str, Any]) -> None:
        """Yeni bir video işlenmeye başlandığında parça ağırlıklarını ve altyazı bütçesini hazırlar."""
        self.sub_index = 0
        self.stream_index = 0
        self.in_subtitle = False
        self.current_sub_lang = ""
        self.pp_step_count = 0

        pl_idx = info_dict.get("playlist_index")
        pl_cnt = info_dict.get("n_entries") or info_dict.get("playlist_count")
        self.pl_index = int(pl_idx) if isinstance(pl_idx, int) and pl_idx > 0 else None
        self.pl_count = int(pl_cnt) if isinstance(pl_cnt, int) and pl_cnt > 0 else None
        self.title = str(info_dict.get("playlist_title") or info_dict.get("title") or self.title or "")

        req_subs = info_dict.get("requested_subtitles")
        self.sub_total = len(req_subs) if isinstance(req_subs, dict) else 0
        self.sub_budget = 3.0 if self.sub_total > 0 else 0.0

        duration = info_dict.get("duration")
        raw_fmts = info_dict.get("requested_formats") or [info_dict]
        entries: list[dict[str, Any]] = []
        for fmt in raw_fmts:
            if not isinstance(fmt, dict):
                continue
            est = _estimate_format_bytes(fmt, duration) or 0
            entries.append({
                "kind": self._detect_stream_kind(fmt),
                "lang": str(fmt.get("language") or "").strip(),
                "est_bytes": int(est),
                "actual_bytes": 0,
                "downloaded": 0,
                "weight": 0.0,
            })

        if not entries:
            entries.append({
                "kind": "media",
                "lang": "",
                "est_bytes": 0,
                "actual_bytes": 0,
                "downloaded": 0,
                "weight": 1.0,
            })

        self._recompute_weights(entries)
        self.streams = entries

    @staticmethod
    def _recompute_weights(entries: list[dict[str, Any]]) -> None:
        n = len(entries)
        if n <= 0:
            return
        if all(e["est_bytes"] > 0 for e in entries):
            total_est = sum(e["est_bytes"] for e in entries)
            floor_w = min(0.03, 0.3 / n)
            raw_weights = [max(floor_w, e["est_bytes"] / total_est) for e in entries]
            sum_w = sum(raw_weights) or 1.0
            for e, rw in zip(entries, raw_weights):
                e["weight"] = rw / sum_w
        else:
            equal_w = 1.0 / n
            for e in entries:
                e["weight"] = equal_w

    def begin_dl(self, info: dict[str, Any], subtitle: bool = False) -> None:
        """yt-dlp yeni bir dosya (altyazı veya akış parçası) indirmeye başlarken çağrılır."""
        self.in_subtitle = bool(subtitle)
        if subtitle:
            self.sub_index += 1
            if self.sub_index > self.sub_total:
                self.sub_total = self.sub_index
            self.current_sub_lang = str(info.get("language") or "").strip()
            return

        if not self.streams:
            self.streams = [{
                "kind": self._detect_stream_kind(info),
                "lang": str(info.get("language") or "").strip(),
                "est_bytes": 0,
                "actual_bytes": 0,
                "downloaded": 0,
                "weight": 1.0,
            }]
        if self.stream_index < len(self.streams):
            self.stream_index += 1
        else:
            self.streams.append({
                "kind": self._detect_stream_kind(info),
                "lang": str(info.get("language") or "").strip(),
                "est_bytes": 0,
                "actual_bytes": 0,
                "downloaded": 0,
                "weight": 0.0,
            })
            self._recompute_weights(self.streams)
            self.stream_index = len(self.streams)

        cur = self.streams[self.stream_index - 1]
        if not cur["lang"] and info.get("language"):
            cur["lang"] = str(info.get("language") or "").strip()

    def _video_to_overall_pct(self, video_pct: float) -> float:
        clamped = max(0.0, min(100.0, float(video_pct)))
        if self.pl_index and self.pl_count and self.pl_count > 0:
            raw = ((self.pl_index - 1) + (clamped / 100.0)) / self.pl_count * 100.0
        else:
            raw = clamped
        capped = min(99.5, raw)
        if capped > self.max_overall_pct:
            self.max_overall_pct = capped
        return self.max_overall_pct

    @staticmethod
    def _format_lang_short(lang: str) -> str:
        clean = (lang or "").strip()
        if not clean:
            return ""
        base = clean.lower().split("-", 1)[0]
        return LANGUAGE_DISPLAY_NAMES.get(clean.lower()) or LANGUAGE_DISPLAY_NAMES.get(base) or clean

    def _format_stream_stage_label(self) -> str:
        total = max(1, len(self.streams))
        idx = min(max(1, self.stream_index), total)
        cur = self.streams[idx - 1] if self.streams else {"kind": "media", "lang": ""}
        kind = cur.get("kind", "media")
        lang_disp = self._format_lang_short(str(cur.get("lang") or ""))

        if total <= 1:
            return "Ses indiriliyor..." if kind == "audio" else "Video indiriliyor..."
        part_txt = f"(Parça {idx}/{total})"
        if kind == "video":
            return f"Video indiriliyor {part_txt}..."
        if kind == "audio":
            if lang_disp:
                return f"Ses indiriliyor · {lang_disp} {part_txt}..."
            return f"Ses indiriliyor {part_txt}..."
        return f"Medya indiriliyor {part_txt}..."

    def handle_progress(self, data: dict[str, Any]) -> dict[str, Any] | None:
        """yt-dlp progress_hook sözlüğünü tekdüze ilerleme olayına dönüştürür."""
        status = data.get("status")
        if status not in ("downloading", "finished"):
            return None

        info_dict = data.get("info_dict") or {}
        pl_index = info_dict.get("playlist_index") or self.pl_index
        pl_count = info_dict.get("n_entries") or info_dict.get("playlist_count") or self.pl_count
        title = str(info_dict.get("playlist_title") or info_dict.get("title") or self.title or "")

        if self.in_subtitle:
            downloaded = float(data.get("downloaded_bytes") or 0)
            total = float(data.get("total_bytes") or data.get("total_bytes_estimate") or 0)
            sub_frac = 1.0 if status == "finished" else (min(1.0, downloaded / total) if total > 0 else 0.5)
            sub_total = max(1, self.sub_total, self.sub_index)
            sub_idx = max(1, self.sub_index)
            budget = self.sub_budget if self.sub_budget > 0 else 2.0
            video_pct = budget * ((sub_idx - 1 + sub_frac) / sub_total)
            overall_pct = self._video_to_overall_pct(video_pct)
            lang_hint = f" · {self.current_sub_lang}" if self.current_sub_lang else ""
            return {
                "phase": "subtitles",
                "percent": overall_pct,
                "has_total": True,
                "stage_label": f"Altyazı indiriliyor ({sub_idx}/{sub_total}{lang_hint})...",
                "speed_str": "",
                "eta_str": "",
                "downloaded_str": "",
                "total_str": "",
                "filename": Path(str(data.get("filename") or "")).name if data.get("filename") else "",
                "title": title,
                "playlist_index": pl_index,
                "playlist_count": pl_count,
            }

        if not self.streams:
            self.begin_dl(info_dict, subtitle=False)

        total_streams = max(1, len(self.streams))
        cur_idx = min(max(1, self.stream_index), total_streams) - 1
        st = self.streams[cur_idx]

        downloaded = int(data.get("downloaded_bytes") or 0)
        total = int(data.get("total_bytes") or data.get("total_bytes_estimate") or 0)
        if total > 0 or downloaded > 0:
            st["actual_bytes"] = max(st["actual_bytes"], total, downloaded)
        if status == "finished":
            st["downloaded"] = max(st["downloaded"], st["actual_bytes"], st["est_bytes"], downloaded)
            stream_frac = 1.0
        else:
            st["downloaded"] = max(0, downloaded)
            if total > 0:
                stream_frac = min(1.0, max(0.0, downloaded / total))
            else:
                frag_idx = data.get("fragment_index")
                frag_cnt = data.get("fragment_count")
                if isinstance(frag_idx, (int, float)) and isinstance(frag_cnt, (int, float)) and frag_cnt > 0:
                    stream_frac = min(1.0, max(0.0, frag_idx / frag_cnt))
                else:
                    stream_frac = 0.0

        completed_weight = sum(s["weight"] for s in self.streams[:cur_idx])
        media_budget = max(50.0, 95.0 - self.sub_budget)
        video_pct = self.sub_budget + media_budget * (completed_weight + st["weight"] * stream_frac)
        overall_pct = self._video_to_overall_pct(video_pct)

        comb_dl = sum(s["downloaded"] for s in self.streams[:cur_idx + 1])
        comb_total = sum((s["actual_bytes"] or s["est_bytes"]) for s in self.streams)
        if comb_total > 0:
            comb_dl = min(comb_dl, comb_total)

        if status == "finished":
            speed_str = ""
            eta_str = ""
        else:
            speed = data.get("speed")
            speed_str = (
                f"{format_bytes(speed)}/sn"
                if speed
                else strip_ansi(str(data.get("_speed_str") or "-")).strip()
            )
            eta = data.get("eta")
            eta_str = (
                format_duration(eta)
                if eta is not None
                else strip_ansi(str(data.get("_eta_str") or "-")).strip()
            )

        return {
            "phase": "downloading",
            "percent": overall_pct,
            "has_total": True,
            "stage_label": self._format_stream_stage_label(),
            "speed_str": speed_str,
            "eta_str": eta_str,
            "downloaded_str": format_bytes(comb_dl) if comb_dl > 0 else "",
            "total_str": format_bytes(comb_total) if comb_total > 0 else "",
            "stream_index": cur_idx + 1,
            "stream_count": total_streams,
            "filename": Path(str(data.get("filename") or "")).name if data.get("filename") else "",
            "title": title,
            "playlist_index": pl_index,
            "playlist_count": pl_count,
        }

    def handle_postprocessor(self, data: dict[str, Any]) -> dict[str, Any] | None:
        """yt-dlp postprocessor_hook olayını 95%-99.5% diliminde adım etiketine çevirir."""
        status = data.get("status")
        if status not in ("started", "finished"):
            return None

        raw_pp = str(data.get("postprocessor") or "")
        pp_norm = raw_pp[6:] if raw_pp.lower().startswith("ffmpeg") else raw_pp

        # İndirme öncesi ön işlemeciler (MetadataParser, SponsorBlock ön sorgu, before_dl SubtitlesConvertor)
        if self.stream_index == 0 and pp_norm in ("MetadataParser", "SponsorBlock", "SubtitlesConvertor"):
            return None
        if pp_norm in ("MetadataParser", "SponsorBlock", "MoveFilesAfterDownload"):
            return None

        stage_map = {
            "Merger": "FFmpeg ile birleştiriliyor...",
            "VideoRemuxer": "FFmpeg ile kapsayıcı düzenleniyor...",
            "ExtractAudio": "Ses formatına dönüştürülüyor (FFmpeg)...",
            "EmbedSubtitle": "Altyazılar videoya gömülüyor...",
            "SubtitlesConvertor": "Altyazılar .srt formatına dönüştürülüyor...",
            "Metadata": "Metadata ve bölümler ekleniyor...",
            "EmbedThumbnail": "Kapak resmi videoya gömülüyor...",
            "ModifyChapters": "SponsorBlock bölümleri kesiliyor...",
            "SplitChapters": "Bölümlere ayrılıyor (FFmpeg)...",
            "ThumbnailsConvertor": "Kapak resmi dönüştürülüyor...",
        }
        stage_label = stage_map.get(pp_norm, "FFmpeg ile son işlemler yapılıyor...")

        info_dict = data.get("info_dict") or {}
        pl_index = info_dict.get("playlist_index") or self.pl_index
        pl_count = info_dict.get("n_entries") or info_dict.get("playlist_count") or self.pl_count
        title = str(info_dict.get("playlist_title") or info_dict.get("title") or self.title or "")

        if status == "started":
            self.pp_step_count += 1
            video_pct = min(99.2, 95.0 + self.pp_step_count * 1.0)
            overall_pct = self._video_to_overall_pct(video_pct)
            return {
                "phase": "postprocessing",
                "percent": overall_pct,
                "stage_label": stage_label,
                "postprocessor": raw_pp,
                "title": title,
                "playlist_index": pl_index,
                "playlist_count": pl_count,
            }

        video_pct = min(99.5, 95.5 + self.pp_step_count * 1.0)
        overall_pct = self._video_to_overall_pct(video_pct)
        return {
            "phase": "postprocessed",
            "percent": overall_pct,
            "filepath": str(info_dict.get("filepath") or ""),
            "title": title,
            "playlist_index": pl_index,
            "playlist_count": pl_count,
        }


def _gracefully_stop_ffmpeg_proc(proc: Any, timeout: float = 10.0) -> None:
    """Canlı yayın kaydeden FFmpeg alt sürecine 'q' göndererek temizce kapatır."""
    if proc is None:
        return
    try:
        if proc.poll() is not None:
            return
    except Exception:
        return
    stdin = getattr(proc, "stdin", None)
    if stdin is not None:
        try:
            stdin.write(b"q\n")
            stdin.flush()
            stdin.close()
        except (OSError, ValueError, AttributeError):
            pass
    try:
        proc.wait(timeout=timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    except Exception:
        return
    try:
        proc.terminate()
        proc.wait(timeout=3.0)
        return
    except subprocess.TimeoutExpired:
        pass
    except Exception:
        return
    try:
        proc.kill()
    except Exception:
        pass


class _GuiYoutubeDL(YoutubeDL):
    """Altyazı indirme hatalarında (ör. HTTP 429) yeniden deneyen, videoyu kesmeyen ve tekdüze ilerleme sağlayan sarmalayıcı."""

    def __init__(
        self,
        params: dict[str, Any] | None = None,
        auto_init: bool = True,
        progress_tracker: _DownloadProgressTracker | None = None,
        live_progress_cb: Callable[[dict[str, Any]], None] | None = None,
        cancel_event: threading.Event | None = None,
        live_state: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(params=params, auto_init=auto_init)
        self.downloaded_subtitles: dict[str, str] = {}
        self.missing_subtitles: list[str] = []
        self.last_info_dict: dict[str, Any] | None = None
        self._progress_tracker = progress_tracker
        self._live_progress_cb = live_progress_cb
        self._cancel_event = cancel_event
        self._live_state = live_state

    def process_info(self, info_dict: dict[str, Any]) -> Any:
        if self._progress_tracker is not None and isinstance(info_dict, dict):
            self._progress_tracker.begin_video(info_dict)
        return super().process_info(info_dict)

    def dl(self, name: str, info: dict[str, Any], subtitle: bool = False, test: bool = False) -> Any:
        if not test and self._progress_tracker is not None and isinstance(info, dict):
            self._progress_tracker.begin_dl(info, subtitle=subtitle)
        is_live_dl = (
            not test
            and not subtitle
            and isinstance(info, dict)
            and bool(info.get("is_live") or info.get("live_status") == "is_live")
        )
        if is_live_dl and (self._live_progress_cb is not None or self._cancel_event is not None):
            import yt_dlp.downloader.external as _ext_dl

            started_at = time.monotonic()
            stop_evt = threading.Event()
            part_path = Path(f"{name}.part")
            final_path = Path(name)
            title_txt = str(info.get("title") or "")
            cb = self._live_progress_cb
            cancel_evt = self._cancel_event
            live_state = self._live_state
            live_procs: list[Any] = []
            orig_popen = _ext_dl.Popen

            def _tracked_popen(*args: Any, **kwargs: Any) -> Any:
                proc = orig_popen(*args, **kwargs)
                live_procs.append(proc)
                return proc

            def _emit_live() -> None:
                if cb is None:
                    return
                cur_size = 0
                for candidate in (part_path, final_path):
                    try:
                        if candidate.is_file():
                            cur_size = candidate.stat().st_size
                            break
                    except OSError:
                        pass
                elapsed = max(0, int(time.monotonic() - started_at))
                cb({
                    "phase": "live",
                    "has_total": False,
                    "elapsed_str": format_duration(elapsed),
                    "downloaded_str": format_bytes(cur_size) if cur_size > 0 else "",
                    "filename": final_path.name,
                    "title": title_txt,
                })

            def _monitor() -> None:
                last_emit = time.monotonic()
                stop_sent = False
                while not stop_evt.wait(0.25):
                    if cancel_evt is not None and cancel_evt.is_set() and not stop_sent:
                        stop_sent = True
                        if live_state is not None:
                            live_state["stopped_saved"] = True
                        if cb is not None:
                            cb({
                                "phase": "live_stopping",
                                "has_total": False,
                                "filename": final_path.name,
                                "title": title_txt,
                            })
                        for proc in list(live_procs):
                            _gracefully_stop_ffmpeg_proc(proc)
                        continue
                    if not stop_sent and (time.monotonic() - last_emit) >= 1.0:
                        last_emit = time.monotonic()
                        _emit_live()

            if live_state is not None:
                live_state["active"] = True
                live_state["interrupted_current"] = False
            _ext_dl.Popen = _tracked_popen
            _emit_live()
            mon_thread = threading.Thread(target=_monitor, daemon=True)
            mon_thread.start()
            try:
                return super().dl(name, info, subtitle=subtitle, test=test)
            finally:
                stop_evt.set()
                _ext_dl.Popen = orig_popen
                if live_state is not None:
                    live_state["active"] = False
        return super().dl(name, info, subtitle=subtitle, test=test)

    def _write_subtitles(self, info_dict: dict[str, Any], filename: str) -> Any:
        prev_ignore = self.params.get("ignoreerrors")
        self.params["ignoreerrors"] = True
        try:
            self.last_info_dict = info_dict
            orig_subs = info_dict.get("requested_subtitles")
            if isinstance(orig_subs, dict) and len(orig_subs) > 1:
                ordered = dict(
                    sorted(
                        orig_subs.items(),
                        key=lambda kv: 0 if (str(kv[0]).lower() == "tr" or str(kv[0]).lower().startswith("tr-")) else 1,
                    )
                )
                orig_subs.clear()
                orig_subs.update(ordered)

            ret = super()._write_subtitles(info_dict, filename)
            if not isinstance(orig_subs, dict) or not orig_subs:
                return ret

            if not isinstance(ret, list):
                ret = [] if ret is None else list(ret)

            for delay in (8, 16):
                missing = {
                    lang: sub_info
                    for lang, sub_info in orig_subs.items()
                    if isinstance(sub_info, dict)
                    and sub_info.get("data") is None
                    and not sub_info.get("filepath")
                }
                if not missing:
                    break
                missing_list = ", ".join(missing.keys())
                self.to_screen(
                    f"[info] Eksik altyazılar ({missing_list}) için {delay} saniye beklenip yeniden deneniyor..."
                )
                time.sleep(delay)
                info_dict["requested_subtitles"] = missing
                try:
                    retry_ret = super()._write_subtitles(info_dict, filename)
                    if isinstance(retry_ret, list):
                        ret.extend(retry_ret)
                finally:
                    info_dict["requested_subtitles"] = orig_subs

            for lang, sub_info in orig_subs.items():
                lang_str = str(lang)
                fp = str(sub_info.get("filepath") or "") if isinstance(sub_info, dict) else ""
                if fp:
                    self.downloaded_subtitles[lang_str] = fp
                elif isinstance(sub_info, dict) and sub_info.get("data") is not None:
                    self.downloaded_subtitles.setdefault(lang_str, "")
                elif lang_str not in self.missing_subtitles:
                    self.missing_subtitles.append(lang_str)

            return ret
        finally:
            self.params["ignoreerrors"] = prev_ignore


def download_media(
    req: DownloadRequest,
    progress_cb: Callable[[dict[str, Any]], None],
    log_cb: Callable[[str], None] | None,
    cancel_event: threading.Event,
    subtitle_report: dict[str, Any] | None = None,
) -> str:
    """Medyayı indirir ve ilerleme güncellemelerini progress_cb ile bildirir."""
    last_filepath = ""
    tracker = _DownloadProgressTracker(is_playlist=req.download_playlist)
    live_state: dict[str, Any] = {
        "active": False,
        "stopped_saved": False,
        "interrupted_current": False,
    }

    def _progress_hook(data: dict[str, Any]) -> None:
        nonlocal last_filepath
        if cancel_event.is_set():
            if live_state.get("stopped_saved"):
                pass
            elif live_state.get("active"):
                if data.get("status") == "downloading" and not live_state.get("interrupted_current"):
                    live_state["interrupted_current"] = True
                    live_state["stopped_saved"] = True
                    raw_fn = str(data.get("filename") or "")
                    progress_cb({
                        "phase": "live_stopping",
                        "has_total": False,
                        "filename": Path(raw_fn).name if raw_fn else "",
                    })
                    raise KeyboardInterrupt
            else:
                raise UserCancelledError("İptal edildi")

        filename = data.get("filename") or ""
        if filename and not tracker.in_subtitle:
            last_filepath = filename

        event = tracker.handle_progress(data)
        if event is not None:
            progress_cb(event)

    def _postprocessor_hook(data: dict[str, Any]) -> None:
        nonlocal last_filepath
        if cancel_event.is_set() and not live_state.get("stopped_saved"):
            raise UserCancelledError("İptal edildi")

        info_dict = data.get("info_dict") or {}
        filepath = info_dict.get("filepath") or ""
        if filepath:
            last_filepath = filepath

        event = tracker.handle_postprocessor(data)
        if event is not None:
            progress_cb(event)

    opts = build_ydl_options(
        req,
        logger=GuiLogger(log_cb),
        progress_hook=_progress_hook,
        postprocessor_hook=_postprocessor_hook,
    )

    if req.download_archive and req.download_archive.strip():
        Path(req.download_archive.strip()).parent.mkdir(parents=True, exist_ok=True)

    with _GuiYoutubeDL(
        opts,
        progress_tracker=tracker,
        live_progress_cb=progress_cb,
        cancel_event=cancel_event,
        live_state=live_state,
    ) as ydl:
        ydl.download([req.url])

        if subtitle_report is not None and live_state.get("stopped_saved"):
            subtitle_report["live_stopped_saved"] = True

        if subtitle_report is not None and req.download_subs and not req.download_playlist:
            resolved_subs: dict[str, str] = {}
            for lang, raw_fp in ydl.downloaded_subtitles.items():
                if not raw_fp:
                    continue
                p = Path(raw_fp)
                srt_alt = p.with_suffix(".srt")
                if srt_alt.is_file():
                    resolved_subs[lang] = str(srt_alt)
                elif p.is_file():
                    resolved_subs[lang] = str(p)

            video_dir = Path(last_filepath).parent if last_filepath else None
            src_srt = pick_best_source_srt(resolved_subs, video_dir)
            last_info = ydl.last_info_dict or {}
            fallback_orig = pick_fallback_orig_lang(
                last_info.get("subtitles"),
                last_info.get("automatic_captions"),
                excluded=set(ydl.missing_subtitles),
            )
            subtitle_report["missing_langs"] = list(ydl.missing_subtitles)
            subtitle_report["downloaded_subs"] = resolved_subs
            subtitle_report["source_srt"] = str(src_srt) if src_srt else ""
            subtitle_report["fallback_orig_lang"] = fallback_orig or ""

        if not last_filepath:
            if ydl.downloaded_subtitles:
                first_sub = next(iter(ydl.downloaded_subtitles.values()), "")
                if first_sub:
                    p = Path(first_sub)
                    srt_alt = p.with_suffix(".srt")
                    last_filepath = str(srt_alt if srt_alt.is_file() else p)
            if not last_filepath and ydl.last_info_dict:
                try:
                    prepared = Path(ydl.prepare_filename(ydl.last_info_dict))
                    if prepared.parent.is_dir():
                        last_filepath = str(prepared.parent)
                except Exception:
                    pass
            if not last_filepath:
                last_filepath = req.output_dir

    return last_filepath
