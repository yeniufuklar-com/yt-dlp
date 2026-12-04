"""Derleme sırasında otomatik sürüm yükseltme yardımcıları."""

from __future__ import annotations

import re
from pathlib import Path

VERSION_RE = re.compile(
    r'^(APP_VERSION\s*=\s*["\'])(\d+)\.(\d+)\.(\d+)(["\'])$',
    re.MULTILINE,
)


def _default_init_path() -> Path:
    return Path(__file__).resolve().parent / "__init__.py"


def read_version(init_path: Path | None = None) -> str:
    """gui/__init__.py içindeki APP_VERSION değerini okur."""
    path = init_path or _default_init_path()
    text = path.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if not match:
        raise ValueError(f"APP_VERSION bulunamadı veya biçimi geçersiz: {path}")
    return f"{match.group(2)}.{match.group(3)}.{match.group(4)}"


def bump_minor_version(init_path: Path | None = None) -> tuple[str, str]:
    """APP_VERSION değerinin minor bileşenini +1 artırır ve patch'i 0 yapar."""
    path = init_path or _default_init_path()
    text = path.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if not match:
        raise ValueError(f"APP_VERSION bulunamadı veya biçimi geçersiz: {path}")

    major = int(match.group(2))
    minor = int(match.group(3))
    patch = int(match.group(4))
    old_version = f"{major}.{minor}.{patch}"
    new_version = f"{major}.{minor + 1}.0"

    updated_text = (
        text[:match.start()]
        + f"{match.group(1)}{new_version}{match.group(5)}"
        + text[match.end():]
    )
    path.write_text(updated_text, encoding="utf-8")
    return old_version, new_version


def bump_patch_version(init_path: Path | None = None) -> tuple[str, str]:
    """APP_VERSION değerinin patch bileşenini +1 artırır (örn. 1.2.0 -> 1.2.1)."""
    path = init_path or _default_init_path()
    text = path.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if not match:
        raise ValueError(f"APP_VERSION bulunamadı veya biçimi geçersiz: {path}")

    major = int(match.group(2))
    minor = int(match.group(3))
    patch = int(match.group(4))
    old_version = f"{major}.{minor}.{patch}"
    new_version = f"{major}.{minor}.{patch + 1}"

    updated_text = (
        text[:match.start()]
        + f"{match.group(1)}{new_version}{match.group(5)}"
        + text[match.end():]
    )
    path.write_text(updated_text, encoding="utf-8")
    return old_version, new_version
