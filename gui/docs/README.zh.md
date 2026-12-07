# <span style="color:#E30A17">Yeni Ufuklar</span> - 媒体下载器

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> 现代跨平台桌面媒体下载器，支持15种语言实时切换、多音轨配音合并、智能 `.srt` 字幕、播放列表勾选及 FFmpeg 自动安装。

📖 **[使用指南 (HOWTO)](HOWTO.zh.md)** · 🌍 **[支持网站列表 (1,700+)](../../supportedsites.md)** · 📋 **[更新日志 (CHANGELOG)](../../CHANGELOG.gui.md)**

## 核心功能

- **4K / 2K / 1080p 视频与音频：** 支持 MP4 (H.264)、MKV、WEBM 以及 MP3/M4A/OPUS/WAV/FLAC。
- **多语言配音：** 可将多个配音语言合并为同一视频中的独立音轨。
- **智能 `.srt` 字幕：** 下载手动与自动字幕、支持软字幕内嵌，遇到 HTTP 429 限流时自动提供 Google 免费翻译生成 `.srt`。
- **播放列表与历史记录：** 可视化勾选列表视频、断点续传、下载队列及最近20条历史记录。
- **增强工具：** 时间片段裁剪 (`MM:SS`)、SponsorBlock 去广告、封面与元数据内嵌、浏览器 Cookies 与 `curl_cffi` 伪装。
- **15国语言实时界面：** 无需重启即可一键切换。
- **v2.1.0 新增功能：** 下载中直接 **+ 加入队列** 与 **批量添加 (.txt)**、**JS (Deno/Node)** 自动检测与一键安装、**仅字幕 / 封面** 模式、**按章节分割**、封面缩略图预览、**🌙/☀️ 深色模式**、子文件夹与命名模板、限速、代理及完成通知。

## 快速安装

- **Windows：** 解压后运行 `install_windows.bat`；如缺少 FFmpeg 将提示自动运行 `install_ffmpeg.bat`。
- **Linux：** 运行 `chmod +x install_linux.sh && ./install_linux.sh`，使用 `install_ffmpeg.sh` 自动安装 FFmpeg。
- **源码运行：** 在 Python 3.11+ 环境下运行 `python -m gui`。

## 开源致谢与许可证

本桌面应用基于开源项目 **yt-dlp** ([The Unlicense / 公共领域](../../LICENSE)) 构建。出于对上游开发者的尊重，原始说明文档完整保留在 [`README.yt-dlp.md`](../../README.yt-dlp.md)。

- **核心下载引擎：** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **音视频混流：** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **浏览器伪装：** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT 许可证
- **GUI 分支：** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
