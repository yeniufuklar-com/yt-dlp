"""Eksik altyazılar için ücretsiz Google Translate (.srt) yedek çevirisi ve FFmpeg gömme yardımcıları."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

from gui.config import get_repo_root


def _ensure_yt_dlp_importable() -> None:
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        repo_root = str(get_repo_root())
        if repo_root not in sys.path:
            sys.path.insert(0, repo_root)


_ensure_yt_dlp_importable()

from yt_dlp import YoutubeDL  # noqa: E402
from yt_dlp.utils import ISO639Utils  # noqa: E402

GOOGLE_TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
_SEP_TOKEN = "[[[SUB_SEP]]]"
_SEP_SPLIT_RE = re.compile(r"\s*\[\[?\s*SUB[\s_]*SEP\s*\]?\]\]\s*", re.IGNORECASE)
_STREAM_SUB_RE = re.compile(r"Stream #\d+:\d+.*:\s*Subtitle:", re.IGNORECASE)
_WIN_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0

_SUB_DISPLAY_NAMES: dict[str, str] = {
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


def parse_srt(text: str) -> list[tuple[str, str, str]]:
    """SRT metnini (sıra_no, zaman_satırı, altyazı_metni) üçlülerine ayrıştırır."""
    cleaned = (text or "").lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n{2,}", cleaned.strip())
    cues: list[tuple[str, str, str]] = []
    for block in blocks:
        lines = block.split("\n")
        if len(lines) < 2:
            continue
        if "-->" in lines[1]:
            idx_line = lines[0].strip()
            ts_line = lines[1].strip()
            body = "\n".join(lines[2:]).strip()
            cues.append((idx_line, ts_line, body))
        elif "-->" in lines[0]:
            ts_line = lines[0].strip()
            body = "\n".join(lines[1:]).strip()
            cues.append((str(len(cues) + 1), ts_line, body))
    return cues


def format_srt(cues: list[tuple[str, str, str]]) -> str:
    """Ayrıştırılmış SRT öğelerini standart SRT metnine geri dönüştürür."""
    parts: list[str] = []
    for i, (idx_line, ts_line, body) in enumerate(cues, start=1):
        idx = idx_line or str(i)
        parts.append(f"{idx}\n{ts_line}\n{body}\n")
    return "\n".join(parts)


def normalize_google_translate_lang(code: str) -> str:
    """Altyazı dil kodunu Google Translate API'sinin beklediği dil koduna çevirir."""
    raw = (code or "").strip().lower()
    if raw.endswith("-orig"):
        raw = raw[:-5]
    if raw in ("zh-hans", "zh-cn", "zh_cn"):
        return "zh-CN"
    if raw in ("zh-hant", "zh-tw", "zh_tw"):
        return "zh-TW"
    if raw == "iw":
        return "he"
    return re.split(r"[-_]", raw)[0] or "tr"


