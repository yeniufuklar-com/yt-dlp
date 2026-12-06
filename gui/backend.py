"""yt-dlp bilgi çekme ve medya indirme arka uç modülü."""

from __future__ import annotations

import hashlib
import re
import sys
import threading
import time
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


@dataclass
class DownloadRequest:
    """Kullanıcının başlattığı indirme isteği parametreleri."""

    url: str
    output_dir: str
    mode: str = "video"  # "video" | "audio"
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
    download_archive: str | None = None
    audio_language: str = "auto"
    audio_languages: list[str] = field(default_factory=list)
    overwrite_existing: bool = False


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


def find_existing_single_video_files(output_dir: str, title: str) -> list[Path]:
    """Tekil video için hedef alt klasörde daha önce indirilmiş medya dosyalarını bulur."""
    clean_title = (title or "").strip()
    if not clean_title or not output_dir:
        return []
    outtmpl = str(Path(output_dir) / "%(title).80s" / "%(title).80s.%(ext)s")
    try:
        ydl = YoutubeDL({"outtmpl": outtmpl, "windowsfilenames": True, "quiet": True, "no_warnings": True})
        prepared = Path(ydl.prepare_filename({"title": clean_title, "ext": "mp4"}))
    except Exception:
        return []
    target_dir = prepared.parent
    if not target_dir.is_dir():
        return []
    try:
        return sorted(
            p for p in target_dir.iterdir()
            if p.is_file() and p.suffix.lower() in MEDIA_FILE_EXTS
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

    if req.sponsorblock and not has_ffmpeg:
        raise RuntimeError("SponsorBlock ile bölüm kesme için FFmpeg gereklidir.")

    if req.download_playlist:
        outtmpl = str(
            Path(req.output_dir)
            / "%(playlist_title,title).80s"
            / "%(playlist_index&{:02d} - |)s%(title).80s.%(ext)s"
        )
    else:
        outtmpl = str(Path(req.output_dir) / "%(title).80s" / "%(title).80s.%(ext)s")

    opts: dict[str, Any] = {
        "outtmpl": outtmpl,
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

    if req.overwrite_existing:
        opts["overwrites"] = True
        opts["continuedl"] = False
    elif req.download_archive and req.download_archive.strip():
        opts["download_archive"] = req.download_archive.strip()

    if req.download_playlist and req.playlist_items.strip():
        opts["playlist_items"] = req.playlist_items.strip()

    if has_time_range:
        opts["download_ranges"] = download_range_func(
            [],
            [[start_sec or 0.0, end_sec if end_sec is not None else float("inf")]],
        )

    if req.cookies_browser and req.cookies_browser != "none":
        opts["cookiesfrombrowser"] = (req.cookies_browser, None, None, None)

    if req.ffmpeg_location:
        opts["ffmpeg_location"] = req.ffmpeg_location
    if logger is not None:
        opts["logger"] = logger
    if progress_hook is not None:
        opts["progress_hooks"] = [progress_hook]
    if postprocessor_hook is not None:
        opts["postprocessor_hooks"] = [postprocessor_hook]

    postprocessors: list[dict[str, Any]] = []

    if req.sponsorblock:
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

    if req.mode == "audio":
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

    if req.embed_metadata:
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


def fetch_video_info(
    url: str,
    cancel_event: threading.Event,
    log_cb: Callable[[str], None] | None = None,
    cookies_browser: str = "none",
    include_playlist: bool = False,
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
    if cookies_browser and cookies_browser != "none":
        opts["cookiesfrombrowser"] = (cookies_browser, None, None, None)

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
    )


class _GuiYoutubeDL(YoutubeDL):
    """Altyazı indirme hatalarında (ör. HTTP 429) yeniden deneyen ve videoyu kesmeyen sarmalayıcı."""

    def __init__(self, params: dict[str, Any] | None = None, auto_init: bool = True) -> None:
        super().__init__(params=params, auto_init=auto_init)
        self.downloaded_subtitles: dict[str, str] = {}
        self.missing_subtitles: list[str] = []
        self.last_info_dict: dict[str, Any] | None = None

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

    def _progress_hook(data: dict[str, Any]) -> None:
        nonlocal last_filepath
        if cancel_event.is_set():
            raise UserCancelledError("İptal edildi")

        status = data.get("status")
        filename = data.get("filename") or ""
        if filename:
            last_filepath = filename

        info_dict = data.get("info_dict") or {}
        pl_index = info_dict.get("playlist_index")
        pl_count = info_dict.get("n_entries") or info_dict.get("playlist_count")
        pl_title = info_dict.get("playlist_title") or info_dict.get("title") or ""

        if status == "downloading":
            downloaded = data.get("downloaded_bytes") or 0
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            percent = 0.0
            if total and total > 0:
                percent = max(0.0, min(100.0, (downloaded / total) * 100.0))

            speed = data.get("speed")
            speed_str = f"{format_bytes(speed)}/sn" if speed else strip_ansi(str(data.get("_speed_str") or "-")).strip()

            eta = data.get("eta")
            eta_str = format_duration(eta) if eta is not None else strip_ansi(str(data.get("_eta_str") or "-")).strip()

            progress_cb({
                "phase": "downloading",
                "percent": percent,
                "has_total": bool(total and total > 0),
                "speed_str": speed_str,
                "eta_str": eta_str,
                "downloaded_str": format_bytes(downloaded),
                "total_str": format_bytes(total) if total else "?",
                "filename": Path(filename).name if filename else "",
                "title": str(pl_title),
                "playlist_index": pl_index,
                "playlist_count": pl_count,
            })
        elif status == "finished":
            progress_cb({
                "phase": "downloaded",
                "percent": 100.0,
                "has_total": True,
                "speed_str": "",
                "eta_str": "0:00",
                "filename": Path(filename).name if filename else "",
                "title": str(pl_title),
                "playlist_index": pl_index,
                "playlist_count": pl_count,
            })

    def _postprocessor_hook(data: dict[str, Any]) -> None:
        nonlocal last_filepath
        if cancel_event.is_set():
            raise UserCancelledError("İptal edildi")

        status = data.get("status")
        info_dict = data.get("info_dict") or {}
        filepath = info_dict.get("filepath") or ""
        if filepath:
            last_filepath = filepath

        if status == "started":
            progress_cb({
                "phase": "postprocessing",
                "postprocessor": data.get("postprocessor", ""),
            })
        elif status == "finished":
            progress_cb({
                "phase": "postprocessed",
                "filepath": last_filepath,
                "title": str(info_dict.get("playlist_title") or info_dict.get("title") or ""),
            })

    opts = build_ydl_options(
        req,
        logger=GuiLogger(log_cb),
        progress_hook=_progress_hook,
        postprocessor_hook=_postprocessor_hook,
    )

    if req.download_archive and req.download_archive.strip():
        Path(req.download_archive.strip()).parent.mkdir(parents=True, exist_ok=True)

    with _GuiYoutubeDL(opts) as ydl:
        ydl.download([req.url])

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

    return last_filepath
