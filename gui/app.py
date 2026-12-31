"""Yeni Ufuklar - Medya İndirici için 15 dilli, çapraz platform tkinter/ttk grafik arayüzü."""

from __future__ import annotations

import collections
import ctypes
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk
from typing import Any, Callable

from gui import APP_NAME, APP_VERSION, BRAND_NAME, BRAND_RED, FORK_REPO
from gui.i18n import (
    LANG_CODE_TO_NAME,
    SUPPORTED_LANGUAGES,
    detect_system_language,
    get_doc_path,
    get_language,
    is_rtl,
    set_language,
    t,
)
from gui.backend import (
    LANGUAGE_DISPLAY_NAMES,
    AudioTrack,
    DownloadRequest,
    PlaylistItem,
    SubtitleTrack,
    UserCancelledError,
    VideoInfo,
    compute_archive_path,
    count_archive_entries,
    download_media,
    fetch_thumbnail_png_bytes,
    fetch_video_info,
    find_existing_single_video_files,
    format_bytes,
    format_playlist_range,
    parse_playlist_range,
    parse_rate_limit,
    translate_error,
)
from gui.config import (
    AppConfig,
    find_ffmpeg,
    get_app_dir,
    get_repo_root,
    load_config,
    open_folder,
    save_config,
)
from gui.history import (
    HistoryEntry,
    add_history_entry,
    clear_history,
    delete_history_entry,
    load_history,
    upsert_history_entry,
)
from gui.js_runtime import find_js_runtime, install_portable_deno
from gui.subtitle_translate import (
    download_temp_source_srt,
    embed_additional_subtitles_ffmpeg,
    translate_srt_file,
)
from gui.updater import (
    UpdateApplyResult,
    UpdateCheckResult,
    apply_binary_update,
    apply_git_update,
    apply_zip_source_update,
    check_for_updates,
    check_fork_branch_updates,
    check_git_updates,
    ensure_curl_cffi_installed,
    get_install_mode,
    is_frozen_app,
)

# Renk paleti (nötr açık tema)
BG_WINDOW = "#F5F7FA"
BG_CARD = "#FFFFFF"
BORDER_CARD = "#E2E8F0"
TEXT_PRIMARY = "#1F2937"
TEXT_SECONDARY = "#6B7280"
ACCENT_BLUE = "#2563EB"
ACCENT_BLUE_HOVER = "#1D4ED8"
ACCENT_BLUE_DISABLED = "#93C5FD"
DANGER_RED = "#DC2626"
DANGER_RED_HOVER = "#B91C1C"
SUCCESS_GREEN = "#15803D"
SUCCESS_BG = "#DCFCE7"
WARNING_AMBER = "#B45309"
WARNING_BG = "#FEF3C7"
NEUTRAL_BTN = "#E5E7EB"
NEUTRAL_BTN_HOVER = "#D1D5DB"

THEME_PALETTES: dict[str, dict[str, str]] = {
    "light": {
        "bg_window": "#F5F7FA",
        "bg_card": "#FFFFFF",
        "border_card": "#E2E8F0",
        "text_primary": "#1F2937",
        "text_secondary": "#6B7280",
        "accent_blue": "#2563EB",
        "accent_blue_hover": "#1D4ED8",
        "neutral_btn": "#E5E7EB",
        "neutral_btn_hover": "#D1D5DB",
        "entry_bg": "#FFFFFF",
        "pill_trough": "#E9EEF5",
        "pill_border": "#CBD5E1",
        "pill_hover": "#DCE5F0",
        "pill_fg": "#475569",
        "pill_hover_fg": "#1E293B",
        "success_bg": "#DCFCE7",
        "success_fg": "#15803D",
        "warning_bg": "#FEF3C7",
        "warning_fg": "#B45309",
        "tree_bg": "#FFFFFF",
        "attr_bg": "#F8FAFC",
    },
    "dark": {
        "bg_window": "#0F172A",
        "bg_card": "#1E293B",
        "border_card": "#334155",
        "text_primary": "#F1F5F9",
        "text_secondary": "#94A3B8",
        "accent_blue": "#3B82F6",
        "accent_blue_hover": "#2563EB",
        "neutral_btn": "#334155",
        "neutral_btn_hover": "#475569",
        "entry_bg": "#0F172A",
        "pill_trough": "#1E293B",
        "pill_border": "#334155",
        "pill_hover": "#334155",
        "pill_fg": "#CBD5E1",
        "pill_hover_fg": "#FFFFFF",
        "success_bg": "#14532D",
        "success_fg": "#86EFAC",
        "warning_bg": "#78350F",
        "warning_fg": "#FDE68A",
        "tree_bg": "#1E293B",
        "attr_bg": "#0F172A",
    },
}


def _get_filename_template_pairs() -> list[tuple[str, str]]:
    return [
        ("title", t("tpl.title")),
        ("uploader_title", t("tpl.uploader_title")),
        ("date_title", t("tpl.date_title")),
        ("index_title", t("tpl.index_title")),
    ]


def _get_rate_limit_values() -> list[str]:
    return [t("rate.unlimited"), "500K", "1M", "2M", "5M", "10M", "20M"]

def _get_video_quality_pairs() -> list[tuple[str, str]]:
    return [
        ("best", t("quality.best")),
        ("2160", "2160p (4K)"),
        ("1440", "1440p (2K)"),
        ("1080", "1080p (Full HD)"),
        ("720", "720p (HD)"),
        ("480", "480p"),
        ("360", "360p"),
    ]


def _get_video_format_pairs() -> list[tuple[str, str]]:
    return [
        ("mp4", t("format.mp4")),
        ("mkv", t("format.mkv")),
        ("webm", t("format.webm")),
        ("original", t("format.original")),
    ]


def _get_audio_format_pairs() -> list[tuple[str, str]]:
    return [
        ("mp3", t("format.mp3")),
        ("m4a", t("format.m4a")),
        ("opus", t("format.opus")),
        ("wav", t("format.wav")),
        ("flac", t("format.flac")),
    ]


def _get_browser_cookie_pairs() -> list[tuple[str, str]]:
    return [
        ("none", t("cookie.none")),
        ("chrome", "Google Chrome"),
        ("edge", "Microsoft Edge"),
        ("firefox", "Mozilla Firefox"),
        ("brave", "Brave"),
        ("opera", "Opera"),
        ("vivaldi", "Vivaldi"),
        ("file", t("cookie.file")),
    ]


VIDEO_QUALITY_LABELS: list[tuple[str, str]] = [
    ("best", "En İyi Kalite"),
    ("2160", "2160p (4K)"),
    ("1440", "1440p (2K)"),
    ("1080", "1080p (Full HD)"),
    ("720", "720p (HD)"),
    ("480", "480p"),
    ("360", "360p"),
]

VIDEO_FORMAT_LABELS: list[tuple[str, str]] = [
    ("mp4", "MP4 (H.264 · Önerilen)"),
    ("mkv", "MKV (Kayıpsız Kapsayıcı)"),
    ("webm", "WEBM"),
    ("original", "Orijinal (Otomatik)"),
]

AUDIO_FORMAT_LABELS: list[tuple[str, str]] = [
    ("mp3", "MP3 (En İyi)"),
    ("m4a", "M4A (En İyi)"),
    ("opus", "OPUS (En İyi)"),
    ("wav", "WAV (Kayıpsız)"),
    ("flac", "FLAC (Kayıpsız)"),
]

BROWSER_COOKIE_LABELS: list[tuple[str, str]] = [
    ("none", "Yok (Devre Dışı)"),
    ("chrome", "Google Chrome"),
    ("edge", "Microsoft Edge"),
    ("firefox", "Mozilla Firefox"),
    ("brave", "Brave"),
    ("opera", "Opera"),
    ("vivaldi", "Vivaldi"),
]