def _request_google_translate(
    text: str,
    target_lang: str,
    source_lang: str = "auto",
    timeout: int = 20,
    opener=None,
) -> str:
    params = urllib.parse.urlencode({
        "client": "gtx",
        "sl": source_lang or "auto",
        "tl": normalize_google_translate_lang(target_lang),
        "dt": "t",
    })
    url = f"{GOOGLE_TRANSLATE_URL}?{params}"
    body = urllib.parse.urlencode({"q": text}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        },
        method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    with open_fn(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
    payload = json.loads(raw)
    if not isinstance(payload, list) or not payload or not isinstance(payload[0], list):
        raise ValueError("Çeviri yanıtı beklenmeyen biçimde geldi.")
    return "".join(str(seg[0]) for seg in payload[0] if isinstance(seg, list) and seg and seg[0] is not None)


def _translate_nonempty_batch(
    batch: list[str],
    target_lang: str,
    source_lang: str = "auto",
    cancel_event: threading.Event | None = None,
    opener=None,
) -> list[str]:
    if cancel_event is not None and cancel_event.is_set():
        raise RuntimeError("Çeviri kullanıcı tarafından iptal edildi.")
    if not batch:
        return []
    if len(batch) == 1:
        translated_single = _request_google_translate(
            batch[0],
            target_lang=target_lang,
            source_lang=source_lang,
            opener=opener,
        )
        return [translated_single.strip() or batch[0]]

    joined = f"\n{_SEP_TOKEN}\n".join(batch)
    translated_blob = _request_google_translate(
        joined,
        target_lang=target_lang,
        source_lang=source_lang,
        opener=opener,
    )
    parts = [p.strip() for p in _SEP_SPLIT_RE.split(translated_blob)]
    if len(parts) == len(batch):
        return [p or orig for p, orig in zip(parts, batch)]

    mid = len(batch) // 2
    left = _translate_nonempty_batch(
        batch[:mid],
        target_lang=target_lang,
        source_lang=source_lang,
        cancel_event=cancel_event,
        opener=opener,
    )
    right = _translate_nonempty_batch(
        batch[mid:],
        target_lang=target_lang,
        source_lang=source_lang,
        cancel_event=cancel_event,
        opener=opener,
    )
    return left + right


def translate_texts_google(
    texts: list[str],
    target_lang: str,
    source_lang: str = "auto",
    cancel_event: threading.Event | None = None,
    opener=None,
    progress_cb: Callable[[int, int], None] | None = None,
) -> list[str]:
    """Metin listesini Google Translate ile toplu olarak çevirir (boş satırları korur)."""
    result = list(texts)
    nonempty_indices = [i for i, txt in enumerate(texts) if txt and txt.strip()]
    total = len(nonempty_indices)
    if total == 0:
        return result

    max_items = 25
    max_chars = 2600
    pos = 0
    done = 0
    while pos < total:
        batch_indices: list[int] = []
        batch_texts: list[str] = []
        chars = 0
        while pos < total and len(batch_indices) < max_items:
            idx = nonempty_indices[pos]
            txt = texts[idx]
            if batch_indices and chars + len(txt) > max_chars:
                break
            batch_indices.append(idx)
            batch_texts.append(txt)
            chars += len(txt) + len(_SEP_TOKEN) + 2
            pos += 1

        translated_batch = _translate_nonempty_batch(
            batch_texts,
            target_lang=target_lang,
            source_lang=source_lang,
            cancel_event=cancel_event,
            opener=opener,
        )
        for idx, tr_txt in zip(batch_indices, translated_batch):
            result[idx] = tr_txt
        done += len(batch_indices)
        if progress_cb is not None:
            progress_cb(done, total)

    return result


def translate_srt_file(
    source_srt: Path,
    target_srt: Path,
    target_lang: str,
    source_lang: str = "auto",
    progress_cb: Callable[[int, int], None] | None = None,
    cancel_event: threading.Event | None = None,
    opener=None,
) -> Path:
    """Kaynak .srt dosyasının zaman damgalarını koruyarak metinlerini hedef dile çevirir."""
    raw = source_srt.read_text(encoding="utf-8", errors="replace")
    cues = parse_srt(raw)
    if not cues:
        raise ValueError(f"Kaynak altyazı dosyasında geçerli SRT satırı bulunamadı: {source_srt.name}")

    bodies = [cue[2] for cue in cues]
    translated_bodies = translate_texts_google(
        bodies,
        target_lang=target_lang,
        source_lang=source_lang,
        cancel_event=cancel_event,
        opener=opener,
        progress_cb=progress_cb,
    )
    out_cues = [(idx, ts, tr_body) for (idx, ts, _orig), tr_body in zip(cues, translated_bodies)]
    target_srt.parent.mkdir(parents=True, exist_ok=True)
    target_srt.write_text(format_srt(out_cues), encoding="utf-8")
    return target_srt


def _resolve_srt_candidate(raw_path: str | Path) -> Path | None:
    p = Path(raw_path)
    if p.is_file() and p.suffix.lower() == ".srt":
        return p
    srt_alt = p.with_suffix(".srt")
    if srt_alt.is_file():
        return srt_alt
    return None


def _source_lang_priority(lang: str) -> tuple[int, str]:
    cl = (lang or "").lower()
    if cl == "en-orig":
        return (0, cl)
    if cl == "en" or cl.startswith("en-"):
        return (1, cl)
    if cl.endswith("-orig"):
        return (2, cl)
    return (3, cl)


def pick_best_source_srt(
    downloaded_subs: dict[str, str],
    video_dir: Path | None = None,
) -> Path | None:
    """Çeviri için en uygun kaynak .srt dosyasını seçer (en-orig > en > *-orig > ilk .srt)."""
    candidates: list[tuple[str, Path]] = []
    for lang, raw_path in (downloaded_subs or {}).items():
        resolved = _resolve_srt_candidate(raw_path)
        if resolved is not None:
            candidates.append((lang, resolved))

    if not candidates and video_dir and video_dir.is_dir():
        try:
            for srt_file in sorted(video_dir.glob("*.srt")):
                if not srt_file.is_file():
                    continue
                stem_parts = srt_file.stem.rsplit(".", 1)
                guess_lang = stem_parts[1] if len(stem_parts) == 2 else ""
                candidates.append((guess_lang, srt_file))
        except OSError:
            pass

    if not candidates:
        return None

    candidates.sort(key=lambda item: _source_lang_priority(item[0]))
    return candidates[0][1]


def pick_fallback_orig_lang(
    subtitles: dict[str, Any] | None,
    automatic_captions: dict[str, Any] | None,
    excluded: set[str] | None = None,
) -> str | None:
    """Hiç .srt inmediğinde doğrudan (tlang olmayan) en uygun orijinal altyazı dilini seçer."""
    skip = {c.lower() for c in (excluded or set())}

    def _valid(code: str) -> bool:
        cl = (code or "").strip().lower()
        return bool(cl) and cl != "live_chat" and not cl.startswith("live_chat") and cl not in skip

    if isinstance(subtitles, dict):
        manual_codes = [str(k).strip() for k in subtitles.keys() if _valid(str(k))]
        for code in manual_codes:
            cl = code.lower()
            if cl == "en" or cl.startswith("en-"):
                return code
        if manual_codes:
            return manual_codes[0]

    if isinstance(automatic_captions, dict):
        auto_orig_codes = [
            str(k).strip()
            for k in automatic_captions.keys()
            if _valid(str(k)) and str(k).strip().lower().endswith("-orig")
        ]
        for code in auto_orig_codes:
            if code.lower() == "en-orig" or code.lower().startswith("en-"):
                return code
        if auto_orig_codes:
            return auto_orig_codes[0]

        for k in automatic_captions.keys():
            code = str(k).strip()
            if _valid(code) and (code.lower() == "en" or code.lower().startswith("en-")):
                return code

    return None


def download_temp_source_srt(
    url: str,
    source_lang: str,
    temp_dir: Path,
    ffmpeg_location: str | None = None,
    cookies_browser: str = "none",
    log_cb: Callable[[str], None] | None = None,
    proxy: str = "",
    js_runtime: tuple[str, str] | None = None,
    cookies_file: str = "",
) -> Path | None:
    """Videonun tek bir orijinal altyazısını geçici klasöre .srt olarak indirir."""
    temp_dir.mkdir(parents=True, exist_ok=True)
    opts: dict[str, Any] = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [source_lang],
        "subtitlesformat": "srt/best",
        "outtmpl": str(temp_dir / "source.%(ext)s"),
        "quiet": True,
        "no_warnings": False,
        "nocolor": True,
        "ignoreerrors": True,
    }
    if cookies_browser == "file":
        cleaned_file = (cookies_file or "").strip()
        if cleaned_file and Path(cleaned_file).expanduser().is_file():
            opts["cookiefile"] = str(Path(cleaned_file).expanduser())
    elif cookies_browser and cookies_browser != "none":
        opts["cookiesfrombrowser"] = (cookies_browser, None, None, None)
    if proxy and proxy.strip():
        opts["proxy"] = proxy.strip()
    if js_runtime and js_runtime[0]:
        rt_name, rt_path = js_runtime
        opts["js_runtimes"] = {rt_name: {"path": rt_path} if rt_path else {}}
    if ffmpeg_location:
        opts["ffmpeg_location"] = ffmpeg_location
        opts["postprocessors"] = [
            {
                "key": "FFmpegSubtitlesConvertor",
                "format": "srt",
                "when": "before_dl",
            }
        ]
    if log_cb is not None:
        class _MiniLogger:
            def debug(self, msg: Any) -> None:
                pass
            def info(self, msg: Any) -> None:
                text = str(msg).strip()
                if text:
                    log_cb(text)
            def warning(self, msg: Any) -> None:
                text = str(msg).strip()
                if text:
                    log_cb(f"UYARI: {text}")
            def error(self, msg: Any) -> None:
                text = str(msg).strip()
                if text:
                    log_cb(f"UYARI: {text}")
        opts["logger"] = _MiniLogger()

    with YoutubeDL(opts) as ydl:
        ydl.download([url])

    srt_files = sorted(temp_dir.glob("*.srt"))
    return srt_files[0] if srt_files else None


