# <span style="color:#E30A17">Yeni Ufuklar</span> - メディアダウンローダー

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> 15言語のライブ切替UI、複数吹替音声の統合、スマート `.srt` 字幕、プレイリスト選択、FFmpeg 自動セットアップを備えたデスクトップダウンローダー。

📖 **[ユーザーガイド (HOWTO)](HOWTO.ja.md)** · 🌍 **[対応サイト一覧 (1,700+)](../../supportedsites.md)** · 📋 **[変更履歴 (CHANGELOG)](../../CHANGELOG.gui.md)**

## 主な機能

- **4K / 2K / 1080p 動画・音声：** MP4 (H.264)、MKV、WEBM および MP3/M4A/OPUS/WAV/FLAC に対応。
- **複数吹替音声の統合：** 複数の音声言語を1つの動画ファイルに別トラックとして埋め込みます。
- **スマート `.srt` 字幕：** 手動・自動字幕の保存と埋め込み、HTTP 429 発生時は Google 翻訳による `.srt` 生成を提案。
- **プレイリストと履歴：** 個別動画ピッカー、一時停止/再開アーカイブ、キュー、直近20件の履歴。
- **高度な機能：** 時間範囲切り出し (`MM:SS`)、SponsorBlock、カバー/メタデータ埋め込み、ブラウザ Cookie、`curl_cffi`。
- **15言語ライブUI：** 再起動なしで即座に言語を切り替えられます。
- **v2.1.0 の新機能：** ダウンロード中の **+ キューに追加**・**一括追加 (.txt)**、**JS (Deno/Node)** 自動検出/ワンクリック導入、**字幕 / カバー** モード、**チャプター分割**、サムネイル表示、**🌙/☀️ ダークテーマ**、フォルダ/ファイル名テンプレート、速度制限、プロキシ、完了通知。

## クイックインストール

- **Windows：** ZIPを展開して `install_windows.bat` を実行（FFmpeg 未導入時は `install_ffmpeg.bat` で自動導入可能）。
- **Linux：** `chmod +x install_linux.sh && ./install_linux.sh` を実行し、`install_ffmpeg.sh` で FFmpeg を導入できます。
- **ソースから実行：** Python 3.11+ 環境で `python -m gui` を実行します。

## オープンソース帰属とライセンス

本アプリは **yt-dlp** プロジェクト ([The Unlicense / パブリックドメイン](../../LICENSE)) を基盤としています。オリジナル版のドキュメントは敬意をもって [`README.yt-dlp.md`](../../README.yt-dlp.md) に保持されています。

- **コアエンジン：** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **メディア処理：** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **ブラウザ偽装：** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT ライセンス
- **GUI フォーク：** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