def _enable_windows_hidpi() -> None:
    """Windows üzerinde bulanık yazı sorununu önlemek için HiDPI farkındalığını açar."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # type: ignore[attr-defined]
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()  # type: ignore[attr-defined]
        except Exception:
            pass


def _pick_ui_font() -> tuple[str, str]:
    """Platforma uygun temiz sans-serif ve monospace yazı tiplerini seçer."""
    if sys.platform == "win32":
        return "Segoe UI", "Consolas"
    if sys.platform == "darwin":
        return "Helvetica Neue", "Menlo"
    return "DejaVu Sans", "DejaVu Sans Mono"


class ToolTip:
    """Fare imleciyle üzerine gelindiğinde küçük yardım ipucu baloncuğu gösterir."""

    def __init__(
        self,
        widget: tk.Widget,
        text: str | Callable[[], str],
        delay_ms: int = 420,
    ) -> None:
        self.widget = widget
        self._text_source = text
        self._delay_ms = delay_ms
        self._after_id: str | None = None
        self._tip_win: tk.Toplevel | None = None

        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Leave>", self._on_leave, add="+")
        widget.bind("<ButtonPress>", self._on_leave, add="+")
        widget.bind("<Destroy>", self._on_destroy, add="+")

    def _on_enter(self, _event: Any = None) -> None:
        self._cancel_scheduled()
        try:
            self._after_id = self.widget.after(self._delay_ms, self._show)
        except tk.TclError:
            self._after_id = None

    def _on_leave(self, _event: Any = None) -> None:
        self._cancel_scheduled()
        self._hide()

    def _on_destroy(self, event: Any = None) -> None:
        if event is None or getattr(event, "widget", None) is self.widget:
            self._cancel_scheduled()
            self._hide()

    def _cancel_scheduled(self) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _show(self) -> None:
        self._after_id = None
        try:
            if not self.widget.winfo_exists() or not self.widget.winfo_ismapped():
                return
            text = self._text_source() if callable(self._text_source) else str(self._text_source)
        except tk.TclError:
            return
        if not text.strip():
            return

        self._hide()
        win = tk.Toplevel(self.widget)
        self._tip_win = win
        win.wm_overrideredirect(True)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass

        outer = tk.Frame(win, bg="#334155", bd=0, highlightthickness=0)
        outer.pack(fill="both", expand=True)
        lbl = tk.Label(
            outer,
            text=text,
            justify="left",
            wraplength=310,
            bg="#1E293B",
            fg="#F8FAFC",
            font=("TkDefaultFont", 9),
            padx=9,
            pady=6,
        )
        lbl.pack(padx=1, pady=1)

        win.update_idletasks()
        tip_w = win.winfo_reqwidth()
        tip_h = win.winfo_reqheight()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()

        anchor_x = self.widget.winfo_rootx() + 10
        anchor_y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        if anchor_y + tip_h > screen_h - 24:
            anchor_y = max(12, self.widget.winfo_rooty() - tip_h - 6)
        pos_x = max(12, min(anchor_x, screen_w - tip_w - 12))
        win.geometry(f"+{pos_x}+{anchor_y}")

    def _hide(self) -> None:
        win = self._tip_win
        self._tip_win = None
        if win is not None:
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass


class PillTabBar(tk.Canvas):
    """Oval (hap biçimli) modern sekme seçici çubuğu."""

    def __init__(
        self,
        parent: tk.Widget,
        tabs: list[tuple[str, str]],
        active_font: tkfont.Font,
        inactive_font: tkfont.Font,
        on_select: Callable[[str], None],
        bg_window: str = BG_WINDOW,
        height: int = 36,
    ) -> None:
        self._tabs = list(tabs)
        self._active_font = active_font
        self._inactive_font = inactive_font
        self._on_select = on_select
        self._height = height
        self._pad = 4
        self._gap = 4
        self._active_key = self._tabs[0][0] if self._tabs else ""
        self._hover_key: str | None = None
        self._tab_boxes: list[tuple[str, str, int, int]] = []

        self._layout_tabs(tabs)

        super().__init__(
            parent,
            width=self._total_w,
            height=self._height,
            bg=bg_window,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Button-1>", self._on_click)
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self._redraw()

    def _layout_tabs(self, tabs: list[tuple[str, str]]) -> None:
        self._tabs = list(tabs)
        self._tab_boxes = []
        cursor_x = self._pad
        for key, label in self._tabs:
            pill_w = max(104, self._active_font.measure(label) + 38)
            self._tab_boxes.append((key, label, cursor_x, cursor_x + pill_w))
            cursor_x += pill_w + self._gap
        self._total_w = max(120, cursor_x - self._gap + self._pad + 1)

    def set_labels(self, tabs: list[tuple[str, str]]) -> None:
        self._layout_tabs(tabs)
        self.configure(width=self._total_w)
        self._redraw()

    def set_theme(self, palette: dict[str, str]) -> None:
        self._palette = palette
        self.configure(bg=palette["bg_window"])
        self._redraw()

    def select(self, key: str) -> None:
        if key != self._active_key:
            self._active_key = key
            self._redraw()

    def _hit_test(self, x: int, y: int) -> str | None:
        if not (0 <= y <= self._height):
            return None
        for key, _label, x0, x1 in self._tab_boxes:
            if x0 <= x <= x1:
                return key
        return None

    def _on_click(self, event: Any) -> None:
        key = self._hit_test(event.x, event.y)
        if key and key != self._active_key:
            self._active_key = key
            self._redraw()
            self._on_select(key)

    def _on_motion(self, event: Any) -> None:
        key = self._hit_test(event.x, event.y)
        if key != self._hover_key:
            self._hover_key = key
            self._redraw()

    def _on_leave(self, _event: Any = None) -> None:
        if self._hover_key is not None:
            self._hover_key = None
            self._redraw()

    def _draw_pill(
        self, x0: int, y0: int, x1: int, y1: int, fill: str, outline: str = ""
    ) -> None:
        d = y1 - y0
        r = d / 2.0
        self.create_oval(x0, y0, x0 + d, y1, fill=fill, outline="")
        self.create_oval(x1 - d, y0, x1, y1, fill=fill, outline="")
        self.create_rectangle(x0 + r, y0, x1 - r, y1, fill=fill, outline="")
        if outline:
            self.create_arc(
                x0, y0, x0 + d, y1, start=90, extent=180, style="arc", outline=outline, width=1
            )
            self.create_arc(
                x1 - d, y0, x1, y1, start=-90, extent=180, style="arc", outline=outline, width=1
            )
            self.create_line(x0 + r, y0, x1 - r, y0, fill=outline, width=1)
            self.create_line(x0 + r, y1, x1 - r, y1, fill=outline, width=1)

    def _redraw(self) -> None:
        self.delete("all")
        pal = getattr(self, "_palette", THEME_PALETTES["light"])
        # Dış kapsül çerçevesi
        self._draw_pill(1, 1, self._total_w - 2, self._height - 2, fill=pal["pill_trough"], outline=pal["pill_border"])

        py0 = self._pad
        py1 = self._height - 1 - self._pad
        cy = (py0 + py1) / 2.0
        for key, label, x0, x1 in self._tab_boxes:
            is_selected = key == self._active_key
            is_hovered = key == self._hover_key
            if is_selected:
                self._draw_pill(x0, py0, x1, py1, fill=pal["accent_blue"], outline=pal["accent_blue_hover"])
                text_fg = "#FFFFFF"
                font_use = self._active_font
            elif is_hovered:
                self._draw_pill(x0, py0, x1, py1, fill=pal["pill_hover"], outline="")
                text_fg = pal["pill_hover_fg"]
                font_use = self._inactive_font
            else:
                text_fg = pal["pill_fg"]
                font_use = self._inactive_font
            self.create_text(
                (x0 + x1) / 2.0,
                cy,
                text=label,
                fill=text_fg,
                font=font_use,
            )


class YtDlpGuiApp:
    """Ana Yeni Ufuklar - Medya İndirici masaüstü arayüzü denetleyicisi."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.config: AppConfig = load_config()
        initial_lang = self.config.language or detect_system_language()
        self.config.language = set_language(initial_lang)
        self.ffmpeg_path: Path | None = find_ffmpeg()
        self.js_runtime: tuple[str, Path] | None = find_js_runtime()

        self._has_update_available = False
        self._latest_update_version = ""
        self._rtl_labels: list[ttk.Label] = []
        self._card_outers: list[tk.Frame] = []
        self._is_fetching_info = False
        self._thumb_photo: tk.PhotoImage | None = None
        self._current_thumb_url: str = ""
        self._fetch_thread: threading.Thread | None = None

        self._event_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._cancel_event = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._is_busy = False
        self._is_live_recording: bool = False
        self._is_indeterminate = False
        self._active_task_kind: str | None = None
        self._download_btn_state: str = "ready"
        self._video_info: VideoInfo | None = None
        self._active_download_meta: dict[str, Any] | None = None
        self._auto_fetch_after_id: str | None = None
        self._last_fetched_url: str = ""
        self._playlist_entries: list[PlaylistItem] = []
        self._playlist_selected_indices: set[int] | None = None
        self._syncing_playlist_range = False
        self._playlist_picker_win: tk.Toplevel | None = None
        self._playlist_picker_vars: dict[int, tk.BooleanVar] = {}
        self._playlist_picker_count_var: tk.StringVar | None = None
        self._open_picker_after_fetch = False
        self._cancel_keep_resume = False
        self._last_completed_target = ""
        self._tooltips: list[ToolTip] = []
        self._selected_multi_audio_langs: list[str] = []
        self._audio_picker_win: tk.Toplevel | None = None
        self._audio_picker_vars: dict[str, tk.BooleanVar] = {}
        self._audio_picker_count_var: tk.StringVar | None = None
        self._selected_multi_sub_langs: list[str] = []
        self._sub_picker_win: tk.Toplevel | None = None
        self._sub_picker_vars: dict[str, tk.BooleanVar] = {}
        self._sub_picker_count_var: tk.StringVar | None = None
        self._download_queue: collections.deque[dict[str, Any]] = collections.deque()
        self._history_entries: list[HistoryEntry] = load_history()

        self.ui_font_name, self.mono_font_name = _pick_ui_font()
        self._setup_window()
        self._setup_styles()
        self._init_variables()
        self._build_ui()
        self._apply_initial_state()

        self.root.after(80, self._poll_queue)
        self.root.after(1500, self._run_silent_update_check)
        self.root.after(2500, self._start_background_curl_cffi_check)

    def _setup_window(self) -> None:
        self.root.title(f"{BRAND_NAME} - {t('app.subtitle')}")
        self.root.configure(bg=BG_WINDOW)
        self.root.minsize(800, 620)

        width = 840
        height = 690
        if self.config.show_advanced:
            height += 120
        if self.config.show_log:
            height += 130

        if self.config.window_geometry:
            self.root.geometry(self.config.window_geometry)
        else:
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            pos_x = max(0, (screen_w - width) // 2)
            pos_y = max(0, (screen_h - min(height, screen_h - 60)) // 2)
            self.root.geometry(f"{width}x{min(height, screen_h - 60)}+{pos_x}+{pos_y}")

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_styles(self) -> None:
        self.root.configure(bg=THEME_PALETTES[self.config.theme]["bg_window"])
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self._ttk_style = style

        self.font_brand = tkfont.Font(family=self.ui_font_name, size=18, weight="bold")
        self.font_brand_sub = tkfont.Font(family=self.ui_font_name, size=13, weight="bold")
        self.font_title = tkfont.Font(family=self.ui_font_name, size=15, weight="bold")
        self.font_subtitle = tkfont.Font(family=self.ui_font_name, size=9)
        self.font_section = tkfont.Font(family=self.ui_font_name, size=10, weight="bold")
        self.font_body = tkfont.Font(family=self.ui_font_name, size=10)
        self.font_small = tkfont.Font(family=self.ui_font_name, size=9)
        self.font_mono = tkfont.Font(family=self.mono_font_name, size=9)
        self.font_tab_active = tkfont.Font(family=self.ui_font_name, size=10, weight="bold")
        self.font_tab_inactive = tkfont.Font(family=self.ui_font_name, size=9, weight="normal")

        style.configure(".", font=self.font_body, background=BG_WINDOW, foreground=TEXT_PRIMARY)
        style.configure("App.TFrame", background=BG_WINDOW)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("Brand.TLabel", background=BG_WINDOW, foreground=BRAND_RED, font=self.font_brand)
        style.configure("BrandSub.TLabel", background=BG_WINDOW, foreground=TEXT_PRIMARY, font=self.font_brand_sub)
        style.configure("Title.TLabel", background=BG_WINDOW, foreground=TEXT_PRIMARY, font=self.font_title)
        style.configure("Subtitle.TLabel", background=BG_WINDOW, foreground=TEXT_SECONDARY, font=self.font_subtitle)
        style.configure("Section.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY, font=self.font_section)
        style.configure("Card.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY, font=self.font_body)
        style.configure("SmallCard.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY, font=self.font_small)
        style.configure("Muted.TLabel", background=BG_CARD, foreground=TEXT_SECONDARY, font=self.font_small)
        style.configure("PreviewTitle.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY, font=self.font_section)

        style.configure(
            "Card.TRadiobutton",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            font=self.font_body,
        )
        style.map("Card.TRadiobutton", background=[("active", BG_CARD)])

        style.configure(
            "Card.TCheckbutton",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            font=self.font_small,
        )
        style.map("Card.TCheckbutton", background=[("active", BG_CARD)])

        style.configure("TEntry", fieldbackground="#FFFFFF", foreground=TEXT_PRIMARY, padding=(8, 5))
        style.configure("TCombobox", fieldbackground="#FFFFFF", foreground=TEXT_PRIMARY, padding=(8, 4))

        style.configure(
            "Primary.TButton",
            background=ACCENT_BLUE,
            foreground="#FFFFFF",
            font=self.font_section,
            padding=(16, 8),
            borderwidth=0,
        )
        style.map(
            "Primary.TButton",
            background=[("disabled", "#CBD5E1"), ("active", ACCENT_BLUE_HOVER)],
            foreground=[("disabled", "#64748B")],
        )

        style.configure(
            "SuccessDone.TButton",
            background="#16A34A",
            foreground="#FFFFFF",
            font=self.font_section,
            padding=(16, 8),
            borderwidth=0,
        )
        style.map(
            "SuccessDone.TButton",
            background=[("disabled", "#BBF7D0"), ("active", "#15803D")],
            foreground=[("disabled", "#166534")],
        )

        style.configure(
            "UpdateOk.TButton",
            background="#16A34A",
            foreground="#FFFFFF",
            font=self.font_small,
            padding=(10, 5),
            borderwidth=0,
        )
        style.map(
            "UpdateOk.TButton",
            background=[("disabled", "#86EFAC"), ("active", "#15803D")],
            foreground=[("disabled", "#14532D")],
        )

        style.configure(
            "UpdateAlert.TButton",
            background=DANGER_RED,
            foreground="#FFFFFF",
            font=self.font_small,
            padding=(10, 5),
            borderwidth=0,
        )
        style.map(
            "UpdateAlert.TButton",
            background=[("disabled", "#FCA5A5"), ("active", DANGER_RED_HOVER)],
            foreground=[("disabled", "#FFFFFF")],
        )

        style.configure(
            "OpenCompleted.TButton",
            background="#16A34A",
            foreground="#FFFFFF",
            font=self.font_body,
            padding=(14, 8),
            borderwidth=0,
        )
        style.map(
            "OpenCompleted.TButton",
            background=[("disabled", "#86EFAC"), ("active", "#15803D")],
            foreground=[("disabled", "#14532D")],
        )

        style.configure(
            "Danger.TButton",
            background=DANGER_RED,
            foreground="#FFFFFF",
            font=self.font_body,
            padding=(12, 8),
            borderwidth=0,
        )
        style.map(
            "Danger.TButton",
            background=[("disabled", "#FCA5A5"), ("active", DANGER_RED_HOVER)],
            foreground=[("disabled", "#FFFFFF")],
        )

        style.configure(
            "Secondary.TButton",
            background=NEUTRAL_BTN,
            foreground=TEXT_PRIMARY,
            font=self.font_small,
            padding=(10, 5),
            borderwidth=0,
        )
        style.map(
            "Secondary.TButton",
            background=[("disabled", "#F3F4F6"), ("active", NEUTRAL_BTN_HOVER)],
            foreground=[("disabled", "#9CA3AF")],
        )

        style.configure(
            "Link.TButton",
            background=BG_WINDOW,
            foreground=TEXT_SECONDARY,
            font=self.font_small,
            padding=(4, 4),
            borderwidth=0,
        )
        style.map(
            "Link.TButton",
            background=[("active", BG_WINDOW)],
            foreground=[("active", TEXT_PRIMARY)],
        )

        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor="#E5E7EB",
            background=ACCENT_BLUE,
            thickness=10,
        )

        style.configure(
            "History.Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground=TEXT_PRIMARY,
            rowheight=26,
            font=self.font_small,
        )
        style.configure("History.Treeview.Heading", font=self.font_small)

    def _init_variables(self) -> None:
        self.var_url = tk.StringVar()
        self.var_mode = tk.StringVar(value=self.config.mode)
        self.var_quality_label = tk.StringVar()
        self.var_format_label = tk.StringVar()
        self.var_output_dir = tk.StringVar(value=self.config.download_dir)
        self.var_preview_title = tk.StringVar(value=t("preview.placeholder"))
        self.var_preview_meta = tk.StringVar(value="")
        self.var_preview_formats = tk.StringVar(value="")
        self.var_status = tk.StringVar(value=t("status.ready"))
        self.var_metrics = tk.StringVar(value="")
        self.var_progress = tk.DoubleVar(value=0.0)
        self.var_queue_info = tk.StringVar(value="")

        # Ek Seçenekler değişkenleri
        self.var_download_playlist = tk.BooleanVar(value=self.config.download_playlist)
        self.var_playlist_items = tk.StringVar(value="")
        self.var_embed_subs = tk.BooleanVar(value=self.config.embed_subs)
        self.var_time_start = tk.StringVar(value="")
        self.var_time_end = tk.StringVar(value="")
        self.var_embed_metadata = tk.BooleanVar(value=self.config.embed_metadata)
        self.var_sponsorblock = tk.BooleanVar(value=self.config.sponsorblock)
        self.var_overwrite = tk.BooleanVar(value=self.config.overwrite_existing)
        self.var_split_chapters = tk.BooleanVar(value=self.config.split_chapters)
        self.var_create_subfolder = tk.BooleanVar(value=self.config.create_subfolder)
        self.var_filename_tpl_label = tk.StringVar()
        self.var_rate_limit = tk.StringVar(value=self.config.rate_limit or t("rate.unlimited"))
        self.var_proxy = tk.StringVar(value=self.config.proxy)
        self.var_notify_complete = tk.BooleanVar(value=self.config.notify_on_complete)
        self.var_live_from_start = tk.BooleanVar(value=self.config.live_from_start)
        self.var_browser_label = tk.StringVar()
        self.var_cookies_file = tk.StringVar(value=self.config.cookies_file)
        self.var_ui_lang_label = tk.StringVar()
        self.var_audio_lang_label = tk.StringVar(value=t("audio.auto"))
        self.var_audio_lang_hint = tk.StringVar(value="")
        self.var_sub_lang_label = tk.StringVar(value=t("sub.none"))
        self.var_sub_lang_hint = tk.StringVar(value="")

        self._quality_label_to_key: dict[str, str] = {}
        self._format_label_to_key: dict[str, str] = {}
        self._filename_tpl_label_to_key: dict[str, str] = {
            lbl: key for key, lbl in _get_filename_template_pairs()
        }
        self._audio_lang_label_to_key: dict[str, str] = {t("audio.auto"): "auto"}
        self._selected_audio_lang_key: str = "auto"
        self._sub_lang_label_to_key: dict[str, str] = {t("sub.none"): "none"}
        self._selected_sub_lang_key: str = "none"
        self._browser_label_to_key = {lbl: key for key, lbl in _get_browser_cookie_pairs()}
        self._ui_lang_label_to_code = {f"🌐 {name}": code for code, name in SUPPORTED_LANGUAGES}

        for tracked_var in (
            self.var_url,
            self.var_output_dir,
            self.var_playlist_items,
            self.var_time_start,
            self.var_time_end,
            self.var_mode,
            self.var_download_playlist,
            self.var_embed_subs,
            self.var_embed_metadata,
            self.var_sponsorblock,
            self.var_overwrite,
            self.var_split_chapters,
            self.var_create_subfolder,
            self.var_filename_tpl_label,
            self.var_rate_limit,
            self.var_proxy,
            self.var_live_from_start,
            self.var_browser_label,
            self.var_cookies_file,
            self.var_quality_label,
            self.var_format_label,
            self.var_audio_lang_label,
            self.var_sub_lang_label,
        ):
            tracked_var.trace_add("write", self._mark_download_inputs_changed)

    def _make_card(self, parent: ttk.Frame) -> ttk.Frame:
        outer = tk.Frame(parent, bg=BORDER_CARD, bd=0, highlightthickness=0)
        self._card_outers.append(outer)
        inner = ttk.Frame(outer, style="Card.TFrame", padding=(14, 10))
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        inner._outer_frame = outer  # type: ignore[attr-defined]
        return inner

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, style="App.TFrame", padding=(16, 12, 16, 12))
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)
        self._main_container = container

        # 1. Üst Bilgi (Header)
        header = ttk.Frame(container, style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header.columnconfigure(0, weight=1)

        title_col = ttk.Frame(header, style="App.TFrame")
        title_col.grid(row=0, column=0, sticky="w")
        title_row = ttk.Frame(title_col, style="App.TFrame")
        title_row.grid(row=0, column=0, sticky="w")
        self.lbl_brand = ttk.Label(title_row, text=BRAND_NAME, style="Brand.TLabel")
        self.lbl_brand.pack(side="left")
        self.lbl_app_subtitle = ttk.Label(
            title_row,
            text=f"  -  {t('app.subtitle')}",
            style="BrandSub.TLabel",
        )
        self.lbl_app_subtitle.pack(side="left", pady=(3, 0))
        self.lbl_version = ttk.Label(
            title_col,
            text=t("app.version", version=APP_VERSION),
            style="Subtitle.TLabel",
        )
        self.lbl_version.grid(row=1, column=0, sticky="w", pady=(1, 0))

        badge_col = ttk.Frame(header, style="App.TFrame")
        badge_col.grid(row=0, column=1, sticky="e")

        self.combo_ui_lang = ttk.Combobox(
            badge_col,
            textvariable=self.var_ui_lang_label,
            values=[f"🌐 {name}" for _, name in SUPPORTED_LANGUAGES],
            state="readonly",
            width=16,
        )
        self.var_ui_lang_label.set(f"🌐 {LANG_CODE_TO_NAME.get(get_language(), 'Türkçe')}")
        self.combo_ui_lang.pack(side="left", padx=(0, 6))
        self.combo_ui_lang.bind("<<ComboboxSelected>>", self._on_ui_language_changed)

        self.btn_howto = ttk.Button(
            badge_col,
            text=t("btn.howto"),
            style="Secondary.TButton",
            width=3,
            command=self._show_howto_dialog,
        )
        self.btn_howto.pack(side="left", padx=(0, 4))

        self.btn_about = ttk.Button(
            badge_col,
            text=t("btn.about"),
            style="Secondary.TButton",
            width=3,
            command=self._show_about_dialog,
        )
        self.btn_about.pack(side="left", padx=(0, 4))

        self.btn_theme = ttk.Button(
            badge_col,
            text="☀️" if self.config.theme == "dark" else "🌙",
            style="Secondary.TButton",
            width=3,
            command=self._on_toggle_theme,
        )
        self.btn_theme.pack(side="left", padx=(0, 6))

        self.btn_update = ttk.Button(
            badge_col,
            text=t("btn.update"),
            style="UpdateOk.TButton",
            command=self._on_check_updates,
        )
        self.btn_update.pack(side="left", padx=(0, 6))

        ffmpeg_ok = self.ffmpeg_path is not None
        self.lbl_ffmpeg_badge = tk.Label(
            badge_col,
            text=t("badge.ffmpeg_ok") if ffmpeg_ok else t("badge.ffmpeg_missing"),
            bg=SUCCESS_BG if ffmpeg_ok else WARNING_BG,
            fg=SUCCESS_GREEN if ffmpeg_ok else WARNING_AMBER,
            font=self.font_small,
            padx=8,
            pady=4,
            cursor="hand2",
        )
        self.lbl_ffmpeg_badge.pack(side="left", padx=(0, 5))
        self.lbl_ffmpeg_badge.bind("<Button-1>", lambda _e: self._show_ffmpeg_info())

        js_ok = self.js_runtime is not None
        js_name = self.js_runtime[0].capitalize() if self.js_runtime else ""
        self.lbl_js_badge = tk.Label(
            badge_col,
            text=t("badge.js_ok", name=js_name) if js_ok else t("badge.js_missing"),
            bg=SUCCESS_BG if js_ok else WARNING_BG,
            fg=SUCCESS_GREEN if js_ok else WARNING_AMBER,
            font=self.font_small,
            padx=8,
            pady=4,
            cursor="hand2",
        )
        self.lbl_js_badge.pack(side="left")
        self.lbl_js_badge.bind("<Button-1>", lambda _e: self._show_js_runtime_info())

        # 2. Sekmeler (Oval Hap Çubuğu: İndir | Geçmiş)
        tabs_wrapper = ttk.Frame(container, style="App.TFrame")
        tabs_wrapper.grid(row=1, column=0, sticky="nsew")
        tabs_wrapper.columnconfigure(0, weight=1)
        tabs_wrapper.rowconfigure(1, weight=1)

        tab_header = ttk.Frame(tabs_wrapper, style="App.TFrame")
        tab_header.grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.tab_bar = PillTabBar(
            tab_header,
            tabs=[("download", t("tab.download")), ("history", t("tab.history"))],
            active_font=self.font_tab_active,
            inactive_font=self.font_tab_inactive,
            on_select=self._select_tab,
            bg_window=BG_WINDOW,
        )
        self.tab_bar.pack(side="left")

        self._tab_content = ttk.Frame(tabs_wrapper, style="App.TFrame")
        self._tab_content.grid(row=1, column=0, sticky="nsew")
        self._tab_content.columnconfigure(0, weight=1)
        self._tab_content.rowconfigure(0, weight=1)

        self.tab_download = ttk.Frame(self._tab_content, style="App.TFrame", padding=(4, 4, 4, 4))
        self.tab_download.columnconfigure(0, weight=1)

        self.tab_history = ttk.Frame(self._tab_content, style="App.TFrame", padding=(4, 4, 4, 4))
        self.tab_history.columnconfigure(0, weight=1)
        self.tab_history.rowconfigure(0, weight=1)

        self._build_download_tab(self.tab_download)
        self._build_history_tab(self.tab_history)
        self._select_tab("download")
        self._setup_tooltips()

    def _select_tab(self, key: str) -> None:
        if key == "history":
            self.tab_download.grid_remove()
            self.tab_history.grid(row=0, column=0, sticky="nsew")
        else:
            self.tab_history.grid_remove()
            self.tab_download.grid(row=0, column=0, sticky="nsew")
        self.tab_bar.select("history" if key == "history" else "download")

    def _build_download_tab(self, parent: ttk.Frame) -> None:
        # 2a. Bağlantı Kartı
        url_card = self._make_card(parent)
        url_card._outer_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))  # type: ignore[attr-defined]
        url_card.columnconfigure(0, weight=1)

        self.lbl_section_url = ttk.Label(url_card, text=t("section.url"), style="Section.TLabel")
        self.lbl_section_url.grid(row=0, column=0, sticky="w", pady=(0, 6))

        url_row = ttk.Frame(url_card, style="Card.TFrame")
        url_row.grid(row=1, column=0, sticky="ew")
        url_row.columnconfigure(0, weight=1)

        self.entry_url = ttk.Entry(url_row, textvariable=self.var_url)
        self.entry_url.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.entry_url.bind("<Return>", lambda _e: self._on_fetch_info())
        self.entry_url.bind("<<Paste>>", self._on_url_entry_paste)
        self.entry_url.bind("<Control-v>", self._on_url_entry_paste)
        self.entry_url.bind("<Control-V>", self._on_url_entry_paste)
        if sys.platform == "darwin":
            self.entry_url.bind("<Command-v>", self._on_url_entry_paste)

        self.btn_paste = ttk.Button(
            url_row, text=t("btn.paste"), style="Secondary.TButton", command=self._on_paste_url
        )
        self.btn_paste.grid(row=0, column=1, padx=(0, 6))

        self.btn_clear_url = ttk.Button(
            url_row, text=t("btn.clear"), style="Secondary.TButton", command=self._on_clear_url
        )
        self.btn_clear_url.grid(row=0, column=2, padx=(0, 6))

        self.btn_fetch = ttk.Button(
            url_row, text=t("btn.fetch"), style="Secondary.TButton", command=self._on_fetch_info
        )
        self.btn_fetch.grid(row=0, column=3, padx=(0, 6))

        self.btn_batch_urls = ttk.Button(
            url_row, text=t("btn.batch_urls"), style="Secondary.TButton", command=self._show_batch_url_dialog
        )
        self.btn_batch_urls.grid(row=0, column=4)

        preview_box = ttk.Frame(url_card, style="Card.TFrame")
        preview_box.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        preview_box.columnconfigure(1, weight=1)

        self.lbl_thumb_preview = tk.Label(
            preview_box,
            bg="#0F172A",
            bd=1,
            relief="solid",
            cursor="hand2",
        )
        self.lbl_thumb_preview.bind("<Button-1>", lambda _e: self._on_open_thumbnail_url())

        preview_text_col = ttk.Frame(preview_box, style="Card.TFrame")
        preview_text_col.grid(row=0, column=1, sticky="nsew")
        preview_text_col.columnconfigure(0, weight=1)

        self.lbl_preview_title = ttk.Label(
            preview_text_col,
            textvariable=self.var_preview_title,
            style="Muted.TLabel",
            wraplength=580,
        )
        self.lbl_preview_title.grid(row=0, column=0, sticky="w")

        self.lbl_preview_meta = ttk.Label(
            preview_text_col, textvariable=self.var_preview_meta, style="Muted.TLabel"
        )
        self.lbl_preview_meta.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.lbl_preview_formats = ttk.Label(
            preview_text_col,
            textvariable=self.var_preview_formats,
            style="Muted.TLabel",
            wraplength=580,
        )
        self.lbl_preview_formats.grid(row=2, column=0, sticky="w", pady=(2, 0))

        # 2b. İndirme Ayarları Kartı
        settings_card = self._make_card(parent)
        settings_card._outer_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))  # type: ignore[attr-defined]
        settings_card.columnconfigure(1, weight=1)

        self.lbl_section_settings = ttk.Label(settings_card, text=t("section.settings"), style="Section.TLabel")
        self.lbl_section_settings.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self.lbl_mode = ttk.Label(settings_card, text=t("label.mode"), style="Card.TLabel")
        self.lbl_mode.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(0, 6))
        mode_row = ttk.Frame(settings_card, style="Card.TFrame")
        mode_row.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, 6))

        self.rb_video = ttk.Radiobutton(
            mode_row,
            text=t("mode.video"),
            value="video",
            variable=self.var_mode,
            style="Card.TRadiobutton",
            command=self._on_mode_changed,
        )
        self.rb_video.grid(row=0, column=0, padx=(0, 16))

        self.rb_audio = ttk.Radiobutton(
            mode_row,
            text=t("mode.audio"),
            value="audio",
            variable=self.var_mode,
            style="Card.TRadiobutton",
            command=self._on_mode_changed,
        )
        self.rb_audio.grid(row=0, column=1, padx=(0, 16))

        self.rb_subs_only = ttk.Radiobutton(
            mode_row,
            text=t("mode.subs_only"),
            value="subs_only",
            variable=self.var_mode,
            style="Card.TRadiobutton",
            command=self._on_mode_changed,
        )
        self.rb_subs_only.grid(row=0, column=2)

        self.lbl_quality = ttk.Label(settings_card, text=t("label.quality"), style="Card.TLabel")
        self.lbl_quality.grid(row=2, column=0, sticky="w", padx=(0, 10), pady=(0, 6))
        qf_row = ttk.Frame(settings_card, style="Card.TFrame")
        qf_row.grid(row=2, column=1, columnspan=2, sticky="ew", pady=(0, 6))
        qf_row.columnconfigure(0, weight=3)
        qf_row.columnconfigure(2, weight=2)

        self.combo_quality = ttk.Combobox(
            qf_row, textvariable=self.var_quality_label, state="readonly", width=26
        )
        self.combo_quality.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.combo_quality.bind("<<ComboboxSelected>>", self._on_quality_selected)

        self.lbl_format = ttk.Label(qf_row, text=t("label.format"), style="Card.TLabel")
        self.lbl_format.grid(row=0, column=1, padx=(0, 8), sticky="e")
        self.combo_format = ttk.Combobox(
            qf_row, textvariable=self.var_format_label, state="readonly", width=22
        )
        self.combo_format.grid(row=0, column=2, sticky="ew")
        self.combo_format.bind("<<ComboboxSelected>>", self._on_format_selected)

        self.lbl_audio_lang = ttk.Label(settings_card, text=t("label.audio_lang"), style="Card.TLabel")
        self.lbl_audio_lang.grid(row=3, column=0, sticky="w", padx=(0, 10), pady=(0, 6))
        audio_lang_row = ttk.Frame(settings_card, style="Card.TFrame")
        audio_lang_row.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(0, 6))
        audio_lang_row.columnconfigure(2, weight=1)

        self.combo_audio_lang = ttk.Combobox(
            audio_lang_row,
            textvariable=self.var_audio_lang_label,
            state="disabled",
            width=30,
        )
        self.combo_audio_lang.grid(row=0, column=0, sticky="w")
        self.combo_audio_lang.bind("<<ComboboxSelected>>", self._on_audio_lang_selected)

        self.btn_audio_lang_picker = ttk.Button(
            audio_lang_row,
            text=t("btn.multi_lang"),
            style="Secondary.TButton",
            command=self._on_open_audio_lang_picker,
        )

        self.lbl_audio_lang_hint = ttk.Label(
            audio_lang_row,
            textvariable=self.var_audio_lang_hint,
            style="SmallCard.TLabel",
            foreground=ACCENT_BLUE,
        )
        self.lbl_audio_lang_hint.grid(row=0, column=2, sticky="w", padx=(10, 0))

        self.lbl_sub_lang = ttk.Label(settings_card, text=t("label.sub_lang"), style="Card.TLabel")
        self.lbl_sub_lang.grid(row=4, column=0, sticky="w", padx=(0, 10), pady=(0, 6))
        sub_lang_row = ttk.Frame(settings_card, style="Card.TFrame")
        sub_lang_row.grid(row=4, column=1, columnspan=2, sticky="ew", pady=(0, 6))
        sub_lang_row.columnconfigure(3, weight=1)

        self.combo_sub_lang = ttk.Combobox(
            sub_lang_row,
            textvariable=self.var_sub_lang_label,
            state="readonly",
            width=30,
        )
        self.combo_sub_lang.grid(row=0, column=0, sticky="w")
        self.combo_sub_lang.bind("<<ComboboxSelected>>", self._on_sub_lang_selected)

        self.btn_sub_lang_picker = ttk.Button(
            sub_lang_row,
            text=t("btn.multi_lang"),
            style="Secondary.TButton",
            command=self._on_open_sub_lang_picker,
        )

        self.chk_embed_subs = ttk.Checkbutton(
            sub_lang_row,
            text=t("chk.embed_subs"),
            variable=self.var_embed_subs,
            style="Card.TCheckbutton",
        )
        self.chk_embed_subs.grid(row=0, column=2, sticky="w", padx=(10, 0))

        self.lbl_sub_lang_hint = ttk.Label(
            sub_lang_row,
            textvariable=self.var_sub_lang_hint,
            style="SmallCard.TLabel",
            foreground=ACCENT_BLUE,
        )
        self.lbl_sub_lang_hint.grid(row=0, column=3, sticky="w", padx=(10, 0))

        self.lbl_folder = ttk.Label(settings_card, text=t("label.folder"), style="Card.TLabel")
        self.lbl_folder.grid(row=5, column=0, sticky="w", padx=(0, 10))
        self.entry_dir = ttk.Entry(settings_card, textvariable=self.var_output_dir)
        self.entry_dir.grid(row=5, column=1, sticky="ew", padx=(0, 6))

        dir_btns = ttk.Frame(settings_card, style="Card.TFrame")
        dir_btns.grid(row=5, column=2, sticky="e")

        self.btn_browse = ttk.Button(
            dir_btns, text=t("btn.browse"), style="Secondary.TButton", command=self._on_browse_dir
        )
        self.btn_browse.pack(side="left", padx=(0, 6))
        self.btn_open_dir = ttk.Button(
            dir_btns, text=t("btn.open_folder"), style="Secondary.TButton", command=self._on_open_dir
        )
        self.btn_open_dir.pack(side="left")

        # 2c. Açılır/Kapanır Ek Seçenekler
        adv_bar = ttk.Frame(parent, style="App.TFrame")
        adv_bar.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        self.btn_toggle_advanced = ttk.Button(
            adv_bar,
            text=t("adv.toggle_collapsed"),
            style="Link.TButton",
            command=self._on_toggle_advanced,
        )
        self.btn_toggle_advanced.pack(side="left")

        self.advanced_card = self._make_card(parent)
        self.advanced_card.columnconfigure(1, weight=1)

        # Satır 0: Oynatma Listesi
        self.chk_playlist = ttk.Checkbutton(
            self.advanced_card,
            text=t("chk.playlist"),
            variable=self.var_download_playlist,
            style="Card.TCheckbutton",
            command=self._on_playlist_checkbox_toggled,
        )
        self.chk_playlist.grid(row=0, column=0, sticky="w", pady=(0, 6), padx=(0, 10))

        pl_right = ttk.Frame(self.advanced_card, style="Card.TFrame")
        pl_right.grid(row=0, column=1, sticky="ew", pady=(0, 6))
        self._pl_right_frame = pl_right
        self.lbl_range = ttk.Label(pl_right, text=t("label.range"), style="SmallCard.TLabel")
        self.lbl_range.pack(side="left", padx=(0, 6))
        self.entry_playlist_items = ttk.Entry(pl_right, textvariable=self.var_playlist_items, width=12)
        self.entry_playlist_items.pack(side="left")
        self.entry_playlist_items.bind("<KeyRelease>", self._on_playlist_items_edited)
        self.entry_playlist_items.bind("<FocusOut>", self._on_playlist_items_edited)
        self.btn_playlist_picker = ttk.Button(
            pl_right,
            text=t("btn.pick_videos"),
            style="Secondary.TButton",
            command=self._on_open_playlist_picker,
        )
        self.lbl_playlist_hint = ttk.Label(
            pl_right, text=t("hint.subfolder"), style="Muted.TLabel"
        )
        self.lbl_playlist_hint.pack(side="left", padx=(8, 0))

        # Satır 1: Zaman Aralığı (Kesit)
        self.lbl_time_range = ttk.Label(self.advanced_card, text=t("label.time_range"), style="SmallCard.TLabel")
        self.lbl_time_range.grid(row=1, column=0, sticky="w", pady=(0, 6), padx=(0, 10))
        time_right = ttk.Frame(self.advanced_card, style="Card.TFrame")
        time_right.grid(row=1, column=1, sticky="ew", pady=(0, 6))
        self.lbl_time_start = ttk.Label(time_right, text=t("label.start"), style="SmallCard.TLabel")
        self.lbl_time_start.pack(side="left", padx=(0, 4))
        self.entry_time_start = ttk.Entry(time_right, textvariable=self.var_time_start, width=9)
        self.entry_time_start.pack(side="left", padx=(0, 10))
        self.lbl_time_end = ttk.Label(time_right, text=t("label.end"), style="SmallCard.TLabel")
        self.lbl_time_end.pack(side="left", padx=(0, 4))
        self.entry_time_end = ttk.Entry(time_right, textvariable=self.var_time_end, width=9)
        self.entry_time_end.pack(side="left")
        self.lbl_time_hint = ttk.Label(time_right, text=t("hint.time_range"), style="Muted.TLabel")
        self.lbl_time_hint.pack(side="left", padx=(8, 0))

        # Satır 2: Metadata/Kapak + SponsorBlock + Çerez
        self.chk_metadata = ttk.Checkbutton(
            self.advanced_card,
            text=t("chk.metadata"),
            variable=self.var_embed_metadata,
            style="Card.TCheckbutton",
        )
        self.chk_metadata.grid(row=2, column=0, sticky="w", padx=(0, 10))

        extra_right = ttk.Frame(self.advanced_card, style="Card.TFrame")
        extra_right.grid(row=2, column=1, sticky="ew")
        self.chk_sponsorblock = ttk.Checkbutton(
            extra_right,
            text=t("chk.sponsorblock"),
            variable=self.var_sponsorblock,
            style="Card.TCheckbutton",
        )
        self.chk_sponsorblock.pack(side="left", padx=(0, 12))
        self.lbl_cookies = ttk.Label(extra_right, text=t("label.cookies"), style="SmallCard.TLabel")
        self.lbl_cookies.pack(side="left", padx=(0, 4))
        self.combo_browser = ttk.Combobox(
            extra_right,
            textvariable=self.var_browser_label,
            values=[lbl for _, lbl in _get_browser_cookie_pairs()],
            state="readonly",
            width=16,
        )
        self.combo_browser.pack(side="left")
        self.combo_browser.bind("<<ComboboxSelected>>", self._on_browser_cookie_changed)
        self.btn_cookies_file = ttk.Button(
            extra_right,
            text=t("btn.browse"),
            command=self._on_browse_cookies_file,
            width=10,
        )
        self.btn_cookies_help = ttk.Button(
            extra_right,
            text="?",
            command=self._show_cookies_file_help_dialog,
            width=2,
        )
        self._update_cookies_file_controls()

        # Satır 3: Mevcut Dosya Üzerine Yazma
        self.chk_overwrite = ttk.Checkbutton(
            self.advanced_card,
            text=t("chk.overwrite"),
            variable=self.var_overwrite,
            style="Card.TCheckbutton",
        )
        self.chk_overwrite.grid(row=3, column=0, sticky="w", pady=(6, 0), padx=(0, 10))
        self.lbl_overwrite_hint = ttk.Label(
            self.advanced_card,
            text=t("hint.overwrite"),
            style="Muted.TLabel",
        )
        self.lbl_overwrite_hint.grid(row=3, column=1, sticky="w", pady=(6, 0))

        # Satır 4: Bölümlere Ayır + Alt Klasör + Dosya Adı Şablonu
        self.chk_split_chapters = ttk.Checkbutton(
            self.advanced_card,
            text=t("chk.split_chapters"),
            variable=self.var_split_chapters,
            style="Card.TCheckbutton",
        )
        self.chk_split_chapters.grid(row=4, column=0, sticky="w", pady=(6, 0), padx=(0, 10))

        layout_right = ttk.Frame(self.advanced_card, style="Card.TFrame")
        layout_right.grid(row=4, column=1, sticky="ew", pady=(6, 0))
        self.chk_subfolder = ttk.Checkbutton(
            layout_right,
            text=t("chk.subfolder"),
            variable=self.var_create_subfolder,
            style="Card.TCheckbutton",
        )
        self.chk_subfolder.pack(side="left", padx=(0, 12))
        self.lbl_filename_tpl = ttk.Label(layout_right, text=t("label.filename_tpl"), style="SmallCard.TLabel")
        self.lbl_filename_tpl.pack(side="left", padx=(0, 4))
        self.combo_filename_tpl = ttk.Combobox(
            layout_right,
            textvariable=self.var_filename_tpl_label,
            values=[lbl for _, lbl in _get_filename_template_pairs()],
            state="readonly",
            width=18,
        )
        self.combo_filename_tpl.pack(side="left")

        # Satır 5: Hız Sınırı + Proxy + Tamamlanma Bildirimi
        net_left = ttk.Frame(self.advanced_card, style="Card.TFrame")
        net_left.grid(row=5, column=0, sticky="w", pady=(6, 0), padx=(0, 10))
        self.lbl_rate_limit = ttk.Label(net_left, text=t("label.rate_limit"), style="SmallCard.TLabel")
        self.lbl_rate_limit.pack(side="left", padx=(0, 4))
        self.combo_rate_limit = ttk.Combobox(
            net_left,
            textvariable=self.var_rate_limit,
            values=_get_rate_limit_values(),
            width=11,
        )
        self.combo_rate_limit.pack(side="left")

        net_right = ttk.Frame(self.advanced_card, style="Card.TFrame")
        net_right.grid(row=5, column=1, sticky="ew", pady=(6, 0))
        self.lbl_proxy = ttk.Label(net_right, text=t("label.proxy"), style="SmallCard.TLabel")
        self.lbl_proxy.pack(side="left", padx=(0, 4))
        self.entry_proxy = ttk.Entry(net_right, textvariable=self.var_proxy, width=22)
        self.entry_proxy.pack(side="left", padx=(0, 12))
        self.chk_notify = ttk.Checkbutton(
            net_right,
            text=t("chk.notify"),
            variable=self.var_notify_complete,
            style="Card.TCheckbutton",
        )
        self.chk_notify.pack(side="left")

        # Satır 6: Canlı Yayını Baştan İndir
        self.chk_live_from_start = ttk.Checkbutton(
            self.advanced_card,
            text=t("chk.live_from_start"),
            variable=self.var_live_from_start,
            style="Card.TCheckbutton",
        )
        self.chk_live_from_start.grid(row=6, column=0, sticky="w", pady=(6, 0), padx=(0, 10))
        self.lbl_live_from_start_hint = ttk.Label(
            self.advanced_card,
            text=t("hint.live_from_start"),
            style="Muted.TLabel",
        )
        self.lbl_live_from_start_hint.grid(row=6, column=1, sticky="w", pady=(6, 0))

        # 2d. Eylem ve İlerleme Kartı
        progress_card = self._make_card(parent)
        progress_card._outer_frame.grid(row=4, column=0, sticky="ew", pady=(0, 6))  # type: ignore[attr-defined]
        progress_card.columnconfigure(0, weight=1)

        action_row = ttk.Frame(progress_card, style="Card.TFrame")
        action_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        action_row.columnconfigure(0, weight=1)

        self.btn_download = ttk.Button(
            action_row, text=t("btn.download"), style="Primary.TButton", command=self._on_download
        )
        self.btn_download.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.btn_cancel = ttk.Button(
            action_row, text=t("btn.cancel"), style="Danger.TButton", command=self._on_cancel, state="disabled"
        )
        self.btn_cancel.grid(row=0, column=1)

        self.btn_open_completed = ttk.Button(
            action_row,
            text=t("btn.open_folder"),
            style="OpenCompleted.TButton",
            command=self._on_open_completed_folder,
        )

        self.progress_bar = ttk.Progressbar(
            progress_card,
            variable=self.var_progress,
            maximum=100.0,
            mode="determinate",
            style="Accent.Horizontal.TProgressbar",
        )
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        status_row = ttk.Frame(progress_card, style="Card.TFrame")
        status_row.grid(row=2, column=0, sticky="ew")
        status_row.columnconfigure(0, weight=1)

        self.lbl_status = ttk.Label(
            status_row, textvariable=self.var_status, style="Card.TLabel", wraplength=470
        )
        self.lbl_status.grid(row=0, column=0, sticky="w")

        self.lbl_metrics = ttk.Label(status_row, textvariable=self.var_metrics, style="Muted.TLabel")
        self.lbl_metrics.grid(row=0, column=1, sticky="e")

        self.queue_row = ttk.Frame(progress_card, style="Card.TFrame")
        self.queue_row.columnconfigure(0, weight=1)
        self.lbl_queue_info = ttk.Label(
            self.queue_row,
            textvariable=self.var_queue_info,
            style="SmallCard.TLabel",
            foreground=ACCENT_BLUE,
        )
        self.lbl_queue_info.grid(row=0, column=0, sticky="w")
        self.btn_manage_queue = ttk.Button(
            self.queue_row,
            text=t("btn.manage_queue", count=0),
            style="Secondary.TButton",
            command=self._show_queue_manager_dialog,
        )
        self.btn_manage_queue.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.btn_clear_queue = ttk.Button(
            self.queue_row,
            text=t("btn.clear_queue"),
            style="Secondary.TButton",
            command=self._on_clear_queue,
        )
        self.btn_clear_queue.grid(row=0, column=2, sticky="e", padx=(6, 0))

        # 2e. Açılır/Kapanır Ayrıntılı Günlük Çekmecesi
        log_bar = ttk.Frame(parent, style="App.TFrame")
        log_bar.grid(row=5, column=0, sticky="ew")
        log_bar.columnconfigure(0, weight=1)

        self.btn_toggle_log = ttk.Button(
            log_bar,
            text=t("log.show"),
            style="Link.TButton",
            command=self._on_toggle_log,
        )
        self.btn_toggle_log.grid(row=0, column=0, sticky="w")

        self.log_actions = ttk.Frame(log_bar, style="App.TFrame")
        self.btn_copy_log = ttk.Button(
            self.log_actions, text=t("btn.copy"), style="Secondary.TButton", command=self._on_copy_log
        )
        self.btn_copy_log.pack(side="left", padx=(0, 6))
        self.btn_clear_log = ttk.Button(
            self.log_actions, text=t("btn.clear"), style="Secondary.TButton", command=self._on_clear_log
        )
        self.btn_clear_log.pack(side="left")

        self.log_frame = tk.Frame(parent, bg=BORDER_CARD, bd=0, highlightthickness=0)
        log_inner = ttk.Frame(self.log_frame, style="Card.TFrame", padding=6)
        log_inner.pack(fill="both", expand=True, padx=1, pady=1)
        log_inner.columnconfigure(0, weight=1)
        log_inner.rowconfigure(0, weight=1)

        self.txt_log = tk.Text(
            log_inner,
            height=8,
            wrap="word",
            font=self.font_mono,
            bg="#0F172A",
            fg="#E2E8F0",
            insertbackground="#E2E8F0",
            relief="flat",
            state="disabled",
            padx=8,
            pady=6,
        )
        self.txt_log.grid(row=0, column=0, sticky="nsew")

        log_scroll = ttk.Scrollbar(log_inner, orient="vertical", command=self.txt_log.yview)
        log_scroll.grid(row=0, column=1, sticky="ns")
        self.txt_log.configure(yscrollcommand=log_scroll.set)

    def _build_history_tab(self, parent: ttk.Frame) -> None:
        card = self._make_card(parent)
        card._outer_frame.grid(row=0, column=0, sticky="nsew")  # type: ignore[attr-defined]
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        self.lbl_history_title = ttk.Label(card, text=t("history.title"), style="Section.TLabel")
        self.lbl_history_title.grid(row=0, column=0, sticky="w", pady=(0, 8))

        tree_frame = ttk.Frame(card, style="Card.TFrame")
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)

        self.tree_history = ttk.Treeview(
            tree_frame,
            columns=("time", "title", "format", "progress", "status"),
            show="headings",
            selectmode="browse",
            style="History.Treeview",
        )
        self.tree_history.heading("time", text=t("history.col_date"))
        self.tree_history.heading("title", text=t("history.col_title"))
        self.tree_history.heading("format", text=t("history.col_type"))
        self.tree_history.heading("progress", text=t("history.col_progress"))
        self.tree_history.heading("status", text=t("history.col_status"))

        self.tree_history.column("time", width=110, minwidth=100, stretch=False)
        self.tree_history.column("title", width=290, minwidth=170, stretch=True)
        self.tree_history.column("format", width=98, minwidth=80, stretch=False)
        self.tree_history.column("progress", width=92, minwidth=75, stretch=False)
        self.tree_history.column("status", width=96, minwidth=80, stretch=False)

        self.tree_history.tag_configure("done", foreground=SUCCESS_GREEN)
        self.tree_history.tag_configure("paused", foreground=WARNING_AMBER)
        self.tree_history.tag_configure("cancelled", foreground=TEXT_SECONDARY)
        self.tree_history.tag_configure("error", foreground=DANGER_RED)

        self.tree_history.grid(row=0, column=0, sticky="nsew")
        self.tree_history.bind("<Double-1>", lambda _e: self._on_history_activate())

        scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree_history.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.tree_history.configure(yscrollcommand=scroll.set)

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        self.btn_history_resume = ttk.Button(
            btn_row,
            text=t("history.btn_resume"),
            style="Primary.TButton",
            command=self._on_history_resume_or_queue,
        )
        self.btn_history_resume.pack(side="left", padx=(0, 6))
        self.btn_history_load = ttk.Button(
            btn_row,
            text=t("history.btn_load"),
            style="Secondary.TButton",
            command=self._on_history_load_url,
        )
        self.btn_history_load.pack(side="left", padx=(0, 6))
        self.btn_history_open = ttk.Button(
            btn_row,
            text=t("btn.open_folder"),
            style="Secondary.TButton",
            command=self._on_history_open_dir,
        )
        self.btn_history_open.pack(side="left", padx=(0, 6))
        self.btn_history_delete = ttk.Button(
            btn_row,
            text=t("history.btn_delete"),
            style="Secondary.TButton",
            command=self._on_history_delete,
        )
        self.btn_history_delete.pack(side="left", padx=(0, 6))
        self.btn_history_clear = ttk.Button(
            btn_row,
            text=t("history.btn_clear"),
            style="Secondary.TButton",
            command=self._on_history_clear,
        )
        self.btn_history_clear.pack(side="right")

    def _add_tooltip(self, widget: tk.Widget, text: str | Callable[[], str]) -> None:
        self._tooltips.append(ToolTip(widget, text))

    def _setup_tooltips(self) -> None:
        self._add_tooltip(self.combo_ui_lang, lambda: t("tip.ui_lang"))
        self._add_tooltip(self.btn_howto, lambda: t("tip.howto"))
        self._add_tooltip(self.btn_about, lambda: t("tip.about"))
        self._add_tooltip(self.btn_theme, lambda: t("tip.theme"))
        self._add_tooltip(self.btn_update, lambda: t("tip.update"))
        self._add_tooltip(self.lbl_ffmpeg_badge, lambda: t("tip.ffmpeg_badge"))
        self._add_tooltip(self.lbl_js_badge, lambda: t("tip.js_badge"))
        self._add_tooltip(self.entry_url, lambda: t("tip.url"))
        self._add_tooltip(self.btn_paste, lambda: t("tip.paste"))
        self._add_tooltip(self.btn_clear_url, lambda: t("tip.clear_url"))
        self._add_tooltip(self.btn_fetch, lambda: t("tip.fetch"))
        self._add_tooltip(self.btn_batch_urls, lambda: t("tip.batch_urls"))
        self._add_tooltip(self.lbl_thumb_preview, lambda: t("tip.thumbnail"))
        self._add_tooltip(self.rb_video, lambda: t("tip.mode_video"))
        self._add_tooltip(self.rb_audio, lambda: t("tip.mode_audio"))
        self._add_tooltip(self.rb_subs_only, lambda: t("tip.mode_subs_only"))
        self._add_tooltip(self.combo_quality, lambda: t("tip.quality"))
        self._add_tooltip(self.combo_format, lambda: t("tip.format"))
        self._add_tooltip(self.combo_audio_lang, lambda: t("tip.audio_lang"))
        self._add_tooltip(self.btn_audio_lang_picker, lambda: t("tip.audio_picker"))
        self._add_tooltip(self.combo_sub_lang, lambda: t("tip.sub_lang"))
        self._add_tooltip(self.btn_sub_lang_picker, lambda: t("tip.sub_picker"))
        self._add_tooltip(self.chk_embed_subs, lambda: t("tip.embed_subs"))
        self._add_tooltip(self.entry_dir, lambda: t("tip.dir"))
        self._add_tooltip(self.btn_browse, lambda: t("tip.browse"))
        self._add_tooltip(self.btn_open_dir, lambda: t("tip.open_dir"))
        self._add_tooltip(self.btn_toggle_advanced, lambda: t("tip.toggle_adv"))
        self._add_tooltip(self.chk_playlist, lambda: t("tip.playlist"))
        self._add_tooltip(self.entry_playlist_items, lambda: t("tip.playlist_items"))
        self._add_tooltip(self.btn_playlist_picker, lambda: t("tip.playlist_picker"))
        self._add_tooltip(self.entry_time_start, lambda: t("tip.time_start"))
        self._add_tooltip(self.entry_time_end, lambda: t("tip.time_end"))
        self._add_tooltip(self.chk_metadata, lambda: t("tip.metadata"))
        self._add_tooltip(self.chk_sponsorblock, lambda: t("tip.sponsorblock"))
        self._add_tooltip(self.combo_browser, lambda: t("tip.cookies"))
        self._add_tooltip(
            self.btn_cookies_file,
            lambda: self.var_cookies_file.get().strip() or t("cookie.file_dialog_title"),
        )
        self._add_tooltip(self.btn_cookies_help, lambda: t("cookie.help_title"))
        self._add_tooltip(self.chk_overwrite, lambda: t("tip.overwrite"))
        self._add_tooltip(self.chk_split_chapters, lambda: t("tip.split_chapters"))
        self._add_tooltip(self.chk_subfolder, lambda: t("tip.subfolder"))
        self._add_tooltip(self.combo_filename_tpl, lambda: t("tip.filename_tpl"))
        self._add_tooltip(self.combo_rate_limit, lambda: t("tip.rate_limit"))
        self._add_tooltip(self.entry_proxy, lambda: t("tip.proxy"))
        self._add_tooltip(self.chk_notify, lambda: t("tip.notify"))
        self._add_tooltip(self.chk_live_from_start, lambda: t("tip.live_from_start"))
        self._add_tooltip(self.btn_download, lambda: t("tip.download"))
        self._add_tooltip(self.btn_cancel, lambda: t("tip.cancel"))
        self._add_tooltip(self.btn_open_completed, lambda: t("tip.open_completed"))
        self._add_tooltip(self.btn_manage_queue, lambda: t("tip.manage_queue"))
        self._add_tooltip(self.btn_clear_queue, lambda: t("tip.clear_queue"))
        self._add_tooltip(self.btn_toggle_log, lambda: t("tip.toggle_log"))
        self._add_tooltip(self.btn_copy_log, lambda: t("tip.copy_log"))
        self._add_tooltip(self.btn_clear_log, lambda: t("tip.clear_log"))
        self._add_tooltip(self.btn_history_resume, lambda: t("tip.hist_resume"))
        self._add_tooltip(self.btn_history_load, lambda: t("tip.hist_load"))
        self._add_tooltip(self.btn_history_open, lambda: t("tip.hist_open"))
        self._add_tooltip(self.btn_history_delete, lambda: t("tip.hist_delete"))
        self._add_tooltip(self.btn_history_clear, lambda: t("tip.hist_clear"))

    def _apply_initial_state(self) -> None:
        self._apply_ui_language(initial=True)
        self._apply_theme(self.config.theme)
        self._apply_advanced_visibility(self.config.show_advanced)
        self._refresh_advanced_controls()
        self._apply_log_visibility(self.config.show_log, resize=False)
        self._refresh_history_tree()
        self.entry_url.focus_set()

        if self.ffmpeg_path:
            self._append_log(f"FFmpeg bulundu: {self.ffmpeg_path}")
        else:
            self._append_log(
                "FFmpeg bulunamadı. Tek dosya MP4/WEBM indirmeleri çalışır; yüksek çözünürlük birleştirme, "
                "MKV paketleme, zaman aralığı kesme, SponsorBlock ve MP3/WAV/FLAC için FFmpeg gerekir."
            )
        if self.js_runtime:
            self._append_log(f"JS çalışma zamanı bulundu ({self.js_runtime[0]}): {self.js_runtime[1]}")
        else:
            self._append_log(
                "JS çalışma zamanı (Deno/Node) bulunamadı; üst bardaki 'JS Yok' rozetinden tek tıkla Deno kurulabilir."
            )

    def _on_toggle_theme(self) -> None:
        self.config.theme = "dark" if self.config.theme != "dark" else "light"
        save_config(self.config)
        self._apply_theme(self.config.theme)

    def _apply_theme(self, theme_name: str) -> None:
        pal = THEME_PALETTES.get(theme_name, THEME_PALETTES["light"])
        style = self._ttk_style
        self.root.configure(bg=pal["bg_window"])

        style.configure(".", background=pal["bg_window"], foreground=pal["text_primary"])
        style.configure("App.TFrame", background=pal["bg_window"])
        style.configure("Card.TFrame", background=pal["bg_card"])
        style.configure("Brand.TLabel", background=pal["bg_window"], foreground=BRAND_RED)
        style.configure("BrandSub.TLabel", background=pal["bg_window"], foreground=pal["text_primary"])
        style.configure("Title.TLabel", background=pal["bg_window"], foreground=pal["text_primary"])
        style.configure("Subtitle.TLabel", background=pal["bg_window"], foreground=pal["text_secondary"])
        style.configure("Section.TLabel", background=pal["bg_card"], foreground=pal["text_primary"])
        style.configure("Card.TLabel", background=pal["bg_card"], foreground=pal["text_primary"])
        style.configure("SmallCard.TLabel", background=pal["bg_card"], foreground=pal["text_primary"])
        style.configure("Muted.TLabel", background=pal["bg_card"], foreground=pal["text_secondary"])
        style.configure("PreviewTitle.TLabel", background=pal["bg_card"], foreground=pal["text_primary"])

        style.configure("Card.TRadiobutton", background=pal["bg_card"], foreground=pal["text_primary"])
        style.map("Card.TRadiobutton", background=[("active", pal["bg_card"])])
        style.configure("Card.TCheckbutton", background=pal["bg_card"], foreground=pal["text_primary"])
        style.map("Card.TCheckbutton", background=[("active", pal["bg_card"])])

        style.configure("TEntry", fieldbackground=pal["entry_bg"], foreground=pal["text_primary"])
        style.configure("TCombobox", fieldbackground=pal["entry_bg"], foreground=pal["text_primary"])
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", pal["entry_bg"])],
            foreground=[("readonly", pal["text_primary"])],
        )

        style.configure("Primary.TButton", background=pal["accent_blue"], foreground="#FFFFFF")
        style.map(
            "Primary.TButton",
            background=[("disabled", pal["border_card"]), ("active", pal["accent_blue_hover"])],
            foreground=[("disabled", pal["text_secondary"])],
        )
        style.configure("Secondary.TButton", background=pal["neutral_btn"], foreground=pal["text_primary"])
        style.map(
            "Secondary.TButton",
            background=[("disabled", pal["bg_window"]), ("active", pal["neutral_btn_hover"])],
            foreground=[("disabled", pal["text_secondary"])],
        )
        style.configure("Link.TButton", background=pal["bg_window"], foreground=pal["text_secondary"])
        style.map(
            "Link.TButton",
            background=[("active", pal["bg_window"])],
            foreground=[("active", pal["text_primary"])],
        )
        style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor=pal["pill_trough"],
            background=pal["accent_blue"],
        )
        style.configure(
            "History.Treeview",
            background=pal["tree_bg"],
            fieldbackground=pal["tree_bg"],
            foreground=pal["text_primary"],
        )

        for outer in self._card_outers:
            outer.configure(bg=pal["border_card"])
        if hasattr(self, "log_frame"):
            self.log_frame.configure(bg=pal["border_card"])
        self.tab_bar.set_theme(pal)
        self.btn_theme.configure(text="☀️" if theme_name == "dark" else "🌙")

        ffmpeg_ok = self.ffmpeg_path is not None
        self.lbl_ffmpeg_badge.configure(
            bg=pal["success_bg"] if ffmpeg_ok else pal["warning_bg"],
            fg=pal["success_fg"] if ffmpeg_ok else pal["warning_fg"],
        )
        self._refresh_js_badge()
        self._set_status(self.var_status.get())

    def _refresh_js_badge(self) -> None:
        pal = THEME_PALETTES.get(self.config.theme, THEME_PALETTES["light"])
        js_ok = self.js_runtime is not None
        js_name = self.js_runtime[0].capitalize() if self.js_runtime else ""
        self.lbl_js_badge.configure(
            text=t("badge.js_ok", name=js_name) if js_ok else t("badge.js_missing"),
            bg=pal["success_bg"] if js_ok else pal["warning_bg"],
            fg=pal["success_fg"] if js_ok else pal["warning_fg"],
        )

    def _show_js_runtime_info(self) -> None:
        self.js_runtime = find_js_runtime()
        self._refresh_js_badge()
        if self.js_runtime:
            rt_name, rt_path = self.js_runtime
            messagebox.showinfo(
                t("dialog.js_title"),
                t("dialog.js_ok", name=rt_name, path=rt_path),
                parent=self.root,
            )
            return

        if not messagebox.askyesno(
            t("dialog.js_title"),
            t("dialog.js_missing_prompt"),
            parent=self.root,
        ):
            return

        self._set_status(t("status.deno_installing"))
        self._append_log(t("status.deno_installing"))

        def _worker() -> None:
            ok, bin_path, err = install_portable_deno()
            self._event_queue.put(("deno_install_done", (ok, bin_path, err)))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_open_thumbnail_url(self) -> None:
        if self._current_thumb_url and self._current_thumb_url.startswith(("http://", "https://")):
            webbrowser.open(self._current_thumb_url)

    @staticmethod
    def _extract_urls_from_text(raw: str) -> list[str]:
        seen: set[str] = set()
        urls: list[str] = []
        for line in (raw or "").splitlines():
            for token in line.strip().split():
                clean = token.strip()
                if clean.startswith(("http://", "https://")) and clean not in seen:
                    seen.add(clean)
                    urls.append(clean)
        return urls

    def _show_batch_url_dialog(self) -> None:
        pal = THEME_PALETTES.get(self.config.theme, THEME_PALETTES["light"])
        win = tk.Toplevel(self.root)
        win.transient(self.root)
        win.grab_set()
        win.title(t("dialog.batch_title"))
        win.configure(bg=pal["bg_window"])
        win.geometry("600x430")
        win.minsize(480, 340)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)

        card = ttk.Frame(win, style="Card.TFrame", padding=14)
        card.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=12, pady=12)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(1, weight=1)

        ttk.Label(card, text=t("dialog.batch_hint"), style="Card.TLabel", wraplength=540).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        txt = tk.Text(
            card,
            wrap="none",
            font=self.font_mono,
            bg=pal["entry_bg"],
            fg=pal["text_primary"],
            insertbackground=pal["text_primary"],
            relief="solid",
            bd=1,
            padx=8,
            pady=6,
        )
        txt.grid(row=1, column=0, sticky="nsew")

        count_var = tk.StringVar(value=t("dialog.batch_count", count=0))
        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        btn_enqueue = ttk.Button(
            btn_row,
            text=t("dialog.batch_add_btn", count=0),
            style="Primary.TButton",
            state="disabled",
        )

        def _refresh_count(_e: Any = None) -> None:
            found = self._extract_urls_from_text(txt.get("1.0", "end-1c"))
            cnt = len(found)
            count_var.set(t("dialog.batch_count", count=cnt))
            btn_enqueue.configure(
                text=t("dialog.batch_add_btn", count=cnt),
                state="normal" if cnt > 0 else "disabled",
            )

        def _load_txt() -> None:
            path_str = filedialog.askopenfilename(
                parent=win,
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            )
            if not path_str:
                return
            try:
                content = Path(path_str).read_text(encoding="utf-8", errors="replace")
                if content:
                    existing = txt.get("1.0", "end-1c").strip()
                    txt.delete("1.0", "end")
                    txt.insert("1.0", f"{existing}\n{content}".strip() if existing else content)
                    _refresh_count()
            except OSError as exc:
                self._set_status(str(exc), is_error=True)

        def _submit() -> None:
            urls = self._extract_urls_from_text(txt.get("1.0", "end-1c"))
            if not urls:
                return
            if not self._prepare_output_dir():
                return
            self._sync_config_from_ui()
            save_config(self.config)
            added = 0
            for url_item in urls:
                req, meta = self._build_request_and_meta(url_item, title_override=url_item)
                outcome = self._enqueue_or_start_download(req, meta)
                if outcome in ("started", "queued"):
                    added += 1
            win.destroy()
            self._set_status(t("status.queued_added", pos=max(1, len(self._download_queue)), title=f"{added} URL"), is_success=True)

        btn_enqueue.configure(command=_submit)
        txt.bind("<KeyRelease>", _refresh_count)

        ttk.Button(btn_row, text=t("dialog.batch_load_txt"), style="Secondary.TButton", command=_load_txt).pack(
            side="left", padx=(0, 8)
        )
        ttk.Label(btn_row, textvariable=count_var, style="SmallCard.TLabel").pack(side="left")
        ttk.Button(btn_row, text=t("dialog.close"), style="Secondary.TButton", command=win.destroy).pack(
            side="right", padx=(6, 0)
        )
        btn_enqueue.pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())
        txt.focus_set()

    def _show_queue_manager_dialog(self) -> None:
        pal = THEME_PALETTES.get(self.config.theme, THEME_PALETTES["light"])
        win = tk.Toplevel(self.root)
        win.transient(self.root)
        win.grab_set()
        win.configure(bg=pal["bg_window"])
        win.geometry("600x380")
        win.minsize(480, 300)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)

        card = ttk.Frame(win, style="Card.TFrame", padding=14)
        card.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        lb = tk.Listbox(
            card,
            font=self.font_small,
            bg=pal["entry_bg"],
            fg=pal["text_primary"],
            selectbackground=pal["accent_blue"],
            selectforeground="#FFFFFF",
            activestyle="none",
        )
        lb.grid(row=0, column=0, sticky="nsew")

        def _reload(select_idx: int | None = None) -> None:
            win.title(t("dialog.queue_title", count=len(self._download_queue)))
            lb.delete(0, "end")
            for idx, item in enumerate(self._download_queue, start=1):
                m = item["meta"]
                lb.insert("end", f"{idx:02d}. {m.get('title') or m.get('url')} [{m.get('mode')}/{m.get('output_format')}]")
            if select_idx is not None and 0 <= select_idx < lb.size():
                lb.selection_set(select_idx)
            self._refresh_queue_banner()

        def _move(delta: int) -> None:
            sel = lb.curselection()
            if not sel:
                return
            idx = int(sel[0])
            new_idx = idx + delta
            items = list(self._download_queue)
            if 0 <= new_idx < len(items):
                items[idx], items[new_idx] = items[new_idx], items[idx]
                self._download_queue = collections.deque(items)
                _reload(new_idx)

        def _remove() -> None:
            sel = lb.curselection()
            if not sel:
                return
            idx = int(sel[0])
            items = list(self._download_queue)
            if 0 <= idx < len(items):
                items.pop(idx)
                self._download_queue = collections.deque(items)
                _reload(min(idx, len(items) - 1) if items else None)

        def _clear_all() -> None:
            self._on_clear_queue()
            _reload()

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(btn_row, text=t("dialog.queue_up"), style="Secondary.TButton", command=lambda: _move(-1)).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text=t("dialog.queue_down"), style="Secondary.TButton", command=lambda: _move(1)).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text=t("dialog.queue_remove"), style="Secondary.TButton", command=_remove).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text=t("btn.clear_queue"), style="Secondary.TButton", command=_clear_all).pack(side="left")
        ttk.Button(btn_row, text=t("dialog.close"), style="Primary.TButton", command=win.destroy).pack(side="right")

        _reload(0 if self._download_queue else None)
        win.bind("<Escape>", lambda _e: win.destroy())

    def _on_ui_language_changed(self, _event: Any = None) -> None:
        label = self.var_ui_lang_label.get()
        code = self._ui_lang_label_to_code.get(label)
        if not code or code == get_language():
            return
        active = set_language(code)
        self.config.language = active
        save_config(self.config)
        self._apply_ui_language(initial=False)
        self._set_status(t("status.lang_changed", lang=LANG_CODE_TO_NAME.get(active, active)))

    def _apply_ui_language(self, initial: bool = False) -> None:
        active_code = get_language()
        rtl = is_rtl(active_code)
        justify_val = "right" if rtl else "left"
        anchor_val = "e" if rtl else "w"

        self.root.title(f"{BRAND_NAME} - {t('app.subtitle')}")
        self.lbl_app_subtitle.configure(text=f"  -  {t('app.subtitle')}")
        self.lbl_version.configure(text=t("app.version", version=APP_VERSION))
        self.var_ui_lang_label.set(f"🌐 {LANG_CODE_TO_NAME.get(active_code, 'Türkçe')}")
        self.btn_howto.configure(text=t("btn.howto"))
        self.btn_about.configure(text=t("btn.about"))
        self._set_update_button_state(self._has_update_available, self._latest_update_version)
        self.lbl_ffmpeg_badge.configure(
            text=t("badge.ffmpeg_ok") if self.ffmpeg_path else t("badge.ffmpeg_missing")
        )
        self._refresh_js_badge()

        self.tab_bar.set_labels([("download", t("tab.download")), ("history", t("tab.history"))])

        self.lbl_section_url.configure(text=t("section.url"))
        self.btn_paste.configure(text=t("btn.paste"))
        self.btn_clear_url.configure(text=t("btn.clear"))
        self.btn_fetch.configure(text=t("btn.fetch"))
        self.btn_batch_urls.configure(text=t("btn.batch_urls"))

        if not self._video_info:
            self.var_preview_title.set(t("preview.placeholder"))
        else:
            extra = (
                t("preview.playlist_extra", count=self._video_info.playlist_count or "?")
                if self._video_info.is_playlist
                else ""
            )
            if self._video_info.is_live:
                extra += t("preview.live_badge")
            self.var_preview_meta.set(
                t(
                    "preview.meta",
                    uploader=self._video_info.uploader,
                    duration=self._video_info.duration_str,
                    extra=extra,
                )
            )

        self.lbl_section_settings.configure(text=t("section.settings"))
        self.lbl_mode.configure(text=t("label.mode"))
        self.rb_video.configure(text=t("mode.video"))
        self.rb_audio.configure(text=t("mode.audio"))
        self.rb_subs_only.configure(text=t("mode.subs_only"))
        self.lbl_quality.configure(text=t("label.quality"))
        self.lbl_format.configure(text=t("label.format"))
        self.lbl_audio_lang.configure(text=t("label.audio_lang"))
        self.lbl_sub_lang.configure(text=t("label.sub_lang"))
        self.chk_embed_subs.configure(text=t("chk.embed_subs"))
        self.lbl_folder.configure(text=t("label.folder"))
        self.btn_browse.configure(text=t("btn.browse"))
        self.btn_open_dir.configure(text=t("btn.open_folder"))

        self.btn_toggle_advanced.configure(
            text=t("adv.toggle_expanded") if self.config.show_advanced else t("adv.toggle_collapsed")
        )
        self.chk_playlist.configure(text=t("chk.playlist"))
        self.lbl_range.configure(text=t("label.range"))
        self.lbl_playlist_hint.configure(text=t("hint.subfolder"))
        self.lbl_time_range.configure(text=t("label.time_range"))
        self.lbl_time_start.configure(text=t("label.start"))
        self.lbl_time_end.configure(text=t("label.end"))
        self.lbl_time_hint.configure(text=t("hint.time_range"))
        self.chk_metadata.configure(text=t("chk.metadata"))
        self.chk_sponsorblock.configure(text=t("chk.sponsorblock"))
        self.lbl_cookies.configure(text=t("label.cookies"))
        self.chk_overwrite.configure(text=t("chk.overwrite"))
        self.lbl_overwrite_hint.configure(text=t("hint.overwrite"))
        self.chk_split_chapters.configure(text=t("chk.split_chapters"))
        self.chk_subfolder.configure(text=t("chk.subfolder"))
        self.lbl_filename_tpl.configure(text=t("label.filename_tpl"))
        self.lbl_rate_limit.configure(text=t("label.rate_limit"))
        self.lbl_proxy.configure(text=t("label.proxy"))
        self.chk_notify.configure(text=t("chk.notify"))
        self.chk_live_from_start.configure(text=t("chk.live_from_start"))
        self.lbl_live_from_start_hint.configure(text=t("hint.live_from_start"))

        # Dosya adı şablonu ve hız sınırı değerlerini koruyarak güncelle
        tpl_key = self.config.filename_template if initial else self._selected_filename_template_key()
        tpl_pairs = _get_filename_template_pairs()
        self._filename_tpl_label_to_key = {lbl: key for key, lbl in tpl_pairs}
        self.combo_filename_tpl["values"] = [lbl for _, lbl in tpl_pairs]
        self.var_filename_tpl_label.set(
            next((lbl for key, lbl in tpl_pairs if key == tpl_key), tpl_pairs[0][1])
        )
        self.combo_rate_limit["values"] = _get_rate_limit_values()
        if not self.config.rate_limit:
            self.var_rate_limit.set(t("rate.unlimited"))

        # Tarayıcı çerezi combobox değerlerini koruyarak güncelle
        browser_key = self.config.cookies_browser if initial else self._selected_browser_key()
        browser_pairs = _get_browser_cookie_pairs()
        self._browser_label_to_key = {lbl: key for key, lbl in browser_pairs}
        self.combo_browser["values"] = [lbl for _, lbl in browser_pairs]
        self.var_browser_label.set(
            next((lbl for key, lbl in browser_pairs if key == browser_key), browser_pairs[0][1])
        )
        self._update_cookies_file_controls()

        self._refresh_quality_and_format_options()
        self._refresh_audio_language_options()
        self._refresh_subtitle_language_options()
        self._update_playlist_picker_button_label()

        self._set_download_button_state(self._download_btn_state)
        self.btn_cancel.configure(text=t("btn.stop_save_live") if self._is_live_recording else t("btn.cancel"))
        self.btn_open_completed.configure(text=t("btn.open_folder"))
        self.btn_clear_queue.configure(text=t("btn.clear_queue"))
        self._refresh_queue_banner()

        self.btn_toggle_log.configure(
            text=t("log.hide") if self.config.show_log else t("log.show")
        )
        self.btn_copy_log.configure(text=t("btn.copy"))
        self.btn_clear_log.configure(text=t("btn.clear"))

        self.lbl_history_title.configure(text=t("history.title"))
        self.tree_history.heading("time", text=t("history.col_date"))
        self.tree_history.heading("title", text=t("history.col_title"))
        self.tree_history.heading("format", text=t("history.col_type"))
        self.tree_history.heading("progress", text=t("history.col_progress"))
        self.tree_history.heading("status", text=t("history.col_status"))
        self.btn_history_resume.configure(text=t("history.btn_resume"))
        self.btn_history_load.configure(text=t("history.btn_load"))
        self.btn_history_open.configure(text=t("btn.open_folder"))
        self.btn_history_delete.configure(text=t("history.btn_delete"))
        self.btn_history_clear.configure(text=t("history.btn_clear"))

        if initial:
            self.var_status.set(t("status.ready"))

        # RTL desteği (Arapça / Farsça için sağa hizalı metin akışı)
        for lbl_widget in (
            self.lbl_preview_title,
            self.lbl_preview_meta,
            self.lbl_preview_formats,
            self.lbl_status,
            self.lbl_overwrite_hint,
            self.lbl_live_from_start_hint,
            self.lbl_playlist_hint,
            self.lbl_time_hint,
        ):
            lbl_widget.configure(justify=justify_val, anchor=anchor_val)

    def _show_howto_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.transient(self.root)
        win.grab_set()
        active_code = get_language()
        lang_name = LANG_CODE_TO_NAME.get(active_code, active_code)
        win.title(t("dialog.howto_title", lang=lang_name))
        win.configure(bg=BG_WINDOW)
        win.geometry("680x520")
        win.minsize(520, 380)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)

        card = ttk.Frame(win, style="Card.TFrame", padding=12)
        card.grid(row=0, column=0, sticky="nsew", padx=12, pady=(12, 6))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        txt = tk.Text(
            card,
            wrap="word",
            font=self.font_body,
            bg="#FFFFFF",
            fg=TEXT_PRIMARY,
            relief="flat",
            padx=12,
            pady=10,
        )
        txt.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(card, orient="vertical", command=txt.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        txt.configure(yscrollcommand=scroll.set)

        doc_path = get_doc_path("HOWTO", active_code)
        content = ""
        if doc_path and doc_path.is_file():
            content = doc_path.read_text(encoding="utf-8", errors="replace")
        else:
            content = t("dialog.about_desc")

        txt.tag_configure("h1", font=(self.ui_font_name, 13, "bold"), foreground=BRAND_RED, spacing3=6)
        txt.tag_configure("h2", font=(self.ui_font_name, 11, "bold"), foreground=ACCENT_BLUE, spacing1=8, spacing3=3)
        txt.tag_configure("rtl", justify="right")

        rtl_tag = ("rtl",) if is_rtl(active_code) else ()
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                txt.insert("end", stripped[2:] + "\n", ("h1",) + rtl_tag)
            elif stripped.startswith("## "):
                txt.insert("end", stripped[3:] + "\n", ("h2",) + rtl_tag)
            elif stripped.startswith("---"):
                txt.insert("end", "─" * 52 + "\n")
            else:
                clean_line = line.replace("**", "")
                txt.insert("end", clean_line + "\n", rtl_tag)
        txt.configure(state="disabled")

        btn_bar = ttk.Frame(win, style="App.TFrame", padding=(12, 4, 12, 12))
        btn_bar.grid(row=1, column=0, sticky="ew")
        ttk.Button(btn_bar, text=t("dialog.close"), style="Primary.TButton", command=win.destroy).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())

    def _show_about_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.transient(self.root)
        win.grab_set()
        win.title(t("dialog.about_title"))
        win.configure(bg=BG_WINDOW)
        win.geometry("620x410")
        win.resizable(False, False)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)

        card = ttk.Frame(win, style="Card.TFrame", padding=18)
        card.grid(row=0, column=0, sticky="nsew", padx=14, pady=14)
        card.columnconfigure(0, weight=1)

        brand_row = ttk.Frame(card, style="Card.TFrame")
        brand_row.grid(row=0, column=0, sticky="w", pady=(0, 4))
        tk.Label(
            brand_row,
            text=BRAND_NAME,
            bg=BG_CARD,
            fg=BRAND_RED,
            font=self.font_brand,
        ).pack(side="left")
        tk.Label(
            brand_row,
            text=f"  -  {t('app.subtitle')}",
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            font=self.font_brand_sub,
        ).pack(side="left", pady=(3, 0))

        ttk.Label(
            card,
            text=t("app.version", version=APP_VERSION),
            style="Muted.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(0, 10))

        ttk.Label(
            card,
            text=t("dialog.about_desc"),
            style="Card.TLabel",
            wraplength=500,
        ).grid(row=2, column=0, sticky="w", pady=(0, 10))

        attr_box = tk.Label(
            card,
            text=t("dialog.about_attribution"),
            bg="#F8FAFC",
            fg=TEXT_PRIMARY,
            font=self.font_small,
            justify="right" if is_rtl() else "left",
            anchor="w",
            wraplength=490,
            padx=12,
            pady=10,
            bd=1,
            relief="solid",
        )
        attr_box.grid(row=3, column=0, sticky="ew", pady=(0, 14))

        links_row = ttk.Frame(card, style="Card.TFrame")
        links_row.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(
            links_row,
            text=t("dialog.about_btn_repo"),
            style="Secondary.TButton",
            command=lambda: webbrowser.open(f"https://github.com/{FORK_REPO}"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            links_row,
            text=t("dialog.about_btn_upstream"),
            style="Secondary.TButton",
            command=lambda: webbrowser.open("https://github.com/yt-dlp/yt-dlp"),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            links_row,
            text=t("dialog.about_btn_sites"),
            style="Secondary.TButton",
            command=lambda: webbrowser.open(f"https://github.com/{FORK_REPO}/blob/master/supportedsites.md"),
        ).pack(side="left")

        close_row = ttk.Frame(card, style="Card.TFrame")
        close_row.grid(row=5, column=0, sticky="ew")
        ttk.Button(
            close_row,
            text=t("dialog.close"),
            style="Primary.TButton",
            command=win.destroy,
        ).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())

    def _refresh_quality_and_format_options(self) -> None:
        mode = self.var_mode.get()
        if mode == "subs_only":
            self.combo_quality["values"] = [t("mode.subs_only")]
            self.var_quality_label.set(t("mode.subs_only"))
            self.combo_quality.configure(state="disabled")
            self.combo_format["values"] = ["SRT / JPG"]
            self.var_format_label.set("SRT / JPG")
            self.combo_format.configure(state="disabled")
            return

        if mode == "audio":
            best_audio = self._video_info.best_audio_bytes if self._video_info else None
            audio_label = (
                t("quality.best_audio_est", size=format_bytes(best_audio))
                if best_audio
                else t("quality.best_audio")
            )
            self._quality_label_to_key = {audio_label: "best"}
            self.combo_quality["values"] = [audio_label]
            self.var_quality_label.set(audio_label)
            self.combo_quality.configure(state="disabled")
            self.combo_format.configure(state="disabled" if (self._is_busy and self._active_task_kind in ("fetch", "update")) else "readonly")

            fmt_pairs = _get_audio_format_pairs()
            selected_fmt = self.config.audio_format
        else:
            lock_fields = self._is_busy and self._active_task_kind in ("fetch", "update")
            self.combo_quality.configure(state="disabled" if lock_fields else "readonly")
            self.combo_format.configure(state="disabled" if lock_fields else "readonly")

            if self._video_info and self._video_info.quality_options:
                best_est = self._video_info.best_video_bytes
                best_label = (
                    t("quality.best_est", size=format_bytes(best_est))
                    if best_est
                    else t("quality.best")
                )
                pairs: list[tuple[str, str]] = [("best", best_label)]
                for opt in self._video_info.quality_options:
                    pairs.append((str(opt.height), opt.label))
            else:
                pairs = _get_video_quality_pairs()

            selected_key = self.config.video_quality
            valid_keys = {k for k, _ in pairs}
            if selected_key not in valid_keys:
                selected_key = "best"

            self._quality_label_to_key = {label: key for key, label in pairs}
            q_labels = [label for _, label in pairs]
            self.combo_quality["values"] = q_labels
            self.var_quality_label.set(
                next((label for key, label in pairs if key == selected_key), q_labels[0])
            )

            fmt_pairs = _get_video_format_pairs()
            selected_fmt = self.config.video_format

        self._format_label_to_key = {label: key for key, label in fmt_pairs}
        f_labels = [label for _, label in fmt_pairs]
        self.combo_format["values"] = f_labels
        self.var_format_label.set(
            next((label for key, label in fmt_pairs if key == selected_fmt), f_labels[0])
        )

    def _refresh_advanced_controls(self) -> None:
        if self._is_busy:
            return
        pl_enabled = bool(self.var_download_playlist.get())
        self.entry_playlist_items.configure(state="normal" if pl_enabled else "disabled")
        if pl_enabled:
            self.btn_playlist_picker.configure(state="normal")
            if not self.btn_playlist_picker.winfo_manager():
                self.btn_playlist_picker.pack(side="left", padx=(6, 0), after=self.entry_playlist_items)
        else:
            if self.btn_playlist_picker.winfo_manager():
                self.btn_playlist_picker.pack_forget()
            self._close_playlist_picker()
        self._update_playlist_picker_button_label()

    def _reset_loaded_media_state(self) -> None:
        self._video_info = None
        self._last_fetched_url = ""
        self._thumb_photo = None
        self._current_thumb_url = ""
        if hasattr(self, "lbl_thumb_preview") and self.lbl_thumb_preview.winfo_manager():
            self.lbl_thumb_preview.configure(image="")
            self.lbl_thumb_preview.grid_forget()
        self._selected_audio_lang_key = "auto"
        self._selected_multi_audio_langs = []
        self._close_audio_lang_picker()
        self._selected_sub_lang_key = "none"
        self._selected_multi_sub_langs = []
        self._close_sub_lang_picker()
        self._playlist_entries = []
        self._playlist_selected_indices = None
        self._open_picker_after_fetch = False
        self._close_playlist_picker()
        self.var_preview_meta.set("")
        self.var_preview_formats.set("")
        self._update_playlist_picker_button_label()
        self._refresh_quality_and_format_options()
        self._refresh_audio_language_options()
        self._refresh_subtitle_language_options()
        if not self._is_busy and self._download_btn_state == "done":
            self._set_download_button_state("ready")

    def _on_playlist_checkbox_toggled(self) -> None:
        self._refresh_advanced_controls()
        if not self.var_download_playlist.get() or self._is_busy:
            return
        url = self.var_url.get().strip()
        if not url.startswith(("http://", "https://")):
            return
        needs_fetch = (
            not self._video_info
            or self._video_info.url != url
            or not self._playlist_entries
        )
        if needs_fetch:
            self._start_fetch_info(include_playlist=True, auto=True)

    def _update_playlist_picker_button_label(self) -> None:
        if self._playlist_entries:
            total = len(self._playlist_entries)
            selected = (
                total
                if self._playlist_selected_indices is None
                else len(self._playlist_selected_indices)
            )
            self.btn_playlist_picker.configure(
                text=t("btn.pick_videos_count", selected=selected, total=total)
            )
        else:
            self.btn_playlist_picker.configure(text=t("btn.pick_videos"))

    def _on_open_playlist_picker(self) -> None:
        if self._is_busy:
            return
        if self._playlist_picker_win is not None and self._playlist_picker_win.winfo_exists():
            self._close_playlist_picker()
            return
        url = self._validate_url()
        if not url:
            return
        if not self._video_info or self._video_info.url != url or not self._playlist_entries:
            self._open_picker_after_fetch = True
            self._start_fetch_info(include_playlist=True)
            return
        self._show_playlist_picker_popup()

    def _close_playlist_picker(self) -> None:
        win = self._playlist_picker_win
        self._playlist_picker_win = None
        self._playlist_picker_vars.clear()
        self._playlist_picker_count_var = None
        if win is not None:
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass

    def _show_playlist_picker_popup(self) -> None:
        self._close_playlist_picker()
        if not self._playlist_entries:
            return

        valid_indices = {item.index for item in self._playlist_entries}
        max_idx = max(valid_indices)
        if self._playlist_selected_indices is None:
            parsed = parse_playlist_range(self.var_playlist_items.get(), max_idx)
            self._playlist_selected_indices = parsed & valid_indices

        win = tk.Toplevel(self.root)
        self._playlist_picker_win = win
        win.transient(self.root)
        win.title(t("picker.pl_title", count=len(self._playlist_entries)))
        win.configure(bg=BG_WINDOW)
        win.minsize(440, 280)

        popup_w = 520
        popup_h = min(440, max(280, 120 + len(self._playlist_entries) * 28))
        self.btn_playlist_picker.update_idletasks()
        anchor_x = self.btn_playlist_picker.winfo_rootx()
        anchor_y = self.btn_playlist_picker.winfo_rooty() + self.btn_playlist_picker.winfo_height() + 4
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = max(20, min(anchor_x, screen_w - popup_w - 20))
        pos_y = max(20, min(anchor_y, screen_h - popup_h - 40))
        win.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")

        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)

        top_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        top_bar.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            top_bar,
            text=t("picker.select_all"),
            style="Secondary.TButton",
            command=self._playlist_select_all,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            top_bar,
            text=t("picker.deselect_all"),
            style="Secondary.TButton",
            command=self._playlist_deselect_all,
        ).pack(side="left")

        count_var = tk.StringVar()
        self._playlist_picker_count_var = count_var
        ttk.Label(top_bar, textvariable=count_var, style="SmallCard.TLabel").pack(side="right")

        list_wrap = ttk.Frame(win, style="Card.TFrame", padding=(8, 4))
        list_wrap.grid(row=1, column=0, sticky="nsew")
        list_wrap.columnconfigure(0, weight=1)
        list_wrap.rowconfigure(0, weight=1)

        canvas = tk.Canvas(list_wrap, bg=BG_CARD, highlightthickness=0, bd=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        vscroll = ttk.Scrollbar(list_wrap, orient="vertical", command=canvas.yview)
        vscroll.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=vscroll.set)

        inner = ttk.Frame(canvas, style="Card.TFrame", padding=(4, 4))
        inner_win = canvas.create_window((0, 0), window=inner, anchor="nw")

        inner.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(inner_win, width=e.width),
        )

        def _on_mousewheel(event: Any) -> None:
            if not canvas.winfo_exists():
                return
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")
            elif getattr(event, "delta", 0):
                canvas.yview_scroll(int(-1 * (event.delta / 120)) or (-1 if event.delta > 0 else 1), "units")

        def _bind_wheel(_e: Any) -> None:
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", _on_mousewheel)
            canvas.bind_all("<Button-5>", _on_mousewheel)

        def _unbind_wheel(_e: Any = None) -> None:
            try:
                canvas.unbind_all("<MouseWheel>")
                canvas.unbind_all("<Button-4>")
                canvas.unbind_all("<Button-5>")
            except tk.TclError:
                pass

        canvas.bind("<Enter>", _bind_wheel)
        canvas.bind("<Leave>", _unbind_wheel)

        self._playlist_picker_vars.clear()
        selected_set = self._playlist_selected_indices or set()
        for item in self._playlist_entries:
            var = tk.BooleanVar(value=(item.index in selected_set))
            self._playlist_picker_vars[item.index] = var
            dur_suffix = f" ({item.duration_str})" if item.duration_str else ""
            cb_text = f"{item.index:02d}. {item.title}{dur_suffix}"
            cb = ttk.Checkbutton(
                inner,
                text=cb_text,
                variable=var,
                style="Card.TCheckbutton",
                command=self._sync_selection_to_range_entry,
            )
            cb.pack(fill="x", anchor="w", pady=2)

        bottom_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        bottom_bar.grid(row=2, column=0, sticky="ew")
        ttk.Button(
            bottom_bar,
            text=t("picker.ok"),
            style="Primary.TButton",
            command=self._close_playlist_picker,
        ).pack(side="right")

        def _handle_close(_e: Any = None) -> None:
            _unbind_wheel()
            self._close_playlist_picker()

        win.bind("<Escape>", _handle_close)
        win.protocol("WM_DELETE_WINDOW", _handle_close)
        self._update_playlist_picker_counters()

    def _update_playlist_picker_counters(self) -> None:
        total = len(self._playlist_entries)
        selected_count = (
            total
            if self._playlist_selected_indices is None
            else len(self._playlist_selected_indices)
        )
        if self._playlist_picker_count_var is not None:
            self._playlist_picker_count_var.set(
                t("picker.selected_counter", selected=selected_count, total=total)
            )
        self._update_playlist_picker_button_label()

    def _playlist_select_all(self) -> None:
        for var in self._playlist_picker_vars.values():
            var.set(True)
        self._sync_selection_to_range_entry()

    def _playlist_deselect_all(self) -> None:
        for var in self._playlist_picker_vars.values():
            var.set(False)
        self._sync_selection_to_range_entry()

    def _sync_selection_to_range_entry(self) -> None:
        selected = {idx for idx, var in self._playlist_picker_vars.items() if var.get()}
        self._playlist_selected_indices = selected
        self._syncing_playlist_range = True
        try:
            self.var_playlist_items.set(format_playlist_range(selected))
        finally:
            self._syncing_playlist_range = False
        self._update_playlist_picker_counters()

    def _on_playlist_items_edited(self, _event: Any = None) -> None:
        if self._syncing_playlist_range or not self._playlist_entries:
            return
        valid_indices = {item.index for item in self._playlist_entries}
        max_idx = max(valid_indices)
        parsed = parse_playlist_range(self.var_playlist_items.get(), max_idx) & valid_indices
        self._playlist_selected_indices = parsed
        for idx, var in self._playlist_picker_vars.items():
            var.set(idx in parsed)
        self._update_playlist_picker_counters()

    def _on_toggle_advanced(self) -> None:
        self.config.show_advanced = not self.config.show_advanced
        self._apply_advanced_visibility(self.config.show_advanced)

    def _apply_advanced_visibility(self, visible: bool) -> None:
        if visible:
            self.btn_toggle_advanced.configure(text=t("adv.toggle_expanded"))
            self.advanced_card._outer_frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))  # type: ignore[attr-defined]
        else:
            self.btn_toggle_advanced.configure(text=t("adv.toggle_collapsed"))
            self.advanced_card._outer_frame.grid_forget()  # type: ignore[attr-defined]

    def _on_mode_changed(self) -> None:
        self.config.mode = self.var_mode.get()
        self._refresh_quality_and_format_options()
        self._refresh_audio_language_options()
        self._refresh_subtitle_language_options()
        self._mark_download_inputs_changed()

    def _refresh_audio_language_options(self) -> None:
        pairs: list[tuple[str, str]] = [("auto", t("audio.auto"))]
        tracks: list[AudioTrack] = list(self._video_info.audio_tracks) if self._video_info else []
        for track in tracks:
            pairs.append((track.code, track.label))
        if len(tracks) > 1 and self.var_mode.get() == "video":
            pairs.append(("all", t("audio.all", count=len(tracks))))
            if self._selected_audio_lang_key == "multi" and len(self._selected_multi_audio_langs) >= 2:
                preview_codes = ", ".join(self._selected_multi_audio_langs[:4])
                if len(self._selected_multi_audio_langs) > 4:
                    preview_codes += ", ..."
                pairs.append(
                    (
                        "multi",
                        t("audio.multi", count=len(self._selected_multi_audio_langs), codes=preview_codes),
                    )
                )

        self._audio_lang_label_to_key = {label: key for key, label in pairs}
        valid_keys = {key for key, _ in pairs}
        if self._selected_audio_lang_key not in valid_keys:
            self._selected_audio_lang_key = "auto"
            self._selected_multi_audio_langs = []

        labels = [label for _, label in pairs]
        self.combo_audio_lang["values"] = labels
        selected_label = next(
            (label for key, label in pairs if key == self._selected_audio_lang_key),
            labels[0],
        )
        self.var_audio_lang_label.set(selected_label)

        show_picker = len(tracks) > 1 and self.var_mode.get() == "video"
        if show_picker:
            if not self.btn_audio_lang_picker.winfo_manager():
                self.btn_audio_lang_picker.grid(row=0, column=1, sticky="w", padx=(8, 0))
            self.btn_audio_lang_picker.configure(state="disabled" if self._is_busy else "normal")
        else:
            if self.btn_audio_lang_picker.winfo_manager():
                self.btn_audio_lang_picker.grid_forget()
            self._close_audio_lang_picker()
        self._update_audio_picker_button_label()

        if len(tracks) > 1:
            self.var_audio_lang_hint.set(t("audio.hint", count=len(tracks)))
        else:
            self.var_audio_lang_hint.set("")

        if self._is_busy or len(pairs) <= 1:
            self.combo_audio_lang.configure(state="disabled")
        else:
            self.combo_audio_lang.configure(state="readonly")

    def _on_audio_lang_selected(self, _event: Any = None) -> None:
        label = self.var_audio_lang_label.get()
        key = self._audio_lang_label_to_key.get(label)
        if key:
            self._selected_audio_lang_key = key
            tracks = list(self._video_info.audio_tracks) if self._video_info else []
            if key == "auto":
                self._selected_multi_audio_langs = []
            elif key == "all":
                self._selected_multi_audio_langs = [t.code for t in tracks]
            elif key != "multi":
                self._selected_multi_audio_langs = [key]
            self._update_audio_picker_button_label()
        self._mark_download_inputs_changed()

    def _update_audio_picker_button_label(self) -> None:
        tracks = list(self._video_info.audio_tracks) if self._video_info else []
        total = len(tracks)
        if total > 1:
            if self._selected_audio_lang_key == "all":
                count = total
            elif self._selected_audio_lang_key == "multi":
                count = len(self._selected_multi_audio_langs)
            elif self._selected_audio_lang_key not in ("", "auto"):
                count = 1
            else:
                count = 0
            if count > 0:
                self.btn_audio_lang_picker.configure(
                    text=t("btn.multi_lang_count", count=count, total=total)
                )
            else:
                self.btn_audio_lang_picker.configure(text=t("btn.multi_lang"))
        else:
            self.btn_audio_lang_picker.configure(text=t("btn.multi_lang"))

    def _on_open_audio_lang_picker(self) -> None:
        if self._is_busy or not self._video_info or len(self._video_info.audio_tracks) <= 1:
            return
        if self._audio_picker_win is not None and self._audio_picker_win.winfo_exists():
            self._close_audio_lang_picker()
            return
        self._show_audio_lang_picker_popup()

    def _close_audio_lang_picker(self) -> None:
        win = self._audio_picker_win
        self._audio_picker_win = None
        self._audio_picker_vars.clear()
        self._audio_picker_count_var = None
        if win is not None:
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass

    def _show_audio_lang_picker_popup(self) -> None:
        self._close_audio_lang_picker()
        tracks = list(self._video_info.audio_tracks) if self._video_info else []
        if len(tracks) <= 1:
            return

        if self._selected_audio_lang_key == "all":
            initial_selected = {t.code for t in tracks}
        elif self._selected_audio_lang_key == "multi":
            initial_selected = set(self._selected_multi_audio_langs)
        elif self._selected_audio_lang_key not in ("", "auto"):
            initial_selected = {self._selected_audio_lang_key}
        else:
            initial_selected = set()

        win = tk.Toplevel(self.root)
        self._audio_picker_win = win
        win.transient(self.root)
        win.title(t("picker.audio_title", count=len(tracks)))
        win.configure(bg=BG_WINDOW)
        win.minsize(420, 260)

        popup_w = 460
        popup_h = min(420, max(270, 145 + len(tracks) * 28))
        self.btn_audio_lang_picker.update_idletasks()
        anchor_x = self.btn_audio_lang_picker.winfo_rootx()
        anchor_y = self.btn_audio_lang_picker.winfo_rooty() + self.btn_audio_lang_picker.winfo_height() + 4
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = max(20, min(anchor_x, screen_w - popup_w - 20))
        pos_y = max(20, min(anchor_y, screen_h - popup_h - 40))
        win.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")

        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)

        top_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        top_bar.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            top_bar,
            text=t("picker.select_all"),
            style="Secondary.TButton",
            command=self._audio_picker_select_all,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            top_bar,
            text=t("picker.deselect_all"),
            style="Secondary.TButton",
            command=self._audio_picker_deselect_all,
        ).pack(side="left")

        count_var = tk.StringVar()
        self._audio_picker_count_var = count_var
        ttk.Label(top_bar, textvariable=count_var, style="SmallCard.TLabel").pack(side="right")

        list_wrap = ttk.Frame(win, style="Card.TFrame", padding=(8, 4))
        list_wrap.grid(row=1, column=0, sticky="nsew")
        list_wrap.columnconfigure(0, weight=1)
        list_wrap.rowconfigure(0, weight=1)

        canvas = tk.Canvas(list_wrap, bg=BG_CARD, highlightthickness=0, bd=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        vscroll = ttk.Scrollbar(list_wrap, orient="vertical", command=canvas.yview)
        vscroll.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=vscroll.set)

        inner = ttk.Frame(canvas, style="Card.TFrame", padding=(4, 4))
        inner_win = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(inner_win, width=e.width))

        def _on_mousewheel(event: Any) -> None:
            if not canvas.winfo_exists():
                return
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")
            elif getattr(event, "delta", 0):
                canvas.yview_scroll(int(-1 * (event.delta / 120)) or (-1 if event.delta > 0 else 1), "units")

        def _bind_wheel(_e: Any) -> None:
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", _on_mousewheel)
            canvas.bind_all("<Button-5>", _on_mousewheel)

        def _unbind_wheel(_e: Any = None) -> None:
            try:
                canvas.unbind_all("<MouseWheel>")
                canvas.unbind_all("<Button-4>")
                canvas.unbind_all("<Button-5>")
            except tk.TclError:
                pass

        canvas.bind("<Enter>", _bind_wheel)
        canvas.bind("<Leave>", _unbind_wheel)

        self._audio_picker_vars.clear()
        for track in tracks:
            var = tk.BooleanVar(value=(track.code in initial_selected))
            self._audio_picker_vars[track.code] = var
            cb = ttk.Checkbutton(
                inner,
                text=track.label,
                variable=var,
                style="Card.TCheckbutton",
                command=self._sync_audio_picker_selection,
            )
            cb.pack(fill="x", anchor="w", pady=2)

        bottom_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        bottom_bar.grid(row=2, column=0, sticky="ew")
        ttk.Label(
            bottom_bar,
            text=t("picker.audio_note"),
            style="Muted.TLabel",
            wraplength=330,
        ).pack(side="left", anchor="w")

        def _handle_close(_e: Any = None) -> None:
            _unbind_wheel()
            self._close_audio_lang_picker()

        ttk.Button(
            bottom_bar,
            text=t("picker.ok"),
            style="Primary.TButton",
            command=_handle_close,
        ).pack(side="right")

        win.bind("<Escape>", _handle_close)
        win.protocol("WM_DELETE_WINDOW", _handle_close)
        self._update_audio_picker_counter()

    def _update_audio_picker_counter(self) -> None:
        tracks = list(self._video_info.audio_tracks) if self._video_info else []
        total = len(tracks)
        selected_count = sum(1 for var in self._audio_picker_vars.values() if var.get())
        if self._audio_picker_count_var is not None:
            self._audio_picker_count_var.set(
                t("picker.selected_counter", selected=selected_count, total=total)
            )

    def _audio_picker_select_all(self) -> None:
        for var in self._audio_picker_vars.values():
            var.set(True)
        self._sync_audio_picker_selection()

    def _audio_picker_deselect_all(self) -> None:
        for var in self._audio_picker_vars.values():
            var.set(False)
        self._sync_audio_picker_selection()

    def _sync_audio_picker_selection(self) -> None:
        tracks = list(self._video_info.audio_tracks) if self._video_info else []
        selected = [t.code for t in tracks if t.code in self._audio_picker_vars and self._audio_picker_vars[t.code].get()]
        self._selected_multi_audio_langs = selected
        if len(selected) == 0:
            self._selected_audio_lang_key = "auto"
        elif len(selected) == 1:
            self._selected_audio_lang_key = selected[0]
        elif len(selected) == len(tracks) and len(tracks) > 1:
            self._selected_audio_lang_key = "all"
        else:
            self._selected_audio_lang_key = "multi"
        self._update_audio_picker_counter()
        self._refresh_audio_language_options()
        self._mark_download_inputs_changed()

    def _subtitle_tracks_for_ui(self) -> list[SubtitleTrack]:
        if self._video_info and not self._video_info.is_playlist:
            return list(self._video_info.subtitle_tracks)
        return []

    def _resolve_subtitle_request_fields(self) -> tuple[bool, str]:
        key = (self._selected_sub_lang_key or "none").strip()
        if not key or key == "none":
            return (False, "")
        tracks = self._subtitle_tracks_for_ui()
        if key == "all_manual":
            manual_codes = [t.code for t in tracks if not t.is_auto]
            return (True, ",".join(manual_codes)) if manual_codes else (False, "")
        if key == "multi":
            return (True, ",".join(self._selected_multi_sub_langs)) if self._selected_multi_sub_langs else (False, "")
        return (True, key)

    def _refresh_subtitle_language_options(self) -> None:
        has_single_video_info = bool(self._video_info and not self._video_info.is_playlist)
        tracks = self._subtitle_tracks_for_ui()
        manual_tracks = [t for t in tracks if not t.is_auto]

        if has_single_video_info and not tracks:
            pairs: list[tuple[str, str]] = [("none", t("sub.not_found"))]
        elif tracks:
            pairs = [("none", t("sub.none"))]
            for track in tracks:
                pairs.append((track.code, track.label))
            if len(manual_tracks) >= 2:
                pairs.append(("all_manual", t("sub.all_manual", count=len(manual_tracks))))
            if self._selected_sub_lang_key == "multi" and len(self._selected_multi_sub_langs) >= 2:
                preview_codes = ", ".join(self._selected_multi_sub_langs[:4])
                if len(self._selected_multi_sub_langs) > 4:
                    preview_codes += ", ..."
                pairs.append(
                    (
                        "multi",
                        t("sub.multi", count=len(self._selected_multi_sub_langs), codes=preview_codes),
                    )
                )
        else:
            pairs = [
                ("none", t("sub.none")),
                ("tr", t("sub.tr")),
                ("en", t("sub.en")),
                ("tr,en", t("sub.tr_en")),
            ]

        self._sub_lang_label_to_key = {label: key for key, label in pairs}
        valid_keys = {key for key, _ in pairs}
        if self._selected_sub_lang_key not in valid_keys:
            self._selected_sub_lang_key = "none"
            self._selected_multi_sub_langs = []

        labels = [label for _, label in pairs]
        self.combo_sub_lang["values"] = labels
        selected_label = next(
            (label for key, label in pairs if key == self._selected_sub_lang_key),
            labels[0],
        )
        self.var_sub_lang_label.set(selected_label)

        show_picker = len(tracks) > 1
        if show_picker:
            if not self.btn_sub_lang_picker.winfo_manager():
                self.btn_sub_lang_picker.grid(row=0, column=1, sticky="w", padx=(8, 0))
            self.btn_sub_lang_picker.configure(state="disabled" if self._is_busy else "normal")
        else:
            if self.btn_sub_lang_picker.winfo_manager():
                self.btn_sub_lang_picker.grid_forget()
            self._close_sub_lang_picker()
        self._update_sub_picker_button_label()

        if tracks:
            manual_cnt = len(manual_tracks)
            auto_cnt = len(tracks) - manual_cnt
            if manual_cnt and auto_cnt:
                self.var_sub_lang_hint.set(t("sub.hint_both", manual=manual_cnt, auto=auto_cnt))
            elif manual_cnt:
                self.var_sub_lang_hint.set(t("sub.hint_manual", manual=manual_cnt))
            else:
                self.var_sub_lang_hint.set(t("sub.hint_auto", auto=auto_cnt))
        else:
            self.var_sub_lang_hint.set("")

        if self._is_busy or len(pairs) <= 1:
            self.combo_sub_lang.configure(state="disabled")
        else:
            self.combo_sub_lang.configure(state="readonly")

        embed_enabled = (
            not self._is_busy
            and self._selected_sub_lang_key != "none"
            and self.var_mode.get() == "video"
        )
        self.chk_embed_subs.configure(state="normal" if embed_enabled else "disabled")

    def _on_sub_lang_selected(self, _event: Any = None) -> None:
        label = self.var_sub_lang_label.get()
        key = self._sub_lang_label_to_key.get(label)
        if key:
            self._selected_sub_lang_key = key
            tracks = self._subtitle_tracks_for_ui()
            if key == "none":
                self._selected_multi_sub_langs = []
            elif key == "all_manual":
                self._selected_multi_sub_langs = [t.code for t in tracks if not t.is_auto]
            elif key != "multi":
                self._selected_multi_sub_langs = [key]
            self._refresh_subtitle_language_options()
        self._mark_download_inputs_changed()

    def _update_sub_picker_button_label(self) -> None:
        tracks = self._subtitle_tracks_for_ui()
        total = len(tracks)
        if total > 1:
            if self._selected_sub_lang_key == "all_manual":
                count = sum(1 for t in tracks if not t.is_auto)
            elif self._selected_sub_lang_key == "multi":
                count = len(self._selected_multi_sub_langs)
            elif self._selected_sub_lang_key not in ("", "none"):
                count = 1
            else:
                count = 0
            if count > 0:
                self.btn_sub_lang_picker.configure(
                    text=t("btn.multi_lang_count", count=count, total=total)
                )
            else:
                self.btn_sub_lang_picker.configure(text=t("btn.multi_lang"))
        else:
            self.btn_sub_lang_picker.configure(text=t("btn.multi_lang"))

    def _on_open_sub_lang_picker(self) -> None:
        tracks = self._subtitle_tracks_for_ui()
        if self._is_busy or len(tracks) <= 1:
            return
        if self._sub_picker_win is not None and self._sub_picker_win.winfo_exists():
            self._close_sub_lang_picker()
            return
        self._show_sub_lang_picker_popup()

    def _close_sub_lang_picker(self) -> None:
        win = self._sub_picker_win
        self._sub_picker_win = None
        self._sub_picker_vars.clear()
        self._sub_picker_count_var = None
        if win is not None:
            try:
                if win.winfo_exists():
                    win.destroy()
            except tk.TclError:
                pass

    def _show_sub_lang_picker_popup(self) -> None:
        self._close_sub_lang_picker()
        tracks = self._subtitle_tracks_for_ui()
        if len(tracks) <= 1:
            return

        manual_tracks = [t for t in tracks if not t.is_auto]
        if self._selected_sub_lang_key == "all_manual":
            initial_selected = {t.code for t in manual_tracks}
        elif self._selected_sub_lang_key == "multi":
            initial_selected = set(self._selected_multi_sub_langs)
        elif self._selected_sub_lang_key not in ("", "none"):
            initial_selected = {self._selected_sub_lang_key}
        else:
            initial_selected = set()

        win = tk.Toplevel(self.root)
        self._sub_picker_win = win
        win.transient(self.root)
        win.title(t("picker.sub_title", count=len(tracks)))
        win.configure(bg=BG_WINDOW)
        win.minsize(440, 300)

        popup_w = 480
        popup_h = min(460, max(300, 175 + len(tracks) * 26))
        self.btn_sub_lang_picker.update_idletasks()
        anchor_x = self.btn_sub_lang_picker.winfo_rootx()
        anchor_y = self.btn_sub_lang_picker.winfo_rooty() + self.btn_sub_lang_picker.winfo_height() + 4
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = max(20, min(anchor_x, screen_w - popup_w - 20))
        pos_y = max(20, min(anchor_y, screen_h - popup_h - 40))
        win.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")

        win.columnconfigure(0, weight=1)
        win.rowconfigure(2, weight=1)

        top_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        top_bar.grid(row=0, column=0, sticky="ew")
        if manual_tracks:
            ttk.Button(
                top_bar,
                text=t("picker.select_manual", count=len(manual_tracks)),
                style="Secondary.TButton",
                command=self._sub_picker_select_manual,
            ).pack(side="left", padx=(0, 6))
        ttk.Button(
            top_bar,
            text=t("picker.deselect_all"),
            style="Secondary.TButton",
            command=self._sub_picker_deselect_all,
        ).pack(side="left")

        count_var = tk.StringVar()
        self._sub_picker_count_var = count_var
        ttk.Label(top_bar, textvariable=count_var, style="SmallCard.TLabel").pack(side="right")

        search_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 4))
        search_bar.grid(row=1, column=0, sticky="ew")
        search_bar.columnconfigure(1, weight=1)
        ttk.Label(search_bar, text=t("picker.search"), style="SmallCard.TLabel").grid(row=0, column=0, padx=(0, 6))
        search_var = tk.StringVar()
        entry_search = ttk.Entry(search_bar, textvariable=search_var)
        entry_search.grid(row=0, column=1, sticky="ew")

        list_wrap = ttk.Frame(win, style="Card.TFrame", padding=(8, 4))
        list_wrap.grid(row=2, column=0, sticky="nsew")
        list_wrap.columnconfigure(0, weight=1)
        list_wrap.rowconfigure(0, weight=1)

        canvas = tk.Canvas(list_wrap, bg=BG_CARD, highlightthickness=0, bd=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        vscroll = ttk.Scrollbar(list_wrap, orient="vertical", command=canvas.yview)
        vscroll.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=vscroll.set)

        inner = ttk.Frame(canvas, style="Card.TFrame", padding=(4, 4))
        inner_win = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(inner_win, width=e.width))

        def _on_mousewheel(event: Any) -> None:
            if not canvas.winfo_exists():
                return
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")
            elif getattr(event, "delta", 0):
                canvas.yview_scroll(int(-1 * (event.delta / 120)) or (-1 if event.delta > 0 else 1), "units")

        def _bind_wheel(_e: Any) -> None:
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", _on_mousewheel)
            canvas.bind_all("<Button-5>", _on_mousewheel)

        def _unbind_wheel(_e: Any = None) -> None:
            try:
                canvas.unbind_all("<MouseWheel>")
                canvas.unbind_all("<Button-4>")
                canvas.unbind_all("<Button-5>")
            except tk.TclError:
                pass

        canvas.bind("<Enter>", _bind_wheel)
        canvas.bind("<Leave>", _unbind_wheel)

        self._sub_picker_vars.clear()
        row_widgets: list[tuple[SubtitleTrack, ttk.Checkbutton]] = []
        for track in tracks:
            var = tk.BooleanVar(value=(track.code in initial_selected))
            self._sub_picker_vars[track.code] = var
            cb = ttk.Checkbutton(
                inner,
                text=track.label,
                variable=var,
                style="Card.TCheckbutton",
                command=self._sync_sub_picker_selection,
            )
            cb.pack(fill="x", anchor="w", pady=2)
            row_widgets.append((track, cb))

        def _apply_search_filter(*_args: Any) -> None:
            q = search_var.get().strip().lower()
            for track_item, cb_widget in row_widgets:
                cb_widget.pack_forget()
            for track_item, cb_widget in row_widgets:
                if not q or q in track_item.label.lower() or q in track_item.code.lower():
                    cb_widget.pack(fill="x", anchor="w", pady=2)
            canvas.yview_moveto(0.0)

        search_var.trace_add("write", _apply_search_filter)

        bottom_bar = ttk.Frame(win, style="Card.TFrame", padding=(10, 8))
        bottom_bar.grid(row=3, column=0, sticky="ew")
        ttk.Label(
            bottom_bar,
            text=t("picker.sub_note"),
            style="Muted.TLabel",
            wraplength=350,
        ).pack(side="left", anchor="w")

        def _handle_close(_e: Any = None) -> None:
            _unbind_wheel()
            self._close_sub_lang_picker()

        ttk.Button(
            bottom_bar,
            text=t("picker.ok"),
            style="Primary.TButton",
            command=_handle_close,
        ).pack(side="right")

        win.bind("<Escape>", _handle_close)
        win.protocol("WM_DELETE_WINDOW", _handle_close)
        self._update_sub_picker_counter()
        entry_search.focus_set()

    def _update_sub_picker_counter(self) -> None:
        tracks = self._subtitle_tracks_for_ui()
        total = len(tracks)
        selected_count = sum(1 for var in self._sub_picker_vars.values() if var.get())
        if self._sub_picker_count_var is not None:
            self._sub_picker_count_var.set(
                t("picker.selected_counter", selected=selected_count, total=total)
            )

    def _sub_picker_select_manual(self) -> None:
        tracks = self._subtitle_tracks_for_ui()
        manual_codes = {t.code for t in tracks if not t.is_auto}
        for code, var in self._sub_picker_vars.items():
            var.set(code in manual_codes)
        self._sync_sub_picker_selection()

    def _sub_picker_deselect_all(self) -> None:
        for var in self._sub_picker_vars.values():
            var.set(False)
        self._sync_sub_picker_selection()

    def _sync_sub_picker_selection(self) -> None:
        tracks = self._subtitle_tracks_for_ui()
        selected = [t.code for t in tracks if t.code in self._sub_picker_vars and self._sub_picker_vars[t.code].get()]
        manual_codes = [t.code for t in tracks if not t.is_auto]
        self._selected_multi_sub_langs = selected
        if len(selected) == 0:
            self._selected_sub_lang_key = "none"
        elif len(selected) == 1:
            self._selected_sub_lang_key = selected[0]
        elif len(manual_codes) >= 2 and selected == manual_codes:
            self._selected_sub_lang_key = "all_manual"
        else:
            self._selected_sub_lang_key = "multi"
        self._update_sub_picker_counter()
        self._refresh_subtitle_language_options()
        self._mark_download_inputs_changed()

    def _set_download_button_state(self, state_name: str) -> None:
        self._download_btn_state = state_name
        mapping = {
            "ready": ("Primary.TButton", t("btn.download"), "normal"),
            "queue_add": ("Primary.TButton", t("btn.queue_add"), "normal"),
            "fetching": ("Primary.TButton", t("btn.fetching"), "disabled"),
            "downloading": ("Primary.TButton", t("btn.downloading"), "disabled"),
            "merging": ("Primary.TButton", t("btn.merging"), "disabled"),
            "translating": ("Primary.TButton", t("btn.translating"), "disabled"),
            "updating": ("Primary.TButton", t("btn.updating"), "disabled"),
            "done": ("SuccessDone.TButton", t("btn.done"), "disabled"),
        }
        style_name, text, widget_state = mapping.get(
            state_name,
            ("Primary.TButton", t("btn.download"), "normal"),
        )
        self.btn_download.configure(style=style_name, text=text, state=widget_state)

    def _mark_download_inputs_changed(self, *_args: Any) -> None:
        if not self._is_busy and self._download_btn_state == "done":
            self._set_download_button_state("ready")

    def _on_quality_selected(self, _event: Any = None) -> None:
        label = self.var_quality_label.get()
        key = self._quality_label_to_key.get(label)
        if not key:
            return
        if self.var_mode.get() == "video":
            self.config.video_quality = key

    def _on_format_selected(self, _event: Any = None) -> None:
        label = self.var_format_label.get()
        key = self._format_label_to_key.get(label)
        if not key:
            return
        if self.var_mode.get() == "audio":
            self.config.audio_format = key
        else:
            self.config.video_format = key

    def _on_url_entry_paste(self, _event: Any = None) -> None:
        self._schedule_auto_fetch(delay_ms=250)

    def _schedule_auto_fetch(self, delay_ms: int = 250) -> None:
        if self._auto_fetch_after_id is not None:
            try:
                self.root.after_cancel(self._auto_fetch_after_id)
            except tk.TclError:
                pass
            self._auto_fetch_after_id = None
        self._auto_fetch_after_id = self.root.after(delay_ms, self._run_auto_fetch)

    def _run_auto_fetch(self) -> None:
        self._auto_fetch_after_id = None
        if self._is_fetching_info or (self._is_busy and self._active_task_kind == "update"):
            return
        url = self.var_url.get().strip()
        if not (url.startswith("http://") or url.startswith("https://")):
            return
        if self._video_info and self._video_info.url == url and url == self._last_fetched_url:
            return
        if self._video_info and self._video_info.url != url:
            self._reset_loaded_media_state()
        self._start_fetch_info(include_playlist=bool(self.var_download_playlist.get()), auto=True)

    def _on_paste_url(self) -> None:
        try:
            text = self.root.clipboard_get().strip()
        except tk.TclError:
            self._set_status(t("status.clipboard_empty"), is_error=True)
            return
        if text:
            self.var_url.set(text)
            self._reset_loaded_media_state()
            if text.startswith(("http://", "https://")):
                self._set_status(t("status.pasted_auto"))
                self._schedule_auto_fetch(delay_ms=250)
            else:
                self._set_status(t("status.pasted"))

    def _on_clear_url(self) -> None:
        if self._auto_fetch_after_id is not None:
            try:
                self.root.after_cancel(self._auto_fetch_after_id)
            except tk.TclError:
                pass
            self._auto_fetch_after_id = None
        self._hide_open_completed_button()
        self.var_url.set("")
        self._reset_loaded_media_state()
        self.lbl_preview_title.configure(style="Muted.TLabel")
        self.var_preview_title.set(t("preview.placeholder"))
        self.entry_url.focus_set()

    def _on_browse_dir(self) -> None:
        initial = self.var_output_dir.get().strip() or str(Path.home())
        chosen = filedialog.askdirectory(parent=self.root, initialdir=initial, title=t("dialog.browse_dir"))
        if chosen:
            self.var_output_dir.set(chosen)
            self.config.download_dir = chosen

    def _on_open_dir(self) -> None:
        ok, err = open_folder(self.var_output_dir.get().strip())
        if not ok:
            self._set_status(err, is_error=True)

    def _show_ffmpeg_info(self) -> None:
        if self.ffmpeg_path:
            messagebox.showinfo(
                t("dialog.ffmpeg_title"),
                t("dialog.ffmpeg_ok", path=self.ffmpeg_path),
                parent=self.root,
            )
        else:
            messagebox.showwarning(
                t("dialog.ffmpeg_title"),
                t("dialog.ffmpeg_missing"),
                parent=self.root,
            )

    def _on_toggle_log(self) -> None:
        self.config.show_log = not self.config.show_log
        self._apply_log_visibility(self.config.show_log, resize=True)

    def _apply_log_visibility(self, visible: bool, resize: bool) -> None:
        if visible:
            self.btn_toggle_log.configure(text=t("log.hide"))
            self.log_actions.grid(row=0, column=1, sticky="e")
            self.log_frame.grid(row=6, column=0, sticky="nsew", pady=(6, 0))
            self.tab_download.rowconfigure(6, weight=1)
            if resize and self.root.winfo_height() < 760:
                self.root.geometry(f"{self.root.winfo_width()}x780")
        else:
            self.btn_toggle_log.configure(text=t("log.show"))
            self.log_actions.grid_forget()
            self.log_frame.grid_forget()
            self.tab_download.rowconfigure(6, weight=0)
            if resize and self.root.winfo_height() > 690:
                self.root.geometry(f"{self.root.winfo_width()}x670")

    def _on_copy_log(self) -> None:
        content = self.txt_log.get("1.0", "end-1c")
        if not content.strip():
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self._set_status(t("status.log_copied"))

    def _on_clear_log(self) -> None:
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    def _append_log(self, text: str) -> None:
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", text + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _set_status(self, message: str, is_error: bool = False, is_success: bool = False) -> None:
        pal = THEME_PALETTES.get(self.config.theme, THEME_PALETTES["light"])
        self.var_status.set(message)
        if is_error:
            err_fg = "#F87171" if self.config.theme == "dark" else DANGER_RED
            self.lbl_status.configure(foreground=err_fg)
        elif is_success:
            self.lbl_status.configure(foreground=pal["success_fg"])
        else:
            self.lbl_status.configure(foreground=pal["text_primary"])

    def _set_busy(self, busy: bool, indeterminate: bool = False) -> None:
        self._is_busy = busy
        allow_queue_edits = busy and self._active_task_kind in ("download", "sub_translate")
        lock_inputs = busy and not allow_queue_edits

        state_normal = "disabled" if lock_inputs else "normal"
        state_combo = "disabled" if lock_inputs else "readonly"

        self.entry_url.configure(state=state_normal)
        self.btn_paste.configure(state=state_normal)
        self.btn_clear_url.configure(state=state_normal)
        self.btn_fetch.configure(state="disabled" if (self._is_fetching_info or lock_inputs) else "normal")
        self.rb_video.configure(state=state_normal)
        self.rb_audio.configure(state=state_normal)
        self.rb_subs_only.configure(state=state_normal)
        if lock_inputs or self.var_mode.get() in ("audio", "subs_only"):
            self.combo_quality.configure(state="disabled")
        else:
            self.combo_quality.configure(state="readonly")
        if lock_inputs or self.var_mode.get() == "subs_only":
            self.combo_format.configure(state="disabled")
        else:
            self.combo_format.configure(state="readonly")
        self.entry_dir.configure(state=state_normal)
        self.btn_browse.configure(state=state_normal)
        if busy:
            if allow_queue_edits:
                self._set_download_button_state("queue_add")
            else:
                busy_btn_state = {
                    "fetch": "fetching",
                    "update": "updating",
                }.get(self._active_task_kind or "download", "downloading")
                self._set_download_button_state(busy_btn_state)
        elif self._download_btn_state != "done":
            self._set_download_button_state("ready")
        self.btn_update.configure(state="disabled" if busy else "normal")
        self.btn_cancel.configure(state="normal" if busy else "disabled")
        if not busy:
            self._is_live_recording = False
            self.btn_cancel.configure(text=t("btn.cancel"))

        self.chk_playlist.configure(state=state_normal)
        self.entry_time_start.configure(state=state_normal)
        self.entry_time_end.configure(state=state_normal)
        self.chk_metadata.configure(state=state_normal)
        self.chk_sponsorblock.configure(state=state_normal)
        self.chk_overwrite.configure(state=state_normal)
        self.chk_live_from_start.configure(state=state_normal)
        self.chk_split_chapters.configure(state=state_normal)
        self.chk_subfolder.configure(state=state_normal)
        self.combo_filename_tpl.configure(state=state_combo)
        self.combo_rate_limit.configure(state=state_normal)
        self.entry_proxy.configure(state=state_normal)
        self.combo_browser.configure(state=state_combo)
        self.btn_cookies_file.configure(state=state_normal)
        self.btn_cookies_help.configure(state=state_normal)
        if lock_inputs:
            self.combo_audio_lang.configure(state="disabled")
            self.btn_audio_lang_picker.configure(state="disabled")
            self._close_audio_lang_picker()
            self.combo_sub_lang.configure(state="disabled")
            self.btn_sub_lang_picker.configure(state="disabled")
            self.chk_embed_subs.configure(state="disabled")
            self._close_sub_lang_picker()
            self.entry_playlist_items.configure(state="disabled")
            self.btn_playlist_picker.configure(state="disabled")
            self._close_playlist_picker()
        else:
            self._refresh_advanced_controls()
            self._refresh_audio_language_options()
            self._refresh_subtitle_language_options()

        self._set_progress_mode(indeterminate)

    def _set_progress_mode(self, indeterminate: bool) -> None:
        if indeterminate and not self._is_indeterminate:
            self.progress_bar.configure(mode="indeterminate")
            self.progress_bar.start(12)
            self._is_indeterminate = True
        elif not indeterminate and self._is_indeterminate:
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
            self._is_indeterminate = False

    def _validate_url(self) -> str | None:
        url = self.var_url.get().strip()
        if not url:
            self._set_status(t("status.url_missing"), is_error=True)
            self.entry_url.focus_set()
            return None
        if not (url.startswith("http://") or url.startswith("https://")):
            self._set_status(t("status.url_scheme"), is_error=True)
            self.entry_url.focus_set()
            return None
        return url

    def _selected_browser_key(self) -> str:
        return self._browser_label_to_key.get(self.var_browser_label.get(), "none")

    def _on_browser_cookie_changed(self, _event: object | None = None) -> None:
        self._update_cookies_file_controls()
        if self._selected_browser_key() == "file" and not self.var_cookies_file.get().strip():
            self._show_cookies_file_help_dialog()

    def _update_cookies_file_controls(self) -> None:
        if not hasattr(self, "btn_cookies_file"):
            return
        if self._selected_browser_key() == "file":
            cfile = self.var_cookies_file.get().strip()
            if cfile:
                name = Path(cfile).name
                display = name if len(name) <= 14 else f"{name[:11]}..."
                self.btn_cookies_file.configure(text=display)
            else:
                self.btn_cookies_file.configure(text=t("btn.browse"))
            self.btn_cookies_file.pack(side="left", padx=(4, 0))
            if hasattr(self, "btn_cookies_help"):
                self.btn_cookies_help.pack(side="left", padx=(2, 0))
        else:
            self.btn_cookies_file.pack_forget()
            if hasattr(self, "btn_cookies_help"):
                self.btn_cookies_help.pack_forget()

    def _show_cookies_file_help_dialog(self) -> None:
        win = tk.Toplevel(self.root)
        win.transient(self.root)
        win.grab_set()
        win.title(t("cookie.help_title"))
        win.configure(bg=BG_WINDOW)
        win.geometry("620x390")
        win.minsize(480, 320)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)

        card = ttk.Frame(win, style="Card.TFrame", padding=12)
        card.grid(row=0, column=0, sticky="nsew", padx=12, pady=(12, 6))
        card.columnconfigure(0, weight=1)
        card.rowconfigure(0, weight=1)

        txt = tk.Text(
            card,
            wrap="word",
            font=self.font_body,
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            relief="flat",
            padx=12,
            pady=10,
        )
        txt.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(card, orient="vertical", command=txt.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        txt.configure(yscrollcommand=scroll.set)

        txt.tag_configure("h1", font=(self.ui_font_name, 11, "bold"), foreground=ACCENT_BLUE, spacing3=6)
        txt.tag_configure("rtl", justify="right")
        rtl_tag = ("rtl",) if is_rtl() else ()

        lines = t("cookie.help_body").splitlines()
        for idx, line in enumerate(lines):
            tags = (("h1",) + rtl_tag) if idx == 0 else rtl_tag
            txt.insert("end", line + "\n", tags)
        txt.configure(state="disabled")

        btn_bar = ttk.Frame(win, style="App.TFrame", padding=(12, 4, 12, 12))
        btn_bar.grid(row=1, column=0, sticky="ew")

        def _select_file() -> None:
            win.destroy()
            self._on_browse_cookies_file()

        ttk.Button(
            btn_bar,
            text=t("dialog.close"),
            style="Secondary.TButton",
            command=win.destroy,
        ).pack(side="right")
        ttk.Button(
            btn_bar,
            text=t("cookie.help_btn_select"),
            style="Primary.TButton",
            command=_select_file,
        ).pack(side="right", padx=(0, 8))
        win.bind("<Escape>", lambda _e: win.destroy())

    def _on_browse_cookies_file(self) -> None:
        current = self.var_cookies_file.get().strip()
        initial_dir = str(Path(current).parent) if current and Path(current).parent.is_dir() else str(Path.home())
        chosen = filedialog.askopenfilename(
            parent=self.root,
            title=t("cookie.file_dialog_title"),
            initialdir=initial_dir,
            filetypes=[("Netscape Cookies (*.txt)", "*.txt"), ("All files (*.*)", "*.*")],
        )
        if chosen:
            self.var_cookies_file.set(chosen)
            self.config.cookies_file = chosen
            save_config(self.config)
            self._update_cookies_file_controls()

    def _selected_filename_template_key(self) -> str:
        return self._filename_tpl_label_to_key.get(self.var_filename_tpl_label.get(), "title")

    def _selected_rate_limit_str(self) -> str:
        raw = (self.var_rate_limit.get() or "").strip()
        if not raw or raw == t("rate.unlimited"):
            return ""
        return raw

    def _js_runtime_tuple(self) -> tuple[str, str] | None:
        if self.js_runtime:
            return (self.js_runtime[0], str(self.js_runtime[1]))
        return None

    def _sync_config_from_ui(self) -> None:
        self._on_quality_selected()
        self._on_format_selected()
        self.config.download_dir = self.var_output_dir.get().strip() or self.config.download_dir
        self.config.mode = self.var_mode.get()
        self.config.download_playlist = bool(self.var_download_playlist.get())
        dl_subs, s_langs = self._resolve_subtitle_request_fields()
        self.config.download_subs = dl_subs
        if s_langs:
            self.config.sub_langs = s_langs
        self.config.embed_subs = bool(self.var_embed_subs.get())
        self.config.embed_metadata = bool(self.var_embed_metadata.get())
        self.config.sponsorblock = bool(self.var_sponsorblock.get())
        self.config.overwrite_existing = bool(self.var_overwrite.get())
        self.config.split_chapters = bool(self.var_split_chapters.get())
        self.config.create_subfolder = bool(self.var_create_subfolder.get())
        self.config.filename_template = self._selected_filename_template_key()
        self.config.rate_limit = self._selected_rate_limit_str()
        self.config.proxy = self.var_proxy.get().strip()
        self.config.notify_on_complete = bool(self.var_notify_complete.get())
        self.config.live_from_start = bool(self.var_live_from_start.get())
        self.config.cookies_browser = self._selected_browser_key()
        self.config.cookies_file = self.var_cookies_file.get().strip()

    def _on_fetch_info(self) -> None:
        self._start_fetch_info(include_playlist=bool(self.var_download_playlist.get()), auto=False)

    def _start_fetch_info(self, include_playlist: bool = False, auto: bool = False) -> None:
        if self._is_fetching_info or (self._is_busy and self._active_task_kind == "update"):
            return
        url = self._validate_url()
        if not url:
            self._open_picker_after_fetch = False
            return

        browser = self._selected_browser_key()
        cookies_file = self.var_cookies_file.get().strip()
        proxy_val = self.var_proxy.get().strip()
        js_rt = self._js_runtime_tuple()
        self._is_fetching_info = True
        self.btn_fetch.configure(state="disabled")
        if not self._is_busy:
            self._cancel_event.clear()
            self._active_task_kind = "fetch"
            self._set_busy(True, indeterminate=True)
            self.var_metrics.set("")
        self._set_status(t("status.info_fetching"))
        prefix = "Otomatik bilgi alınıyor" if auto else "Bilgi alınıyor"
        self._append_log(f"{prefix}: {url}")

        fetch_cancel = threading.Event() if self._is_busy else self._cancel_event

        def _worker() -> None:
            try:
                info = fetch_video_info(
                    url,
                    cancel_event=fetch_cancel,
                    log_cb=lambda msg: self._event_queue.put(("log", msg)),
                    cookies_browser=browser,
                    cookies_file=cookies_file,
                    include_playlist=include_playlist,
                    proxy=proxy_val,
                    js_runtime=js_rt,
                )
                self._event_queue.put(("info_ok", info))
                if info.thumbnail_url:
                    png_bytes = fetch_thumbnail_png_bytes(
                        info.thumbnail_url,
                        ffmpeg_location=str(self.ffmpeg_path) if self.ffmpeg_path else None,
                        proxy=proxy_val,
                    )
                    if png_bytes:
                        self._event_queue.put(("thumb_ok", (info.url, png_bytes)))
            except Exception as exc:
                self._event_queue.put(("info_err", exc))

        self._fetch_thread = threading.Thread(target=_worker, daemon=True)
        self._fetch_thread.start()

    @staticmethod
    def _serialize_request_params(req: DownloadRequest) -> dict[str, Any]:
        return {
            "mode": req.mode,
            "video_quality": req.video_quality,
            "video_format": req.video_format,
            "audio_format": req.audio_format,
            "download_playlist": req.download_playlist,
            "playlist_items": req.playlist_items,
            "download_subs": req.download_subs,
            "sub_langs": req.sub_langs,
            "embed_subs": req.embed_subs,
            "time_start": req.time_start,
            "time_end": req.time_end,
            "embed_metadata": req.embed_metadata,
            "sponsorblock": req.sponsorblock,
            "cookies_browser": req.cookies_browser,
            "cookies_file": req.cookies_file,
            "audio_language": req.audio_language,
            "audio_languages": list(req.audio_languages),
            "overwrite_existing": req.overwrite_existing,
            "split_chapters": req.split_chapters,
            "create_subfolder": req.create_subfolder,
            "filename_template": req.filename_template,
            "rate_limit": req.rate_limit,
            "proxy": req.proxy,
            "live_from_start": req.live_from_start,
        }

    def _request_from_history(self, entry: HistoryEntry, output_dir: str, use_archive: bool) -> DownloadRequest:
        params = entry.request_params if isinstance(entry.request_params, dict) else {}
        mode = str(params.get("mode") or ("audio" if entry.mode == "Ses" else "video"))
        download_playlist = bool(
            params.get("download_playlist", entry.is_playlist or ("Liste" in entry.mode))
        )
        fmt_raw = entry.output_format.lower()
        video_format = str(
            params.get("video_format")
            or ("original" if fmt_raw == "orijinal" else (fmt_raw if mode == "video" and fmt_raw in ("mp4", "mkv", "webm") else self.config.video_format))
        )
        audio_format = str(
            params.get("audio_format")
            or (fmt_raw if mode == "audio" and fmt_raw in ("mp3", "m4a", "opus", "wav", "flac") else self.config.audio_format)
        )
        archive_path = (
            entry.archive_file.strip()
            if use_archive and entry.archive_file and entry.archive_file.strip()
            else compute_archive_path(output_dir, entry.url, mode, download_playlist)
        )
        return DownloadRequest(
            url=entry.url,
            output_dir=output_dir,
            mode=mode,
            video_quality=str(params.get("video_quality") or self.config.video_quality),
            video_format=video_format,
            audio_format=audio_format,
            ffmpeg_location=str(self.ffmpeg_path) if self.ffmpeg_path else None,
            download_playlist=download_playlist,
            playlist_items=str(params.get("playlist_items") or ""),
            download_subs=bool(params.get("download_subs", self.config.download_subs)),
            sub_langs=str(params.get("sub_langs") or self.config.sub_langs),
            embed_subs=bool(params.get("embed_subs", self.config.embed_subs)),
            time_start=str(params.get("time_start") or ""),
            time_end=str(params.get("time_end") or ""),
            embed_metadata=bool(params.get("embed_metadata", self.config.embed_metadata)),
            sponsorblock=bool(params.get("sponsorblock", self.config.sponsorblock)),
            cookies_browser=str(params.get("cookies_browser") or self.config.cookies_browser),
            cookies_file=str(
                params.get("cookies_file") if params.get("cookies_file") is not None else self.config.cookies_file
            ),
            download_archive=archive_path,
            audio_language=str(params.get("audio_language") or "auto"),
            audio_languages=[
                str(x) for x in (params.get("audio_languages") or []) if isinstance(x, str)
            ],
            overwrite_existing=bool(params.get("overwrite_existing", self.config.overwrite_existing)),
            split_chapters=bool(params.get("split_chapters", self.config.split_chapters)),
            create_subfolder=bool(params.get("create_subfolder", self.config.create_subfolder)),
            filename_template=str(params.get("filename_template") or self.config.filename_template),
            rate_limit=str(params.get("rate_limit") if params.get("rate_limit") is not None else self.config.rate_limit),
            proxy=str(params.get("proxy") if params.get("proxy") is not None else self.config.proxy),
            js_runtime=self._js_runtime_tuple(),
            live_from_start=bool(params.get("live_from_start", self.config.live_from_start)),
        )

    @staticmethod
    def _cleanup_archive_file(archive_file: str) -> None:
        if not archive_file:
            return
        try:
            path = Path(archive_file)
            if path.is_file():
                path.unlink()
            parent = path.parent
            if parent.name == ".ytdlp_archives" and parent.is_dir():
                try:
                    next(parent.iterdir())
                except StopIteration:
                    parent.rmdir()
        except OSError:
            pass

    def _refresh_queue_banner(self) -> None:
        count = len(self._download_queue)
        if hasattr(self, "btn_manage_queue"):
            self.btn_manage_queue.configure(text=t("btn.manage_queue", count=count))
        if count > 0:
            next_title = str(self._download_queue[0]["meta"].get("title") or "Bilinmiyor")
            if len(next_title) > 55:
                next_title = next_title[:52] + "..."
            self.var_queue_info.set(f"Kuyruk: {count} iş bekliyor · Sıradaki: {next_title}")
            self.queue_row.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        else:
            self.var_queue_info.set("")
            self.queue_row.grid_forget()

    def _on_clear_queue(self) -> None:
        if not self._download_queue:
            return
        self._download_queue.clear()
        self._refresh_queue_banner()
        self._append_log("Bekleyen indirme kuyruğu temizlendi.")
        self._set_status(t("status.queue_cleared"))

    def _enqueue_or_start_download(self, req: DownloadRequest, meta: dict[str, Any]) -> str:
        archive_key = req.download_archive or ""
        if self._active_download_meta is not None:
            if (
                self._active_download_meta.get("url") == req.url
                and self._active_download_meta.get("archive_file") == archive_key
            ):
                return "duplicate"
        for queued in self._download_queue:
            q_req: DownloadRequest = queued["req"]
            if q_req.url == req.url and (q_req.download_archive or "") == archive_key:
                return "duplicate"

        if self._is_busy:
            self._download_queue.append({"req": req, "meta": meta})
            self._refresh_queue_banner()
            self._append_log(f"Kuyruğa eklendi ({len(self._download_queue)}. sıraya): {meta.get('title') or req.url}")
            return "queued"

        self._start_download_job(req, meta)
        return "started"

    def _start_next_queued_download(self) -> bool:
        if self._is_busy or not self._download_queue:
            self._refresh_queue_banner()
            return False
        job = self._download_queue.popleft()
        self._refresh_queue_banner()
        req: DownloadRequest = job["req"]
        meta: dict[str, Any] = job["meta"]
        try:
            Path(req.output_dir).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self._set_status(f"Kuyruktaki iş başlatılamadı: {exc}", is_error=True)
            self._append_log(f"Kuyruktaki iş klasör hatası ({req.output_dir}): {exc}")
            return False
        self._start_download_job(req, meta)
        return True

    def _show_open_completed_button(self, target_path: str) -> None:
        self._last_completed_target = target_path
        if not self.btn_open_completed.winfo_manager():
            self.btn_open_completed.grid(row=0, column=2, padx=(8, 0))

    def _hide_open_completed_button(self) -> None:
        self._last_completed_target = ""
        if self.btn_open_completed.winfo_manager():
            self.btn_open_completed.grid_forget()

    def _on_open_completed_folder(self) -> None:
        target = self._last_completed_target or self.var_output_dir.get().strip()
        ok, err = open_folder(target)
        if not ok:
            self._set_status(err, is_error=True)

    def _start_download_job(self, req: DownloadRequest, meta: dict[str, Any]) -> None:
        self._active_task_kind = "download"
        self._active_download_meta = meta
        self._cancel_keep_resume = False
        self._hide_open_completed_button()
        self._cancel_event.clear()
        self.var_progress.set(0.0)
        self.var_metrics.set("")
        self._set_busy(True, indeterminate=True)
        self._set_status(t("status.downloading_prep"))
        self._append_log(f"İndirme başlatılıyor ({req.mode}, liste={req.download_playlist}): {req.url}")

        def _worker() -> None:
            try:
                subtitle_report: dict[str, Any] = {}
                filepath = download_media(
                    req,
                    progress_cb=lambda data: self._event_queue.put(("progress", data)),
                    log_cb=lambda msg: self._event_queue.put(("log", msg)),
                    cancel_event=self._cancel_event,
                    subtitle_report=subtitle_report,
                )
                self._event_queue.put(
                    (
                        "download_ok",
                        {
                            "filepath": filepath,
                            "subtitle_report": subtitle_report,
                            "req": req,
                        },
                    )
                )
            except Exception as exc:
                self._event_queue.put(("task_error", exc))

        self._worker_thread = threading.Thread(target=_worker, daemon=True)
        self._worker_thread.start()

    def _prepare_output_dir(self) -> Path | None:
        output_dir = self.var_output_dir.get().strip()
        if not output_dir:
            self._set_status(t("status.dir_missing"), is_error=True)
            return None
        out_path = Path(output_dir)
        try:
            out_path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self._set_status(f"Klasör oluşturulamadı: {exc}", is_error=True)
            return None
        return out_path

    def _build_request_and_meta(
        self,
        url: str,
        out_path: Path | None = None,
        title_override: str | None = None,
    ) -> tuple[DownloadRequest, dict[str, Any]]:
        target_dir = out_path or Path(self.var_output_dir.get().strip() or self.config.download_dir)
        mode = self.var_mode.get()
        is_subs_only = mode == "subs_only"
        is_pl = False if is_subs_only else self.config.download_playlist
        archive_file = (
            ""
            if is_subs_only
            else compute_archive_path(str(target_dir), url, mode, is_pl)
        )
        if self._selected_audio_lang_key == "multi" and self._selected_multi_audio_langs:
            selected_audio_langs = list(self._selected_multi_audio_langs)
        else:
            selected_audio_langs = [t_obj.code for t_obj in self._video_info.audio_tracks] if self._video_info else []

        sub_dl = self.config.download_subs or is_subs_only
        req = DownloadRequest(
            url=url,
            output_dir=str(target_dir),
            mode=mode,
            video_quality=self.config.video_quality,
            video_format=self.config.video_format,
            audio_format=self.config.audio_format,
            ffmpeg_location=str(self.ffmpeg_path) if self.ffmpeg_path else None,
            download_playlist=is_pl,
            playlist_items="" if title_override else self.var_playlist_items.get().strip(),
            download_subs=sub_dl,
            sub_langs=self.config.sub_langs or "tr,en",
            embed_subs=self.config.embed_subs,
            time_start="" if title_override else self.var_time_start.get().strip(),
            time_end="" if title_override else self.var_time_end.get().strip(),
            embed_metadata=self.config.embed_metadata,
            sponsorblock=self.config.sponsorblock,
            cookies_browser=self.config.cookies_browser,
            cookies_file=self.config.cookies_file,
            download_archive=archive_file,
            audio_language=self._selected_audio_lang_key,
            audio_languages=selected_audio_langs,
            overwrite_existing=self.config.overwrite_existing,
            split_chapters=self.config.split_chapters,
            create_subfolder=self.config.create_subfolder,
            filename_template=self.config.filename_template,
            rate_limit=self.config.rate_limit,
            proxy=self.config.proxy,
            js_runtime=self._js_runtime_tuple(),
            live_from_start=self.config.live_from_start,
        )

        if is_subs_only:
            fmt_display = "SRT/JPG"
            mode_label = "Altyazı"
        elif mode == "audio":
            fmt_display = self.config.audio_format.upper()
            mode_label = "Ses"
        else:
            fmt_display = (
                "Orijinal" if self.config.video_format == "original" else self.config.video_format.upper()
            )
            mode_label = "Liste (Video)" if is_pl else "Video"

        initial_title = (
            title_override
            if title_override
            else (self._video_info.title if (self._video_info and self._video_info.url == url) else url)
        )
        if is_pl and not title_override:
            if self._playlist_entries:
                if self._playlist_selected_indices is not None:
                    total_items = len(self._playlist_selected_indices)
                else:
                    total_items = len(self._playlist_entries)
            elif self._video_info and self._video_info.url == url and self._video_info.playlist_count:
                total_items = self._video_info.playlist_count
            else:
                total_items = 0
        else:
            total_items = 1

        meta: dict[str, Any] = {
            "url": url,
            "title": initial_title,
            "mode": mode_label,
            "output_format": fmt_display,
            "output_dir": str(target_dir),
            "is_playlist": is_pl,
            "archive_file": archive_file,
            "resume_archive": archive_file,
            "total_items": total_items,
            "request_params": self._serialize_request_params(req),
        }
        return req, meta

    def _on_download(self) -> None:
        if self._is_busy and self._active_task_kind not in ("download", "sub_translate"):
            return
        url = self._validate_url()
        if not url:
            return

        if (
            self.var_mode.get() != "subs_only"
            and self.var_download_playlist.get()
            and self._playlist_entries
            and self._playlist_selected_indices is not None
            and len(self._playlist_selected_indices) == 0
            and not self.var_playlist_items.get().strip()
        ):
            self._set_status(
                "Oynatma listesinden hiç video seçilmedi. Lütfen 'Videoları Seç' menüsünden seçim yapın.",
                is_error=True,
            )
            return

        out_path = self._prepare_output_dir()
        if out_path is None:
            return

        self._sync_config_from_ui()
        try:
            parse_rate_limit(self.config.rate_limit)
        except ValueError as exc:
            self._set_status(str(exc), is_error=True)
            return
        save_config(self.config)

        req, meta = self._build_request_and_meta(url, out_path=out_path)

        if not self._is_busy and not req.download_playlist and req.mode != "subs_only" and not req.overwrite_existing:
            probe_title = self._video_info.title if (self._video_info and self._video_info.url == url) else ""
            existing_files = find_existing_single_video_files(
                str(out_path), probe_title, create_subfolder=req.create_subfolder
            )
            if existing_files:
                answer = messagebox.askyesnocancel(
                    t("dialog.overwrite_title"),
                    t("dialog.overwrite_body", filename=existing_files[0].name),
                    parent=self.root,
                )
                if answer is None:
                    return
                if answer is True:
                    req.overwrite_existing = True
                    meta["request_params"] = self._serialize_request_params(req)

        outcome = self._enqueue_or_start_download(req, meta)
        if outcome == "queued":
            self._set_status(
                t("status.queued_added", pos=len(self._download_queue), title=meta["title"]),
                is_success=True,
            )
        elif outcome == "duplicate":
            self._set_status(t("status.queue_duplicate"))

    def _on_cancel(self) -> None:
        if not self._is_busy:
            return
        is_playlist_dl = self._active_task_kind == "download" and bool(
            (self._active_download_meta or {}).get("is_playlist")
        )
        if is_playlist_dl:
            answer = messagebox.askyesnocancel(
                "Oynatma Listesini Durdur",
                "İndirme durdurulacak.\n\n"
                "Daha sonra bu listeye kaldığınız yerden devam edecek misiniz?\n\n"
                "• Evet: Duraklat ve devam bilgilerini kaydet\n"
                "• Hayır: Devam kaydı tutmadan tamamen iptal et\n"
                "• Vazgeç: İndirmeye devam et",
                parent=self.root,
            )
            if answer is None:
                return
            self._cancel_keep_resume = bool(answer)
            self._cancel_event.set()
            self.btn_cancel.configure(state="disabled")
            if answer:
                self._set_status("Duraklatılıyor, kaldığı yer kaydediliyor...")
                self._append_log("Kullanıcı listeyi daha sonra devam etmek üzere duraklatıyor...")
            else:
                self._set_status("İndirme tamamen iptal ediliyor...")
                self._append_log("Kullanıcı listeyi devam kaydı olmadan iptal etti...")
            return

        if self._is_live_recording:
            self._cancel_keep_resume = False
            self._cancel_event.set()
            self.btn_cancel.configure(state="disabled")
            self._set_status(t("status.live_stopping"))
            self._append_log("Kullanıcı canlı yayını durdurup o ana kadar olan kısmı kaydetmek istedi...")
            return

        self._cancel_keep_resume = False
        self._cancel_event.set()
        self.btn_cancel.configure(state="disabled")
        self._set_status("İptal ediliyor, lütfen bekleyin...")
        self._append_log("Kullanıcı iptal istedi...")

    def _set_update_button_state(self, has_update: bool, latest_version: str = "") -> None:
        self._has_update_available = has_update
        self._latest_update_version = latest_version
        if has_update:
            label = (
                t("btn.update_available", version=latest_version)
                if latest_version
                else t("btn.update_available_short")
            )
            self.btn_update.configure(style="UpdateAlert.TButton", text=label)
        else:
            self.btn_update.configure(style="UpdateOk.TButton", text=t("btn.update"))

    def _run_update_check_sync(self) -> UpdateCheckResult:
        mode = get_install_mode()
        if mode == "frozen":
            return check_for_updates()
        if mode == "git":
            return check_git_updates()
        return check_fork_branch_updates()

    def _run_silent_update_check(self) -> None:
        def _worker() -> None:
            try:
                result = self._run_update_check_sync()
                self._event_queue.put(("silent_update_result", result))
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def _start_background_curl_cffi_check(self) -> None:
        def _worker() -> None:
            try:
                ok, state = ensure_curl_cffi_installed()
                if ok and state == "installed":
                    self._event_queue.put(
                        ("log", "Tarayıcı taklidi desteği (curl_cffi) arka planda kuruldu; sonraki indirmelerde aktif olacak.")
                    )
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    @staticmethod
    def _format_lang_display(code: str) -> str:
        clean = (code or "").strip()
        lower = clean.lower()
        base = lower.split("-", 1)[0]
        name = LANGUAGE_DISPLAY_NAMES.get(lower) or LANGUAGE_DISPLAY_NAMES.get(base)
        return f"{name} ({clean})" if name else clean

    def _start_subtitle_fallback_translation(
        self,
        filepath: str,
        req: DownloadRequest,
        missing_langs: list[str],
        source_srt: str,
        fallback_orig_lang: str,
    ) -> None:
        self._active_task_kind = "sub_translate"
        self._cancel_event.clear()
        self.var_progress.set(0.0)
        self.var_metrics.set("")
        self._set_busy(True, indeterminate=True)
        langs_txt = ", ".join(missing_langs)
        self._set_status(f"Eksik altyazılar ({langs_txt}) çevriliyor...")
        self._append_log(f"Yedek altyazı çevirisi başlatılıyor: {langs_txt}")

        def _worker() -> None:
            temp_dir_obj: tempfile.TemporaryDirectory[str] | None = None
            try:
                src_path = Path(source_srt) if source_srt else None
                if (src_path is None or not src_path.is_file()) and fallback_orig_lang:
                    temp_dir_obj = tempfile.TemporaryDirectory(prefix="ytdlp_sub_src_")
                    self._event_queue.put(
                        ("log", f"Kaynak için orijinal '{fallback_orig_lang}' altyazısı çekiliyor...")
                    )
                    src_path = download_temp_source_srt(
                        url=req.url,
                        source_lang=fallback_orig_lang,
                        temp_dir=Path(temp_dir_obj.name),
                        ffmpeg_location=req.ffmpeg_location,
                        cookies_browser=req.cookies_browser,
                        cookies_file=req.cookies_file,
                        log_cb=lambda msg: self._event_queue.put(("log", msg)),
                        proxy=req.proxy,
                        js_runtime=req.js_runtime,
                    )

                if src_path is None or not src_path.is_file():
                    raise RuntimeError("Çeviri için kullanılacak kaynak .srt altyazı dosyası alınamadı.")

                video_path = Path(filepath) if filepath else None
                base_stem = video_path.stem if (video_path and video_path.stem) else src_path.stem.rsplit(".", 1)[0]
                out_dir = video_path.parent if (video_path and video_path.parent.is_dir()) else Path(req.output_dir)

                created: list[tuple[str, Path]] = []
                for target_lang in missing_langs:
                    if self._cancel_event.is_set():
                        raise UserCancelledError("İptal edildi")
                    out_srt = out_dir / f"{base_stem}.{target_lang}.srt"
                    self._event_queue.put(
                        ("log", f"Altyazı çevriliyor ({src_path.name} → {out_srt.name})...")
                    )
                    translate_srt_file(
                        source_srt=src_path,
                        target_srt=out_srt,
                        target_lang=target_lang,
                        cancel_event=self._cancel_event,
                    )
                    created.append((target_lang, out_srt))

                did_embed = False
                if (
                    created
                    and req.embed_subs
                    and req.mode == "video"
                    and req.ffmpeg_location
                    and video_path is not None
                    and video_path.is_file()
                    and video_path.suffix.lower() in (".mkv", ".mp4", ".mov", ".m4a")
                ):
                    self._event_queue.put(
                        ("log", f"Çevrilen altyazılar videoya gömülüyor: {video_path.name}")
                    )
                    did_embed = embed_additional_subtitles_ffmpeg(
                        video_path=video_path,
                        new_subs=created,
                        ffmpeg_location=req.ffmpeg_location,
                    )

                self._event_queue.put(
                    (
                        "sub_translate_ok",
                        {
                            "langs": [lang for lang, _ in created],
                            "embedded": did_embed,
                            "filepath": filepath,
                        },
                    )
                )
            except Exception as exc:
                self._event_queue.put(("sub_translate_err", exc))
            finally:
                if temp_dir_obj is not None:
                    try:
                        temp_dir_obj.cleanup()
                    except Exception:
                        pass

        self._worker_thread = threading.Thread(target=_worker, daemon=True)
        self._worker_thread.start()

    def _on_check_updates(self) -> None:
        if self._is_busy:
            return
        self.btn_update.configure(state="disabled")
        self._set_status(t("status.checking_updates"))

        def _worker() -> None:
            result = self._run_update_check_sync()
            self._event_queue.put(("update_result", result))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_binary_update(self, download_url: str, version_info: str = "") -> None:
        self._active_task_kind = "update"
        self._set_busy(True, indeterminate=True)
        self.var_progress.set(0.0)
        self.var_metrics.set("")
        self._set_status(
            f"Yeni sürüm indiriliyor ({version_info})..." if version_info else "Yeni sürüm indiriliyor..."
        )
        self._append_log(f"Güncelleme indiriliyor: {download_url}")

        def _progress(pct: float, downloaded: int, total: int) -> None:
            self._event_queue.put(("update_progress", (pct, downloaded, total)))

        def _worker() -> None:
            res = apply_binary_update(download_url, restart=True, progress_cb=_progress)
            self._event_queue.put(("update_applied", res))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_git_update(self, version_info: str = "") -> None:
        self._active_task_kind = "update"
        self._set_busy(True, indeterminate=True)
        self.var_metrics.set("")
        self._set_status(
            f"Güncelleme indiriliyor ({version_info})..." if version_info else "Güncelleme indiriliyor..."
        )
        self._append_log("Güncelleme indiriliyor (git pull --ff-only)...")

        def _worker() -> None:
            res = apply_git_update()
            self._event_queue.put(("update_applied", res))

        threading.Thread(target=_worker, daemon=True).start()

    def _start_zip_update(self, download_url: str, new_commit: str, version_info: str = "") -> None:
        self._active_task_kind = "update"
        self._set_busy(True, indeterminate=True)
        self.var_progress.set(0.0)
        self.var_metrics.set("")
        self._set_status(
            f"Yeni sürüm indiriliyor ({version_info})..." if version_info else "Yeni sürüm indiriliyor..."
        )
        self._append_log(f"Güncelleme arşivi indiriliyor: {download_url}")

        def _progress(pct: float, downloaded: int, total: int) -> None:
            self._event_queue.put(("update_progress", (pct, downloaded, total)))

        def _worker() -> None:
            res = apply_zip_source_update(
                download_url,
                new_commit=new_commit,
                progress_cb=_progress,
            )
            self._event_queue.put(("update_applied", res))

        threading.Thread(target=_worker, daemon=True).start()

    def _show_update_dialog(self, result: UpdateCheckResult) -> None:
        if not result.has_update:
            messagebox.showinfo("Güncelleme Kontrolü", result.status_message, parent=self.root)
            return

        version_info = (
            f"{result.current_version} → {result.latest_version}"
            if (result.current_version and result.latest_version)
            else ""
        )

        if result.source_type == "git":
            answer = messagebox.askyesno(
                "Güncelleme Var",
                f"{result.status_message}\n\nProgramı şimdi otomatik olarak güncellemek ister misiniz?",
                parent=self.root,
            )
            if answer:
                self._start_git_update(version_info=version_info)
            return

        if result.source_type == "zip":
            answer = messagebox.askyesno(
                "Güncelleme Var",
                f"{result.status_message}\n\nProgramı şimdi otomatik olarak güncellemek ister misiniz?",
                parent=self.root,
            )
            if answer:
                self._start_zip_update(result.download_url, result.notes, version_info=version_info)
            return

        if is_frozen_app() and result.download_url:
            answer = messagebox.askyesno(
                "Güncelleme Var",
                f"{result.status_message}\n\nProgramı şimdi otomatik olarak güncellemek ister misiniz?",
                parent=self.root,
            )
            if answer:
                self._start_binary_update(result.download_url, version_info=version_info)
            return

        target = result.download_url or result.release_url
        answer = messagebox.askyesno(
            "Güncelleme Var",
            f"{result.status_message}\n\nİndirme sayfasını tarayıcıda açmak ister misiniz?",
            parent=self.root,
        )
        if answer and target:
            webbrowser.open(target)

    def _record_download_history(
        self,
        status: str,
        filepath: str = "",
        keep_archive: bool = False,
    ) -> None:
        if not self._active_download_meta:
            return
        meta = self._active_download_meta
        self._active_download_meta = None

        title = str(meta.get("title") or meta.get("url") or "Başlıksız Medya")
        if filepath and title == meta.get("url"):
            title = Path(filepath).stem

        archive_file = str(meta.get("archive_file") or "")
        resume_archive = str(meta.get("resume_archive") or archive_file)
        is_playlist = bool(meta.get("is_playlist", False))
        archive_count = count_archive_entries(archive_file)
        total_items = int(meta.get("total_items") or (0 if is_playlist else 1))

        if status == "Tamamlandı":
            if is_playlist:
                completed_items = max(archive_count, total_items) if total_items > 0 else archive_count
                total_items = max(total_items, completed_items)
            else:
                completed_items = 1
                total_items = 1
        else:
            completed_items = archive_count if is_playlist else 0
            if is_playlist and completed_items > total_items:
                total_items = completed_items

        if not keep_archive and archive_file:
            self._cleanup_archive_file(archive_file)
        saved_archive = archive_file if keep_archive else ""

        entry = HistoryEntry(
            timestamp=HistoryEntry.now_timestamp(),
            title=title,
            url=str(meta["url"]),
            mode=str(meta["mode"]),
            output_format=str(meta["output_format"]),
            output_dir=str(meta["output_dir"]),
            status=status,
            filepath=filepath,
            is_playlist=is_playlist,
            archive_file=saved_archive,
            completed_items=completed_items,
            total_items=total_items,
            request_params=dict(meta.get("request_params") or {}),
        )
        if resume_archive:
            self._history_entries = upsert_history_entry(entry, replace_archive=resume_archive)
        else:
            self._history_entries = add_history_entry(entry)
        self._refresh_history_tree()

    def _refresh_history_tree(self) -> None:
        for iid in self.tree_history.get_children():
            self.tree_history.delete(iid)
        for idx, entry in enumerate(self._history_entries):
            if entry.status == "Tamamlandı":
                tag = "done"
            elif entry.status == "Duraklatıldı":
                tag = "paused"
            elif entry.status == "İptal":
                tag = "cancelled"
            else:
                tag = "error"
            self.tree_history.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    entry.timestamp,
                    entry.title,
                    f"{entry.mode} ({entry.output_format})",
                    entry.format_progress(),
                    entry.status,
                ),
                tags=(tag,),
            )

    def _selected_history_index(self) -> int | None:
        sel = self.tree_history.selection()
        if not sel:
            return None
        try:
            idx = int(sel[0])
        except ValueError:
            return None
        if 0 <= idx < len(self._history_entries):
            return idx
        return None

    def _on_history_activate(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            return
        if self._history_entries[idx].is_unfinished():
            self._on_history_resume_or_queue()
        else:
            self._on_history_load_url()

    def _on_history_resume_or_queue(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            self._set_status("Lütfen geçmiş listesinden bir kayıt seçin.", is_error=True)
            return
        entry = self._history_entries[idx]
        if not entry.url:
            return

        is_unfinished = entry.is_unfinished()
        if not is_unfinished:
            prompt_text = (
                "Bu indirme devam kaydı tutulmadan iptal edilmiş.\n"
                "Yeniden başlatmak / kuyruğa eklemek ister misiniz?"
                if entry.status == "İptal"
                else "Bu indirme daha önce tamamlanmış görünüyor.\n"
                "Yine de kuyruğa ekleyip tekrar indirmek ister misiniz?"
            )
            confirm = messagebox.askyesno(
                "Tekrar İndir",
                prompt_text,
                parent=self.root,
            )
            if not confirm:
                return

        output_dir = entry.output_dir or self.config.download_dir
        try:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
        except OSError:
            output_dir = self.config.download_dir
            Path(output_dir).mkdir(parents=True, exist_ok=True)

        req = self._request_from_history(entry, output_dir, use_archive=is_unfinished)
        if not is_unfinished and req.download_archive:
            self._cleanup_archive_file(req.download_archive)

        meta: dict[str, Any] = {
            "url": entry.url,
            "title": entry.title or entry.url,
            "mode": entry.mode,
            "output_format": entry.output_format,
            "output_dir": output_dir,
            "is_playlist": req.download_playlist,
            "archive_file": req.download_archive or "",
            "resume_archive": entry.archive_file if is_unfinished else (req.download_archive or ""),
            "total_items": entry.total_items if entry.total_items > 0 else (0 if req.download_playlist else 1),
            "request_params": self._serialize_request_params(req),
        }

        outcome = self._enqueue_or_start_download(req, meta)
        self._select_tab("download")
        if outcome == "duplicate":
            self._set_status("Bu iş zaten indiriliyor veya kuyrukta bekliyor.")
        elif outcome == "queued":
            self._set_status(
                f"Kuyruğa eklendi ({len(self._download_queue)} bekleyen): {entry.title}",
                is_success=True,
            )
        else:
            status_msg = (
                f"Yarım kalan iş kaldığı yerden devam ediyor: {entry.title}"
                if is_unfinished
                else f"İndirme yeniden başlatıldı: {entry.title}"
            )
            self._set_status(status_msg)

    def _on_history_load_url(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            return
        entry = self._history_entries[idx]
        self.var_url.set(entry.url)
        if entry.output_dir:
            self.var_output_dir.set(entry.output_dir)
        self._reset_loaded_media_state()
        if entry.is_playlist or "Liste" in entry.mode:
            self.var_download_playlist.set(True)
            params = entry.request_params if isinstance(entry.request_params, dict) else {}
            if params.get("playlist_items"):
                self.var_playlist_items.set(str(params["playlist_items"]))
            self._refresh_advanced_controls()
        self._select_tab("download")
        self._set_status("Geçmişten bağlantı yüklendi, bilgiler alınıyor...")
        self._schedule_auto_fetch(delay_ms=100)

    def _on_history_open_dir(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            return
        entry = self._history_entries[idx]
        target = entry.filepath if entry.filepath and Path(entry.filepath).exists() else entry.output_dir
        ok, err = open_folder(target)
        if not ok:
            messagebox.showwarning("Klasör Açılamadı", err, parent=self.root)

    def _on_history_delete(self) -> None:
        idx = self._selected_history_index()
        if idx is None:
            return
        self._history_entries = delete_history_entry(idx)
        self._refresh_history_tree()

    def _on_history_clear(self) -> None:
        if not self._history_entries:
            return
        if messagebox.askyesno("Geçmişi Temizle", "Tüm indirme geçmişini silmek istiyor musunuz?", parent=self.root):
            self._history_entries = clear_history()
            self._refresh_history_tree()

    def _trigger_completion_notification(self, title: str) -> None:
        if not self.config.notify_on_complete:
            return
        try:
            self.root.bell()
        except Exception:
            pass
        clean_title = (title or "Medya").strip()
        note_title = t("notify.complete_title")
        note_body = t("notify.complete_body", title=clean_title[:90])

        def _notify_worker() -> None:
            try:
                if sys.platform == "linux" and shutil.which("notify-send"):
                    subprocess.run(
                        ["notify-send", "-a", BRAND_NAME, note_title, note_body],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=4,
                    )
                elif sys.platform == "darwin" and shutil.which("osascript"):
                    safe_b = note_body.replace('"', "'")
                    safe_t = note_title.replace('"', "'")
                    subprocess.run(
                        ["osascript", "-e", f'display notification "{safe_b}" with title "{safe_t}"'],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=4,
                    )
                elif sys.platform == "win32":
                    import winsound  # type: ignore[import-not-found]
                    winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass

        threading.Thread(target=_notify_worker, daemon=True).start()

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self._event_queue.get_nowait()
                self._handle_event(kind, payload)
        except queue.Empty:
            pass
        self.root.after(80, self._poll_queue)

    def _handle_event(self, kind: str, payload: Any) -> None:
        if kind == "log":
            self._append_log(str(payload))
        elif kind == "info_ok":
            info: VideoInfo = payload
            self._is_fetching_info = False
            self.btn_fetch.configure(state="normal")
            if self._active_task_kind == "fetch":
                self._active_task_kind = None
                self._set_busy(False, indeterminate=False)
                self.var_progress.set(0.0)
            self._video_info = info
            self._last_fetched_url = info.url
            self._current_thumb_url = info.thumbnail_url
            self.lbl_preview_title.configure(style="PreviewTitle.TLabel")
            self.var_preview_title.set(info.title)
            if info.is_playlist:
                extra = t("preview.playlist_extra", count=info.playlist_count or "?")
                if not self.config.show_advanced:
                    self.config.show_advanced = True
                    self._apply_advanced_visibility(True)
                self._playlist_entries = list(info.playlist_entries)
                if self._playlist_entries:
                    valid_indices = {item.index for item in self._playlist_entries}
                    max_idx = max(valid_indices)
                    self._playlist_selected_indices = (
                        parse_playlist_range(self.var_playlist_items.get(), max_idx) & valid_indices
                    )
                    if not self.var_download_playlist.get():
                        self.var_download_playlist.set(True)
                else:
                    self._playlist_selected_indices = None
                self._refresh_advanced_controls()
            else:
                extra = ""
                self._playlist_entries = []
                self._playlist_selected_indices = None
                self._update_playlist_picker_button_label()
            if info.is_live:
                extra += t("preview.live_badge")
            self.var_preview_meta.set(
                t("preview.meta", uploader=info.uploader, duration=info.duration_str, extra=extra)
            )
            self.var_preview_formats.set(info.formats_summary)
            self._refresh_quality_and_format_options()
            self._refresh_audio_language_options()
            if not info.is_playlist:
                self._selected_sub_lang_key = "none"
                self._selected_multi_sub_langs = []
                self._close_sub_lang_picker()
            self._refresh_subtitle_language_options()
            if not self._is_busy:
                self._set_download_button_state("ready")
            self._set_status(t("status.info_ready"), is_success=True)
            self._append_log(f"Bilgi alındı: {info.title} ({info.duration_str}) | {info.formats_summary}")

            if self._open_picker_after_fetch:
                self._open_picker_after_fetch = False
                if info.is_playlist and self._playlist_entries:
                    self._show_playlist_picker_popup()
                else:
                    self._set_status("Bu bağlantıda seçilebilir oynatma listesi bulunamadı.")

            if self._download_queue and not self._is_busy:
                self._start_next_queued_download()
        elif kind == "info_err":
            self._is_fetching_info = False
            self.btn_fetch.configure(state="normal")
            self._open_picker_after_fetch = False
            if self._active_task_kind == "fetch":
                self._active_task_kind = None
                self._set_download_button_state("ready")
                self._set_busy(False, indeterminate=False)
                self.var_progress.set(0.0)
                self.var_metrics.set("")
            is_cancel = isinstance(payload, UserCancelledError) or self._cancel_event.is_set()
            if is_cancel:
                self._set_status("İşlem iptal edildi.")
            else:
                self._last_fetched_url = ""
                friendly = translate_error(payload)
                self._set_status(friendly, is_error=True)
                self._append_log(f"HATA DETAYI (Bilgi): {payload}")
        elif kind == "thumb_ok":
            thumb_for_url, png_bytes = payload
            if self._video_info and self._video_info.url == thumb_for_url:
                try:
                    photo = tk.PhotoImage(data=png_bytes, format="png")
                    self._thumb_photo = photo
                    self.lbl_thumb_preview.configure(image=photo)
                    self.lbl_thumb_preview.grid(row=0, column=0, rowspan=3, sticky="nw", padx=(0, 12))
                except tk.TclError:
                    pass
        elif kind == "deno_install_done":
            ok, bin_path, err = payload
            if ok and bin_path:
                self.js_runtime = ("deno", Path(bin_path))
                self._refresh_js_badge()
                msg = t("status.deno_installed", path=bin_path)
                self._set_status(msg, is_success=True)
                self._append_log(msg)
            else:
                msg = t("status.deno_failed", error=err)
                self._set_status(msg, is_error=True)
                self._append_log(msg)
        elif kind == "progress":
            self._handle_progress(payload)
        elif kind == "download_ok":
            self._active_task_kind = None
            job_output_dir = str((self._active_download_meta or {}).get("output_dir") or self.var_output_dir.get().strip())
            done_title = str((self._active_download_meta or {}).get("title") or "")
            self._set_busy(False, indeterminate=False)
            self.var_progress.set(100.0)
            self.var_metrics.set("%100")
            if isinstance(payload, dict):
                filepath = str(payload.get("filepath") or "")
                sub_report = payload.get("subtitle_report") if isinstance(payload.get("subtitle_report"), dict) else {}
                done_req = payload.get("req") if isinstance(payload.get("req"), DownloadRequest) else None
            else:
                filepath = str(payload or "")
                sub_report = {}
                done_req = None
            filename = Path(filepath).name if filepath else ""
            if bool(sub_report.get("live_stopped_saved")) and filename:
                msg = t("status.live_saved", filename=filename)
            else:
                msg = (
                    t("status.download_done", filename=filename)
                    if filename
                    else t("status.download_done_generic")
                )
            self._set_status(msg, is_success=True)
            self._append_log(msg)
            self._record_download_history("Tamamlandı", filepath=filepath, keep_archive=False)
            completed_target = filepath if (filepath and Path(filepath).exists()) else job_output_dir
            if completed_target:
                self._show_open_completed_button(completed_target)
            if not self._download_queue:
                self._trigger_completion_notification(filename or done_title)

            missing_langs = [str(x) for x in (sub_report.get("missing_langs") or []) if x]
            source_srt = str(sub_report.get("source_srt") or "")
            fallback_orig = str(sub_report.get("fallback_orig_lang") or "")
            started_fallback = False
            if (
                done_req is not None
                and not done_req.download_playlist
                and missing_langs
                and (source_srt or fallback_orig)
            ):
                missing_lines = "\n".join(f"• {self._format_lang_display(c)}" for c in missing_langs)
                src_desc = (
                    Path(source_srt).name
                    if source_srt
                    else f"videonun orijinal '{fallback_orig}' altyazısı"
                )
                video_ext = Path(filepath).suffix.lower() if filepath else ""
                can_embed_after = bool(
                    done_req.embed_subs
                    and done_req.mode == "video"
                    and self.ffmpeg_path
                    and filepath
                    and Path(filepath).is_file()
                    and video_ext in (".mkv", ".mp4", ".mov", ".m4a")
                )
                embed_note = (
                    t("dialog.sub_fallback_embed")
                    if can_embed_after
                    else ""
                )
                confirm_tr = messagebox.askyesno(
                    t("dialog.sub_fallback_title"),
                    t(
                        "dialog.sub_fallback_body",
                        langs=missing_lines,
                        source=src_desc,
                        embed_note=embed_note,
                    ),
                    parent=self.root,
                )
                if confirm_tr:
                    started_fallback = True
                    self._start_subtitle_fallback_translation(
                        filepath=filepath,
                        req=done_req,
                        missing_langs=missing_langs,
                        source_srt=source_srt,
                        fallback_orig_lang=fallback_orig,
                    )

            if not started_fallback:
                if self._download_queue:
                    self._start_next_queued_download()
                else:
                    self._set_download_button_state("done")
        elif kind == "sub_translate_ok":
            self._active_task_kind = None
            self._set_busy(False, indeterminate=False)
            self.var_progress.set(100.0)
            self.var_metrics.set("%100")
            tr_langs = ", ".join(payload.get("langs") or [])
            did_embed = bool(payload.get("embedded"))
            embed_txt = " ve videoya gömüldü" if did_embed else ""
            tr_msg = f"Altyazılar otomatik çevrildi ({tr_langs}){embed_txt}."
            self._set_status(tr_msg, is_success=True)
            self._append_log(tr_msg)
            if self._download_queue:
                self._start_next_queued_download()
            else:
                self._set_download_button_state("done")
        elif kind == "sub_translate_err":
            self._active_task_kind = None
            self._set_busy(False, indeterminate=False)
            self.var_progress.set(100.0)
            self.var_metrics.set("%100")
            err_exc = payload
            if isinstance(err_exc, UserCancelledError) or self._cancel_event.is_set():
                err_msg = "Otomatik altyazı çevirisi iptal edildi."
            else:
                err_msg = f"Otomatik altyazı çevirisi başarısız oldu: {err_exc}"
            self._set_status(err_msg, is_error=True)
            self._append_log(err_msg)
            if self._download_queue:
                self._start_next_queued_download()
            else:
                self._set_download_button_state("done")
        elif kind == "task_error":
            was_download = self._active_task_kind == "download"
            self._active_task_kind = None
            self._set_download_button_state("ready")
            self._set_busy(False, indeterminate=False)
            self.var_progress.set(0.0)
            self.var_metrics.set("")
            is_cancel = isinstance(payload, UserCancelledError) or self._cancel_event.is_set()
            if not was_download:
                self._last_fetched_url = ""
                self._open_picker_after_fetch = False
            if is_cancel:
                is_playlist_dl = bool((self._active_download_meta or {}).get("is_playlist", False))
                if was_download and is_playlist_dl and self._cancel_keep_resume:
                    self._set_status("Liste duraklatıldı. Geçmişten kaldığınız yerden devam edebilirsiniz.")
                    self._append_log("Liste duraklatıldı ve devam arşivi kaydedildi.")
                    self._record_download_history("Duraklatıldı", keep_archive=True)
                else:
                    self._set_status("İşlem iptal edildi.")
                    self._append_log("İşlem iptal edildi.")
                    if was_download:
                        self._record_download_history("İptal", keep_archive=False)
            else:
                friendly = translate_error(payload)
                self._set_status(friendly, is_error=True)
                self._append_log(f"HATA DETAYI: {payload}")
                if was_download:
                    self._record_download_history("Hata", keep_archive=True)
            if self._download_queue:
                if was_download and is_cancel:
                    proceed = messagebox.askyesno(
                        "Kuyrukta İş Var",
                        f"Kuyrukta {len(self._download_queue)} iş bekliyor.\n"
                        "Sıradaki indirmenin başlatılmasını ister misiniz?",
                        parent=self.root,
                    )
                    if proceed:
                        self._start_next_queued_download()
                    else:
                        self._on_clear_queue()
                else:
                    self._start_next_queued_download()
        elif kind == "silent_update_result":
            s_res: UpdateCheckResult = payload
            self._set_update_button_state(s_res.has_update, s_res.latest_version)
            if s_res.has_update:
                self._append_log(s_res.status_message)
        elif kind == "update_result":
            self.btn_update.configure(state="normal")
            res: UpdateCheckResult = payload
            self._set_update_button_state(res.has_update, res.latest_version)
            self._set_status(res.status_message, is_success=not res.has_update)
            self._append_log(res.status_message)
            self._show_update_dialog(res)
        elif kind == "update_progress":
            pct, downloaded, total = payload
            if total > 0:
                self._set_progress_mode(False)
                self.var_progress.set(pct)
                self.var_metrics.set(f"%{pct:.1f}")
            else:
                self._set_progress_mode(True)
                self.var_metrics.set(f"{downloaded // 1024} KB")
        elif kind == "update_applied":
            self._active_task_kind = None
            self._set_download_button_state("ready")
            self._set_busy(False, indeterminate=False)
            apply_res: UpdateApplyResult = payload
            self._append_log(apply_res.message)
            if not apply_res.success:
                self.var_progress.set(0.0)
                self._set_status(apply_res.message, is_error=True)
                messagebox.showerror("Güncelleme Başarısız", apply_res.message, parent=self.root)
                return

            self.var_progress.set(100.0)
            self._set_status(apply_res.message, is_success=True)
            if is_frozen_app():
                messagebox.showinfo("Güncelleme Hazır", apply_res.message, parent=self.root)
                self._save_state_before_exit()
                self.root.destroy()
            elif apply_res.needs_restart:
                restart_now = messagebox.askyesno(
                    "Güncelleme Tamamlandı",
                    f"{apply_res.message}\n\nUygulamayı şimdi yeniden başlatmak ister misiniz?",
                    parent=self.root,
                )
                if restart_now:
                    self._save_state_before_exit()
                    self.root.destroy()
                    if sys.platform == "win32":
                        subprocess.Popen(
                            [sys.executable, "-m", "gui"],
                            cwd=str(get_repo_root()),
                            close_fds=True,
                        )
                    else:
                        os.execv(sys.executable, [sys.executable, "-m", "gui"])

    def _handle_progress(self, data: dict[str, Any]) -> None:
        pl_index = data.get("playlist_index")
        pl_count = data.get("playlist_count")
        if self._active_download_meta is not None:
            if data.get("title"):
                self._active_download_meta["title"] = str(data["title"])
            if isinstance(pl_count, int) and pl_count > 0:
                prev_total = int(self._active_download_meta.get("total_items") or 0)
                if prev_total <= 0 or pl_count > prev_total:
                    self._active_download_meta["total_items"] = pl_count
        pl_prefix = (
            f"Liste {pl_index}/{pl_count} · "
            if pl_index and pl_count
            else (f"Liste #{pl_index} · " if pl_index else "")
        )

        phase = data.get("phase")
        percent = max(0.0, min(99.5, float(data.get("percent") or 0.0)))
        stage_label = str(data.get("stage_label") or "")

        if phase == "live":
            self._is_live_recording = True
            self.btn_cancel.configure(text=t("btn.stop_save_live"))
            self._set_download_button_state("downloading")
            self._set_progress_mode(True)
            elapsed_str = str(data.get("elapsed_str") or "00:00")
            dl_str = str(data.get("downloaded_str") or "")
            self._set_status(f"{pl_prefix}{t('status.live_recording')}")
            self.var_metrics.set(f"🔴 {elapsed_str} · {dl_str}" if dl_str else f"🔴 {elapsed_str}")
        elif phase == "live_stopping":
            self._set_progress_mode(True)
            self.btn_cancel.configure(state="disabled")
            self._set_status(f"{pl_prefix}{t('status.live_stopping')}")
        elif phase == "subtitles":
            self._set_download_button_state("downloading")
            self._set_progress_mode(False)
            self.var_progress.set(percent)
            self._set_status(f"{pl_prefix}{stage_label or 'Altyazı indiriliyor...'}")
            self.var_metrics.set(f"%{percent:.1f}")
        elif phase == "downloading":
            self._set_download_button_state("downloading")
            has_total = bool(data.get("has_total", True))
            self._set_progress_mode(not has_total)
            if has_total:
                self.var_progress.set(percent)
            dl_str = str(data.get("downloaded_str") or "")
            tot_str = str(data.get("total_str") or "")
            speed_str = str(data.get("speed_str") or "")
            eta_str = str(data.get("eta_str") or "")
            metric_parts = [f"%{percent:.1f}"]
            if dl_str and tot_str:
                metric_parts.append(f"{dl_str} / {tot_str}")
            elif dl_str:
                metric_parts.append(dl_str)
            if speed_str and speed_str != "-":
                metric_parts.append(speed_str)
            if eta_str and eta_str != "-":
                metric_parts.append(f"Kalan: {eta_str}")
            self._set_status(f"{pl_prefix}{stage_label or 'İndiriliyor...'}")
            self.var_metrics.set(" · ".join(metric_parts))
        elif phase == "postprocessing":
            self._set_download_button_state("merging")
            self._set_progress_mode(False)
            self.var_progress.set(percent)
            self._set_status(f"{pl_prefix}{stage_label or 'FFmpeg ile işleniyor / birleştiriliyor...'}")
            self.var_metrics.set(f"%{percent:.1f} · FFmpeg")
        elif phase == "postprocessed":
            self._set_progress_mode(False)
            self.var_progress.set(percent)
            self.var_metrics.set(f"%{percent:.1f}")

    def _save_state_before_exit(self) -> None:
        self._sync_config_from_ui()
        self.config.window_geometry = self.root.geometry()
        save_config(self.config)

    def _on_close(self) -> None:
        if self._is_busy:
            confirm = messagebox.askyesno(
                t("dialog.exit_title"),
                t("dialog.exit_body"),
                parent=self.root,
            )
            if not confirm:
                return
            self._cancel_event.set()

        self._save_state_before_exit()
        self.root.destroy()


def main() -> None:
    """GUI uygulamasını başlatır."""
    _enable_windows_hidpi()
    root = tk.Tk()
    YtDlpGuiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