def count_subtitle_streams(video_path: Path, ffmpeg_location: str) -> int:
    """FFmpeg çıktısından videodaki mevcut altyazı akışı sayısını okur."""
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": 20,
    }
    if _WIN_CREATE_NO_WINDOW:
        kwargs["creationflags"] = _WIN_CREATE_NO_WINDOW

    res = subprocess.run([ffmpeg_location, "-hide_banner", "-i", str(video_path)], **kwargs)
    output = (res.stderr or "") + "\n" + (res.stdout or "")
    return sum(1 for line in output.splitlines() if _STREAM_SUB_RE.search(line))


def embed_additional_subtitles_ffmpeg(
    video_path: Path,
    new_subs: list[tuple[str, Path]],
    ffmpeg_location: str,
) -> bool:
    """Mevcut video, ses ve altyazı kanallarını bozmadan yeni .srt dosyalarını ek kanal olarak gömer."""
    if not new_subs or not video_path.is_file():
        return False
    ext = video_path.suffix.lower()
    if ext not in (".mkv", ".mp4", ".mov", ".m4a"):
        return False

    existing_sub_count = count_subtitle_streams(video_path, ffmpeg_location)
    cmd: list[str] = [ffmpeg_location, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path)]
    for _lang, srt_path in new_subs:
        cmd.extend(["-i", str(srt_path)])

    cmd.extend(["-map", "0"])
    for idx in range(len(new_subs)):
        cmd.extend(["-map", f"{idx + 1}:0"])
    cmd.extend(["-c", "copy"])

    sub_codec = "mov_text" if ext in (".mp4", ".mov", ".m4a") else "srt"
    for idx, (lang_code, _srt_path) in enumerate(new_subs):
        out_sub_idx = existing_sub_count + idx
        cmd.extend([f"-c:s:{out_sub_idx}", sub_codec])
        base = re.split(r"[-_]", (lang_code or "").lower())[0]
        iso_code = ISO639Utils.short2long(base) or (base if len(base) == 3 else "")
        if iso_code:
            cmd.extend([f"-metadata:s:s:{out_sub_idx}", f"language={iso_code}"])
        display = _SUB_DISPLAY_NAMES.get(base) or lang_code.upper()
        title = f"{display} (Otomatik Çeviri)"
        cmd.extend([
            f"-metadata:s:s:{out_sub_idx}", f"title={title}",
            f"-metadata:s:s:{out_sub_idx}", f"handler_name={title}",
        ])

    tmp_out = video_path.with_name(f"{video_path.stem}.subtmp{video_path.suffix}")
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": 120,
    }
    if _WIN_CREATE_NO_WINDOW:
        kwargs["creationflags"] = _WIN_CREATE_NO_WINDOW

    try:
        res = subprocess.run([*cmd, str(tmp_out)], **kwargs)
        if res.returncode != 0 or not tmp_out.is_file() or tmp_out.stat().st_size <= 0:
            detail = (res.stderr or res.stdout or "").strip()
            raise RuntimeError(f"FFmpeg altyazı gömme başarısız oldu: {detail or res.returncode}")
        os.replace(tmp_out, video_path)
        return True
    finally:
        if tmp_out.exists():
            try:
                tmp_out.unlink()
            except OSError:
                pass
