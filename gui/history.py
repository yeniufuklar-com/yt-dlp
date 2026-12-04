"""Son 20 indirme geçmişi kalıcı yönetimi."""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from gui.config import get_config_path

HISTORY_FILENAME = "history.json"
MAX_HISTORY_ITEMS = 20


@dataclass
class HistoryEntry:
    """Tek bir indirme geçmişi kaydı."""

    timestamp: str
    title: str
    url: str
    mode: str
    output_format: str
    output_dir: str
    status: str  # "Tamamlandı" | "Duraklatıldı" | "İptal" | "Hata"
    filepath: str = ""
    is_playlist: bool = False
    archive_file: str = ""
    completed_items: int = 0
    total_items: int = 0
    request_params: dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def now_timestamp() -> str:
        return dt.datetime.now().strftime("%d.%m.%Y %H:%M")

    def is_unfinished(self) -> bool:
        """İndirmenin yarım kalıp kalmadığını döndürür."""
        if self.status in ("Duraklatıldı", "Hata"):
            return True
        if self.status == "İptal" and bool(self.archive_file):
            return True
        return False

    def format_progress(self) -> str:
        """Geçmiş tablosu için indirilen / toplam öğe metnini üretir."""
        if self.is_playlist:
            if self.total_items > 0:
                if self.status == "Tamamlandı" and self.completed_items >= self.total_items:
                    return f"{self.completed_items} / {self.total_items}"
                return f"{self.completed_items} / {self.total_items} indi"
            if self.completed_items > 0:
                return f"{self.completed_items} indi"
            return "-"
        if self.total_items > 0:
            return f"{self.completed_items} / {self.total_items}"
        return "1 / 1" if self.status == "Tamamlandı" else "0 / 1"


def get_history_path() -> Path:
    """Taşınabilir history.json dosya yolunu config.json ile aynı klasörde döndürür."""
    return get_config_path().with_name(HISTORY_FILENAME)


def _safe_int(val: Any) -> int:
    try:
        return max(0, int(val))
    except (TypeError, ValueError):
        return 0


def load_history(history_path: Path | None = None) -> list[HistoryEntry]:
    """Geçmiş kayıtlarını diskten okur; bozuksa boş liste döndürür."""
    path = history_path or get_history_path()
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        entries: list[HistoryEntry] = []
        for item in raw[:MAX_HISTORY_ITEMS]:
            if not isinstance(item, dict):
                continue
            entries.append(
                HistoryEntry(
                    timestamp=str(item.get("timestamp", "")),
                    title=str(item.get("title", "Başlıksız Medya")),
                    url=str(item.get("url", "")),
                    mode=str(item.get("mode", "video")),
                    output_format=str(item.get("output_format", "")),
                    output_dir=str(item.get("output_dir", "")),
                    status=str(item.get("status", "Tamamlandı")),
                    filepath=str(item.get("filepath", "")),
                    is_playlist=bool(item.get("is_playlist", False)),
                    archive_file=str(item.get("archive_file", "")),
                    completed_items=_safe_int(item.get("completed_items", 0)),
                    total_items=_safe_int(item.get("total_items", 0)),
                    request_params=(
                        dict(item["request_params"])
                        if isinstance(item.get("request_params"), dict)
                        else {}
                    ),
                )
            )
        return entries
    except (OSError, ValueError, TypeError):
        return []


def save_history(entries: list[HistoryEntry], history_path: Path | None = None) -> bool:
    """Geçmiş listesini (en fazla MAX_HISTORY_ITEMS) diske kaydeder."""
    path = history_path or get_history_path()
    trimmed = entries[:MAX_HISTORY_ITEMS]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps([asdict(e) for e in trimmed], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False


def add_history_entry(
    entry: HistoryEntry,
    history_path: Path | None = None,
    max_items: int = MAX_HISTORY_ITEMS,
) -> list[HistoryEntry]:
    """Yeni kaydı en üste ekler, sınırı korur ve diske yazar."""
    entries = load_history(history_path)
    entries.insert(0, entry)
    entries = entries[:max_items]
    save_history(entries, history_path)
    return entries


def upsert_history_entry(
    entry: HistoryEntry,
    history_path: Path | None = None,
    max_items: int = MAX_HISTORY_ITEMS,
    replace_archive: str = "",
) -> list[HistoryEntry]:
    """Arşiv yolu eşleşen yarım kalmış kaydı günceller veya yeni kayıt ekler."""
    entries = load_history(history_path)
    if replace_archive:
        entries = [e for e in entries if e.archive_file != replace_archive]
    entries.insert(0, entry)
    entries = entries[:max_items]
    save_history(entries, history_path)
    return entries


def delete_history_entry(index: int, history_path: Path | None = None) -> list[HistoryEntry]:
    """Belirtilen sıradaki geçmiş kaydını siler."""
    entries = load_history(history_path)
    if 0 <= index < len(entries):
        entries.pop(index)
        save_history(entries, history_path)
    return entries


def clear_history(history_path: Path | None = None) -> list[HistoryEntry]:
    """Tüm geçmiş kayıtlarını temizler."""
    save_history([], history_path)
    return []
