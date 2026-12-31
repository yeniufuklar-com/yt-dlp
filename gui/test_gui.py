"""gui paketi için birim testleri."""

from __future__ import annotations

import base64
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from gui import APP_NAME, APP_VERSION, BRAND_NAME, BRAND_RED  # noqa: E402
from gui.i18n import (  # noqa: E402
    SUPPORTED_LANGUAGES,
    get_doc_path,
    get_language,
    is_rtl,
    load_locale,
    set_language,
    t,
)
from gui.backend import (  # noqa: E402
    DownloadRequest,
    _DownloadProgressTracker,
    _GuiYoutubeDL,
    build_quality_label,
    build_ydl_options,
    compute_archive_path,
    count_archive_entries,
    fetch_video_info,
    find_existing_single_video_files,
    format_bytes,
    format_duration,
    format_playlist_range,
    parse_playlist_range,
    parse_rate_limit,
    parse_timestamp,
    strip_ansi,
    translate_error,
)
from gui.config import AppConfig, find_ffmpeg, load_config, save_config  # noqa: E402
from gui.js_runtime import find_js_runtime  # noqa: E402
from gui.history import (  # noqa: E402
    HistoryEntry,
    add_history_entry,
    clear_history,
    delete_history_entry,
    load_history,
    upsert_history_entry,
)
from gui.package_zip import create_zip_package  # noqa: E402
from gui.subtitle_translate import (  # noqa: E402
    count_subtitle_streams,
    embed_additional_subtitles_ffmpeg,
    format_srt,
    normalize_google_translate_lang,
    parse_srt,
    pick_best_source_srt,
    pick_fallback_orig_lang,
    translate_srt_file,
    translate_texts_google,
)
from gui.update import parse_args as parse_update_args  # noqa: E402
from gui.versioning import bump_minor_version, bump_patch_version, read_version  # noqa: E402
from gui.win_shortcut import (  # noqa: E402
    build_shortcut_powershell,
    build_shortcut_vbs,
    encode_powershell_command,
    sanitize_cli_path,
    write_batch_launchers,
    write_vbs_launcher,
)
from gui.updater import (  # noqa: E402
    _create_windows_swap_script,
    apply_binary_update,
    apply_git_update,
    apply_zip_source_update,
    check_for_updates,
    check_fork_branch_updates,
    check_git_updates,
    download_release_binary,
    ensure_curl_cffi_installed,
    load_build_meta,
    parse_version_tuple,
    save_build_meta,
    select_platform_asset,
)


class ConfigTests(unittest.TestCase):
    def test_save_and_load_config_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            original = AppConfig(
                download_dir=tmp,
                mode="audio",
                video_quality="720",
                video_format="mkv",
                audio_format="flac",
                show_log=True,
                window_geometry="700x650+10+20",
            )
            self.assertTrue(save_config(original, cfg_path))
            loaded = load_config(cfg_path)
            self.assertEqual(loaded, original)

    def test_load_corrupt_json_falls_back_to_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg_path.write_text("{bozuk json", encoding="utf-8")
            loaded = load_config(cfg_path)
            self.assertEqual(loaded.mode, "video")
            self.assertEqual(loaded.video_quality, "best")
            self.assertEqual(loaded.audio_format, "mp3")

    def test_find_ffmpeg_prefers_app_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            exe_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
            fake_ffmpeg = app_dir / exe_name
            fake_ffmpeg.write_bytes(b"fake")
            with mock.patch("gui.config.get_app_dir", return_value=app_dir):
                found = find_ffmpeg()
                self.assertEqual(found, fake_ffmpeg)


