# Yeni Ufuklar - 媒体下载器 · 使用指南

🌐 [Türkçe](HOWTO.tr.md) · [English](HOWTO.en.md) · [Deutsch](HOWTO.de.md) · [Français](HOWTO.fr.md) · [العربية](HOWTO.ar.md) · [Русский](HOWTO.ru.md) · [فارسی](HOWTO.fa.md) · [Ελληνικά](HOWTO.el.md) · [Italiano](HOWTO.it.md) · [Español](HOWTO.es.md) · [Azərbaycan](HOWTO.az.md) · [Português](HOWTO.pt.md) · [中文](HOWTO.zh.md) · [日本語](HOWTO.ja.md) · [हिन्दी](HOWTO.hi.md)

🌍 **[支持网站列表 (1,700+)](../../supportedsites.md)**

## 1. 快速开始

- 将来自 YouTube 或 [1,700+ 受支持网站](../../supportedsites.md) 的链接粘贴到**媒体链接 (URL)**框（或点击**粘贴**）。
- 点击**获取信息**加载画质、配音和字幕列表。
- 选择保存文件夹并点击**开始下载**。

## 2. 画质、格式与目录

- **视频模式：** 推荐 **MP4 (H.264)** 以便剪辑和电视播放；多音轨无损合并推荐 **MKV**。
- **仅音频模式：** 提取为 MP3、M4A、OPUS、WAV 或 FLAC。
- 每个视频或播放列表都会自动保存在以标题命名的子文件夹中。

## 3. 多配音音轨与智能字幕

- 通过**音频语言 → 多语言选择 ▾** 可将多个配音嵌入同一文件。
- 通过**字幕 → 多语言选择 ▾** 可批量勾选语言；若遇 HTTP 429 限制，下载后将询问是否使用 Google 翻译生成 `.srt`。

## 4. 播放列表、片段裁剪与 SponsorBlock

- 展开**高级选项**即可勾选列表视频、设置时间段 (`01:30`–`03:00`) 及开启 **SponsorBlock**。

## 5. FFmpeg 与浏览器 Cookies

- 点击右上角 **FFmpeg** 状态徽章检查配置，缺失时可运行 `install_ffmpeg.bat` 或 `install_ffmpeg.sh`。
- 需要登录验证的视频可在 **Cookies** 下拉框选择已登录的浏览器。

## 6. 界面语言与更新

- 点击右上角 **🌐** 菜单可随时切换 15 种语言。
- 点击**检查更新**即可从 `yeniufuklar-com/yt-dlp` 一键在线更新。

## v2.1.0

- **v2.1.0 新增功能：** 下载中直接 **+ 加入队列** 与 **批量添加 (.txt)**、**JS (Deno/Node)** 自动检测与一键安装、**仅字幕 / 封面** 模式、**按章节分割**、封面缩略图预览、**🌙/☀️ 深色模式**、子文件夹与命名模板、限速、代理及完成通知。
