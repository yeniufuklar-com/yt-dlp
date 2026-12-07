"""15 dilli yerelleştirme (i18n) ve RTL/belge yolu çözümleme motoru."""

from __future__ import annotations

import ctypes
import json
import locale
import os
import sys
from pathlib import Path
from typing import Any

from gui.config import get_repo_root

SUPPORTED_LANGUAGES: list[tuple[str, str]] = [
    ("tr", "Türkçe"),
    ("en", "English"),
    ("de", "Deutsch"),
    ("fr", "Français"),
    ("ar", "العربية"),
    ("ru", "Русский"),
    ("fa", "فارسی"),
    ("el", "Ελληνικά"),
    ("it", "Italiano"),
    ("es", "Español"),
    ("az", "Azərbaycan dili"),
    ("pt", "Português"),
    ("zh", "中文 (简体)"),
    ("ja", "日本語"),
    ("hi", "हिन्दी"),
]

SUPPORTED_LANG_CODES: set[str] = {code for code, _ in SUPPORTED_LANGUAGES}
LANG_CODE_TO_NAME: dict[str, str] = dict(SUPPORTED_LANGUAGES)
RTL_LANGUAGES: set[str] = {"ar", "fa"}

_WIN_LANG_ID_MAP: dict[int, str] = {
    0x01: "ar",
    0x07: "de",
    0x08: "el",
    0x09: "en",
    0x0A: "es",
    0x0C: "fr",
    0x10: "it",
    0x11: "ja",
    0x16: "pt",
    0x19: "ru",
    0x1F: "tr",
    0x29: "fa",
    0x2C: "az",
    0x39: "hi",
    0x04: "zh",
}

_LOCALE_CACHE: dict[str, dict[str, str]] = {}
_CURRENT_LANG: str = "tr"


def _get_gui_resource_dir(subdir: str) -> Path:
    """Kaynak veya PyInstaller MEIPASS içinden gui alt klasörünü döndürür."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        cand = Path(meipass) / "gui" / subdir
        if cand.is_dir():
            return cand
    module_dir = Path(__file__).resolve().parent / subdir
    if module_dir.is_dir():
        return module_dir
    return get_repo_root() / "gui" / subdir


def get_locales_dir() -> Path:
    return _get_gui_resource_dir("locales")


def get_docs_dir() -> Path:
    return _get_gui_resource_dir("docs")


def normalize_lang_code(code: str | None, default: str = "en") -> str:
    """Ham dil kodunu desteklenen 2 harfli koda normalize eder."""
    raw = (code or "").strip().lower()
    if not raw:
        return default
    short = raw.split(".", 1)[0].replace("_", "-").split("-", 1)[0]
    if short in SUPPORTED_LANG_CODES:
        return short
    return default


def detect_system_language() -> str:
    """İşletim sisteminin arayüz dilini algılar; desteklenmiyorsa İngilizceye düşer."""
    if sys.platform == "win32":
        try:
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()  # type: ignore[attr-defined]
            primary = int(lang_id) & 0xFF
            if primary in _WIN_LANG_ID_MAP:
                return _WIN_LANG_ID_MAP[primary]
        except Exception:
            pass

    for env_key in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        val = (os.environ.get(env_key) or "").strip()
        if val and val.lower() not in ("c", "posix", "c.utf-8"):
            matched = normalize_lang_code(val, default="")
            if matched:
                return matched

    try:
        loc_code = locale.getlocale()[0]
        if loc_code:
            matched = normalize_lang_code(loc_code, default="")
            if matched:
                return matched
    except Exception:
        pass

    return "en"


def load_locale(code: str) -> dict[str, str]:
    """İstenen dilin JSON sözlüğünü yükler ve önbelleğe alır."""
    norm = normalize_lang_code(code, default="en")
    if norm in _LOCALE_CACHE:
        return _LOCALE_CACHE[norm]

    path = get_locales_dir() / f"{norm}.json"
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            parsed = {str(k): str(v) for k, v in raw.items()}
            _LOCALE_CACHE[norm] = parsed
            return parsed
    except (OSError, ValueError, TypeError):
        pass
    return {}


def clear_locale_cache() -> None:
    """Testler veya dinamik yeniden yüklemeler için sözlük önbelleğini temizler."""
    _LOCALE_CACHE.clear()


def set_language(code: str) -> str:
    """Aktif arayüz dilini ayarlar ve geçerli dil kodunu döndürür."""
    global _CURRENT_LANG
    norm = normalize_lang_code(code, default="en")
    load_locale(norm)
    _CURRENT_LANG = norm
    return _CURRENT_LANG


def get_language() -> str:
    """Aktif arayüz dil kodunu döndürür."""
    return _CURRENT_LANG


def is_rtl(code: str | None = None) -> bool:
    """Belirtilen veya aktif dilin sağdan sola (RTL) olup olmadığını döndürür."""
    target = normalize_lang_code(code, default=_CURRENT_LANG) if code is not None else _CURRENT_LANG
    return target in RTL_LANGUAGES


def t(key: str, **kwargs: Any) -> str:
    """Çeviri anahtarını aktif dilde (yoksa en -> tr -> anahtar) çözümler."""
    cur_map = load_locale(_CURRENT_LANG)
    val = cur_map.get(key)
    if val is None and _CURRENT_LANG != "en":
        val = load_locale("en").get(key)
    if val is None and _CURRENT_LANG != "tr":
        val = load_locale("tr").get(key)
    if val is None:
        val = key
    if kwargs:
        try:
            return val.format(**kwargs)
        except Exception:
            return val
    return val


def get_doc_path(kind: str, lang: str | None = None) -> Path | None:
    """Belirtilen türdeki (HOWTO veya README) belge yolunu seçili dile göre döndürür."""
    docs_dir = get_docs_dir()
    code = normalize_lang_code(lang, default=_CURRENT_LANG) if lang is not None else _CURRENT_LANG
    for cand_code in (code, "en", "tr"):
        cand = docs_dir / f"{kind}.{cand_code}.md"
        if cand.is_file():
            return cand
    return None