class BackendTests(unittest.TestCase):
    def test_strip_ansi_and_formatters(self) -> None:
        self.assertEqual(strip_ansi("\x1b[0;32mHazır\x1b[0m"), "Hazır")
        self.assertEqual(format_duration(None), "Bilinmiyor")
        self.assertEqual(format_duration(65), "1:05")
        self.assertEqual(format_duration(3661), "1:01:01")
        self.assertEqual(format_bytes(512), "512 B")
        self.assertEqual(format_bytes(1536), "1.5 KB")

    def test_build_ydl_options_video_with_and_without_ffmpeg(self) -> None:
        req_ff = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_quality="1080",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_ff = build_ydl_options(req_ff)
        self.assertEqual(opts_ff["merge_output_format"], "mp4")
        self.assertIn("height<=1080", opts_ff["format"])
        self.assertEqual(opts_ff["ffmpeg_location"], "/usr/bin/ffmpeg")

        req_no_ff = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_quality="best",
            ffmpeg_location=None,
        )
        opts_no_ff = build_ydl_options(req_no_ff)
        self.assertNotIn("merge_output_format", opts_no_ff)
        self.assertEqual(opts_no_ff["format"], "b[ext=mp4]/b")

    def test_mp4_prefers_h264_and_aac_over_av1_and_opus(self) -> None:
        from yt_dlp import YoutubeDL

        req = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_quality="best",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts = build_ydl_options(req)
        self.assertEqual(opts["format_sort"][0], "vcodec:h264")
        self.assertIn("acodec:aac", opts["format_sort"])

        formats = [
            {"format_id": "251", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 160, "url": "http://x/251"},
            {"format_id": "140", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "url": "http://x/140"},
            {"format_id": "137", "ext": "mp4", "vcodec": "avc1.640028", "acodec": "none", "height": 1080, "fps": 30, "url": "http://x/137"},
            {"format_id": "248", "ext": "webm", "vcodec": "vp9", "acodec": "none", "height": 1080, "fps": 30, "url": "http://x/248"},
            {"format_id": "399", "ext": "mp4", "vcodec": "av01.0.08M.08", "acodec": "none", "height": 1080, "fps": 30, "url": "http://x/399"},
            {"format_id": "401", "ext": "mp4", "vcodec": "av01.0.12M.08", "acodec": "none", "height": 2160, "fps": 30, "url": "http://x/401"},
        ]
        ydl = YoutubeDL(opts)
        info = {"id": "test", "title": "t", "formats": [dict(f) for f in formats]}
        ydl.sort_formats(info)
        selected = list(ydl.build_format_selector(opts["format"])({"formats": info["formats"]}))
        chosen = selected[0]["requested_formats"]
        self.assertEqual([f["format_id"] for f in chosen], ["137", "140"])

    def test_build_ydl_options_audio_modes(self) -> None:
        req_mp3 = DownloadRequest(
            url="https://example.com/a",
            output_dir="/tmp",
            mode="audio",
            audio_format="mp3",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts = build_ydl_options(req_mp3)
        self.assertEqual(opts["format"], "bestaudio/best")
        self.assertEqual(opts["postprocessors"][0]["preferredcodec"], "mp3")

        req_mp3_no_ff = DownloadRequest(
            url="https://example.com/a",
            output_dir="/tmp",
            mode="audio",
            audio_format="mp3",
            ffmpeg_location=None,
        )
        with self.assertRaises(RuntimeError):
            build_ydl_options(req_mp3_no_ff)

    def test_translate_error(self) -> None:
        msg = translate_error(Exception("ERROR: Unsupported URL: https://x.invalid"))
        self.assertIn("desteklenmiyor", msg.lower())

    def test_build_ydl_options_video_formats_and_audio_lossless(self) -> None:
        for fmt in ("mp4", "mkv", "webm"):
            req = DownloadRequest(
                url="https://example.com/v",
                output_dir="/tmp",
                mode="video",
                video_quality="720",
                video_format=fmt,
                ffmpeg_location="/usr/bin/ffmpeg",
            )
            opts = build_ydl_options(req)
            self.assertEqual(opts["merge_output_format"], fmt)
            self.assertEqual(opts["postprocessors"][0]["key"], "FFmpegVideoRemuxer")
            self.assertEqual(opts["postprocessors"][0]["preferedformat"], fmt)

        req_orig = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_quality="best",
            video_format="original",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_orig = build_ydl_options(req_orig)
        self.assertNotIn("merge_output_format", opts_orig)
        self.assertNotIn(
            "FFmpegVideoRemuxer",
            [pp["key"] for pp in opts_orig.get("postprocessors", [])],
        )

        for afmt in ("wav", "flac"):
            req_a = DownloadRequest(
                url="https://example.com/a",
                output_dir="/tmp",
                mode="audio",
                audio_format=afmt,
                ffmpeg_location="/usr/bin/ffmpeg",
            )
            opts_a = build_ydl_options(req_a)
            self.assertEqual(opts_a["postprocessors"][0]["preferredcodec"], afmt)

            req_a_no_ff = DownloadRequest(
                url="https://example.com/a",
                output_dir="/tmp",
                mode="audio",
                audio_format=afmt,
                ffmpeg_location=None,
            )
            with self.assertRaises(RuntimeError):
                build_ydl_options(req_a_no_ff)

    def test_build_quality_label_and_fetch_video_info(self) -> None:
        lbl = build_quality_label(1080, 60, 10 * 1024 * 1024)
        self.assertIn("1080p (Full HD)", lbl)
        self.assertIn("60fps", lbl)
        self.assertIn("~10.0 MB", lbl)

        fake_info = {
            "title": "Örnek Video",
            "uploader": "Örnek Kanal",
            "duration": 120,
            "formats": [
                {"ext": "m4a", "acodec": "mp4a.40.2", "vcodec": "none", "filesize": 2 * 1024 * 1024},
                {"ext": "mp4", "height": 1080, "fps": 60, "vcodec": "avc1", "acodec": "none", "filesize": 20 * 1024 * 1024},
                {"ext": "webm", "height": 720, "fps": 30, "vcodec": "vp9", "acodec": "none", "tbr": 1000},
            ],
        }

        class _FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return fake_info

        with mock.patch("gui.backend.YoutubeDL", _FakeYDL):
            info = fetch_video_info("https://example.com/v", threading.Event())

        self.assertEqual(info.heights, [1080, 720])
        self.assertEqual(len(info.quality_options), 2)
        self.assertEqual(info.quality_options[0].fps, 60)
        self.assertEqual(info.quality_options[0].estimated_bytes, 22 * 1024 * 1024)
        self.assertIn("1080p", info.quality_options[0].label)
        self.assertIn("60fps", info.quality_options[0].label)
        self.assertIn("Mevcut kaliteler: 1080p, 720p", info.formats_summary)
        self.assertIn("mp4", info.formats_summary)
        self.assertIn("webm", info.formats_summary)

    def test_parse_timestamp(self) -> None:
        self.assertIsNone(parse_timestamp(""))
        self.assertEqual(parse_timestamp("90"), 90.0)
        self.assertEqual(parse_timestamp("1:30"), 90.0)
        self.assertEqual(parse_timestamp("01:02:03"), 3723.0)
        with self.assertRaises(ValueError):
            parse_timestamp("abc")
        with self.assertRaises(ValueError):
            parse_timestamp("-5")

    def test_build_ydl_options_playlist_and_extra_features(self) -> None:
        req = DownloadRequest(
            url="https://example.com/playlist?list=PL123",
            output_dir="/tmp/dl",
            mode="video",
            video_quality="1080",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
            download_playlist=True,
            playlist_items="1-5",
            download_subs=True,
            sub_langs="tr,en",
            embed_subs=True,
            time_start="00:10",
            time_end="01:30",
            embed_metadata=True,
            sponsorblock=True,
            cookies_browser="chrome",
        )
        opts = build_ydl_options(req)
        self.assertFalse(opts["noplaylist"])
        self.assertTrue(opts["ignoreerrors"])
        self.assertTrue(opts["windowsfilenames"])
        self.assertTrue(opts["continuedl"])
        self.assertEqual(opts["playlist_items"], "1-5")
        self.assertIn("%(playlist_title,title).80s", opts["outtmpl"])
        self.assertIn("%(playlist_index&{:02d} - |)s", opts["outtmpl"])

        from yt_dlp import YoutubeDL

        ydl = YoutubeDL(opts)
        pl_name = ydl.prepare_filename(
            {"playlist_title": "Benim Listem", "playlist_index": 3, "title": "Üçüncü", "id": "id3", "ext": "mp4"}
        )
        single_name = ydl.prepare_filename(
            {"title": "Tekil Video", "id": "id1", "ext": "mp4"}
        )
        self.assertIn("03 - Üçüncü", pl_name)
        self.assertNotIn("NA", Path(single_name).name)
        self.assertTrue(opts["writesubtitles"])
        self.assertTrue(opts["writeautomaticsub"])
        self.assertEqual(opts["subtitleslangs"], ["tr", "en"])
        self.assertTrue(opts["writethumbnail"])
        self.assertEqual(opts["cookiesfrombrowser"], ("chrome", None, None, None))
        self.assertTrue(callable(opts["download_ranges"]))

        pp_keys = [pp["key"] for pp in opts["postprocessors"]]
        self.assertIn("SponsorBlock", pp_keys)
        self.assertIn("ModifyChapters", pp_keys)
        self.assertIn("FFmpegVideoRemuxer", pp_keys)
        self.assertIn("FFmpegEmbedSubtitle", pp_keys)
        self.assertIn("FFmpegMetadata", pp_keys)
        self.assertIn("EmbedThumbnail", pp_keys)

    def test_build_ydl_options_time_range_validation_and_ffmpeg_guards(self) -> None:
        req_bad_range = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            ffmpeg_location="/usr/bin/ffmpeg",
            time_start="02:00",
            time_end="01:00",
        )
        with self.assertRaises(ValueError):
            build_ydl_options(req_bad_range)

        req_range_no_ff = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            ffmpeg_location=None,
            time_start="00:10",
        )
        with self.assertRaises(RuntimeError):
            build_ydl_options(req_range_no_ff)

        req_sb_no_ff = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            ffmpeg_location=None,
            sponsorblock=True,
        )
        with self.assertRaises(RuntimeError):
            build_ydl_options(req_sb_no_ff)

    def test_single_video_subfolder_and_download_archive(self) -> None:
        req = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp/dl",
            download_playlist=False,
            download_archive="/tmp/dl/.ytdlp_archives/abc123.txt",
        )
        opts = build_ydl_options(req)
        normalized = opts["outtmpl"].replace("\\", "/")
        self.assertTrue(normalized.endswith("%(title).80s/%(title).80s.%(ext)s"))
        self.assertNotIn("[%(id)s]", opts["outtmpl"])
        self.assertTrue(opts["windowsfilenames"])
        self.assertTrue(opts["continuedl"])
        self.assertEqual(opts["download_archive"], "/tmp/dl/.ytdlp_archives/abc123.txt")

    def test_filename_strips_square_brackets_for_video_editors(self) -> None:
        from yt_dlp import YoutubeDL

        for is_pl in (False, True):
            req = DownloadRequest(
                url="https://example.com/v",
                output_dir="/tmp/dl",
                download_playlist=is_pl,
            )
            opts = build_ydl_options(req)
            ydl = YoutubeDL(opts)
            info = {
                "title": "Ferhat [HD] Video [2026]",
                "playlist_title": "[Liste] 1",
                "playlist_index": 2,
                "id": "aDDnqkuDdrI",
                "ext": "mp4",
            }
            for pp in ydl._pps["pre_process"]:
                _, info = pp.run(info)
            rendered = ydl.prepare_filename(info)
            self.assertNotIn("[", rendered)
            self.assertNotIn("]", rendered)
            self.assertIn("Ferhat HD Video 2026", rendered)

    def test_format_and_parse_playlist_range(self) -> None:
        self.assertEqual(format_playlist_range([]), "")
        self.assertEqual(format_playlist_range([5]), "5")
        self.assertEqual(format_playlist_range([9, 1, 3, 2, 5, 8, 5, 0, -2]), "1-3,5,8-9")

        self.assertEqual(parse_playlist_range("", 5), {1, 2, 3, 4, 5})
        self.assertEqual(parse_playlist_range("", 0), set())
        self.assertEqual(parse_playlist_range("1-3,5", 10), {1, 2, 3, 5})
        self.assertEqual(parse_playlist_range("1:3, 5", 10), {1, 2, 3, 5})
        self.assertEqual(parse_playlist_range("5-3", 10), {3, 4, 5})
        self.assertEqual(parse_playlist_range("-2, 4-, 99, abc", 5), {1, 2, 4, 5})

    def test_fetch_video_info_extracts_playlist_entries(self) -> None:
        fake_playlist = {
            "_type": "playlist",
            "title": "Örnek Liste",
            "uploader": "Kanalım",
            "entries": [
                {"id": "v1", "title": "Birinci Video", "duration": 65, "formats": []},
                None,
                {"id": "v3", "title": "Üçüncü Video", "duration": 125},
            ],
        }
        seen_opts: dict[str, object] = {}

        class _FakeYDL:
            def __init__(self, opts):
                seen_opts.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return fake_playlist

        with mock.patch("gui.backend.YoutubeDL", _FakeYDL):
            info = fetch_video_info(
                "https://example.com/playlist?list=PL1",
                threading.Event(),
                include_playlist=True,
            )

        self.assertFalse(seen_opts["noplaylist"])
        self.assertTrue(info.is_playlist)
        self.assertEqual(info.playlist_count, 3)
        self.assertEqual(len(info.playlist_entries), 2)
        self.assertEqual(info.playlist_entries[0].index, 1)
        self.assertEqual(info.playlist_entries[0].title, "Birinci Video")
        self.assertEqual(info.playlist_entries[0].duration_str, "1:05")
        self.assertEqual(info.playlist_entries[1].index, 3)
        self.assertEqual(info.playlist_entries[1].video_id, "v3")
        self.assertEqual(info.playlist_entries[1].duration_str, "2:05")

    def test_compute_archive_path(self) -> None:
        p1 = compute_archive_path("/tmp/dl", "https://example.com/p1", "video", True)
        p2 = compute_archive_path("/tmp/dl", "https://example.com/p1", "video", True)
        p3 = compute_archive_path("/tmp/dl", "https://example.com/p1", "audio", True)
        self.assertEqual(p1, p2)
        self.assertNotEqual(p1, p3)
        self.assertIn(".ytdlp_archives", p1)
        self.assertTrue(p1.endswith(".txt"))

    def test_count_archive_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.txt"
            self.assertEqual(count_archive_entries(missing), 0)
            self.assertEqual(count_archive_entries(None), 0)

            archive = Path(tmp) / "archive.txt"
            archive.write_text("youtube id1\n\nyoutube id2\n  \nyoutube id3\n", encoding="utf-8")
            self.assertEqual(count_archive_entries(archive), 3)

    def test_fetch_video_info_extracts_audio_tracks(self) -> None:
        fake_info = {
            "title": "Çok Dilli Video",
            "uploader": "Kanal",
            "duration": 180,
            "formats": [
                {"ext": "mp4", "height": 1080, "vcodec": "avc1.640028", "acodec": "none"},
                {"ext": "m4a", "acodec": "mp4a.40.2", "vcodec": "none", "language": "es", "language_preference": -1},
                {"ext": "m4a", "acodec": "mp4a.40.2", "vcodec": "none", "language": "tr", "language_preference": -1},
                {"ext": "m4a", "acodec": "mp4a.40.2", "vcodec": "none", "language": "en", "language_preference": 10, "format_note": "English original"},
                {"ext": "webm", "acodec": "opus", "vcodec": "none", "language": "tr", "language_preference": -1},
            ],
        }

        class _FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return fake_info

        with mock.patch("gui.backend.YoutubeDL", _FakeYDL):
            info = fetch_video_info("https://example.com/dub", threading.Event())

        self.assertEqual([t.code for t in info.audio_tracks], ["en", "tr", "es"])
        self.assertTrue(info.audio_tracks[0].is_original)
        self.assertIn("İngilizce (en)", info.audio_tracks[0].label)
        self.assertIn("Orijinal", info.audio_tracks[0].label)
        self.assertEqual(info.audio_tracks[1].label, "Türkçe (tr)")
        self.assertIn("Ses dilleri (3):", info.formats_summary)

    def test_extract_subtitle_tracks_manual_auto_sorting_and_filtering(self) -> None:
        fake_info = {
            "title": "Altyazılı Video",
            "uploader": "Kanal",
            "duration": 240,
            "formats": [
                {"ext": "mp4", "height": 1080, "vcodec": "avc1.640028", "acodec": "mp4a.40.2"},
            ],
            "subtitles": {
                "de": [{"ext": "vtt", "name": "German"}],
                "tr": [{"ext": "vtt", "name": "Turkish"}],
                "live_chat": [{"ext": "json"}],
            },
            "automatic_captions": {
                "tr": [{"ext": "vtt", "name": "Turkish"}],
                "fr": [{"ext": "vtt", "name": "French"}],
                "en-orig": [{"ext": "vtt", "name": "English (Original)"}],
                "live_chat": [{"ext": "json"}],
            },
        }

        class _FakeYDL:
            def __init__(self, opts):
                self.opts = opts

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=False):
                return fake_info

        with mock.patch("gui.backend.YoutubeDL", _FakeYDL):
            info = fetch_video_info("https://example.com/sub", threading.Event())

        self.assertEqual([t.code for t in info.subtitle_tracks], ["tr", "de", "en-orig", "fr"])
        self.assertEqual([t.is_auto for t in info.subtitle_tracks], [False, False, True, True])
        self.assertEqual(info.subtitle_tracks[0].label, "Türkçe (tr)")
        self.assertEqual(info.subtitle_tracks[1].label, "Almanca (de)")
        self.assertTrue(info.subtitle_tracks[2].is_original)
        self.assertIn("Oto (Orijinal)", info.subtitle_tracks[2].label)
        self.assertIn("Oto", info.subtitle_tracks[3].label)
        self.assertNotIn("Orijinal", info.subtitle_tracks[3].label)
        self.assertIn("Altyazı: 2 manuel, 2 oto", info.formats_summary)

    def test_build_ydl_options_dubbed_single_and_multi_audio(self) -> None:
        from yt_dlp import YoutubeDL

        formats = [
            {"format_id": "137", "ext": "mp4", "vcodec": "avc1.640028", "acodec": "none", "height": 1080, "fps": 30, "url": "http://x/137"},
            {"format_id": "140-en", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "language": "en", "language_preference": 10, "url": "http://x/140-en"},
            {"format_id": "140-tr", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "language": "tr", "language_preference": -1, "url": "http://x/140-tr"},
            {"format_id": "140-es", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "language": "es", "language_preference": -1, "url": "http://x/140-es"},
            {"format_id": "251-tr", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 160, "language": "tr", "language_preference": -1, "url": "http://x/251-tr"},
        ]

        # Tek dublaj dili: Türkçe (MP4 H.264 + AAC)
        req_tr = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="video",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
            audio_language="tr",
        )
        opts_tr = build_ydl_options(req_tr)
        ydl_tr = YoutubeDL(opts_tr)
        info_tr = {"id": "dub", "title": "t", "formats": [dict(f) for f in formats]}
        ydl_tr.sort_formats(info_tr)
        sel_tr = list(ydl_tr.build_format_selector(opts_tr["format"])({"formats": info_tr["formats"]}))
        self.assertEqual([f["format_id"] for f in sel_tr[0]["requested_formats"]], ["137", "140-tr"])

        # Seçili çoklu dublaj (es hariç sadece en + tr)
        req_multi = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="video",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
            audio_language="multi",
            audio_languages=["en", "tr"],
        )
        opts_multi = build_ydl_options(req_multi)
        self.assertTrue(opts_multi["allow_multiple_audio_streams"])
        ydl_multi = YoutubeDL(opts_multi)
        info_multi = {"id": "dub", "title": "t", "formats": [dict(f) for f in formats]}
        ydl_multi.sort_formats(info_multi)
        sel_multi = list(ydl_multi.build_format_selector(opts_multi["format"])({"formats": info_multi["formats"]}))
        self.assertEqual(
            [f["format_id"] for f in sel_multi[0]["requested_formats"]],
            ["137", "140-en", "140-tr"],
        )

        # multi kipinde tek dil verilirse çoklu akış açılmamalı
        req_multi_one = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="video",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
            audio_language="multi",
            audio_languages=["tr"],
        )
        opts_multi_one = build_ydl_options(req_multi_one)
        self.assertNotIn("allow_multiple_audio_streams", opts_multi_one)
        ydl_one = YoutubeDL(opts_multi_one)
        info_one = {"id": "dub", "title": "t", "formats": [dict(f) for f in formats]}
        ydl_one.sort_formats(info_one)
        sel_one = list(ydl_one.build_format_selector(opts_multi_one["format"])({"formats": info_one["formats"]}))
        self.assertEqual([f["format_id"] for f in sel_one[0]["requested_formats"]], ["137", "140-tr"])

        # Çoklu ses kanalı gömme (all)
        req_all = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="video",
            video_format="mp4",
            ffmpeg_location="/usr/bin/ffmpeg",
            audio_language="all",
            audio_languages=["en", "tr", "es"],
        )
        opts_all = build_ydl_options(req_all)
        self.assertTrue(opts_all["allow_multiple_audio_streams"])
        ydl_all = YoutubeDL(opts_all)
        info_all = {"id": "dub", "title": "t", "formats": [dict(f) for f in formats]}
        ydl_all.sort_formats(info_all)
        sel_all = list(ydl_all.build_format_selector(opts_all["format"])({"formats": info_all["formats"]}))
        self.assertEqual(
            [f["format_id"] for f in sel_all[0]["requested_formats"]],
            ["137", "140-en", "140-tr", "140-es"],
        )

        # FFmpeg olmadan çoklu ses gömme hata vermeli
        req_all_no_ff = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="video",
            ffmpeg_location=None,
            audio_language="all",
            audio_languages=["en", "tr"],
        )
        with self.assertRaises(RuntimeError):
            build_ydl_options(req_all_no_ff)

        # Sadece ses kipinde dil filtresi
        req_audio_tr = DownloadRequest(
            url="https://example.com/dub",
            output_dir="/tmp",
            mode="audio",
            audio_format="mp3",
            ffmpeg_location="/usr/bin/ffmpeg",
            audio_language="tr",
        )
        opts_audio_tr = build_ydl_options(req_audio_tr)
        self.assertEqual(opts_audio_tr["format"], "ba[language=tr]/ba[language^=tr]/bestaudio/best")

    def test_subtitles_sleep_interval_and_429_resilience(self) -> None:
        req = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            download_subs=True,
            sub_langs="tr,en",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts = build_ydl_options(req)
        self.assertEqual(opts["sleep_interval_subtitles"], 3)
        self.assertFalse(opts["ignoreerrors"])

        msg_429 = translate_error(Exception("ERROR: HTTP Error 429: Too Many Requests"))
        self.assertIn("429", msg_429)
        self.assertIn("hız sınırı", msg_429.lower())

        ydl = _GuiYoutubeDL(opts)
        seen_ignore_inside: list[object] = []

        def _fake_parent_write(self_ydl, info_dict, filename):
            seen_ignore_inside.append(self_ydl.params.get("ignoreerrors"))
            return []

        with mock.patch("gui.backend.YoutubeDL._write_subtitles", _fake_parent_write):
            ydl._write_subtitles({"id": "x"}, "/tmp/x.mp4")

        self.assertEqual(seen_ignore_inside, [True])
        self.assertFalse(ydl.params.get("ignoreerrors"))

        # Çoklu altyazıda tr en başa çekilmeli ve >=4 dilde bekleme 5 sn olmalı
        req_many = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            download_subs=True,
            sub_langs="en-orig,de-orig,fr-orig,tr",
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_many = build_ydl_options(req_many)
        self.assertEqual(opts_many["subtitleslangs"][0], "tr")
        self.assertEqual(opts_many["sleep_interval_subtitles"], 5)

        # 429 sonrası eksik kalan altyazı bekleyip yeniden denenmeli
        calls: list[list[str]] = []

        def _fake_retry_write(self_ydl, info_dict, filename):
            subs = info_dict["requested_subtitles"]
            calls.append(list(subs.keys()))
            if len(calls) == 1:
                subs["en"]["filepath"] = "/tmp/x.en.vtt"
                return [("/tmp/x.en.vtt", "/tmp/x.en.vtt")]
            subs["tr"]["filepath"] = "/tmp/x.tr.vtt"
            return [("/tmp/x.tr.vtt", "/tmp/x.tr.vtt")]

        info_retry = {
            "id": "x",
            "requested_subtitles": {
                "en": {"ext": "vtt"},
                "tr": {"ext": "vtt"},
            },
        }
        with mock.patch("gui.backend.YoutubeDL._write_subtitles", _fake_retry_write):
            with mock.patch("gui.backend.time.sleep") as mock_sleep:
                res_retry = ydl._write_subtitles(info_retry, "/tmp/x.mp4")

        self.assertEqual(calls, [["tr", "en"], ["tr"]])
        mock_sleep.assert_called_once_with(8)
        self.assertEqual(len(res_retry), 2)
        self.assertEqual(info_retry["requested_subtitles"]["tr"]["filepath"], "/tmp/x.tr.vtt")
        self.assertEqual(info_retry["requested_subtitles"]["en"]["filepath"], "/tmp/x.en.vtt")

    def test_subtitles_srt_conversion_options_and_ffmpeg(self) -> None:
        # MP4/MKV + FFmpeg: srt/best tercihi ve once FFmpegSubtitlesConvertor (before_dl), sonra FFmpegEmbedSubtitle
        req_mp4 = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_format="mp4",
            download_subs=True,
            embed_subs=True,
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_mp4 = build_ydl_options(req_mp4)
        self.assertEqual(opts_mp4["subtitlesformat"], "srt/best")
        pps_mp4 = opts_mp4["postprocessors"]
        conv_idx = next(i for i, p in enumerate(pps_mp4) if p["key"] == "FFmpegSubtitlesConvertor")
        embed_idx = next(i for i, p in enumerate(pps_mp4) if p["key"] == "FFmpegEmbedSubtitle")
        self.assertLess(conv_idx, embed_idx)
        self.assertEqual(pps_mp4[conv_idx], {"key": "FFmpegSubtitlesConvertor", "format": "srt", "when": "before_dl"})
        self.assertTrue(pps_mp4[embed_idx]["already_have_subtitle"])

        # WebM + FFmpeg + embed_subs: WebM gomme sadece vtt destekler, sonra post_process ile .srt donusumu yapilir
        req_webm = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            video_format="webm",
            download_subs=True,
            embed_subs=True,
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_webm = build_ydl_options(req_webm)
        self.assertEqual(opts_webm["subtitlesformat"], "vtt/best")
        pps_webm = opts_webm["postprocessors"]
        embed_idx_w = next(i for i, p in enumerate(pps_webm) if p["key"] == "FFmpegEmbedSubtitle")
        conv_idx_w = next(i for i, p in enumerate(pps_webm) if p["key"] == "FFmpegSubtitlesConvertor")
        self.assertLess(embed_idx_w, conv_idx_w)
        self.assertEqual(pps_webm[conv_idx_w], {"key": "FFmpegSubtitlesConvertor", "format": "srt", "when": "post_process"})
        self.assertTrue(pps_webm[embed_idx_w]["already_have_subtitle"])

        # Ses modu + FFmpeg: gomme yok, srt donusumu var
        req_audio = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="audio",
            audio_format="mp3",
            download_subs=True,
            embed_subs=True,
            ffmpeg_location="/usr/bin/ffmpeg",
        )
        opts_audio = build_ydl_options(req_audio)
        self.assertEqual(opts_audio["subtitlesformat"], "srt/best")
        pp_keys_audio = [p["key"] for p in opts_audio["postprocessors"]]
        self.assertIn("FFmpegSubtitlesConvertor", pp_keys_audio)
        self.assertNotIn("FFmpegEmbedSubtitle", pp_keys_audio)

        # FFmpeg yoksa donusturucu ve gomme eklenmez, yine srt/best tercih edilir
        req_no_ff = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            mode="video",
            download_subs=True,
            embed_subs=True,
            ffmpeg_location=None,
        )
        with mock.patch("gui.config.find_ffmpeg", return_value=None):
            opts_no_ff = build_ydl_options(req_no_ff)
        self.assertEqual(opts_no_ff["subtitlesformat"], "srt/best")
        pp_keys_no_ff = [p["key"] for p in opts_no_ff["postprocessors"]]
        self.assertNotIn("FFmpegSubtitlesConvertor", pp_keys_no_ff)
        self.assertNotIn("FFmpegEmbedSubtitle", pp_keys_no_ff)

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            from yt_dlp.postprocessor.ffmpeg import FFmpegSubtitlesConvertorPP

            with tempfile.TemporaryDirectory() as tmp:
                vtt_path = Path(tmp) / "ornek.tr.vtt"
                vtt_path.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nMerhaba dunya\n", encoding="utf-8")
                srt_path = Path(tmp) / "ornek.tr.srt"
                ydl = _GuiYoutubeDL({"ffmpeg_location": ffmpeg_bin, "quiet": True, "no_warnings": True})
                pp = FFmpegSubtitlesConvertorPP(ydl, format="srt")
                info = {
                    "requested_subtitles": {
                        "tr": {"ext": "vtt", "filepath": str(vtt_path)},
                    },
                    "__files_to_move": {str(vtt_path): str(vtt_path)},
                }
                files_to_delete, updated_info = pp.run(info)
                self.assertEqual(files_to_delete, [str(vtt_path)])
                self.assertTrue(srt_path.is_file())
                self.assertIn("Merhaba dunya", srt_path.read_text(encoding="utf-8"))
                self.assertEqual(updated_info["requested_subtitles"]["tr"]["ext"], "srt")
                self.assertEqual(updated_info["requested_subtitles"]["tr"]["filepath"], str(srt_path))

    def test_overwrite_existing_options_and_detection(self) -> None:
        req_keep = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            download_archive="/tmp/.ytdlp_archives/abc.txt",
            overwrite_existing=False,
        )
        opts_keep = build_ydl_options(req_keep)
        self.assertTrue(opts_keep["continuedl"])
        self.assertNotIn("overwrites", opts_keep)
        self.assertEqual(opts_keep["download_archive"], "/tmp/.ytdlp_archives/abc.txt")

        req_over = DownloadRequest(
            url="https://example.com/v",
            output_dir="/tmp",
            download_archive="/tmp/.ytdlp_archives/abc.txt",
            overwrite_existing=True,
        )
        opts_over = build_ydl_options(req_over)
        self.assertTrue(opts_over["overwrites"])
        self.assertFalse(opts_over["continuedl"])
        self.assertNotIn("download_archive", opts_over)

        with tempfile.TemporaryDirectory() as tmp:
            title = "ANTHROPY | AI Short Film"
            self.assertEqual(find_existing_single_video_files(tmp, title), [])
            sanitized_dir = Path(tmp) / "ANTHROPY ｜ AI Short Film"
            sanitized_dir.mkdir(parents=True, exist_ok=True)
            (sanitized_dir / "ANTHROPY ｜ AI Short Film.tr.srt").write_text("1", encoding="utf-8")
            self.assertEqual(find_existing_single_video_files(tmp, title), [])
            existing_mkv = sanitized_dir / "ANTHROPY ｜ AI Short Film.mkv"
            existing_mkv.write_bytes(b"fake")
            self.assertEqual(find_existing_single_video_files(tmp, title), [existing_mkv])

    def test_unified_progress_tracker_single_multi_stream_and_playlist(self) -> None:
        # 1) Tekil video: 3 altyazı + 1 video + 3 ses kanalı + ön-işlemeciler + FFmpeg son işlemleri
        tracker = _DownloadProgressTracker(is_playlist=False)
        info_single = {
            "title": "Uzun Film",
            "duration": 600,
            "requested_subtitles": {"tr": {}, "en": {}, "de": {}},
            "requested_formats": [
                {"format_id": "401", "vcodec": "av01", "acodec": "none", "filesize": 100_000_000},
                {"format_id": "251-0", "vcodec": "none", "acodec": "opus", "language": "tr", "filesize": 6_000_000},
                {"format_id": "251-1", "vcodec": "none", "acodec": "opus", "language": "en-US", "filesize": 6_000_000},
                {"format_id": "251-2", "vcodec": "none", "acodec": "opus", "language": "de-DE", "filesize": 6_000_000},
            ],
        }
        tracker.begin_video(info_single)
        emitted: list[dict[str, object]] = []

        # İndirme öncesi MetadataParser/SubtitlesConvertor yoksayılmalı
        self.assertIsNone(tracker.handle_postprocessor({"status": "started", "postprocessor": "MetadataParser"}))
        self.assertIsNone(tracker.handle_postprocessor({"status": "started", "postprocessor": "SubtitlesConvertor"}))

        # 3 altyazı indirmesi: phase="subtitles", percent <= 3.0
        for lang in ("tr", "en", "de"):
            tracker.begin_dl({"language": lang}, subtitle=True)
            ev1 = tracker.handle_progress({"status": "downloading", "downloaded_bytes": 2500, "total_bytes": 5000})
            ev2 = tracker.handle_progress({"status": "finished", "downloaded_bytes": 5000, "total_bytes": 5000})
            assert ev1 and ev2
            emitted.extend([ev1, ev2])
            self.assertEqual(ev1["phase"], "subtitles")
            self.assertEqual(ev2["phase"], "subtitles")
            self.assertLessEqual(float(ev2["percent"]), 3.01)

        # 4 akış parçası: her biri 50% ve 100% — sıfırlama veya 100% zıplaması yok
        for fmt in info_single["requested_formats"]:
            tracker.begin_dl(fmt, subtitle=False)
            sz = fmt["filesize"]
            ev_mid = tracker.handle_progress({
                "status": "downloading",
                "downloaded_bytes": sz // 2,
                "total_bytes": sz,
                "speed": 5_000_000,
                "eta": 10,
            })
            ev_end = tracker.handle_progress({
                "status": "finished",
                "downloaded_bytes": sz,
                "total_bytes": sz,
            })
            assert ev_mid and ev_end
            emitted.extend([ev_mid, ev_end])
            self.assertEqual(ev_mid["phase"], "downloading")
            self.assertEqual(ev_end["phase"], "downloading")

        self.assertIn("Parça 1/4", str(emitted[6]["stage_label"]))
        self.assertIn("Parça 2/4", str(emitted[8]["stage_label"]))
        self.assertIn("Türkçe", str(emitted[8]["stage_label"]))
        self.assertAlmostEqual(float(emitted[-1]["percent"]), 95.0, places=2)

        # Post-download FFmpeg adımları 95% -> 99.5% arasında ilerler
        for pp in ("Merger", "EmbedSubtitle", "Metadata"):
            p_start = tracker.handle_postprocessor({"status": "started", "postprocessor": pp})
            p_end = tracker.handle_postprocessor({"status": "finished", "postprocessor": pp, "info_dict": {"filepath": "/tmp/x.mkv"}})
            assert p_start and p_end
            emitted.extend([p_start, p_end])
            self.assertEqual(p_start["phase"], "postprocessing")
            self.assertEqual(p_end["phase"], "postprocessed")

        # Tüm süreç boyunca kesin monotoniclik ve <= 99.5% garantisi
        pcts = [float(e["percent"]) for e in emitted]
        self.assertEqual(pcts, sorted(pcts))
        self.assertGreater(pcts[0], 0.0)
        self.assertLessEqual(max(pcts), 99.5)

        # 2) Oynatma listesi: 4 video arasında yüzde asla geri gitmez
        pl_tracker = _DownloadProgressTracker(is_playlist=True)
        pl_pcts: list[float] = []
        for idx in (1, 2):
            pl_tracker.begin_video({
                "title": f"V{idx}",
                "playlist_index": idx,
                "n_entries": 4,
                "requested_formats": [
                    {"vcodec": "avc1", "acodec": "none", "filesize": 10_000_000},
                    {"vcodec": "none", "acodec": "mp4a", "language": "en", "filesize": 2_000_000},
                ],
            })
            for s in range(2):
                pl_tracker.begin_dl({}, subtitle=False)
                ev = pl_tracker.handle_progress({"status": "finished", "downloaded_bytes": 1000, "total_bytes": 1000})
                assert ev
                pl_pcts.append(float(ev["percent"]))
        self.assertEqual(pl_pcts, sorted(pl_pcts))
        self.assertAlmostEqual(pl_pcts[1], 23.75, places=1)
        self.assertAlmostEqual(pl_pcts[3], 48.75, places=1)


