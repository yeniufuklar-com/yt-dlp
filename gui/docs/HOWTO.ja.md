# Yeni Ufuklar - メディアダウンローダー · 操作ガイド

🌐 [Türkçe](HOWTO.tr.md) · [English](HOWTO.en.md) · [Deutsch](HOWTO.de.md) · [Français](HOWTO.fr.md) · [العربية](HOWTO.ar.md) · [Русский](HOWTO.ru.md) · [فارسی](HOWTO.fa.md) · [Ελληνικά](HOWTO.el.md) · [Italiano](HOWTO.it.md) · [Español](HOWTO.es.md) · [Azərbaycan](HOWTO.az.md) · [Português](HOWTO.pt.md) · [中文](HOWTO.zh.md) · [日本語](HOWTO.ja.md) · [हिन्दी](HOWTO.hi.md)

🌍 **[対応サイト一覧 (1,700+)](../../supportedsites.md)**

## 1. クイックスタート

- YouTube や [1,700+ 対応サイト](../../supportedsites.md) の URL を **メディアURL** に貼り付けます（または**貼り付け**をクリック）。
- **情報取得** で解像度、吹替音声、字幕一覧を読み込みます。
- 保存先フォルダを指定し **ダウンロード開始** をクリックします。

## 2. 画質・形式・フォルダ整理

- **動画モード：** 編集やテレビ再生には **MP4 (H.264)**、複数音声の無劣化統合には **MKV** を推奨します。
- **音声のみ：** MP3 / M4A / OPUS / WAV / FLAC 形式で保存します。
- 各動画やプレイリストはタイトル名のサブフォルダへ自動整理されます。

## 3. 複数吹替音声とスマート字幕

- **音声言語 → 複数選択 ▾** から複数の吹替言語を選んで1本の動画に埋め込めます。
- **字幕 → 複数選択 ▾** で複数言語を選択可能。HTTP 429 制限時は Google 翻訳 `.srt` 生成を提案します。

## 4. プレイリスト・区間切り出し・SponsorBlock

- **詳細オプション** でプレイリスト動画の個別選択、時間区間 (`01:30`–`03:00`)、**SponsorBlock** を設定できます。

## 5. FFmpeg と Cookie

- 右上の **FFmpeg** バッジで状態を確認できます。不足時は `install_ffmpeg.bat` または `install_ffmpeg.sh` を実行してください。
- 年齢制限などの動画では **Cookie** から使用中のブラウザを選択します。

## 6. 言語切替とアップデート

- 右上の **🌐** メニューから15言語をリアルタイムで切り替えられます。
- **更新確認** ボタンから `yeniufuklar-com/yt-dlp` の最新版へ簡単に更新できます。