class HistoryTests(unittest.TestCase):
    def test_history_cap_at_20_delete_and_clear(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            for i in range(25):
                add_history_entry(
                    HistoryEntry(
                        timestamp=f"04.12.2026 09:{i:02d}",
                        title=f"Video {i}",
                        url=f"https://example.com/{i}",
                        mode="Video",
                        output_format="MP4",
                        output_dir=tmp,
                        status="Tamamlandı",
                    ),
                    history_path=hist_path,
                )

            loaded = load_history(hist_path)
            self.assertEqual(len(loaded), 20)
            self.assertEqual(loaded[0].title, "Video 24")
            self.assertEqual(loaded[-1].title, "Video 5")

            after_del = delete_history_entry(0, hist_path)
            self.assertEqual(len(after_del), 19)
            self.assertEqual(after_del[0].title, "Video 23")

            cleared = clear_history(hist_path)
            self.assertEqual(cleared, [])
            self.assertEqual(load_history(hist_path), [])

    def test_history_corrupt_json_returns_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            hist_path.write_text("{corrupt", encoding="utf-8")
            self.assertEqual(load_history(hist_path), [])

    def test_history_resume_metadata_legacy_compat_and_upsert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            legacy_payload = [
                {
                    "timestamp": "01.12.2026 10:00",
                    "title": "Eski Kayıt",
                    "url": "https://example.com/old",
                    "mode": "Video",
                    "output_format": "MP4",
                    "output_dir": tmp,
                    "status": "Tamamlandı",
                    "filepath": "",
                }
            ]
            hist_path.write_text(json.dumps(legacy_payload), encoding="utf-8")
            loaded_legacy = load_history(hist_path)
            self.assertEqual(len(loaded_legacy), 1)
            self.assertFalse(loaded_legacy[0].is_playlist)
            self.assertEqual(loaded_legacy[0].archive_file, "")
            self.assertEqual(loaded_legacy[0].request_params, {})
            self.assertFalse(loaded_legacy[0].is_unfinished())

            archive = str(Path(tmp) / ".ytdlp_archives" / "pl1.txt")
            cancelled = HistoryEntry(
                timestamp="04.12.2026 10:15",
                title="Yarım Liste",
                url="https://example.com/pl",
                mode="Liste (Video)",
                output_format="MP4",
                output_dir=tmp,
                status="İptal",
                is_playlist=True,
                archive_file=archive,
                request_params={"mode": "video", "playlist_items": "1-3,5"},
            )
            self.assertTrue(cancelled.is_unfinished())
            upsert_history_entry(cancelled, history_path=hist_path, replace_archive=archive)
            after_cancel = load_history(hist_path)
            self.assertEqual(len(after_cancel), 2)
            self.assertEqual(after_cancel[0].archive_file, archive)
            self.assertEqual(after_cancel[0].request_params["playlist_items"], "1-3,5")

            resumed_done = HistoryEntry(
                timestamp="04.12.2026 10:20",
                title="Yarım Liste",
                url="https://example.com/pl",
                mode="Liste (Video)",
                output_format="MP4",
                output_dir=tmp,
                status="Tamamlandı",
                is_playlist=True,
                archive_file="",
                request_params={"mode": "video", "playlist_items": "1-3,5"},
            )
            upsert_history_entry(resumed_done, history_path=hist_path, replace_archive=archive)
            after_done = load_history(hist_path)
            self.assertEqual(len(after_done), 2)
            self.assertEqual(after_done[0].status, "Tamamlandı")
            self.assertEqual(after_done[0].archive_file, "")
            self.assertEqual(after_done[1].title, "Eski Kayıt")

    def test_history_progress_counts_and_unfinished_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            legacy_payload = [
                {
                    "timestamp": "01.12.2026 10:00",
                    "title": "Eski Tek Video",
                    "url": "https://example.com/1",
                    "mode": "Video",
                    "output_format": "MP4",
                    "output_dir": tmp,
                    "status": "Tamamlandı",
                }
            ]
            hist_path.write_text(json.dumps(legacy_payload), encoding="utf-8")
            legacy = load_history(hist_path)
            self.assertEqual(legacy[0].completed_items, 0)
            self.assertEqual(legacy[0].total_items, 0)
            self.assertEqual(legacy[0].format_progress(), "1 / 1")

            paused_pl = HistoryEntry(
                timestamp="04.12.2026 11:00",
                title="Python Kursu",
                url="https://example.com/pl",
                mode="Liste (Video)",
                output_format="MP4",
                output_dir=tmp,
                status="Duraklatıldı",
                is_playlist=True,
                archive_file=str(Path(tmp) / "arch.txt"),
                completed_items=3,
                total_items=12,
            )
            self.assertTrue(paused_pl.is_unfinished())
            self.assertEqual(paused_pl.format_progress(), "3 / 12 indi")

            done_pl = HistoryEntry(
                timestamp="04.12.2026 11:10",
                title="Python Kursu",
                url="https://example.com/pl",
                mode="Liste (Video)",
                output_format="MP4",
                output_dir=tmp,
                status="Tamamlandı",
                is_playlist=True,
                completed_items=12,
                total_items=12,
            )
            self.assertFalse(done_pl.is_unfinished())
            self.assertEqual(done_pl.format_progress(), "12 / 12")

            empty_pl = HistoryEntry(
                timestamp="04.12.2026 11:11",
                title="Boş",
                url="https://example.com/empty",
                mode="Liste (Video)",
                output_format="MP4",
                output_dir=tmp,
                status="İptal",
                is_playlist=True,
                archive_file="",
            )
            self.assertFalse(empty_pl.is_unfinished())
            self.assertEqual(empty_pl.format_progress(), "-")

            err_entry = HistoryEntry(
                timestamp="04.12.2026 11:12",
                title="Hatalı Video",
                url="https://example.com/err",
                mode="Video",
                output_format="MP4",
                output_dir=tmp,
                status="Hata",
            )
            self.assertTrue(err_entry.is_unfinished())
            self.assertEqual(err_entry.format_progress(), "0 / 1")

            upsert_history_entry(paused_pl, history_path=hist_path)
            reloaded = load_history(hist_path)
            self.assertEqual(reloaded[0].completed_items, 3)
            self.assertEqual(reloaded[0].total_items, 12)
            self.assertEqual(reloaded[0].format_progress(), "3 / 12 indi")


class UpdaterTests(unittest.TestCase):
    def test_parse_version_tuple_and_asset_selection(self) -> None:
        self.assertEqual(parse_version_tuple("gui-v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version_tuple("2026.12.04"), (2026, 12, 4))

        assets = [
            {"name": "yt-dlp-gui-linux", "browser_download_url": "https://example.com/linux"},
            {"name": "yt-dlp-gui-windows.exe", "browser_download_url": "https://example.com/win.exe"},
        ]
        self.assertEqual(select_platform_asset(assets, "win32"), "https://example.com/win.exe")
        self.assertEqual(select_platform_asset(assets, "linux"), "https://example.com/linux")

    def test_check_for_updates_handles_404(self) -> None:
        def _fake_404(req, timeout=8):
            raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)

        res = check_for_updates(opener=_fake_404)
        self.assertFalse(res.has_update)
        self.assertIn("Henüz yayınlanmış", res.status_message)

    def test_check_for_updates_detects_new_release(self) -> None:
        payload = {
            "tag_name": "gui-v9.9.9",
            "html_url": "https://github.com/yeniufuklar-com/yt-dlp/releases/tag/gui-v9.9.9",
            "body": "Yeni özellikler",
            "assets": [
                {"name": "yt-dlp-gui-windows.exe", "browser_download_url": "https://example.com/win.exe"},
            ],
        }

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        def _fake_ok(req, timeout=8):
            return _FakeResp(json.dumps(payload).encode("utf-8"))

        res = check_for_updates(opener=_fake_ok)
        self.assertTrue(res.has_update)
        self.assertEqual(res.latest_version, "gui-v9.9.9")
        self.assertIn("Güncelleme var", res.status_message)
        self.assertIn(APP_VERSION, res.status_message)
        self.assertIn("gui-v9.9.9", res.status_message)

    def test_download_release_binary_with_progress(self) -> None:
        data = b"A" * 1024

        class _FakeStream(io.BytesIO):
            headers = {"Content-Length": str(len(data))}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        seen_progress: list[tuple[float, int, int]] = []
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "app.bin"
            out = download_release_binary(
                "https://example.com/app.bin",
                dest,
                progress_cb=lambda p, d, t: seen_progress.append((p, d, t)),
                opener=lambda req, timeout=30: _FakeStream(data),
            )
            self.assertEqual(out, dest)
            self.assertEqual(dest.read_bytes(), data)
            self.assertTrue(seen_progress)
            self.assertEqual(seen_progress[-1][0], 100.0)

    def test_apply_binary_update_posix_replaces_file(self) -> None:
        if sys.platform == "win32":
            self.skipTest("POSIX-specific replacement test")
        new_bytes = b"#!/bin/sh\necho updated\n"

        class _FakeStream(io.BytesIO):
            headers = {"Content-Length": str(len(new_bytes))}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        with tempfile.TemporaryDirectory() as tmp:
            exe_path = Path(tmp) / "yt-dlp-gui"
            exe_path.write_bytes(b"old-binary")
            res = apply_binary_update(
                "https://example.com/yt-dlp-gui",
                current_exe=exe_path,
                restart=False,
                opener=lambda req, timeout=30: _FakeStream(new_bytes),
            )
            self.assertTrue(res.success)
            self.assertTrue(res.needs_restart)
            self.assertEqual(exe_path.read_bytes(), new_bytes)

    def test_create_windows_swap_script_contents(self) -> None:
        bat = _create_windows_swap_script(
            Path("C:/app/yt-dlp-gui.exe"),
            Path("C:/app/yt-dlp-gui.exe.new.exe"),
            restart=True,
        )
        try:
            content = bat.read_text(encoding="utf-8")
            self.assertIn("move /Y", content)
            self.assertIn("yt-dlp-gui.exe.new.exe", content)
            self.assertIn('start "" "C:/app/yt-dlp-gui.exe"' if "/" in content else "yt-dlp-gui.exe", content)
            self.assertIn('del "%~f0"', content)
        finally:
            if bat.exists():
                bat.unlink()

    def test_check_and_apply_git_updates_mocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()

            def _fake_git(args, cwd, timeout=20):
                if args == ["fetch", "origin"]:
                    return subprocess.CompletedProcess(args, 0, stdout="", stderr="")
                if args == ["rev-parse", "--abbrev-ref", "HEAD"]:
                    return subprocess.CompletedProcess(args, 0, stdout="master\n", stderr="")
                if args == ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"]:
                    return subprocess.CompletedProcess(args, 0, stdout="origin/master\n", stderr="")
                if args == ["rev-parse", "--short", "HEAD"]:
                    return subprocess.CompletedProcess(args, 0, stdout="1111111\n", stderr="")
                if args == ["rev-parse", "--short", "origin/master"]:
                    return subprocess.CompletedProcess(args, 0, stdout="2222222\n", stderr="")
                if args == ["rev-list", "--count", "HEAD..origin/master"]:
                    return subprocess.CompletedProcess(args, 0, stdout="3\n", stderr="")
                if args == ["pull", "--ff-only", "origin", "master"]:
                    return subprocess.CompletedProcess(args, 0, stdout="Updating 1111111..2222222\n", stderr="")
                if args == ["show", "origin/master:gui/__init__.py"]:
                    return subprocess.CompletedProcess(args, 0, stdout='APP_VERSION = "9.9.9"\n', stderr="")
                raise AssertionError(f"Unexpected git args: {args}")

            with mock.patch("gui.updater.shutil.which", return_value="/usr/bin/git"), mock.patch(
                "gui.updater._run_git", side_effect=_fake_git
            ):
                chk = check_git_updates(repo_root=root)
                self.assertTrue(chk.has_update)
                self.assertEqual(chk.source_type, "git")
                self.assertIn("Güncelleme var", chk.status_message)
                self.assertIn(APP_VERSION, chk.status_message)
                self.assertIn("9.9.9", chk.status_message)

                applied = apply_git_update(repo_root=root)
                self.assertTrue(applied.success)
                self.assertTrue(applied.needs_restart)
                self.assertNotIn("fork", applied.message.lower())

    def test_update_cli_parse_args(self) -> None:
        ns = parse_update_args(["--check", "--yes", "--no-restart"])
        self.assertTrue(ns.check)
        self.assertTrue(ns.yes)
        self.assertTrue(ns.no_restart)

    def test_check_fork_branch_updates_mocked(self) -> None:
        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            save_build_meta(
                {"fork_repo": "yeniufuklar-com/yt-dlp", "branch": "master", "commit": "aaaa1111"},
                repo_root=root,
            )

            def _fake_branch_opener(req, timeout=10):
                if "raw.githubusercontent.com" in req.full_url:
                    return _FakeResp(b'APP_VERSION = "9.9.9"\n')
                return _FakeResp(json.dumps({"sha": "bbbb2222"}).encode("utf-8"))

            res_new = check_fork_branch_updates(
                repo_root=root,
                opener=_fake_branch_opener,
            )
            self.assertTrue(res_new.has_update)
            self.assertEqual(res_new.source_type, "zip")
            self.assertEqual(res_new.notes, "bbbb2222")
            self.assertIn("Güncelleme var", res_new.status_message)
            self.assertIn(APP_VERSION, res_new.status_message)
            self.assertIn("9.9.9", res_new.status_message)

            res_same = check_fork_branch_updates(
                repo_root=root,
                opener=lambda req, timeout=10: _FakeResp(json.dumps({"sha": "aaaa1111"}).encode("utf-8")),
            )
            self.assertFalse(res_same.has_update)
            self.assertIn("Programınız Güncel", res_same.status_message)
            self.assertIn(APP_VERSION, res_same.status_message)

    def test_apply_zip_source_update_preserves_config(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("yt-dlp-master/yt_dlp/__init__.py", "# updated yt_dlp\n")
            zf.writestr("yt-dlp-master/gui/__init__.py", "APP_VERSION = '2.0.0'\n")
            zf.writestr("yt-dlp-master/gui/config.json", '{"mode": "audio"}\n')
        zip_bytes = buf.getvalue()

        class _FakeZipResp(io.BytesIO):
            headers = {"Content-Length": str(len(zip_bytes))}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gui").mkdir()
            (root / "yt_dlp").mkdir()
            (root / "gui" / "config.json").write_text('{"mode": "video"}\n', encoding="utf-8")

            res = apply_zip_source_update(
                "https://github.com/yeniufuklar-com/yt-dlp/archive/refs/heads/master.zip",
                target_root=root,
                new_commit="cccc3333",
                opener=lambda req, timeout=60: _FakeZipResp(zip_bytes),
            )
            self.assertTrue(res.success)
            self.assertTrue(res.needs_restart)
            self.assertEqual((root / "yt_dlp" / "__init__.py").read_text(encoding="utf-8"), "# updated yt_dlp\n")
            self.assertEqual((root / "gui" / "__init__.py").read_text(encoding="utf-8"), "APP_VERSION = '2.0.0'\n")
            # Mevcut config.json korunmuş olmalı
            self.assertEqual((root / "gui" / "config.json").read_text(encoding="utf-8"), '{"mode": "video"}\n')
            meta = load_build_meta(root)
            self.assertEqual(meta.get("commit"), "cccc3333")

    def test_create_zip_package_contents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_zip = Path(tmp) / "test-portable.zip"
            produced = create_zip_package(output_path=out_zip, repo_root=REPO_ROOT)
            self.assertTrue(produced.is_file())
            with zipfile.ZipFile(produced, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("yt-dlp-gui/install_windows.bat", names)
                self.assertIn("yt-dlp-gui/install_linux.sh", names)
                self.assertIn("yt-dlp-gui/KURULUM.txt", names)
                self.assertIn("yt-dlp-gui/gui/.build_meta.json", names)
                self.assertIn("yt-dlp-gui/gui/win_shortcut.py", names)
                self.assertIn("yt-dlp-gui/gui/history.py", names)
                self.assertIn("yt-dlp-gui/yt_dlp/__init__.py", names)
                self.assertNotIn("yt-dlp-gui/gui/config.json", names)
                self.assertNotIn("yt-dlp-gui/gui/history.json", names)

                sh_info = zf.getinfo("yt-dlp-gui/install_linux.sh")
                unix_mode = (sh_info.external_attr >> 16) & 0o777
                self.assertEqual(unix_mode, 0o755)

                meta = json.loads(zf.read("yt-dlp-gui/gui/.build_meta.json").decode("utf-8"))
                self.assertTrue(meta.get("app_version"))

                bat_bytes = zf.read("yt-dlp-gui/install_windows.bat")
                self.assertIn(b"\r\n", bat_bytes)
                self.assertNotIn(b"\n", bat_bytes.replace(b"\r\n", b""))

    def test_bump_minor_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            init_file = Path(tmp) / "__init__.py"
            init_file.write_text('APP_NAME = "MCD YouTube İndirici"\nAPP_VERSION = "1.0.0"\n', encoding="utf-8")
            old1, new1 = bump_minor_version(init_file)
            self.assertEqual((old1, new1), ("1.0.0", "1.1.0"))
            self.assertEqual(read_version(init_file), "1.1.0")

            init_file.write_text('APP_VERSION = "1.2.5"\n', encoding="utf-8")
            old2, new2 = bump_minor_version(init_file)
            self.assertEqual((old2, new2), ("1.2.5", "1.3.0"))

    def test_bump_patch_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            init_file = Path(tmp) / "__init__.py"
            init_file.write_text('APP_NAME = "MCD YouTube İndirici"\nAPP_VERSION = "1.2.0"\n', encoding="utf-8")
            old1, new1 = bump_patch_version(init_file)
            self.assertEqual((old1, new1), ("1.2.0", "1.2.1"))
            old2, new2 = bump_patch_version(init_file)
            self.assertEqual((old2, new2), ("1.2.1", "1.2.2"))
            self.assertEqual(read_version(init_file), "1.2.2")

    def test_win_shortcut_vbs_generation_for_relocated_desktop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vbs_launcher = write_vbs_launcher(Path(tmp))
            raw_bytes = vbs_launcher.read_bytes()
            self.assertNotIn(b"\r\r\n", raw_bytes)
            raw_bytes.decode("ascii")  # Saf ASCII olmalı
            self.assertIn("GetParentFolderName(WScript.ScriptFullName)", raw_bytes.decode("ascii"))

            gui_bat, update_bat = write_batch_launchers(Path(tmp))
            for bat in (gui_bat, update_bat):
                b = bat.read_bytes()
                self.assertIn(b"\r\n", b)
                self.assertNotIn(b"\n", b.replace(b"\r\n", b""))
            self.assertIn(b"-m gui", gui_bat.read_bytes())
            self.assertIn(rb"gui\update.py", update_bat.read_bytes())

        self.assertEqual(str(sanitize_cli_path('"D:\\Apps\\yt-dlp\\"')), r"D:\Apps\yt-dlp")

        ps_script = build_shortcut_powershell(
            [
                ("Kurulum klasörü", Path(r"D:\Apps\yt-dlp")),
                ("Masaüstü", Path(r"D:\Users\Master\Desktop")),
            ],
            Path(r"D:\Apps\yt-dlp"),
            r"D:\Apps\yt-dlp\.venv\Scripts\pythonw.exe",
            "-m gui",
        )
        encoded = encode_powershell_command(ps_script)
        decoded = base64.b64decode(encoded).decode("utf-16-le")
        self.assertEqual(decoded, ps_script)
        self.assertIn("UTF8", decoded)
        self.assertIn(r"D:\Apps\yt-dlp\Yeni Ufuklar - Medya İndirici.lnk", decoded)
        self.assertIn(r"D:\Users\Master\Desktop\Yeni Ufuklar - Medya İndirici.lnk", decoded)
        self.assertIn(r"D:\Apps\yt-dlp\.venv\Scripts\pythonw.exe", decoded)
        self.assertIn("-m gui", decoded)

        vbs_code = build_shortcut_vbs(
            [Path(r"D:\Apps\yt-dlp"), Path(r"D:\Users\Master\Desktop")],
            Path(r"D:\Apps\yt-dlp"),
        )
        self.assertNotIn("\r\r\n", vbs_code)
        self.assertIn(r"D:\Apps\yt-dlp\Yeni Ufuklar - Medya İndirici.lnk", vbs_code)
        self.assertIn(r"D:\Users\Master\Desktop\Yeni Ufuklar - Medya İndirici.lnk", vbs_code)
        self.assertIn("wscript.exe", vbs_code)
        self.assertIn("//B", vbs_code)
        self.assertNotIn("&H0130", vbs_code)

    def test_installer_scripts_support_custom_dir_and_desktop_shortcut(self) -> None:
        win_path = REPO_ROOT / "gui" / "installer" / "install_windows.bat"
        win_bytes = win_path.read_bytes()
        self.assertIn(b"\r\n", win_bytes)
        self.assertNotIn(b"\n", win_bytes.replace(b"\r\n", b""))
        win_script = win_bytes.decode("utf-8")
        self.assertIn("set /p", win_script)
        self.assertIn(r"gui\win_shortcut.py", win_script)
        self.assertIn("Yeni Ufuklar", win_script)
        self.assertLess(win_script.index(r"gui\win_shortcut.py"), win_script.index("-m pip install"))
        self.assertNotIn("powershell -noprofile", win_script.lower())

        linux_script = (REPO_ROOT / "gui" / "installer" / "install_linux.sh").read_text(encoding="utf-8")
        self.assertIn("read -r -p", linux_script)
        self.assertIn("xdg-user-dir DESKTOP", linux_script)
        self.assertIn("Masaüstü", linux_script)
        self.assertIn("Name=Yeni Ufuklar - Medya İndirici", linux_script)
        self.assertIn("yt-dlp-gui.desktop", linux_script)

    def test_subtitle_srt_parse_format_and_google_translate_with_split_fallback(self) -> None:
        raw_srt = (
            "\ufeff1\r\n"
            "00:00:01,000 --> 00:00:03,000\r\n"
            "Hello world\r\n\r\n"
            "2\r\n"
            "00:00:04,000 --> 00:00:06,000\r\n"
            "Second line\r\n"
        )
        cues = parse_srt(raw_srt)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0], ("1", "00:00:01,000 --> 00:00:03,000", "Hello world"))
        self.assertEqual(cues[1][2], "Second line")
        self.assertEqual(normalize_google_translate_lang("tr"), "tr")
        self.assertEqual(normalize_google_translate_lang("en-orig"), "en")
        self.assertEqual(normalize_google_translate_lang("zh-Hans"), "zh-CN")

        request_log: list[str] = []

        class _FakeResp:
            def __init__(self, payload: object) -> None:
                self._raw = json.dumps(payload).encode("utf-8")

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self) -> bytes:
                return self._raw

        def _fake_opener(req, timeout=20):
            import urllib.parse

            body = urllib.parse.parse_qs(req.data.decode("utf-8"))
            q_text = body["q"][0]
            request_log.append(q_text)
            if "[[[SUB_SEP]]]" in q_text:
                return _FakeResp([[["BOZUK AYIRAC"]]])
            if "Hello world" in q_text:
                return _FakeResp([[["Merhaba dünya"]]])
            return _FakeResp([[["İkinci satır"]]])

        with tempfile.TemporaryDirectory() as tmp:
            src_p = Path(tmp) / "video.en-orig.srt"
            dst_p = Path(tmp) / "video.tr.srt"
            src_p.write_text(format_srt(cues), encoding="utf-8")
            out_p = translate_srt_file(src_p, dst_p, target_lang="tr", opener=_fake_opener)
            self.assertEqual(out_p, dst_p)
            tr_cues = parse_srt(dst_p.read_text(encoding="utf-8"))
            self.assertEqual(
                tr_cues,
                [
                    ("1", "00:00:01,000 --> 00:00:03,000", "Merhaba dünya"),
                    ("2", "00:00:04,000 --> 00:00:06,000", "İkinci satır"),
                ],
            )
        self.assertGreaterEqual(len(request_log), 3)
        self.assertEqual(translate_texts_google(["", "  "], target_lang="tr", opener=_fake_opener), ["", "  "])

    def test_subtitle_source_selection_and_ffmpeg_append_embed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            de_srt = tdir / "film.de-orig.srt"
            en_srt = tdir / "film.en-orig.srt"
            de_srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nHallo\n", encoding="utf-8")
            en_srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n", encoding="utf-8")
            chosen = pick_best_source_srt({"de-orig": str(de_srt), "en-orig": str(en_srt)}, tdir)
            self.assertEqual(chosen, en_srt)
            self.assertEqual(
                pick_fallback_orig_lang(
                    subtitles={"de": [{}], "live_chat": [{}]},
                    automatic_captions={"en-orig": [{}], "tr": [{}]},
                    excluded={"de"},
                ),
                "en-orig",
            )

            ffmpeg_bin = shutil.which("ffmpeg")
            if ffmpeg_bin:
                tr_srt = tdir / "film.tr.srt"
                tr_srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nMerhaba\n", encoding="utf-8")
                for ext, init_codec in ((".mkv", "srt"), (".mp4", "mov_text")):
                    vid = tdir / f"film{ext}"
                    subprocess.run(
                        [
                            ffmpeg_bin,
                            "-y",
                            "-hide_banner",
                            "-loglevel",
                            "error",
                            "-f",
                            "lavfi",
                            "-i",
                            "color=c=black:s=160x120:d=1",
                            "-i",
                            str(en_srt),
                            "-map",
                            "0:v:0",
                            "-map",
                            "1:0",
                            "-c:v",
                            "libx264",
                            "-t",
                            "1",
                            "-c:s",
                            init_codec,
                            str(vid),
                        ],
                        check=True,
                    )
                    self.assertEqual(count_subtitle_streams(vid, ffmpeg_bin), 1)
                    ok = embed_additional_subtitles_ffmpeg(vid, [("tr", tr_srt)], ffmpeg_bin)
                    self.assertTrue(ok)
                    self.assertEqual(count_subtitle_streams(vid, ffmpeg_bin), 2)

    def test_curl_cffi_installer_specs_and_auto_install(self) -> None:
        win_script = (REPO_ROOT / "gui" / "installer" / "install_windows.bat").read_text(encoding="utf-8")
        linux_script = (REPO_ROOT / "gui" / "installer" / "install_linux.sh").read_text(encoding="utf-8")
        self.assertIn("curl-cffi", win_script)
        self.assertIn("curl-cffi", linux_script)

        with tempfile.TemporaryDirectory() as tmp:
            fake_root = Path(tmp)
            fake_exe = fake_root / ".venv" / "bin" / "python"
            fake_exe.parent.mkdir(parents=True, exist_ok=True)
            fake_exe.write_text("", encoding="utf-8")
            with mock.patch("gui.updater.is_frozen_app", return_value=False):
                with mock.patch("gui.updater.is_curl_cffi_available", return_value=False):
                    with mock.patch.object(sys, "executable", str(fake_exe)):
                        with mock.patch("gui.updater.subprocess.run") as mock_run:
                            mock_run.return_value = subprocess.CompletedProcess([], 0, "", "")
                            ok, state = ensure_curl_cffi_installed(repo_root=fake_root)
            self.assertTrue(ok)
            self.assertEqual(state, "installed")
            called_cmd = mock_run.call_args[0][0]
            self.assertIn("pip", called_cmd)
            self.assertTrue(any("curl-cffi" in arg for arg in called_cmd))


    def test_i18n_all_15_locales_complete_and_valid(self) -> None:
        self.assertEqual(BRAND_NAME, "Yeni Ufuklar")
        self.assertEqual(BRAND_RED, "#E30A17")
        self.assertEqual(APP_NAME, "Yeni Ufuklar - Medya İndirici")
        self.assertEqual(len(SUPPORTED_LANGUAGES), 15)

        tr_data = load_locale("tr")
        expected_keys = set(tr_data.keys())
        self.assertGreaterEqual(len(expected_keys), 236)
        self.assertIn("dialog.about_btn_sites", expected_keys)
        self.assertIn("mode.subs_only", expected_keys)
        self.assertIn("btn.queue_add", expected_keys)
        self.assertIn("badge.js_ok", expected_keys)
        tr_placeholders = {
            k: set(re.findall(r"\{([a-zA-Z0-9_]+)\}", v))
            for k, v in tr_data.items()
        }

        prev_lang = get_language()
        try:
            for code, _name in SUPPORTED_LANGUAGES:
                loc = load_locale(code)
                self.assertEqual(set(loc.keys()), expected_keys, f"Key mismatch in locale {code}")
                self.assertIn("dialog.about_btn_sites", loc)
                for k, v in loc.items():
                    self.assertTrue(isinstance(v, str) and v.strip(), f"Empty value for {code}.{k}")
                    ph = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", v))
                    self.assertEqual(ph, tr_placeholders[k], f"Placeholder mismatch for {code}.{k}")
                set_language(code)
                self.assertEqual(get_language(), code)
                self.assertIn(APP_VERSION, t("app.version", version=APP_VERSION))
                self.assertEqual(is_rtl(code), code in ("ar", "fa"))
        finally:
            set_language(prev_lang)

    def test_multilingual_docs_all_15_languages_present(self) -> None:
        self.assertTrue((REPO_ROOT / "README.yt-dlp.md").is_file())
        self.assertGreater((REPO_ROOT / "README.yt-dlp.md").stat().st_size, 10000)
        self.assertTrue((REPO_ROOT / "CHANGELOG.gui.md").is_file())
        chg_txt = (REPO_ROOT / "CHANGELOG.gui.md").read_text(encoding="utf-8")
        self.assertIn("2.0.0", chg_txt)
        self.assertIn("2.0.1", chg_txt)
        self.assertIn("2.1.0", chg_txt)
        sites_file = REPO_ROOT / "supportedsites.md"
        self.assertTrue(sites_file.is_file())
        self.assertIn("**SPWN**", sites_file.read_text(encoding="utf-8"))
        root_readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Yeni Ufuklar", root_readme)
        self.assertIn("Medya İndirici", root_readme)
        self.assertIn("README.yt-dlp.md", root_readme)
        self.assertIn("supportedsites.md", root_readme)

        for code, _name in SUPPORTED_LANGUAGES:
            readme_doc = REPO_ROOT / "gui" / "docs" / f"README.{code}.md"
            howto_doc = REPO_ROOT / "gui" / "docs" / f"HOWTO.{code}.md"
            self.assertTrue(readme_doc.is_file(), f"Missing {readme_doc}")
            self.assertTrue(howto_doc.is_file(), f"Missing {howto_doc}")
            self.assertGreater(readme_doc.stat().st_size, 200)
            self.assertGreater(howto_doc.stat().st_size, 200)
            self.assertIn("supportedsites.md", readme_doc.read_text(encoding="utf-8"))
            self.assertIn("supportedsites.md", howto_doc.read_text(encoding="utf-8"))
            resolved_howto = get_doc_path("HOWTO", code)
            resolved_readme = get_doc_path("README", code)
            self.assertEqual(resolved_howto, howto_doc)
            self.assertEqual(resolved_readme, readme_doc)

    def test_ffmpeg_installer_scripts_and_zip_bundle(self) -> None:
        ff_bat = REPO_ROOT / "gui" / "installer" / "install_ffmpeg.bat"
        ff_bat_bytes = ff_bat.read_bytes()
        self.assertIn(b"\r\n", ff_bat_bytes)
        self.assertNotIn(b"\n", ff_bat_bytes.replace(b"\r\n", b""))
        self.assertIn("Gyan.FFmpeg", ff_bat_bytes.decode("utf-8"))

        ff_sh = REPO_ROOT / "gui" / "installer" / "install_ffmpeg.sh"
        self.assertTrue(ff_sh.is_file())
        self.assertIn("apt-get", ff_sh.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            zip_path = create_zip_package(output_path=Path(tmp) / "test-ffmpeg-bundle.zip", repo_root=REPO_ROOT)
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("yt-dlp-gui/install_ffmpeg.bat", names)
                self.assertIn("yt-dlp-gui/install_ffmpeg.sh", names)
                self.assertIn("yt-dlp-gui/install_deno.bat", names)
                self.assertIn("yt-dlp-gui/install_deno.sh", names)
                self.assertIn("yt-dlp-gui/CHANGELOG.gui.md", names)
                self.assertIn("yt-dlp-gui/README.yt-dlp.md", names)
                self.assertIn("yt-dlp-gui/supportedsites.md", names)
                self.assertIn("yt-dlp-gui/gui/locales/tr.json", names)
                self.assertIn("yt-dlp-gui/gui/docs/HOWTO.en.md", names)

    def test_config_v21_new_fields_roundtrip_and_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = AppConfig(
                download_dir=tmp,
                mode="subs_only",
                theme="dark",
                create_subfolder=False,
                filename_template="uploader_title",
                split_chapters=True,
                rate_limit="5M",
                proxy="socks5://127.0.0.1:9050",
                notify_on_complete=False,
            )
            self.assertTrue(save_config(cfg, config_path=cfg_path))
            loaded = load_config(config_path=cfg_path)
            self.assertEqual(loaded.mode, "subs_only")
            self.assertEqual(loaded.theme, "dark")
            self.assertFalse(loaded.create_subfolder)
            self.assertEqual(loaded.filename_template, "uploader_title")
            self.assertTrue(loaded.split_chapters)
            self.assertEqual(loaded.rate_limit, "5M")
            self.assertEqual(loaded.proxy, "socks5://127.0.0.1:9050")
            self.assertFalse(loaded.notify_on_complete)

            bad = AppConfig(mode="invalid", theme="purple", filename_template="bad_tpl").normalized()
            self.assertEqual(bad.mode, "video")
            self.assertEqual(bad.theme, "light")
            self.assertEqual(bad.filename_template, "title")

    def test_js_runtime_discovery_and_deno_installers(self) -> None:
        deno_bat = REPO_ROOT / "gui" / "installer" / "install_deno.bat"
        deno_bat_bytes = deno_bat.read_bytes()
        self.assertIn(b"\r\n", deno_bat_bytes)
        self.assertNotIn(b"\n", deno_bat_bytes.replace(b"\r\n", b""))
        self.assertIn("DenoLand.Deno", deno_bat_bytes.decode("utf-8"))

        deno_sh = REPO_ROOT / "gui" / "installer" / "install_deno.sh"
        self.assertTrue(deno_sh.is_file())
        self.assertIn("deno-", deno_sh.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            exe_name = "deno.exe" if sys.platform == "win32" else "deno"
            fake_deno = app_dir / "deno" / exe_name
            fake_deno.parent.mkdir(parents=True, exist_ok=True)
            fake_deno.write_text("", encoding="utf-8")
            with mock.patch("gui.js_runtime.get_app_dir", return_value=app_dir):
                found = find_js_runtime()
            self.assertIsNotNone(found)
            assert found is not None
            self.assertEqual(found[0], "deno")
            self.assertEqual(found[1], fake_deno)

    def test_v21_subs_only_split_chapters_templates_rate_limit_proxy(self) -> None:
        # 1. Rate limit parser
        self.assertIsNone(parse_rate_limit(""))
        self.assertIsNone(parse_rate_limit("0"))
        self.assertIsNone(parse_rate_limit("Sınırsız"))
        self.assertEqual(parse_rate_limit("500K"), 500 * 1024)
        self.assertEqual(parse_rate_limit("2M"), 2 * 1024 * 1024)
        self.assertEqual(parse_rate_limit("5 MB/s"), 5 * 1024 * 1024)
        with self.assertRaises(ValueError):
            parse_rate_limit("abc")

        # 2. Subtitles / cover mode
        req_sub = DownloadRequest(
            url="https://www.youtube.com/watch?v=abc",
            output_dir="/tmp/dl",
            mode="subs_only",
            ffmpeg_location="/usr/bin/ffmpeg",
            download_subs=True,
            sub_langs="tr,en",
            download_archive="/tmp/dl/arch.txt",
            proxy="http://127.0.0.1:8080",
            rate_limit="2M",
            js_runtime=("deno", "/tmp/deno"),
        )
        opts_sub = build_ydl_options(req_sub)
        self.assertTrue(opts_sub["skip_download"])
        self.assertTrue(opts_sub["writethumbnail"])
        self.assertNotIn("download_archive", opts_sub)
        self.assertEqual(opts_sub["proxy"], "http://127.0.0.1:8080")
        self.assertEqual(opts_sub["ratelimit"], 2 * 1024 * 1024)
        self.assertEqual(opts_sub["js_runtimes"], {"deno": {"path": "/tmp/deno"}})
        pp_keys_sub = [p["key"] for p in opts_sub["postprocessors"]]
        self.assertIn("FFmpegThumbnailsConvertor", pp_keys_sub)
        self.assertIn("FFmpegSubtitlesConvertor", pp_keys_sub)

        # 3. Split chapters requires FFmpeg, produces chapter outtmpl dict without [id]
        with self.assertRaises(RuntimeError):
            build_ydl_options(DownloadRequest(url="https://x.y/z", output_dir="/tmp/dl", split_chapters=True))

        opts_chap = build_ydl_options(
            DownloadRequest(
                url="https://x.y/z",
                output_dir="/tmp/dl",
                ffmpeg_location="/usr/bin/ffmpeg",
                split_chapters=True,
                create_subfolder=False,
                filename_template="uploader_title",
            )
        )
        self.assertIsInstance(opts_chap["outtmpl"], dict)
        self.assertIn("uploader,channel", opts_chap["outtmpl"]["default"])
        self.assertIn("section_number", opts_chap["outtmpl"]["chapter"])
        self.assertNotIn("[%(id)s]", opts_chap["outtmpl"]["chapter"])
        self.assertIn("FFmpegSplitChapters", [p["key"] for p in opts_chap["postprocessors"]])

    def test_cookies_file_and_error_hints(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cookie_path = Path(tmp) / "cookies.txt"
            cookie_path.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")

            cfg_path = Path(tmp) / "config.json"
            cfg = AppConfig(cookies_browser="file", cookies_file=str(cookie_path))
            save_config(cfg, cfg_path)
            loaded = load_config(cfg_path)
            self.assertEqual(loaded.cookies_browser, "file")
            self.assertEqual(loaded.cookies_file, str(cookie_path))

            opts_file = build_ydl_options(
                DownloadRequest(
                    url="https://x.y/z",
                    output_dir=tmp,
                    cookies_browser="file",
                    cookies_file=str(cookie_path),
                )
            )
            self.assertEqual(opts_file.get("cookiefile"), str(cookie_path))
            self.assertNotIn("cookiesfrombrowser", opts_file)

            opts_none = build_ydl_options(
                DownloadRequest(
                    url="https://x.y/z",
                    output_dir=tmp,
                    cookies_browser="none",
                    cookies_file=str(cookie_path),
                )
            )
            self.assertNotIn("cookiefile", opts_none)
            self.assertNotIn("cookiesfrombrowser", opts_none)

        msg_db = translate_error(RuntimeError("ERROR: Could not copy Chrome cookie database"))
        self.assertIn("cookies.txt", msg_db)
        self.assertIn("Firefox", msg_db)

        msg_bot = translate_error(
            RuntimeError("ERROR: [youtube] abc: Sign in to confirm you're not a bot.")
        )
        self.assertIn("bot", msg_bot.lower())
        self.assertIn("cookies.txt", msg_bot)

        # Verify cookie help popup keys exist in tr and en
        for lang_code in ("tr", "en"):
            locale_data = json.loads(
                (Path(__file__).resolve().parent / "locales" / f"{lang_code}.json").read_text(encoding="utf-8")
            )
            self.assertTrue(locale_data.get("cookie.help_title", "").strip())
            self.assertTrue(locale_data.get("cookie.help_btn_select", "").strip())
            help_body = locale_data.get("cookie.help_body", "")
            self.assertIn("Get cookies.txt LOCALLY", help_body)
            self.assertIn("robots.txt", help_body)

    def test_live_from_start_and_live_monitor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = AppConfig(live_from_start=True)
            save_config(cfg, cfg_path)
            loaded = load_config(cfg_path)
            self.assertTrue(loaded.live_from_start)

            opts_live = build_ydl_options(
                DownloadRequest(url="https://x.y/z", output_dir=tmp, mode="video", live_from_start=True)
            )
            self.assertTrue(opts_live.get("live_from_start"))

            opts_off = build_ydl_options(
                DownloadRequest(url="https://x.y/z", output_dir=tmp, mode="video", live_from_start=False)
            )
            self.assertNotIn("live_from_start", opts_off)

            opts_sub = build_ydl_options(
                DownloadRequest(url="https://x.y/z", output_dir=tmp, mode="subs_only", live_from_start=True)
            )
            self.assertNotIn("live_from_start", opts_sub)

        from gui.backend import VideoInfo
        vi = VideoInfo(url="https://x.y/z", title="Live", uploader="Ch", duration_str="?", is_live=True)
        self.assertTrue(vi.is_live)

        for lang_code in ("tr", "en"):
            locale_data = json.loads(
                (Path(__file__).resolve().parent / "locales" / f"{lang_code}.json").read_text(encoding="utf-8")
            )
            for key in (
                "chk.live_from_start",
                "hint.live_from_start",
                "tip.live_from_start",
                "preview.live_badge",
                "status.live_recording",
                "btn.stop_save_live",
                "status.live_stopping",
                "status.live_saved",
            ):
                self.assertTrue(locale_data.get(key, "").strip(), f"Missing {key} in {lang_code}")

        from gui.backend import _gracefully_stop_ffmpeg_proc

        mock_stdin = unittest.mock.MagicMock()
        mock_proc = unittest.mock.MagicMock()
        mock_proc.poll.return_value = None
        mock_proc.stdin = mock_stdin
        mock_proc.wait.return_value = 0
        _gracefully_stop_ffmpeg_proc(mock_proc, timeout=2.0)
        mock_stdin.write.assert_called_once_with(b"q\n")
        mock_stdin.flush.assert_called_once()
        mock_stdin.close.assert_called_once()
        mock_proc.wait.assert_called_once_with(timeout=2.0)
        mock_proc.terminate.assert_not_called()
        mock_proc.kill.assert_not_called()


if __name__ == "__main__":
    unittest.main()
